"""Exercise the actual page factories with isolated settings and simulated devices."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from useful_utilities_collection.core.app_context import AppContext
from useful_utilities_collection.core.translation import get_language, set_language, t
from useful_utilities_collection.services import audio_backend
from useful_utilities_collection.services.input_lock_state import InputLockState
from useful_utilities_collection.ui.main_window import MainWindow


class TestPages(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.addCleanup(set_language, get_language())
        for module in ("settings_service", "microphone_guard_service", "mute_service"):
            settings = self.enterContext(patch(f"useful_utilities_collection.services.{module}.QSettings"))
            settings.return_value.value.side_effect = lambda key, default=None: default
        for service in ("InputLockService", "MuteShortcut"):
            self.enterContext(patch(f"useful_utilities_collection.core.app_context.{service}"))
        self.enterContext(patch("useful_utilities_collection.ui.main_window.TrayManager"))
        self.enterContext(patch("useful_utilities_collection.services.settings_service.AutostartService"))
        self.enterContext(patch.object(audio_backend, "get_default_device_id", return_value="usb"))
        mic = MagicMock(id="usb", FriendlyName="USB Headset")
        mic.EndpointVolume.GetMasterVolumeLevelScalar.return_value = 0.8
        self.enterContext(patch.object(audio_backend, "get_all_capture_devices", return_value=[mic]))
        self.endpoint = MagicMock()
        self.endpoint.GetMute.return_value = False
        self.enterContext(patch.object(audio_backend, "get_mute_endpoint", return_value=self.endpoint))
        self.context = AppContext()
        self.context.input_lock_service.state = InputLockState()
        self.window = MainWindow(self.context, QIcon())
        self.addCleanup(self.window.deleteLater)

    def test_navigation_and_language_change(self):
        self.assertEqual(len(self.window.pages), 6)
        for language in ("de", "en"):
            set_language(language)
            self.context.notify_state_changed()
            for index, page in enumerate(self.window.pages):
                self.window.switch_page(index)
                self.assertEqual(self.window.stack.currentIndex(), index)
                self.assertEqual(page.title_label.text(), t(f"{page.module_id}.page_title"))
                self.assertEqual(page.subtitle_label.text(), t(f"{page.module_id}.page_subtitle"))
        self.context.input_lock_service.update_hotkey.assert_not_called()

    def test_hidden_window_updates_mute_and_dashboard(self):
        self.window.hide()
        dashboard = self.window.pages[0]
        self.endpoint.GetMute.side_effect = [True, False]
        self.context.mute_toggle_requested.emit()
        self.endpoint.SetMute.assert_called_once_with(False, None)
        self.assertEqual(dashboard.mute.value.text(), t("mute.live"))
        self.assertFalse(self.window.isVisible())
