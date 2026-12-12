from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.modules.input_lock.controller import InputLockController
from useful_utilities_collection.modules.input_lock.countdown_manager import CountdownLockManager
from useful_utilities_collection.ui.components import BasePage, ComboBox, Panel, label

_COUNTDOWN_PRESETS = [
    30,
    300,
    600,
    "custom",
]


class InputLockPage(BasePage):
    emergency_unlocked = Signal()

    def __init__(self, context):
        super().__init__(context, "input_lock")
        self.controller = InputLockController(context)
        self.countdown_manager = CountdownLockManager(self.controller, self)

        self._build_ui()
        self._setup_events()

        self.refresh()

    # ── UI Layout Construction ─────────────────────────────────────────
    def _build_ui(self) -> None:
        root = self.content

        self._build_overview_panel()
        self._build_countdown_panel()
        self._build_manual_panels()

        panels = QGridLayout()
        panels.setHorizontalSpacing(16)
        panels.setVerticalSpacing(16)
        panels.addWidget(self.keyboard_panel, 0, 0)
        panels.addWidget(self.mouse_panel, 0, 1)

        root.addWidget(self.overview_panel)
        root.addWidget(self.countdown_panel)
        root.addLayout(panels)
        root.addStretch()

    def _build_overview_panel(self) -> None:
        self.overview_panel = Panel()
        overview_layout = self.overview_panel.body

        self.overview_title = label("SectionTitle")

        self.overview_status = label("CardValue")

        self.overview_hint = label("MutedText", wrap=True)

        self.overview_emergency_label = label("MutedText", wrap=True)

        overview_layout.addWidget(self.overview_title)
        overview_layout.addWidget(self.overview_status)
        overview_layout.addWidget(self.overview_hint)
        overview_layout.addWidget(self.overview_emergency_label)

    def _build_countdown_panel(self) -> None:
        self.countdown_panel = Panel()
        countdown_layout = self.countdown_panel.body

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(8)

        self.countdown_title = label("SectionTitle")

        self.countdown_badge = label("AboutVersionBadge")
        self.countdown_badge.hide()

        header_row.addWidget(self.countdown_title)
        header_row.addWidget(self.countdown_badge)
        header_row.addStretch()

        self.countdown_warning_box = QFrame()
        self.countdown_warning_box.setObjectName("TimerWarningBox")
        warning_layout = QVBoxLayout(self.countdown_warning_box)
        warning_layout.setContentsMargins(14, 12, 14, 12)
        warning_layout.setSpacing(4)

        self.countdown_warning_title = label("TimerWarningTitle", wrap=True)

        self.countdown_warning_text = label("TimerWarningText", wrap=True)

        warning_layout.addWidget(self.countdown_warning_title)
        warning_layout.addWidget(self.countdown_warning_text)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(8)

        self.countdown_preset_combo = ComboBox()
        self.countdown_preset_combo.setMinimumWidth(180)
        for data in _COUNTDOWN_PRESETS:
            self.countdown_preset_combo.addItem(self._build_preset_label(data), data)
        self.countdown_preset_combo.currentIndexChanged.connect(self._on_preset_changed)

        self.countdown_start_button = QPushButton()
        self.countdown_start_button.setObjectName("PrimaryButton")
        self.countdown_start_button.clicked.connect(self._on_start_countdown)

        self.countdown_stop_button = QPushButton()
        self.countdown_stop_button.setObjectName("DangerButton")
        self.countdown_stop_button.clicked.connect(self.countdown_manager.stop)
        self.countdown_stop_button.hide()

        action_row.addWidget(self.countdown_preset_combo)
        action_row.addWidget(self.countdown_start_button)
        action_row.addWidget(self.countdown_stop_button)

        self.countdown_custom_container = QFrame()
        self.countdown_custom_container.setObjectName("Panel")
        custom_row = QHBoxLayout(self.countdown_custom_container)
        custom_row.setContentsMargins(14, 10, 14, 10)
        custom_row.setSpacing(10)

        self.countdown_custom_label = QLabel()
        self.countdown_custom_spin = QSpinBox()
        self.countdown_custom_spin.setRange(1, 999)
        self.countdown_custom_spin.setValue(45)

        self.countdown_unit_combo = ComboBox()
        self.countdown_unit_combo.addItems([
            t("input_lock.countdown_unit_seconds"),
            t("input_lock.countdown_unit_minutes"),
            t("input_lock.countdown_unit_hours"),
        ])
        self.countdown_unit_combo.setCurrentIndex(0)
        self.countdown_unit_combo.currentIndexChanged.connect(self._on_unit_changed)

        custom_row.addWidget(self.countdown_custom_label)
        custom_row.addWidget(self.countdown_custom_spin)
        custom_row.addWidget(self.countdown_unit_combo)
        custom_row.addStretch()

        self.timer_display_panel = QFrame()
        self.timer_display_panel.setObjectName("TimerDisplayBox")
        timer_layout = QVBoxLayout(self.timer_display_panel)
        timer_layout.setContentsMargins(16, 16, 16, 16)
        timer_layout.setSpacing(6)

        self.timer_countdown_label = label("TimerCountdown")
        self.timer_countdown_label.setAlignment(Qt.AlignCenter)

        self.timer_emergency_label = label("TimerInfoText")
        self.timer_emergency_label.setAlignment(Qt.AlignCenter)

        timer_layout.addWidget(self.timer_countdown_label)
        timer_layout.addWidget(self.timer_emergency_label)

        countdown_layout.addLayout(header_row)
        countdown_layout.addWidget(self.countdown_warning_box)
        countdown_layout.addLayout(action_row)
        countdown_layout.addWidget(self.countdown_custom_container)
        countdown_layout.addWidget(self.timer_display_panel)

        self.countdown_custom_container.hide()
        self.timer_display_panel.hide()

    def _manual_panel(self, toggle):
        panel = Panel()
        title = label("SectionTitle")
        status = label("CardValue", wrap=True)
        hint = label("MutedText", wrap=True)
        button = QPushButton()
        button.clicked.connect(toggle)
        panel.body.addWidget(title)
        panel.body.addWidget(status)
        panel.body.addWidget(hint)
        panel.body.addStretch()
        panel.body.addWidget(button)
        return panel, title, status, hint, button

    def _build_manual_panels(self) -> None:
        (self.keyboard_panel, self.keyboard_title, self.keyboard_status,
         self.keyboard_hint, self.keyboard_button) = self._manual_panel(self.on_toggle_keyboard)
        (self.mouse_panel, self.mouse_title, self.mouse_status,
         self.mouse_hint, self.mouse_button) = self._manual_panel(self.on_toggle_mouse)

    def _setup_events(self) -> None:
        self.countdown_manager.tick.connect(self._on_manager_tick)
        self.countdown_manager.started.connect(self._on_manager_started)
        self.countdown_manager.completed.connect(self._on_manager_completed)
        self.countdown_manager.stopped.connect(self._on_manager_stopped)

        self.context.input_lock_service.state.changed.connect(self._on_lock_changed)
        self.context.state_changed.connect(self.refresh)
        # Keyboard hooks may call us from a worker thread. Keep widgets on the GUI thread.
        self.emergency_unlocked.connect(self._handle_emergency_unlock, Qt.QueuedConnection)
        self.context.input_lock_service.add_emergency_unlock_callback(self.emergency_unlocked.emit)

    # ── Handlers ──────────────────────────────────────────────────────
    def _on_lock_changed(self):
        state = self.context.input_lock_service.state
        if self.countdown_manager.is_active and not (state.keyboard_locked() and state.mouse_locked()):
            self.countdown_manager.stop()
        self.refresh()

    def _handle_emergency_unlock(self) -> None:
        if self.countdown_manager.is_active:
            self.countdown_manager.stop()
        self.show_toast(t("input_lock.toast_emergency_unlock"))
        self.refresh()

    def on_toggle_keyboard(self) -> None:
        if self.countdown_manager.is_active:
            return
        service = self.context.input_lock_service
        was_locked = service.keyboard_locked()
        if not self.controller.toggle_keyboard_lock():
            self.show_toast(t("input_lock.lock_failed"))
            return

        if was_locked:
            self.show_toast(t("input_lock.toast_keyboard_disabled"))
        else:
            self.show_toast(t("input_lock.toast_keyboard_enabled"))

    def on_toggle_mouse(self) -> None:
        if self.countdown_manager.is_active:
            return
        service = self.context.input_lock_service
        was_locked = service.mouse_locked()
        if not self.controller.toggle_mouse_lock():
            self.show_toast(t("input_lock.lock_failed"))
            return

        if was_locked:
            self.show_toast(t("input_lock.toast_mouse_disabled"))
        else:
            self.show_toast(t("input_lock.toast_mouse_enabled"))

    def _on_preset_changed(self, index: int) -> None:
        is_custom = self.countdown_preset_combo.currentData() == "custom"
        self.countdown_custom_container.setVisible(is_custom)

    def _on_unit_changed(self, index: int) -> None:
        suffixes = [" s", " min", " h"]
        self.countdown_custom_spin.setSuffix(suffixes[index] if 0 <= index < len(suffixes) else "")

    def _get_duration_seconds(self) -> int | None:
        data = self.countdown_preset_combo.currentData()
        if data == "custom":
            value = self.countdown_custom_spin.value()
            unit_index = self.countdown_unit_combo.currentIndex()
            multipliers = [1, 60, 3600]
            return value * multipliers[unit_index]
        return data

    def _on_start_countdown(self) -> None:
        duration = self._get_duration_seconds()
        if duration and not self.countdown_manager.start(duration):
            self.show_toast(t("input_lock.lock_failed"))

    def _on_manager_started(self, duration: int, duration_text: str) -> None:
        self._set_running(True)
        self.show_toast(t("input_lock.countdown_started", duration=duration_text))
        self.refresh()

    def _on_manager_tick(self, remaining: int) -> None:
        self.timer_countdown_label.setText(self.countdown_manager.format_clock(remaining))

    def _on_manager_completed(self) -> None:
        self._set_running(False)
        self.show_toast(t("input_lock.countdown_complete"))
        self.refresh()

    def _on_manager_stopped(self) -> None:
        self._set_running(False)
        self.show_toast(t("input_lock.countdown_stopped"))
        self.refresh()

    def _build_preset_label(self, data) -> str:
        if data == "custom":
            return t("input_lock.countdown_preset_custom")
        return self.countdown_manager.format_duration(data)

    def _set_running(self, running: bool) -> None:
        self.countdown_preset_combo.setEnabled(not running)
        self.countdown_custom_container.setEnabled(not running)
        self.countdown_start_button.setVisible(not running)
        self.countdown_stop_button.setVisible(running)
        self.countdown_badge.setVisible(running)
        self.timer_display_panel.setVisible(running)
        self.keyboard_button.setEnabled(not running)
        self.mouse_button.setEnabled(not running)

    # ── Refresh & Retranslate ─────────────────────────────────────────
    def refresh(self) -> None:

        self.overview_title.setText(t("input_lock.status_title"))
        self.keyboard_title.setText(t("input_lock.keyboard_title"))
        self.keyboard_hint.setText(t("input_lock.keyboard_hint"))
        self.mouse_title.setText(t("input_lock.mouse_title"))

        self.countdown_title.setText(t("input_lock.countdown_title"))
        self.countdown_warning_title.setText(t("input_lock.countdown_warning_title"))
        self.countdown_warning_text.setText(t("input_lock.countdown_warning_text"))
        self.countdown_custom_label.setText(t("input_lock.countdown_custom_label"))
        self.countdown_start_button.setText(t("input_lock.countdown_start"))
        self.countdown_stop_button.setText(t("input_lock.countdown_stop"))

        for index, unit in enumerate(("seconds", "minutes", "hours")):
            self.countdown_unit_combo.setItemText(index, t(f"input_lock.countdown_unit_{unit}"))
        for index, data in enumerate(_COUNTDOWN_PRESETS):
            self.countdown_preset_combo.setItemText(index, self._build_preset_label(data))

        shortcut = self.context.settings_service.get_mouse_lock_hotkey()
        emergency = t("input_lock.emergency_hint", shortcut=shortcut)
        self.timer_emergency_label.setText(emergency)
        self.countdown_badge.setText(t("input_lock.countdown_active_badge"))
        self.mouse_hint.setText(t("input_lock.mouse_hint"))

        state = self.context.input_lock_service.state
        keyboard = state.keyboard_locked()
        mouse = state.mouse_locked()
        for name, locked, status, button in (
            ("keyboard", keyboard, self.keyboard_status, self.keyboard_button),
            ("mouse", mouse, self.mouse_status, self.mouse_button),
        ):
            status.setText(t(f"input_lock.status_{name}_locked" if locked else "input_lock.status_unlocked"))
            status.setProperty("role", "danger" if locked else "success")
            action = "unlock" if locked else "lock"
            button.setText(t(f"input_lock.{name}_button_{action}"))
            button.setObjectName("DangerButton" if locked else "PrimaryButton")

        if keyboard and mouse:
            key = "both"
        elif keyboard:
            key = "keyboard"
        elif mouse:
            key = "mouse"
        else:
            key = "unlocked"
        locked = keyboard or mouse
        self.overview_status.setText(t(f"input_lock.status_{key}_locked" if locked else "input_lock.status_unlocked"))
        self.overview_status.setProperty("role", "danger" if locked else "success")
        self.overview_hint.setText(t(f"input_lock.status_hint_{key}"))
        self.overview_emergency_label.setText(emergency)
        self.overview_emergency_label.setVisible(locked and not self.countdown_manager.is_active)
        self.repolish(self.overview_status, self.keyboard_status, self.mouse_status,
                      self.keyboard_button, self.mouse_button)
