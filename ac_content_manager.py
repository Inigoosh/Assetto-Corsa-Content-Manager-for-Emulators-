from __future__ import annotations
import sys
if "--session-watcher" in sys.argv[1:]:
    from session_watcher import main as _watch
    raise SystemExit(_watch([a for a in sys.argv[1:] if a != "--session-watcher"]))
import functools
from PySide6.QtGui import QImageReader, QRegion
from PySide6.QtCore import QRectF, QSize, QUrl
from PySide6.QtGui import QPainter, QPainterPath, QShortcut, QKeySequence
import platform, time, traceback
import base64, configparser, ctypes, io, json, os, re, shutil, struct, subprocess, sys, tempfile, threading, urllib.request, zipfile
from pathlib import Path
from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QColor, QPixmap, QIntValidator, QConicalGradient, QRadialGradient
from PySide6.QtCore import qInstallMessageHandler, QAbstractAnimation, QEasingCurve, QObject, QPoint, QPointF, QVariantAnimation
import math
import track_skins
from PySide6.QtWidgets import *

APP_NAME = "Assetto Corsa Content Manager"
STYLE = """QWidget{background:transparent;color:#e8e8e8;font-size:17px}
QLabel,QCheckBox{background:transparent} QFrame#card,QFrame#card QWidget#in{background:transparent} QFrame#card{background:rgba(255,255,255,14);border:1px solid rgba(255,255,255,28);border-radius:10px}
QFrame#side{background:transparent;border-right:1px solid rgba(255,255,255,28)}
QPushButton{background:rgba(255,255,255,18);border:1px solid rgba(255,255,255,40);border-radius:10px;padding:12px 18px} QPushButton:hover{border-color:#c62f25}
QPushButton#mode{padding:8px 4px;font-weight:bold} QPushButton#mode:checked{border:2px solid #c62f25;background:#3a1715}
QPushButton#nav{background:rgba(255,255,255,12);border:1px solid rgba(255,255,255,40);border-radius:6px;text-align:left;padding:10px 16px}
QPushButton#nav:checked,QPushButton#blue{background:#c62f25;border:0;font-weight:bold}
QPushButton#launch{background:#c62f25;font-size:20px;font-weight:bold;padding:11px}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QListWidget{background:rgba(255,255,255,18);border:1px solid rgba(255,255,255,40);border-radius:10px;padding:7px}
QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus{border-color:#c62f25}
QListWidget::item{padding:8px 6px} QFrame#opt{background:rgba(255,255,255,18);border-radius:10px} QListWidget#mods::item{background:rgba(255,255,255,18);border-radius:10px} QListWidget#mods::item:selected{background:#c62f25} QListWidget::indicator{width:18px;height:18px;margin-right:10px;border:2px solid #8a8a98;border-radius:4px;background:transparent}
QListWidget::indicator:checked{background:#c62f25;border-color:#ffffff} QListWidget::indicator:disabled{background:#4a4a55;border-color:#6a6a78} QListWidget::item:selected{background:#c62f25}
QSlider{background:transparent} QSlider::groove:horizontal{height:6px;background:rgba(255,255,255,40);border-radius:3px}
QSlider::sub-page:horizontal{background:#c62f25} QSlider::handle:horizontal{background:#fff;width:18px;height:18px;margin:-6px 0;border-radius:9px}
QScrollArea{border:0} QSplitter::handle:horizontal{background:rgba(255,255,255,45);margin:0 4px;border-radius:2px} QWidget#row,QWidget#row QCheckBox,QWidget#row QLabel{background:transparent}  QTabWidget::pane{border:0} QTabBar{background:transparent}
QTabBar::tab{background:rgba(255,255,255,18);border:1px solid rgba(255,255,255,40);border-radius:10px;padding:10px 22px;margin:0 6px 10px 0} QTabBar::tab:selected{background:#c62f25;border-color:#c62f25;font-weight:bold}
QCheckBox::indicator{width:20px;height:20px;border:2px solid #6a6a78;border-radius:5px} QCheckBox::indicator:checked{background:#c62f25;border-color:#ffffff} QScrollBar:vertical{background:transparent;width:18px} QScrollBar::handle:vertical{background:rgba(255,255,255,40);border-radius:5px;min-height:30px}
QScrollBar::add-line,QScrollBar::sub-line{height:0}
QMainWindow,QDialog{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #2a3340,stop:0.45 #171b22,stop:1 #0e1014)}
QComboBox QAbstractItemView,QMenu,QToolTip{background:#232a34;color:#e8e8e8;selection-background-color:#c62f25}"""

SUBTITLES = {"Home":"","Contents":"Browse installed cars and tracks.","Fix":"Proton and font fixes.",
 "Graphics":"Adjust display, details, effects and mirrors. Type any value.","Controls":"Steering response.","Assists":"Driving aids for your next session.",
 "Audio":"Game audio levels.","Apps":"Installed Lua and Python apps.","CSP":"Install Custom Shaders Patch.","CSP Settings":"Edit, save and import CSP settings.","Settings":"App options and logs."}

LOG = []

def log(text):
    LOG.append(f"{time.strftime('%H:%M:%S')} {text}"); del LOG[:-500]

def log_crash(kind, value, trace):
    log("".join(traceback.format_exception(kind, value, trace))); sys.__excepthook__(kind, value, trace)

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

ACCENTS = {"Red": "#c62f25", "Blue": "#1f6fd1", "Green": "#23884a", "Orange": "#d9661a", "Purple": "#7b45c4", "Pink": "#c4306f", "Teal": "#128a8a"}
VERSIONS = ["0.2.11", "0.3.1", "0.3.0", "0.2.10", "0.2.9", "0.2.8", "0.2.7", "0.2.4", "0.1.79"]
CSP_NOTES = {"0.2.11": ("Recommended", "The stable pick"), "0.3.1": ("Latest, untested", "Newest release"),
    "0.3.0": ("Buggy", "Marked as having bugs"), "0.2.10": ("Buggy", "Marked as having bugs"), "0.2.9": ("Buggy", "Marked as having bugs"),
    "0.2.8": ("Buggy", "Marked as having bugs"), "0.2.7": ("Untested", "Not confirmed as stable")}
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

MORE = {"Graphics": [('video.ini', 'VIDEO', 'AAQUALITY', 'AA quality', 0, 8, 0), ('video.ini', 'VIDEO', 'FPS_CAP_MS', 'Frame cap (ms per frame, 0 = off)', 0.0, 50.0, 0.0), ('video.ini', 'VIDEO', 'DISABLE_LEGACY_HDR', 'Disable legacy HDR', 0, 1, 0), ('video.ini', 'EFFECTS', 'RENDER_SMOKE_IN_MIRROR', 'Smoke in mirrors', 0, 1, 0)],
 "Controls": [('controls.ini', 'ADVANCED', 'COMBINE_WITH_KEYBOARD_CONTROL', 'Combine with keyboard (0/1)', 0, 1, 0), ('controls.ini', 'STEER', 'JOY', 'Wheel device number', -1, 15, -1), ('controls.ini', 'STEER', 'AXLE', 'Steering axis', -1, 31, -1), ('controls.ini', 'STEER', 'DEBOUNCING_MS', 'Button debounce (ms)', 0, 500, 50), ('controls.ini', 'FF_TWEAKS', 'MIN_FF', 'Minimum force', 0.0, 0.5, 0.05), ('controls.ini', 'FF_TWEAKS', 'CENTER_BOOST_GAIN', 'Centre boost gain', 0.0, 1.0, 0.0), ('controls.ini', 'FF_TWEAKS', 'CENTER_BOOST_RANGE', 'Centre boost range', 0.0, 1.0, 0.1), ('controls.ini', 'FF_ENHANCEMENT', 'CURBS', 'Kerb effect', 0.0, 2.0, 0.4), ('controls.ini', 'FF_ENHANCEMENT', 'ROAD', 'Road effect', 0.0, 2.0, 0.5), ('controls.ini', 'FF_ENHANCEMENT', 'SLIPS', 'Slip effect', 0.0, 2.0, 0.0), ('controls.ini', 'FF_ENHANCEMENT', 'ABS', 'ABS effect', 0.0, 2.0, 0.21), ('controls.ini', 'FF_ENHANCEMENT_2', 'UNDERSTEER', 'Understeer effect (0/1)', 0, 1, 0), ('controls.ini', 'FF_SKIP_STEPS', 'VALUE', 'Force feedback skip steps', 0, 8, 0), ('controls.ini', 'THROTTLE', 'JOY', 'Throttle device', -1, 15, -1), ('controls.ini', 'THROTTLE', 'AXLE', 'Throttle axis', -1, 31, -1), ('controls.ini', 'THROTTLE', 'MIN', 'Throttle axis min', -1.0, 1.0, -1.0), ('controls.ini', 'THROTTLE', 'MAX', 'Throttle axis max', -1.0, 1.0, 1.0), ('controls.ini', 'BRAKES', 'JOY', 'Brake device', -1, 15, -1), ('controls.ini', 'BRAKES', 'AXLE', 'Brake axis', -1, 31, -1), ('controls.ini', 'BRAKES', 'MIN', 'Brake axis min', -1.0, 1.0, -1.0), ('controls.ini', 'BRAKES', 'MAX', 'Brake axis max', -1.0, 1.0, 1.0), ('controls.ini', 'CLUTCH', 'JOY', 'Clutch device', -1, 15, -1), ('controls.ini', 'CLUTCH', 'AXLE', 'Clutch axis', -1, 31, -1), ('controls.ini', 'CLUTCH', 'MIN', 'Clutch axis min', -1.0, 1.0, -1.0), ('controls.ini', 'CLUTCH', 'MAX', 'Clutch axis max', -1.0, 1.0, 1.0), ('controls.ini', 'HANDBRAKE', 'JOY', 'Handbrake device', -1, 15, -1), ('controls.ini', 'HANDBRAKE', 'AXLE', 'Handbrake axis', -1, 31, -1), ('controls.ini', 'HANDBRAKE', 'MIN', 'Handbrake axis min', -1.0, 1.0, -1.0), ('controls.ini', 'HANDBRAKE', 'MAX', 'Handbrake axis max', -1.0, 1.0, 1.0), ('controls.ini', 'BRAKES', 'GAMMA', 'Brake gamma', 1.0, 4.0, 2.4), ('controls.ini', 'SHIFTER', 'ACTIVE', 'H-shifter on (0/1)', 0, 1, 0), ('controls.ini', 'SHIFTER', 'JOY', 'Shifter device', -1, 15, -1), ('controls.ini', 'SHIFTER', 'GEAR_1', 'Gear 1 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_2', 'Gear 2 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_3', 'Gear 3 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_4', 'Gear 4 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_5', 'Gear 5 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_6', 'Gear 6 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_7', 'Gear 7 button', -1, 128, -1), ('controls.ini', 'SHIFTER', 'GEAR_R', 'Gear R button', -1, 128, -1), ('controls.ini', 'GEARUP', 'JOY', 'Gear up wheel device', -1, 15, -1), ('controls.ini', 'GEARUP', 'BUTTON', 'Gear up wheel button', -1, 128, -1), ('controls.ini', 'GEARDN', 'JOY', 'Gear down wheel device', -1, 15, -1), ('controls.ini', 'GEARDN', 'BUTTON', 'Gear down wheel button', -1, 128, -1), ('controls.ini', 'HANDBRAKE', 'JOY', 'Handbrake wheel device', -1, 15, -1), ('controls.ini', 'HANDBRAKE', 'BUTTON', 'Handbrake wheel button', -1, 128, -1), ('controls.ini', 'DRS', 'JOY', 'DRS wheel device', -1, 15, -1), ('controls.ini', 'DRS', 'BUTTON', 'DRS wheel button', -1, 128, -1), ('controls.ini', 'KERS', 'JOY', 'KERS wheel device', -1, 15, -1), ('controls.ini', 'KERS', 'BUTTON', 'KERS wheel button', -1, 128, -1), ('controls.ini', 'BALANCEUP', 'JOY', 'Brake bias forward wheel device', -1, 15, -1), ('controls.ini', 'BALANCEUP', 'BUTTON', 'Brake bias forward wheel button', -1, 128, -1), ('controls.ini', 'BALANCEDN', 'JOY', 'Brake bias back wheel device', -1, 15, -1), ('controls.ini', 'BALANCEDN', 'BUTTON', 'Brake bias back wheel button', -1, 128, -1), ('controls.ini', 'STARTER', 'JOY', 'Starter wheel device', -1, 15, -1), ('controls.ini', 'STARTER', 'BUTTON', 'Starter wheel button', -1, 128, -1), ('controls.ini', 'ACTION_HEADLIGHTS', 'JOY', 'Headlights wheel device', -1, 15, -1), ('controls.ini', 'ACTION_HEADLIGHTS', 'BUTTON', 'Headlights wheel button', -1, 128, -1), ('controls.ini', 'ACTION_HORN', 'JOY', 'Horn wheel device', -1, 15, -1), ('controls.ini', 'ACTION_HORN', 'BUTTON', 'Horn wheel button', -1, 128, -1), ('controls.ini', 'ACTION_CHANGE_CAMERA', 'JOY', 'Camera wheel device', -1, 15, -1), ('controls.ini', 'ACTION_CHANGE_CAMERA', 'BUTTON', 'Camera wheel button', -1, 128, -1), ('controls.ini', 'GLANCELEFT', 'JOY', 'Look left wheel device', -1, 15, -1), ('controls.ini', 'GLANCELEFT', 'BUTTON', 'Look left wheel button', -1, 128, -1), ('controls.ini', 'GLANCERIGHT', 'JOY', 'Look right wheel device', -1, 15, -1), ('controls.ini', 'GLANCERIGHT', 'BUTTON', 'Look right wheel button', -1, 128, -1), ('controls.ini', 'GLANCEBACK', 'JOY', 'Look back wheel device', -1, 15, -1), ('controls.ini', 'GLANCEBACK', 'BUTTON', 'Look back wheel button', -1, 128, -1), ('controls.ini', 'ACTION_CELEBRATE', 'JOY', 'Celebrate wheel device', -1, 15, -1), ('controls.ini', 'ACTION_CELEBRATE', 'BUTTON', 'Celebrate wheel button', -1, 128, -1), ('controls.ini', 'ACTION_CLAIM', 'JOY', 'Claim wheel device', -1, 15, -1), ('controls.ini', 'ACTION_CLAIM', 'BUTTON', 'Claim wheel button', -1, 128, -1), ('ff_post_process.ini', 'HEADER', 'ENABLED', 'FFB post-processing (0/1)', 0, 1, 0), ('ff_post_process.ini', 'GAMMA', 'VALUE', 'FFB gamma', 0.1, 2.0, 0.5)]}
PAGES["Assists"] += [('assists.ini', 'ASSISTS', 'AUTO_BLIP', 'Auto throttle blip', 0, 1, 1), ('assists.ini', 'ASSISTS', 'AUTO_BRAKE', 'Auto braking', 0, 1, 0), ('assists.ini', 'ASSISTS', 'VISUALDAMAGE', 'Visual damage', 0, 1, 1), ('assists.ini', 'ASSISTS', 'FUEL_RATE', 'Fuel consumption rate', 0.0, 5.0, 1.0), ('assists.ini', 'ASSISTS', 'TYRE_WEAR', 'Tyre wear rate', 0.0, 5.0, 1.0), ('assists.ini', 'ASSISTS', 'TYRE_BLANKETS', 'Tyre blankets', 0, 1, 0), ('assists.ini', 'ASSISTS', 'SLIPSTREAM', 'Slipstream effect', 0.0, 5.0, 1.0)]
PAGES["Audio"] += [('audio.ini', 'LEVELS', 'OPPONENTS', 'Opponents', 0.0, 1.0, 0.8), ('audio.ini', 'LEVELS', 'MUSIC', 'Music', 0.0, 1.0, 0.5), ('audio.ini', 'LEVELS', 'UISOUNDS', 'Menu sounds', 0.0, 1.0, 0.7), ('audio.ini', 'LEVELS', 'DIRT_BOTTOM', 'Dirt under car', 0.0, 1.0, 1.0), ('audio.ini', 'SKIDS', 'ENTRY_POINT', 'Skid sound entry point', 0, 200, 100)]

def cfg_dir():
    return Path.home() / "Documents" / "Assetto Corsa" / "cfg"

