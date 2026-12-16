"""Studio 8.1 desktop components. All workspaces live in one window."""
from pathlib import Path
import re, json, time
from PySide6.QtCore import Qt,QSize,QRect,QRectF,QByteArray,Signal,QThread,QTimer
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPen,QPixmap,QIcon,QPalette,QFont,QDesktopServices
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication,QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
    QListWidget,QListWidgetItem,QListView,QStyledItemDelegate,QStyle,QLineEdit,QComboBox,QFileDialog,
    QMessageBox,QInputDialog,QProgressBar,QMenu,QSizePolicy)
from PySide6.QtCore import QUrl
from studio_media import MediaLibrary,CATEGORIES,MIN_FOOTAGE_US
from studio_ui import theme_style,ImportWorker
from song_library import SongLibrary,song_hash
from glass_ui import AnimatedButton, GlassSurface, load_ui_font, FilterMenuButton, filter_chips
try:
    from PySide6.QtMultimedia import QMediaPlayer,QVideoSink
except ImportError:
    QMediaPlayer=QVideoSink=None

ICONS={
 'montage':'<rect x="3" y="5" width="18" height="15" rx="3"/><path d="m3 10 18 0M8 5l3 5m4-5 3 5"/>',
 'media':'<rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8" cy="8" r="1.5"/><path d="m3 17 5-5 4 4 4-6 5 6"/>',
 'songs':'<path d="M9 18V5l12-2v13M9 18a3 3 0 1 1-3-3h3m12 1a3 3 0 1 1-3-3h3"/>',
 'captions':'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 10h10M7 14h7"/>',
 'profiles':'<rect x="4" y="3" width="16" height="18" rx="3"/><circle cx="12" cy="9" r="3"/><path d="M7 17c0-4 10-4 10 0"/>',
 'projects':'<rect x="4" y="7" width="16" height="14" rx="2"/><path d="M8 7V3h8v4M8 12h8m-8 4h5"/>',
 'send':'<path d="m3 11 18-8-7 18-4-8zM10 13 21 3"/>',
 'tasks':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 'settings':'<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3"/><circle cx="15" cy="17" r="3"/>',
 'about':'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',
 'plus':'<path d="M12 5v14M5 12h14"/>',
 'chevron':'<path d="m6 9 6 6 6-6"/>',
 'more':'<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
 'search':'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
 'play':'<path d="m9 5 11 7-11 7z"/>',
 'sun':'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
 'check':'<path d="m5 12 4 4 10-10"/>',
 'folder':'<path d="M3 7h7l2 2h9v10H3z"/>',
 'logo':'<path d="M4 5h16l-7 7v7l-5-3v-4z" fill="none"/><path d="m4 5 8 7 8-7"/>'
}
def icon(name,color='#657185',size=20):
    markup=ICONS.get(name,ICONS['about'])
    raw=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{markup}</svg>'
    pix=QPixmap(size*2,size*2);pix.fill(Qt.transparent)
    painter=QPainter(pix);QSvgRenderer(QByteArray(raw.encode())).render(painter);painter.end()
    pix.setDevicePixelRatio(2);return QIcon(pix)

