import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient


def icon(size):
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 128, size / 128)
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(5, 5, 118, 118), 29, 29)
    glass = QLinearGradient(9, 0, 116, 117)
    glass.setColorAt(0, QColor("#a0ccb5"))
    glass.setColorAt(0.30, QColor("#537c6c"))
    glass.setColorAt(0.67, QColor("#274e46"))
    glass.setColorAt(1, QColor("#0c251f"))
    painter.fillPath(tile, glass)
    light = QRadialGradient(40, 4, 95)
    light.setColorAt(0, QColor(234, 255, 247, 158))
    light.setColorAt(0.47, QColor(193, 244, 215, 32))
    light.setColorAt(1, QColor(193, 244, 215, 0))
    painter.fillPath(tile, light)
    rim = QLinearGradient(7, 5, 122, 114)
    rim.setColorAt(0, QColor("#edfff4"))
    rim.setColorAt(0.53, QColor("#5f9080"))
    rim.setColorAt(1, QColor("#8ec5a6"))
    painter.setPen(QPen(rim, 2.8))
    painter.drawPath(tile)
    glyph = QPainterPath(QPointF(64, 31))
    glyph.lineTo(64, 75)
    glyph.moveTo(44, 58)
    glyph.lineTo(64, 78)
    glyph.lineTo(84, 58)
    glyph.moveTo(38, 94)
    glyph.lineTo(90, 94)
    painter.setPen(QPen(QColor(9, 30, 22, 111), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.drawPath(glyph.translated(0, 2))
    painter.setPen(QPen(QColor("#f2fff8"), 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.drawPath(glyph)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def main():
    assets = Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(exist_ok=True)
    sizes = (16, 24, 32, 48, 64, 128, 256)
    offset = 6 + 16 * len(sizes)
    directory = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    images = []
    for size in sizes:
        image = icon(size)
        directory.extend(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(image), offset))
        images.append(image)
        offset += len(image)
    (assets / "app.ico").write_bytes(directory + b"".join(images))


if __name__ == "__main__":
    main()
