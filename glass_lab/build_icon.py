"""Build the portable Glass Lab icon from the same artwork used in the sidebar."""
from pathlib import Path
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt
from PIL import Image

def main():
    app=QGuiApplication([])
    art=Path(__file__).resolve().parent/'qml'/'art'
    renderer=QSvgRenderer(str(art/'factory.svg'))
    if not renderer.isValid():raise RuntimeError('Invalid factory.svg')
    canvas=QImage(256,256,QImage.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.transparent)
    painter=QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter)
    painter.end()
    png=art/'factory.png'
    if not canvas.save(str(png)):raise RuntimeError('Could not render brand')
    with Image.open(png) as image:
        image.convert('RGBA').save(art/'factory.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
    print('Factory logo and multi-size Windows icon built.')

if __name__=='__main__':main()
