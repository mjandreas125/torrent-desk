import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen


def icon(size):
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 128, size / 128)
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(6, 6, 116, 116), 27, 27)
    painter.fillPath(tile, QColor("#16382d"))
    glyph = QPainterPath(QPointF(64, 30))
    glyph.lineTo(64, 76)
    glyph.moveTo(46, 60)
    glyph.lineTo(64, 78)
    glyph.lineTo(82, 60)
    glyph.moveTo(40, 94)
    glyph.lineTo(88, 94)
    painter.setPen(QPen(QColor("#c1f3d9"), 9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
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
