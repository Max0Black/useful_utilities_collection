import sys
import os
import subprocess
from pathlib import Path

if sys.platform == "win32":
    import winreg


class AutostartService:
    """Service handling Windows autostart registration via registry and startup folder shortcut.
    Mirrors the previous implementation in SettingsService but isolated for reuse.
    """
    APP_NAME = "UsefulUtilitiesCollection"
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def enable(self) -> bool:
        """Enable autostart. Returns True if either registry or shortcut succeeded."""
        if sys.platform != "win32":
            return False
        if self._enable_registry():
            self._create_startup_shortcut(False)
            return True
        return self._create_startup_shortcut(True)

    def disable(self) -> bool:
        """Disable autostart. Returns True if either registry or shortcut succeeded."""
        if sys.platform != "win32":
            return False
        reg_success = self._disable_registry()
        shortcut_success = self._create_startup_shortcut(False)
        return reg_success or shortcut_success

    def is_enabled(self) -> bool:
        """Check if autostart is enabled via registry or shortcut."""
        if sys.platform != "win32":
            return False
        reg_exists = False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_READ) as key:
                _value, _ = winreg.QueryValueEx(key, self.APP_NAME)
                reg_exists = True
        except Exception:
            pass
        startup_dir = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
        shortcut_path = os.path.join(startup_dir, f"{self.APP_NAME}.lnk")
        shortcut_exists = os.path.exists(shortcut_path)
        return reg_exists or shortcut_exists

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
            return str(current_exe), "--autostart", str(current_exe.parent)

        # Running via Python interpreter in dev environment:
        # Check if a compiled UUC.exe exists in the local build dist directory
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        dist_exe = project_root / "dist" / "UUC.exe"
        if dist_exe.exists():
            return str(dist_exe.resolve()), "--autostart", str(dist_exe.parent.resolve())

        # Fallback to dev python script only if no compiled EXE exists at all
        main_py = Path(__file__).resolve().parent.parent / "main.py"
        return str(current_exe), f'"{main_py}" --autostart', str(main_py.parent)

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
    # Shortcut creation / removal – via VBScript script or PowerShell
    # ---------------------------------------------------------------------
    @classmethod
    def _create_startup_shortcut(cls, enabled: bool) -> bool:
        """Create or delete the startup folder shortcut.
        Returns True on success (or when disabling and shortcut does not exist)."""
        startup_dir = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
        shortcut_path = os.path.join(startup_dir, f"{cls.APP_NAME}.lnk")
        if not enabled:
            if os.path.exists(shortcut_path):
                try:
                    os.remove(shortcut_path)
                except Exception:
                    pass
            return True

        # Determine target, arguments and working directory
        target_path, arguments, working_dir = cls._get_target_executable_and_args()

        # Fast direct WScript.Shell invocation using a temporary .vbs script
        import tempfile
        vbs_content = (
            f'Set sh = CreateObject("WScript.Shell")\r\n'
            f'Set sc = sh.CreateShortcut("{shortcut_path}")\r\n'
            f'sc.TargetPath = "{target_path}"\r\n'
            f'sc.Arguments = "{arguments}"\r\n'
            f'sc.WorkingDirectory = "{working_dir}"\r\n'
            f'sc.Save\r\n'
        )
        temp_vbs = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".vbs", delete=False, mode="w", encoding="utf-8") as f:
                f.write(vbs_content)
                temp_vbs = f.name
            subprocess.run(
                ["cscript", "//nologo", temp_vbs],
                capture_output=True,
                text=True,
                check=True,
                creationflags=0x08000000  # CREATE_NO_WINDOW
            )
            return True
        except Exception:
            # Fallback to powershell if cscript is not available
            ps_cmd = (
                f'$WshShell = New-Object -ComObject WScript.Shell; '
                f'$Shortcut = $WshShell.CreateShortcut("{shortcut_path}"); '
                f'$Shortcut.TargetPath = "{target_path}"; '
                f'$Shortcut.Arguments = "{arguments}"; '
                f'$Shortcut.WorkingDirectory = "{working_dir}"; '
                f'$Shortcut.Save()'
            )
            try:
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    check=True,
                    creationflags=0x08000000  # CREATE_NO_WINDOW
                )
                return True
            except Exception:
                return False
        finally:
            if temp_vbs and os.path.exists(temp_vbs):
                try:
                    os.remove(temp_vbs)
                except Exception:
                    pass
