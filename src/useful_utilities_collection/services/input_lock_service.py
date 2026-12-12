from useful_utilities_collection.services.input_lock_state import InputLockState
from useful_utilities_collection.services.keyboard_lock_service import KeyboardLockService
from useful_utilities_collection.services.mouse_lock_service import MouseLockService


class InputLockService:
    def __init__(self, settings_service=None):
        self.state = InputLockState()
        self.settings_service = settings_service
        self._emergency_unlock_callbacks = []
        self.keyboard_lock_service = KeyboardLockService(
            settings_service=settings_service,
            on_emergency_unlock=self.emergency_unlock,
        )
        self.mouse_lock_service = MouseLockService(
            settings_service=settings_service,
            on_emergency_unlock=self.emergency_unlock,
        )
        self._sync_state()

    def add_emergency_unlock_callback(self, callback) -> None:
        if callback not in self._emergency_unlock_callbacks:
            self._emergency_unlock_callbacks.append(callback)

    def remove_emergency_unlock_callback(self, callback) -> None:
        if callback in self._emergency_unlock_callbacks:
            self._emergency_unlock_callbacks.remove(callback)

    def emergency_unlock(self) -> bool:
        result = self.unlock()
        for callback in list(self._emergency_unlock_callbacks):
            try:
                callback()
            except Exception:
                pass
        return result

    def update_hotkey(self) -> None:
        self.keyboard_lock_service.update_hotkey()
        self.mouse_lock_service.update_hotkey()

    def lock_keyboard(self) -> bool:
        self.unlock_mouse()
        result = self.keyboard_lock_service.lock()
        self._sync_state()
        return result

    def unlock_keyboard(self) -> bool:
        result = self.keyboard_lock_service.unlock()
        self._sync_state()
        return result

    def lock_mouse(self) -> bool:
        self.unlock_keyboard()
        result = self.mouse_lock_service.lock()
        self._sync_state()
        return result

    def unlock_mouse(self) -> bool:
        result = self.mouse_lock_service.unlock()
        self._sync_state()
        return result

    def lock_both(self) -> bool:
        if not self.keyboard_lock_service.lock() or not self.mouse_lock_service.lock():
            self.unlock()
            return False
        self._sync_state()
        return True

    def unlock(self) -> bool:
        keyboard_ok = self.keyboard_lock_service.unlock()
        mouse_ok = self.mouse_lock_service.unlock()
        self._sync_state()
        return keyboard_ok and mouse_ok

    def keyboard_locked(self) -> bool:
        return self.state.keyboard_locked()

    def mouse_locked(self) -> bool:
        return self.state.mouse_locked()

    def shutdown(self) -> None:
        self.mouse_lock_service.shutdown()
        self.keyboard_lock_service.shutdown()

    def _sync_state(self) -> None:
        self.state.set_state(
            self.keyboard_lock_service.is_locked(),
            self.mouse_lock_service.is_locked(),
        )