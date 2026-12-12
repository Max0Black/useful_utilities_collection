from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.ui.components import BasePage, Panel, label, tool_icon


class StatusCard(Panel):
    def __init__(self, icon_name: str):
        super().__init__(spacing=9)
        heading = QHBoxLayout()
        heading.setSpacing(9)
        icon = QLabel()
        icon.setPixmap(tool_icon(icon_name).pixmap(22, 22, QIcon.Normal, QIcon.On))
        self.title = label("SectionTitle")
        heading.addWidget(icon)
        heading.addWidget(self.title, 1)
        self.value = label("CardValue", wrap=True)
        self.details = label("MutedText", wrap=True)
        self.body.addLayout(heading)
        self.body.addSpacing(4)
        self.body.addWidget(self.value)
        self.body.addWidget(self.details)
        self.body.addStretch()

    def display(self, title: str, value: str, details: str, role: str):
        self.title.setText(title)
        self.value.setText(value)
        self.details.setText(details)
        if self.value.property("role") != role:
            self.value.setProperty("role", role)
            self.value.style().unpolish(self.value)
            self.value.style().polish(self.value)


class DashboardPage(BasePage):
    def __init__(self, context):
        super().__init__(context, "dashboard")
        cards = QGridLayout()
        cards.setSpacing(16)
        cards.setColumnStretch(0, 1)
        cards.setColumnStretch(1, 1)
        self.keyboard = StatusCard("keyboard")
        self.mouse = StatusCard("mouse")
        self.guard = StatusCard("microphone_guard")
        self.mute = StatusCard("mute")
        self.correction = label("DetailValue", wrap=True)
        self.guard.body.insertWidget(self.guard.body.count() - 1, self.correction)
        cards.addWidget(self.keyboard, 0, 0)
        cards.addWidget(self.mouse, 0, 1)
        cards.addWidget(self.guard, 1, 0)
        cards.addWidget(self.mute, 1, 1)
        self.content.addLayout(cards)
        self.content.addStretch()

        context.input_lock_service.state.changed.connect(self.refresh_inputs)
        context.guard_updated.connect(self.refresh_guard)
        context.mute_service.changed.connect(self.refresh_mute)
        context.state_changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        self.refresh_inputs()
        self.refresh_mute()
        self.refresh_guard()

    def refresh_inputs(self):
        state = self.context.input_lock_service.state
        for card, name, locked in (
            (self.keyboard, "keyboard", state.keyboard_locked()),
            (self.mouse, "mouse", state.mouse_locked()),
        ):
            status = "locked" if locked else "unlocked"
            card.display(t(f"dashboard.{name}_card_title"), t(f"dashboard.{status}"),
                         t(f"dashboard.{name}_{status}_desc"), "danger" if locked else "success")

    def refresh_mute(self):
        service = self.context.mute_service
        status, role = {
            True: ("muted", "danger"),
            False: ("live", "success"),
            None: ("unknown", "neutral"),
        }[service.muted]
        device = service.device_name if service.device_id else t("dashboard.default_mic")
        self.mute.display(t("mute.title"), t(f"mute.{status}"), device, role)

    def refresh_guard(self):
        guard = self.context.microphone_guard_service
        if not guard.devices:
            status, role = "unavailable", "danger"
            details = t("dashboard.microphone_body_unavailable")
        elif guard.guarded_devices:
            status, role = "active", "success"
            details = "\n".join(
                t("dashboard.guard_text_active", name=device.display_name,
                  level=device.current_level, target=device.target_level)
                for device in guard.guarded_devices
            )
        else:
            status, role = "inactive", "neutral"
            details = t("dashboard.microphone_body_inactive")
        self.guard.display(t("dashboard.microphone_card_title"),
                           t(f"dashboard.microphone_state_{status}"), details, role)
        time = guard.get_last_correction_text()
        self.correction.setVisible(bool(time and time != "–"))
        self.correction.setText(t("dashboard.last_correction", time=time))
