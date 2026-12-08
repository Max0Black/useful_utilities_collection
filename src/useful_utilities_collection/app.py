import math
import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, QRectF
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen, QSystemTrayIcon
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor, QFont, QBrush

# Heavy modules (audio stack, pages) are imported inside the startup steps,
# after the splash is on screen, so it can animate while they load.
from useful_utilities_collection.ui.theme import APP_STYLE

_INSTANCE_KEY = "UUC_SingleInstance_7f3a2b"


def _to_bool_setting(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(value)


class AnimatedSplashScreen(QSplashScreen):
    def __init__(self, fallback_icon_path: Path, message: str = ""):
        pixmap = QPixmap(280, 320)
        pixmap.fill(Qt.transparent)
        super().__init__(pixmap)

        self.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.message = message
        self._started = time.monotonic()

        # Load and scale the logo
        self.logo_pixmap = QPixmap(str(fallback_icon_path))
        if not self.logo_pixmap.isNull():
            self.logo_pixmap = self.logo_pixmap.scaled(
                140, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )

        # Pre-render static background card and logo into base pixmap
        self.base_pixmap = QPixmap(280, 320)
        self.base_pixmap.fill(Qt.transparent)
        p = QPainter(self.base_pixmap)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QBrush(QColor("#161b22")))
        p.setPen(QPen(QColor("#2d333b"), 1.5))
        p.drawRoundedRect(QRectF(1, 1, 278, 318), 18, 18)
        if not self.logo_pixmap.isNull():
            lx = (280 - 140) // 2
            ly = 35
            p.drawPixmap(lx, ly, self.logo_pixmap)
        if self.message:
            p.setPen(QColor("#e6edf3"))
            font = QFont("Segoe UI", 10)
            font.setBold(True)
            p.setFont(font)
            text_rect = QRectF(10, 240, 260, 40)
            p.drawText(text_rect, Qt.AlignHCenter | Qt.AlignTop, self.message)
        p.end()

        # The phase is derived from wall-clock time, so even if a startup step
        # holds the GUI thread for a moment the dots continue where they
        # should be instead of freezing and replaying.
        self.animation_timer = QTimer(self)
        self.animation_timer.setTimerType(Qt.PreciseTimer)
        self.animation_timer.timeout.connect(self._animate_tick)
        self.animation_timer.start(16)

    def _animate_tick(self) -> None:
        # Only repaint the small dots area (cx=140, cy=215)
        self.update(80, 200, 120, 35)

    def hideEvent(self, event) -> None:
        self.animation_timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw pre-rendered static base
        painter.drawPixmap(0, 0, self.base_pixmap)

        # Draw smooth pulsing dots
        cx = 280 // 2
        cy = 215
        dot_radius = 4
        spacing = 20

        for i in range(3):
            elapsed = time.monotonic() - self._started
            phase = (elapsed * 8.0 - i * 0.8) % (2 * math.pi)
            lift = -math.sin(phase) * 5 if math.sin(phase) > 0 else 0
            alpha = int(140 + 115 * max(0.0, math.sin(phase)))

            dot_color = QColor(88, 166, 255, alpha)
            painter.setBrush(QBrush(dot_color))
            painter.setPen(Qt.NoPen)
            dx = cx + (i - 1) * spacing
            painter.drawEllipse(QRectF(dx - dot_radius, cy + lift - dot_radius,
                                       dot_radius * 2, dot_radius * 2))


WINDOWS_APP_ID = "UsefulUtilitiesCollection.DesktopApp.1.0"


def _register_toast_compat_id() -> None:
    if sys.platform != "win32":
        return
    try:
        import winreg
        key_path = f"Software\\Classes\\AppUserModelId\\{WINDOWS_APP_ID}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "Useful Utilities Collection")
            winreg.SetValueEx(key, "ShowInSettings", 0, winreg.REG_DWORD, 1)
    except Exception:
        pass


def _resolve_asset(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent)))
    candidate = Path(base) / "assets" / name
    if candidate.exists():
        return candidate
    # Fallback to the source tree location (running as a script).
    return Path(__file__).resolve().parent / "assets" / name


def _set_windows_app_id() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WINDOWS_APP_ID)
    except Exception:
        pass


_ERROR_ALREADY_EXISTS = 183
_instance_mutex = None  # kept alive for the whole process lifetime


def _acquire_instance_lock() -> bool:
    """Claim the single-instance lock. Returns False if another instance holds it.

    A named mutex is exclusive and taken in microseconds, unlike the local
    socket, which only listens once startup is underway. Two launches at
    logon (e.g. Run key + Startup shortcut) therefore can't both start.
    """
    global _instance_mutex
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        handle = kernel32.CreateMutexW(None, False, f"Local\\{_INSTANCE_KEY}")
        if ctypes.get_last_error() == _ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(ctypes.c_void_p(handle))
            return False
        _instance_mutex = handle
    except Exception:
        pass
    return True


