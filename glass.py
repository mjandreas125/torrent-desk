from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QFont, QIcon, QImage, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


ASSETS = Path(__file__).resolve().parent / "assets"
NAME = "Torrent Desk"

STYLE = """
QWidget { color: #f0f7f2; }
QWidget#filePicker { background: rgba(15,31,23,105); }
QLabel#title { font-size: 19px; font-weight: 700; }
QLabel#muted { color: #c4d6ca; }
QLabel#emptyTitle { font-size: 27px; font-weight: 650; }
QLabel#feedback { color: #ffc9b8; }
QLabel#setupTitle { font-size: 26px; font-weight: 700; }
QPushButton, QLineEdit, QSpinBox {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba(230,255,242,35),stop:1 rgba(120,169,143,18));
    border: 1px solid rgba(220,245,230,54);
    border-radius: 12px;
    padding: 8px 13px;
}
QPushButton:hover { background: rgba(215,255,231,53); border-color: rgba(225,252,238,120); }
QPushButton:focus, QLineEdit:focus, QSpinBox:focus { border-color: #b6e4cb; }
QPushButton:disabled { color: #a6b8ad; background: rgba(185,221,202,9); border-color: rgba(225,247,233,22); }
QToolButton { background: rgba(226,255,235,16); border: 1px solid rgba(226,255,235,38); border-radius: 6px; padding: 3px; }
QToolButton:hover, QToolButton:checked { background: rgba(176,228,196,65); border-color: rgba(223,254,233,104); }
QPushButton[primary="true"] {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #d9f3e5,stop:1 #92c3aa);
    border-color: #e0f9eb; color: #10251c; font-weight: 700;
}
QPushButton[primary="true"]:hover { background: #e1fbec; }
QPushButton#chrome { background: transparent; border: 1px solid transparent; padding: 0; font-size: 15px; }
QPushButton#chrome:hover { background: rgba(238,255,247,37); border-color: rgba(225,247,233,45); }
QPushButton#chrome:focus { border-color: #b6e4cb; }
QPushButton#closeButton { background: transparent; border: 1px solid transparent; padding: 0; font-size: 17px; }
QPushButton#closeButton:hover { background: rgba(178,88,84,135); border-color: rgba(255,200,190,75); }
QPushButton#closeButton:focus { border-color: #f0c3b4; }
QLineEdit, QSpinBox, QComboBox {
    background: rgba(5,16,12,164); selection-background-color: #476a55;
    border: 1px solid rgba(214,248,225,65); border-radius: 10px;
}
QTableView, QTreeView, QListView {
    background: transparent; alternate-background-color: rgba(212,237,221,12); border: 0;
    selection-background-color: rgba(124,193,154,88); selection-color: #fff;
}
QTableView::item { padding: 0 8px; border-bottom: 1px solid rgba(212,237,221,26); }
QHeaderView { background: transparent; }
QHeaderView::section {
    padding: 10px 6px; color: #ddebe2; background: rgba(188,220,201,22);
    border: 0; border-bottom: 1px solid rgba(212,244,225,55);
}
QScrollBar:vertical { width: 10px; }
QScrollBar:horizontal { height: 10px; }
QScrollBar:vertical, QScrollBar:horizontal { background: rgba(8,21,15,145); border: 0; border-radius: 5px; }
QScrollBar::handle { background: #698a78; border: 2px solid rgba(12,26,19,130); border-radius: 5px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:hover { background: #a6c9b4; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page, QTableCornerButton::section { background: transparent; }
QProgressBar { background: rgba(10,25,18,174); border: 0; border-radius: 4px; }
QProgressBar::chunk { background: #b3e4c9; border-radius: 4px; }
QToolTip, QMenu { color: #ecf8ee; border: 1px solid #647b6c; padding: 5px; background: #24352e; }
QMenu::item { padding: 6px 21px; border-radius: 5px; }
QMenu::item:selected { background: #426251; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #9db8a8; border-radius: 4px; background: #1b3127; }
QCheckBox::indicator:checked { background: #b0dec2; border: 3px solid #3c634f; }
QCheckBox:focus { outline: 1px solid #b6e4cb; }
"""