def ini_text(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")

def read_ini(path):
    c = configparser.ConfigParser(strict=False, interpolation=None, allow_no_value=True, delimiters=("=",), inline_comment_prefixes=(";",))
    c.optionxform = str
    try:  # indented lines must not swallow the next setting, and text above the first section is ignored
        lines = [x.strip() for x in ini_text(path).splitlines()]
        start = next((i for i, x in enumerate(lines) if x.startswith("[")), len(lines))
        c.read_string("\n".join(lines[start:]))
    except (OSError, configparser.Error): pass
    return c

def folders(path):
    return sorted(p.name for p in path.iterdir() if p.is_dir()) if path.is_dir() else []

KEY_NAMES = {8:"Backspace",9:"Tab",13:"Enter",16:"Shift",17:"Ctrl",18:"Alt",32:"Space",33:"Page Up",34:"Page Down",35:"End",36:"Home",45:"Insert",46:"Delete",160:"Left Shift",161:"Right Shift",162:"Left Ctrl",163:"Right Ctrl",**{112+i:f"F{i+1}" for i in range(12)},**{96+i:f"Num {i}" for i in range(10)},37:"Left",38:"Up",39:"Right",40:"Down"}

def _o(*pairs): return [(str(a), str(b)) for a, b in pairs]

V, G = "video.ini", "graphics.ini"

V, G = "video.ini", "graphics.ini"

GFX = {
 "Display": [(V,"VIDEO","FULLSCREEN","Full screen","c",1,None),(V,"VIDEO","VSYNC","V-Sync","c",0,None),(V,"VIDEO","TRIPLE_BUFFER","Triple buffering","c",0,None),
  (V,"VIDEO","FPS_CAP_MS","Frame cap (ms per frame, 0 = off)","s",0.0,(0.0,50.0))],
 "Quality": [(V,"VIDEO","AAQUALITY","AA quality","s",0,(0,8)),(V,"VIDEO","DISABLE_LEGACY_HDR","Disable legacy HDR","c",0,None),(V,"VIDEO","AASAMPLES","MSAA","o",2,_o(("Off",1),("2x",2),("4x",4),("8x",8))),(V,"VIDEO","ANISOTROPIC","Anisotropic","o",8,_o(("Off",0),("2x",2),("4x",4),("8x",8),("16x",16))),
  (V,"VIDEO","SHADOW_MAP_SIZE","Shadows","o",1024,_o(("Off",-1),("512",512),("1024",1024),("2048",2048),("4096",4096))),(V,"ASSETTOCORSA","WORLD_DETAIL","World detail","s",2,(0,5)),
  (V,"ASSETTOCORSA","RENDER_DISTANCE","Render distance (m)","s",5000,(0,1000000)),(V,"EFFECTS","FXAA","FXAA","c",0,None),(V,"EFFECTS","SMOKE","Smoke","s",1,(0,5)),
  (V,"EFFECTS","MOTION_BLUR","Motion blur","s",0,(0,12)),(V,"SATURATION","LEVEL","Saturation","s",100,(0,200))],
 "Post-processing": [(V,"POST_PROCESS","ENABLED","Enable post-processing","c",0,None),(V,"POST_PROCESS","QUALITY","Quality","s",0,(0,5)),(V,"POST_PROCESS","GLARE","Glare","s",0,(0,5)),
  (V,"POST_PROCESS","DOF","Depth of field","s",0,(0,5)),(V,"POST_PROCESS","RAYS_OF_GOD","Rays of god","c",0,None),(V,"POST_PROCESS","HEAT_SHIMMER","Heat shimmer","c",0,None),(V,"POST_PROCESS","FXAA","FXAA (post-processing)","c",0,None)],
 "Reflections": [(V,"EFFECTS","RENDER_SMOKE_IN_MIRROR","Smoke in mirrors","c",0,None),(V,"MIRROR","HQ","HQ mirrors","c",0,None),(V,"MIRROR","SIZE","Mirrors","o",256,_o(("Off",0),("256",256),("512",512),("1024",1024))),
  (V,"CUBEMAP","SIZE","Reflection resolution","o",512,_o(("Off",0),("256",256),("512",512),("1024",1024),("2048",2048))),(V,"CUBEMAP","FACES_PER_FRAME","Cubemap faces per frame","s",1,(0,6)),
  (V,"CUBEMAP","FARPLANE","Cubemap farplane (m)","s",300,(0,5000))],
 "In-car": [(V,"CAMERA","MODE","Camera mode","o","DEFAULT",_o(("Default","DEFAULT"),("Triple screen","TRIPLE"))),(V,"ASSETTOCORSA","HIDE_ARMS","Hide arms","c",0,None),(V,"ASSETTOCORSA","HIDE_STEER","Hide steering wheel","c",0,None),(V,"ASSETTOCORSA","LOCK_STEER","Lock steering animation","c",0,None)],
 "Advanced": [(G,"DX11","MAXIMUM_FRAME_LATENCY","Max frame latency (0 = auto)","s",0,(0,6)),(G,"DX11","SKYBOX_REFLECTION_GAIN","Skybox reflection (1 = 100%)","s",1.0,(0.0,3.0)),
  (G,"DX11","MIP_LOD_BIAS","Mip LOD bias","s",0.0,(-4.0,0.0))],
}

SIZE_SPECS = [(V,"VIDEO","WIDTH","Width","t",1280,None),(V,"VIDEO","HEIGHT","Height","t",720,None),(V,"VIDEO","REFRESH","Refresh","t",60,None)]

ALL_GFX = SIZE_SPECS + [x for rows in GFX.values() for x in rows] + [(V,"POST_PROCESS","FILTER","PP filter","o","default",None)]

_INI = {}

def read_cached(path):
    """read_ini that parses a file again only after it changes. Do not modify the result."""
    try: info = path.stat(); stamp = (info.st_mtime_ns, info.st_size)
    except OSError: stamp = None
    if _INI.get(path, (0,))[0] != stamp: _INI[path] = (stamp, read_ini(path))
    return _INI[path][1]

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
    try: lines = ini_text(path).splitlines()
    except FileNotFoundError: lines = []
    have = read_ini(path)
    def put(sec, key, val):  # change one line in place, so comments and order survive
        section, end, found = None, None, False
        for i, line in enumerate(lines):
            t = line.strip()
            if t.startswith("["):
                section = t[1:].split("]", 1)[0]
                if section == sec: end = i + 1
            elif section == sec:
                if t: end = i + 1
                if not t.startswith(";") and "=" in t and t.split("=", 1)[0].strip() == key:
                    note = t.split("=", 1)[1].partition(";")[2]
                    lines[i] = f"{key}={val}" + (f" ;{note}" if note else "")
                    found = True
        if found: return
        if end is None: lines.extend([f"[{sec}]", f"{key}={val}"])
        else: lines.insert(end, f"{key}={val}")
    for (sec, key), val in values.items():
        if path.name == "controls.ini" and key == "KEY":
            for other in ("JOY", "BUTTON"):
                if not have.has_option(sec, other): put(sec, other, "-1")
        put(sec, key, str(val))
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not Path(str(path) + ".bak").exists(): shutil.copy2(path, str(path) + ".bak")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def drop_extra_sessions(path):  # CAR_1 and up, SESSION_1 and up
    if not path.exists(): return
    shutil.copy2(path, str(path) + ".before_launch")
    kept, skip = [], False
    for line in ini_text(path).splitlines():
        if line.strip().startswith("["): skip = bool(re.match(r"\[(CAR|SESSION)_[1-9]\d*\]", line.strip()))
        if not skip: kept.append(line)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")

def clean(value):
    """An ini value without its trailing ; comment."""
    return (value or "").split(";", 1)[0].strip()

def is_on(value):
    return clean(value).lower() in ("1", "true", "on", "yes")

UPPER = {"ac","acc","bmw","amg","ktm","rss","vrc","urd","gt","gtr","gte","gtc","dtm","lmp","lmdh","lmh","wec","gp","rs","gts","gto","evo","f1","usa","uk","jdm","mg","tvr","srt","nsx","ii","iii","iv"}

def pretty(ident):
    words = re.sub(r"^ks_", "", ident).replace("_", " ").replace("-", " ").split()
    return " ".join(w if w != w.lower() else w.upper() if w in UPPER or any(c.isdigit() for c in w) else w.capitalize() for w in words) or ident

def json_name(path, key="name"):
    try: raw = path.read_bytes()
    except OSError: return ""
    try: text = raw.decode("utf-8-sig")
    except UnicodeError: text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "latin-1", errors="replace")
    try: value = json.loads(text, strict=False).get(key, "")
    except (ValueError, AttributeError):  # many mods ship slightly broken JSON
        found = re.search(rf'"{key}"\s*:\s*"([^"\r\n]*)"', text); value = found.group(1) if found else ""
    return value.strip() if isinstance(value, str) else ""

@functools.lru_cache(maxsize=4096)
def display_name(game, kind, name, variant=""):
    """The name from the mod's own UI files, or a tidied folder name."""
    base = Path(game) / "content" / kind / name
    if kind == "cars":
        if variant: return json_name(base / "skins" / variant / "ui_skin.json", "skinname") or pretty(variant)
        return json_name(base / "ui/ui_car.json") or pretty(name)
    if kind == "weather":
        return clean(read_ini(base / "weather.ini").get("LAUNCHER", "NAME", fallback="")) or pretty(name)
    if variant: return json_name(base / "ui" / variant / "ui_track.json") or pretty(variant)
    main = json_name(base / "ui/ui_track.json")
    if main: return main
    found = [n for n in (json_name(f) for f in sorted(base.glob("ui/*/ui_track.json"))) if n]
    common = os.path.commonprefix(found)
    if len(found) > 1 and common not in found: common = common[:common.rfind(" ") + 1]
    return common.strip(" -(|:") if len(common.strip(" -(|:")) > 2 else pretty(name)

def fill_combo(combo, game, kind, idents, parent=""):
    """Show readable names, keep folder names as the item data."""
    rows = [(display_name(str(game), kind, parent or x, x if parent else ""), x) for x in idents]
    labels = [r[0] for r in rows]
    for label, ident in sorted(rows, key=lambda r: r[0].lower()):
        combo.addItem(f"{label} [{ident}]" if labels.count(label) > 1 else label, ident)

def select(combo, ident):
    index = combo.findData(ident)
    if index >= 0: combo.setCurrentIndex(index)

def csp_comments(path):
    """(section, key) -> the comment written after the value."""
    found, section = {}, ""
    try: lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError: return found
    for line in map(str.strip, lines):
        if line.startswith("["): section = line[1:].split("]", 1)[0]
        elif "=" in line and not line.startswith(";"):
            key, rest = line.split("=", 1)
            if ";" in rest: found[(section, key.strip())] = rest.split(";", 1)[1].strip()
    return found

def csp_field(comment):
    """Read Content Manager's comment format: Label (tooltip); type or choices."""
    m = re.match(r"^([^(;]*)(?:\(([^)]+)\))?(?:;(.*))?", comment or "")
    label, tip, desc = ((x or "").strip() for x in m.groups())
    quoted = []
    def hide(q): quoted.append(q.group(1)); return f"\x00{len(quoted)-1}\x00"
    desc = re.sub(r'["\'`\u201c]([^"\'`\u201c\u201d]*)["\'`\u201d]', hide, desc)
    def show(t): return re.sub("\x00(\\d+)\x00", lambda q: quoted[int(q.group(1))], t).strip()
    desc = re.split(r";|\b(?:only with|not available with|hidden with|visible with)\b", desc)[0].strip()
    if desc.lower() == "hidden": return label, tip, "hidden", None
    r = re.match(r"from\s+(-?\d+(?:\.\d*)?)(?: ?[^\s\d,]+)?\s+to\s+(-?\d+(?:\.\d*)?)", desc, re.I)
    if r or re.match(r"(number|float|key|button|keyboard|file|filename|dir|directory|folder|path|look for)\b", desc, re.I):
        return label, tip, "text", None
    if "," in desc:
        choices = []
        for part in re.split(r",|\bor\b", desc):
            part = part.strip()
            if not part or part == "__separator__": continue
            a = re.match(r"^(.+?)(?:\s+for\s+|=)(.+)$", part)
            b = re.match(r"^(.+?)\s+is\s+(.+)$", part)
            if a: value, name = show(a.group(1)), show(a.group(2))
            elif b: name, value = show(b.group(1)), show(b.group(2))
            else: value = name = show(part)
            if b and not a and re.fullmatch(r"-?\d+", name) and not re.fullmatch(r"-?\d+", value): value, name = name, value
            choices.append((value, name[:1].upper() + name[1:]))
        if len(choices) > 1: return label, tip, "choice", choices
    pair = re.match(r"^(\S+)\s+or\s+(\S+)$", desc, re.I)
    if pair: return label, tip, "bool", (show(pair.group(1)), show(pair.group(2)))
    return label, tip, "", None

def slider_range(comment, default):
    """(low, high, step) for a CSP comment like "from 0 to 100, round to 1", else None."""
    m = re.search(r";\s*from\s+(-?\d+(?:\.\d+)?)\s*([^\s\d,;]*)\s+to\s+(-?\d+(?:\.\d+)?)\s*([^\s\d,;]*)([^;]*)", comment or "", re.I)
    if not m: return None
    low, high = float(m.group(1)), float(m.group(3))
    try: start = float(default)
    except (TypeError, ValueError): return None
    if high <= low: return None
    # a percentage saved as a fraction would be written back 100 times too big: keep the text box
    if "%" in m.group(2) + m.group(4) and high >= 50 and "." in str(default) and abs(start) <= high / 100: return None
    r = re.search(r"round to\s+(\d+(?:\.\d+)?)", m.group(5), re.I)
    if r and float(r.group(1)) > 0: step = float(r.group(1))
    else: step = 1.0 if high - low > 2 and all(x.is_integer() for x in (low, high, start)) else 0.01
    return (low, high, step) if (high - low) / step <= 1_000_000 else None

class SettingSlider(QSlider):
    def wheelEvent(self, event): event.ignore()  # scrolling the page must not change settings

def slider_widget(limits, value, changed):
    """A slider with a number box; nothing is saved until the person moves or types."""
    low, high, step = limits
    places = len(f"{step:.6f}".rstrip("0").split(".")[1])
    holder = QWidget(); holder.setObjectName("in"); row = QHBoxLayout(holder); row.setContentsMargins(0,0,0,0); row.setSpacing(12)
    bar = SettingSlider(Qt.Horizontal); bar.setRange(0, round((high - low) / step)); bar.setMinimumHeight(34); bar.setMinimumWidth(180)
    box = QLineEdit(value); box.setFixedWidth(100)
    def follow(text):
        try: position = round((min(max(float(text), low), high) - low) / step)
        except (ValueError, OverflowError): return
        bar.blockSignals(True); bar.setValue(position); bar.blockSignals(False)
    def moved(position):
        text = f"{low + position * step:.{places}f}"; box.setText(text); changed(text)
    def typed(text): follow(text); changed(text)
    follow(value); bar.valueChanged.connect(moved); box.textEdited.connect(typed)
    row.addWidget(bar, 1); row.addWidget(box)
    return holder

def check_style():
    """Stylesheet rule that draws a white tick in ticked boxes (needs a QApplication)."""
    path = Path(tempfile.gettempdir()) / "ac_manager_check.png"
    picture = QPixmap(40, 40); picture.fill(Qt.transparent)
    painter = QPainter(picture); painter.setRenderHint(QPainter.Antialiasing)
    pen = painter.pen(); pen.setColor(QColor("#ffffff")); pen.setWidthF(6); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin); painter.setPen(pen)
    shape = QPainterPath(QPointF(8, 21)); shape.lineTo(17, 30); shape.lineTo(32, 11); painter.drawPath(shape); painter.end()
    picture.save(str(path), "PNG")
    return f'\nQCheckBox::indicator:checked,QListWidget::indicator:checked{{image:url("{path.as_posix()}")}}'

class TapBox(QCheckBox):
    """A tick box that reacts to a tap anywhere in its area, not only on the small square."""
    def hitButton(self, pos): return self.rect().contains(pos)

