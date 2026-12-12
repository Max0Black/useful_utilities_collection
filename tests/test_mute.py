import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from useful_utilities_collection.services import audio_backend
from useful_utilities_collection.services.mute_shortcut import MuteShortcut, windows_keys


class TestMute(unittest.TestCase):
    def test_device_disconnect_never_toggles_default(self):
        with patch.object(audio_backend, "AudioUtilities") as audio:
            device = audio.GetDeviceEnumerator.return_value.GetDevice.return_value
            device.GetState.return_value = 8  # DEVICE_STATE_UNPLUGGED
            self.assertIsNone(audio_backend.get_mute_endpoint("usb"))
            audio.GetDeviceEnumerator.return_value.GetDevice.assert_called_once_with("usb")
            audio.GetMicrophone.assert_not_called()
            device.Activate.assert_not_called()

    def test_hotkey_conflict_keeps_previous_binding(self):
        settings = MagicMock()
        settings.get_mouse_lock_hotkey.return_value = "Shift+Alt+M"
        settings.get_mute_hotkey.return_value = "Ctrl+Alt+M"
        with patch("useful_utilities_collection.services.mute_shortcut.QApplication"), \
                patch("useful_utilities_collection.services.mute_shortcut.ctypes") as win:
            user = win.windll.user32
            user.RegisterHotKey.side_effect = [True, False, True]
            shortcut = MuteShortcut(lambda: None, settings)
            first_id = shortcut.hotkey_id
            self.assertFalse(shortcut.register("Alt+Shift+M"))
            self.assertFalse(shortcut.register("M"))
            self.assertFalse(shortcut.register("Ctrl+Shift+U"))
            self.assertEqual(shortcut.binding, (0x4003, ord("M")))
            user.UnregisterHotKey.assert_not_called()
            self.assertTrue(shortcut.register("F8"))
            self.assertEqual(shortcut.binding, windows_keys("F8"))
            user.UnregisterHotKey.assert_called_once_with(None, first_id)
            shortcut.release()