def label(text, style=""):
    widget = QLabel(text)
    widget.setObjectName(style)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def button(text, action, primary=False):
    widget = QPushButton(text)
    widget.setProperty("primary", primary)
    widget.clicked.connect(action)
    return widget


def chrome_icon(symbol):
    pixmap = QPixmap(32, 32)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#e4f4eb"), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    if symbol == "minimize":
        painter.drawLine(QPointF(3, 8), QPointF(13, 8))
    elif symbol == "maximize":
        painter.drawRoundedRect(QRectF(3.5, 3.5, 9, 9), 1.2, 1.2)
    elif symbol == "restore":
        path = QPainterPath(QPointF(6.5, 3))
        path.lineTo(13, 3)
        path.lineTo(13, 9.5)
        painter.drawPath(path)
        painter.drawRoundedRect(QRectF(3, 6, 7, 7), 1.0, 1.0)
    else:
        painter.drawLine(QPointF(4, 4), QPointF(12, 12))
        painter.drawLine(QPointF(12, 4), QPointF(4, 12))
    painter.end()
    return QIcon(pixmap)


def chrome_button(symbol, tip, action):
    widget = button("", action)
    widget.setObjectName("closeButton" if symbol == "close" else "chrome")
    widget.setFixedSize(34, 30)
    widget.setIconSize(QSize(16, 16))
    widget.setIcon(chrome_icon(symbol))
    widget.setToolTip(tip)
    widget.setAccessibleName(tip)
    return widget