def apply_appearance(dark=False):
    app=QApplication.instance()
    app.setProperty('studioDark',bool(dark))
    family=load_ui_font()
    p=QPalette()
    bg='#17191e' if dark else '#f5f6f8'
    surface='#22252c' if dark else '#ffffff'
    text='#eef0f4' if dark else '#20242c'
    muted='#a5aab5' if dark else '#68717d'
    for role,value in ((QPalette.Window,bg),(QPalette.WindowText,text),(QPalette.Base,surface),
       (QPalette.AlternateBase,bg),(QPalette.Text,text),(QPalette.Button,surface),(QPalette.ButtonText,text),
       (QPalette.ToolTipBase,surface),(QPalette.ToolTipText,text),(QPalette.Highlight,'#3478f6'),
       (QPalette.HighlightedText,'#ffffff'),(QPalette.PlaceholderText,muted)):
        p.setColor(role,QColor(value))
    p.setColor(QPalette.Disabled,QPalette.Text,QColor(muted));p.setColor(QPalette.Disabled,QPalette.ButtonText,QColor(muted))
    app.setPalette(p)
    assets=(Path(__file__).resolve().parent/'assets').as_posix()
    # Explicit popup and input colors fix Fusion/native black-on-black controls.
    app.setStyleSheet(theme_style(dark).replace("'Inter Tight','Segoe UI'",'"'+family+'"')+f"""
      QMainWindow,QWidget#desktop {{background:{bg};}}
      QFrame#sidebar {{background:{surface};border:none;border-right:1px solid {'#343841' if dark else '#e4e7ed'};border-radius:0;}}
      QFrame#topbar {{background:{surface};border-bottom:1px solid {'#343841' if dark else '#e4e7ed'};}}
      QLabel#heading {{font-size:30px;font-weight:700;}}
      QLabel#eyebrow {{font-size:12px;color:{muted};font-weight:600;}}
      QLabel#metric {{font-size:29px;font-weight:700;color:{text};}}
      QLabel#countValue {{font-size:20px;font-weight:700;color:{text};background:{surface};border:1px solid {'#414650' if dark else '#dce0e6'};border-radius:10px;padding:0;}}
      QPushButton#countStep {{font-size:19px;font-weight:600;padding:0;min-width:36px;min-height:36px;}}
      QPushButton#countStep:disabled {{color:{muted};background:{bg};}}
      QLineEdit,QAbstractSpinBox QLineEdit {{color:{text};selection-color:#ffffff;}}
      QAbstractSpinBox {{padding:5px 23px 5px 8px;}}
      QPushButton#nav {{text-align:left;padding:9px 14px;min-height:20px;border-radius:10px;}}
      QPushButton#primary {{min-height:23px;}}
      QComboBox,QSpinBox,QDoubleSpinBox,QLineEdit {{color:{text};background:{surface};min-height:23px;}}
      QComboBox::drop-down {{subcontrol-origin:padding;subcontrol-position:top right;width:26px;border:none;}}
      QComboBox::down-arrow {{image:url("{assets}/chevron-down.svg");width:14px;height:14px;}}
      QDoubleSpinBox::up-arrow {{image:url("{assets}/chevron-up.svg");width:11px;height:11px;}}
      QDoubleSpinBox::down-arrow {{image:url("{assets}/chevron-down.svg");width:11px;height:11px;}}
      QComboBox QAbstractItemView,QMenu,QListView {{color:{text};background:{surface};selection-background-color:#3478f6;selection-color:white;}}
      QComboBox QAbstractItemView::item {{min-height:28px;padding:6px;}}
      QSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::up-button,QDoubleSpinBox::down-button {{background:{surface};width:20px;}}
      QCheckBox {{spacing:9px;color:{text};}}
      QCheckBox::indicator {{width:17px;height:17px;border:1px solid #8b96a6;border-radius:5px;background:{surface};}}
      QCheckBox::indicator:checked {{background:#3478f6;border-color:#3478f6;image:url("{assets}/check.svg");}}
      QToolTip {{background:{surface};color:{text};border:1px solid {muted};}}
      QListWidget#assets {{background:transparent;border:none;outline:none;padding:2px;}}
      QListWidget#assets::item {{border:none;}}
      QProgressBar {{min-height:7px;max-height:7px;text-align:center;}}
      QFrame#panel {{background:{surface};border:1px solid {'#343841' if dark else '#e4e7ed'};border-radius:15px;}}
      QFrame#panel[selected="true"] {{border:2px solid #3478f6;}}
      QScrollArea {{background:transparent;border:none;}}
    """+"\n      QLabel#hero {font-size:40px;font-weight:700;}\n      QLabel#sectionHeading {font-size:22px;font-weight:600;}\n      QLabel#tinyMetric {font-size:15px;font-weight:600;}\n      QPushButton#metricButton {background:transparent;border:none;border-radius:8px;padding:4px 6px;font-size:14px;font-weight:600;min-height:22px;}\n      QLabel#accountAvatar {font-size:17px;font-weight:650;background:#e9e3ef;border-radius:12px;color:#74568a;}\n      QFrame#glassPanel,QFrame#songStrip,QFrame#actionStrip,QFrame#metricStrip,QFrame#recentCard,QFrame#accountTile {background:#ffffff;border:1px solid #e6e2eb;border-radius:16px;}\n      QPushButton#quiet {background:transparent;border:none;text-align:left;padding:8px 10px;color:#756582;}\n      QPushButton#songPlay {border:none;background:#e7dcee;color:#70449d;font-size:20px;border-radius:24px;padding:0;}\n      QPushButton#songPlay:disabled {color:#b4adbc;}\n      QFrame#accountTile {border-radius:13px;}\n      QFrame#accountTile[active=\"true\"] {border-color:#a786c0;}\n      QWidget#page {background:transparent;}\n"+("\n      QMainWindow,QWidget#desktop {background:transparent;}\n      QFrame#sidebar {background:rgba(13,12,17,210);border-right:1px solid rgba(255,255,255,18);}\n      QFrame#topbar {background:transparent;border:none;}\n      QFrame#windowShell,QDialog {background:#17141e;}\n      QLabel#hero {color:#faf7ff;}\n      QLabel#muted,QLabel#micro {color:#b2a9bf;}\n      QLabel#accountAvatar {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #5e516a,stop:1 #352e40);color:#f2e5ff;}\n      QFrame#panel,QFrame#card,QFrame#cardGlow,QFrame#smallCard,QFrame#glassPanel,QFrame#songStrip,QFrame#actionStrip,QFrame#metricStrip,QFrame#recentCard {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(83,77,91,139),stop:0.40 rgba(47,44,55,120),stop:1 rgba(34,30,43,142));border:1px solid rgba(255,255,255,24);border-radius:17px;}\n      QFrame#accountTile {background:rgba(255,255,255,12);border:1px solid rgba(255,255,255,20);border-radius:13px;}\n      QFrame#accountTile[active=\"true\"] {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 rgba(110,72,148,80),stop:1 rgba(67,48,88,100));border:1px solid #ad79cc;}\n      QFrame#metricStrip {background:rgba(255,255,255,7);border-color:rgba(255,255,255,14);}\n      QPushButton#nav {font-size:14px;color:#b9b1c6;background:transparent;border:1px solid transparent;}\n      QPushButton#nav:hover {background:transparent;}\n      QPushButton#nav:checked {color:#fff;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #33303b,stop:.76 #322838,stop:1 #762b80);border:1px solid rgba(210,160,245,65);border-right:3px solid #d150e8;border-radius:12px;}\n      QPushButton#primary {color:#fff;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #9e6dbe,stop:.45 #8651ac,stop:1 #63328a);border:1px solid #ac76cd;border-radius:14px;font-weight:650;font-size:15px;}\n      QPushButton#primary:focus {border:1px solid #d5aceb;}\n      QPushButton#primary:hover {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #b879d8,stop:1 #75439e);}\n      QPushButton#primary:disabled {background:#38303f;color:#82768e;border-color:#49404f;}\n      QPushButton#primary[working=\"true\"] {background:#67428b;color:#fff;border:1px solid #b88ada;}\n      QPushButton#secondary,QPushButton#countStep {background:rgba(255,255,255,12);border:1px solid rgba(255,255,255,23);border-radius:11px;color:#efeaf5;}\n      QPushButton#secondary:disabled,QPushButton#countStep:disabled {color:#81778b;background:rgba(255,255,255,5);}\n      QPushButton#quiet {color:#c4b8d2;}\n      QPushButton#songPlay {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #67546f,stop:1 #403749);color:white;}\n      QPushButton#songPlay:disabled {color:#887b92;background:#322c39;}\n      QLabel#countValue {background:transparent;border:none;color:#eef0f4;}\n      QLineEdit,QComboBox,QDoubleSpinBox,QSpinBox,QTextEdit {background:#26222e;border:1px solid #43394e;border-radius:10px;color:#f1edf5;selection-background-color:#704b91;}\n      QLineEdit:focus,QComboBox:focus,QDoubleSpinBox:focus {border:1px solid #a477c9;}\n      QComboBox QAbstractItemView,QMenu,QListView {background:#25212d;color:#f0ebf5;selection-background-color:#694588;selection-color:white;}\n      QMenu {border:1px solid #4b3b58;border-radius:10px;padding:5px;}\n      QMenu::item {padding:8px 16px;border-radius:6px;}\n      QMenu::item:selected {background:#523965;}\n      QCheckBox::indicator:checked {background:#9e60c5;border-color:#b17ad1;}\n      QProgressBar {background:#322b40;} QProgressBar::chunk {background:#b179d1;}\n      QTableWidget {background:#211d2a;alternate-background-color:#272231;gridline-color:#382e44;selection-background-color:#523a6a;border:1px solid #3f354b;}\n      QHeaderView::section {background:#2c2637;color:#c5b9d1;border:none;}\n      QScrollBar::handle:vertical {background:#4b3b5c;border-radius:4px;}\n" if dark else "")+"\nQFrame#windowChrome {background:transparent;border:none;}\nQPushButton#windowControl,QPushButton#windowClose {font-size:19px;background:transparent;border:none;border-radius:8px;padding:0;min-height:0;}\nQPushButton#windowClose:hover {background:#d54a64;color:white;}\nQFrame#sidebar {border-radius:24px;border:1px solid #d5cedf;}\nQFrame#songRow,QFrame#projectRow,QFrame#exportRow {border:1px solid #e6e2eb;border-radius:13px;background:#fff;}\nQListWidget#songList {background:transparent;border:0;outline:0;padding:0;}\nQListWidget#songList::item,QListWidget#songList::item:selected,QListWidget#songList::item:hover {background:transparent;border:0;}\nQFrame#songRow[selected=\"true\"] {border:1px solid #ab83e5;background:#f0e8ff;}\nQScrollArea#workspaceScroll,QWidget#workspaceViewport,QWidget#embeddedPage {background:transparent;border:0;}\nQFrame#editorShell {background:transparent;border:0;}\nQTableWidget#phrases {border:0;border-radius:12px;gridline-color:transparent;}\nQHeaderView::section {padding:8px;border:0;}\nQTableWidget#phrases::item {padding:8px;}\nQPushButton#iconAction {border-radius:12px;padding:0;min-height:0;}\nQLabel#verifiedBadge {color:#208664;font-weight:600;}\n"+("\nQFrame#sidebar {background:transparent;border:none;}\nQFrame#panel,QFrame#card,QFrame#cardGlow,QFrame#smallCard,QFrame#glassPanel,QFrame#songStrip,QFrame#actionStrip,QFrame#metricStrip,QFrame#recentCard,QFrame#accountTile,QFrame#songRow,QFrame#projectRow,QFrame#exportRow {background:rgba(32,19,59,48);border:1px solid rgba(186,145,255,35);}\nQFrame#songRow[selected=\"true\"],QFrame#accountTile[active=\"true\"] {background:rgba(120,74,207,65);border:1px solid #b68afa;}\nQPushButton#nav:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 rgba(123,83,204,120),stop:.8 rgba(95,55,157,120),stop:1 rgba(196,81,236,155));border:1px solid rgba(202,167,255,100);border-radius:13px;}\nQPushButton#primary,QPushButton#iconAction,QPushButton#songPlay {color:white;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #b88af2,stop:.4 #8752d7,stop:1 #6431a5);border:1px solid #ba95f0;border-radius:14px;}\nQPushButton#songPlay {border-radius:24px;font-size:22px;}\nQPushButton#songPlay:disabled,QPushButton#primary:disabled {background:rgba(65,44,93,110);border-color:#5b407e;color:#9884b5;}\nQPushButton#secondary,QPushButton#countStep {background:rgba(100,64,158,35);border:1px solid rgba(187,154,255,55);color:#eae0ff;}\nQLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QTextEdit {background:rgba(30,18,55,135);border:1px solid rgba(174,142,245,48);}\nQTableWidget#phrases {background:rgba(20,12,37,115);alternate-background-color:rgba(108,69,166,22);selection-background-color:#523584;}\nQHeaderView::section {background:#241738;color:#bfaddd;}\nQLabel#verifiedBadge,QLabel#successBadge {color:#91e7ca;background:transparent;border:0;}\nQScrollBar::handle:vertical {background:#68479a;}\n" if dark else "")+"\nQDialog#embeddedPage,QWidget#embeddedPage,QFrame#editorShell,QFrame#windowShell[embedded=\"true\"],QStackedWidget#workspaceStack {background:transparent;border:0;}\nQScrollArea#workspaceScroll,QWidget#workspaceViewport {background:transparent;border:0;}\nQTableWidget#phrases,QTableWidget#phrases::item,QTableWidget#phrases::item:selected {background:transparent;border:0;outline:0;}\nQTableWidget#phrases QHeaderView::section {background:transparent;border:0;font-weight:500;}\nQPushButton#filterChip {padding:8px 12px;border-radius:10px;background:transparent;border:1px solid rgba(140,126,160,50);font-size:13px;font-weight:500;}\nQPushButton#filterChip:checked,QPushButton#filterChip[filtered=\"true\"] {background:rgba(150,120,204,42);border:1px solid #a48ac9;}\nQPushButton#nav:hover,QPushButton#secondary:hover,QPushButton#quiet:hover {background:transparent;}\nQPushButton#recentTitle {font-size:15px;font-weight:600;text-align:left;background:transparent;border:0;padding:5px 2px;}\nQLabel#accountTag {font-size:13px;font-weight:600;color:#8671ac;}\nQScrollBar:vertical {width:6px;}\nQScrollBar:horizontal {height:6px;background:transparent;}\nQScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;}\nQScrollBar::handle:horizontal {background:#817692;border-radius:3px;}\n"+("\nQFrame#panel,QFrame#card,QFrame#cardGlow,QFrame#smallCard,QFrame#glassPanel,QFrame#songStrip,QFrame#actionStrip,QFrame#metricStrip,QFrame#recentCard,QFrame#accountTile,QFrame#songRow,QFrame#projectRow,QFrame#exportRow {background:rgba(35,34,43,30);border:1px solid rgba(218,209,240,28);}\nQPushButton#nav:checked {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 rgba(150,137,190,55),stop:1 rgba(155,102,197,95));border:1px solid rgba(223,193,245,75);}\nQPushButton#primary,QPushButton#iconAction,QPushButton#songPlay {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #b8a0e6,stop:.40 #9575cc,stop:1 #684a9c);border:1px solid #c1a8e7;color:#fff;}\nQPushButton#primary:disabled,QPushButton#songPlay:disabled {background:#37313f;color:#9e94ad;border-color:#51485e;}\nQPushButton#secondary,QPushButton#countStep {background:rgba(145,134,170,22);border:1px solid rgba(211,194,238,37);}\nQPushButton#secondary:hover,QPushButton#countStep:hover {background:rgba(145,134,170,22);}\nQLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QTextEdit {background:rgba(20,21,28,95);border:1px solid rgba(199,185,222,39);}\nQTableWidget#phrases QHeaderView::section {background:transparent;color:#b8afc8;}\nQLabel#accountTag {color:#c5afea;}\nQScrollBar::handle:vertical {background:#6b607f;}\n" if dark else ""))

