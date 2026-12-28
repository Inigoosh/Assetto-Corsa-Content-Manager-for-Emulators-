from __future__ import annotations

import os
import sys
import shutil
import subprocess
import zipfile
import tempfile
import re
import json
import struct
import ctypes
import base64
from pathlib import Path

# Run the detached watcher before importing Qt so the background process stays tiny.
if "--session-watcher" in sys.argv[1:]:
    from session_watcher import main as _session_watcher_main
    watcher_args = [arg for arg in sys.argv[1:] if arg != "--session-watcher"]
    raise SystemExit(_session_watcher_main(watcher_args))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QDesktopServices
from PySide6.QtCore import QUrl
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
        self.close_after = QCheckBox()
        self.close_after.setChecked(True)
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
        self.fix_btn = QPushButton("⚙  Fix")
        self.fix_btn.clicked.connect(self.open_fix_panel)
        top.addWidget(self.fix_btn)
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
        install = QPushButton("Open CSP Download Page")
        install.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://acstuff.club/app/")))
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

    def _read_u16(data, offset):
            if offset < 0 or offset + 2 > len(data):
                return 0
            return struct.unpack_from("<H", data, offset)[0]

    def _read_u32(data, offset):
            if offset < 0 or offset + 4 > len(data):
                return 0
            return struct.unpack_from("<I", data, offset)[0]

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

    def _fix_package_fonts():
            """Locate the three bundled fallback fonts used by CSP."""
            roots = []
            if getattr(sys, "_MEIPASS", None):
                roots.append(Path(sys._MEIPASS) / "fix_package" / "fonts" / "system")
            roots.append(Path(sys.executable).resolve().parent / "fix_package" / "fonts" / "system")
            roots.append(Path(__file__).resolve().parent / "fix_package" / "fonts" / "system")
            result = {}
            for relative in ACContentManager.FIX_FONT_FILES:
                filename = Path(relative).name
                source = next((base / filename for base in roots if (base / filename).is_file()), None)
                if source is None:
                    raise RuntimeError(f"The CSP fallback font package is incomplete: {filename} is missing.")
                data = source.read_bytes()
                if not (data.startswith(b"\x00\x01\x00\x00") or data.startswith(b"OTTO")):
                    raise RuntimeError(f"The bundled font file is invalid: {filename}")
                result[relative] = source
            return result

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
                raise RuntimeError("The compatibility fix is already installed by this manager.")
            if self._fix_state_path().exists():
                raise RuntimeError("A fix-state file already exists but could not be validated. Inspect it before changing game files.")
            proxy = self._fix_package_dll()
            if proxy is None:
                raise RuntimeError("The compiled fix proxy is missing. Build/package fix_package\\dbghelp.dll with the included Windows build workflow first.")
            if self._pe_machine(game / "acs.exe") != 0x8664 or self._pe_machine(proxy) != 0x8664:
                raise RuntimeError("This fix package is x64-only. Both acs.exe and the proxy DLL must be 64-bit x86-64 PE files.")
            system_dbghelp = self._windows_system_dbghelp()
            packaged_fonts = self._fix_package_fonts()
            for filename in ("dbghelp.dll",):
                if (game / filename).exists():
                    raise RuntimeError(f"An existing {filename} is already in the game folder. It was not overwritten; inspect it before installing this fix.")
            backup = game / self.FIX_BACKUP_NAME
            if backup.exists():
                raise RuntimeError(f"A previous backup folder already exists: {backup}. Undo or inspect that backup before reinstalling.")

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
                    if current.exists():
                        current.unlink()
                    saved = backup / filename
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

    def open_fix_panel(self):
            if not self.ac_root:
                QMessageBox.information(self, "Proton Compatibility Fix", "Set the Assetto Corsa game folder first.")
                return
            version, arm64ec = self.detect_proton_version()
            if version == "Unable to detect":
                runtime = "Proton version: Unable to detect"
            else:
                runtime = f"Detected: Proton {version}" + (" ARM64EC" if arm64ec else "")
            if self._fix_is_installed():
                fix_status = "Fix status: Installed by this manager"
            else:
                fix_status = "Fix status: Not installed"
            if version.startswith("9.") and arm64ec:
                compatibility = "Proton 9 ARM64EC is the known-working baseline for this CSP setup."
            else:
                compatibility = "Newer/non-ARM64EC Proton builds may need this compatibility fix; exact runtime compatibility is not guaranteed."
            proxy = self._fix_package_dll()
            package_status = "Proxy package: available" if proxy else "Proxy package: missing (build the Windows fix package first)"
            try:
                self._fix_package_fonts()
                font_status = "CSP fallback fonts: bundled (Segoe UI, Verdana, Verdana Italic)"
            except Exception:
                font_status = "CSP fallback fonts: missing from package"
            message = f"{runtime}\n{compatibility}\n\n{fix_status}\n{package_status}\n{font_status}\n\nThe installer validates acs.pdb, installs CSP fallback fonts into content/fonts/system, backs up managed files and registry values, and restores them with Undo Fix."
            box = QMessageBox(self)
            box.setWindowTitle("Proton Compatibility Fix")
            box.setText(message)
            install_button = box.addButton("Install Fix", QMessageBox.AcceptRole)
            undo_button = box.addButton("Undo Fix", QMessageBox.DestructiveRole)
            box.addButton(QMessageBox.Close)
            box.exec()
            clicked = box.clickedButton()
            if clicked not in (install_button, undo_button):
                return
            if clicked is install_button:
                prompt = QMessageBox.question(self, "Install Compatibility Fix", "This will install the proxy DLL, the runtime's original dbghelp.dll copy, the generated symbol table, three CSP fallback fonts in content/fonts/system, and Wine overrides for acs.exe. Existing font files will be backed up and restored by Undo Fix. Continue?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if prompt != QMessageBox.Yes:
                    return
                try:
                    result = self.install_compatibility_fix()
                    QMessageBox.information(self, "Fix installed", result)
                except Exception as exc:
                    QMessageBox.critical(self, "Fix installation failed", str(exc))
            else:
                prompt = QMessageBox.question(self, "Undo Compatibility Fix", "Restore the original files and registry values saved by this manager?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if prompt != QMessageBox.Yes:
                    return
                try:
                    result = self.undo_compatibility_fix()
                    QMessageBox.information(self, "Fix removed", result)
                except Exception as exc:
                    QMessageBox.critical(self, "Undo Fix failed", str(exc))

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
