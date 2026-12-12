from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget


class MuteOverlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        font = QFont("Segoe UI")
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        self.setFont(font)
        self.text = ""

    def display(self, screen, text, muted):
        if self.screen() != screen:
            self.setScreen(screen)
        if self.text != text:
            self.text = text
            self.muted = muted
            self.setFixedSize(self.fontMetrics().horizontalAdvance(text) + 52, 34)
            self.update()
        area = screen.availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.top() + 14)
        if not self.isVisible():
            self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(255, 255, 255, 38), 1))
        painter.setBrush(QColor(21, 25, 34, 238))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 16, 16)

        accent = {True: "#ff8992", False: "#63dfba", None: "#ffd181"}[self.muted]
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(accent), 1.65, Qt.SolidLine, Qt.RoundCap))
        painter.drawRoundedRect(QRectF(16, 9.5, 6, 10), 3, 3)
        painter.drawArc(QRectF(13, 10, 12, 12), 180 * 16, 180 * 16)
        painter.drawLine(19, 22, 19, 25)
        if self.muted:
            painter.drawLine(12, 10, 26, 24)
        painter.setPen(QColor("#f2f5fa"))
        painter.drawText(self.rect().adjusted(36, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text)
        painter.end()
