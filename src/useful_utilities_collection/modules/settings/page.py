from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QWidget,
)

from useful_utilities_collection.core.translation import get_available_languages, set_language, t
from useful_utilities_collection.ui.components import BasePage, ComboBox, Panel, Switch, label
from useful_utilities_collection.services.mute_shortcut import windows_keys
from useful_utilities_collection.ui.hotkey_edit import LiveHotkeyEdit


class SettingsPage(BasePage):
    INTERVALS = {
        5000: "settings.interval_sec_1",
        10000: "settings.interval_sec_1_5",
        20000: "settings.interval_sec_2",
        30000: "settings.interval_sec_3",
        "custom": "settings.interval_custom",
    }
    _LANG_DISPLAY_NAMES = {
        "en": "English",
        "de": "Deutsch",
        "fr": "Français",
        "es": "Español",
        "it": "Italiano",
        "nl": "Nederlands",
        "pl": "Polski",
        "pt": "Português",
        "ru": "Русский",
        "tr": "Türkçe",
        "zh": "中文",
        "ja": "日本語",
        "ko": "한국어",
    }

    def __init__(self, context):
        super().__init__(context, "settings")
        self.service = context.settings_service

        layout = self.content

        # Panel General
        self.general_panel = Panel()
        general_layout = self.general_panel.body

        self.general_title = label("SectionTitle")

        lang_row = QHBoxLayout()
        self.lang_label = QLabel()
        self.lang_combo = ComboBox()
        self._populate_language_combo()
        lang_row.addWidget(self.lang_label)
        lang_row.addStretch()
        lang_row.addWidget(self.lang_combo)

        self.tray_checkbox = Switch()
        self.startup_checkbox = Switch()

        general_layout.addWidget(self.general_title)
        general_layout.addLayout(lang_row)
        general_layout.addWidget(self.tray_checkbox)
        general_layout.addWidget(self.startup_checkbox)

        # Panel Microphone
        self.mic_panel = Panel()
        mic_layout = self.mic_panel.body

        self.mic_title = label("SectionTitle")

        interval_row = QHBoxLayout()
        self.interval_label = QLabel()
        self.interval_combo = ComboBox()
        for interval in self.INTERVALS:
            self.interval_combo.addItem("", interval)
        interval_row.addWidget(self.interval_label)
        interval_row.addStretch()
        interval_row.addWidget(self.interval_combo)

        self.custom_interval_container = QWidget()
        custom_interval_layout = QHBoxLayout(self.custom_interval_container)
        custom_interval_layout.setContentsMargins(0, 0, 0, 0)
        self.custom_interval_label = QLabel()
        self.custom_interval_spin = QDoubleSpinBox()
        self.custom_interval_spin.setRange(0.1, 300.0)
        self.custom_interval_spin.setSingleStep(0.1)
        self.custom_interval_spin.setSuffix(" s")
        custom_interval_layout.addWidget(self.custom_interval_label)
        custom_interval_layout.addStretch()
        custom_interval_layout.addWidget(self.custom_interval_spin)

        mic_layout.addWidget(self.mic_title)
        mic_layout.addLayout(interval_row)
        mic_layout.addWidget(self.custom_interval_container)

        # Panel Notifications
        self.notifications_panel = Panel()
        notifications_layout = self.notifications_panel.body

        self.notifications_title = label("SectionTitle")

        self.notify_correction_checkbox = Switch()
        self.notify_minimize_checkbox = Switch()

        notifications_layout.addWidget(self.notifications_title)
        notifications_layout.addWidget(self.notify_correction_checkbox)
        notifications_layout.addWidget(self.notify_minimize_checkbox)

        # Panel Shortcut
        self.shortcut_panel = Panel()
        shortcut_layout = self.shortcut_panel.body

        self.shortcut_title = label("SectionTitle")

        shortcut_row = QHBoxLayout()
        self.shortcut_label = QLabel()
        self.shortcut_edit = LiveHotkeyEdit(self.on_shortcut_changed)
        shortcut_row.addWidget(self.shortcut_label)
        shortcut_row.addStretch()
        shortcut_row.addWidget(self.shortcut_edit)

        self.shortcut_hint = label("MutedText", wrap=True)

        shortcut_layout.addWidget(self.shortcut_title)
        shortcut_layout.addLayout(shortcut_row)
        shortcut_layout.addWidget(self.shortcut_hint)

        mute_row = QHBoxLayout()
        self.mute_label = QLabel()
        self.mute_edit = LiveHotkeyEdit(self.on_mute_changed)
        mute_row.addWidget(self.mute_label)
        mute_row.addStretch()
        mute_row.addWidget(self.mute_edit)
        shortcut_layout.addLayout(mute_row)
        self.mute_hint = label("MutedText", wrap=True)
        shortcut_layout.addWidget(self.mute_hint)

        layout.addWidget(self.general_panel)
        layout.addWidget(self.mic_panel)
        layout.addWidget(self.notifications_panel)
        layout.addWidget(self.shortcut_panel)
        layout.addStretch()

        self.load_settings()

        self.lang_combo.currentIndexChanged.connect(self.on_language_changed)
        self.tray_checkbox.stateChanged.connect(self.on_tray_changed)
        self.startup_checkbox.stateChanged.connect(self.on_startup_changed)
        self.interval_combo.currentIndexChanged.connect(self.on_interval_changed)
        self.custom_interval_spin.valueChanged.connect(self.on_custom_interval_changed)
        self.notify_correction_checkbox.stateChanged.connect(self.on_notify_correction_changed)
        self.notify_minimize_checkbox.stateChanged.connect(self.on_notify_minimize_changed)

        self.context.state_changed.connect(self.refresh)
        self.refresh()

    def _populate_language_combo(self) -> None:
        """Populate language dropdown from all available JSON language files."""
        with QSignalBlocker(self.lang_combo):
            self.lang_combo.clear()
            available = get_available_languages()
            priority = ["en", "de"]
            sorted_langs = [l for l in priority if l in available] + [
                l for l in sorted(available) if l not in priority
            ]
            for code in sorted_langs:
                display = self._LANG_DISPLAY_NAMES.get(code, code.upper())
                self.lang_combo.addItem(display, code)

    def load_settings(self) -> None:
        with QSignalBlocker(self.lang_combo):
            idx = self.lang_combo.findData(self.service.get_language())
            if idx >= 0:
                self.lang_combo.setCurrentIndex(idx)

        with QSignalBlocker(self.tray_checkbox):
            self.tray_checkbox.setChecked(self.service.get_close_to_tray())

        with QSignalBlocker(self.startup_checkbox):
            self.startup_checkbox.setChecked(self.service.is_startup_enabled())

        interval = self.service.get_guard_interval()
        with QSignalBlocker(self.interval_combo):
            idx = self.interval_combo.findData(interval)
            if idx >= 0:
                self.interval_combo.setCurrentIndex(idx)
                self.custom_interval_container.hide()
            else:
                custom_idx = self.interval_combo.findData("custom")
                if custom_idx >= 0:
                    self.interval_combo.setCurrentIndex(custom_idx)
                self.custom_interval_container.show()
                with QSignalBlocker(self.custom_interval_spin):
                    self.custom_interval_spin.setValue(interval / 1000.0)

        self.shortcut_edit.set_sequence(self.service.get_mouse_lock_hotkey())
        self.mute_edit.set_sequence(self.service.get_mute_hotkey())

        with QSignalBlocker(self.notify_correction_checkbox):
            self.notify_correction_checkbox.setChecked(self.service.get_notify_on_correction())

        with QSignalBlocker(self.notify_minimize_checkbox):
            self.notify_minimize_checkbox.setChecked(self.service.get_notify_on_minimize())

    def on_language_changed(self, index: int) -> None:
        lang = self.lang_combo.currentData()
        if lang:
            self.service.set_language(lang)
            set_language(lang)
            self.context.notify_state_changed()
            self.show_toast(t("settings.toast_saved"))

    def on_tray_changed(self, state: int) -> None:
        enabled = self.tray_checkbox.isChecked()
        self.service.set_close_to_tray(enabled)
        self.context.notify_state_changed()
        self.show_toast(t("settings.toast_saved"))

    def on_startup_changed(self, state: int) -> None:
        enabled = self.startup_checkbox.isChecked()
        success = self.service.set_startup_enabled(enabled)
        if success:
            msg = t("settings.toast_startup_enabled") if enabled else t("settings.toast_startup_disabled")
            self.show_toast(msg)
        else:
            self.show_toast(t("settings.toast_startup_failed"))
        self.load_settings()

    def on_interval_changed(self, index: int) -> None:
        val = self.interval_combo.currentData()
        self.custom_interval_container.setVisible(val == "custom")
        if val == "custom":
            self.on_custom_interval_changed(self.custom_interval_spin.value())
        elif val:
            self.service.set_guard_interval(val)
            self.context.notify_state_changed()
            self.show_toast(t("settings.toast_saved"))

    def on_custom_interval_changed(self, val: float) -> None:
        ms = int(val * 1000)
        self.service.set_guard_interval(ms)
        self.context.notify_state_changed()
        self.show_toast(t("settings.toast_saved"))

    def on_mute_changed(self, sequence: str) -> None:
        if not self.context.mute_shortcut.register(sequence):
            self.mute_edit.set_sequence(self.service.get_mute_hotkey())
            self.show_toast(t("mute.invalid"))
            return
        self.service.set_mute_hotkey(sequence)
        self.context.notify_state_changed()
        self.show_toast(t("settings.toast_shortcut_saved", shortcut=sequence))

    def on_shortcut_changed(self, sequence: str) -> None:
        if windows_keys(sequence) == windows_keys(self.service.get_mute_hotkey()):
            self.shortcut_edit.set_sequence(self.service.get_mouse_lock_hotkey())
            self.show_toast(t("mute.invalid"))
            return
        if sequence:
            self.service.set_mouse_lock_hotkey(sequence)
            self.context.input_lock_service.update_hotkey()
            self.context.notify_state_changed()
            self.show_toast(t("settings.toast_shortcut_saved", shortcut=sequence))

    def on_notify_correction_changed(self, state: int) -> None:
        enabled = self.notify_correction_checkbox.isChecked()
        self.service.set_notify_on_correction(enabled)
        self.context.notify_state_changed()
        self.show_toast(t("settings.toast_saved"))

    def on_notify_minimize_changed(self, state: int) -> None:
        enabled = self.notify_minimize_checkbox.isChecked()
        self.service.set_notify_on_minimize(enabled)
        self.context.notify_state_changed()
        self.show_toast(t("settings.toast_saved"))

    def refresh(self) -> None:

        self.general_title.setText(t("settings.section_general"))
        self.lang_label.setText(t("settings.language_label"))
        self.tray_checkbox.setText(t("settings.tray_checkbox"))
        self.startup_checkbox.setText(t("settings.startup_checkbox"))

        self.mic_title.setText(t("settings.section_microphone"))
        self.interval_label.setText(t("settings.interval_label"))

        for index, key in enumerate(self.INTERVALS.values()):
            self.interval_combo.setItemText(index, t(key))

        self.custom_interval_label.setText(t("settings.custom_interval_label"))

        self.mute_label.setText(t("mute.toggle"))
        self.mute_hint.setText(t("mute.hint" if self.context.mute_shortcut.binding else "mute.busy"))
        self.shortcut_title.setText(t("settings.section_shortcut"))
        self.shortcut_label.setText(t("settings.shortcut_label"))
        self.shortcut_hint.setText(t("settings.shortcut_hint"))

        self.notifications_title.setText(t("settings.section_notifications"))
        self.notify_correction_checkbox.setText(t("settings.notify_on_correction_checkbox"))
        self.notify_minimize_checkbox.setText(t("settings.notify_on_minimize_checkbox"))

        if hasattr(self, "shortcut_edit"):
            self.shortcut_edit._update_placeholder()
