from PySide6.QtCore import QObject, Signal

from useful_utilities_collection.services.mute_service import MuteService
from useful_utilities_collection.services.mute_shortcut import MuteShortcut
from useful_utilities_collection.core.app_state import AppState
from useful_utilities_collection.services.microphone_guard_service import MicrophoneGuardService
from useful_utilities_collection.services.input_lock_service import InputLockService
from useful_utilities_collection.services.settings_service import SettingsService
from useful_utilities_collection.core.translation import set_language


class AppContext(QObject):
    state_changed = Signal()
    guard_updated = Signal()
    mute_toggle_requested = Signal()
    notification_requested = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.state = AppState()
        self.settings_service = SettingsService()
        set_language(self.settings_service.get_language())

        self.mute_service = MuteService(self)
        self.mute_service.failed.connect(self.notification_requested)
        self.mute_toggle_requested.connect(self.mute_service.toggle)
        self.mute_shortcut = MuteShortcut(self.mute_toggle_requested.emit, self.settings_service)
        self.input_lock_service = InputLockService(self.settings_service)
        self.microphone_guard_service = MicrophoneGuardService()
        self.state.microphone_guard_active = self.microphone_guard_service.guard_enabled

    def notify_state_changed(self) -> None:
        self.state.microphone_guard_active = self.microphone_guard_service.guard_enabled
        self.state_changed.emit()
