import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import unittest
from unittest.mock import patch, MagicMock

from useful_utilities_collection.services.autostart_service import AutostartService


class TestAutostartService(unittest.TestCase):
    def setUp(self):
        # Patch winreg at module level in autostart_service
        self.mock_winreg = MagicMock()
        self.mock_winreg.HKEY_CURRENT_USER = 0x80000001
        self.mock_winreg.KEY_READ = 0x20019
        self.mock_winreg.KEY_SET_VALUE = 0x0002
        self.mock_winreg.REG_SZ = 1
        self.winreg_patcher = patch(
            'useful_utilities_collection.services.autostart_service.winreg',
            self.mock_winreg
        )
        # Patch sys.platform to win32
        self.platform_patcher = patch(
            'useful_utilities_collection.services.autostart_service.sys.platform',
            'win32'
        )
        # Patch os.path.exists for shortcut check
        self.exists_patcher = patch(
            'useful_utilities_collection.services.autostart_service.os.path.exists',
            return_value=False
        )
        self.winreg_patcher.start()
        self.platform_patcher.start()
        self.exists_patcher.start()

    def tearDown(self):
        self.winreg_patcher.stop()
        self.platform_patcher.stop()
        self.exists_patcher.stop()

    def test_enable_writes_registry(self):
        svc = AutostartService()
        result = svc.enable()
        self.assertTrue(result)
        self.mock_winreg.OpenKey.assert_called()
        self.mock_winreg.SetValueEx.assert_called()

    def test_disable_deletes_registry(self):
        svc = AutostartService()
        result = svc.disable()
        self.assertTrue(result)
        self.mock_winreg.OpenKey.assert_called()
        self.mock_winreg.DeleteValue.assert_called()

    def test_is_enabled_returns_true_when_key_exists(self):
        self.mock_winreg.QueryValueEx.return_value = ("some_cmd", 1)
        svc = AutostartService()
        result = svc.is_enabled()
        self.assertTrue(result)

    def test_is_enabled_returns_false_when_key_missing(self):
        self.mock_winreg.OpenKey.side_effect = WindowsError("not found")
        svc = AutostartService()
        result = svc.is_enabled()
        self.assertFalse(result)

    def test_is_enabled_non_win32(self):
        self.platform_patcher.stop()
        with patch('useful_utilities_collection.services.autostart_service.sys.platform', 'linux'):
            import importlib
            import useful_utilities_collection.services.autostart_service as autostart_service
            importlib.reload(autostart_service)
            svc = autostart_service.AutostartService()
            self.assertFalse(svc.is_enabled())
        self.platform_patcher.start()

    def test_enable_uses_only_run_key_and_removes_legacy_shortcut(self):
        # Two autostart entries launched the app twice; the second launch
        # popped the window of the first one into the foreground.
        with patch(
            'useful_utilities_collection.services.autostart_service.os.path.exists',
            return_value=True,
        ), patch('useful_utilities_collection.services.autostart_service.os.remove') as mock_remove:
            self.assertTrue(AutostartService().enable())
            mock_remove.assert_called_once()
            self.assertTrue(mock_remove.call_args[0][0].endswith("UsefulUtilitiesCollection.lnk"))

    def test_enable_writes_minimized_command(self):
        AutostartService().enable()
        written = self.mock_winreg.SetValueEx.call_args[0][4]
        self.assertTrue(written.endswith("--minimized"))

    def test_enable_clears_task_manager_disabled_flag(self):
        AutostartService().enable()
        opened = [c.args[1] for c in self.mock_winreg.OpenKey.call_args_list]
        self.assertIn(AutostartService.STARTUP_APPROVED_KEY, opened)
        deleted = [c.args[1] for c in self.mock_winreg.DeleteValue.call_args_list]
        self.assertIn(AutostartService.APP_NAME, deleted)

    def test_is_enabled_false_when_disabled_in_task_manager(self):
        # First query: Run value; second: StartupApproved flag (odd first byte = disabled)
        self.mock_winreg.QueryValueEx.side_effect = [("cmd", 1), (b"\x03\x00\x00\x00", 3)]
        self.assertFalse(AutostartService().is_enabled())

    def test_is_enabled_true_when_approved_in_task_manager(self):
        self.mock_winreg.QueryValueEx.side_effect = [("cmd", 1), (b"\x02\x00\x00\x00", 3)]
        self.assertTrue(AutostartService().is_enabled())

    def test_get_target_executable_prioritizes_compiled_exe(self):
        with patch.object(sys, "executable", "C:\\Python311\\python.exe"):
            with patch("pathlib.Path.exists", autospec=True) as mock_exists:
                mock_exists.side_effect = lambda p: "dist" in str(p) and str(p).endswith("UUC.exe")
                target, args, workdir = AutostartService._get_target_executable_and_args()
                self.assertTrue(target.endswith("UUC.exe"))
                self.assertEqual(args, "--minimized")

    def test_get_target_executable_when_frozen_exe(self):
        custom_exe_path = r"D:\Tools\UUC\UUC.exe"
        with patch.object(sys, "executable", custom_exe_path):
            target, args, workdir = AutostartService._get_target_executable_and_args()
            self.assertEqual(target, custom_exe_path)
            self.assertEqual(args, "--minimized")
            self.assertEqual(workdir, r"D:\Tools\UUC")


if __name__ == "__main__":
    unittest.main()
