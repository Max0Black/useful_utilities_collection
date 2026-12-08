import sys
import os
from pathlib import Path

if sys.platform == "win32":
    import winreg


class AutostartService:
    """Windows autostart via the HKCU Run key.

    Only one mechanism is used: registering both a Run value and a Startup
    folder shortcut launched the app twice at logon, and the second launch
    brought the window of the first one to the front. Shortcuts written by
    older versions are removed when autostart is toggled.
    """
    APP_NAME = "UsefulUtilitiesCollection"
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    # Task Manager's "Startup apps" on/off switch lives here; an odd first byte means disabled.
    STARTUP_APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"

    def enable(self) -> bool:
        if sys.platform != "win32":
            return False
        ok = self._enable_registry()
        if ok:
            self._clear_startup_approved_flag()
        self._create_startup_shortcut(False)
        return ok

    def disable(self) -> bool:
        if sys.platform != "win32":
            return False
        reg_success = self._disable_registry()
        shortcut_success = self._create_startup_shortcut(False)
        return reg_success and shortcut_success

    def is_enabled(self) -> bool:
        """True if the app will start at logon: the Run value exists and is not
        switched off in Task Manager, or a legacy shortcut is still present."""
        if sys.platform != "win32":
            return False
        if os.path.exists(self._legacy_shortcut_path()):
            return True
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_READ) as key:
                winreg.QueryValueEx(key, self.APP_NAME)
        except Exception:
            return False
        return not self._is_disabled_in_task_manager()

    @classmethod
    def _legacy_shortcut_path(cls) -> str:
        startup_dir = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
        return os.path.join(startup_dir, f"{cls.APP_NAME}.lnk")

    def _is_disabled_in_task_manager(self) -> bool:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.STARTUP_APPROVED_KEY, 0, winreg.KEY_READ
            ) as key:
                value, _ = winreg.QueryValueEx(key, self.APP_NAME)
        except Exception:
            return False
        return isinstance(value, (bytes, bytearray)) and len(value) > 0 and value[0] % 2 == 1

    def _clear_startup_approved_flag(self) -> None:
        """The user explicitly enabled autostart in the app: drop a stale
        'disabled' flag from Task Manager (a missing value means enabled)."""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, self.STARTUP_APPROVED_KEY, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, self.APP_NAME)
        except Exception:
            pass

    @classmethod
    def _get_target_executable_and_args(cls) -> tuple[str, str, str]:
        """Resolves target path, arguments, and working directory for autostart.
        Always points to the exact executable where the application is located and started from."""
        # When frozen by PyInstaller, sys.executable points directly to the running .exe
        # sys.argv[0] also holds the path to the executable
        current_exe = Path(sys.executable).resolve()
        is_python = "python.exe" in current_exe.name.lower() or "pythonw.exe" in current_exe.name.lower()

        if not is_python:
            # Running directly as standalone EXE — always use the current location of this EXE!
            return str(current_exe), "--minimized", str(current_exe.parent)

        # Running via Python interpreter in dev environment:
        # Check if a compiled UUC.exe exists in the local build dist directory
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        dist_exe = project_root / "dist" / "UUC.exe"
        if dist_exe.exists():
            return str(dist_exe.resolve()), "--minimized", str(dist_exe.parent.resolve())

        # Fallback to dev python script only if no compiled EXE exists at all
        main_py = Path(__file__).resolve().parent.parent / "main.py"
        return str(current_exe), f'"{main_py}" --minimized', str(main_py.parent)

    # ---------------------------------------------------------------------
    # Internal helpers for registry manipulation
    # ---------------------------------------------------------------------
    def _enable_registry(self) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                target_path, arguments, _ = self._get_target_executable_and_args()
                cmd = f'"{target_path}" {arguments}'.strip()
                winreg.SetValueEx(key, self.APP_NAME, 0, winreg.REG_SZ, cmd)
            return True
        except Exception:
            return False

    def _disable_registry(self) -> bool:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                try:
                    winreg.DeleteValue(key, self.APP_NAME)
                except FileNotFoundError:
                    pass
            return True
        except Exception:
            return False

    # ---------------------------------------------------------------------
    # Legacy Startup folder shortcut (written by older versions) – removal only
    # ---------------------------------------------------------------------
    @classmethod
    def _create_startup_shortcut(cls, enabled: bool) -> bool:
        """Remove the shortcut older versions created. Creating is no longer
        supported (enabled=True is a no-op) – the Run key is the only mechanism."""
        if enabled:
            return True
        shortcut_path = cls._legacy_shortcut_path()
        if os.path.exists(shortcut_path):
            try:
                os.remove(shortcut_path)
            except Exception:
                return False
        return True