class SmoothWheel(QObject):
    """Glide to the new position instead of jumping when a list or page is scrolled."""
    def eventFilter(self, target, event):
        if event.type() != QEvent.Wheel or event.modifiers(): return False
        area = target.parent()
        if not isinstance(area, QAbstractScrollArea) or target is not area.viewport(): return False
        bar = area.verticalScrollBar(); delta = event.angleDelta().y()
        if not delta or bar.maximum() <= bar.minimum(): return False
        glide = getattr(bar, "glide", None)
        if glide is None:
            glide = bar.glide = QVariantAnimation(bar); glide.setDuration(180); glide.setEasingCurve(QEasingCurve.OutCubic)
            glide.valueChanged.connect(bar.setValue); bar.sliderPressed.connect(glide.stop)
        running = glide.state() == QAbstractAnimation.Running
        goal = (glide.endValue() if running else bar.value()) - round(delta * 0.75)
        goal = max(bar.minimum(), min(bar.maximum(), goal))
        glide.stop(); glide.setStartValue(bar.value()); glide.setEndValue(goal); glide.start()
        return True

class AssistChoice(QComboBox):
    """A drop-down that reports its position the way a number box does."""
    def __init__(self, names, value):
        super().__init__(); self.addItems(names); self.setMinimumWidth(200)
        self.setCurrentIndex(max(0, min(len(names) - 1, int(value))))
    def value(self): return self.currentIndex()

def choice_widget(choices, value, changed):
    """Selector buttons for a few short choices, a drop-down list for many."""
    known = [v for v, _ in choices]
    same = next((v for v in known if v.lower() == value.lower()), None)
    if same is None: choices, same = choices + [(value, value)], value
    if len(choices) <= 4 and sum(len(n) for _, n in choices) <= 34:
        holder = QWidget(); holder.setObjectName("in"); row = QHBoxLayout(holder); row.setContentsMargins(0,0,0,0); group = QButtonGroup(holder)
        for v, name in choices:
            b = QPushButton(name); b.setObjectName("mode"); b.setCheckable(True); b.setChecked(v == same); group.addButton(b); row.addWidget(b, 1)
            b.clicked.connect(lambda _=False, v=v: changed(v))
        return holder
    combo = QComboBox()
    for v, name in choices: combo.addItem(name, v)
    combo.setCurrentIndex(combo.findData(same)); combo.currentIndexChanged.connect(lambda _: changed(combo.currentData()))
    return combo

UI_SIZES = ["Auto", "75", "90", "100", "110", "125", "150", "175", "200"]

def apply_ui_scale():
    """Must run before QApplication is created."""
    try: choice = str(json.loads((Path.home() / ".ac_manager.json").read_text()).get("ui_size", "Auto"))
    except Exception: choice = "Auto"
    scale = 1.0
    try:
        if choice != "Auto": scale = int(choice) / 100
        elif os.name == "nt":
            user32 = ctypes.windll.user32; user32.SetProcessDPIAware()
            scale = min(user32.GetSystemMetrics(0) / 1280, user32.GetSystemMetrics(1) / 720)
    except Exception: pass
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
    os.environ["QT_SCALE_FACTOR"] = f"{min(max(scale, 0.6), 3.0):.2f}"

def script_dir(comment):
    """The folder named in "look for x.lua in extension/..." comments."""
    m = re.search(r"look for \S+ in (extension/[\w/-]+)", comment or "")
    return m.group(1) if m else ""

def always_on(path):
    """True when CSP hides the module's ENABLED switch because it does nothing."""
    section = ""
    try: lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError: return False
    for line in map(str.strip, lines):
        if line.startswith("["): section = line[1:].split("]", 1)[0]
        elif section != "BASIC": continue
        elif line.lower() == "; hidden": return True
        elif line.startswith("ENABLED="): return "anything" in line or line.lower().endswith("hidden")
    return False

_CSP_CACHE = {}

def module_name(path):
    """The full name CSP gives a module, such as "Camera: Cockpit (Neck FX)"."""
    return path.stem.replace("_", " ").upper()  # same names and order as ACLauncher

def csp_info(path):
    """(has a BASIC/ENABLED switch, its default, searchable text) for one CSP config."""
    stamp = path.stat().st_mtime_ns
    if _CSP_CACHE.get(path, (None,))[0] != stamp:
        data = read_cached(path)
        default = "1" if is_on(data.get("BASIC", "ENABLED", fallback=None) or "1") else "0"
        words = [path.stem, path.stem.replace("_", " "), module_name(path)] + [k.replace("_", " ") for sec in data.sections() for k, _ in data.items(sec)]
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

@functools.lru_cache(maxsize=24)
def load_picture(path):
    reader = QImageReader(path); size = reader.size()
    if size.width() > 1280: reader.setScaledSize(size.scaled(1280, 1280, Qt.KeepAspectRatio))
    return QPixmap.fromImage(reader.read())

class Preview(QWidget):
    """Fills its box edge to edge; tap to see the whole picture."""
    def __init__(self, limit):
        super().__init__(); self.limit, self.picture, self.ready, self.fill = limit, QPixmap(), None, True; self.setMinimumWidth(200); self.setFixedHeight(min(limit, 260))

    def show_path(self, path):
        self.picture = load_picture(str(path)) if path else QPixmap(); self.ready = None
        if self.trim and not self.picture.isNull() and self.picture.hasAlphaChannel():  # cut the empty border so every track fills the card
            used = QRegion(self.picture.mask()).boundingRect()
            if not used.isEmpty(): self.picture = self.picture.copy(used)
        self.fit(); self.update()

    flex = False
    wide = False
    trim = False
    crop = False  # always show the whole picture

    def fit(self):  # box height follows the picture's own shape
        if self.flex: return
        if self.wide:  # Home: every box is 16:9, the shape of the game's preview pictures
            height = min(round(self.width() * 9 / 16), max(160, self.window().height() - 535))  # keep Launch on screen
            if height != self.height(): self.setFixedHeight(height)
            return
        ratio = self.picture.height() / self.picture.width() if not self.picture.isNull() else 9 / 16
        height = max(120, min(self.limit, round(self.width() * ratio)))
        if height != self.height(): self.setFixedHeight(height)

    def resizeEvent(self, event):
        if self.fill: self.fit()
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if not self.fill or self.picture.isNull(): return
        dialog = QDialog(self.window()); dialog.setStyleSheet("QDialog{background:#000}")
        box = QVBoxLayout(dialog); box.setContentsMargins(6, 6, 6, 6)
        whole = Preview(10000); whole.fill = False; whole.picture = self.picture
        whole.setMinimumHeight(120); whole.setMaximumHeight(16777215); box.addWidget(whole, 1)
        close = QPushButton("Close"); close.clicked.connect(dialog.accept); box.addWidget(close)
        dialog.resize(self.window().size()); dialog.exec()

    def paintEvent(self, event):
        paint = QPainter(self)
        if self.picture.isNull(): paint.setPen(Qt.gray); paint.drawText(self.rect(), Qt.AlignCenter, "No preview"); return
        sharp = self.devicePixelRatioF(); size = self.picture.size().scaled(self.size() * sharp, Qt.KeepAspectRatioByExpanding if self.fill and self.crop else Qt.KeepAspectRatio)
        if self.ready is None or self.ready.size() != size:
            self.ready = self.picture.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation); self.ready.setDevicePixelRatio(sharp)
        paint.drawPixmap(round((self.width() - size.width() / sharp) / 2), round((self.height() - size.height() / sharp) / 2), self.ready)

class ColourWheel(QWidget):
    """Hue goes round the circle, strength goes from the middle to the edge."""
    def __init__(self, colour, changed):
        super().__init__(); self.setFixedSize(260, 260); self.changed = changed
        self.hue, self.sat = max(colour.hsvHueF(), 0.0), colour.hsvSaturationF()

    def paintEvent(self, event):
        paint = QPainter(self); paint.setRenderHint(QPainter.Antialiasing); paint.setPen(Qt.NoPen)
        middle = QPointF(130, 130)
        hues = QConicalGradient(middle, 0)
        for n in range(13): hues.setColorAt(n / 12, QColor.fromHsvF((n % 12) / 12, 1, 1))
        paint.setBrush(hues); paint.drawEllipse(middle, 125, 125)
        white = QRadialGradient(middle, 125); white.setColorAt(0, QColor(255, 255, 255)); white.setColorAt(1, QColor(255, 255, 255, 0))
        paint.setBrush(white); paint.drawEllipse(middle, 125, 125)
        angle = self.hue * 2 * math.pi
        paint.setPen(QColor("#000000")); paint.setBrush(Qt.NoBrush)
        paint.drawEllipse(middle + QPointF(math.cos(angle), -math.sin(angle)) * (self.sat * 125), 7, 7)

    def mousePressEvent(self, event):
        x, y = event.position().x() - 130, 130 - event.position().y()
        self.hue = (math.atan2(y, x) / (2 * math.pi)) % 1.0
        self.sat = min(math.hypot(x, y) / 125, 1.0)
        self.update(); self.changed()

    mouseMoveEvent = mousePressEvent


def pick_colour(parent, start):
    """Show the colour wheel; returns "#rrggbb", or "" when cancelled."""
    dialog = QDialog(parent); dialog.setWindowTitle("Accent colour"); layout = QVBoxLayout(dialog)
    light, sample = QSlider(Qt.Horizontal), QLabel()
    light.setRange(35, 100); light.setValue(round(QColor(start).valueF() * 100)); sample.setFixedHeight(28)
    def current(): return QColor.fromHsvF(wheel.hue, wheel.sat, light.value() / 100).name()
    def show(): sample.setStyleSheet(f"background:{current()};border-radius:6px")
    wheel = ColourWheel(QColor(start), show); light.valueChanged.connect(lambda _: show()); show()
    layout.addWidget(wheel, 0, Qt.AlignCenter); layout.addWidget(QLabel("Brightness")); layout.addWidget(light); layout.addWidget(sample)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); layout.addWidget(buttons)
    buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
    return current() if dialog.exec() else ""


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

def acd_key(name):
    """The data.acd key is derived from the car's folder name, using 32-bit integer maths."""
    c = [ord(x) for x in name.lower()]; n = len(c)
    def i32(v): return (v + 0x80000000) % 0x100000000 - 0x80000000
    def div(a, b): return int(a / b)
    k = [sum(c), 0, 0, 5763, 66, 101, 171, 171]
    for i in range(0, n - 1, 2): k[1] = i32(i32(k[1] * c[i]) - c[i + 1])
    for i in range(1, n - 3, 3): k[2] = i32(div(i32(k[2] * c[i]), c[i + 1] + 27) - 27 - c[i - 1])
    for i in range(1, n): k[3] -= c[i]
    for i in range(1, n - 4, 4): k[4] = i32((c[i - 1] + 15) * i32((c[i] + 15) * k[4]) + 22)
    for i in range(0, n - 2, 2): k[5] -= c[i]
    for i in range(0, n - 2, 2): k[6] = k[6] - div(k[6], c[i]) * c[i]
    for i in range(0, n - 1): k[7] = div(k[7], c[i]) + c[i + 1]
    return "-".join(str(v & 255) for v in k)


