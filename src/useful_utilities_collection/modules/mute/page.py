from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.services import audio_backend
from useful_utilities_collection.ui.components import BasePage, ComboBox, Panel, label
from useful_utilities_collection.ui.mic_tag import get_mic_icon
from useful_utilities_collection.ui.mute_overlay import MuteOverlay


class MutePage(BasePage):
    def __init__(self, context):
        super().__init__(context, "mute")
        self.service = context.mute_service
        self.settings = self.service.settings
        self.overlay = MuteOverlay()
        root = self.content
        panel = Panel()
        root.addWidget(panel)
        layout = panel.body
        self.device_label = label("SectionTitle")
        self.device = ComboBox()
        self.device.setSizeAdjustPolicy(ComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.device.activated.connect(self.select_device)
        layout.addWidget(self.device_label)
        layout.addWidget(self.device)
        self.device_hint = label("MutedText", wrap=True)
        layout.addWidget(self.device_hint)
        top = QHBoxLayout()
        self.status = label("MuteStatus", wrap=True)
        self.hint = label("MutedText", wrap=True)
        self.hint.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.button = QPushButton()
        self.button.setObjectName("SmallPrimaryButton")
        self.button.clicked.connect(self.service.toggle)
        top.addWidget(self.status, 1)
        top.addWidget(self.hint)
        top.addWidget(self.button)
        layout.addLayout(top)

        display_panel = Panel()
        root.addWidget(display_panel)
        layout = display_panel.body
        self.overlay_label = label("SectionTitle")
        layout.addWidget(self.overlay_label)
        self.screen_label = QLabel()
        controls = QHBoxLayout()
        self.mode = ComboBox()
        self.monitor = ComboBox()
        self.monitor.setSizeAdjustPolicy(ComboBox.AdjustToMinimumContentsLengthWithIcon)
        controls.addWidget(self.mode)
        controls.addSpacing(12)
        controls.addWidget(self.screen_label)
        controls.addWidget(self.monitor, 1)
        layout.addLayout(controls)
        self.overlay_hint = label("MutedText", wrap=True)
        layout.addWidget(self.overlay_hint)
        root.addStretch()
        self.mode.activated.connect(self.save_mode)
        self.monitor.activated.connect(self.save_monitor)
        app = QApplication.instance()
        app.screenAdded.connect(self.populate)
        app.screenRemoved.connect(self.populate)
        app.primaryScreenChanged.connect(self.populate)
        context.state_changed.connect(self.populate)
        self.service.changed.connect(self.render)
        self._devices = []
        self.device_timer = QTimer(self)
        self.device_timer.timeout.connect(self.refresh_devices)
        self.device_timer.setInterval(3000)
        self.populate()

    def showEvent(self, event):
        super().showEvent(event)
        self.device_timer.start()
        self.refresh_devices()

    def hideEvent(self, event):
        self.device_timer.stop()
        super().hideEvent(event)

    def refresh(self):
        self.service.poll()

    def refresh_devices(self):
        if not self.isVisible() or self.device.view().isVisible():
            return
        devices = [(t("mute.default"), "")]
        for mic in audio_backend.get_all_capture_devices():
            name = mic.FriendlyName or t("mute.device")
            devices.append((f"{get_mic_icon(name)}  {name}", mic.id))
        if self.service.device_id and not any(uid == self.service.device_id for _, uid in devices):
            name = self.service.device_name or t("mute.device")
            devices.append((name + " · " + t("mute.disconnected"), self.service.device_id))
        if devices == self._devices:
            return
        self._devices = devices
        self.device.clear()
        for label, uid in devices:
            self.device.addItem(label, uid)
        self.device.setCurrentIndex(self.device.findData(self.service.device_id))

    def select_device(self):
        self.service.select(self.device.currentData(), self.device.currentText())

    def populate(self, *_):
        self.device_hint.setText(t("mute.device_hint"))
        self.overlay_hint.setText(t("mute.overlay_hint"))
        self.device_label.setText(t("mute.device"))
        self.screen_label.setText(t("mute.screen"))
        self.refresh_devices()
        self.overlay_label.setText(t("mute.overlay"))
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

    def render(self):
        key = {True: "muted", False: "live", None: "unknown"}[self.service.muted]
        text = t("mute." + key)
        self.status.setText(text)
        self.status.setProperty("state", key)
        self.repolish(self.status)
        self.button.setEnabled(self.service.muted is not None)
        self.button.setText(t("mute.unmute" if self.service.muted else "mute.mute"))
        shortcut = self.context.settings_service.get_mute_hotkey()
        self.hint.setText(shortcut if self.context.mute_shortcut.binding else t("mute.busy"))
        mode = self.mode.currentData()
        self.monitor.setEnabled(mode != "off")
        if mode == "off" or (mode == "muted_only" and self.service.muted is not True):
            self.overlay.hide()
            return
        screen = next((s for s in QApplication.screens() if s.name() == self.monitor.currentData()),
                      QApplication.primaryScreen())
        if screen:
            self.overlay.display(screen, t("mute.badge_" + key), self.service.muted)
