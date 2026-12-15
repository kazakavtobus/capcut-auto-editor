"""Fetch the pinned, OFL-licensed UI font at build time, never at runtime."""
from pathlib import Path
from urllib.request import urlopen, Request
import hashlib

BASE='https://raw.githubusercontent.com/google/fonts/fac60545cc0de9d4eff6eb5b1ab88bcdfc9ecc69/ofl/intertight/'
FILES={
 'InterTight.ttf':('InterTight%5Bwght%5D.ttf','7d64212163dc15e7f3de5487672668dbde589365'),
 'OFL-InterTight.txt':('OFL.txt','18d0da5dfcf4b1703293ed87f8e3efcf34aa643f'),
}
def valid(data,sha):
    return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sha
def main():
    directory=Path(__file__).resolve().parent/'assets'/'fonts';directory.mkdir(parents=True,exist_ok=True)
    for name,(remote,sha) in FILES.items():
        dest=directory/name
        if dest.exists() and valid(dest.read_bytes(),sha):continue
        with urlopen(Request(BASE+remote,headers={'User-Agent':'TikTok-Zavod-build'}),timeout=45) as response:
            data=response.read(5_000_000)
        if not valid(data,sha):raise RuntimeError('Unexpected font asset digest: '+name)
        dest.write_bytes(data)
    # Regenerate the icon consistently for window, taskbar, executable and installer.
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QImage,QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import Qt
    from PIL import Image
    q=QApplication.instance() or QApplication([])
    assets=directory.parent
    image=QImage(256,256,QImage.Format_ARGB32);image.fill(Qt.transparent)
    painter=QPainter(image);QSvgRenderer(str(assets/'factory-icon.svg')).render(painter);painter.end()
    if not image.save(str(assets/'app_icon.png')):raise RuntimeError('Icon rasterization failed')
    with Image.open(assets/'app_icon.png') as raster:
        raster.save(assets/'app_icon.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
    print('Pinned font, OFL license and app icon verified.')
if __name__=='__main__':main()
