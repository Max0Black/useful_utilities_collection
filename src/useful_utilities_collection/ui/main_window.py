from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QCloseEvent, QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from useful_utilities_collection.core.app_context import AppContext
from useful_utilities_collection.core.translation import t
from useful_utilities_collection.modules.about.module import create_module as create_about_module
from useful_utilities_collection.modules.dashboard.module import create_module as create_dashboard_module
from useful_utilities_collection.modules.input_lock.module import create_module as create_input_lock_module
from useful_utilities_collection.modules.microphone_guard.module import create_module as create_microphone_guard_module
from useful_utilities_collection.modules.mute.module import create_module as create_mute_module
from useful_utilities_collection.modules.settings.module import create_module as create_settings_module
from useful_utilities_collection.ui.components import label, tool_icon
from useful_utilities_collection.version import __version__
from useful_utilities_collection.ui.guard_exit_dialog import GuardExitDialog
from useful_utilities_collection.ui.tray_manager import TrayManager


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext, app_icon: QIcon):
        super().__init__()
        self.context = context
        self.app_icon = app_icon
        self._allow_exit = False
        self.modules = [
            create_dashboard_module(),
            create_input_lock_module(),
            create_microphone_guard_module(),
            create_mute_module(),
            create_settings_module(),
            create_about_module(),
        ]
        self.nav_buttons: list[QPushButton] = []
        self.pages: list[QWidget] = []
        self.settings_index = None

        self.setWindowTitle("Useful Utilities Collection")
        self.resize(1200, 820)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

        self._build_ui()
        self._setup_events()

    # ── UI Construction ────────────────────────────────────────────────
    def _build_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentStack")
        layout.addWidget(self._build_sidebar())
        layout.addWidget(self.stack, 1)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 24, 14, 18)
        layout.setSpacing(5)

        brand = QHBoxLayout()
        brand.setContentsMargins(10, 0, 10, 0)
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(self.app_icon.pixmap(34, 34))
        brand.addStretch()
        brand.addWidget(logo, 0, Qt.AlignVCenter)
        brand.addWidget(label("SidebarTitle", "UUC"), 0, Qt.AlignVCenter)
        version = label("SidebarVersion", f"v{__version__}")
        version.setAlignment(Qt.AlignCenter)
        brand.addWidget(version, 0, Qt.AlignVCenter)
        brand.addStretch()
        layout.addLayout(brand)
        layout.addSpacing(24)

        for index, module in enumerate(self.modules):
            if module.module_id == "settings":
                self.settings_index = index
                layout.addStretch()
                layout.addWidget(self._build_guard_indicator())
                layout.addSpacing(10)

            page = module.page_factory(self.context)
            self.pages.append(page)
            scroll = QScrollArea()
            scroll.setObjectName("PageScroll")
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)

            button = QPushButton()
            button.setObjectName("SidebarIconButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setIcon(tool_icon(module.module_id))
            button.setIconSize(QSize(22, 22))
            button.clicked.connect(lambda checked=False, i=index: self.switch_page(i))
            self.nav_buttons.append(button)
            layout.addWidget(button)
        return sidebar

    def _build_guard_indicator(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("GuardStatusIndicator")
        row = QHBoxLayout(frame)
        row.setContentsMargins(15, 12, 12, 12)
        self.guard_dot = label("GuardDot", "●")
        self.guard_status_text = label("GuardStatusText")
        row.addWidget(self.guard_dot)
        row.addWidget(self.guard_status_text, 1)
        return frame

    # ── Event Setup & Wiring ──────────────────────────────────────────
    def _setup_events(self) -> None:
        self.tray_manager = TrayManager(self, self.app_icon)
        self.tray_icon = self.tray_manager.tray_icon

        self.context.state_changed.connect(self.tray_manager.update_actions)
        self.context.input_lock_service.state.changed.connect(self.tray_manager.update_actions)
        self.context.state_changed.connect(self.retranslate_ui)
        self.context.guard_updated.connect(self._update_guard_indicator)
        self.context.notification_requested.connect(self.show_tray_message)

        QGuiApplication.instance().commitDataRequest.connect(self.on_commit_data)

        self._alt_f4_shortcut = QShortcut(QKeySequence("Alt+F4"), self)
        self._alt_f4_shortcut.activated.connect(self._alt_f4_activated)

        self.retranslate_ui()
        self.switch_page(0)

    # ── Navigation & Actions ──────────────────────────────────────────
    def switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for button_index, button in enumerate(self.nav_buttons):
            button.setChecked(button_index == index)

        page = self.pages[index]
        if hasattr(page, "refresh"):
            page.refresh()

    def open_settings(self) -> None:
        if self.settings_index is not None:
            self.switch_page(self.settings_index)
        self.show_and_activate()

    def show_and_activate(self) -> None:
        self.show()
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def exit_app(self) -> None:
        self._allow_exit = True
        self.context.input_lock_service.unlock()
        self.tray_manager.hide()
        QApplication.quit()

    def _alt_f4_activated(self) -> None:
        if self.tray_manager.is_visible():
            self.tray_manager.show_message(
                t("app.alt_f4_terminated_title"),
                t("app.alt_f4_terminated_body"),
            )
        self.exit_app()

    def on_commit_data(self, manager) -> None:
        self._allow_exit = True

    def show_tray_message(self, title: str, message: str) -> None:
        if self.isHidden() or self.isMinimized():
            self.tray_manager.show_message(title, message)

    def _update_guard_indicator(self) -> None:
        guard_active = bool(self.context.microphone_guard_service.guarded_devices)
        key = "status_title_active" if guard_active else "status_title_inactive"
        self.guard_status_text.setText(t(f"microphone_guard.{key}"))
        for widget in (self.guard_dot, self.guard_status_text):
            widget.setProperty("active", guard_active)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def retranslate_ui(self) -> None:
        self.setWindowTitle(t("app.title"))
        self.tray_manager.retranslate_ui()
        for module, button in zip(self.modules, self.nav_buttons):
            button.setText(t(f"{module.module_id}.title"))
        self._update_guard_indicator()

    # ── Window Lifecycle Events ───────────────────────────────────────
    def closeEvent(self, event: QCloseEvent) -> None:
        if self._allow_exit:
            self.context.input_lock_service.unlock()
            self.tray_manager.hide()
            event.accept()
            return

        close_to_tray = self.context.settings_service.get_close_to_tray()
        guard_active = self.context.microphone_guard_service.guard_enabled

        if guard_active:
            dlg = GuardExitDialog(self)
            if dlg.exec() == QDialog.Accepted:
                self.exit_app()
                event.accept()
            else:
                event.ignore()
        elif close_to_tray:
            event.ignore()
            self.hide_to_tray()
        else:
            self.exit_app()
            event.accept()

    def hide_to_tray(self) -> None:
        self.hide()
        locks = self.context.input_lock_service
        if locks.keyboard_locked() or locks.mouse_locked():
            locks.unlock()
        if self.tray_manager.is_visible() and self.context.settings_service.get_notify_on_minimize():
            self.tray_manager.show_message(t("app.tray_message_title"), t("app.tray_message_body"))

    def changeEvent(self, event: QEvent) -> None:
        if (event.type() == QEvent.WindowStateChange and self.isMinimized()
                and self.context.settings_service.get_close_to_tray()):
            self.hide_to_tray()
        super().changeEvent(event)
