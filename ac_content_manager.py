from __future__ import annotations

import os
import sys
import shutil
import subprocess
import zipfile
from pathlib import Path

# Run the detached watcher before importing Qt so the background process stays tiny.
if "--session-watcher" in sys.argv[1:]:
    from session_watcher import main as _session_watcher_main
    watcher_args = [arg for arg in sys.argv[1:] if arg != "--session-watcher"]
    raise SystemExit(_session_watcher_main(watcher_args))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QComboBox,
    QCheckBox, QSlider, QLineEdit, QFileDialog, QMessageBox, QFormLayout,
    QListWidget, QTabWidget, QSpinBox, QDoubleSpinBox, QInputDialog,
    QScrollArea, QButtonGroup
)

APP_NAME = "Assetto Corsa Content Manager"
BLUE = "#2587ff"
BG = "#090b10"
SIDEBAR = "#0d1017"
PANEL = "#121722"
PANEL_ALT = "#171e2b"
TEXT = "#eef3fc"
MUTED = "#9aa8bc"
BORDER = "#263247"


class ACContentManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1500, 940)
        self.setMinimumSize(1120, 760)
        self.ac_root = ""
        self.csp_installed = False
        self.csp_version = ""
        self.bindings = {
            "Steer left": "A", "Steer right": "D", "Throttle": "W",
            "Brake": "S", "Handbrake": "Space", "Shift up": "E",
            "Shift down": "Q"
        }
        self._build_ui()
        self._apply_style()
        self.navigate(0)

    def _build_ui(self):
        base = QWidget()
        self.setCentralWidget(base)
        outer = QHBoxLayout(base)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(218)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(16, 22, 16, 18)
        side.setSpacing(7)

        brand = QLabel("AC  <span style='color:#2587ff'>//</span>")
        brand.setObjectName("brand")
        brand.setTextFormat(Qt.RichText)
        side.addWidget(brand)
        sub = QLabel("CONTENT MANAGER")
        sub.setObjectName("muted")
        side.addWidget(sub)
        side.addSpacing(25)

        self.stack = QStackedWidget()
        self.nav_buttons = []
        self.pages = []
        nav_items = [
            ("⌂", "Home", self.home_page),
            ("▣", "Contents", self.contents_page),
            ("⌘", "Controls", self.controls_page),
            ("◉", "Assists", self.assists_page),
            ("▤", "Graphics", self.graphics_page),
            ("◖", "Audio", self.audio_page),
            ("◇", "Apps", self.apps_page),
            ("⚙", "CSP", self.csp_page),
        ]
        for index, (icon, name, builder) in enumerate(nav_items):
            button = QPushButton(f"{icon}    {name}")
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
            self.stack.addWidget(builder())

        self.csp_settings_button = QPushButton("☷    CSP Settings")
        self.csp_settings_button.setObjectName("nav")
        self.csp_settings_button.setCheckable(True)
        self.csp_settings_button.clicked.connect(lambda: self.navigate(8))
        self.csp_settings_button.setVisible(False)
        side.addWidget(self.csp_settings_button)
        self.stack.addWidget(self.csp_settings_page())

        side.addStretch(1)
        version = QLabel("v0.1.0  •  DEVELOPMENT")
        version.setObjectName("muted")
        side.addWidget(version)
        outer.addWidget(self.sidebar)

        content = QVBoxLayout()
        content.setContentsMargins(24, 18, 24, 20)
        content.setSpacing(14)
        outer.addLayout(content, 1)

        top = QHBoxLayout()
        heading = QVBoxLayout()
        self.page_title = QLabel("Home")
        self.page_title.setObjectName("pageTitle")
        self.page_subtitle = QLabel("Choose your car, circuit and session.")
        self.page_subtitle.setObjectName("muted")
        heading.addWidget(self.page_title)
        heading.addWidget(self.page_subtitle)
        top.addLayout(heading)
        top.addStretch(1)

        self.root_label = QLabel("Assetto Corsa folder not set")
        self.root_label.setObjectName("muted")
        top.addWidget(self.root_label)
        choose = QPushButton("Set Game Folder")
        choose.clicked.connect(self.choose_root)
        top.addWidget(choose)
        import_btn = QPushButton("＋  Import Mods")
        import_btn.setObjectName("primarySmall")
        import_btn.clicked.connect(self.import_mods)
        top.addWidget(import_btn)
        content.addLayout(top)
        content.addWidget(self.stack, 1)

    def _apply_style(self):
        self.setStyleSheet(f"""
            * {{ color:{TEXT}; font-family:'Segoe UI'; font-size:13px; }}
            QMainWindow {{ background:{BG}; }}
            QWidget {{ background:transparent; }}
            #sidebar {{ background:{SIDEBAR}; border-right:1px solid {BORDER}; }}
            #brand {{ font-size:31px; font-weight:900; letter-spacing:1px; }}
            #muted {{ color:{MUTED}; font-size:11px; }}
            #pageTitle {{ font-size:25px; font-weight:800; }}
            QPushButton {{ background:{PANEL_ALT}; border:1px solid {BORDER}; border-radius:9px; padding:10px 14px; }}
            QPushButton:hover {{ background:#202b3d; border-color:#47658e; }}
            QPushButton#nav {{ text-align:left; padding:13px 12px; border:1px solid transparent; background:transparent; color:#c6d1e2; font-size:14px; }}
            QPushButton#nav:checked {{ background:#102b4c; border:1px solid #1d5eaa; color:white; }}
            QPushButton#primary, QPushButton#primarySmall {{ background:#126be0; border:1px solid #3995ff; font-weight:700; }}
            QPushButton#primary {{ font-size:18px; padding:18px; }}
            QFrame#panel, QGroupBox {{ background:{PANEL}; border:1px solid {BORDER}; border-radius:12px; }}
            QGroupBox {{ margin-top:12px; padding:16px 12px 12px; font-weight:700; }}
            QLabel#section {{ font-size:15px; font-weight:700; }}
            QLabel#hero {{ font-size:27px; font-weight:800; }}
            QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{ background:#1b2432; border:1px solid #34445d; border-radius:7px; padding:8px; min-height:20px; }}
            QComboBox QAbstractItemView {{ background:#1b2432; selection-background-color:{BLUE}; }}
            QCheckBox {{ spacing:9px; }}
            QCheckBox::indicator {{ width:18px; height:18px; }}
            QSlider::groove:horizontal {{ height:5px; background:#34445d; border-radius:2px; }}
            QSlider::handle:horizontal {{ background:{BLUE}; width:15px; margin:-5px 0; border-radius:7px; }}
            QListWidget {{ background:#0e141e; border:1px solid {BORDER}; border-radius:8px; padding:5px; }}
            QListWidget::item {{ padding:9px; border-radius:6px; }}
            QListWidget::item:selected {{ background:#123b68; }}
            QTabWidget::pane {{ border:1px solid {BORDER}; border-radius:8px; padding:8px; }}
            QTabBar::tab {{ background:#182131; padding:9px 16px; border-radius:6px; margin-right:4px; }}
            QTabBar::tab:selected {{ background:#124c8c; }}
        """)

    def panel(self, title=None):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        if title:
            label = QLabel(title)
            label.setObjectName("section")
            layout.addWidget(label)
        return frame, layout

    def page(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        return widget, layout

    def scroll_page(self):
        page, layout = self.page()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 8, 0)
        body_layout.setSpacing(14)
        scroll.setWidget(body)
        layout.addWidget(scroll)
        return page, body_layout

    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        self.csp_settings_button.setChecked(index == 8)
        names = ["Home", "Contents", "Controls", "Assists", "Graphics", "Audio", "Apps", "CSP", "CSP Settings"]
        subtitles = [
            "Your garage, circuits and session setup.",
            "Browse installed cars, tracks and liveries.",
            "Configure input methods, bindings and steering response.",
            "Configure driving aids for your next session.",
            "Adjust display, details, effects, mirrors and rendering.",
            "Configure game audio levels and output.",
            "Manage installed Python and Lua apps.",
            "Install, update or remove Custom Shaders Patch.",
            "Customize installed CSP features with explanations."
        ]
        self.page_title.setText(names[index])
        self.page_subtitle.setText(subtitles[index])

    def home_page(self):
        page, layout = self.page()
        upper = QHBoxLayout()
        hero, hl = self.panel()
        hero.setMinimumHeight(245)
        title = QLabel("ASSETTO CORSA")
        title.setObjectName("muted")
        hl.addWidget(title)
        heading = QLabel("Ready to hit the track?")
        heading.setObjectName("hero")
        hl.addWidget(heading)
        hl.addWidget(QLabel("Select a session, car and circuit. Your next drive starts here."))
        hl.addStretch(1)
        self.home_car = QComboBox()
        self.home_car.addItems(["Select a car", "Ferrari 488 GT3 Evo", "Porsche 911 GT3 R", "BMW M4 GT3"])
        hl.addWidget(QLabel("Car"))
        hl.addWidget(self.home_car)
        self.home_track = QComboBox()
        self.home_track.addItems(["Select a track", "Monza", "Spa-Francorchamps", "Silverstone", "Nordschleife"])
        hl.addWidget(QLabel("Track"))
        hl.addWidget(self.home_track)
        upper.addWidget(hero, 3)

        session, sl = self.panel("SELECT SESSION MODE")
        self.session = QComboBox()
        self.session.addItems(["Practice", "Hot Lap", "Race", "Drift", "Drag"])
        sl.addWidget(self.session)
        sl.addWidget(QLabel("Starting position"))
        self.start_position = QComboBox()
        self.start_position.addItems(["Pit Lane", "Starting Grid", "Track / Flying Start"])
        sl.addWidget(self.start_position)
        sl.addStretch(1)
        upper.addWidget(session, 2)
        layout.addLayout(upper)

        lower = QHBoxLayout()
        car, cl = self.panel("SELECT CAR")
        cl.addWidget(QLabel("Choose from your installed cars in Contents."))
        open_cars = QPushButton("Browse Cars  →")
        open_cars.clicked.connect(lambda: self.navigate(1))
        cl.addWidget(open_cars)
        lower.addWidget(car)
        track, tl = self.panel("SELECT TRACK")
        tl.addWidget(QLabel("Choose a circuit and layout from your installed tracks."))
        open_tracks = QPushButton("Browse Tracks  →")
        open_tracks.clicked.connect(lambda: self.navigate(1))
        tl.addWidget(open_tracks)
        lower.addWidget(track)
        csp, csl = self.panel("CUSTOM SHADERS PATCH")
        self.home_csp_status = QLabel("CSP not detected")
        csl.addWidget(self.home_csp_status)
        csp_btn = QPushButton("Manage CSP  →")
        csp_btn.clicked.connect(lambda: self.navigate(7))
        csl.addWidget(csp_btn)
        lower.addWidget(csp)
        layout.addLayout(lower)
        launch = QPushButton("▶   LAUNCH ASSETTO CORSA")
        launch.setObjectName("primary")
        launch.clicked.connect(self.launch_game)
        layout.addWidget(launch)
        layout.addStretch(1)
        return page

    def contents_page(self):
        page, layout = self.page()
        tabs = QTabWidget()
        self.car_list = QListWidget()
        self.track_list = QListWidget()
        car_page = QWidget()
        car_layout = QVBoxLayout(car_page)
        car_layout.addWidget(QLabel("Installed cars found in content/cars. Set your game folder to scan."))
        car_layout.addWidget(self.car_list)
        refresh_cars = QPushButton("Refresh Cars")
        refresh_cars.clicked.connect(self.refresh_contents)
        car_layout.addWidget(refresh_cars)
        track_page = QWidget()
        track_layout = QVBoxLayout(track_page)
        track_layout.addWidget(QLabel("Installed tracks found in content/tracks. Set your game folder to scan."))
        track_layout.addWidget(self.track_list)
        refresh_tracks = QPushButton("Refresh Tracks")
        refresh_tracks.clicked.connect(self.refresh_contents)
        track_layout.addWidget(refresh_tracks)
        tabs.addTab(car_page, "Cars")
        tabs.addTab(track_page, "Tracks")
        layout.addWidget(tabs)
        return page

    def refresh_contents(self):
        for widget, folder_name in ((self.car_list, "cars"), (self.track_list, "tracks")):
            widget.clear()
            folder = Path(self.ac_root) / "content" / folder_name if self.ac_root else None
            if folder and folder.is_dir():
                for item in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
                    if item.is_dir():
                        widget.addItem(item.name)
            if widget.count() == 0:
                widget.addItem("No entries found. Set the Assetto Corsa folder and refresh.")

    def controls_page(self):
        page, layout = self.page()
        tabs = QTabWidget()
        methods = QWidget()
        ml = QVBoxLayout(methods)
        p, pl = self.panel("INPUT METHOD")
        self.input_method = QComboBox()
        self.input_method.addItems(["Keyboard", "Xbox 360 Controller (XInput)", "Gamepad / XInput", "Wheel"])
        pl.addWidget(QLabel("Select the device profile you want to configure."))
        pl.addWidget(self.input_method)
        pl.addWidget(QLabel("Device selection is currently a UI setting; live device detection will be added in a later integration pass."))
        ml.addWidget(p)
        tabs.addTab(methods, "Input Method")

        keys = QWidget()
        kl = QVBoxLayout(keys)
        kp, kpl = self.panel("KEY BINDINGS")
        for action, key in self.bindings.items():
            row = QHBoxLayout()
            row.addWidget(QLabel(action))
            row.addStretch(1)
            btn = QPushButton(key)
            btn.clicked.connect(lambda _, a=action, b=btn: self.bind_key(a, b))
            row.addWidget(btn)
            kpl.addLayout(row)
        kl.addWidget(kp)
        tabs.addTab(keys, "Key Bindings")

        sensitivity = QWidget()
        sl = QVBoxLayout(sensitivity)
        sp, spl = self.panel("STEERING SENSITIVITY")
        for name, value in [("Steering speed", 50), ("Steering gamma", 50), ("Speed sensitivity", 20), ("Deadzone", 5), ("Filter", 0)]:
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(value)
            row.addWidget(slider, 1)
            value_label = QLabel(str(value))
            slider.valueChanged.connect(lambda v, label=value_label: label.setText(str(v)))
            row.addWidget(value_label)
            spl.addLayout(row)
        sl.addWidget(sp)
        tabs.addTab(sensitivity, "Steering Sensitivity")
        layout.addWidget(tabs)
        return page

    def bind_key(self, action, button):
        key, ok = QInputDialog.getText(self, "Key Binding", f"Enter a key for {action}:", text=self.bindings[action])
        if ok and key.strip():
            self.bindings[action] = key.strip().upper()
            button.setText(self.bindings[action])

    def assists_page(self):
        page, layout = self.scroll_page()
        p, pl = self.panel("DRIVING ASSISTS")
        form = QFormLayout()
        self.assist_controls = {}
        options = [
            ("ABS", ["Factory", "Off", "1", "2", "3", "4", "5"]),
            ("Traction Control", ["Factory", "Off", "1", "2", "3", "4", "5"]),
            ("Stability Control", ["Off", "On"]),
            ("Auto Clutch", ["Off", "On"]),
            ("Auto Blip", ["Off", "On"]),
            ("Tyre Blankets", ["Off", "On"]),
            ("Fuel Consumption", ["Realistic", "On", "Off"]),
            ("Mechanical Damage", ["100%", "50%", "0%"]),
            ("Ideal Line", ["Off", "On"]),
        ]
        for name, values in options:
            combo = QComboBox()
            combo.addItems(values)
            self.assist_controls[name] = combo
            form.addRow(name, combo)
        pl.addLayout(form)
        layout.addWidget(p)
        layout.addStretch(1)
        return page

    def graphics_page(self):
        page, layout = self.page()
        tabs = QTabWidget()
        sections = ["Display", "Details", "Effects", "Mirrors", "Rendering"]
        self.graphics_controls = {}
        for section in sections:
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            panel, panel_layout = self.panel(section.upper())
            form = QFormLayout()
            if section == "Display":
                self.resolution_mode = QComboBox()
                self.resolution_mode.addItems(["Auto-detect resolution", "Custom resolution"])
                self.resolution_width = QSpinBox()
                self.resolution_width.setRange(640, 16384)
                self.resolution_width.setValue(1920)
                self.resolution_height = QSpinBox()
                self.resolution_height.setRange(480, 8640)
                self.resolution_height.setValue(1080)
                form.addRow("Resolution mode", self.resolution_mode)
                resolution_row = QWidget()
                rr = QHBoxLayout(resolution_row)
                rr.setContentsMargins(0, 0, 0, 0)
                rr.addWidget(QLabel("Width"))
                rr.addWidget(self.resolution_width)
                rr.addWidget(QLabel("Height"))
                rr.addWidget(self.resolution_height)
                form.addRow("Custom resolution", resolution_row)
                self.resolution_mode.currentIndexChanged.connect(lambda i: resolution_row.setEnabled(i == 1))
                resolution_row.setEnabled(False)
                form.addRow("Display mode", self.add_combo(["Fullscreen", "Windowed", "Borderless"]))
                form.addRow("Refresh rate", self.add_combo(["Auto", "60 Hz", "120 Hz", "144 Hz", "165 Hz", "240 Hz"]))
                form.addRow("V-Sync", self.add_combo(["Off", "On"]))
            elif section == "Details":
                for label, opts in [
                    ("World detail", ["Very low", "Low", "Medium", "High", "Ultra"]),
                    ("Shadow resolution", ["Off", "Low", "Medium", "High", "Ultra"]),
                    ("Smoke generation", ["Low", "Medium", "High"]),
                    ("Texture quality", ["Low", "Medium", "High", "Very high"]),
                ]:
                    form.addRow(label, self.add_combo(opts))
            elif section == "Effects":
                for label, opts in [
                    ("Post-processing", ["Off", "Low", "Medium", "High", "Ultra"]),
                    ("Bloom", ["Off", "Low", "Medium", "High"]),
                    ("Motion blur", ["Off", "Low", "Medium", "High"]),
                    ("Depth of field", ["Off", "Low", "Medium", "High"]),
                ]:
                    form.addRow(label, self.add_combo(opts))
            elif section == "Mirrors":
                for label, opts in [
                    ("Mirror resolution", ["Low", "Medium", "High"]),
                    ("Mirror distance", ["50 m", "100 m", "200 m", "300 m", "500 m"]),
                    ("High quality mirrors", ["Off", "On"]),
                ]:
                    form.addRow(label, self.add_combo(opts))
            else:
                for label, opts in [
                    ("Anisotropic filtering", ["Off", "2x", "4x", "8x", "16x"]),
                    ("Anti-aliasing", ["Off", "2x", "4x", "8x"]),
                    ("World detail", ["Low", "Medium", "High"]),
                    ("Rendering mode", ["Auto", "DirectX"]),
                ]:
                    form.addRow(label, self.add_combo(opts))
            panel_layout.addLayout(form)
            tab_layout.addWidget(panel)
            tab_layout.addStretch(1)
            tabs.addTab(tab, section)
        layout.addWidget(tabs)
        return page

    def add_combo(self, options):
        combo = QComboBox()
        combo.addItems(options)
        return combo

    def audio_page(self):
        page, layout = self.page()
        p, pl = self.panel("AUDIO SETTINGS")
        for name, default in [("Master volume", 85), ("Engine volume", 100), ("Opponent volume", 80), ("Effects volume", 80), ("Music volume", 60)]:
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(default)
            row.addWidget(slider, 1)
            value = QLabel(f"{default}%")
            slider.valueChanged.connect(lambda v, label=value: label.setText(f"{v}%"))
            row.addWidget(value)
            pl.addLayout(row)
        form = QFormLayout()
        form.addRow("Audio output", self.add_combo(["System default", "Speakers", "Headphones"]))
        form.addRow("Sample rate", self.add_combo(["Auto", "44.1 kHz", "48 kHz", "96 kHz"]))
        pl.addLayout(form)
        layout.addWidget(p)
        layout.addStretch(1)
        return page

    def apps_page(self):
        page, layout = self.page()
        tabs = QTabWidget()
        self.app_lists = {}
        for kind in ("Python", "Lua"):
            tab = QWidget()
            tl = QVBoxLayout(tab)
            panel, pl = self.panel(f"{kind.upper()} APPS")
            pl.addWidget(QLabel(f"Installed apps from the Assetto Corsa apps/{kind.lower()} folder."))
            listing = QListWidget()
            self.app_lists[kind] = listing
            pl.addWidget(listing)
            refresh = QPushButton("Refresh")
            refresh.clicked.connect(lambda _, k=kind: self.refresh_apps(k))
            pl.addWidget(refresh)
            tl.addWidget(panel)
            tabs.addTab(tab, kind)
        layout.addWidget(tabs)
        return page

    def refresh_apps(self, kind):
        listing = self.app_lists[kind]
        listing.clear()
        folder = Path(self.ac_root) / "apps" / kind.lower() if self.ac_root else None
        if folder and folder.is_dir():
            for item in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
                listing.addItem(item.name)
        if listing.count() == 0:
            listing.addItem("No apps found. Set the game folder and refresh.")

    def csp_page(self):
        page, layout = self.page()
        panel, pl = self.panel("CUSTOM SHADERS PATCH")
        self.csp_status = QLabel("CSP status: not checked")
        self.csp_status.setObjectName("section")
        pl.addWidget(self.csp_status)
        self.csp_version_label = QLabel("Installed version: not detected")
        pl.addWidget(self.csp_version_label)
        pl.addWidget(QLabel("Choose a CSP release. Downloads and installation will be enabled after the installer workflow is connected and verified."))
        self.csp_versions = QComboBox()
        self.csp_versions.addItems(["Select version", "Preview build", "Stable build"])
        pl.addWidget(self.csp_versions)
        row = QHBoxLayout()
        check = QPushButton("Check Installation")
        check.clicked.connect(self.check_csp)
        row.addWidget(check)
        install = QPushButton("Install Selected Version")
        install.clicked.connect(self.csp_install_notice)
        row.addWidget(install)
        uninstall = QPushButton("Uninstall CSP")
        uninstall.clicked.connect(self.uninstall_csp)
        row.addWidget(uninstall)
        pl.addLayout(row)
        layout.addWidget(panel)
        layout.addStretch(1)
        return page

    def csp_settings_page(self):
        page, layout = self.scroll_page()
        intro, il = self.panel("CUSTOM SHADERS PATCH SETTINGS")
        il.addWidget(QLabel("Enable or disable individual features. Descriptions explain what each option changes."))
        self.csp_setting_checks = []
        groups = {
            "Visual Features": [
                ("Extra FX", "Enables additional lighting, shading and visual effects provided by CSP."),
                ("Weather FX", "Enables CSP weather and lighting control when a compatible weather configuration is installed."),
                ("Grass FX", "Adds enhanced grass rendering around supported circuits."),
                ("Tree FX", "Improves the appearance and movement of supported track vegetation."),
            ],
            "Reflections": [
                ("Extra reflections", "Enables CSP's extended reflection system where supported."),
                ("Adjustable reflection distance", "Controls how far reflected objects remain visible."),
                ("Reflection faces per frame", "Limits reflection faces updated in each frame; higher values can increase GPU workload."),
            ],
            "Performance": [
                ("Smart shadows", "Uses CSP shadow optimizations where supported."),
                ("Optimized particles", "Uses optimized particle rendering for supported effects."),
                ("Optimized smoke", "Uses CSP smoke optimizations where supported."),
            ],
            "Miscellaneous": [
                ("Extended physics", "Enables supported CSP extended-physics features for compatible cars."),
                ("GUI enhancements", "Enables additional interface features provided by CSP."),
            ],
        }
        layout.addWidget(intro)
        for group_name, entries in groups.items():
            panel, pl = self.panel(group_name.upper())
            for name, description in entries:
                row = QHBoxLayout()
                text_col = QVBoxLayout()
                title = QLabel(name)
                title.setObjectName("section")
                detail = QLabel(description)
                detail.setObjectName("muted")
                detail.setWordWrap(True)
                text_col.addWidget(title)
                text_col.addWidget(detail)
                row.addLayout(text_col, 1)
                toggle = QCheckBox("Enabled")
                toggle.setChecked(False)
                row.addWidget(toggle)
                pl.addLayout(row)
                self.csp_setting_checks.append((name, toggle))
            layout.addWidget(panel)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        reset = QPushButton("Reset")
        reset.clicked.connect(lambda: [toggle.setChecked(False) for _, toggle in self.csp_setting_checks])
        buttons.addWidget(reset)
        apply_btn = QPushButton("Apply Settings")
        apply_btn.setObjectName("primarySmall")
        apply_btn.clicked.connect(self.csp_settings_notice)
        buttons.addWidget(apply_btn)
        layout.addLayout(buttons)
        return page

    def csp_install_notice(self):
        QMessageBox.information(self, "CSP installer", "CSP download and installation are not connected yet. This page is currently a UI foundation; no files have been changed.")

    def csp_settings_notice(self):
        QMessageBox.information(self, "CSP settings", "These controls are currently a UI prototype. They do not write to CSP configuration files yet.")

    def uninstall_csp(self):
        if not self.ac_root:
            QMessageBox.information(self, "CSP", "Set the Assetto Corsa folder first.")
            return
        QMessageBox.information(self, "CSP", "Automatic CSP removal is not enabled yet. No game files have been changed.")

    def check_csp(self):
        if not self.ac_root:
            QMessageBox.information(self, "CSP", "Set the Assetto Corsa folder first.")
            return
        extension = Path(self.ac_root) / "extension"
        self.csp_installed = extension.is_dir()
        self.csp_settings_button.setVisible(self.csp_installed)
        self.csp_status.setText("CSP files detected" if self.csp_installed else "CSP not detected")
        self.csp_version_label.setText("Installed version: unknown (version parser not implemented)")
        self.home_csp_status.setText("CSP files detected — version unknown" if self.csp_installed else "CSP not detected")
        if self.csp_installed:
            self.navigate(8)
        else:
            self.navigate(7)

    def settings_page(self):
        page, layout = self.page()
        panel, pl = self.panel("LAUNCHER SETTINGS")
        form = QFormLayout()
        self.close_after = QCheckBox("Close manager while Assetto Corsa is running, then reopen it when the game exits")
        self.close_after.setChecked(True)
        form.addRow("Session behavior", self.close_after)
        pl.addLayout(form)
        layout.addWidget(panel)
        return page

    def choose_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Assetto Corsa installation folder", self.ac_root or str(Path.home()))
        if folder:
            self.ac_root = folder
            self.root_label.setText(Path(folder).name)
            self.refresh_contents()
            self.check_csp_silent()

    def check_csp_silent(self):
        extension = Path(self.ac_root) / "extension"
        self.csp_installed = extension.is_dir()
        self.csp_settings_button.setVisible(self.csp_installed)
        if hasattr(self, "csp_status"):
            self.csp_status.setText("CSP files detected" if self.csp_installed else "CSP not detected")
        if hasattr(self, "home_csp_status"):
            self.home_csp_status.setText("CSP files detected — version unknown" if self.csp_installed else "CSP not detected")

    def import_mods(self):
        if not self.ac_root:
            QMessageBox.information(self, "Import Mods", "Set your Assetto Corsa folder first.")
            return
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select mod files", str(Path.home()),
            "Archives and files (*.zip *.7z *.rar *.kn5 *.acd *.ini *.lua *.py);;All files (*.*)"
        )
        if not files:
            return
        category, ok = QInputDialog.getItem(self, "Import Mods", "Choose destination:", ["Cars", "Tracks", "Apps", "Other"], 0, False)
        if not ok:
            return
        destination = {"Cars": "content/cars", "Tracks": "content/tracks", "Apps": "apps", "Other": "."}[category]
        target = Path(self.ac_root) / destination
        target.mkdir(parents=True, exist_ok=True)
        copied = 0
        for filename in files:
            source = Path(filename)
            try:
                if source.suffix.lower() == ".zip":
                    # Safe extraction is deliberately deferred until archive path validation is implemented.
                    shutil.copy2(source, target / source.name)
                else:
                    shutil.copy2(source, target / source.name)
                copied += 1
            except Exception as exc:
                QMessageBox.warning(self, "Import warning", f"Could not copy {source.name}: {exc}")
        QMessageBox.information(self, "Import complete", f"Copied {copied} file(s) to {target}. Archive extraction is not enabled in this prototype.")

    def launch_game(self):
        """Launch AC and optionally hand the return-to-manager task to a tiny detached process."""
        if os.name != "nt":
            QMessageBox.information(self, "Windows only", "The desktop launcher runs on Windows 10/11.")
            return
        if not self.ac_root:
            QMessageBox.information(self, "Launch", "Set your Assetto Corsa folder first.")
            return

        game_exe = Path(self.ac_root) / "acs.exe"
        if not game_exe.is_file():
            QMessageBox.warning(self, "Launch", "Could not find acs.exe in the selected folder.")
            return

        try:
            game_process = subprocess.Popen([str(game_exe)], cwd=str(game_exe.parent))
        except Exception as exc:
            QMessageBox.critical(self, "Launch failed", str(exc))
            return

        # Keep the original option, but enable it by default for the requested behavior.
        if not (hasattr(self, "close_after") and self.close_after.isChecked()):
            return

        frozen = bool(getattr(sys, "frozen", False))
        if frozen:
            manager_path = Path(sys.executable).resolve()
            command = [
                str(manager_path), "--session-watcher",
                "--pid", str(game_process.pid),
                "--manager", str(manager_path),
            ]
            app_dir = manager_path.parent
        else:
            manager_path = Path(__file__).resolve()
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            runner = pythonw if pythonw.is_file() else Path(sys.executable)
            command = [
                str(runner), str(manager_path), "--session-watcher",
                "--pid", str(game_process.pid),
                "--manager", str(manager_path),
            ]
            app_dir = manager_path.parent

        flags = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
        try:
            subprocess.Popen(
                command,
                cwd=str(app_dir),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Automatic return unavailable",
                "Assetto Corsa has started, but the background return process "
                f"could not start. The manager will stay open.\n\n{exc}",
            )
            return

        # The detached process now owns the reopen task; close the full UI.
        self.close()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = ACContentManager()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
