from PySide6.QtCore import QEvent, QEasingCurve, QPropertyAnimation, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QStyle, QStyleOptionButton, QVBoxLayout, QWidget,
)

from useful_utilities_collection.core.translation import t
from useful_utilities_collection.ui.theme import ACCENT, TEXT_MUTED


# Segoe MDL2 Assets ships with Windows 10 and 11.
GLYPHS = {
    "dashboard": "\ue80f",
    "input_lock": "\ue72e",
    "microphone_guard": "\ue83d",
    "mute": "\ue720",
    "settings": "\ue713",
    "about": "\ue946",
    "keyboard": "\ue765",
    "mouse": "\ue962",
}


def tool_icon(name: str) -> QIcon:
    icon = QIcon()
    font = QFont("Segoe MDL2 Assets")
    font.setPixelSize(17)
    for state, color in ((QIcon.Off, TEXT_MUTED), (QIcon.On, ACCENT)):
        pixmap = QPixmap(44, 44)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(0, 0, 22, 22, Qt.AlignCenter, GLYPHS.get(name, "\ue74c"))
        painter.end()
        icon.addPixmap(pixmap, QIcon.Normal, state)
    return icon


def label(style: str, text: str = "", *, wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(style)
    widget.setWordWrap(wrap)
    widget.setTextFormat(Qt.PlainText)
    return widget


class ComboBox(QComboBox):
    """Keep the arrow legible on dark surfaces with the Windows style."""

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setPen(QColor(TEXT_MUTED))
        font = QFont("Segoe MDL2 Assets")
        font.setPixelSize(11)
        painter.setFont(font)
        painter.drawText(self.width() - 31, 0, 26, self.height(), Qt.AlignCenter, "\ue70d")
        painter.end()


class Switch(QCheckBox):
    """Use Qt's checkbox semantics and draw the thumb inside the styled indicator."""

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        track = self.style().subElementRect(QStyle.SE_CheckBoxIndicator, option, self)
        size = track.height() - 6
        left = track.right() - size - 2 if self.isChecked() else track.left() + 3
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("white" if self.isChecked() else TEXT_MUTED))
        painter.drawEllipse(left, track.top() + 3, size, size)
        painter.end()


class Panel(QFrame):
    """Standard content card shared by all modules."""

    def __init__(self, *, spacing: int = 12):
        super().__init__()
        self.setObjectName("Panel")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 17, 20, 17)
        self.body.setSpacing(spacing)


class ToastLabel(QLabel):
    """
    A self-contained animated/auto-hiding toast notification label that
    repositions itself automatically to the top-right of its parent window
    whenever the parent is resized.
    """
    def __init__(self, parent):
        super().__init__("", parent)
        self.setObjectName("ToastMessage")
        self.setWordWrap(True)
        self.hide()

        # Opacity effect drives a cheap fade that never triggers a relayout.
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)

        self._fade = QPropertyAnimation(self._opacity, b"opacity", self)
        self._fade.setDuration(220)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)
        self._fade.finished.connect(self._on_fade_finished)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._start_hide)

        # Install event filter to automatically reposition on parent resize
        if parent:
            parent.installEventFilter(self)

    def show_message(self, message: str, duration_ms: int = 2200) -> None:
        self.setText(message)
        self.adjustSize()
        self.position_toast()
        self.show()
        self.raise_()
        self._fade.stop()
        self._fade.setDirection(QPropertyAnimation.Forward)
        self._fade.setStartValue(self._opacity.opacity())
        self._fade.setEndValue(1.0)
        self._fade.start()
        self.timer.start(duration_ms)

    def _start_hide(self) -> None:
        self._fade.stop()
        self._fade.setDirection(QPropertyAnimation.Forward)
        self._fade.setStartValue(self._opacity.opacity())
        self._fade.setEndValue(0.0)
        self._fade.start()

    def _on_fade_finished(self) -> None:
        if self._opacity.opacity() == 0.0:
            self.hide()

    def position_toast(self) -> None:
        parent = self.parentWidget()
        if not parent:
            return
        margin = 20
        # Position at the top right of the parent with safety margins
        x = max(margin, parent.width() - self.width() - margin)
        y = margin
        self.move(x, y)

    def eventFilter(self, watched, event) -> bool:
        if watched == self.parentWidget() and event.type() == QEvent.Resize:
            self.position_toast()
        return super().eventFilter(watched, event)


class BasePage(QWidget):
    """Shared page header and content layout inside the main window's scroll area."""

    def __init__(self, context, module_id: str):
        super().__init__()
        self.context = context
        self.module_id = module_id
        self.toast = None
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(30, 26, 30, 26)
        self.content.setSpacing(16)

        header = QVBoxLayout()
        header.setSpacing(5)
        self.title_row = QHBoxLayout()
        self.title_label = label("PageTitle")
        self.title_row.addWidget(self.title_label)
        self.title_row.addStretch()
        header.addLayout(self.title_row)
        self.subtitle_label = label("PageSubtitle", wrap=True)
        header.addWidget(self.subtitle_label)
        self.content.addLayout(header)
        self.content.addSpacing(2)
        self.refresh_header()
        context.state_changed.connect(self.refresh_header)

    def refresh_header(self) -> None:
        self.title_label.setText(t(f"{self.module_id}.page_title"))
        self.subtitle_label.setText(t(f"{self.module_id}.page_subtitle"))

    def show_toast(self, message: str, duration_ms: int = 2200) -> None:
        if self.toast is None:
            self.toast = ToastLabel(self.parentWidget() or self)
        self.toast.show_message(message, duration_ms)

    def repolish(self, *widgets) -> None:
        for widget in widgets:
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            widget.update()
