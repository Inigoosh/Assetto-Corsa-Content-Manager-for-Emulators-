from __future__ import annotations
import base64, configparser, ctypes, io, json, os, re, shutil, struct, subprocess, sys, tempfile, threading, urllib.request, zipfile
from pathlib import Path
if "--session-watcher" in sys.argv[1:]:
    from session_watcher import main as _watch
    raise SystemExit(_watch([a for a in sys.argv[1:] if a != "--session-watcher"]))
from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QColor, QPixmap, QIntValidator
from PySide6.QtWidgets import *

APP_NAME = "Assetto Corsa Content Manager"
STYLE = """QWidget{background:#0b0b0f;color:#eef2fb;font-size:17px}
QLabel,QCheckBox{background:transparent} QFrame#card,QFrame#card QWidget#in{background:#141419} QFrame#card{border:1px solid #26262f;border-radius:12px}
QFrame#side{background:#101014;border-right:1px solid #26262f}
QPushButton{background:#1b1b22;border:1px solid #2e2e38;border-radius:8px;padding:12px 18px} QPushButton:hover{border-color:#e0102a}
QPushButton#mode{padding:16px 4px;font-weight:bold} QPushButton#mode:checked{border:2px solid #e0102a;background:#2a0d14}
QPushButton#nav{background:transparent;border:0;text-align:left;padding:11px 18px}
QPushButton#nav:checked,QPushButton#blue{background:#e0102a;border:0;font-weight:bold}
QPushButton#launch{background:#e0102a;font-size:20px;font-weight:bold;padding:17px}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QListWidget{background:#1b1b22;border:1px solid #2e2e38;border-radius:7px;padding:7px}
QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus{border-color:#e0102a}
QListWidget::item{padding:8px 6px} QListWidget::indicator{width:18px;height:18px;margin-right:10px;border:2px solid #8a8a98;border-radius:4px;background:#0b0b0f}
QListWidget::indicator:checked{background:#e0102a;border-color:#ffffff} QListWidget::indicator:disabled{background:#4a4a55;border-color:#6a6a78} QListWidget::item:selected{background:#e0102a}
QSlider{background:transparent} QSlider::groove:horizontal{height:6px;background:#2e2e38;border-radius:3px}
QSlider::sub-page:horizontal{background:#e0102a} QSlider::handle:horizontal{background:#fff;width:16px;margin:-5px 0;border-radius:8px}
QScrollArea{border:0}  QTabWidget::pane{border:0} QTabBar{background:transparent}
QTabBar::tab{background:#1b1b22;border:1px solid #2e2e38;border-radius:8px;padding:10px 22px;margin:0 6px 10px 0} QTabBar::tab:selected{background:#e0102a;border-color:#e0102a;font-weight:bold}
QCheckBox::indicator{width:20px;height:20px;border:2px solid #6a6a78;border-radius:5px} QCheckBox::indicator:checked{background:#e0102a;border-color:#e0102a} QScrollBar:vertical{background:#0b0b0f;width:18px} QScrollBar::handle:vertical{background:#2e2e38;border-radius:5px;min-height:30px}
QScrollBar::add-line,QScrollBar::sub-line{height:0}"""
SUBTITLES = {"Home":"Your garage, circuits and session setup.","Contents":"Browse installed cars and tracks.","Fix":"Proton and font fixes.",
 "Graphics":"Adjust display, details, effects and mirrors. Type any value.","Controls":"Steering response.","Assists":"Driving aids for your next session.",
 "Audio":"Game audio levels.","Apps":"Installed Lua and Python apps.","CSP":"Install Custom Shaders Patch.","CSP Settings":"Edit, save and import CSP settings."}

def card(parent_layout, title="", stretch=0):
    frame = QFrame(); frame.setObjectName("card"); box = QVBoxLayout(frame); box.setContentsMargins(14,10,14,10)
    if title:
        head = QLabel(title); head.setStyleSheet("font-size:17px;font-weight:bold"); box.addWidget(head)
    parent_layout.addWidget(frame, stretch); return box

