from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.services import audio_backend
from useful_utilities_collection.ui.components import BasePage
from useful_utilities_collection.ui.mic_tag import get_mic_icon
from useful_utilities_collection.ui.mute_overlay import MuteOverlay


class MutePage(BasePage):
    def __init__(self, context):
        super().__init__(context)
        self.settings = QSettings("UsefulUtilitiesCollection", "UsefulUtilitiesCollection")
        self.device_id = self.settings.value("mute/device", "")
        self.muted = None
        self.overlay = MuteOverlay()
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(18)
        self.title = QLabel()
        self.title.setObjectName("PageTitle")
        root.addWidget(self.title)
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("MutedText")
        self.subtitle_label.setWordWrap(True)
        root.addWidget(self.subtitle_label)

        panel = QFrame()
        panel.setObjectName("ModernPanel")
        root.addWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)
        self.device_label = QLabel()
        self.device_label.setObjectName("SectionTitle")
        self.device = QComboBox()
        self.device.activated.connect(self.select_device)
        layout.addWidget(self.device_label)
        layout.addWidget(self.device)
        self.device_hint = QLabel()
        self.device_hint.setObjectName("MutedText")
        self.device_hint.setWordWrap(True)
        layout.addWidget(self.device_hint)
        top = QHBoxLayout()
        self.status = QLabel()
        self.status.setObjectName("ModernSectionHeader")
        self.hint = QLabel()
        self.hint.setObjectName("MutedText")
        self.button = QPushButton()
        self.button.setObjectName("SmallPrimaryButton")
        self.button.clicked.connect(self.toggle)
        top.addWidget(self.status, 1)
        top.addWidget(self.hint)
        top.addWidget(self.button)
        layout.addLayout(top)

        display_panel = QFrame()
        display_panel.setObjectName("ModernPanel")
        root.addWidget(display_panel)
        root.addStretch()
        layout = QVBoxLayout(display_panel)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)
        self.label = QLabel()
        self.label.setObjectName("SectionTitle")
        layout.addWidget(self.label)
        self.screen_label = QLabel()
        controls = QHBoxLayout()
        self.mode = QComboBox()
        self.monitor = QComboBox()
        controls.addWidget(self.mode)
        controls.addSpacing(12)
        controls.addWidget(self.screen_label)
        controls.addWidget(self.monitor, 1)
        layout.addLayout(controls)
        self.overlay_hint = QLabel()
        self.overlay_hint.setObjectName("MutedText")
        self.overlay_hint.setWordWrap(True)
        layout.addWidget(self.overlay_hint)
        self.mode.activated.connect(self.save_mode)
        self.monitor.activated.connect(self.save_monitor)
        app = QApplication.instance()
        app.screenAdded.connect(self.populate)
        app.screenRemoved.connect(self.populate)
        app.primaryScreenChanged.connect(self.populate)
        context.state_changed.connect(self.populate)
        context.mute_toggle_requested.connect(self.toggle)
        self.device_timer = QTimer(self)
        self.device_timer.timeout.connect(self.refresh_devices)
        self.device_timer.start(3000)
        self.populate()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(500)
        self.poll()

    def refresh(self):
        self.refresh_devices()
        self.poll()

    def refresh_devices(self):
        if self.device.view().isVisible():
            return
        devices = [(t("mute.default"), "")]
        for mic in audio_backend.get_all_capture_devices():
            name = mic.FriendlyName or t("mute.device")
            devices.append((f"{get_mic_icon(name)}  {name}", mic.id))
        if self.device_id and not any(uid == self.device_id for _, uid in devices):
            name = self.settings.value("mute/name", t("mute.device"))
            devices.append((name + " · " + t("mute.disconnected"), self.device_id))
        if devices == getattr(self, "_devices", None):
            return
        self._devices = devices
        self.device.clear()
        for label, uid in devices:
            self.device.addItem(label, uid)
        self.device.setCurrentIndex(self.device.findData(self.device_id))

    def select_device(self):
        self.device_id = self.device.currentData()
        self.settings.setValue("mute/device", self.device_id)
        self.settings.setValue("mute/name", self.device.currentText())
        self.poll()

    def populate(self, *_):
        self.title.setText(t("mute.title"))
        self.subtitle_label.setText(t("mute.page_subtitle"))
        self.device_hint.setText(t("mute.device_hint"))
        self.overlay_hint.setText(t("mute.overlay_hint"))
        self.device_label.setText(t("mute.device"))
        self.screen_label.setText(t("mute.screen"))
        self.refresh_devices()
        self.label.setText(t("mute.overlay"))
        self.mode.clear()
        for key in ("muted_only", "always", "off"):
            self.mode.addItem(t("mute." + key), key)
        self.mode.setCurrentIndex(max(0, self.mode.findData(self.settings.value("mute/mode", "muted_only"))))
        self.monitor.clear()
        self.monitor.addItem(t("mute.primary"), "")
        for screen in QApplication.screens():
            name = screen.name()
            self.monitor.addItem(f"{name.split('.')[-1]}  ·  {screen.model() or screen.size().toTuple()}", name)
        self.monitor.setCurrentIndex(max(0, self.monitor.findData(self.settings.value("mute/screen", ""))))
        self.render()

    def save_mode(self):
        self.settings.setValue("mute/mode", self.mode.currentData())
        self.render()

    def save_monitor(self):
        self.settings.setValue("mute/screen", self.monitor.currentData())
        self.render()

    def toggle(self):
        self.poll(toggle=True)

    def poll(self, toggle=False):
        try:
            endpoint = audio_backend.get_mute_endpoint(self.device_id)
            self.muted = bool(endpoint.GetMute()) if endpoint is not None else None
            if toggle and self.muted is not None:
                target = not self.muted
                endpoint.SetMute(target, None)
                self.muted = bool(endpoint.GetMute())
                if self.muted != target:
                    self.context.notification_requested.emit(t("mute.toggle"), t("mute.failed"))
        except Exception:
            self.muted = None
        if toggle and self.muted is None:
            self.context.notification_requested.emit(t("mute.toggle"), t("mute.unknown"))
        self.render()

    def render(self):
        key = {True: "muted", False: "live", None: "unknown"}[self.muted]
        text = t("mute." + key)
        self.status.setText(text)
        self.button.setEnabled(self.muted is not None)
        self.button.setText(t("mute.unmute" if self.muted else "mute.mute"))
        shortcut = self.context.settings_service.get_mute_hotkey()
        self.hint.setText(shortcut if self.context.mute_shortcut.binding else t("mute.busy"))
        mode = self.mode.currentData()
        self.monitor.setEnabled(mode != "off")
        if mode == "off" or (mode == "muted_only" and self.muted is not True):
            self.overlay.hide()
            return
        screen = next((s for s in QApplication.screens() if s.name() == self.monitor.currentData()),
                      QApplication.primaryScreen())
        if screen:
            self.overlay.display(screen, t("mute.badge_" + key), self.muted)