def label(text='',kind=None):
    x=QLabel(text)
    if kind:x.setObjectName(kind)
    return x
def button(text,fn,primary=False,glyph=None):
    b=AnimatedButton(text);b.setObjectName('primary' if primary else 'secondary')
    if glyph:b.setIcon(icon(glyph,'#ffffff' if primary else '#a995cd'))
    b.setCursor(Qt.PointingHandCursor);b.clicked.connect(fn);return b
def panel():
    w=GlassSurface();w.setObjectName('panel');return w

class Ring(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.value=None;self.setFixedSize(44,44)
    def set_value(self,value):
        self.value=value;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        r=QRectF(4,4,self.width()-8,self.height()-8)
        p.setPen(QPen(QColor('#a0a9b7'),3));p.drawEllipse(r)
        if self.value is not None:
            pen=QPen(QColor('#3478f6'),3);pen.setCapStyle(Qt.RoundCap);p.setPen(pen)
            p.drawArc(r,90*16,-round(360*16*self.value/100))
        p.setPen(self.palette().color(QPalette.WindowText));f=p.font();f.setPixelSize(10);p.setFont(f)
        p.drawText(self.rect(),Qt.AlignCenter,'…' if self.value is None else str(self.value)+'%')

def dark_theme():
    return bool(QApplication.instance().property('studioDark'))

def asset_colors(dark=None,selected=False):
    dark=dark_theme() if dark is None else dark
    return dict(surface=('#39245d' if dark else '#edf4ff') if selected else ('#211536' if dark else '#ffffff'),
                border='#bd83dc' if selected and dark else '#3478f6' if selected else ('#543575' if dark else '#dfe4eb'),
                text='#f0f2f6' if dark else '#20242c',
                muted='#b4bdca' if dark else '#5e697a',
                placeholder='#30343c' if dark else '#e8ebf0')

class ProjectCount(QWidget):
    """Non-editable number with explicit paint-independent label, no spinbox clipping."""
    valueChanged=Signal(int)
    def __init__(self,value=0,parent=None):
        super().__init__(parent);self._value=-1
        l=QHBoxLayout(self);l.setContentsMargins(0,0,0,0);l.setSpacing(6)
        self.minus=AnimatedButton('−');self.plus=AnimatedButton('+')
        for b in (self.minus,self.plus):
            b.setObjectName('countStep');b.setFixedSize(38,38);b.setCursor(Qt.PointingHandCursor)
        self.number=QLabel();self.number.setObjectName('countValue');self.number.setAlignment(Qt.AlignCenter)
        self.number.setFixedSize(54,38);self.number.setAccessibleName('Количество роликов')
        self.minus.setAccessibleName('Уменьшить количество роликов');self.plus.setAccessibleName('Увеличить количество роликов')
        l.addWidget(self.minus);l.addWidget(self.number);l.addWidget(self.plus)
        self.minus.clicked.connect(lambda:self.setValue(self._value-1))
        self.plus.clicked.connect(lambda:self.setValue(self._value+1))
        self.setValue(value)
    def value(self):return self._value
    def setValue(self,value):
        value=max(0,min(20,int(value)))
        if value==self._value:return
        self._value=value;self.number.setText(str(value))
        self.minus.setEnabled(value>0);self.plus.setEnabled(value<20)
        self.valueChanged.emit(value)

class AssetDelegate(QStyledItemDelegate):
    def __init__(self,parent=None):
        super().__init__(parent);self.cache={}
    def sizeHint(self,option,index):
        grid=self.parent()
        return grid.gridSize() if grid is not None else QSize(178,353)
    def paint(self,p,option,index):
        r=option.rect.adjusted(5,5,-5,-5);data=index.data(Qt.UserRole) or {}
        selected=bool(option.state&QStyle.State_Selected)
        c=asset_colors(selected=selected)
        p.save();p.setRenderHint(QPainter.Antialiasing)
        path=QPainterPath();path.addRoundedRect(QRectF(r),14,14)
        p.fillPath(path,QColor(c['surface']))
        p.setPen(QPen(QColor(c['border']),2 if selected else 1));p.drawPath(path)
        # Large cinematic crop; the underlying vertical footage is never modified.
        width=r.width()-16;height=max(60,r.height()-48)
        img=QRect(r.x()+8,r.y()+8,width,height)
        pp=QPainterPath();pp.addRoundedRect(QRectF(img),9,9)
        p.save();p.setClipPath(pp);p.fillRect(img,QColor(c['placeholder']))
        key=data.get('preview','')
        if key not in self.cache:
            self.cache[key]=QPixmap(key)
            if len(self.cache)>250:self.cache.pop(next(iter(self.cache)))
        grid=self.parent()
        px=grid.hover_frame if grid is not None and grid.hover_path==data.get('path') and not grid.hover_frame.isNull() else self.cache[key]
        if not px.isNull():
            scaled=px.scaled(img.size(),Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
            p.drawPixmap(img.x()+(img.width()-scaled.width())//2,img.y()+(img.height()-scaled.height())//2,scaled)
        else:
            p.setPen(QColor(c['muted']));p.drawText(img,Qt.AlignCenter,'Нет превью')
        p.restore()
        font=QFont(option.font);font.setPixelSize(12);font.setBold(True);p.setFont(font)
        seconds=max(0,round(data.get('duration_us',0)/1000000));duration=f'{seconds//60:02d}:{seconds%60:02d}'
        badge=QRect(img.right()-49,img.bottom()-26,42,20);p.setPen(Qt.NoPen);p.setBrush(QColor(12,10,16,205));p.drawRoundedRect(badge,6,6);p.setPen(QColor('#ffffff'));p.drawText(badge,Qt.AlignCenter,duration)
        if option.state&QStyle.State_MouseOver or selected:
            if grid is None or grid.hover_path!=data.get('path') or grid.hover_frame.isNull():
                p.setBrush(QColor(20,16,28,185));p.setPen(Qt.NoPen);p.drawEllipse(img.center(),19,19)
                p.setBrush(QColor('#ffffff'));play=QPainterPath();center=img.center();play.moveTo(center.x()-4,center.y()-7);play.lineTo(center.x()+7,center.y());play.lineTo(center.x()-4,center.y()+7);play.closeSubpath();p.fillPath(play,QColor('#ffffff'))
            more=QRect(img.right()-31,img.top()+5,26,23);p.setBrush(QColor(20,16,28,185));p.setPen(Qt.NoPen);p.drawRoundedRect(more,8,8)
            p.setPen(Qt.NoPen);p.setBrush(QColor('#ffffff'))
            for dx in (-5,0,5):p.drawEllipse(QRectF(more.center().x()+dx-1.2,more.center().y()-1.2,2.4,2.4))
        # One clean title line; technical details live in the tooltip.
        footer=img.bottom()+8
        p.setPen(QColor(c['text']))
        font=QFont(option.font);font.setBold(False);font.setPixelSize(14);p.setFont(font)
        title=f"{Path(data.get('name','')).stem or 'Видео'} · {int(data.get('idx',0))+1:02d}"
        room=r.width()-20
        if not data.get('enabled'):
            room-=18;p.setPen(Qt.NoPen);p.setBrush(QColor('#bd8dce'));p.drawEllipse(r.right()-20,footer+8,7,7);p.setPen(QColor(c['text']))
        p.drawText(QRect(r.x()+10,footer,room,23),Qt.AlignVCenter,p.fontMetrics().elidedText(title,Qt.ElideRight,room))
        p.restore()

class AssetGrid(QListWidget):
    menuRequested=Signal(object)
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            pos=event.position().toPoint();item=self.itemAt(pos)
            if item is not None:
                r=self.visualItemRect(item)
                if pos.x()>=r.right()-50 and pos.y()<=r.top()+42:
                    self.setCurrentItem(item);self.menuRequested.emit(pos);event.accept();return
        super().mousePressEvent(event)
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setViewMode(QListView.IconMode);self.setResizeMode(QListView.Adjust);self.setMovement(QListView.Static)
        self.setWrapping(True);self.setUniformItemSizes(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setMouseTracking(True);self.viewport().setMouseTracking(True)
        self.setGridSize(QSize(218,183))
        self.hover_path='';self.hover_frame=QPixmap();self.hover_candidate='';self.hover_player=None;self.hover_sink=None;self.last_frame=0.
        self.hover_timer=QTimer(self);self.hover_timer.setSingleShot(True);self.hover_timer.setInterval(420);self.hover_timer.timeout.connect(self.begin_hover)
        self.verticalScrollBar().valueChanged.connect(lambda _:self.stop_hover())
    def resizeEvent(self,event):
        super().resizeEvent(event)
        available=max(155,self.viewport().width()-4)
        columns=max(1,available//218)
        width=max(150,available//columns)
        height=round((width-26)*9/16)+58
        self.setGridSize(QSize(width,height))
    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)
        if not QMediaPlayer or self.window().isMinimized() or QApplication.activePopupWidget() is not None:return
        pos=event.position().toPoint();item=self.itemAt(pos);path=''
        if item:
            rect=self.visualItemRect(item)
            if rect.adjusted(8,8,-8,-48).contains(pos):path=(item.data(Qt.UserRole) or {}).get('path','')
        if path!=self.hover_candidate:
            self.stop_hover();self.hover_candidate=path
            if path:self.hover_timer.start()
    def begin_hover(self):
        path=self.hover_candidate
        if not path or not Path(path).is_file() or not self.isVisible():return
        if self.hover_player is None:
            self.hover_player=QMediaPlayer(self);self.hover_sink=QVideoSink(self);self.hover_player.setVideoSink(self.hover_sink)
            self.hover_player.setLoops(QMediaPlayer.Infinite);self.hover_sink.videoFrameChanged.connect(self.receive_frame)
        self.hover_path=path;self.last_frame=0.
        self.hover_player.setSource(QUrl.fromLocalFile(path));self.hover_player.play()
    def receive_frame(self,frame):
        if not self.hover_path or not self.isVisible() or not frame.isValid():return
        now=time.monotonic()
        if now-self.last_frame<.075:return
        self.last_frame=now;image=frame.toImage()
        if not image.isNull():
            self.hover_frame=QPixmap.fromImage(image.scaled(400,400,Qt.KeepAspectRatio,Qt.SmoothTransformation));self.viewport().update()
    def stop_hover(self):
        self.hover_timer.stop();self.hover_candidate='';self.hover_path='';self.hover_frame=QPixmap()
        if self.hover_player is not None:
            self.hover_player.stop();self.hover_player.setSource(QUrl())
        self.viewport().update()
    def leaveEvent(self,event):self.stop_hover();super().leaveEvent(event)
    def hideEvent(self,event):self.stop_hover();super().hideEvent(event)

class MediaPage(QWidget):
    task=Signal(str,object)
    def __init__(self,root=None,parent=None):
        super().__init__(parent);self.lib=MediaLibrary(root or None);self.worker=None;self.rows=[]
        l=QVBoxLayout(self);l.setContentsMargins(38,32,38,28);l.setSpacing(17)
        h=QHBoxLayout();title=label('Твои материалы','hero');h.addWidget(title);h.addStretch()
        self.add=button('',self.pick,True,'plus');self.add.setObjectName('iconAction');self.add.setFixedSize(48,48);self.add.setToolTip('Добавить материалы');self.add.setAccessibleName('Добавить материалы');h.addWidget(self.add)
        self.folder=button('',self.import_menu,glyph='more');self.folder.setFixedWidth(40);self.folder.setToolTip('Импорт папки и категория');h.addWidget(self.folder);l.addLayout(h)
        self.summary=label('','muted');l.addWidget(self.summary)
        controls=QHBoxLayout();self.search=QLineEdit();self.search.setPlaceholderText('Поиск по названию');self.search.addAction(icon('search'),QLineEdit.LeadingPosition);self.search.setParent(self);self.search.hide()
        self.filter=QComboBox();self.filter.addItems(['Все категории',*CATEGORIES]);self.filter.setParent(self);self.filter.hide()
        self.category=QComboBox();self.category.addItems(list(CATEGORIES));self.category.setToolTip('Категория новых импортируемых материалов')
        self.category.setParent(self);self.category.hide();self.sort=QComboBox(self);self.sort.addItems(['По названию','По длительности','Последние использованные']);self.sort.hide()
        controls.addStretch();self.filters_button=button('Фильтры',self.media_filters,False,'settings');self.filters_button.setObjectName('filterChip');controls.addWidget(self.filters_button);controls.addWidget(FilterMenuButton(self.sort,'Сортировка'));l.addLayout(controls)
        self.grid=AssetGrid();self.grid.setObjectName('assets');self.grid.setItemDelegate(AssetDelegate(self.grid))
        self.grid.setSelectionMode(QListWidget.SingleSelection);self.grid.itemDoubleClicked.connect(lambda _:self.preview());self.grid.setContextMenuPolicy(Qt.CustomContextMenu);self.grid.customContextMenuRequested.connect(self.asset_menu);self.grid.menuRequested.connect(self.asset_menu);l.addWidget(self.grid,1)
        self.empty=label('Медиатека пуста. Добавь свои исходники, чтобы создать ЧБ-фрагменты от трёх до пяти секунд.','muted');self.empty.setWordWrap(True);l.addWidget(self.empty)
        self.asset_hint=label('Наведи для просмотра · Двойной клик — открыть','muted');l.addWidget(self.asset_hint)
        self.status=label('','muted');self.status.setWordWrap(True);self.status.hide();l.addWidget(self.status)
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.hide();l.addWidget(self.progress)
        self.search.textChanged.connect(self.refresh);self.filter.currentTextChanged.connect(self.refresh);self.sort.currentIndexChanged.connect(self.refresh);self.setAcceptDrops(True);self.refresh()
    def refresh(self,*args):
        allrows=self.lib.clips();q=self.search.text().casefold().strip();category=self.filter.currentText()
        self.rows=[r for r in allrows if (category=='Все категории' or r['category']==category) and q in r['name'].casefold()]
        if self.sort.currentIndex()==1:self.rows.sort(key=lambda r:r.get('duration_us',0),reverse=True)
        elif self.sort.currentIndex()==2:self.rows.sort(key=lambda r:r.get('last_use') or 0,reverse=True)
        usable=sum(bool(r["enabled"]) and r["duration_us"]>=MIN_FOOTAGE_US for r in allrows)
        short=sum(r["duration_us"]<MIN_FOOTAGE_US for r in allrows)
        active=int(bool(q))+int(self.filter.currentIndex()>0)
        self.filters_button.setText('Фильтры'+(' · '+str(active) if active else ''));self.filters_button.setProperty('filtered',bool(active));self.filters_button.style().unpolish(self.filters_button);self.filters_button.style().polish(self.filters_button)
        self.summary.setText(f'{len(self.rows)} из {len(allrows)} фрагментов' if active else f'{len(allrows)} фрагментов · {usable} доступны для монтажа');self.summary.setToolTip(f'{short} короче 3 сек. · {len(set(r["source"] for r in allrows))} исходников')
        self.grid.stop_hover();self.grid.clear()
        for r in self.rows:
            item=QListWidgetItem();item.setData(Qt.UserRole,r)
            state='В монтаже' if r.get('enabled') else 'Исключён из монтажа'
            item.setToolTip(f"{r['name']} · Фрагмент {r['idx']+1}\n{r['category']} · {state} · Использований: {r.get('uses',0)}")
            self.grid.addItem(item)
        self.empty.setVisible(not self.rows)
        self.empty.setText('Нет подходящих материалов.' if allrows else 'Медиатека пуста. Добавь свои исходники или перетащи их сюда.')
    def media_filters(self):
        from PySide6.QtGui import QCursor
        menu=QMenu(self);menu.addAction('Поиск по названию…',self.media_search)
        sub=menu.addMenu('Категории')
        for i in range(self.filter.count()):
            action=sub.addAction(self.filter.itemText(i));action.setCheckable(True);action.setChecked(i==self.filter.currentIndex());action.triggered.connect(lambda checked=False,index=i:self.filter.setCurrentIndex(index))
        menu.addAction('Сбросить фильтры',self.clear_media_filters);menu.exec(QCursor.pos())
    def media_search(self):
        value,ok=QInputDialog.getText(self,'Найти материал','Название:',text=self.search.text())
        if ok:self.search.setText(value)
    def clear_media_filters(self):
        self.search.clear();self.filter.setCurrentIndex(0);self.sort.setCurrentIndex(0)
    def import_menu(self):
        menu=QMenu(self);menu.addAction('Добавить папку',self.pick_folder);sub=menu.addMenu('Категория импорта')
        for i in range(self.category.count()):
            action=sub.addAction(self.category.itemText(i));action.setCheckable(True);action.setChecked(i==self.category.currentIndex());action.triggered.connect(lambda _=False,index=i:self.category.setCurrentIndex(index))
        menu.exec(self.folder.mapToGlobal(self.folder.rect().bottomLeft()))
    def asset_menu(self,pos):
        item=self.grid.itemAt(pos)
        if not item:return
        self.grid.stop_hover();self.grid.setCurrentItem(item);menu=QMenu(self)
        for title,fn in [('Предпросмотр',self.preview),('Переименовать исходник',self.rename),('Включить / исключить',self.toggle),('Удалить…',self.delete)]:menu.addAction(title,fn)
        menu.exec(self.grid.viewport().mapToGlobal(pos))
    def selected(self):
        item=self.grid.currentItem();return item.data(Qt.UserRole) if item else None
    def pick(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Добавить видео','','Видео (*.mp4 *.mov *.mkv *.avi *.webm)');self.start(paths)
    def pick_folder(self):
        p=QFileDialog.getExistingDirectory(self,'Папка видео')
        if p:self.start([str(f) for f in Path(p).iterdir() if f.suffix.lower() in ('.mp4','.mov','.mkv','.avi','.webm')])
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls():event.acceptProposedAction()
    def dropEvent(self,event):
        self.start([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in ('.mp4','.mov','.mkv','.avi','.webm')]);event.acceptProposedAction()
    def start(self,paths):
        if not paths or (self.worker and self.worker.isRunning()):return
        host=self.window()
        if hasattr(host,'busy') and host.busy():
            self.status.setText('Сначала заверши монтаж.');return
        self.grid.stop_hover();self.status.show();self.add.setEnabled(False);self.folder.setEnabled(False);self.progress.show();self.progress.setRange(0,0)
        self.worker=ImportWorker(self.lib,paths,self.category.currentText())
        self.worker.status.connect(self.on_status);self.worker.done.connect(self.done);self.worker.start()
        self.task.emit('Импорт медиатеки',None)
    def on_status(self,msg):
        self.status.setText(msg)
        m=re.match(r'Обработано файлов: (\d+)/(\d+)',msg)
        percent=round(int(m[1])*100/int(m[2])) if m else None
        if percent is not None:self.progress.setRange(0,100);self.progress.setValue(percent)
        self.task.emit(msg,percent)
    def done(self,n,errors):
        self.progress.setRange(0,100);self.progress.setValue(100 if not errors else 0)
        self.status.setText(f'Добавлено: {n} фрагментов'+(' · есть ошибки' if errors else ''))
        self.task.emit(self.status.text(),100 if not errors else 0)
        self.add.setEnabled(True);self.folder.setEnabled(True);self.refresh()
        if errors:QMessageBox.warning(self,'Импорт','\n'.join(errors)[:2000])
    def preview(self):
        r=self.selected()
        if r:self.grid.stop_hover();QDesktopServices.openUrl(QUrl.fromLocalFile(r['path']))
    def busy(self):
        host=self.window()
        return bool(self.worker and self.worker.isRunning()) or bool(hasattr(host,'busy') and host.busy())
    def rename(self):
        r=self.selected()
        if not r or self.busy():return
        name,ok=QInputDialog.getText(self,'Название исходника','Название:',text=Path(r['name']).stem)
        if ok:
            try:self.lib.rename_source(r['source'],name);self.refresh()
            except Exception as exc:QMessageBox.warning(self,'Название',str(exc))
    def toggle(self):
        r=self.selected()
        if r and not self.busy():self.lib.enabled(r['id'],not r['enabled']);self.refresh()
    def delete(self):
        r=self.selected()
        if not r or self.busy():return
        m=QMessageBox(self);m.setWindowTitle('Удалить материал?');m.setText('Материал будет исключён из базы и перемещён в папку trash. Существующие проекты не изменятся.')
        one=m.addButton('Только фрагмент',QMessageBox.DestructiveRole);whole=m.addButton('Весь исходник',QMessageBox.DestructiveRole);m.addButton('Отмена',QMessageBox.RejectRole);m.exec()
        if m.clickedButton() not in (one,whole):return
        try:self.lib.remove_media(r['id'],m.clickedButton()==whole);self.refresh()
        except Exception as exc:QMessageBox.warning(self,'Удаление',str(exc))

class SongsPage(QWidget):
    def __init__(self,host,root=None):
        super().__init__();self.host=host;self.lib=MediaLibrary(root or None);self.library=SongLibrary();self.entries=[]
        l=QVBoxLayout(self);l.setContentsMargins(30,26,30,26);l.setSpacing(14)
        h=QHBoxLayout();h.addWidget(label('Твоя музыка','hero'));h.addStretch();add=button('',lambda:host.open_manual(),True,'plus');add.setObjectName('iconAction');add.setFixedSize(48,48);add.setToolTip('Добавить песню');add.setAccessibleName('Добавить песню');h.addWidget(add);l.addLayout(h)
        self.summary=label('','muted');l.addWidget(self.summary)
        self.search=QLineEdit();self.search.setPlaceholderText('Найти песню');self.search.setClearButtonEnabled(True);self.search.addAction(icon('search'),QLineEdit.LeadingPosition)
        filters=QHBoxLayout();filters.addWidget(self.search,1);self.song_state=QComboBox(self);self.song_state.addItems(['Все','Проверено','Черновики','Без текста']);self.song_state.hide();filters.addWidget(FilterMenuButton(self.song_state,'Статус песни'))
        self.song_sort=QComboBox(self);self.song_sort.addItems(['Недавние','По названию','Больше проектов']);self.song_sort.hide();filters.addWidget(FilterMenuButton(self.song_sort,'Сортировка'));filters.addWidget(button('Сбросить',self.clear_song_filters));l.addLayout(filters)
        self.list=QListWidget();self.list.setMouseTracking(True);self.list.setObjectName('songList');self.list.viewport().setObjectName('workspaceViewport');self.list.setSpacing(6);l.addWidget(self.list,1)
        self.empty=label('Добавь песню или создай первый проект — текст появится здесь.','muted');self.empty.setWordWrap(True);l.addWidget(self.empty)
        h=QHBoxLayout();h.addStretch()
        more=button('',self.song_menu,glyph='more');more.setFixedWidth(42);more.setToolTip('Действия с песней');h.addWidget(more)
        h.addWidget(button('Редактировать текст',self.edit,False,'captions'));h.addWidget(button('Выбрать для монтажа',self.use,True))
        l.addLayout(h);self.search.textChanged.connect(self.refresh);self.list.itemDoubleClicked.connect(lambda _:self.use());self.list.itemSelectionChanged.connect(self.highlight)
        self.list.itemEntered.connect(self.song_hover);self.list.viewportEntered.connect(lambda:self.song_hover(None))
        self.list.setContextMenuPolicy(Qt.CustomContextMenu);self.list.customContextMenuRequested.connect(self.song_context);self.song_state.currentIndexChanged.connect(self.refresh);self.song_sort.currentIndexChanged.connect(self.refresh);self.refresh()
    def clear_song_filters(self):
        self.search.clear();self.song_state.setCurrentIndex(0);self.song_sort.setCurrentIndex(0)
    def song_context(self,pos):
        item=self.list.itemAt(pos)
        if item:self.list.setCurrentItem(item);self.song_menu()
    def song_menu(self):
        if not self.selected():return
        menu=QMenu(self);menu.addAction('Редактировать текст',self.edit);menu.addAction('Переименовать',self.rename);menu.addSeparator();menu.addAction('Удалить запись…',self.remove)
        from PySide6.QtGui import QCursor
        menu.exec(QCursor.pos())
    def refresh(self,*args):
        docs=[]
        for p in self.library.directory.glob('*.json'):
            try:docs.append((p,json.loads(p.read_text(encoding='utf-8'))))
            except (OSError,ValueError):continue
        counts={}
        for r in self.lib.projects():counts[r['song']]=counts.get(r['song'],0)+1
        order=self.song_sort.currentIndex()
        if order==1:docs.sort(key=lambda t:t[1].get('filename','').casefold())
        elif order==2:docs.sort(key=lambda t:counts.get(t[1].get('sha256'),0),reverse=True)
        else:docs.sort(key=lambda t:t[1].get('edited_utc',''),reverse=True)
        q=self.search.text().strip().casefold();state=self.song_state.currentIndex()
        def matches(doc):
            has_text=bool(doc.get('rows') or doc.get('captions'))
            return state==0 or (state==1 and doc.get('verified')) or (state==2 and has_text and not doc.get('verified')) or (state==3 and not has_text and not doc.get('verified'))
        self.entries=[(p,d) for p,d in docs if q in d.get('filename','').casefold() and matches(d)]
        self.summary.setText(f'{len(self.entries)} из {len(docs)} песен' if q or state else f'{len(docs)} песен · {sum(bool(d.get("verified")) for _,d in docs)} проверено')
        self.list.clear()
        for i,(p,d) in enumerate(self.entries):
            item=QListWidgetItem();item.setSizeHint(QSize(100,66));item.setData(Qt.UserRole,i)
            row=GlassSurface();row.setObjectName('songRow');h=QHBoxLayout(row);h.setContentsMargins(14,9,14,9);h.setSpacing(14)
            glyph=QLabel();glyph.setPixmap(icon('songs','#b79aef',28).pixmap(32,32));h.addWidget(glyph)
            box=QVBoxLayout();box.setSpacing(5);name=label(Path(d.get('filename','Песня')).stem,'cardHeading');box.addWidget(name)
            meta=QHBoxLayout();meta.setSpacing(6)
            for glyph_key,value,tip in [('captions',len(d.get('captions') or d.get('rows') or []),'Фраз'),('projects',counts.get(d.get('sha256'),0),'Проектов')]:
                symbol=QLabel();symbol.setPixmap(icon(glyph_key,'#ab91d5',15).pixmap(15,15));symbol.setToolTip(tip);meta.addWidget(symbol);num=label(str(value),'muted');num.setToolTip(tip);meta.addWidget(num);meta.addSpacing(8)
            meta.addStretch();box.addLayout(meta);h.addLayout(box,1)
            status=label('Проверено' if d.get('verified') else ('Черновик' if d.get('captions') or d.get('rows') else 'Без текста'),'verifiedBadge' if d.get('verified') else 'muted');
            if d.get('verified'):
                check=QLabel();check.setPixmap(icon('check','#79d9b8',17).pixmap(17,17));h.addWidget(check)
            h.addWidget(status)
            row.setAttribute(Qt.WA_TransparentForMouseEvents,True)
            self.list.addItem(item);self.list.setItemWidget(item,row)
        self.empty.setVisible(not self.entries)
    def song_hover(self,item):
        old=getattr(self,'hovered_song',None)
        if old is not None:
            try:old.hover_to(0)
            except RuntimeError:pass
        self.hovered_song=self.list.itemWidget(item) if item else None
        if self.hovered_song:self.hovered_song.hover_to(1)
    def highlight(self):
        for i in range(self.list.count()):
            item=self.list.item(i);w=self.list.itemWidget(item)
            if w:
                w.setProperty('selected',item.isSelected())
                w.style().unpolish(w);w.style().polish(w);w.update()
    def selected(self):
        i=self.list.currentRow();return self.entries[i] if 0<=i<len(self.entries) else None
    def audio(self,doc):
        key=doc.get('sha256','')
        if not re.fullmatch(r'[a-f0-9]{64}',key):return None
        saved=self.lib.find_song(key)
        if saved:return saved
        path,_=QFileDialog.getOpenFileName(self,'Выбери исходное аудио','','Аудио (*.mp3 *.wav *.m4a *.flac *.ogg)')
        if not path:return None
        if song_hash(Path(path))!=key:QMessageBox.warning(self,'Песня','Это другой аудиофайл.');return None
        return self.lib.store_song(Path(path))
    def use(self):
        if self.host.busy():return
        row=self.selected()
        if not row:return
        path=self.audio(row[1])
        if path:self.host.set_audio(str(path));self.host.change_page(0)
    def edit(self):
        row=self.selected()
        if row:
            path=self.audio(row[1])
            if path:self.host.open_manual(path)
    def rename(self):
        row=self.selected()
        if not row or self.host.busy():return
        p,d=row;name,ok=QInputDialog.getText(self,'Название песни','Название:',text=d.get('filename',''))
        if ok and name.strip():
            d['filename']=name.strip();tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p);self.refresh()
    def remove(self):
        row=self.selected()
        if row and not self.host.busy() and QMessageBox.question(self,'Удалить запись?','Удалить сохранённый текст и таймкоды? Аудио и проекты останутся.')==QMessageBox.Yes:
            row[0].unlink();self.refresh()