def _signal_existing_instance(show: bool) -> None:
    """Tell the running instance about this launch.

    A minimized launch (autostart) must never pull the window of the
    running instance to the front, so it only sends PING.
    """
    message = b"SHOW" if show else b"PING"
    # The running instance may still be starting up: retry for a moment.
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        socket = QLocalSocket()
        socket.connectToServer(_INSTANCE_KEY)
        if socket.waitForConnected(250):
            socket.write(message)
            socket.flush()
            socket.waitForBytesWritten(300)
            socket.disconnectFromServer()
            return
        time.sleep(0.1)


class _InstanceServer:
    """Receives SHOW requests from later launches. Requests that arrive
    before the main window exists are remembered and applied afterwards."""

    def __init__(self):
        self.window = None
        self.show_pending = False
        self.server = QLocalServer()
        self.server.newConnection.connect(self._on_new_connection)
        if not self.server.listen(_INSTANCE_KEY):
            # Stale endpoint from a crashed instance – we hold the mutex, so it's ours.
            QLocalServer.removeServer(_INSTANCE_KEY)
            self.server.listen(_INSTANCE_KEY)

    def _on_new_connection(self) -> None:
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            client.readyRead.connect(lambda c=client: self._on_ready_read(c))
            client.disconnected.connect(client.deleteLater)

    def _on_ready_read(self, client) -> None:
        data = bytes(client.readAll())
        if b"SHOW" not in data:
            return
        if self.window is None:
            self.show_pending = True
        else:
            self.window.show_and_activate()

    def attach_window(self, window) -> None:
        self.window = window
        if self.show_pending:
            self.show_pending = False
            window.show_and_activate()


class _Startup:
    """Builds the application in small steps driven by the event loop, so
    the splash keeps animating between them."""

    def __init__(self, app: QApplication, is_minimized: bool, splash, instance_server: _InstanceServer):
        self.app = app
        self.is_minimized = is_minimized
        self.splash = splash
        self.instance_server = instance_server
        self.context = None
        self.window = None
        self._steps = self._run_steps()

    def start(self) -> None:
        QTimer.singleShot(0, self._advance)

    def _advance(self) -> None:
        try:
            next(self._steps)
        except StopIteration:
            return
        except Exception:
            # An exception inside a Qt slot would otherwise just be printed and
            # leave an invisible process (or a splash that never closes).
            details = traceback.format_exc()
            print(details, file=sys.stderr)
            if self.splash:
                self.splash.close()
            QMessageBox.critical(None, "Useful Utilities Collection", f"Startup failed:\n\n{details}")
            self.app.exit(1)
            return
        QTimer.singleShot(0, self._advance)

    def _run_steps(self):
        windows_icon_path = _resolve_asset("icon.ico")
        fallback_icon_path = _resolve_asset("icon.png")
        icon_path = windows_icon_path if windows_icon_path.exists() else fallback_icon_path
        app_icon = QIcon(str(icon_path))
        self.app.setWindowIcon(app_icon)
        yield

        from useful_utilities_collection.core.app_context import AppContext
        yield
        self.context = AppContext()
        yield

        from useful_utilities_collection.ui.main_window import MainWindow
        yield
        window = MainWindow(self.context, app_icon)
        window.setWindowIcon(app_icon)
        self.window = window
        yield

        if not self.is_minimized:
            window.show()
            if self.splash:
                self.splash.finish(window)
        self.instance_server.attach_window(window)

        # Autostart: remind via tray that the guard is running.
        if self.is_minimized:
            context = self.context

            def show_startup_notification():
                if context.microphone_guard_service._guard_enabled:
                    from useful_utilities_collection.core.translation import t
                    window.tray_manager.show_message(
                        t("app.guard_active_startup_title"),
                        t("app.guard_active_startup_body"),
                        QSystemTrayIcon.Information,
                        4000,
                    )
            QTimer.singleShot(30000, show_startup_notification)


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Useful Utilities Collection")
    app.setQuitOnLastWindowClosed(False)

    _set_windows_app_id()

    from PySide6.QtCore import QSettings

    # --- Determine startup mode ---
    _qs = QSettings("UsefulUtilitiesCollection", "UsefulUtilitiesCollection")
    _persisted_minimized = _to_bool_setting(_qs.value("general/start_minimized", False))
    is_minimized = ("--minimized" in sys.argv) or _persisted_minimized

    # --- Single instance: decided before any expensive work ---
    if not _acquire_instance_lock():
        _signal_existing_instance(show=not is_minimized)
        return 0
    instance_server = _InstanceServer()

    # --- Splash first, so it is visible during the heavy imports ---
    splash = None
    if not is_minimized:
        from useful_utilities_collection.core.translation import set_language, t

        set_language(str(_qs.value("general/language", "en")))
        splash = AnimatedSplashScreen(_resolve_asset("icon.png"), t("app.starting"))
        splash.show()
        app.processEvents()

    app.setStyleSheet(APP_STYLE)
    _register_toast_compat_id()

    startup = _Startup(app, is_minimized, splash, instance_server)
    startup.start()

    exit_code = 0
    try:
        exit_code = app.exec()
    finally:
        if startup.context is not None:
            startup.context.input_lock_service.shutdown()

    return exit_code