def picture_of(path, height):
    label = QLabel(); label.setAlignment(Qt.AlignCenter); label.setFixedHeight(height)
    if path: label.setPixmap(QPixmap(str(path)).scaled(360, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    else: label.setText("No preview")
    return label

VERSIONS = ["0.2.11", "0.3.1", "0.3.0", "0.2.10", "0.2.9", "0.2.8", "0.2.7", "0.2.4", "0.1.79"]
# file, section, key, label, lowest, highest, suggested
PAGES = {
 "Graphics": [("video.ini",*r) for r in [("VIDEO","WIDTH","Width",640,3840,1280),("VIDEO","HEIGHT","Height",360,2160,720),
    ("VIDEO","AASAMPLES","Anti-aliasing",1,8,2),("VIDEO","ANISOTROPIC","Anisotropic filtering",0,16,8),
    ("VIDEO","SHADOW_MAP_SIZE","Shadow size (-1 = off)",-1,4096,1024),("ASSETTOCORSA","WORLD_DETAIL","World detail",0,5,2),
    ("ASSETTOCORSA","RENDER_DISTANCE","Render distance (m)",100,100000,5000),("CUBEMAP","SIZE","Cubemap size",0,2048,512),
    ("CUBEMAP","FACES_PER_FRAME","Cubemap faces per frame",0,6,1),("CUBEMAP","FARPLANE","Cubemap farplane (m)",0,2000,300),
    ("MIRROR","SIZE","Mirror resolution",0,1024,256),("EFFECTS","SMOKE","Smoke",0,5,1),("EFFECTS","MOTION_BLUR","Motion blur",0,12,0)]],
 "Controls": [("controls.ini",*r) for r in [("X360","STEER_GAMMA","Gamepad steering gamma",1.0,4.0,2.0),("X360","SPEED_SENSITIVITY","Speed sensitivity",0.0,1.0,0.1),("X360","STEER_DEADZONE","Gamepad deadzone",0,0.5,0.05),
    ("X360","STEER_SPEED","Gamepad steering speed",0,1,0.2),("KEYBOARD","STEERING_SPEED","Keyboard steering speed",0,5,1.75),("KEYBOARD","STEER_RESET_SPEED","Keyboard return speed",0,5,1.8)]],
 "Assists": [("assists.ini","ASSISTS",*r) for r in [("ABS","ABS (0 off, 1 factory, 2 on)",0,2,1),("TRACTION_CONTROL","Traction control",0,2,1),
    ("STABILITY_CONTROL","Stability control",0,100,0),("AUTO_SHIFTER","Auto shifting",0,1,0),("AUTO_CLUTCH","Auto clutch",0,1,1),("IDEAL_LINE","Racing line",0,1,0),("DAMAGE","Damage %",0,100,100)]],
 "Audio": [("audio.ini","LEVELS",k,k.title(),0,1,1.0) for k in ("MASTER","ENGINE","TYRES","SURFACES","WIND")],
}

def cfg_dir():
    return Path.home() / "Documents" / "Assetto Corsa" / "cfg"

def read_ini(path):
    c = configparser.ConfigParser(strict=False, interpolation=None, allow_no_value=True, inline_comment_prefixes=(";",))
    c.optionxform = str
    try: c.read(path, encoding="utf-8-sig")
    except (configparser.Error, UnicodeError): pass
    return c

def scope_csp_override(game_has_csp):
    if os.name != "nt": return
    import winreg
    hkcu, base = winreg.HKEY_CURRENT_USER, r"Software\Wine"
    try:  # remove the old override that applied to every program
        with winreg.OpenKey(hkcu, base + r"\DllOverrides", 0, winreg.KEY_SET_VALUE) as key: winreg.DeleteValue(key, "dwrite")
    except OSError: pass
    wanted = {Path(sys.executable).name: "builtin"}
    if game_has_csp: wanted["acs.exe"] = "native,builtin"
    for exe, value in wanted.items():
        with winreg.CreateKey(hkcu, base + rf"\AppDefaults\{exe}\DllOverrides") as key: winreg.SetValueEx(key, "dwrite", 0, winreg.REG_SZ, value)

CONTROL_SECTIONS = ("HEADER", "CONTROLLERS", "STEER", "THROTTLE", "BRAKES", "KEYBOARD")

CONTROL_SECTIONS = ("HEADER", "CONTROLLERS", "STEER", "THROTTLE", "BRAKES", "KEYBOARD")

def controls_complete(path):
    return all(read_ini(path).has_section(x) for x in CONTROL_SECTIONS)

def default_controls():
    off = "JOY=-1\nBUTTON=-1\nKEY=-1\n"
    axis = lambda name, extra="": f"[{name}]\nJOY=-1\nAXLE=-1\nMIN=-1\nMAX=1\n{extra}"
    text = "[HEADER]\nINPUT_METHOD=KEYBOARD\n[CONTROLLERS]\n" + axis("STEER", "SCALE=1\nLOCK=900\n") + axis("THROTTLE", "GAMMA=1\n")
    text += axis("BRAKES", "GAMMA=1\n") + axis("CLUTCH", "GAMMA=1\n") + axis("HANDBRAKE", "BUTTON=-1\nKEY=0x20\n")
    text += "[KEYBOARD]\nGAS=0x26\nBRAKE=0x28\nLEFT=0x25\nRIGHT=0x27\nSTEERING_SPEED=1.75\nSTEERING_OPPOSITE_DIRECTION_SPEED=2.5\nSTEER_RESET_SPEED=1.8\nMOUSE_STEER=0\n"
    text += "[X360]\nSTEER_GAMMA=2\nSTEER_SPEED=0.2\nSTEER_DEADZONE=0.05\nSPEED_SENSITIVITY=0.1\nJOY_INDEX=0\n[SHIFTER]\nACTIVE=0\nJOY=-1\n"
    text += "[GEARUP]\nJOY=-1\nBUTTON=-1\nKEY=0x41\n[GEARDN]\nJOY=-1\nBUTTON=-1\nKEY=0x5A\n"
    text += "".join(f"[{name}]\n{off}" for name in ("DRS", "KERS", "ACTION_HEADLIGHTS", "ACTION_HORN", "ACTION_CHANGE_CAMERA"))
    return text

def repair_controls(game):
    """Write a complete keyboard controls.ini, keeping the key bindings already chosen."""
    target = cfg_dir() / "controls.ini"
    target.parent.mkdir(parents=True, exist_ok=True)
    old = read_ini(target)
    candidates = [Path(str(target) + ".bak")] + sorted(game.glob("cfg/**/*.ini")) + sorted(game.glob("system/cfg/**/*.ini"))
    source = next((p for p in candidates if controls_complete(p)), None)
    new = read_ini(source) if source else read_ini(Path("missing"))
    if not source: new.read_string(default_controls())
    for section in old.sections():
        for key, value in old.items(section):
            if value not in (None, "", "-1") and (key == "KEY" or section == "KEYBOARD"):
                if not new.has_section(section): new.add_section(section)
                new.set(section, key, value)
    new.set("HEADER", "INPUT_METHOD", "KEYBOARD")
    if target.exists(): shutil.copy2(target, str(target) + ".before_fix")
    with open(target, "w", encoding="utf-8") as out: new.write(out, space_around_delimiters=False)
    return f"controls.ini repaired for keyboard using {source.name if source else 'built-in defaults'}.\n{target}"

def set_ini(path, values):  # values: {(section, key): text}; other lines stay as they are
    if path.name == "controls.ini" and not controls_complete(path):
        raise RuntimeError("controls.ini is missing or incomplete. Tap Fix, then Fix controls.ini.")
    c = read_ini(path)
    for (sec, key), val in values.items():
        if not c.has_section(sec): c.add_section(sec)
        if path.name == "controls.ini" and key == "KEY":
            for other in ("JOY", "BUTTON"):
                if not c.has_option(sec, other): c.set(sec, other, "-1")
        c.set(sec, key, str(val))
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not Path(str(path) + ".bak").exists(): shutil.copy2(path, str(path) + ".bak")
    with open(path, "w", encoding="utf-8") as out: c.write(out, space_around_delimiters=False)

def folders(path):
    return sorted(p.name for p in path.iterdir() if p.is_dir()) if path.is_dir() else []

KEY_NAMES = {8:"Backspace",9:"Tab",13:"Enter",16:"Shift",17:"Ctrl",18:"Alt",32:"Space",33:"Page Up",34:"Page Down",35:"End",36:"Home",45:"Insert",46:"Delete",160:"Left Shift",161:"Right Shift",162:"Left Ctrl",163:"Right Ctrl",**{112+i:f"F{i+1}" for i in range(12)},**{96+i:f"Num {i}" for i in range(10)},37:"Left",38:"Up",39:"Right",40:"Down"}


def _o(*pairs): return [(str(a), str(b)) for a, b in pairs]
V, G = "video.ini", "graphics.ini"
# tab -> (file, section, key, label, type, default, extra)
GFX = {
 "Display": [(V,"VIDEO","FULLSCREEN","Full screen","c",1,None),(V,"VIDEO","VSYNC","V-Sync","c",0,None),(V,"VIDEO","TRIPLE_BUFFER","Triple buffering","c",0,None)],
 "Quality": [(V,"VIDEO","AASAMPLES","MSAA","o",2,_o(("Off",1),("2x",2),("4x",4),("8x",8))),(V,"VIDEO","ANISOTROPIC","Anisotropic","o",8,_o(("Off",0),("2x",2),("4x",4),("8x",8),("16x",16))),
  (V,"VIDEO","SHADOW_MAP_SIZE","Shadows","o",1024,_o(("Off",-1),("512",512),("1024",1024),("2048",2048),("4096",4096))),(V,"ASSETTOCORSA","WORLD_DETAIL","World detail","s",2,(0,5)),
  (V,"ASSETTOCORSA","RENDER_DISTANCE","Render distance (m)","s",5000,(0,1000000)),(V,"EFFECTS","FXAA","FXAA","c",0,None),(V,"EFFECTS","SMOKE","Smoke","s",1,(0,5)),
  (V,"EFFECTS","MOTION_BLUR","Motion blur","s",0,(0,12)),(V,"SATURATION","LEVEL","Saturation","s",100,(0,200))],
 "Post-processing": [(V,"POST_PROCESS","ENABLED","Enable post-processing","c",0,None),(V,"POST_PROCESS","QUALITY","Quality","s",0,(0,5)),(V,"POST_PROCESS","GLARE","Glare","s",0,(0,5)),
  (V,"POST_PROCESS","DOF","Depth of field","s",0,(0,5)),(V,"POST_PROCESS","RAYS_OF_GOD","Rays of god","c",0,None),(V,"POST_PROCESS","HEAT_SHIMMER","Heat shimmer","c",0,None)],
 "Reflections": [(V,"MIRROR","HQ","HQ mirrors","c",0,None),(V,"MIRROR","SIZE","Mirrors","o",256,_o(("Off",0),("256",256),("512",512),("1024",1024))),
  (V,"CUBEMAP","SIZE","Reflection resolution","o",512,_o(("Off",0),("256",256),("512",512),("1024",1024),("2048",2048))),(V,"CUBEMAP","FACES_PER_FRAME","Cubemap faces per frame","s",1,(0,6)),
  (V,"CUBEMAP","FARPLANE","Cubemap farplane (m)","s",300,(0,5000))],
 "In-car": [(V,"ASSETTOCORSA","HIDE_ARMS","Hide arms","c",0,None),(V,"ASSETTOCORSA","HIDE_STEER","Hide steering wheel","c",0,None),(V,"ASSETTOCORSA","LOCK_STEER","Lock steering animation","c",0,None)],
 "Advanced": [(G,"DX11","MAXIMUM_FRAME_LATENCY","Max frame latency (0 = auto)","s",0,(0,6)),(G,"DX11","SKYBOX_REFLECTION_GAIN","Skybox reflection (1 = 100%)","s",1.0,(0.0,3.0)),
  (G,"DX11","MIP_LOD_BIAS","Mip LOD bias","s",0.0,(-4.0,0.0))],
}
SIZE_SPECS = [(V,"VIDEO","WIDTH","Width","t",1280,None),(V,"VIDEO","HEIGHT","Height","t",720,None),(V,"VIDEO","REFRESH","Refresh","t",60,None)]
ALL_GFX = SIZE_SPECS + [x for rows in GFX.values() for x in rows] + [(V,"POST_PROCESS","FILTER","PP filter","o","default",None)]

_CSP_CACHE = {}

def csp_info(path):
    """(has a BASIC/ENABLED switch, its default, searchable text) for one CSP config."""
    stamp = path.stat().st_mtime_ns
    if _CSP_CACHE.get(path, (None,))[0] != stamp:
        data = read_ini(path)
        default = data.get("BASIC", "ENABLED", fallback=None)
        words = [path.stem, path.stem.replace("_", " ")] + [k.replace("_", " ") for sec in data.sections() for k, _ in data.items(sec)]
        _CSP_CACHE[path] = (stamp, default, " ".join(words).lower())
    return _CSP_CACHE[path][1:]

def csp_notes(path):
    """Descriptions written in a CSP config: comments beside or above a key."""
    notes, section, above = {}, "", []
    try: lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError: return notes
    for line in map(str.strip, lines):
        if line.startswith("["): section, above = line.strip("[]"), []
        elif line.startswith(";"): above.append(line.lstrip("; "))
        elif "=" in line:
            key, rest = line.split("=", 1); beside = rest.split(";", 1)[1].strip() if ";" in rest else ""
            notes[(section, key.strip())] = " ".join(above + [beside]).strip(); above = []
    return notes

class KeyButton(QPushButton):
    def __init__(self, path, section, key, default):
        super().__init__(); self.path, self.slot, self.waiting = path, (section, key), False
        self.code = read_ini(path).get(section, key, fallback=default); self.show_key()
        self.clicked.connect(self.listen)

    def show_key(self):
        try: vk = int(self.code, 0)
        except ValueError: vk = -1
        self.setText("Not set" if vk <= 0 else KEY_NAMES.get(vk) or (chr(vk) if 48 <= vk <= 90 else f"Key {vk}"))

    def listen(self):
        self.waiting = True; self.setText("Press a key..."); self.grabKeyboard()

    def event(self, event):
        if getattr(self, "waiting", False) and event.type() == QEvent.KeyPress: self.keyPressEvent(event); return True  # also Tab
        return super().event(event)

    def keyPressEvent(self, event):
        if not self.waiting: return super().keyPressEvent(event)
        vk = event.nativeVirtualKey()
        if event.key() != Qt.Key_Escape:
            if not vk: return
            try: set_ini(self.path, {self.slot: f"0x{vk:02X}"}); self.code = f"0x{vk:02X}"
            except RuntimeError as exc: QMessageBox.warning(self, APP_NAME, str(exc))
        self.waiting = False; self.releaseKeyboard(); self.show_key()

class ACContentManager(QMainWindow):
    FIX_CORE_FILES = ["dbghelp.dll", "dbghelp_wine.dll", "acs.publics.tsv"]
    FIX_FONT_FILES = ["content/fonts/system/segoeui.ttf", "content/fonts/system/verdana.ttf", "content/fonts/system/verdanai.ttf"]
    FIX_FILES = list(FIX_CORE_FILES)
    FIX_STATE_NAME, FIX_BACKUP_NAME = "compat_fix_state.json", "compat_fix_backup"
    WINE_OVERRIDE_KEY = r"Software\Wine\AppDefaults\acs.exe\DllOverrides"

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME); self.resize(1280, 640)
        self.saved = Path.home() / ".ac_manager.json"
        try: self.ac_root = json.loads(self.saved.read_text())["root"]
        except Exception: self.ac_root = ""
        self.resize(1280, 900); self.car = self.track = self.skin = self.layout = self.weather = ""; self.mode, self.hour, self.opponents = "Practice", 13.0, 5
        body = QWidget(); self.setCentralWidget(body); row = QHBoxLayout(body); row.setContentsMargins(0,0,0,0)
        side = QFrame(); side.setObjectName("side"); side.setFixedWidth(230); row.addWidget(side); nav = QVBoxLayout(side)
        logo = QLabel("<div align='center'><span style='font-size:44px'><b><i>AC<span style='color:#e0102a'>//</span></i></b></span><br><b>CONTENT MANAGER</b></div>"); nav.addWidget(logo); nav.addSpacing(18)
        right = QVBoxLayout(); right.setContentsMargins(22,16,22,16); row.addLayout(right, 1)
        top = QHBoxLayout(); right.addLayout(top); titles = QVBoxLayout(); top.addLayout(titles, 1)
        self.title, self.subtitle = QLabel(), QLabel(); self.title.setStyleSheet("font-size:32px;font-weight:bold"); self.subtitle.setStyleSheet("color:#a9a9b5")
        titles.addWidget(self.title); titles.addWidget(self.subtitle)
        for text, job in (("Set Game Folder", self.choose_folder), ("Fix", lambda: self.show_page("Fix")), ("Import Mods", self.do_import)):
            b = QPushButton(text); b.clicked.connect(lambda _=False, j=job: self.guard(j)); top.addWidget(b, 0, Qt.AlignTop)
        self.stack = QStackedWidget(); right.addWidget(self.stack)
        menu = ["Home", "Contents", "Controls", "Assists", "Graphics", "Audio", "Apps", "CSP", "CSP Settings"]
        self.names, self.buttons = menu + ["Fix"], {}
        for name in self.names:
            self.stack.addWidget(QWidget())
            if name in menu:
                b = QPushButton(name); b.setObjectName("nav"); b.setCheckable(True); b.setAutoExclusive(True)
                b.clicked.connect(lambda _=False, n=name: self.guard(lambda: self.show_page(n))); nav.addWidget(b); self.buttons[name] = b
        nav.addStretch(); self.show_page("Home")

    def guard(self, job):  # show errors instead of crashing
        try: return job()
        except Exception as exc: QMessageBox.warning(self, APP_NAME, str(exc))

    def game(self):
        return Path(self.ac_root) if self.ac_root else Path("__no_game__")

    def csp_installed_now(self):
        return (self.game() / "dwrite.dll").is_file() and (self.game() / "extension" / "config").is_dir()

    def refresh_nav(self):
        self.buttons["CSP Settings"].setVisible(self.csp_installed_now())

    def show_page(self, name):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try: self.build_page(name)
        finally:
            QApplication.restoreOverrideCursor()
            current = self.names[self.stack.currentIndex()]  # keep the sidebar matching what is on screen
            if current in self.buttons: self.buttons[current].setChecked(True)

    def build_page(self, name):
        index = self.names.index(name)
        page = QScrollArea(); page.setWidgetResizable(True); inner = QWidget(); page.setWidget(inner)
        QScroller.grabGesture(page.viewport(), QScroller.TouchGesture)  # swipe to scroll
        box = QVBoxLayout(inner); box.setContentsMargins(0,12,0,0); box.setSpacing(12)
        self.title.setText(name); self.subtitle.setText(SUBTITLES[name])
        if name in PAGES and name not in ("Controls", "Graphics"): self.settings_rows(card(box), PAGES[name])
        else: getattr(self, "page_" + name.lower().replace(" ", "_"))(box)
        box.addStretch()
        old = self.stack.widget(index); self.stack.removeWidget(old); old.deleteLater()
        self.stack.insertWidget(index, page); self.stack.setCurrentIndex(index)
        for n, b in self.buttons.items(): b.setChecked(n == name)
        self.refresh_nav()

    def preview(self, kind, name, variant=""):
        if not name: return None
        base = self.game() / "content" / kind / name
        if kind == "cars":
            found = [base / "skins" / variant / "preview.jpg"] + sorted(base.glob("skins/*/preview.*"))
        else:
            found = [base / "ui" / variant / "preview.png", base / "ui" / "preview.png"] + sorted(base.glob("ui/**/preview.*")) + sorted(base.glob("ui/**/outline.png"))
        return next((p for p in found if p.is_file()), None)

    def layouts(self, track):
        ui = self.game() / "content/tracks" / track / "ui"
        return [n for n in folders(ui) if (ui / n / "ui_track.json").is_file()] if track else []

    def choose_folder(self):
        picked = QFileDialog.getExistingDirectory(self, "Folder that contains acs.exe")
        if not picked: return
        if not (Path(picked) / "acs.exe").is_file(): raise RuntimeError("acs.exe is not in that folder.")
        self.ac_root = picked; self.saved.write_text(json.dumps({"root": picked})); self.car = self.track = ""
        self.show_page("Fix")  # nothing is installed until you tap it

    def button(self, box, text, job, red=False):
        b = QPushButton(text); b.clicked.connect(lambda _=False: self.guard(job)); box.addWidget(b)
        if red: b.setObjectName(red if isinstance(red, str) else "blue")
        return b

    def settings_rows(self, box, specs):
        grid = QGridLayout(); grid.setVerticalSpacing(9); box.addLayout(grid); fields = []
        for r, (file, sec, key, label, lo, hi, best) in enumerate(specs):
            text = read_ini(cfg_dir() / file).get(sec, key, fallback=None)
            try: value = float(text)
            except (TypeError, ValueError): value = float(best)
            decimal = isinstance(best, float) or isinstance(hi, float) or isinstance(lo, float)
            spin = QDoubleSpinBox() if decimal else QSpinBox()
            spin.setButtonSymbols(QAbstractSpinBox.NoButtons); spin.setFixedWidth(120); spin.setKeyboardTracking(False)
            if decimal: spin.setSingleStep(0.05)
            if key == "RENDER_DISTANCE": hi = 1000000
            slider = QSlider(Qt.Horizontal); scale = 100 if decimal else 1
            slider.setRange(int(lo * scale), int((100000 if key == "RENDER_DISTANCE" else hi) * scale))
            spin.setRange(min(lo, value), max(hi, value))
            spin.setValue(value if decimal else int(value)); slider.setValue(int(value * scale))
            slider.valueChanged.connect(lambda v, s=spin, k=scale: s.setValue(v / k if k > 1 else v))
            spin.valueChanged.connect(lambda v, s=slider, k=scale: (s.blockSignals(True), s.setValue(int(round(v * k))), s.blockSignals(False)))
            slider.setFixedWidth(320)
            for col, w in enumerate((QLabel(label), slider, spin)): grid.addWidget(w, r, col)
            fields.append((file, sec, key, spin, spin.value()))
        grid.setColumnStretch(3, 1)
        def apply():
            changed = {}
            for file, sec, key, spin, before in fields:
                if spin.value() != before: changed.setdefault(file, {})[(sec, key)] = round(spin.value(), 2)
            for file, values in changed.items():
                set_ini(cfg_dir() / file, values)
                if ("VIDEO", "SHADOW_MAP_SIZE") in values: self.shadow_bias(values[("VIDEO", "SHADOW_MAP_SIZE")] == -1)
            QMessageBox.information(self, APP_NAME, "Saved." if changed else "Nothing changed.")
        self.button(box, "Apply", apply, True)

    def shadow_bias(self, off):
        ini, bak = self.game() / "system/cfg/graphics.ini", self.game() / "system/cfg/graphics.ini.shadowbak"
        if not off:
            if bak.exists(): shutil.copy2(bak, ini); bak.unlink()
            return
        if not ini.is_file(): return
        if not bak.exists(): shutil.copy2(ini, bak)
        text = ini.read_text(encoding="utf-8", errors="replace")
        ini.write_text(re.sub(r"(?m)^(SHADOW_MAP_BIAS\w*\s*=)[^;\r\n]*", r"\g<1>1.000000", text), encoding="utf-8")

    def quick(self, grid, row, label, file, section, key, choices, default):
        combo = QComboBox()
        for text, value in choices: combo.addItem(text, value)
        now = read_ini(cfg_dir() / file).get(section, key, fallback=default)
        if combo.findData(now) < 0: combo.addItem(str(now), now)
        combo.setCurrentIndex(combo.findData(now))
        combo.currentIndexChanged.connect(lambda _: self.guard(lambda: set_ini(cfg_dir() / file, {(section, key): combo.currentData()})))
        grid.addWidget(QLabel(label), row, 0); grid.addWidget(combo, row, 1)

    def page_home(self, box):
        row = QHBoxLayout(); box.addLayout(row)
        modes = card(row, "Select Session Mode", 3); line = QHBoxLayout(); modes.addLayout(line); group = QButtonGroup(modes)
        for name in ("Practice", "Hot Lap", "Race", "Drift", "Drag"):
            b = QPushButton(name); b.setObjectName("mode"); b.setCheckable(True); b.setChecked(name == self.mode); group.addButton(b); line.addWidget(b)
            b.clicked.connect(lambda _=False, n=name: setattr(self, "mode", n))
        foes = QSpinBox(); foes.setRange(1, 23); foes.setValue(self.opponents); foes.setPrefix("Race opponents: ")
        foes.valueChanged.connect(lambda v: setattr(self, "opponents", v)); modes.addWidget(foes)
        sky = card(row, "Time and Weather", 2)
        low, high = (0.0, 23.5) if self.csp_installed_now() else (8.0, 18.0)
        self.hour = min(max(self.hour, low), high)
        clock = QLabel(); slider = QSlider(Qt.Horizontal); slider.setRange(int(low * 2), int(high * 2)); slider.setValue(int(self.hour * 2))
        def tick(v):
            self.hour = v / 2; clock.setText(f"Time: {v // 2:02d}:{(v % 2) * 30:02d}")
        slider.valueChanged.connect(tick); tick(slider.value()); sky.addWidget(clock); sky.addWidget(slider)
        weather = QComboBox(); weather.addItems(folders(self.game() / "content/weather"))
        if self.weather: weather.setCurrentText(self.weather)
        self.weather = weather.currentText(); weather.currentTextChanged.connect(lambda t: setattr(self, "weather", t)); sky.addWidget(weather)

        row = QHBoxLayout(); box.addLayout(row)
        for kind, title, attr, sub in (("cars", "Select Car", "car", "skin"), ("tracks", "Select Track", "track", "layout")):
            panel = card(row, title, 1); shot = QLabel(); shot.setAlignment(Qt.AlignCenter); shot.setFixedHeight(260); shot.setMinimumWidth(300); panel.addWidget(shot)
            main, extra = QComboBox(), QComboBox(); panel.addWidget(main); panel.addWidget(extra)
            main.addItems(folders(self.game() / "content" / kind))
            if getattr(self, attr): main.setCurrentText(getattr(self, attr))
            def draw(_=None, kind=kind, attr=attr, sub=sub, main=main, extra=extra, shot=shot):
                setattr(self, sub, extra.currentText()); path = self.preview(kind, main.currentText(), extra.currentText())
                if path: shot.setPixmap(QPixmap(str(path)).scaled(470, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                else: shot.setText("No preview found")
            def fill(_=None, kind=kind, attr=attr, sub=sub, main=main, extra=extra, draw=draw):
                name = main.currentText(); setattr(self, attr, name); keep = getattr(self, sub)
                extra.blockSignals(True); extra.clear()
                extra.addItems(folders(self.game() / "content/cars" / name / "skins") if kind == "cars" and name else self.layouts(name) if kind == "tracks" else [])
                if keep: extra.setCurrentText(keep)
                extra.blockSignals(False); extra.setVisible(extra.count() > 0); draw()
            main.currentTextChanged.connect(fill); extra.currentTextChanged.connect(draw); fill()

        row = QHBoxLayout(); box.addLayout(row)
        go = QPushButton("\u25b6  Launch Assetto Corsa"); go.setObjectName("launch"); go.clicked.connect(lambda _=False: self.guard(self.launch)); row.addWidget(go, 2)

    def page_contents(self, box):
        row = QHBoxLayout(); box.addLayout(row)
        for kind, attr, sub, title, second in (("cars", "car", "skin", "Cars", "Livery"), ("tracks", "track", "layout", "Tracks", "Layout")):
            panel = card(row, title, 1); shot = QLabel(); shot.setAlignment(Qt.AlignCenter); shot.setFixedHeight(230); panel.addWidget(shot)
            names = QListWidget(); names.setMinimumHeight(220); panel.addWidget(names); panel.addWidget(QLabel(second))
            variants = QListWidget(); variants.setFixedHeight(150); panel.addWidget(variants)
            def draw(_=None, kind=kind, attr=attr, sub=sub, shot=shot):
                path = self.preview(kind, getattr(self, attr), getattr(self, sub))
                if path: shot.setPixmap(QPixmap(str(path)).scaled(460, 230, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                else: shot.setText("No preview found")
            def pick_variant(name, sub=sub, draw=draw):
                setattr(self, sub, name); draw()
            def pick(name, kind=kind, attr=attr, sub=sub, variants=variants, draw=draw):
                setattr(self, attr, name); keep = getattr(self, sub)
                options = folders(self.game() / "content/cars" / name / "skins") if kind == "cars" else self.layouts(name)
                variants.blockSignals(True); variants.clear(); variants.addItems(options)
                setattr(self, sub, keep if keep in options else options[0] if options else "")
                if options: variants.setCurrentRow(options.index(getattr(self, sub)))
                variants.blockSignals(False); draw()
            names.currentTextChanged.connect(pick); variants.currentTextChanged.connect(pick_variant)
            items = folders(self.game() / "content" / kind); names.addItems(items)
            if items: names.setCurrentRow(items.index(getattr(self, attr)) if getattr(self, attr) in items else 0)
            else: draw()

    def page_fix(self, box):
        ready = bool(self.ac_root)
        def say(job): QMessageBox.information(self, APP_NAME, job()); self.show_page("Fix")
        system = card(box, "Your system"); system.addWidget(QLabel(self.runtime_info()))
        check = card(box, "Game file check")
        for label, ok in self.file_check():
            line = QLabel(("\u2714  " if ok else "\u2716  Missing: ") + label); line.setStyleSheet("color:#35d07f" if ok else "color:#ff5a6e"); check.addWidget(line)
        def fix_controls():
            QMessageBox.information(self, APP_NAME, repair_controls(self.game())); self.show_page("Fix")
        self.button(check, "Fix controls.ini", fix_controls, True)
        self.button(check, "Check again", lambda: self.show_page("Fix"))
        row = QHBoxLayout(); box.addLayout(row)
        proton = card(row, "Proton fix", 1); proton.addWidget(QLabel("Installed" if ready and self._fix_is_installed() else "Not installed"))
        self.button(proton, "Install Proton fix", lambda: say(self.install_compatibility_fix))
        self.button(proton, "Undo Proton fix", lambda: say(self.undo_compatibility_fix))
        font = card(row, "Font fix", 1)
        have = ready and all((self.game() / f).is_file() for f in self.FIX_FONT_FILES)
        font.addWidget(QLabel("Installed" if have else "Not installed"))
        self.button(font, "Install font fix", lambda: say(self.install_font_fix))
        self.button(font, "Use my own font ZIP", self.font_zip)

    def runtime_info(self):
        lines = []
        try:
            version = ctypes.windll.ntdll.wine_get_version; version.restype = ctypes.c_char_p
            lines.append("Wine / Proton base version: " + version().decode())
            build = ctypes.windll.ntdll.wine_get_build_id; build.restype = ctypes.c_char_p
            lines.append("Build: " + build().decode())
        except (AttributeError, OSError):
            lines.append("Wine / Proton: not detected")
        proton, arm = self.detect_proton_version()
        if proton != "Unable to detect": lines.append(f"Proton: {proton}{' ARM64EC' if arm else ''}")
        try:
            process, native = ctypes.c_ushort(), ctypes.c_ushort()
            kernel = ctypes.windll.kernel32; kernel.GetCurrentProcess.restype = ctypes.c_void_p
            kernel.IsWow64Process2.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
            if kernel.IsWow64Process2(kernel.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)):
                lines.append("Processor reported: " + {0xAA64: "ARM64", 0x8664: "x86-64"}.get(native.value, hex(native.value)))
        except (AttributeError, OSError): pass
        return "\n".join(lines)

    def file_check(self):
        game = self.game()
        found = [(name, (game / name).exists()) for name in ("acs.exe", "acs.pdb", "system/cfg/graphics.ini", "content/cars", "content/tracks", "content/fonts")]
        found += [(name, (game / name).is_file()) for name in self.FIX_FONT_FILES]
        if self.car:
            car = game / "content/cars" / self.car
            found += [(f"{self.car}: car data", (car / "data.acd").is_file() or (car / "data").is_dir()), (f"{self.car}: model (.kn5)", any(car.glob("*.kn5")))]
        if self.track:
            found.append((f"{self.track}: model (.kn5)", any((game / "content/tracks" / self.track).glob("*.kn5"))))
        found.append(("complete controls.ini", controls_complete(cfg_dir() / "controls.ini")))
        found.append(("Proton fix file inside this app", self._fix_package_dll() is not None))
        return found

    def launch(self):
        game, car, track, mode = self.game(), self.car, self.track, self.mode
        if not (game / "acs.exe").is_file() or not car or not track: raise RuntimeError("Set the game folder, then pick a car and track.")
        cars = 1 + (self.opponents if mode == "Race" else 1 if mode == "Drag" else 0)
        kind = {"Practice": 1, "Race": 3, "Hot Lap": 4, "Drift": 6, "Drag": 7}[mode]
        spawn = {"Hot Lap": "HOTLAP_START", "Race": "START", "Drag": "START"}.get(mode, "PIT")
        values = {("RACE", "MODEL"): car, ("RACE", "SKIN"): self.skin, ("RACE", "TRACK"): track, ("RACE", "CONFIG_TRACK"): self.layout,
            ("RACE", "CARS"): cars, ("RACE", "RACE_LAPS"): 5, ("CAR_0", "MODEL"): "-", ("CAR_0", "SKIN"): self.skin,
            ("SESSION_0", "NAME"): mode, ("SESSION_0", "TYPE"): kind, ("SESSION_0", "SPAWN_SET"): spawn,
            ("SESSION_0", "DURATION_MINUTES"): 0 if mode == "Race" else 60, ("SESSION_0", "LAPS"): 5 if mode == "Race" else 0,
            ("LIGHTING", "SUN_ANGLE"): (self.hour - 13) * 16}
        for n in range(1, cars):
            for key, value in (("MODEL", car), ("SKIN", self.skin), ("AI_LEVEL", 90), ("DRIVER_NAME", f"AI {n}")): values[(f"CAR_{n}", key)] = value
        if self.weather: values[("WEATHER", "NAME")] = self.weather
        set_ini(cfg_dir() / "race.ini", values)
        if not (game / "steam_appid.txt").exists(): (game / "steam_appid.txt").write_text("244210")
        scope_csp_override((game / "dwrite.dll").is_file())
        env = dict(os.environ)  # only the game gets the CSP override
        if (game / "dwrite.dll").is_file(): env["WINEDLLOVERRIDES"] = "dwrite=n,b"
        process = subprocess.Popen([str(game / "acs.exe")], cwd=str(game), env=env)
        if getattr(sys, "frozen", False):
            me = str(Path(sys.executable).resolve())
            subprocess.Popen([me, "--session-watcher", "--pid", str(process.pid), "--manager", me], creationflags=0x08000208, close_fds=True)
            QApplication.quit()

    def page_apps(self, box):
        apps, ini = self.game() / "apps", cfg_dir() / "python.ini"
        row = QHBoxLayout(); box.addLayout(row)
        python = card(row, "Python apps (ticked = active)", 1)
        for name in folders(apps / "python"):
            tick = QCheckBox(name); tick.setChecked(read_ini(ini).get(name.upper(), "ACTIVE", fallback="0") == "1")
            tick.toggled.connect(lambda on, n=name: self.guard(lambda: set_ini(ini, {(n.upper(), "ACTIVE"): int(on)}))); python.addWidget(tick)
        lua = card(row, "Lua apps (ticked = active)", 1)
        def move(name, on):
            source, target = (apps / "lua_off", apps / "lua") if on else (apps / "lua", apps / "lua_off")
            target.mkdir(parents=True, exist_ok=True); (source / name).rename(target / name)
        on_now = folders(apps / "lua")
        for name in sorted(set(on_now) | set(folders(apps / "lua_off"))):
            tick = QCheckBox(name); tick.setChecked(name in on_now)
            tick.toggled.connect(lambda on, n=name: self.guard(lambda: move(n, on))); lua.addWidget(tick)

    def csp_status(self):
        game = self.game()
        have = {"dwrite.dll": (game / "dwrite.dll").is_file(), "extension/config folder": (game / "extension/config").is_dir()}
        marker = game / "extension/ac_manager_version.txt"
        if all(have.values()):
            try: version = marker.read_text().strip()
            except OSError: version = "(version unknown: installed outside this app)"
            return "#35d07f", f"CSP {version} is installed"
        if any(have.values()): return "#ffb020", "CSP is only partly installed. Missing: " + ", ".join(k for k, v in have.items() if not v)
        return "#ff5a6e", "CSP is not installed"

    def page_csp(self, outer):
        box = card(outer, "Custom Shaders Patch")
        if not (self.game() / "acs.exe").is_file(): box.addWidget(QLabel("Set the game folder first.")); return
        color, text = self.csp_status(); line = QHBoxLayout(); box.addLayout(line)
        label = QLabel(text); label.setWordWrap(True); label.setStyleSheet(f"color:{color};font-weight:bold"); line.addWidget(label, 1)
        if (self.game() / "dwrite.dll").is_file() or (self.game() / "extension").is_dir(): self.button(line, "Delete CSP", self.delete_csp, True)
        self.button(line, "Check again", lambda: self.show_page("CSP"))
        version = QComboBox(); version.addItems(VERSIONS); box.addWidget(version)
        if not hasattr(self, "csp_state"): self.csp_state = {"text": "", "done": True, "refresh": False}
        state = self.csp_state  # kept on the window so leaving the page does not lose a download
        def work(v, game):
            try:
                def fetch(scheme):
                    return urllib.request.urlopen(urllib.request.Request(f"{scheme}://acstuff.club/patch/?get={v}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
                try: response = fetch("https")
                except OSError: response = fetch("http")
                data = io.BytesIO()
                with response as source:
                    while chunk := source.read(262144):
                        data.write(chunk); state["text"] = f"Downloading: {data.tell() >> 20} MB"
                with zipfile.ZipFile(data) as package:
                    if "dwrite.dll" not in package.namelist(): raise ValueError("That download is not a CSP package.")
                    state["text"] = "Extracting..."; package.extractall(game)
                scope_csp_override(True)
                (game / "extension").mkdir(exist_ok=True); (game / "extension/ac_manager_version.txt").write_text(v)
                state.update(text=f"CSP {v} installed.", refresh=True)
            except Exception as exc:
                state["text"] = f"Download failed: {exc}"
            state["done"] = True
        status = QLabel(state["text"]); status.setWordWrap(True); timer = QTimer(status)
        def poll():
            status.setText(state["text"])
            if state["done"]:
                timer.stop()
                if state["refresh"]: state["refresh"] = False; self.show_page("CSP")
        timer.timeout.connect(poll)
        if not state["done"] or state["refresh"]: timer.start(300)
        def start():
            if not state["done"]: return
            state.update(text="Connecting...", done=False); timer.start(300)
            threading.Thread(target=work, args=(version.currentText(), self.game()), daemon=True).start()
        self.button(box, "Download and install", start, True); box.addWidget(status)

    def page_csp_settings(self, outer):
        base, mine = self.game() / "extension/config", cfg_dir() / "extension"
        if not hasattr(self, "pending"): self.pending = {}
        names = sorted(p.name for p in base.glob("*.ini"))
        files = QComboBox(); files.addItems(names); files.setCurrentText(getattr(self, "csp_file", names[0] if names else ""))
        top = card(outer); bar = QHBoxLayout(); top.addLayout(bar)
        def save_all():
            for name, values in self.pending.items(): set_ini(mine / name, values)
            QMessageBox.information(self, APP_NAME, "CSP settings saved." if self.pending else "Nothing changed."); self.pending.clear()
        def export():
            name = files.currentText()
            if not name: raise RuntimeError("No CSP settings file to export.")
            path, _ = QFileDialog.getSaveFileName(self, "Export CSP settings", str(Path.home() / name), "INI (*.ini)")
            if not path: return
            merged = read_ini(base / name)
            merged.read_dict(read_ini(mine / name))
            for (sec, key), value in self.pending.get(name, {}).items():
                if not merged.has_section(sec): merged.add_section(sec)
                merged.set(sec, key, value)
            with open(path, "w", encoding="utf-8") as out: merged.write(out, space_around_delimiters=False)
            QMessageBox.information(self, APP_NAME, "Exported " + path)
        self.button(bar, "Save CSP settings", save_all, True); self.button(bar, "Import ZIP / INI", self.import_csp_settings); self.button(bar, "Export INI", export)
        def keep(name, sec, key, value): self.pending.setdefault(name, {})[(sec, key)] = value
        def current(name, sec, key, default):
            return self.pending.get(name, {}).get((sec, key), read_ini(mine / name).get(sec, key, fallback=default)) or ""
        split = QHBoxLayout(); card(outer).addLayout(split)
        modules = QListWidget(); modules.setFixedWidth(390); modules.setSpacing(3); modules.setWordWrap(True); QScroller.grabGesture(modules.viewport(), QScroller.TouchGesture)
        left = QVBoxLayout(); split.addLayout(left); search = QLineEdit(); search.setPlaceholderText("Search settings..."); search.setFixedWidth(390)
        left.addWidget(search); left.addWidget(modules); left.addStretch(); split.setAlignment(left, Qt.AlignTop)
        search.textChanged.connect(lambda t: [modules.item(i).setHidden(t.strip().lower() not in modules.item(i).data(Qt.UserRole + 1)) for i in range(modules.count())])
        detail = QWidget(); detail.setObjectName("in"); QVBoxLayout(detail).setContentsMargins(0,0,0,0); split.addWidget(detail, 1, Qt.AlignTop)
        for name in names:
            item = QListWidgetItem(name[:-4].replace("_", " ").upper()); item.setData(Qt.UserRole, name); item.setToolTip(name)
            default, words = csp_info(base / name)
            item.setData(Qt.UserRole + 1, words)
            if default is None:  # no off switch in the file: shown ticked and greyed out
                item.setCheckState(Qt.Checked); item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                item.setForeground(QColor("#a9a9b5"))
            else:
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if current(name, "BASIC", "ENABLED", default) == "1" else Qt.Unchecked)
            modules.addItem(item)
        modules.setFixedHeight(520)

        def note(form, text):
            label = QLabel(text); label.setWordWrap(True); label.setTextFormat(Qt.PlainText); label.setStyleSheet("color:#a9a9b5;font-size:13px"); form.addRow(label)

        def show(name):
            self.csp_file = name; files.setCurrentText(name)
            page = QWidget(); page.setObjectName("in"); form = QFormLayout(page); form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            while detail.layout().count():
                old = detail.layout().takeAt(0).widget(); old.hide(); old.deleteLater()
            detail.layout().addWidget(page)
            if not name: return
            defaults, notes = read_ini(base / name), csp_notes(base / name)
            about = next((x for x in defaults.sections() if x == "\u2139"), None)
            head = QLabel(name[:-4].replace("_", " ").upper()); head.setStyleSheet("font-size:22px;font-weight:bold"); form.addRow(head)
            if about:
                for key in ("FULLNAME", "SHORT_DESCRIPTION", "DESCRIPTION"):
                    if defaults.get(about, key, fallback=None): note(form, defaults.get(about, key))
            for sec in defaults.sections():
                if sec == about: continue
                title = QLabel(f"<b>{sec.replace('_', ' ').title()}</b>"); form.addRow(title)
                for key, default in defaults.items(sec):
                    if key.upper().startswith("HINT"): note(form, default or ""); continue
                    value = current(name, sec, key, default)
                    if (sec, key) == ("BASIC", "ENABLED"):
                        w = QCheckBox("Enabled"); w.setChecked(value == "1")
                        def flip(on, n=name):
                            keep(n, "BASIC", "ENABLED", "1" if on else "0")
                            for row in range(modules.count()):
                                if modules.item(row).data(Qt.UserRole) == n: modules.item(row).setCheckState(Qt.Checked if on else Qt.Unchecked)
                        w.toggled.connect(flip); form.addRow(w); continue
                    if value in ("0", "1") and "from " not in notes.get((sec, key), "").lower():
                        w = QCheckBox(); w.setChecked(value == "1"); w.toggled.connect(lambda on, a=sec, b=key: keep(name, a, b, "1" if on else "0"))
                    else:
                        w = QLineEdit(value); w.textEdited.connect(lambda t, a=sec, b=key: keep(name, a, b, t))
                    form.addRow(key.replace("_", " ").capitalize(), w)
                    if notes.get((sec, key)): note(form, notes[(sec, key)])
            area = self.stack.currentWidget()
            if isinstance(area, QScrollArea): area.verticalScrollBar().setValue(0)

        modules.itemChanged.connect(lambda it: keep(it.data(Qt.UserRole), "BASIC", "ENABLED", "1" if it.checkState() == Qt.Checked else "0"))
        modules.currentItemChanged.connect(lambda it, _: show(it.data(Qt.UserRole)) if it else None)
        start = files.currentText()
        if names: modules.setCurrentRow(names.index(start) if start in names else 0)

    def import_csp_settings(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "CSP settings", "", "CSP settings (*.zip *.ini)")
        if not paths: return
        target = cfg_dir() / "extension"; target.mkdir(parents=True, exist_ok=True); count = 0
        def put(name, data):
            dest = target / Path(name.replace("\\", "/")).name
            if dest.exists(): shutil.copy2(dest, str(dest) + ".bak")
            dest.write_bytes(data)
        for path in map(Path, paths):
            if path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path) as package:
                    for name in package.namelist():
                        if name.lower().endswith(".ini"): put(name, package.read(name)); count += 1
            elif path.suffix.lower() == ".ini": put(path.name, path.read_bytes()); count += 1
        QMessageBox.information(self, APP_NAME, f"Imported {count} settings files."); self.show_page("CSP Settings")

    def tabs(self, box, names):
        widget = QTabWidget(); box.addWidget(widget); layouts = []
        for name in names:
            page = QWidget(); column = QVBoxLayout(page); column.setContentsMargins(0,0,0,0)
            widget.addTab(page, name); layouts.append(card(column)); column.addStretch()
        widget.currentChanged.connect(lambda i, n=tuple(names): setattr(self, "tab_" + n[0].split()[0], i))
        widget.setCurrentIndex(getattr(self, "tab_" + names[0].split()[0], 0))
        return layouts

    def gfx_path(self, file):
        return self.game() / "system/cfg/graphics.ini" if file == G else cfg_dir() / file

    def gfx_get(self, spec):
        return read_ini(self.gfx_path(spec[0])).get(spec[1], spec[2], fallback=str(spec[5]))

    def gfx_set(self, file, section, key, value):
        value = f"{value:g}" if isinstance(value, float) else str(value)
        if file != G:
            set_ini(cfg_dir() / file, {(section, key): value})
            if key == "SHADOW_MAP_SIZE": self.shadow_bias(value == "-1")
            return
        ini = self.gfx_path(G)  # edit in place so the game's comments survive
        if not ini.is_file(): raise RuntimeError("system/cfg/graphics.ini was not found.")
        if not Path(str(ini) + ".bak").exists(): shutil.copy2(ini, str(ini) + ".bak")
        text = ini.read_text(encoding="utf-8", errors="replace")
        text, found = re.subn(rf"(?m)^({key}[ \t]*=)[^;\r\n]*", lambda m: m.group(1) + value + " ", text)
        if not found:
            text, found = re.subn(rf"(?m)^\[{section}\].*$", lambda m: f"{m.group(0)}\n{key}={value}", text, count=1)
            if not found: text += f"\n[{section}]\n{key}={value}\n"
        ini.write_text(text, encoding="utf-8")

    def gfx_row(self, grid, row, spec):
        file, section, key, label, kind, default, extra = spec
        save = lambda v: self.guard(lambda: self.gfx_set(file, section, key, v))
        now = self.gfx_get(spec); grid.addWidget(QLabel(label), row, 0)
        if kind == "c":
            w = QCheckBox(); w.setChecked(now == "1"); w.toggled.connect(lambda on: save(int(on)))
        elif kind == "o":
            w = QComboBox()
            for text, value in extra: w.addItem(text, value)
            if w.findData(now) < 0: w.addItem(now, now)
            w.setCurrentIndex(w.findData(now)); w.currentIndexChanged.connect(lambda _, w=w: save(w.currentData()))
        else:
            decimal = isinstance(default, float); scale = 100 if decimal else 1
            w = QDoubleSpinBox() if decimal else QSpinBox(); w.setRange(*extra); w.setButtonSymbols(QAbstractSpinBox.NoButtons)
            w.setKeyboardTracking(False); w.setFixedWidth(120)
            try: value = float(now)
            except ValueError: value = default
            w.setValue(value if decimal else int(value))
            bar = QSlider(Qt.Horizontal); bar.setFixedWidth(320); grid.setColumnStretch(3, 1); top = 100000 if key == "RENDER_DISTANCE" else extra[1]
            bar.setRange(int(extra[0] * scale), int(top * scale)); bar.setValue(int(value * scale))
            bar.valueChanged.connect(lambda v: w.setValue(v / scale if decimal else v))
            w.valueChanged.connect(lambda v: (bar.blockSignals(True), bar.setValue(int(v * scale)), bar.blockSignals(False), save(v)))
            grid.addWidget(bar, row, 1); grid.addWidget(w, row, 2); return
        grid.addWidget(w, row, 1, 1, 2)

    def page_graphics(self, box):
        presets = Path.home() / "ac_manager_presets"
        def snapshot(path):
            out = configparser.ConfigParser(interpolation=None); out.optionxform = str
            for spec in ALL_GFX:
                name = f"{spec[0]}|{spec[1]}"
                if not out.has_section(name): out.add_section(name)
                out.set(name, spec[2], self.gfx_get(spec))
            with open(path, "w", encoding="utf-8") as f: out.write(f)
        def load(path):
            data, count = read_ini(Path(path)), 0
            known = {(x[0], x[1], x[2]) for x in ALL_GFX}
            for name in data.sections():
                file, section = name.split("|", 1) if "|" in name else (V, name)
                for key, value in data.items(name):
                    if (file, section, key) in known and value is not None: self.gfx_set(file, section, key, value); count += 1
            QMessageBox.information(self, APP_NAME, f"Loaded {count} settings."); self.show_page("Graphics")
        def save_preset():
            name, ok = QInputDialog.getText(self, "Save preset", "Preset name")
            name = re.sub(r"[^\w -]", "", name).strip()
            if ok and name: presets.mkdir(exist_ok=True); snapshot(presets / f"{name}.ini"); self.show_page("Graphics")
        def load_file():
            path, _ = QFileDialog.getOpenFileName(self, "Video preset", str(Path.home()), "INI (*.ini)")
            if path: load(path)
        def export():
            path, _ = QFileDialog.getSaveFileName(self, "Export video settings", str(Path.home() / "video_settings.ini"), "INI (*.ini)")
            if path: snapshot(path)
        def reset():
            if QMessageBox.question(self, APP_NAME, "Reset all graphics settings to defaults?") != QMessageBox.Yes: return
            for x in ALL_GFX:
                if x[0] == V: self.gfx_set(x[0], x[1], x[2], x[5])
            self.show_page("Graphics")
        bar = QHBoxLayout(); card(box).addLayout(bar)
        chosen = QComboBox(); chosen.addItem("Preset..."); chosen.addItems(sorted(p.stem for p in presets.glob("*.ini"))); bar.addWidget(chosen, 1)
        chosen.activated.connect(lambda i: i and self.guard(lambda: load(presets / f"{chosen.currentText()}.ini")))
        for text, job in (("Save preset", save_preset), ("Load file", load_file), ("Export", export), ("Reset defaults", reset)): self.button(bar, text, job)

        names = list(GFX); layouts = dict(zip(names, self.tabs(box, names)))
        display = layouts["Display"]
        fill = QPushButton("Auto-fill screen resolution"); fill.setObjectName("blue"); display.addWidget(fill)
        size = QComboBox(); size.addItems(["Custom", "960x540", "1280x720", "1600x720", "1600x900", "1920x1080", "2400x1080", "2560x1440"]); display.addWidget(size)
        line = QHBoxLayout(); display.addLayout(line); fields = []
        for spec in SIZE_SPECS:
            edit = QLineEdit(self.gfx_get(spec)); edit.setValidator(QIntValidator(1, 100000)); fields.append(edit)
            line.addWidget(QLabel(spec[3])); line.addWidget(edit)
        size.currentTextChanged.connect(lambda t: [f.setText(v) for f, v in zip(fields, t.split("x"))] if "x" in t else None)
        def apply_size():
            for spec, edit in zip(SIZE_SPECS, fields):
                if edit.text(): self.gfx_set(spec[0], spec[1], spec[2], int(edit.text()))
            QMessageBox.information(self, APP_NAME, "Resolution saved.")
        def autofill():
            screen = QApplication.primaryScreen(); area, ratio = screen.size(), screen.devicePixelRatio()
            for f, v in zip(fields, (area.width() * ratio, area.height() * ratio, screen.refreshRate() or 60)): f.setText(str(round(v)))
            apply_size()
        self.button(line, "Apply resolution", apply_size, True)
        fill.clicked.connect(lambda _=False: self.guard(autofill))
        for tab, rows in GFX.items():
            grid = QGridLayout(); layouts[tab].addLayout(grid)
            for i, spec in enumerate(rows): self.gfx_row(grid, i, spec)

        post = layouts["Post-processing"]; folder = self.game() / "system/cfg/ppfilters"
        grid = QGridLayout(); post.addLayout(grid)
        filters = sorted(p.stem for p in folder.glob("*.ini")) or ["default"]
        self.gfx_row(grid, 0, (V, "POST_PROCESS", "FILTER", "PP filter", "o", "default", [(n, n) for n in filters]))
        self.button(post, "Import PP filter (ZIP / INI)", self.import_ppfilter)

    def import_ppfilter(self):
        if not (self.game() / "acs.exe").is_file(): raise RuntimeError("Set the game folder first.")
        paths, _ = QFileDialog.getOpenFileNames(self, "Post-processing filter", "", "PP filters (*.zip *.ini)")
        if not paths: return
        target = self.game() / "system/cfg/ppfilters"; target.mkdir(parents=True, exist_ok=True); count = 0
        for path in map(Path, paths):
            if path.suffix.lower() == ".ini": shutil.copy2(path, target / path.name); count += 1; continue
            with zipfile.ZipFile(path) as package:
                files = [n for n in package.namelist() if not n.endswith("/")]
                inside = [n for n in files if "ppfilters/" in n.replace("\\", "/").lower()]
                for name in inside or [n for n in files if n.lower().endswith(".ini")]:
                    flat = name.replace("\\", "/")
                    relative = flat[flat.lower().index("ppfilters/") + 10:] if inside else Path(flat).name
                    dest = self._safe_member_path(target, relative); dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(package.read(name)); count += 1
        QMessageBox.information(self, APP_NAME, f"Imported {count} filter files."); self.show_page("Graphics")

    def page_controls(self, box):
        bindings, steering = self.tabs(box, ["Key Bindings", "Steering"])
        top = QGridLayout(); bindings.addLayout(top)
        self.quick(top, 0, "Input device", "controls.ini", "HEADER", "INPUT_METHOD", [("Keyboard", "KEYBOARD"), ("Gamepad", "X360"), ("Wheel", "WHEEL")], "KEYBOARD")
        bindings.addWidget(QLabel("Tap a box, then press a key. Esc cancels."))
        keys = QGridLayout(); bindings.addLayout(keys)
        arrows = [("Accelerate", "KEYBOARD", "GAS", "0x26"), ("Brake", "KEYBOARD", "BRAKE", "0x28"), ("Steer left", "KEYBOARD", "LEFT", "0x25"), ("Steer right", "KEYBOARD", "RIGHT", "0x27")]
        extra = (("Gear up", "GEARUP"), ("Gear down", "GEARDN"), ("Handbrake", "HANDBRAKE"), ("Headlights", "ACTION_HEADLIGHTS"), ("Flash headlights", "ACTION_HEADLIGHTS_FLASH"),
            ("Horn", "ACTION_HORN"), ("Change camera", "ACTION_CHANGE_CAMERA"), ("Look left", "GLANCELEFT"), ("Look right", "GLANCERIGHT"), ("Look back", "GLANCEBACK"), ("Starter", "STARTER"),
            ("DRS", "DRS"), ("KERS / push to pass", "KERS"), ("ABS up", "ABSUP"), ("ABS down", "ABSDN"), ("Traction control up", "TCUP"), ("Traction control down", "TCDN"),
            ("Turbo up", "TURBOUP"), ("Turbo down", "TURBODN"), ("Engine brake up", "ENGINE_BRAKE_UP"), ("Engine brake down", "ENGINE_BRAKE_DN"), ("Brake bias forward", "BALANCEUP"),
            ("Brake bias back", "BALANCEDN"), ("MGU-K delivery up", "MGUK_DELIVERY_UP"), ("MGU-K delivery down", "MGUK_DELIVERY_DN"), ("MGU-K recovery up", "MGUK_RECOVERY_UP"),
            ("MGU-K recovery down", "MGUK_RECOVERY_DN"), ("MGU-H mode", "MGUH_MODE"))
        binds = arrows + [(label, section, "KEY", "-1") for label, section in extra]
        for i, (label, sec, key, default) in enumerate(binds):
            keys.addWidget(QLabel(label), i // 2, (i % 2) * 2); keys.addWidget(KeyButton(cfg_dir() / "controls.ini", sec, key, default), i // 2, (i % 2) * 2 + 1)
        self.settings_rows(steering, PAGES["Controls"])

    def delete_csp(self):
        ask = QMessageBox.question(self, APP_NAME, "Delete CSP? This removes dwrite.dll and the whole extension folder, including CSP settings stored there.")
        if ask != QMessageBox.Yes: return
        (self.game() / "dwrite.dll").unlink(missing_ok=True)
        if (self.game() / "extension").is_dir(): shutil.rmtree(self.game() / "extension")
        self.show_page("CSP")

    def install_font_fix(self):
        if not (self.game() / "acs.exe").is_file(): raise RuntimeError("Set the game folder first.")
        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "fix_package/fonts/system"
        added = 0
        for relative in self.FIX_FONT_FILES:
            target, source = self.game() / relative, root / Path(relative).name
            if not source.is_file(): raise RuntimeError(f"Bundled font is missing: {source.name}")
            if target.is_file():
                if target.read_bytes() == source.read_bytes(): continue
                if not Path(str(target) + ".bak").exists(): shutil.copy2(target, str(target) + ".bak")
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source, target); added += 1
        return f"{added} installed, {len(self.FIX_FONT_FILES) - added} already there."

    def font_zip(self):
        if not (self.game() / "acs.exe").is_file(): raise RuntimeError("Set the game folder first.")
        path, _ = QFileDialog.getOpenFileName(self, "Font ZIP", "", "ZIP (*.zip)")
        if not path: return
        target = self.game() / "content/fonts/system"; target.mkdir(parents=True, exist_ok=True); count = 0
        with zipfile.ZipFile(path) as package:
            for name in package.namelist():
                if name.lower().endswith(".ttf"):
                    (target / Path(name.replace("\\", "/")).name).write_bytes(package.read(name)); count += 1
        QMessageBox.information(self, APP_NAME, f"Installed {count} fonts.")

    def do_import(self):
        self.guard(self.import_mods)

    def refresh_contents(self, *args):
        self.show_page(self.names[self.stack.currentIndex()]); self.refresh_nav()

    def refresh_apps(self, *args):
        pass

    def detect_proton_version(self):
            """Return a Proton version only when the runtime exposes a recognizable value."""
            candidates = [
                os.environ.get("PROTON_VERSION", ""),
                os.environ.get("STEAM_COMPAT_TOOL_NAME", ""),
                os.environ.get("STEAM_COMPAT_TOOL_PATHS", ""),
                os.environ.get("PROTON_PATH", ""),
            ]
            combined = " ".join(value for value in candidates if value)
            match = re.search(r"proton[\s_-]*(\d+(?:\.\d+)+)", combined, re.IGNORECASE)
            if not match:
                return "Unable to detect", False
            arm64ec = "arm64ec" in combined.lower() or os.environ.get("PROTON_ARM64EC", "").lower() in ("1", "true", "yes")
            return match.group(1), arm64ec

    @staticmethod
    def _read_u16(data, offset):
            if offset < 0 or offset + 2 > len(data):
                return 0
            return struct.unpack_from("<H", data, offset)[0]

    @staticmethod
    def _read_u32(data, offset):
            if offset < 0 or offset + 4 > len(data):
                return 0
            return struct.unpack_from("<I", data, offset)[0]

    @classmethod
    def _pdb_streams(cls, data):
            """Read MSF 7.0 PDB streams, following the same layout as the original C++ fix."""
            if len(data) < 56 or data[:24] != b"Microsoft C/C++ MSF 7.00":
                raise ValueError("acs.pdb is not a supported MSF 7.0 PDB file.")
            block_size = cls._read_u32(data, 32)
            directory_size = cls._read_u32(data, 44)
            block_map = cls._read_u32(data, 52) * block_size
            if block_size < 512 or block_size > 65536 or directory_size > len(data):
                raise ValueError("The PDB stream directory is invalid.")
            if block_map + 4 > len(data):
                raise ValueError("The PDB block map is truncated.")

            def gather(block_ids, size):
                output = bytearray()
                for block_id in block_ids:
                    offset = block_id * block_size
                    amount = min(block_size, size - len(output))
                    if amount <= 0:
                        break
                    if offset < 0 or offset + amount > len(data):
                        raise ValueError("The PDB references a block outside the file.")
                    output.extend(data[offset:offset + amount])
                if len(output) != size:
                    raise ValueError("The PDB stream is incomplete.")
                return bytes(output)

            directory_block_count = (directory_size + block_size - 1) // block_size
            directory_blocks = [cls._read_u32(data, block_map + i * 4) for i in range(directory_block_count)]
            directory = gather(directory_blocks, directory_size)
            stream_count = cls._read_u32(directory, 0)
            if not stream_count or stream_count > 65535 or 4 + stream_count * 4 > len(directory):
                raise ValueError("The PDB stream count is invalid.")
            sizes = [cls._read_u32(directory, 4 + i * 4) for i in range(stream_count)]
            cursor = 4 + stream_count * 4
            streams = []
            for size in sizes:
                if size == 0xFFFFFFFF:
                    streams.append(b"")
                    continue
                block_count = (size + block_size - 1) // block_size
                if cursor + block_count * 4 > len(directory):
                    raise ValueError("The PDB stream block list is truncated.")
                blocks = [cls._read_u32(directory, cursor + i * 4) for i in range(block_count)]
                cursor += block_count * 4
                streams.append(gather(blocks, size))
            return streams, block_size

    @classmethod
    def _make_public_symbol_table(cls, pdb_path, output_path):
            data = Path(pdb_path).read_bytes()
            streams, _ = cls._pdb_streams(data)
            if len(streams) <= 3 or len(streams[1]) < 28 or len(streams[3]) < 64:
                raise ValueError("The PDB is missing its information or DBI stream.")
            info, dbi = streams[1], streams[3]
            guid = info[12:28].hex()
            optional_size = 64 + sum(cls._read_u32(dbi, offset) for offset in (24, 28, 32, 36, 40, 52))
            section_stream_index = cls._read_u16(dbi, optional_size + 10)
            symbol_stream_index = cls._read_u16(dbi, 20)
            if section_stream_index >= len(streams) or symbol_stream_index >= len(streams):
                raise ValueError("The PDB references a missing symbol or section stream.")
            sections = streams[section_stream_index]
            symbols = streams[symbol_stream_index]
            if not sections or not symbols:
                raise ValueError("The PDB public-symbol streams are empty.")

            lines = [guid]
            found = 0
            position = 0
            while position + 4 <= len(symbols):
                record_length = cls._read_u16(symbols, position)
                record_end = position + 2 + record_length
                if record_length < 2 or record_end > len(symbols):
                    break
                record_kind = cls._read_u16(symbols, position + 2)
                if record_kind == 0x110E and record_length > 12:
                    segment = cls._read_u16(symbols, position + 12)
                    if segment and segment * 40 <= len(sections):
                        section_base = cls._read_u32(sections, (segment - 1) * 40 + 12)
                        symbol_offset = cls._read_u32(symbols, position + 8)
                        flags = cls._read_u32(symbols, position + 4)
                        name_bytes = symbols[position + 14:record_end].split(b"\0", 1)[0]
                        name = name_bytes.decode("utf-8", errors="replace")
                        if name:
                            lines.append(f"{section_base + symbol_offset:x} {1 if flags & 2 else 0} {name}")
                            found += 1
                position = record_end
            if found <= 1000:
                raise ValueError(f"Only {found} public symbols were found; the fix requires more than 1000.")
            output_path = Path(output_path)
            temp_path = output_path.with_suffix(output_path.suffix + ".tmp")
            temp_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            temp_path.replace(output_path)
            return guid, found

    @staticmethod
    def _fix_package_dll():
            candidates = []
            if getattr(sys, "_MEIPASS", None):
                candidates.append(Path(sys._MEIPASS) / "fix_package" / "dbghelp.dll")
            candidates.append(Path(sys.executable).resolve().parent / "fix_package" / "dbghelp.dll")
            candidates.append(Path(__file__).resolve().parent / "fix_package" / "dbghelp.dll")
            for candidate in candidates:
                if candidate.is_file():
                    return candidate
            return None

    @staticmethod
    def _fix_package_fonts():
        return {}  # fonts are installed by install_font_fix

    @staticmethod
    def _windows_system_dbghelp():
            if os.name != "nt":
                raise RuntimeError("The compatibility installer must run inside the Windows/Wine runtime.")
            buffer = ctypes.create_unicode_buffer(32768)
            length = ctypes.windll.kernel32.GetSystemDirectoryW(buffer, len(buffer))
            if not length or length >= len(buffer):
                raise RuntimeError("Could not locate the active Wine/Windows system directory.")
            source = Path(buffer.value) / "dbghelp.dll"
            if not source.is_file():
                raise RuntimeError(f"The runtime's original dbghelp.dll was not found: {source}")
            return source

    @staticmethod
    def _pe_machine(path):
            with Path(path).open("rb") as stream:
                if stream.read(2) != b"MZ":
                    raise ValueError(f"Not a Windows PE file: {path}")
                stream.seek(0x3C)
                raw = stream.read(4)
                if len(raw) != 4:
                    raise ValueError("Invalid PE header.")
                pe_offset = struct.unpack("<I", raw)[0]
                stream.seek(pe_offset)
                if stream.read(4) != b"PE\0\0":
                    raise ValueError("Invalid PE signature.")
                machine = stream.read(2)
                if len(machine) != 2:
                    raise ValueError("Invalid PE machine header.")
                return struct.unpack("<H", machine)[0]

    @staticmethod
    def _registry_snapshot():
            try:
                import winreg
            except ImportError as exc:
                raise RuntimeError("Windows registry access is unavailable in this runtime.") from exc
            snapshot = {"key_existed": False, "values": {}}
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ACContentManager.WINE_OVERRIDE_KEY, 0, winreg.KEY_READ) as key:
                    snapshot["key_existed"] = True
                    for name in ("dbghelp", "dwrite"):
                        try:
                            value, value_type = winreg.QueryValueEx(key, name)
                            if isinstance(value, bytes):
                                value = {"bytes_b64": base64.b64encode(value).decode("ascii")}
                            snapshot["values"][name] = {"value": value, "type": value_type}
                        except FileNotFoundError:
                            snapshot["values"][name] = None
            except FileNotFoundError:
                pass
            return snapshot

    @staticmethod
    def _restore_registry(snapshot):
            import winreg
            path = ACContentManager.WINE_OVERRIDE_KEY
            values = snapshot.get("values", {})
            if snapshot.get("key_existed") or any(item is not None for item in values.values()):
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
                    for name in ("dbghelp", "dwrite"):
                        item = values.get(name)
                        if item is None:
                            try:
                                winreg.DeleteValue(key, name)
                            except FileNotFoundError:
                                pass
                        else:
                            value = item["value"]
                            if isinstance(value, dict) and "bytes_b64" in value:
                                value = base64.b64decode(value["bytes_b64"])
                            winreg.SetValueEx(key, name, 0, item["type"], value)
            else:
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
                        for name in ("dbghelp", "dwrite"):
                            try:
                                winreg.DeleteValue(key, name)
                            except FileNotFoundError:
                                pass
                except FileNotFoundError:
                    pass

    def _fix_state_path(self):
            return Path(self.ac_root) / self.FIX_STATE_NAME

    def _fix_is_installed(self):
            state = self._fix_state_path()
            if not state.is_file():
                return False
            try:
                payload = json.loads(state.read_text(encoding="utf-8"))
                managed = payload.get("managed_files") or self.FIX_CORE_FILES
                return payload.get("managed_by") == APP_NAME and all((Path(self.ac_root) / name).is_file() for name in managed)
            except Exception:
                return False

    def install_compatibility_fix(self):
            if not self.ac_root:
                raise RuntimeError("Set the Assetto Corsa game folder first.")
            game = Path(self.ac_root).resolve()
            if not (game / "acs.exe").is_file():
                raise RuntimeError("acs.exe was not found in the selected game folder.")
            if self._fix_is_installed():
                return "Already installed."
            if self._fix_state_path().exists():
                self.undo_compatibility_fix()  # half-removed install: restore, then reinstall
            proxy = self._fix_package_dll()
            if proxy is None:
                raise RuntimeError("The compiled fix proxy is missing. Build/package fix_package\\dbghelp.dll with the included Windows build workflow first.")
            if self._pe_machine(game / "acs.exe") != 0x8664 or self._pe_machine(proxy) != 0x8664:
                raise RuntimeError("This fix package is x64-only. Both acs.exe and the proxy DLL must be 64-bit x86-64 PE files.")
            system_dbghelp = self._windows_system_dbghelp()
            packaged_fonts = self._fix_package_fonts()
            backup = game / self.FIX_BACKUP_NAME
            if backup.exists():  # keep a leftover backup instead of refusing
                n = 1
                while (game / f"{self.FIX_BACKUP_NAME}.old{n}").exists(): n += 1
                backup.rename(game / f"{self.FIX_BACKUP_NAME}.old{n}")

            generated_table = game / ".acs.publics.tsv.generated"
            registry_snapshot = self._registry_snapshot()
            guid, count = self._make_public_symbol_table(game / "acs.pdb", generated_table)
            state = {
                "managed_by": APP_NAME,
                "format": 2,
                "pdb_guid": guid,
                "symbol_count": count,
                "managed_files": list(self.FIX_FILES),
                "files_backed_up": [],
                "registry": registry_snapshot,
            }
            originals = {f for f in self.FIX_FILES if (game / f).exists()}
            backup.mkdir(parents=True, exist_ok=False)
            state_temp = self._fix_state_path().with_suffix(".tmp")
            try:
                for filename in self.FIX_FILES:
                    existing = game / filename
                    if existing.exists():
                        backup_path = backup / filename
                        backup_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(existing, backup_path)
                        state["files_backed_up"].append(filename)
                state_temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
                state_temp.replace(self._fix_state_path())
                shutil.copy2(system_dbghelp, game / "dbghelp_wine.dll")
                shutil.copy2(proxy, game / "dbghelp.dll")
                # Commit the verified table only after the original table has been backed up.
                first_line = generated_table.read_text(encoding="utf-8").splitlines()[0]
                if first_line != guid:
                    raise RuntimeError("Generated PDB GUID verification failed.")
                generated_table.replace(game / "acs.publics.tsv")
                # CSP fallback fonts belong inside the game's content/fonts/system folder.
                for relative, source in packaged_fonts.items():
                    destination = game / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
                import winreg
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self.WINE_OVERRIDE_KEY, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.SetValueEx(key, "dbghelp", 0, winreg.REG_SZ, "native,builtin")
                    winreg.SetValueEx(key, "dwrite", 0, winreg.REG_SZ, "native,builtin")
            except Exception:
                try:
                    self._restore_registry(state["registry"])
                except Exception:
                    pass
                for filename in self.FIX_FILES:
                    current = game / filename
                    saved = backup / filename
                    if current.exists() and (filename not in originals or saved.exists()):
                        current.unlink()
                    if saved.exists():
                        shutil.copy2(saved, current)
                try:
                    self._fix_state_path().unlink(missing_ok=True)
                    state_temp.unlink(missing_ok=True)
                    generated_table.unlink(missing_ok=True)
                except Exception:
                    pass
                shutil.rmtree(backup, ignore_errors=True)
                raise
            return f"Compatibility fix installed. Generated {count:,} public symbols for PDB GUID {guid}. Restart Assetto Corsa before testing CSP."

    def undo_compatibility_fix(self):
            if not self.ac_root:
                raise RuntimeError("Set the Assetto Corsa game folder first.")
            game = Path(self.ac_root).resolve()
            state_path = self._fix_state_path()
            backup = game / self.FIX_BACKUP_NAME
            if not state_path.is_file():
                if (game / "acs.publics.tsv").exists() or (game / "dbghelp.dll").exists():
                    raise RuntimeError("A possible legacy/manual fix was found, but this manager has no backup record for it. Nothing was deleted to avoid losing the original files or registry settings.")
                raise RuntimeError("No compatibility fix installed by this manager was found.")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("managed_by") != APP_NAME or state.get("format") not in (1, 2):
                raise RuntimeError("The fix backup record is not recognized. No files were changed.")
            managed_files = state.get("managed_files") or self.FIX_CORE_FILES
            for filename in managed_files:
                current = game / filename
                if current.exists():
                    current.unlink()
                saved = backup / filename
                if filename in state.get("files_backed_up", []) and saved.is_file():
                    current.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(saved, current)
            self._restore_registry(state.get("registry", {}))
            state_path.unlink()
            shutil.rmtree(backup, ignore_errors=True)
            return "Compatibility fix removed. Original files and Wine registry overrides were restored."

    @staticmethod
    def _safe_member_path(root: Path, member_name: str) -> Path:
            # Reject absolute paths, drive paths, and traversal before extraction.
            normalized = member_name.replace("\\", "/")
            candidate = Path(normalized)
            if candidate.is_absolute() or re.match(r"^[A-Za-z]:", normalized):
                raise ValueError(f"Unsafe archive path: {member_name}")
            destination = (root / candidate).resolve()
            base = root.resolve()
            if destination != base and base not in destination.parents:
                raise ValueError(f"Unsafe archive path: {member_name}")
            return destination

    def _extract_archive_safely(self, archive: Path, destination: Path):
            suffix = archive.suffix.lower()
            if suffix == ".zip":
                with zipfile.ZipFile(archive) as zf:
                    for info in zf.infolist():
                        target = self._safe_member_path(destination, info.filename)
                        if info.is_dir():
                            target.mkdir(parents=True, exist_ok=True)
                        else:
                            target.parent.mkdir(parents=True, exist_ok=True)
                            with zf.open(info) as source, target.open("wb") as output:
                                shutil.copyfileobj(source, output)
                return
            if suffix == ".7z":
                try:
                    import py7zr
                except ImportError as exc:
                    raise RuntimeError("7z support needs py7zr. Install it with: pip install py7zr") from exc
                with py7zr.SevenZipFile(archive, mode="r") as zf:
                    for name in zf.getnames():
                        self._safe_member_path(destination, name)
                    zf.extractall(path=destination)
                return
            if suffix == ".rar":
                try:
                    import rarfile
                except ImportError as exc:
                    raise RuntimeError("RAR support needs rarfile and an available UnRAR/bsdtar backend.") from exc
                with rarfile.RarFile(archive) as rf:
                    for info in rf.infolist():
                        self._safe_member_path(destination, info.filename)
                    rf.extractall(path=destination)
                return
            raise RuntimeError("Choose a ZIP, 7Z, or RAR archive.")

    @staticmethod
    def _classify_mod_roots(staging: Path):
            """Find likely mod roots from their contents, not from the archive filename."""
            found = []
            for folder, dirs, files in os.walk(staging):
                current = Path(folder)
                lower_files = {name.lower() for name in files}
                rel_parts = [part.lower() for part in current.relative_to(staging).parts]
                if "content" in rel_parts and "cars" in rel_parts:
                    category = "Cars"
                elif "content" in rel_parts and "tracks" in rel_parts:
                    category = "Tracks"
                elif "apps" in rel_parts and "lua" in rel_parts:
                    category = "Lua Apps"
                elif "apps" in rel_parts and "python" in rel_parts:
                    category = "Python Apps"
                elif ("ui_car.json" in lower_files or
                      (any(name.endswith(".kn5") for name in lower_files) and
                       ("data.acd" in lower_files or "sfx" in dirs or "ui" in dirs))):
                    category = "Cars"
                elif ("ui_track.json" in lower_files or
                      ("models.ini" in lower_files and any(name.endswith(".kn5") for name in lower_files))):
                    category = "Tracks"
                elif any(name.endswith(".lua") for name in lower_files) and (
                        "manifest.ini" in lower_files or "app.lua" in lower_files or "info.lua" in lower_files):
                    category = "Lua Apps"
                elif any(name.endswith(".py") for name in lower_files) and (
                        "manifest.ini" in lower_files or "app.py" in lower_files):
                    category = "Python Apps"
                else:
                    continue
                # A UI metadata file lives one level below its car/track root.
                candidate = current.parent if current.name.lower() == "ui" and category in ("Cars", "Tracks") else current
                # Prefer a concrete mod folder, not the broad content/apps container.
                if candidate != staging and candidate.name.lower() not in ("content", "cars", "tracks", "apps", "lua", "python"):
                    found.append((category, candidate))
            # De-duplicate nested detections, retaining the shallowest valid root per category.
            result = []
            for category, folder in sorted(found, key=lambda item: len(item[1].parts)):
                if not any(cat == category and (folder == parent or parent in folder.parents) for cat, parent in result):
                    result.append((category, folder))
            return result

    def _install_mod_folder(self, category, source_folder):
            if category == "Cars":
                destination = Path(self.ac_root) / "content" / "cars"
            elif category == "Tracks":
                destination = Path(self.ac_root) / "content" / "tracks"
            elif category == "Lua Apps":
                destination = Path(self.ac_root) / "apps" / "lua"
            else:
                destination = Path(self.ac_root) / "apps" / "python"
            destination.mkdir(parents=True, exist_ok=True)
            target = destination / source_folder.name
            if target.exists():
                answer = QMessageBox.question(
                    self, "Replace existing mod?",
                    f"{target.name} already exists in {destination}.\nReplace its files?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                )
                if answer != QMessageBox.Yes:
                    return False
            # Copy to a sibling staging directory first, then merge only after validation.
            temp_target = destination / (source_folder.name + ".import_tmp")
            if temp_target.exists():
                shutil.rmtree(temp_target)
            shutil.copytree(source_folder, temp_target)
            backup_target = destination / (source_folder.name + ".import_backup")
            if backup_target.exists():
                shutil.rmtree(backup_target)
            moved_old = False
            try:
                if target.exists():
                    target.rename(backup_target)
                    moved_old = True
                temp_target.rename(target)
                if moved_old:
                    shutil.rmtree(backup_target, ignore_errors=True)
                return True
            except Exception:
                if target.exists():
                    shutil.rmtree(target, ignore_errors=True)
                if moved_old and backup_target.exists():
                    backup_target.rename(target)
                raise

    def import_mods(self):
            if not self.ac_root:
                QMessageBox.information(self, "Import Mods", "Set your Assetto Corsa folder first.")
                return
            files, _ = QFileDialog.getOpenFileNames(
                self, "Select mod archives", str(Path.home()),
                "Mod archives (*.zip *.7z *.rar);;All files (*.*)"
            )
            if not files:
                return

            installed, skipped, errors = [], [], []
            for filename in files:
                archive = Path(filename)
                try:
                    with tempfile.TemporaryDirectory(prefix="acm_mod_") as temp_name:
                        staging = Path(temp_name)
                        self._extract_archive_safely(archive, staging)
                        candidates = self._classify_mod_roots(staging)
                        if not candidates:
                            errors.append(f"{archive.name}: couldn't identify a car, track, or app from its contents.")
                            continue
                        for category, source_folder in candidates:
                            answer = QMessageBox.question(
                                self, "Confirm detected mod",
                                f"Archive: {archive.name}\nDetected: {category}\nFolder: {source_folder.name}\nInstall to the matching Assetto Corsa folder?",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                            )
                            if answer != QMessageBox.Yes:
                                skipped.append(f"{archive.name} ({category})")
                                continue
                            if self._install_mod_folder(category, source_folder):
                                installed.append(f"{source_folder.name} → {category}")
                            else:
                                skipped.append(f"{source_folder.name} ({category})")
                except Exception as exc:
                    errors.append(f"{archive.name}: {exc}")

            self.refresh_contents()
            for kind in ("Python", "Lua"):
                if hasattr(self, "app_lists"):
                    self.refresh_apps(kind)
            summary = f"Installed: {len(installed)}\nSkipped: {len(skipped)}\nErrors: {len(errors)}"
            if installed:
                summary += "\n\nInstalled mods:\n" + "\n".join(installed[:12])
            if skipped:
                summary += "\n\nSkipped:\n" + "\n".join(skipped[:8])
            if errors:
                summary += "\n\nIssues:\n" + "\n".join(errors[:8])
            QMessageBox.information(self, "Mod import results", summary)

def main():
    app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(STYLE)
    try: scope_csp_override(False)
    except OSError: pass
    window = ACContentManager(); window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