def read_acd(raw, car):
    key, files, pos = acd_key(car).encode(), {}, 0
    def number():
        nonlocal pos
        value = int.from_bytes(raw[pos:pos + 4], "little", signed=True); pos += 4
        return value
    if number() == -1111: number()
    else: pos = 0
    while pos < len(raw):
        length = number()
        if not 0 < length < 260: raise RuntimeError("This data.acd could not be read. It may be protected.")
        name = raw[pos:pos + length].decode("utf-8", "replace"); pos += length
        size = number()
        if size < 0 or pos + size * 4 > len(raw): raise RuntimeError("This data.acd could not be read. It may be protected.")
        files[name] = bytes((b - key[i % len(key)]) & 255 for i, b in enumerate(raw[pos:pos + size * 4:4])); pos += size * 4
    text = b"".join(v for n, v in files.items() if n.endswith(".ini"))
    if not text or sum(b in (9, 10, 13) or 32 <= b < 127 for b in text) < len(text) * 0.9:
        raise RuntimeError("Decoding gave unreadable files. Check the car folder still has its original name.")
    return files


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
        try: kept = json.loads(self.saved.read_text())
        except Exception: kept = {}
        self.ac_root, self.ui_size = kept.get("root", ""), kept.get("ui_size", "Auto")
        self.side_width, self.list_width = int(kept.get("side_width", 230)), int(kept.get("list_width", 390))
        self.later = QTimer(self); self.later.setSingleShot(True); self.later.timeout.connect(self.save_state)  # save once dragging stops
        self.pending = {}; self.csp_later = QTimer(self); self.csp_later.setSingleShot(True)
        self.csp_later.timeout.connect(lambda: self.guard(self.flush_csp))
        self.resize(1280, 900); self.car = self.track = self.skin = self.layout = self.weather = ""; self.mode, self.hour, self.opponents = "Practice", 13.0, 5
        self.grip, self.air, self.road, self.spawn = 100, 26, 32, ""
        self.minutes, self.laps = 60, 5
        self.ai_level, self.ai_cars = 90, []
        for key in ("ai_level", "ai_cars", "laps", "minutes", "car", "track", "skin", "layout", "weather", "mode", "hour", "opponents", "grip", "air", "road", "spawn"):
            if key in kept: setattr(self, key, kept[key])
        self.skins, self.track_layouts = dict(kept.get("skins", {})), dict(kept.get("track_layouts", {}))
        if self.car and self.skin: self.skins.setdefault(self.car, self.skin)
        if self.track and self.layout: self.track_layouts.setdefault(self.track, self.layout)
        self.accent, self.wallpaper = str(kept.get("accent", "#c62f25")), str(kept.get("wallpaper", ""))
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", self.accent): self.accent = "#c62f25"
        self.blur = int(kept.get("blur", 0))
        self.backdrop, self.backdrop_ready = QPixmap(self.wallpaper) if self.wallpaper else QPixmap(), None
        body = QSplitter(Qt.Horizontal); self.setCentralWidget(body); body.setChildrenCollapsible(False); body.setHandleWidth(12)
        side = QFrame(); side.setObjectName("side"); side.setMinimumWidth(200); side.setMaximumWidth(420); body.addWidget(side); nav = QVBoxLayout(side)
        self.logo = logo = QLabel("<div align='center'><span style='font-size:44px'><b><i>AC<span style='color:#c62f25'>//</span></i></b></span><br><b>CONTENT MANAGER</b></div>"); nav.addWidget(logo); nav.addSpacing(18)
        panel = QWidget(); right = QVBoxLayout(panel); right.setContentsMargins(22,16,22,16); body.addWidget(panel)
        body.setStretchFactor(1, 1); body.setSizes([self.side_width, 1280 - self.side_width])
        def side_moved(*_): self.side_width = side.width(); self.later.start(500)
        body.splitterMoved.connect(side_moved)
        top = QHBoxLayout(); right.addLayout(top); titles = QVBoxLayout(); top.addLayout(titles, 1)
        self.header = QHBoxLayout(); top.addLayout(self.header)
        self.title, self.subtitle = QLabel(), QLabel(); self.title.setStyleSheet("font-size:32px;font-weight:bold"); self.subtitle.setStyleSheet("color:#a9a9b5")
        titles.addWidget(self.title); titles.addWidget(self.subtitle)
        for text, job in (("+ Import", self.do_import), ("Fix", lambda: self.show_page("Fix")), ("Exit", self.close)):
            b = QPushButton(text); b.clicked.connect(lambda _=False, j=job: self.guard(j)); top.addWidget(b, 0, Qt.AlignTop)
        self.stack = QStackedWidget(); right.addWidget(self.stack)
        menu = ["Home", "Contents", "Controls", "Assists", "Graphics", "Audio", "Apps", "CSP", "CSP Settings", "Settings"]
        self.names, self.buttons = menu + ["Fix"], {}
        for name in self.names:
            self.stack.addWidget(QWidget())
            if name in menu:
                b = QPushButton(name); b.setObjectName("nav"); b.setCheckable(True); b.setAutoExclusive(True)
                b.clicked.connect(lambda _=False, n=name: self.guard(lambda: self.show_page(n))); nav.addWidget(b); self.buttons[name] = b
        nav.addStretch(); self.apply_theme(); self.show_page("Home")

    def save_state(self):
        keys = ("ai_level", "ai_cars", "laps", "minutes", "car", "track", "skin", "layout", "weather", "mode", "hour", "opponents", "grip", "air", "road", "spawn", "skins", "track_layouts")
        data = {key: getattr(self, key) for key in keys}
        data["root"], data["ui_size"] = self.ac_root, self.ui_size
        data["side_width"], data["list_width"] = self.side_width, self.list_width
        data["accent"], data["wallpaper"], data["blur"] = self.accent, self.wallpaper, self.blur
        try:  # write a temp file first, so a killed app cannot leave a half-written save
            temp = self.saved.with_name(self.saved.name + ".tmp")
            temp.write_text(json.dumps(data)); temp.replace(self.saved)
        except OSError: pass

    def choose(self, key, value):
        setattr(self, key, value); self.save_state()

    def remember(self, kind, name, variant):
        if name and variant: (self.skins if kind == "cars" else self.track_layouts)[name] = variant

    def remembered(self, kind, name):
        return (self.skins if kind == "cars" else self.track_layouts).get(name, "")

    def flush_csp(self):
        for name in list(self.pending):
            set_ini(cfg_dir() / "extension" / name, self.pending[name]); del self.pending[name]

    def closeEvent(self, event):
        self.guard(self.flush_csp); self.save_state(); super().closeEvent(event)

    def apply_theme(self):
        shade = QColor(self.accent).darker(330).name()
        QApplication.instance().setStyleSheet(STYLE.replace("#c62f25", self.accent).replace("#3a1715", shade) + check_style())
        self.logo.setText(f"<div align='center'><span style='font-size:44px'><b><i>AC<span style='color:{self.accent}'>//</span></i></b></span><br><b>CONTENT MANAGER</b></div>")
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.backdrop.isNull(): return
        if self.backdrop_ready is None or self.backdrop_ready[0] != self.size():
            ready = self.backdrop.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            if self.blur:  # shrink, then stretch back
                full, factor = ready.size(), 1 + self.blur / 5
                small = ready.scaled(max(1, int(full.width() / factor)), max(1, int(full.height() / factor)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                ready = small.scaled(full, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            dim = QPainter(ready); dim.fillRect(ready.rect(), QColor(8, 10, 14, 150)); dim.end()  # keeps text readable
            self.backdrop_ready = (self.size(), ready)
        picture = self.backdrop_ready[1]; area = event.rect()
        offset = QPoint((self.width() - picture.width()) // 2, (self.height() - picture.height()) // 2)
        QPainter(self).drawPixmap(area, picture, area.translated(-offset))

    def set_wallpaper(self, path):
        picture = QPixmap(path) if path else QPixmap()
        if path and picture.isNull(): raise RuntimeError("That picture could not be opened. Try a JPG or PNG.")
        if path:  # keep a copy, so moving or deleting the original changes nothing
            copy = Path.home() / (".ac_manager_wallpaper" + Path(path).suffix.lower())
            if Path(path).resolve() != copy.resolve(): shutil.copy2(path, copy)
            path = str(copy)
        self.wallpaper, self.backdrop, self.backdrop_ready = path, picture, None

    def choose_theme(self, choice):
        if choice == "Accent colour":
            colours = ACCENTS
            name, ok = QInputDialog.getItem(self, "Accent colour", "Colour:", list(colours) + ["Colour wheel..."], 0, False)
            if not ok: return
            if name in colours: self.accent = colours[name]
            else:
                colour = pick_colour(self, self.accent)
                if not colour: return
                self.accent = colour
        elif choice == "Wallpaper":
            picked = self.pick_files("Choose a wallpaper", "Pictures (*.png *.jpg *.jpeg *.bmp)")
            if not picked: return
            self.set_wallpaper(picked[0])
        elif choice == "Remove wallpaper": self.set_wallpaper("")
        else: self.accent = "#c62f25"; self.set_wallpaper("")
        self.save_state(); self.apply_theme(); self.show_page(self.names[self.stack.currentIndex()])

    def choose_ui_size(self):
        labels = [x if x == "Auto" else x + "%" for x in UI_SIZES]
        current = UI_SIZES.index(self.ui_size) if self.ui_size in UI_SIZES else 0
        picked, ok = QInputDialog.getItem(self, "UI Size", "Size (Auto follows the screen resolution):", labels, current, False)
        if not ok: return
        self.ui_size = picked.rstrip("%"); self.save_state()
        if QMessageBox.question(self, APP_NAME, "Restart now to apply the new size?") == QMessageBox.Yes:
            command = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).resolve())]
            env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"); env.pop("QT_SCALE_FACTOR", None)
            subprocess.Popen(command, env=env); self.close()

    def pick_files(self, title, kinds):
        dialog = QFileDialog(self, title); dialog.setOption(QFileDialog.DontUseNativeDialog, True)
        dialog.setFileMode(QFileDialog.ExistingFiles); dialog.setNameFilters([kinds, "All files (*)"])
        drives = [f"{d}:/" for d in "CDEFGZ" if os.path.isdir(f"{d}:/")]
        dialog.setSidebarUrls([QUrl.fromLocalFile(x) for x in [str(Path.home())] + drives]); dialog.resize(900, 600)
        return dialog.selectedFiles() if dialog.exec() else []

    def guard(self, job):  # show errors instead of crashing
        try: return job()
        except Exception as exc: log(traceback.format_exc()); QMessageBox.warning(self, APP_NAME, str(exc))

    def page_settings(self, outer):
        cols = QHBoxLayout(); cols.setSpacing(12); outer.addLayout(cols)
        def row(box, name, value, *actions):
            line = QHBoxLayout(); box.addLayout(line); text = QVBoxLayout(); text.setSpacing(1); line.addLayout(text, 1)
            text.addWidget(QLabel(name)); now = QLabel(value); now.setWordWrap(True); now.setStyleSheet("color:#a9a9b5;font-size:14px"); text.addWidget(now)
            for title, job in actions: self.button(line, title, job)
        left = card(cols, "Appearance", 1)
        colour = next((n for n, c in ACCENTS.items() if c.lower() == self.accent.lower()), self.accent)
        size = self.ui_size if self.ui_size == "Auto" else f"{self.ui_size}%"
        row(left, "UI size", size, ("Change", self.choose_ui_size))
        row(left, "Theme colour", colour, ("Change", lambda: self.choose_theme("Accent colour")))
        row(left, "Wallpaper", "Custom picture" if self.wallpaper else "None", ("Choose", lambda: self.choose_theme("Wallpaper")),
            *([("Remove", lambda: self.choose_theme("Remove wallpaper"))] if self.wallpaper else []))
        label = QLabel(f"Wallpaper blur: {self.blur}%"); left.addWidget(label)
        bar = SettingSlider(Qt.Horizontal); bar.setRange(0, 100); bar.setValue(self.blur); bar.setMinimumHeight(34); left.addWidget(bar)
        def change(value):
            self.blur, self.backdrop_ready = value, None
            label.setText(f"Wallpaper blur: {value}%"); self.update(); self.later.start(500)
        bar.valueChanged.connect(change)
        self.button(left, "Reset theme", lambda: self.choose_theme("Reset theme")); left.addStretch()
        right = QVBoxLayout(); right.setSpacing(12); cols.addLayout(right, 1)
        found = (self.game() / "acs.exe").is_file()
        where = f"{self.ac_root}   \u2713 acs.exe found" if found else f"{self.ac_root}   acs.exe not found" if self.ac_root else "Not set"
        row(card(right, "Game"), "Game folder", where, ("Change", self.choose_folder))
        row(card(right, "Help"), "Logs", "Saved to your Download folder", ("Capture logs", self.capture_logs))
        right.addStretch()

    def capture_logs(self):
        parts = [f"{APP_NAME} logs, {time.strftime('%Y-%m-%d %H:%M:%S')}",
                 f"System: {platform.platform()}", f"Game folder: {self.ac_root or 'not set'}",
                 f"CSP: {self.csp_status()[1]}", f"UI size: {self.ui_size}", "", "== App messages ==", *(LOG or ["none"])]
        docs = cfg_dir().parent / "logs"
        for f in sorted([*docs.glob("*.log"), *docs.glob("*.txt")]):
            try:
                with open(f, "rb") as source:
                    source.seek(max(0, f.stat().st_size - 100_000)); parts += ["", f"== {f.name} ==", source.read().decode("utf-8", "replace")]
            except OSError as exc: parts.append(f"Could not read {f.name}: {exc}")
        # Winlator shows the phone's Download folder as drive D:
        places = [Path("D:/Download"), Path("D:/")] if os.name == "nt" else []
        for folder in places + [Path.home() / "Downloads"]:
            if not folder.is_dir(): continue
            target = folder / "Content Manager Logs.txt"
            try: target.write_text("\n".join(parts), encoding="utf-8")
            except OSError: continue
            QMessageBox.information(self, APP_NAME, f"Logs saved to {target}"); return
        raise RuntimeError("No Download folder could be written to.")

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
        display_name.cache_clear()  # mods may have been imported since last time
        while self.header.count():
            old = self.header.takeAt(0).widget(); old.hide(); old.deleteLater()
        index = self.names.index(name)
        page = QScrollArea(); page.setWidgetResizable(True); inner = QWidget(); page.setWidget(inner)
        QScroller.grabGesture(page.viewport(), QScroller.TouchGesture)  # swipe to scroll
        box = QVBoxLayout(inner); box.setContentsMargins(0,12,0,0); box.setSpacing(12)
        self.title.setText(name); self.subtitle.setText(SUBTITLES[name])
        if name in PAGES and name not in ("Controls", "Graphics"): self.settings_rows(card(box), PAGES[name])
        build = getattr(self, "page_" + name.lower().replace(" ", "_"), None)
        if build: build(box)  # the normal page; Assists and Audio have only the rows above
        if name != "Home": box.addStretch()  # Home cards use the full height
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
        self.ac_root = picked; self.save_state()
        self.show_page("Fix")  # nothing is installed until you tap it

    def button(self, box, text, job, red=False):
        b = QPushButton(text); b.clicked.connect(lambda _=False: self.guard(job)); box.addWidget(b)
        if red: b.setObjectName(red if isinstance(red, str) else "blue")
        return b

    def more_settings(self, box, name):
        grid = QGridLayout(); box.addLayout(grid); grid.setColumnStretch(1, 1)
        picks = [('video.ini', 'CAMERA', 'MODE', 'Camera mode', 'DEFAULT|TRIPLE')] if name == "Graphics" else [('ff_post_process.ini', 'HEADER', 'TYPE', 'FFB curve type', 'GAMMA|LUT')] + [("ff_post_process.ini", "LUT", "CURVE", "LUT file", "|".join(sorted(p.name for p in cfg_dir().glob("*.lut"))))]
        if name == "Controls":
            picks += [("controls.ini", sec, "XBOXBUTTON", label + " gamepad button", '-1|A|B|X|Y|LSHOULDER|RSHOULDER|DPAD_UP|DPAD_DOWN|DPAD_LEFT|DPAD_RIGHT|BACK') for sec, label in [('GEARUP', 'Gear up'), ('GEARDN', 'Gear down'), ('HANDBRAKE', 'Handbrake'), ('DRS', 'DRS'), ('KERS', 'KERS'), ('BALANCEUP', 'Brake bias forward'), ('BALANCEDN', 'Brake bias back'), ('STARTER', 'Starter'), ('ACTION_HEADLIGHTS', 'Headlights'), ('ACTION_HORN', 'Horn'), ('ACTION_CHANGE_CAMERA', 'Camera'), ('GLANCELEFT', 'Look left'), ('GLANCERIGHT', 'Look right'), ('GLANCEBACK', 'Look back'), ('ACTION_CELEBRATE', 'Celebrate'), ('ACTION_CLAIM', 'Claim')]]
        for r, (file, sec, key, label, options) in enumerate(picks):
            combo = QComboBox(); now = read_ini(cfg_dir() / file).get(sec, key, fallback="") or ""
            values = [v for v in options.split("|") if v]
            if now and now not in values: values.insert(0, now)
            combo.addItems(values); combo.setCurrentText(now or (values[0] if values else ""))
            combo.currentTextChanged.connect(lambda v, f=file, s=sec, k=key: self.guard(lambda: set_ini(cfg_dir() / f, {(s, k): v})))
            grid.addWidget(QLabel(label), r, 0); grid.addWidget(combo, r, 1)
        self.settings_rows(box, MORE[name])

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
            slider.setMinimumWidth(200)
            if file == "assists.ini":
                if hi <= 2:
                    spin = AssistChoice(["Off", "Factory", "On"] if hi == 2 else ["Off", "On"], value)
                    if key == "ABS": label = "ABS"
                half = (len(specs) + 1) // 2; side, line = divmod(r, half)  # two columns, so no scrolling
                grid.addWidget(QLabel(label), line, side * 2); grid.addWidget(spin, line, side * 2 + 1, Qt.AlignLeft)
            else:
                for col, w in enumerate((QLabel(label), slider, spin)): grid.addWidget(w, r, col)
            fields.append((file, sec, key, spin, spin.value()))
        grid.setColumnStretch(1, 1)
        if specs and specs[0][0] == "assists.ini": grid.setColumnStretch(3, 1); grid.setHorizontalSpacing(24)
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
        box.setSpacing(8); settings = QHBoxLayout(); box.addLayout(settings)
        modes = card(settings, "Select Session Mode", 1); line = QHBoxLayout(); modes.addLayout(line); group = QButtonGroup(modes)
        for name in ("Practice", "Hot Lap", "Race", "Drift", "Drag"):
            b = QPushButton(name); b.setObjectName("mode"); b.setCheckable(True); b.setChecked(name == self.mode); group.addButton(b); line.addWidget(b)
            b.clicked.connect(lambda _=False, n=name: self.choose("mode", n))
        foes = QSpinBox(); foes.setRange(1, 23); foes.setValue(self.opponents); foes.setPrefix("Race opponents: ")
        foes.valueChanged.connect(lambda v: self.choose("opponents", v)); modes.addWidget(foes)
        foes.setVisible(self.mode == "Race")
        laps = QSpinBox(); laps.setRange(1, 100); laps.setValue(self.laps); laps.setPrefix("Race laps: ")
        laps.valueChanged.connect(lambda v: self.choose("laps", v)); modes.addWidget(laps)
        laps.setVisible(self.mode == "Race"); group.buttonClicked.connect(lambda b: laps.setVisible(b.text() == "Race"))
        level = QSpinBox(); level.setRange(70, 100); level.setValue(self.ai_level); level.setPrefix("AI strength: "); level.setSuffix(" %")
        level.valueChanged.connect(lambda v: self.choose("ai_level", v)); modes.addWidget(level)
        rivals = QPushButton(); modes.addWidget(rivals)
        def label(): rivals.setText(f"AI cars: {len(self.ai_cars)} picked" if self.ai_cars else "AI cars: same as mine")
        rivals.clicked.connect(lambda _=False: self.guard(lambda: (self.pick_ai_cars(), label()))); label()
        for w in (level, rivals):
            w.setVisible(self.mode in ("Race", "Drag"))
            group.buttonClicked.connect(lambda b, w=w: w.setVisible(b.text() in ("Race", "Drag")))
        group.buttonClicked.connect(lambda b: foes.setVisible(b.text() == "Race"))
        sky = card(settings, "", 1); grid = QGridLayout(); grid.setHorizontalSpacing(18); sky.addLayout(grid)
        head = QLabel("Time and Weather"); head.setStyleSheet("font-size:17px;font-weight:bold"); grid.addWidget(head, 0, 0, Qt.AlignTop)
        def cell(n):
            column = QVBoxLayout(); column.setSpacing(2); grid.addLayout(column, *{0: (1, 0), 2: (2, 0), 3: (1, 1), 4: (2, 1)}[n]); return column
        low, high = (0.0, 23.5) if self.csp_installed_now() else (8.0, 18.0)
        clock = QLabel(); slider = QSlider(Qt.Horizontal); slider.setRange(int(low * 2), int(high * 2)); slider.setValue(int(min(max(self.hour, low), high) * 2))
        def show_time(v): clock.setText(f"Time: {v // 2:02d}:{(v % 2) * 30:02d}")
        def tick(v): show_time(v); self.choose("hour", v / 2)
        slider.valueChanged.connect(tick); show_time(slider.value()); c = cell(0); c.addWidget(clock); c.addWidget(slider)
        weather = QComboBox(); fill_combo(weather, self.game(), "weather", folders(self.game() / "content/weather"))
        if self.weather: select(weather, self.weather)
        else: self.weather = weather.currentData() or ""
        weather.currentIndexChanged.connect(lambda _: self.choose("weather", weather.currentData() or "")); c = QVBoxLayout(); c.setSpacing(2); c.addWidget(QLabel("Weather")); c.addWidget(weather); grid.addLayout(c, 0, 1)

        for n, (key, text, low, high, unit) in enumerate((("grip", "Grip", 80, 100, " %"), ("air", "Air temperature", 0, 36, " \u00b0C"), ("road", "Track temperature", 0, 60, " \u00b0C")), 2):
            label, bar = QLabel(), QSlider(Qt.Horizontal); bar.setRange(low, high); bar.setValue(getattr(self, key))
            def show(v, label=label, text=text, unit=unit): label.setText(f"{text}: {v}{unit}")
            def move(v, key=key, show=show): show(v); self.choose(key, v)
            bar.valueChanged.connect(move); show(bar.value()); c = cell(n); c.addWidget(label); c.addWidget(bar)
        length = QWidget(); length.setObjectName("in"); across = QHBoxLayout(length); across.setContentsMargins(0,0,0,0)
        hours, mins = QSpinBox(), QSpinBox(); hours.setRange(0, 24); mins.setRange(0, 59); mins.setSingleStep(5)
        hours.setSuffix(" h"); mins.setSuffix(" min"); hours.setValue(self.minutes // 60); mins.setValue(self.minutes % 60)
        across.addWidget(QLabel("Session length")); across.addWidget(hours, 1); across.addWidget(mins, 1); modes.addWidget(length)
        def timed(*_): self.choose("minutes", min(1440, max(1, hours.value() * 60 + mins.value())))
        hours.valueChanged.connect(timed); mins.valueChanged.connect(timed)
        length.setVisible(self.mode not in ("Race", "Drag"))
        group.buttonClicked.connect(lambda b: length.setVisible(b.text() not in ("Race", "Drag")))
        modes.addWidget(QLabel("Spawn point"))
        line, spawns, points = QHBoxLayout(), QButtonGroup(sky), {}; line.setSpacing(8); modes.addLayout(line)
        for text, value in (("Pit", "PIT"), ("Hotlap start", "HOTLAP_START"), ("Start line", "START")):
            b = points[value] = QPushButton(text); b.setObjectName("mode"); b.setCheckable(True); spawns.addButton(b); line.addWidget(b, 1)
            b.clicked.connect(lambda _=False, v=value: self.choose("spawn", v))
        def mark(mode): points.get(self.spawn or {"Hot Lap": "HOTLAP_START", "Race": "START", "Drag": "START"}.get(mode, "PIT"), points["PIT"]).setChecked(True)
        group.buttonClicked.connect(lambda b: mark(b.text())); mark(self.mode)
        modes.addStretch()

        row = settings_row = QHBoxLayout(); box.insertLayout(0, row)
        plan = Preview(0); plan.flex, plan.crop, plan.trim = True, False, True; plan.setMinimumHeight(120); plan.setMaximumHeight(16777215); plan.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        side = card(row, "Track Layout", 1); side.addWidget(plan, 1)
        for kind, title, attr, sub in (("cars", "Select Car", "car", "skin"), ("tracks", "Select Track", "track", "layout")):
            panel = card(row, title, 1); shot = Preview(0); shot.wide, shot.crop = True, False; panel.addWidget(shot); panel.addStretch()
            main, extra = QComboBox(), QComboBox(); pickers = QVBoxLayout(); panel.insertLayout(panel.count() - 1, pickers); pickers.addWidget(main, 1)
            skins = None
            if kind == "cars": pickers.addWidget(extra, 1)
            else:  # layout sits under the map; track skins take its old place
                side.addWidget(extra); skins = QPushButton(); skins.setObjectName("mode"); pickers.addWidget(skins, 1)
                skins.clicked.connect(lambda _=False, m=main, b=skins: self.guard(lambda: self.pick_track_skins(m.currentData() or "", b)))
            fill_combo(main, self.game(), kind, folders(self.game() / "content" / kind))
            select(main, getattr(self, attr))
            def draw(_=None, kind=kind, attr=attr, sub=sub, main=main, extra=extra, shot=shot):
                name, variant = main.currentData() or "", extra.currentData() or ""
                if name: setattr(self, sub, variant); self.remember(kind, name, variant)
                shot.show_path(self.preview(kind, name, variant)); self.save_state()
                if kind == "tracks":
                    ui = self.game() / "content/tracks" / name / "ui"
                    plan.show_path(next((p for p in (ui / variant / "outline.png", ui / "outline.png") if name and p.is_file()), None))
            def fill(_=None, kind=kind, attr=attr, main=main, extra=extra, draw=draw, skins=skins):
                name = main.currentData() or ""; keep = self.remembered(kind, name)
                if name: setattr(self, attr, name)
                extra.blockSignals(True); extra.clear()
                options = folders(self.game() / "content/cars" / name / "skins") if kind == "cars" and name else self.layouts(name) if kind == "tracks" else []
                fill_combo(extra, self.game(), kind, options, name); select(extra, keep)
                extra.blockSignals(False); extra.setVisible(extra.count() > 0); draw()
                if skins: self.label_track_skins(name, skins)
            main.currentIndexChanged.connect(fill); extra.currentIndexChanged.connect(draw); fill()

        settings_row.addItem(settings_row.takeAt(0))  # Track Layout goes last
        for n in range(3):  # three equal cards, however long the names in their lists are
            settings_row.itemAt(n).widget().setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred); settings_row.setStretch(n, 1)
        row = QHBoxLayout(); box.addLayout(row)
        go = QPushButton("\u25b6  Launch Assetto Corsa"); go.setObjectName("launch"); go.clicked.connect(lambda _=False: self.guard(self.launch)); row.addWidget(go, 2)

    def label_track_skins(self, track, button):
        folder = self.game() / "content/tracks" / track
        found = track_skins.available(folder) if track else []
        on = [x for x in track_skins.active(folder) if x in dict(found)] if found else []
        button.setEnabled(bool(found))
        button.setText(f"Track skins: {len(on)} on" if on else "Track skins: off" if found else "No track skins")

    def pick_track_skins(self, track, button):
        folder = self.game() / "content/tracks" / track
        dialog = QDialog(self); dialog.setWindowTitle("Track skins"); dialog.resize(480, 420); box = QVBoxLayout(dialog)
        listing = QListWidget(); box.addWidget(listing); on = track_skins.active(folder)
        for ident, name in track_skins.available(folder):
            item = QListWidgetItem(name, listing); item.setData(Qt.UserRole, ident)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable); item.setCheckState(Qt.Checked if ident in on else Qt.Unchecked)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); box.addWidget(buttons)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
        if dialog.exec() != QDialog.Accepted: return
        items = [listing.item(n) for n in range(listing.count())]
        track_skins.apply(folder, [x.data(Qt.UserRole) for x in items if x.checkState() == Qt.Checked])
        self.label_track_skins(track, button)

    def page_contents(self, box):
        row = QHBoxLayout(); box.addLayout(row)
        for kind, attr, sub, title, second in (("cars", "car", "skin", "Cars", "Livery"), ("tracks", "track", "layout", "Tracks", "Layout")):
            panel = card(row, title, 1); shot = Preview(max(200, QApplication.primaryScreen().availableSize().height() - 500)); panel.addWidget(shot)
            names, variants = QComboBox(), QComboBox()
            for text, combo in ((title[:-1], names), (second, variants)): panel.addWidget(QLabel(text)); panel.addWidget(combo)
            def draw(_=None, kind=kind, attr=attr, sub=sub, shot=shot):
                path = self.preview(kind, getattr(self, attr), getattr(self, sub))
                shot.show_path(path); self.save_state()
            def pick_variant(_=None, kind=kind, attr=attr, sub=sub, variants=variants, draw=draw):
                name = variants.currentData() or ""
                setattr(self, sub, name); self.remember(kind, getattr(self, attr), name); draw()
            def pick(_=None, kind=kind, attr=attr, sub=sub, names=names, variants=variants, draw=draw):
                name = names.currentData() or ""; setattr(self, attr, name); keep = self.remembered(kind, name)
                options = folders(self.game() / "content/cars" / name / "skins") if kind == "cars" else self.layouts(name)
                variants.blockSignals(True); variants.clear(); fill_combo(variants, self.game(), kind, options, name)
                select(variants, keep); setattr(self, sub, variants.currentData() or "")
                variants.blockSignals(False); draw()
            names.currentIndexChanged.connect(pick); variants.currentIndexChanged.connect(pick_variant)
            items = folders(self.game() / "content" / kind)
            names.blockSignals(True); fill_combo(names, self.game(), kind, items); select(names, getattr(self, attr))
            names.blockSignals(False)
            if items: pick()
            else: draw()
        self.car_tools(box)

    def car_tools(self, box):
        tools = card(box, "Car tools (selected car)")
        line = QHBoxLayout(); tools.addLayout(line); line.addWidget(QLabel("Sound from"))
        donor = QComboBox(); fill_combo(donor, self.game(), "cars", folders(self.game() / "content/cars")); line.addWidget(donor, 1)
        buttons = QHBoxLayout(); tools.addLayout(buttons)
        def done(job):
            QMessageBox.information(self, APP_NAME, job())
        self.button(buttons, "Change engine sound", lambda: done(lambda: self.swap_sound(self.car, donor.currentData())))
        self.button(buttons, "Restore sound", lambda: done(lambda: self.restore_sound(self.car)))
        self.button(buttons, "Extract data.acd", lambda: done(lambda: self.extract_acd(self.car)))

    def car_folder(self, car):
        folder = self.game() / "content/cars" / car
        if not car or not folder.is_dir(): raise RuntimeError("Pick a car first.")
        return folder

    def swap_sound(self, car, donor):
        target, source = self.car_folder(car), self.car_folder(donor)
        if car == donor: raise RuntimeError("Pick a different car to take the sound from.")
        bank = source / "sfx" / f"{donor}.bank"
        if not bank.is_file(): raise RuntimeError(f"{donor} has no sound bank.")
        own, shared = source / "sfx/GUIDs.txt", self.game() / "content/sfx/GUIDs.txt"
        if own.is_file(): lines = own.read_text("utf-8-sig", "replace").splitlines()
        elif shared.is_file():  # original cars are listed in the game's shared file
            lines = [x for x in shared.read_text("utf-8-sig", "replace").splitlines()
                     if re.search(r" (bus:|vca:|snapshot:|bank:/common)", x) or f"/cars/{donor}/" in x or x.endswith(f"bank:/{donor}")]
        else: lines = []
        if not any("/cars/" in x for x in lines): raise RuntimeError(f"No sound IDs were found for {donor}.")
        lines = [re.sub(r"bank:/(?!common)(?!Master)[^\s]+$", lambda _: f"bank:/{car}",
                        re.sub(r"event:/cars/[^/\s]+/", lambda _: f"event:/cars/{car}/", x)) for x in lines]
        data = bank.read_bytes()
        sfx, backup = target / "sfx", target / "sfx_original"
        if sfx.is_dir() and not backup.exists(): shutil.copytree(sfx, backup)  # kept once: the true original
        sfx.mkdir(exist_ok=True)
        (sfx / f"{car}.bank").write_bytes(data)
        (sfx / "GUIDs.txt").write_text("\n".join(lines) + "\n", "utf-8")
        return f"{car} now uses the engine sound of {donor}."

    def restore_sound(self, car):
        folder = self.car_folder(car)
        if not (folder / "sfx_original").is_dir(): raise RuntimeError("This car's sound has not been changed here.")
        shutil.rmtree(folder / "sfx", ignore_errors=True); (folder / "sfx_original").rename(folder / "sfx")
        return f"Original sound restored for {car}."

    def extract_acd(self, car):
        folder = self.car_folder(car)
        acd, data = folder / "data.acd", folder / "data"
        if not acd.is_file(): raise RuntimeError("This car has no data.acd.")
        if data.exists(): raise RuntimeError("This car already has a data folder.")
        files = read_acd(acd.read_bytes(), car)
        data.mkdir()
        for name, content in files.items():
            target = self._safe_member_path(data, name); target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        acd.rename(folder / "data.acd.bak")
        return f"Extracted {len(files)} files to {data}. The original is kept as data.acd.bak."

    def page_fix(self, box):
        ready = (self.game() / "acs.exe").is_file()
        def say(job):
            self.guard(lambda: QMessageBox.information(self, APP_NAME, job())); self.show_page("Fix")
        self.proton_card(box)
        row = QHBoxLayout(); box.addLayout(row)
        def fix_card(title, done, about, actions):
            panel = card(row, title, 1)
            state = QLabel("\u2714  Ready" if done else "\u2716  Needs fixing")
            state.setStyleSheet("font-weight:bold;color:" + ("#35d07f" if done else "#ff5a6e")); panel.addWidget(state)
            text = QLabel(about); text.setWordWrap(True); text.setStyleSheet("color:#9aa0ab"); panel.addWidget(text)
            panel.addStretch()
            for index, (label, job) in enumerate(actions):
                self.button(panel, label, job, index == 0).setMinimumHeight(48)
        fix_card("Proton fix", ready and self._fix_is_installed(),
                 "For newer Proton, when CSP says it failed to patch. Undo it before changing Proton.",
                 [("Install", lambda: say(self.install_compatibility_fix)), ("Undo", lambda: say(self.undo_compatibility_fix))])
        fix_card("Font fix", ready and all((self.game() / f).is_file() for f in self.FIX_FONT_FILES),
                 "For the missing segoeui.ttf message.", [("Install", lambda: say(self.install_font_fix))])
        fix_card("Controls fix", ready and controls_complete(cfg_dir() / "controls.ini"),
                 "For the message that controls are not configured correctly.",
                 [("Repair controls.ini", lambda: say(lambda: repair_controls(self.game())))])
        check = card(box, "Game file check")
        grid = QGridLayout(); check.addLayout(grid)
        for index, (label, ok) in enumerate(self.file_check()):
            line = QLabel(("\u2714  " if ok else "\u2716  Missing: ") + label)
            line.setStyleSheet("color:#35d07f" if ok else "color:#ff5a6e"); grid.addWidget(line, index // 2, index % 2)
        system = card(box, "Your system"); system.addWidget(QLabel(self.runtime_info()))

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

    def pick_ai_cars(self):
        dialog = QDialog(self); dialog.setWindowTitle("AI cars"); dialog.resize(600, 500)
        dialog.setStyleSheet("QDialog{background:#1c1d22}")
        box = QVBoxLayout(dialog); box.addWidget(QLabel("Tick the cars the AI can drive. None ticked: same as yours."))
        names = QListWidget(); box.addWidget(names); QScroller.grabGesture(names.viewport(), QScroller.TouchGesture)
        for car in folders(self.game() / "content/cars"):
            item = QListWidgetItem(display_name(self.game(), "cars", car)); item.setData(Qt.UserRole, car)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable); item.setCheckState(Qt.Checked if car in self.ai_cars else Qt.Unchecked); names.addItem(item)
        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); box.addWidget(ok); ok.accepted.connect(dialog.accept); ok.rejected.connect(dialog.reject)
        if dialog.exec():
            items = [names.item(i) for i in range(names.count())]
            self.choose("ai_cars", [x.data(Qt.UserRole) for x in items if x.checkState() == Qt.Checked])

    def launch(self):
        self.save_state()
        game, car, track, mode = self.game(), self.car, self.track, self.mode
        if not (game / "acs.exe").is_file() or not car or not track: raise RuntimeError("Set the game folder, then pick a car and track.")
        cars = 1 + (self.opponents if mode == "Race" else 1 if mode == "Drag" else 0)
        kind = {"Practice": 1, "Race": 3, "Hot Lap": 4, "Drift": 6, "Drag": 7}[mode]
        spawn = self.spawn or {"Hot Lap": "HOTLAP_START", "Race": "START", "Drag": "START"}.get(mode, "PIT")
        hour = self.hour if self.csp_installed_now() else min(max(self.hour, 8.0), 18.0)
        values = {("RACE", "MODEL"): car, ("RACE", "SKIN"): self.skin, ("RACE", "TRACK"): track, ("RACE", "CONFIG_TRACK"): self.layout,
            ("RACE", "CARS"): cars, ("RACE", "RACE_LAPS"): self.laps, ("CAR_0", "MODEL"): "-", ("CAR_0", "SKIN"): self.skin,
            ("SESSION_0", "NAME"): mode, ("SESSION_0", "TYPE"): kind, ("SESSION_0", "SPAWN_SET"): spawn,
            ("SESSION_0", "DURATION_MINUTES"): 0 if mode == "Race" else 60 if mode == "Drag" else self.minutes, ("SESSION_0", "LAPS"): self.laps if mode == "Race" else 0,
            ("LIGHTING", "SUN_ANGLE"): (hour - 13) * 16,
            ("TEMPERATURE", "AMBIENT"): self.air, ("TEMPERATURE", "ROAD"): self.road,
            ("DYNAMIC_TRACK", "SESSION_START"): self.grip, ("DYNAMIC_TRACK", "RANDOMNESS"): 0,
            ("DYNAMIC_TRACK", "SESSION_TRANSFER"): 100, ("DYNAMIC_TRACK", "LAP_GAIN"): 132}
        rivals = [c for c in self.ai_cars if (game / "content/cars" / c).is_dir()] or [car]
        for n in range(1, cars):
            model = rivals[(n - 1) % len(rivals)]
            skins = folders(game / "content/cars" / model / "skins")
            skin = self.skin if model == car else skins[(n - 1) % len(skins)] if skins else ""
            for key, value in (("MODEL", model), ("SKIN", skin), ("AI_LEVEL", self.ai_level), ("DRIVER_NAME", f"AI {n}")): values[(f"CAR_{n}", key)] = value
        if self.weather: values[("WEATHER", "NAME")] = self.weather
        drop_extra_sessions(cfg_dir() / "race.ini"); set_ini(cfg_dir() / "race.ini", values)
        for name, changes in getattr(self, "pending", {}).items(): set_ini(cfg_dir() / "extension" / name, changes)
        getattr(self, "pending", {}).clear()
        if not (game / "steam_appid.txt").exists(): (game / "steam_appid.txt").write_text("244210")
        scope_csp_override((game / "dwrite.dll").is_file())
        env = dict(os.environ)  # only the game gets the CSP override
        if (game / "dwrite.dll").is_file(): env["WINEDLLOVERRIDES"] = "dwrite=n,b"
        if getattr(sys, "frozen", False):  # close first, then the small helper starts the game with the memory freed
            me = str(Path(sys.executable).resolve())
            subprocess.Popen([me, "--session-watcher", "--pid", str(os.getpid()), "--manager", me, "--game", str(game)], creationflags=0x08000208, close_fds=True)
            QApplication.quit()
            return
        subprocess.Popen([str(game / "acs.exe")], cwd=str(game), env=env)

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

    def delete_csp(self):
        if QMessageBox.question(self, APP_NAME, "Delete CSP? This removes dwrite.dll and the extension folder from the game.") != QMessageBox.Yes: return
        (self.game() / "dwrite.dll").unlink(missing_ok=True)
        if (self.game() / "extension").is_dir(): shutil.rmtree(self.game() / "extension")
        scope_csp_override(False); self.show_page("CSP")

    def page_csp(self, outer):
        top = card(outer)
        if not (self.game() / "acs.exe").is_file(): top.addWidget(QLabel("Set the game folder first.")); return
        color, text = self.csp_status(); installed = self.csp_installed_now()
        line = QHBoxLayout(); line.setSpacing(18); top.addLayout(line)
        badge = QLabel("\u2713" if installed else "!"); badge.setAlignment(Qt.AlignCenter); badge.setFixedSize(64, 64)
        badge.setStyleSheet(f"color:{color};border:3px solid {color};border-radius:32px;font-size:32px;font-weight:bold"); line.addWidget(badge)
        label = QLabel(text); label.setWordWrap(True); label.setStyleSheet("font-size:24px;font-weight:bold"); line.addWidget(label, 1)
        self.button(line, "Check again", lambda: self.show_page("CSP"))
        if (self.game() / "dwrite.dll").is_file() or (self.game() / "extension").is_dir(): self.button(line, "Delete CSP", self.delete_csp, True)
        if not hasattr(self, "csp_state"): self.csp_state = {"text": "", "done": True, "refresh": False}
        state = self.csp_state  # kept on the window so leaving the page does not lose a download
        if installed and state["done"]: state["refresh"] = False; return  # versions come back after Delete CSP
        box = card(outer); grid = QGridLayout(); grid.setSpacing(10); box.addLayout(grid); tiles = QButtonGroup(top.parentWidget())
        go = QPushButton(); go.setObjectName("launch")
        def choose(v): self.csp_pick = v; go.setText(f"Install CSP {v}")
        for n, v in enumerate(VERSIONS):
            tag, about = CSP_NOTES.get(v, ("Older", "Earlier release"))
            b = QPushButton(f"{v}   {tag}\n{about}"); b.setObjectName("mode"); b.setCheckable(True); b.setMinimumHeight(76)
            tiles.addButton(b); grid.addWidget(b, n // 3, n % 3); b.clicked.connect(lambda _=False, v=v: choose(v))
            if v == getattr(self, "csp_pick", VERSIONS[0]): b.setChecked(True); choose(v)
        def work(v, game):
            try:
                def fetch(scheme):
                    return urllib.request.urlopen(urllib.request.Request(f"{scheme}://acstuff.club/patch/?get={v}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
                try: response = fetch("https")
                except OSError: response = fetch("http")
                data = io.BytesIO()
                with response as source:
                    total = int(source.headers.get("Content-Length") or 0)
                    while chunk := source.read(262144):
                        data.write(chunk); state["text"] = f"Downloading {v}: {data.tell() >> 20} MB"
                        state["percent"] = data.tell() * 100 // total if total else -1
                with zipfile.ZipFile(data) as package:
                    if "dwrite.dll" not in package.namelist(): raise ValueError("That download is not a CSP package.")
                    state["text"] = "Extracting..."; package.extractall(game)
                scope_csp_override(True)
                (game / "extension").mkdir(exist_ok=True); (game / "extension/ac_manager_version.txt").write_text(v)
                state.update(text=f"CSP {v} installed.", refresh=True)
            except Exception as exc:
                state["text"] = f"Download failed: {exc}"
            state["done"] = True
        bar = QProgressBar(); bar.setTextVisible(False); bar.setFixedHeight(12); box.addWidget(bar)
        status = QLabel(); status.setWordWrap(True); timer = QTimer(status)
        def show():
            status.setText(state["text"]); busy = not state["done"]; percent = state.get("percent", -1)
            bar.setVisible(busy); bar.setRange(0, 100 if percent >= 0 else 0); bar.setValue(max(percent, 0)); go.setEnabled(not busy)
        def poll():
            show()
            if state["done"]:
                timer.stop()
                if state["refresh"]: state["refresh"] = False; self.show_page("CSP")
        timer.timeout.connect(poll)
        if not state["done"] or state["refresh"]: timer.start(300)
        def start():
            if not state["done"]: return
            state.update(text="Connecting...", done=False, percent=-1); show(); timer.start(300)
            threading.Thread(target=work, args=(self.csp_pick, self.game()), daemon=True).start()
        go.clicked.connect(lambda _=False: self.guard(start)); box.addWidget(go); box.addWidget(status); show()

    def page_csp_settings(self, outer):
        base, mine = self.game() / "extension/config", cfg_dir() / "extension"
        if not hasattr(self, "pending"): self.pending = {}
        names = sorted(p.name for p in base.glob("*.ini"))
        files = QComboBox(); files.addItems(names); files.setCurrentText(getattr(self, "csp_file", names[0] if names else ""))
        bar = QHBoxLayout()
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
        self.button(bar, "Import", self.import_csp_settings, True)
        def undo():
            self.load_csp_preset("Before last import"); self.show_page("CSP Settings")
        self.button(bar, "Undo last import", undo); self.button(bar, "Export INI", export)
        self.button(bar, "Reset CSP settings", self.reset_csp_settings)
        saved = self.header
        presets = QComboBox(); presets.addItem("Select a preset..."); presets.addItems(self.csp_presets())
        presets.setCurrentText(getattr(self, "csp_preset", "")); presets.setMinimumWidth(220); saved.addWidget(presets, 0, Qt.AlignTop)
        def choose_preset(index):
            if index: self.load_csp_preset(presets.itemText(index)); self.show_page("CSP Settings")
        presets.activated.connect(lambda i: self.guard(lambda: choose_preset(i)))
        def create_preset():
            name, ok = QInputDialog.getText(self, "Save preset", "Preset name:")
            if not ok: return
            if name.strip() in self.csp_presets() and QMessageBox.question(self, APP_NAME, "Replace that preset?") != QMessageBox.Yes: return
            for file, values in self.pending.items(): set_ini(mine / file, values)
            self.pending.clear(); self.save_csp_preset(name); self.show_page("CSP Settings")
        self.button(saved, "Save as preset", create_preset)
        saved.setAlignment(saved.itemAt(saved.count() - 1).widget(), Qt.AlignTop)
        def keep(name, sec, key, value): self.pending.setdefault(name, {})[(sec, key)] = value; self.csp_later.start(500)
        def current(name, sec, key, default):
            return self.pending.get(name, {}).get((sec, key), read_cached(mine / name).get(sec, key, fallback=default)) or ""
        card(outer).addLayout(bar)
        split = QSplitter(Qt.Horizontal); split.setChildrenCollapsible(False); split.setHandleWidth(12); card(outer, stretch=1).addWidget(split)
        version = clean(read_cached(base / "data_manifest.ini").get("VERSION", "SHADERS_PATCH", fallback=""))
        modules = QListWidget(); modules.setObjectName("mods"); modules.setSpacing(3); modules.setWordWrap(False); QScroller.grabGesture(modules.viewport(), QScroller.TouchGesture)
        column = QWidget(); column.setObjectName("in"); column.setMinimumWidth(260); left = QVBoxLayout(column); left.setContentsMargins(0,0,0,0); split.addWidget(column); search = QLineEdit(); search.setPlaceholderText("Search settings..."); search.setMinimumWidth(0)
        left.addWidget(search); left.addWidget(modules, 1)
        search.textChanged.connect(lambda t: [modules.item(i).setHidden(t.strip().lower() not in modules.item(i).data(Qt.UserRole + 1)) for i in range(modules.count())])
        detail = QWidget(); detail.setObjectName("in"); QVBoxLayout(detail).setContentsMargins(0,0,0,0); right = QScrollArea(); right.setWidgetResizable(True); right.setWidget(detail); right.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); split.addWidget(right); right.setMinimumWidth(320)
        split.setStretchFactor(1, 1); split.setSizes([self.list_width, 1600])
        def list_moved(*_): self.list_width = column.width(); self.later.start(500)
        split.splitterMoved.connect(list_moved)
        right.viewport().setAutoFillBackground(False); modules.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel); modules.verticalScrollBar().setSingleStep(24); right.verticalScrollBar().setSingleStep(24)
        QScroller.grabGesture(right.viewport(), QScroller.TouchGesture)
        ticks = {}
        # modules you can switch come first, "always on" ones last, each group A to Z by the name shown
        names = sorted(names, key=str.casefold)
        for name in names:
            item = QListWidgetItem(); item.setData(Qt.UserRole, name); item.setToolTip(name)
            default, words = csp_info(base / name)
            item.setData(Qt.UserRole + 1, words); item.setSizeHint(QSize(0, 66)); modules.addItem(item)
            line = QWidget(); line.setObjectName("row"); across = QHBoxLayout(line); across.setContentsMargins(6, 0, 8, 0); across.setSpacing(8)
            tick = TapBox(); tick.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
            tick.setChecked(is_on(current(name, "BASIC", "ENABLED", default)))
            tick.toggled.connect(lambda on, n=name: keep(n, "BASIC", "ENABLED", "1" if on else "0"))
            tick.clicked.connect(lambda _, n=name: QTimer.singleShot(0, lambda: show(n)) if n == self.csp_file else None)
            ticks[name] = tick
            tick.setFixedWidth(56)
            title = QLabel(module_name(base / name)); title.setWordWrap(True); title.setMinimumWidth(1); title.setAttribute(Qt.WA_TransparentForMouseEvents)
            across.addWidget(title, 1); across.addWidget(tick); modules.setItemWidget(item, line)
        modules.setMinimumHeight(260)
        bar.addWidget(QLabel(f"{len(names)} modules"))

        def note(form, text):
            label = QLabel(text.replace("/", "/\u200b").replace("%", "%\u200b")); label.setMinimumWidth(1); label.setWordWrap(True); label.setTextFormat(Qt.PlainText); label.setStyleSheet("color:#a9a9b5;font-size:13px"); form.addRow(label)

        def show(name):
            self.csp_file = name; files.setCurrentText(name); module = name
            page = QWidget(); page.setObjectName("in"); form = QFormLayout(page); form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            while detail.layout().count():
                old = detail.layout().takeAt(0).widget(); old.hide(); old.deleteLater()
            detail.layout().addWidget(page)
            if not name: return
            defaults, notes, comments = read_cached(base / name), csp_notes(base / name), csp_comments(base / name)
            about = next((x for x in defaults.sections() if x == "\u2139"), None)
            head = QLabel(module_name(base / name)); head.setWordWrap(True); head.setStyleSheet("font-size:22px;font-weight:bold"); form.addRow(head)
            if version: note(form, "CSP " + version)
            if about:
                for key in ("FULLNAME", "SHORT_DESCRIPTION", "DESCRIPTION"):
                    if defaults.get(about, key, fallback=None): note(form, defaults.get(about, key))
            def rows(name, defaults, notes, comments):
                for sec in defaults.sections():
                    if sec == about: continue
                    title = QLabel(f"<b>{sec.replace('_', ' ').title()}</b>"); form.addRow(title)
                    for key, default in defaults.items(sec):
                        if key.lstrip("_").upper().startswith("HINT"): note(form, default or ""); continue
                        value = clean(current(name, sec, key, default))
                        if key.startswith("__PLUGIN_SETTINGS"):
                            plugin(default or ""); continue
                        if (sec, key) == ("BASIC", "ENABLED") and name == module:
                            w = QCheckBox("Enabled"); w.setChecked(is_on(value))
                            def flip(on, n=name):
                                keep(n, "BASIC", "ENABLED", "1" if on else "0")
                                ticks[n].setChecked(on)
                            w.toggled.connect(flip); form.addRow(w); continue
                        label, tip = "", ""
                        def put(v, a=sec, b=key): keep(name, a, b, v)
                        try:
                            label, tip, kind, data = csp_field(comments.get((sec, key)))
                            if kind == "hidden":
                                kind, tip = "", "Hidden by CSP, may do nothing in game. " + tip
                            folder = script_dir(comments.get((sec, key)))
                            if folder:
                                choices = [(x, clean(read_ini(self.game() / folder / x / "manifest.ini").get("ABOUT", "NAME", fallback="")) or x) for x in folders(self.game() / folder)]
                                if value not in [x for x, _ in choices]: choices.append((value, f"{value} (NOT INSTALLED)"))
                                w = QComboBox()
                                for x, title_text in choices: w.addItem(title_text, x)
                                w.setCurrentIndex(w.findData(value))
                                def switch(_, box=w, f=put): f(box.currentData()); QTimer.singleShot(0, lambda: show(module))
                                w.activated.connect(switch)
                            elif kind == "choice":
                                w = choice_widget(data, value, put)
                            elif kind == "bool" or (not kind and value in ("0", "1")):
                                yes, no = data or ("1", "0")
                                w = QCheckBox(); w.setChecked(value.lower() == yes.lower())
                                w.toggled.connect(lambda on, f=put, y=yes, n=no: f(y if on else n))
                            else:
                                limits = slider_range(comments.get((sec, key)), clean(default or ""))
                                if limits: w = slider_widget(limits, value, put)
                                else: w = QLineEdit(value); w.textEdited.connect(put)
                        except Exception as exc:  # never let one setting hide the ones after it
                            w = QLineEdit(value); w.textEdited.connect(put); tip = f"Shown as plain text: {exc}"
                        row = QFrame(); row.setObjectName("opt"); across = QHBoxLayout(row); across.setContentsMargins(14, 8, 14, 8)
                        text = QLabel(label if 0 < len(label) <= 50 else key.replace("_", " ").capitalize()); text.setWordWrap(True); text.setMinimumWidth(1)
                        across.addWidget(text, 2); across.addWidget(w, 0 if isinstance(w, QCheckBox) else 3); form.addRow(row)
                        hint = tip or (notes.get((sec, key), "") if not comments.get((sec, key)) else label if len(label) > 50 else "")
                        if hint: note(form, hint)
            def plugin(spec):  # "SECTION/KEY, extension/state/lua/group/{0}__settings.ini"
                try: source, target = (x.strip() for x in spec.split(",", 1)); sec, key = source.split("/", 1)
                except ValueError: return
                folder = script_dir(comments.get((sec, key)))
                script = clean(current(module, sec, key, defaults.get(sec, key, fallback="")))
                schema = self.game() / folder / script / "settings.ini"
                if folder and script and schema.is_file():
                    rows(target.removeprefix("extension/").replace("{0}", script), read_ini(schema), csp_notes(schema), csp_comments(schema))
            if not defaults.has_option("BASIC", "ENABLED"):
                box = QCheckBox("Enabled"); box.setChecked(ticks[module].isChecked())
                box.toggled.connect(ticks[module].setChecked); ticks[module].toggled.connect(box.setChecked); form.addRow(box)
            total = sum(1 for sec in defaults.sections() if sec != about for key, _ in defaults.items(sec) if not key.lstrip("_").upper().startswith(("HINT", "PLUGIN")))
            note(form, f"{total} settings in {module}")
            rows(module, defaults, notes, comments)
            right.verticalScrollBar().setValue(0)

        modules.currentItemChanged.connect(lambda it, _: show(it.data(Qt.UserRole)) if it else None)
        start = getattr(self, "csp_file", "")  # first visit: the top of the list
        if names: modules.setCurrentRow(names.index(start) if start in names else 0)

    def reset_csp_settings(self):
        if QMessageBox.question(self, APP_NAME, "Reset all CSP settings to default? Your saved settings are kept as the preset \"Before reset\".") != QMessageBox.Yes: return
        self.save_csp_preset("Before reset")
        mine = cfg_dir() / "extension"
        for f in mine.glob("*.ini"): f.unlink()
        for f in mine.glob("state/lua/*/*__settings.ini"): f.replace(f.with_name(f.name + ".bak"))  # script settings
        self.pending.clear(); self.csp_preset = ""; self.show_page("CSP Settings")

    def warm_up(self):
        """Read the CSP files a few at a time after start, so CSP Settings opens sooner."""
        waiting = sorted((self.game() / "extension/config").glob("*.ini"))
        def step():
            for path in waiting[:4]:
                try: csp_info(path)
                except OSError: pass
            del waiting[:4]
            if waiting: QTimer.singleShot(30, step)
        QTimer.singleShot(400, step)

    def csp_presets(self):
        return folders(cfg_dir() / "csp_presets")

    def save_csp_preset(self, name):
        """Keep a copy of every CSP settings file under a name."""
        name = re.sub(r'[<>:"/\\|?*]', "_", name).strip(" .")
        if not name: raise RuntimeError("Type a name for the preset.")
        self.flush_csp()
        folder = cfg_dir() / "csp_presets" / name
        shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
        for f in (cfg_dir() / "extension").glob("*.ini"): shutil.copy2(f, folder / f.name)
        self.csp_preset = name

    def load_csp_preset(self, name):
        source, target = cfg_dir() / "csp_presets" / name, cfg_dir() / "extension"
        if not source.is_dir(): raise RuntimeError("That preset no longer exists.")
        files = {f.name: f.read_bytes() for f in source.glob("*.ini")}  # read first: it may be the backup itself
        self.save_csp_preset("Before last switch")
        target.mkdir(parents=True, exist_ok=True)
        for f in target.glob("*.ini"): f.unlink()
        for filename, data in files.items(): (target / filename).write_bytes(data)
        getattr(self, "pending", {}).clear(); self.csp_preset = name

    def apply_csp_ini(self, filename, data):
        """Merge an imported .ini into the CSP settings file it belongs to and return that file's name."""
        text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
        lines = [x.strip() for x in text.splitlines()]
        while lines and not lines[0].lstrip().startswith("["): lines.pop(0)  # text above the first section breaks parsing
        new = configparser.ConfigParser(strict=False, interpolation=None, allow_no_value=True, delimiters=("=",), inline_comment_prefixes=(";",))
        new.optionxform = str; new.read_string("\n".join(lines))
        values = {(s, k): v for s in new.sections() for k, v in new.items(s) if v is not None}
        if not values: raise RuntimeError(f"{filename} has no settings in it.")
        known = {f.name.lower(): f for f in (self.game() / "extension/config").glob("*.ini")}
        if not known: raise RuntimeError("Install CSP and set the game folder first.")
        folder = cfg_dir() / "extension"
        groups = {}  # module file -> {(section, key): value}
        if not any(":" in s for s, _ in values):  # some presets use MODULE/SECTION, whatever their version
            values = {(s.replace("/", ":", 1), k): v for (s, k), v in values.items()}
        skipped = []  # settings that could not be matched to a module: reported, never dropped silently
        full = list(dict.fromkeys(s for s, _ in values if ":" in s))
        full += [x for x in new.sections() if ":" in x and x not in full]
        if full:  # full preset: sections are named MODULE:SECTION
            listed = new.get("CONFIGURATION", "AFFECTED_SECTIONS", fallback="")
            modules = {x.strip().lower() + ".ini" for x in listed.split(",") if x.strip()}
            modules |= {x.split(":")[0].strip().lower() + ".ini" for x in full}
            groups = {known[m].name: {} for m in modules if m in known}
            for (sec, key), value in values.items():
                module, _, section = (part.strip() for part in sec.partition(":"))
                target = known.get(module.lower() + ".ini")
                if section and target: groups[target.name][(section, key)] = value
                elif sec != "CONFIGURATION": skipped.append(f"{sec} {key}")
        else:
            wanted = re.sub(r"(\s*\(\d+\)| - copy)+(?=\.ini$)", "", Path(filename).name.lower())
            if wanted in known: groups[known[wanted].name] = values
            else:  # any other name: send each setting to the one module that has it
                configs = {f.name: read_ini(f) for f in known.values()}
                for (sec, key), value in values.items():
                    owners = [n for n, c in configs.items() if any(x.lower() == sec.lower() and c.has_option(x, k) for x in c.sections() for k, _ in c.items(x) if k.lower() == key.lower())]
                    if len(owners) == 1: groups.setdefault(owners[0], {})[(sec, key)] = value
                    else: skipped.append(f"{sec} {key}")
        if not groups: raise RuntimeError(f"No installed CSP module uses the settings in {filename}.")
        folder.mkdir(parents=True, exist_ok=True)
        switched_off, kept_on = [], False
        for name, items in groups.items():
            config = read_ini(known[name.lower()])
            spelling = {(a.lower(), b.lower()): (a, b) for a in config.sections() for b, _ in config.items(a)}
            items = {spelling.get((a.lower(), b.lower()), (a, b)): v for (a, b), v in items.items()}
            groups[name] = items
            if name.lower() == "lighting_fx.ini":  # CSP's LightingFX is meant to stay on, even if a preset says ENABLED=0
                for spot, v in items.items():
                    if spot[0].upper() == "BASIC" and spot[1].upper() == "ENABLED" and not is_on(v): items[spot], kept_on = "1", True
            if full:  # a full preset replaces the module; anything it leaves out goes back to default
                old = folder / name
                if old.exists(): shutil.copy2(old, str(old) + ".bak"); old.unlink()
            if items: set_ini(folder / name, items)
            getattr(self, "pending", {}).pop(name, None)
            saved = read_ini(folder / name)
            if any(clean(saved.get(a, b, fallback="")) != clean(v) for (a, b), v in items.items()):
                raise RuntimeError(f"{name} could not be saved correctly.")
            if not is_on(saved.get("BASIC", "ENABLED", fallback=config.get("BASIC", "ENABLED", fallback="1"))):
                switched_off.append(name)
        self.csp_file = sorted(groups)[0]
        result = ", ".join(sorted(groups)) if len(groups) < 4 else f"{len(groups)} CSP modules"
        for key, what in (("CONTROLLER", "weather-controllers"), ("IMPLEMENTATION", "weather")):
            wanted = clean(groups.get("weather_fx.ini", {}).get(("BASIC", key), ""))
            if wanted and not (self.game() / "extension" / what / wanted).is_dir():
                result += f"\nWARNING: this preset needs \"{wanted}\" in extension/{what}, which is not installed. The game may render black. Install it (e.g. Pure) or pick another in Weather FX."
        if kept_on: result += f"\n{filename} had LightingFX off; it was kept on."
        if switched_off: result += "\nSwitched off, so no effect in game until enabled: " + ", ".join(switched_off)
        if skipped: result += f"\n{filename}: {len(skipped)} settings NOT applied, e.g. " + ", ".join(skipped[:4])
        return result

    def import_csp_settings(self):
        paths = self.pick_files("CSP settings", "CSP settings (*.zip *.ini *.7z *.rar)")
        if not paths: return
        done, problems = [], []
        self.save_csp_preset("Before last import")
        def put(name, data):
            try: done.append(self.apply_csp_ini(Path(name.replace("\\", "/")).name, data))
            except Exception as exc: problems.append(str(exc))
        for path in map(Path, paths):
            if path.suffix.lower() == ".ini": put(path.name, path.read_bytes()); continue
            for name, file in self.unpacked(path):
                if name.lower().endswith(".ini"): put(name, file.read_bytes())
        if not done: raise RuntimeError("\n".join(problems[:5]) or "No .ini files were found in what you picked.")
        self.save_csp_preset(Path(paths[0]).stem)
        QMessageBox.information(self, APP_NAME, "\n".join(["Applied to: " + ", ".join(done)] + problems[:5])); self.show_page("CSP Settings")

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
            bar = QSlider(Qt.Horizontal); bar.setMinimumWidth(200); grid.setColumnStretch(1, 1); top = 100000 if key == "RENDER_DISTANCE" else extra[1]
            bar.setRange(int(extra[0] * scale), int(top * scale)); bar.setValue(int(value * scale))
            bar.valueChanged.connect(lambda v: w.setValue(v / scale if decimal else v))
            w.valueChanged.connect(lambda v: (bar.blockSignals(True), bar.setValue(int(v * scale)), bar.blockSignals(False), save(v)))
            grid.addWidget(bar, row, 1); grid.addWidget(w, row, 2); return
        grid.addWidget(w, row, 1, 1, 2)

    def apply_gfx_preset(self, path):
        data, count = read_ini(Path(path)), 0
        known = {(x[0], x[1], x[2]) for x in ALL_GFX}
        for name in data.sections():
            file, section = name.split("|", 1) if "|" in name else (V, name)
            for key, value in data.items(name):
                if "|" not in name and (G, section, key) in known: file = G
                if (file, section, key) in known and value is not None: self.gfx_set(file, section, key, value); count += 1
        if not count: raise RuntimeError("No graphics settings were found in that file.")
        return count

    def import_ini(self, path):
        """Ask what a loose .ini is (with a best guess) and put it where the game reads it."""
        sections = {x.split("|")[-1] for x in read_ini(path).sections()}
        kinds = ["CSP setting", "Post-processing filter", "Video / graphics preset", "Controls preset"]
        if (self.game() / "extension/config" / path.name).is_file(): guess = 0
        elif sections & {"TONEMAPPING", "YEBIS", "COLOR", "GLARE", "DOF"}: guess = 1
        elif sections & {"VIDEO", "DX11"}: guess = 2
        elif "CONTROLLERS" in sections: guess = 3
        else: guess = 0
        kind, ok = QInputDialog.getItem(self, "Import INI", f"What is {path.name}?", kinds, guess, False)
        if not ok: return None
        if kind == kinds[2]:
            self.apply_gfx_preset(path); return f"{kind}: {path.name}"
        if kind == kinds[3]:
            if not controls_complete(path): raise RuntimeError("That is not a complete controls file.")
            target = cfg_dir() / "controls.ini"
        else:
            target = self.game() / "system/cfg/ppfilters" / path.name
        if kind == kinds[0]:
            self.save_csp_preset("Before last import")
            done = self.apply_csp_ini(path.name, path.read_bytes()); self.save_csp_preset(path.stem)
            return f"{kind}: {done}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists(): shutil.copy2(target, str(target) + ".bak")
        shutil.copy2(path, target)
        return f"{kind}: {path.name}"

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
            count = self.apply_gfx_preset(path)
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
        paths = self.pick_files("Post-processing filter", "PP filters (*.zip *.ini *.7z *.rar)")
        if not paths: return
        target = self.game() / "system/cfg/ppfilters"; target.mkdir(parents=True, exist_ok=True); count = 0
        for path in map(Path, paths):
            if path.suffix.lower() == ".ini": shutil.copy2(path, target / path.name); count += 1; continue
            files = {n: f.read_bytes() for n, f in self.unpacked(path)}
            inside = [n for n in files if "ppfilters/" in n.lower()]
            for name in inside or [n for n in files if n.lower().endswith(".ini")]:
                relative = name[name.lower().index("ppfilters/") + 10:] if inside else Path(name).name
                dest = self._safe_member_path(target, relative); dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(files[name]); count += 1
        if not count: raise RuntimeError("No filter .ini files were found in what you picked.")
        QMessageBox.information(self, APP_NAME, f"Imported {count} filter files to {target}"); self.show_page("Graphics")

    def page_controls(self, box):
        top = QGridLayout(); card(box, "Input device").addLayout(top)
        self.quick(top, 0, "Using", "controls.ini", "HEADER", "INPUT_METHOD", [("Keyboard", "KEYBOARD"), ("Gamepad", "X360"), ("Wheel", "WHEEL")], "KEYBOARD")
        picker = top.itemAtPosition(0, 1).widget()
        picker.currentIndexChanged.connect(lambda _: QTimer.singleShot(0, lambda: self.show_page("Controls")))
        device = picker.currentData()
        wheel_tabs = ["Wheel setup", "Wheel buttons", "Force feedback"] if device == "WHEEL" else []
        bindings, feel, *wheel = self.tabs(box, ["Key Bindings", "Sensitivity"] + wheel_tabs)
        pads = "-1|A|B|X|Y|LSHOULDER|RSHOULDER|DPAD_UP|DPAD_DOWN|DPAD_LEFT|DPAD_RIGHT|BACK".split("|")
        bindings.addWidget(QLabel("Tap a box, then press a key. Esc cancels."))
        key = lambda label, section, name="KEY", default="-1": (label, section, name, default)
        pick = lambda text: [key(*item.split(":")) for item in text.split(",")]
        keyboard = [key("Accelerate", "KEYBOARD", "GAS", "0x26"), key("Brake", "KEYBOARD", "BRAKE", "0x28"),
                    key("Steer left", "KEYBOARD", "LEFT", "0x25"), key("Steer right", "KEYBOARD", "RIGHT", "0x27")]
        groups = {
            "Driving": keyboard + pick("Gear up:GEARUP,Gear down:GEARDN,Handbrake:HANDBRAKE,Starter:STARTER,Mouse steering:MOUSE_STEERING,Toggle AI:ACTIVATE_AI,Reset race:RESET_RACE"),
            "Car": pick("ABS:ABS,ABS up:ABSUP,ABS down:ABSDN,Traction control:TRACTION_CONTROL,Traction up:TCUP,Traction down:TCDN,Turbo up:TURBOUP,Turbo down:TURBODN,"
                        "Engine brake up:ENGINE_BRAKE_UP,Engine brake down:ENGINE_BRAKE_DN,Brake bias forward:BALANCEUP,Brake bias back:BALANCEDN,MGU-K delivery up:MGUK_DELIVERY_UP,"
                        "MGU-K delivery down:MGUK_DELIVERY_DN,MGU-K recovery up:MGUK_RECOVERY_UP,MGU-K recovery down:MGUK_RECOVERY_DN,MGU-H mode:MGUH_MODE,DRS:DRS,KERS:KERS,"
                        "Auto shifter:AUTO_SHIFTER,Headlights:ACTION_HEADLIGHTS,Flash headlights:ACTION_HEADLIGHTS_FLASH,Horn:ACTION_HORN"),
            "View & UI": pick("Change camera:ACTION_CHANGE_CAMERA,Look left:GLANCELEFT,Look right:GLANCERIGHT,Look back:GLANCEBACK,Hide apps:HIDE_APPS,Ideal line:IDEAL_LINE,"
                              "Driver names:DRIVER_NAMES,Show damage:SHOW_DAMAGE,Hide damage:HIDE_DAMAGE,Celebrate:ACTION_CELEBRATE,Claim:ACTION_CLAIM"),
            "Replay": pick("Start replay:START_REPLAY,Pause replay:PAUSE_REPLAY,Fast forward:FFWD,Rewind:REV,Slow motion:SLOWMO,Next lap:NEXT_LAP,Previous lap:PREVIOUS_LAP,"
                           "Player car:PLAYER_CAR,Next car:NEXT_CAR,Previous car:PREVIOUS_CAR"),
        }
        for layout, binds in zip(self.tabs(bindings, list(groups)), groups.values()):
            columns = QHBoxLayout(); columns.setSpacing(28); layout.addLayout(columns)
            half = (len(binds) + 1) // 2
            for part in (binds[:half], binds[half:]):
                column = QVBoxLayout(); columns.addLayout(column, 1)
                grid = QGridLayout(); grid.setVerticalSpacing(8); grid.setColumnStretch(0, 1); column.addLayout(grid)
                for i, (label, section, name, default) in enumerate(part):
                    b = KeyButton(cfg_dir() / "controls.ini", section, name, default); b.setFixedWidth(190)
                    grid.addWidget(QLabel(label), i, 0); grid.addWidget(b, i, 1)
                    if device == "X360" and section != "KEYBOARD":  # gamepad button beside the key
                        pad = QComboBox(); now = read_ini(cfg_dir() / "controls.ini").get(section, "XBOXBUTTON", fallback="-1") or "-1"
                        pad.addItems(pads if now in pads else [now] + pads); pad.setCurrentText(now)
                        pad.currentTextChanged.connect(lambda v, s=section: self.guard(lambda: set_ini(cfg_dir() / "controls.ini", {(s, "XBOXBUTTON"): v})))
                        grid.addWidget(pad, i, 2)
                column.addStretch()
        sets = {
            "KEYBOARD": ("KEYBOARD", [("STEERING_SPEED", "Steering speed", .1, 5.0, 1.75), ("STEERING_OPPOSITE_DIRECTION_SPEED", "Counter-steer speed", .1, 8.0, 2.5),
                ("STEER_RESET_SPEED", "Return speed", .1, 5.0, 1.8), ("STEER_GAIN", "Speed sensitivity", 0.0, 1.0, .18), ("MINIMUM_STEERING", "Minimum steering", 0.0, 1.0, 0.0),
                ("LOOKAHEAD_POINTS", "Look-ahead points", 0, 20, 6), ("MOUSE_SPEED", "Mouse speed", 0.0, 1.0, .1)]),
            "X360": ("X360", [("STEER_GAMMA", "Steering gamma", 1.0, 4.0, 2.0), ("STEER_FILTER", "Steering filter", 0.0, .99, .7), ("SPEED_SENSITIVITY", "Speed sensitivity", 0.0, 1.0, .1),
                ("STEER_DEADZONE", "Deadzone", 0.0, .5, 0.0), ("STEER_SPEED", "Steering speed", 0.0, 1.0, .2), ("RUMBLE_INTENSITY", "Rumble", 0.0, 1.0, .5)]),
            "WHEEL": ("STEER", [("LOCK", "Steering lock (degrees)", 40, 1440, 900), ("SCALE", "Steering scale", .1, 2.0, 1.0), ("STEER_GAMMA", "Steering gamma", .5, 3.0, 1.0),
                ("STEER_FILTER", "Steering filter", 0.0, .99, 0.0), ("SPEED_SENSITIVITY", "Speed sensitivity", 0.0, 1.0, 0.0), ("FF_GAIN", "Force feedback gain", 0.0, 2.0, 1.0), ("FILTER_FF", "Force feedback filter", 0.0, .99, 0.0), ("FF_DAMPER", "Force feedback damper", 0.0, 1.0, 0.0)]),
        }
        extras = QGridLayout(); feel.addLayout(extras)
        onoff = [("Off", "0"), ("On", "1")]
        if device == "X360":
            self.quick(extras, 0, "Steering stick", "controls.ini", "X360", "STEER_THUMB", [("Left", "LEFT"), ("Right", "RIGHT")], "LEFT")
        elif device != "WHEEL":
            self.quick(extras, 0, "Mouse steering", "controls.ini", "KEYBOARD", "MOUSE_STEER", onoff, "0")
            self.quick(extras, 1, "Mouse gas and brake", "controls.ini", "KEYBOARD", "MOUSE_ACCELERATOR_BRAKE", onoff, "0")
        section, rows = sets.get(device, sets["KEYBOARD"])
        self.settings_rows(feel, [("controls.ini", section, *row) for row in rows]
            + [r for r in MORE["Controls"] if r[1] == "ADVANCED"])
        if not wheel: return
        setup, buttons, ffb = wheel
        unique = list({(r[0], r[1], r[2]): r for r in MORE["Controls"] if r[1] != "ADVANCED"}.values())
        effects = [r for r in unique if r[0] == "ff_post_process.ini" or r[1].startswith("FF_")]
        presses = [r for r in unique if r not in effects and (r[2] == "BUTTON" or (r[2] == "JOY" and "button" in r[3] or "wheel device" in r[3]))]
        self.settings_rows(setup, [r for r in unique if r not in effects and r not in presses])
        self.settings_rows(buttons, presses)
        grid = QGridLayout(); ffb.addLayout(grid)
        self.quick(grid, 0, "FFB curve type", "ff_post_process.ini", "HEADER", "TYPE", [("Gamma", "GAMMA"), ("LUT", "LUT")], "GAMMA")
        luts = sorted(p.name for p in cfg_dir().glob("*.lut"))
        if luts: self.quick(grid, 1, "LUT file", "ff_post_process.ini", "LUT", "CURVE", [(n, n) for n in luts], luts[0])
        self.settings_rows(ffb, effects)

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
        """(version, is_arm64ec). Android containers rarely name Proton, so look through every setting."""
        text = " ".join(os.environ.values()).lower()
        match = re.search(r"((?:ge-)?proton)[\s_-]*(\d+(?:[.-]\d+)+)", text)
        arm64ec = "arm64ec" in text
        if not arm64ec and os.name == "nt":
            try:
                process, native = ctypes.c_ushort(), ctypes.c_ushort()
                kernel = ctypes.windll.kernel32
                kernel.GetCurrentProcess.restype = ctypes.c_void_p
                kernel.IsWow64Process2.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
                if kernel.IsWow64Process2(kernel.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)):
                    arm64ec = native.value == 0xAA64
            except (AttributeError, OSError):
                pass
        if not match:
            return "Unable to detect", arm64ec
        name = "GE-Proton " if match.group(1).startswith("ge") else "Proton "
        return name + match.group(2), arm64ec

    def wine_version(self):
        try:
            get = ctypes.windll.ntdll.wine_get_version
            get.restype = ctypes.c_char_p
            return get().decode()
        except (AttributeError, OSError):
            return "Unable to detect"

    def proton_card(self, box):
        version, arm64ec = self.detect_proton_version()
        panel = card(box, "Proton version")
        head = QLabel(version + ("  (ARM64EC likely)" if arm64ec else ""))
        head.setStyleSheet("font-size:22px;font-weight:bold"); panel.addWidget(head)
        wine = self.wine_version()
        if version.startswith(("Proton 9.", "Proton 9-")):
            advice = "CSP usually works on Proton 9.0 ARM64EC, so you should not need the Proton fix."
        elif version != "Unable to detect":
            advice = "If CSP says it failed to patch Assetto Corsa, install the Proton fix below."
        else:
            advice = "Your container does not report its Proton version. Check it in the container settings."
        text = QLabel(f"Wine version: {wine}\nProton is the layer that runs the Windows game on your phone. {advice}")
        text.setWordWrap(True); text.setStyleSheet("color:#9aa0ab"); panel.addWidget(text)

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

    def install_font_fix(self):
        """Copy the bundled fallback fonts into the game, keeping a copy of any it replaces."""
        game = self.game()
        if not (game / "content").is_dir(): raise RuntimeError("Choose your Assetto Corsa game folder first.")
        homes = [Path(getattr(sys, "_MEIPASS", "") or Path(__file__).resolve().parent), Path(sys.executable).resolve().parent, Path(__file__).resolve().parent]
        sources = {}
        for name in self.FIX_FONT_FILES:
            found = next((h / "fix_package/fonts/system" / Path(name).name for h in homes if (h / "fix_package/fonts/system" / Path(name).name).is_file()), None)
            if not found: raise RuntimeError(f"{Path(name).name} is missing from this app's fix_package folder. Rebuild the app.")
            sources[name] = found
        for name, source in sources.items():
            target, data = game / name, source.read_bytes()
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_file():
                if target.read_bytes() == data: continue
                backup = target.with_name(target.name + ".bak")
                if not backup.exists(): backup.write_bytes(target.read_bytes())
            target.write_bytes(data)
        return "Font fix installed."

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

    def _extract_archive_safely(self, archive: Path, destination: Path, report=lambda percent: None):
        kind = archive.suffix.lower()
        here = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
        tool = next((p for p in (here / "7z.exe", Path(r"C:\Program Files\7-Zip\7z.exe")) if p.is_file()), None)
        if kind == ".zip":
            with zipfile.ZipFile(archive) as package:
                members = [(i, self._safe_member_path(destination, i.filename)) for i in package.infolist()]
                total, done = sum(i.file_size for i, _ in members) or 1, 0
                for info, target in members:
                    if info.is_dir(): target.mkdir(parents=True, exist_ok=True); continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with package.open(info) as source, open(target, "wb") as out:
                        while chunk := source.read(1 << 20):
                            out.write(chunk); done += len(chunk); report(done * 100 // total)
        elif tool:  # 7z.exe handles RAR and 7z, and prints its own percentage
            run = subprocess.Popen([str(tool), "x", "-y", "-p-", "-bso0", "-bse0", "-bsp1", f"-o{destination}", str(archive)],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   creationflags=0x08000000 if os.name == "nt" else 0)
            while chunk := run.stdout.read1(4096):
                found = re.findall(rb"(\d+)%", chunk)
                if found: report(int(found[-1]))
            if run.wait() != 0:
                raise RuntimeError("Could not unpack it. The file may be damaged or password protected.")
        elif kind == ".7z":
            try: import py7zr
            except ImportError: raise RuntimeError("7z files need 7z.exe in the app folder.")
            with py7zr.SevenZipFile(archive) as package: package.extractall(destination)
        else:
            raise RuntimeError("RAR files need 7z.exe in the app folder.")
        report(100)

    def unpacked(self, archive):
        """Yield (path inside the archive, file on disk) for a settings or filter archive."""
        with tempfile.TemporaryDirectory() as folder:
            self._extract_archive_safely(archive, Path(folder))
            for f in sorted(Path(folder).rglob("*")):
                name = f.relative_to(folder).as_posix()
                if f.is_file() and "__MACOSX" not in name and not f.name.startswith("._"): yield name, f

    @staticmethod
    def _classify_mod_roots(staging: Path):
        """Returns (category, folder, name) for each mod; name is None when the archive has no folder of its own."""
        game_tops = {"content", "apps", "extension", "system"}
        for base, dirs, _ in os.walk(staging):  # the archive already copies the game's folder layout
            lower = {d.lower() for d in dirs}
            if "content" in lower or ("apps" in lower and not any(f.lower().startswith("ui_") for f in os.listdir(base))):
                if Path(base).name.lower() not in game_tops:
                    inside_mod = any((Path(base) / n).exists() for n in ("ui", "data", "data.acd", "models.ini"))
                    if not inside_mod:
                        return [("Game files", Path(base), None)]
        found = []
        for base, dirs, files in os.walk(staging):
            here = Path(base)
            names = {f.lower() for f in files}
            subs = {d.lower() for d in dirs}
            category = None
            if (here / "ui" / "ui_car.json").is_file() or "data.acd" in names:
                category = "Cars"
            elif (here / "ui" / "ui_track.json").is_file() or any((here / "ui").glob("*/ui_track.json")) \
                    or "models.ini" in names or any(n.startswith("models_") and n.endswith(".ini") for n in names) \
                    or (here / "data" / "surfaces.ini").is_file():
                category = "Tracks"
            elif here.name.lower() + ".py" in names:
                category = "Python Apps"
            elif here.name.lower() + ".lua" in names or ("manifest.ini" in names and any(n.endswith(".lua") for n in names)):
                category = "Lua Apps"
            if category:
                found.append((category, here, None if here == staging else here.name))
                dirs[:] = []  # everything below belongs to this mod
        if not found:
            for base, dirs, _ in os.walk(staging):
                if {d.lower() for d in dirs} & {"extension", "system"}:
                    return [("Game files", Path(base), None)]
        return found

    def _install_mod_folder(self, category, source_folder, name):
        root = Path(self.ac_root)
        if category == "Game files":
            for item in list(source_folder.rglob("*")):
                if item.is_file():
                    target = root / item.relative_to(source_folder)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(item, target)
            return True
        folder = {"Cars": "content/cars", "Tracks": "content/tracks", "Lua Apps": "apps/lua", "Python Apps": "apps/python"}[category]
        target = root / folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        old = target.with_name(name + ".import_backup")
        if target.exists():
            shutil.rmtree(old, ignore_errors=True)
            target.rename(old)
        try:
            os.replace(source_folder, target)  # a move on the same drive, so nothing is copied twice
        except OSError:
            if old.exists():
                old.rename(target)
            raise
        shutil.rmtree(old, ignore_errors=True)
        return True

    def import_mods(self):
        if not (self.game() / "acs.exe").is_file():
            raise RuntimeError("Set your Assetto Corsa folder first.")
        files, _ = QFileDialog.getOpenFileNames(self, "Select mods", str(Path.home()), "Mods and settings (*.zip *.7z *.rar *.ini)")
        installed, problems = [], []
        for filename in files:
            archive = Path(filename)
            if archive.suffix.lower() == ".ini":
                try:
                    done = self.import_ini(archive)
                    if done: installed.append(done)
                except Exception as exc: problems.append(f"{archive.name}: {exc}")
                continue
            staging = self.game() / "_import_tmp"
            bar = QProgressDialog(f"Unpacking {archive.name}", None, 0, 100, self)
            bar.setWindowModality(Qt.WindowModal); bar.setMinimumDuration(0); bar.setAutoClose(False); bar.setAutoReset(False)
            def report(percent, bar=bar): bar.setValue(percent); QApplication.processEvents()
            try:
                report(0)
                shutil.rmtree(staging, ignore_errors=True)
                staging.mkdir()
                self._extract_archive_safely(archive, staging, lambda percent: report(percent * 9 // 10))
                mods = self._classify_mod_roots(staging)
                bar.hide()
                if not mods:
                    problems.append(f"{archive.name}: no car, track or app found inside.")
                    continue
                listing = "\n".join(f"{kind}: {name or archive.stem}" for kind, _, name in mods[:12])
                question = f"{archive.name}\n\n{listing}\n\nInstall? Existing mods with the same name are replaced."
                if QMessageBox.question(self, "Import", question) != QMessageBox.Yes:
                    continue
                bar.setLabelText(f"Installing {archive.name}"); bar.show(); report(90)
                for number, (kind, source, name) in enumerate(mods, 1):
                    name = name or archive.stem
                    self._install_mod_folder(kind, source, name)
                    installed.append(f"{kind}: {name}"); report(90 + 10 * number // len(mods))
            except Exception as exc:
                problems.append(f"{archive.name}: {exc}")
            finally:
                bar.close(); bar.deleteLater()
                shutil.rmtree(staging, ignore_errors=True)
        if not files:
            return
        self.refresh_contents()
        QMessageBox.information(self, "Import", "\n".join(["Installed:"] + (installed or ["nothing"]) + problems))


def main():
    sys.excepthook = log_crash; qInstallMessageHandler(lambda mode, context, message: log(message))
    apply_ui_scale()
    app = QApplication(sys.argv); app.setStyle("Fusion"); font = app.font(); font.setFamilies(["Segoe UI", "Tahoma", "Arial"]); app.setFont(font); app.setStyleSheet(STYLE + check_style()); glider = SmoothWheel(app); app.installEventFilter(glider)
    try: scope_csp_override(False)
    except OSError: pass
    window = ACContentManager(); window.showMaximized()
    window.warm_up()
    QShortcut(QKeySequence("F11"), window, lambda: window.showMaximized() if window.isFullScreen() else window.showFullScreen())
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