class Canvas(QWidget):
    def __init__(self, *, resizable=False, radius=18):
        super().__init__()
        self.source = QImage(str(ASSETS / "ferns.jpg"))
        self.radius = radius
        self.resizable = resizable
        self.setMouseTracking(resizable)
        self.frame_size = None

    def build_backdrop(self):
        self.frame_size = self.size()
        self.backdrop = QPixmap(self.size())
        self.backdrop.fill(QColor("#10251b"))
        if self.source.isNull():
            self.blurred = self.backdrop
            return
        photo = self.source.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        frame = photo.copy((photo.width() - self.width()) // 2, (photo.height() - self.height()) // 2, self.width(), self.height())
        self.backdrop = QPixmap.fromImage(frame)
        small = frame.scaled(max(1, self.width() // 11), max(1, self.height() // 11), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.blurred = QPixmap.fromImage(small.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def paintEvent(self, _):
        if self.size() != self.frame_size:
            self.build_backdrop()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        radius = 0 if self.window().isMaximized() else self.radius
        path.addRoundedRect(rect, radius, radius)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, self.backdrop)
        shade = QLinearGradient(rect.topLeft(), rect.bottomRight())
        shade.setColorAt(0, QColor(5, 16, 13, 118))
        shade.setColorAt(0.65, QColor(7, 17, 15, 20))
        shade.setColorAt(1, QColor(11, 24, 19, 78))
        painter.fillPath(path, shade)
        painter.setClipping(False)
        painter.setPen(QPen(QColor(220, 247, 231, 82), 1))
        painter.drawPath(path)

    def resize_edges(self, position):
        edges = Qt.Edge(0)
        if not self.resizable or self.window().isMaximized():
            return edges
        if position.x() < 7:
            edges |= Qt.Edge.LeftEdge
        elif position.x() >= self.width() - 7:
            edges |= Qt.Edge.RightEdge
        if position.y() < 7:
            edges |= Qt.Edge.TopEdge
        elif position.y() >= self.height() - 7:
            edges |= Qt.Edge.BottomEdge
        return edges

    def mousePressEvent(self, event):
        edges = self.resize_edges(event.position())
        if edges and event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemResize(edges)

    def mouseMoveEvent(self, event):
        edges = self.resize_edges(event.position())
        horizontal = bool(edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge))
        vertical = bool(edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge))
        if horizontal and vertical:
            forward = edges in (Qt.Edge.LeftEdge | Qt.Edge.TopEdge, Qt.Edge.RightEdge | Qt.Edge.BottomEdge)
            self.setCursor(Qt.CursorShape.SizeFDiagCursor if forward else Qt.CursorShape.SizeBDiagCursor)
        elif horizontal or vertical:
            self.setCursor(Qt.CursorShape.SizeHorCursor if horizontal else Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()


class Glass(QFrame):
    def __init__(self, canvas, radius=21, tint=142, texture=0):
        super().__init__()
        self.canvas = canvas
        self.radius = radius
        self.tint = tint
        self.texture = texture

    def paintEvent(self, _):
        canvas = self.canvas
        if canvas.frame_size != canvas.size():
            canvas.build_backdrop()
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)
        painter.setClipPath(path)
        origin = self.mapTo(canvas, self.rect().topLeft())
        sample = rect.translated(origin.x(), origin.y())
        painter.drawPixmap(rect, canvas.blurred, sample)
        if self.texture:
            painter.setOpacity(self.texture)
            painter.drawPixmap(rect, canvas.backdrop, sample)
            painter.setOpacity(1)
        inner = QPainterPath()
        inner.addRoundedRect(rect.adjusted(6, 6, -6, -6), max(3, self.radius - 6), max(3, self.radius - 6))
        painter.save()
        painter.setClipPath(path.subtracted(inner), Qt.ClipOperation.IntersectClip)
        painter.setOpacity(0.55)
        painter.drawPixmap(rect, canvas.backdrop, sample.adjusted(4, 3, -4, -3))
        painter.restore()
        coat = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        coat.setColorAt(0, QColor(33, 56, 46, self.tint))
        coat.setColorAt(1, QColor(6, 23, 16, min(255, self.tint + 14)))
        painter.fillPath(path, coat)
        sheen = QRadialGradient(rect.topLeft() + QPointF(rect.width() * 0.16, -24), max(120, rect.width() * 0.69))
        sheen.setColorAt(0, QColor(236, 255, 243, 44))
        sheen.setColorAt(0.52, QColor(212, 247, 230, 15))
        sheen.setColorAt(1, QColor(200, 245, 220, 0))
        painter.fillPath(path, sheen)
        painter.setClipping(False)
        rim = QLinearGradient(rect.topLeft(), rect.bottomRight())
        rim.setColorAt(0, QColor(235, 255, 243, 155))
        rim.setColorAt(0.22, QColor(221, 251, 233, 64))
        rim.setColorAt(0.61, QColor(188, 228, 205, 31))
        rim.setColorAt(1, QColor(229, 255, 237, 96))
        painter.setPen(QPen(rim, 1.25))
        painter.drawPath(path)


class TitleStrip(Glass):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and hasattr(self.window(), "toggle_maximize"):
            self.window().toggle_maximize()


class GlassDialog(QDialog):
    def __init__(self, title, parent=None, minimum_width=490):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.setMinimumWidth(minimum_width)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.canvas = Canvas(radius=18)
        outer.addWidget(self.canvas)
        layout = QVBoxLayout(self.canvas)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        top = TitleStrip(self.canvas, radius=13, tint=172)
        header = QHBoxLayout(top)
        header.setContentsMargins(13, 4, 5, 4)
        title_widget = label(title, "title")
        title_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        header.addWidget(title_widget, 1)
        header.addWidget(chrome_button("close", "Close", self.reject))
        layout.addWidget(top)
        panel = Glass(self.canvas, radius=13, tint=209)
        self.body = QVBoxLayout(panel)
        self.body.setContentsMargins(17, 15, 17, 15)
        self.body.setSpacing(12)
        layout.addWidget(panel, 1)


def configure_application(app):
    app.setApplicationName(NAME)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setWindowIcon(QIcon(str(ASSETS / "app.ico")))
    app.setStyleSheet(STYLE)
