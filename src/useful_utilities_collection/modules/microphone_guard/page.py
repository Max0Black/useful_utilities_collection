from PySide6.QtCore import QSignalBlocker, QTimer, Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.modules.microphone_guard.controller import (
    MicrophoneGuardController,
)
from useful_utilities_collection.ui.components import BasePage, Panel, label
from useful_utilities_collection.ui.mic_tag import MicTag, get_mic_icon


class MicrophoneGuardPage(BasePage):
    def __init__(self, context):
        super().__init__(context, "microphone_guard")
        self.controller = MicrophoneGuardController(context)

        self._tag_state = None
        self._config_device_id: str | None = None

        root = self.content
        # ── Microphones Selection Panel ──────────────────────────────
        self.mics_panel = Panel()
        mics_layout = self.mics_panel.body

        mics_header_row = QHBoxLayout()
        self.mics_panel_title = label("SectionTitle")
        mics_header_row.addWidget(self.mics_panel_title)
        mics_header_row.addStretch()

        self.toggle_all_button = QPushButton()
        self.toggle_all_button.setObjectName("SmallPrimaryButton")
        self.toggle_all_button.setCursor(Qt.PointingHandCursor)
        self.toggle_all_button.setFocusPolicy(Qt.StrongFocus)
        self.toggle_all_button.clicked.connect(self.on_toggle_all)
        mics_header_row.addWidget(self.toggle_all_button)

        mics_layout.addLayout(mics_header_row)

        self.mics_hint_label = label("MutedText", wrap=True)
        mics_layout.addWidget(self.mics_hint_label)

        self.active_mics_row = QGridLayout()
        self.active_mics_row.setSpacing(10)
        mics_layout.addLayout(self.active_mics_row)

        # ── Device Config Panel (Volume & Targets) ───────────────────
        self.level_panel = Panel()
        level_layout = self.level_panel.body

        self.selected_device_label = label("SectionTitle", wrap=True)
        level_layout.addWidget(self.selected_device_label)

        # Side-by-Side metric cards (Current Volume vs Target Volume)
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(14)

        self.current_caption, self.current_val_label = self._add_metric(metrics_row)
        self.target_caption, self.target_val_label = self._add_metric(metrics_row)
        self.target_val_label.setProperty("accent", True)
        level_layout.addLayout(metrics_row)

        # Target Slider
        self.target_slider = QSlider(Qt.Horizontal)
        self.target_slider.setRange(0, 100)
        self.target_slider.setFocusPolicy(Qt.StrongFocus)
        self.target_slider.setTracking(False)
        self.target_slider.sliderMoved.connect(self.on_target_preview_changed)
        self.target_slider.valueChanged.connect(self.on_target_committed)
        level_layout.addWidget(self.target_slider)

        # Action Buttons: Set target to current & Restore now
        action_row = QHBoxLayout()
        action_row.setSpacing(10)

        self.set_target_to_current_btn = QPushButton()
        self.set_target_to_current_btn.setObjectName("SmallSecondaryButton")
        self.set_target_to_current_btn.setCursor(Qt.PointingHandCursor)
        self.set_target_to_current_btn.clicked.connect(self.on_set_target_to_current)

        self.restore_button = QPushButton()
        self.restore_button.setObjectName("SmallPrimaryButton")
        self.restore_button.setCursor(Qt.PointingHandCursor)
        self.restore_button.clicked.connect(self.on_restore_target)

        action_row.addWidget(self.set_target_to_current_btn)
        action_row.addWidget(self.restore_button)
        action_row.addStretch()
        level_layout.addLayout(action_row)

        # ── Activity Panel ───────────────────────────────────────────
        self.guard_panel = Panel()
        guard_layout = self.guard_panel.body

        self.guard_title = label("SectionTitle")

        self.guard_info = label("MutedText", wrap=True)

        self.last_correction_label = label("DetailValue", wrap=True)
        self.last_correction_label.setProperty("role", "accent")

        guard_layout.addWidget(self.guard_title)
        guard_layout.addWidget(self.guard_info)
        guard_layout.addWidget(self.last_correction_label)

        # ── Assemble ─────────────────────────────────────────────────
        root.addWidget(self.mics_panel)
        root.addWidget(self.level_panel)
        root.addWidget(self.guard_panel)
        root.addStretch()

        # ── Timer ────────────────────────────────────────────────────
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_timer_tick)
        self.timer.start(self.context.settings_service.get_guard_interval())

        self.context.state_changed.connect(self.refresh)
        self.context.guard_updated.connect(self.refresh)
        self.on_timer_tick()

    @staticmethod
    def _add_metric(row: QHBoxLayout) -> tuple[QLabel, QLabel]:
        card = QFrame()
        card.setObjectName("VolumeMetricCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)
        caption = label("VolumeMetricCaption")
        value = label("VolumeMetricValue")
        layout.addWidget(caption)
        layout.addWidget(value)
        row.addWidget(card, 1)
        return caption, value

    def on_mic_tag_select(self, device) -> None:
        """Single click on un-selected mic → select it."""
        self.controller.select_device(device.device_id)

    def on_mic_tag_toggle(self, device) -> None:
        """Toggle guard only for this device."""
        enabled = self.context.microphone_guard_service.toggle_device(device.device_id)
        self._show_guard_change(enabled)

    def on_toggle_all(self) -> None:
        service = self.context.microphone_guard_service
        service.toggle_all()
        self._show_guard_change(service.guard_enabled)

    def _show_guard_change(self, enabled: bool) -> None:
        self.context.notify_state_changed()
        key = "toast_guard_enabled" if enabled else "toast_guard_disabled"
        self.show_toast(t(f"microphone_guard.{key}"))

    def on_target_preview_changed(self, value: int) -> None:
        self.target_val_label.setText(f"{value}%")

    def on_target_committed(self, value: int) -> None:
        device_id = self._config_device_id or "default-capture"
        self.controller.set_target_level(device_id, value)
        self.show_toast(t("microphone_guard.toast_target_saved", level=value))

    def on_set_target_to_current(self) -> None:
        """Set target volume to match the current microphone volume."""
        device_id = self._config_device_id or "default-capture"
        device = self.context.microphone_guard_service.get_device(device_id)
        if device is None:
            self.show_toast(t("microphone_guard.toast_no_mic"))
            return
        current_level = int(device.current_level)
        self.controller.set_target_level(device_id, current_level)
        self.show_toast(t("microphone_guard.toast_target_saved", level=current_level))

    def on_restore_target(self) -> None:
        device_id = self._config_device_id or "default-capture"
        device = self.context.microphone_guard_service.get_device(device_id)
        if device is None:
            self.show_toast(t("microphone_guard.toast_no_mic"))
            return
        success = self.context.microphone_guard_service.set_current_level(
            device_id, device.target_level
        )
        self.context.notify_state_changed()
        if success:
            self.show_toast(t("microphone_guard.toast_restored", level=device.target_level))
        else:
            self.show_toast(t("microphone_guard.toast_restore_failed"))

    def on_timer_tick(self) -> None:
        result = self.context.microphone_guard_service.refresh_and_enforce_selected()
        self.context.guard_updated.emit()
        if not result.restored:
            return

        corrections = result.corrected_devices or []
        if len(corrections) > 1:
            details = "\n".join(
                f"• {item['name']}: {item['previous']}% → {item['target']}%"
                for item in corrections
            )
            message = t("microphone_guard.toast_multiple_corrected", details=details)
        else:
            message = t("microphone_guard.toast_volume_corrected",
                        previous=result.previous_level, target=result.target_level)
        if self.isVisible():
            self.show_toast(message)
        if self.context.settings_service.get_notify_on_correction():
            self.context.notification_requested.emit(t("microphone_guard.notification_title"), message)

    def _refresh_tags(self, devices, active_ids):
        state = tuple((d.device_id, d.display_name, d.device_id in active_ids,
                       d.device_id == self._config_device_id) for d in devices)
        if self._tag_state == state:
            return
        self._tag_state = state
        while self.active_mics_row.count():
            tag = self.active_mics_row.takeAt(0).widget()
            tag.hide()
            tag.deleteLater()
        for index, device in enumerate(devices):
            tag = MicTag(
                device, device.device_id in active_ids, device.device_id == self._config_device_id,
                on_select=self.on_mic_tag_select, on_toggle=self.on_mic_tag_toggle,
            )
            self.active_mics_row.addWidget(tag, index // 2, index % 2)

    def refresh(self) -> None:
        """Called by state_changed signal – updates timer interval then redraws."""
        current_interval = self.context.settings_service.get_guard_interval()
        if self.timer.interval() != current_interval:
            self.timer.setInterval(current_interval)

        svc = self.context.microphone_guard_service
        devices = svc.devices
        global_enabled = svc.guard_enabled
        device = svc.selected_device() or (devices[0] if devices else None)
        self._config_device_id = device.device_id if device else None
        self.toggle_all_button.setEnabled(bool(devices))

        # ── Mics panel header ─────────────────────────────────────────
        self.mics_panel_title.setText(t("microphone_guard.active_mics_title"))
        self.mics_hint_label.setText(t("microphone_guard.mics_hint"))

        if global_enabled:
            self.toggle_all_button.setText(t("microphone_guard.button_deactivate_all"))
            self.toggle_all_button.setObjectName("SmallDangerButton")
        else:
            self.toggle_all_button.setText(t("microphone_guard.button_activate_all"))
            self.toggle_all_button.setObjectName("SmallPrimaryButton")
        self.repolish(self.toggle_all_button)

        # ── Mic tags ──────────────────────────────────────────────────
        self._refresh_tags(devices, {d.device_id for d in svc.guarded_devices})
        self._refresh_activity()

        # ── Config panel ──────────────────────────────────────────────
        self.current_caption.setText(t("microphone_guard.current_volume_title"))
        self.target_caption.setText(t("microphone_guard.target_volume_title"))
        self.set_target_to_current_btn.setText(t("microphone_guard.button_sync_target_to_current"))
        self.restore_button.setText(t("microphone_guard.button_restore"))

        if device is None:
            self.selected_device_label.setText(t("microphone_guard.status_title_unavailable"))
            self.current_val_label.setText("–")
            self.target_val_label.setText("–")
            self.set_target_to_current_btn.setEnabled(False)
            self.restore_button.setEnabled(False)
            self.target_slider.setEnabled(False)
            return

        self.set_target_to_current_btn.setEnabled(True)
        self.restore_button.setEnabled(True)
        self.target_slider.setEnabled(True)

        icon = get_mic_icon(device.display_name, device.is_default)
        suffix = f" ({t('microphone_guard.default_label')})" if device.is_default else ""
        self.selected_device_label.setText(
            t("microphone_guard.config_device_label", icon=icon, name=device.display_name + suffix)
        )

        self.current_val_label.setText(f"{device.current_level}%")

        if not self.target_slider.isSliderDown():
            self.target_val_label.setText(f"{device.target_level}%")
            with QSignalBlocker(self.target_slider):
                self.target_slider.setValue(device.target_level)

    def _refresh_activity(self):
        svc = self.context.microphone_guard_service
        self.guard_title.setText(t("microphone_guard.activity_title"))
        self.guard_info.setText(t("microphone_guard.activity_desc"))

        time_text = svc.get_last_correction_text()
        from_lvl, to_lvl = svc.get_last_correction_levels()
        if time_text and time_text != "–" and from_lvl is not None and to_lvl is not None:
            self.last_correction_label.setText(
                t("microphone_guard.last_correction_detail", time=time_text, previous=from_lvl, target=to_lvl)
            )
        else:
            self.last_correction_label.setText(
                t("microphone_guard.last_correction", time=time_text)
            )

        self.last_correction_label.setVisible(bool(time_text and time_text != "–"))
