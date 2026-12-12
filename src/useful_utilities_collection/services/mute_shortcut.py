import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, Qt, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication


def windows_keys(sequence):
    keys = QKeySequence(sequence)
    if keys.count() != 1:
        return None
    combo = keys[0]
    modifiers = combo.keyboardModifiers()
    flags = 0x4000  # MOD_NOREPEAT
    for modifier, flag in ((Qt.AltModifier, 1), (Qt.ControlModifier, 2),
                           (Qt.ShiftModifier, 4), (Qt.MetaModifier, 8)):
        if modifiers & modifier:
            flags |= flag
    key = combo.key().value
    if Qt.Key_F1 <= key <= Qt.Key_F24:
        return flags, 0x70 + key - Qt.Key_F1.value
    if flags == 0x4000:
        return None
    if 65 <= key <= 90 or 48 <= key <= 57:
        return flags, key
    special = {Qt.Key_Space: 32, Qt.Key_Insert: 45, Qt.Key_Delete: 46,
               Qt.Key_Home: 36, Qt.Key_End: 35, Qt.Key_PageUp: 33, Qt.Key_PageDown: 34,
               Qt.Key_Left: 37, Qt.Key_Up: 38, Qt.Key_Right: 39, Qt.Key_Down: 40,
               Qt.Key_Return: 13, Qt.Key_Backspace: 8, Qt.Key_Pause: 19}
    if key in special:
        return flags, special[key]
    return None


class MuteShortcut(QAbstractNativeEventFilter):
    """Register on Qt's GUI thread so hiding the window cannot disable the shortcut."""

    def __init__(self, toggle, settings):
        super().__init__()
        self.toggle = toggle
        self.settings = settings
        self.binding = None
        self.hotkey_id = 0x5543
        app = QApplication.instance()
        app.installNativeEventFilter(self)
        app.aboutToQuit.connect(self.release)
        self.register(settings.get_mute_hotkey())

    def register(self, sequence):
        binding = windows_keys(sequence)
        if not binding or binding == windows_keys(self.settings.get_mouse_lock_hotkey()):
            return False
        if binding == self.binding:
            return True
        # Reserve the new combination before releasing the working one.
        new_id = self.hotkey_id ^ 1
        if not ctypes.windll.user32.RegisterHotKey(None, new_id, *binding):
            return False
        if self.binding:
            ctypes.windll.user32.UnregisterHotKey(None, self.hotkey_id)
        self.hotkey_id = new_id
        self.binding = binding
        return True

    def nativeEventFilter(self, event_type, message):
        if event_type in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0312 and msg.wParam == self.hotkey_id and self.binding:
                QTimer.singleShot(0, self.toggle)
                return True, 0
        return False, 0

    def release(self):
        QApplication.instance().removeNativeEventFilter(self)
        if self.binding:
            ctypes.windll.user32.UnregisterHotKey(None, self.hotkey_id)
            self.binding = None
