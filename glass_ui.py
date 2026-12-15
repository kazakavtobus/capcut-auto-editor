"""Glass-inspired native Qt surfaces, subtle motion and safe playback shortcuts."""
from PySide6.QtCore import Qt, QObject, QEvent, Property, QPropertyAnimation, QEasingCurve, QRectF, QProcess, Signal, QSize, QPointF, QPoint
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient, QLinearGradient, QPen, QPixmap, QFont, QFontDatabase, QRawFont
from PySide6.QtWidgets import (QApplication,QWidget,QPushButton,QLineEdit,QTextEdit,QPlainTextEdit,
    QAbstractSpinBox,QAbstractItemView,QComboBox,QSizePolicy,QCheckBox,QGraphicsOpacityEffect,QFrame,QLabel,QHBoxLayout)
import array, math, sys
from pathlib import Path

def dark():
    return bool(QApplication.instance().property('studioDark'))

def load_ui_font():
    """Load the licensed bundled font without requiring system installation."""
    app=QApplication.instance()
    family=app.property('studioFont')
    if family:return str(family)
    font_dir=Path(__file__).resolve().parent/'assets'/'fonts'
    if getattr(sys,'frozen',False):
        font_dir=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'assets'/'fonts'
    registered={}
    for p in sorted(font_dir.glob('*.ttf')):
        # Loading bytes also avoids platform-specific path handling in Qt's font engine.
        from PySide6.QtCore import QByteArray
        font_id=QFontDatabase.addApplicationFontFromData(QByteArray(p.read_bytes()))
        registered[p.name]=QFontDatabase.applicationFontFamilies(font_id) if font_id>=0 else []
    app.setProperty('studioFontRegistration',registered)
    installed=QFontDatabase.families()
    # Verify actual glyphs, not just a reported family name.
    for family in ('Inter Tight','Segoe UI','Arial','DejaVu Sans','Noto Sans',*installed):
        if family not in installed:continue
        font=QFont(family,11);raw=QRawFont.fromFont(font)
        if raw.isValid() and all(raw.glyphIndexesForString('Что сегодня монтируем? 0123456789')):
            app.setFont(font);app.setProperty('studioFont',family)
            return family
    # In a stripped-down environment use the platform font, not a missing family.
    family=app.font().family()
    app.setProperty('studioFont',family)
    return family

class GlassBackdrop(QWidget):
    """Cache the ambient image at display DPI; no frame-by-frame blur of the window."""
    def __init__(self,parent=None):
        super().__init__(parent);self._cache=None;self._key=None;self.frost=None
    def paintEvent(self,event):
        p=QPainter(self)
        w,h=max(1,self.width()),max(1,self.height());dpr=self.devicePixelRatioF()
        key=(w,h,dpr,dark())
        if key!=self._key:
            pix=QPixmap(round(w*dpr),round(h*dpr));pix.setDevicePixelRatio(dpr);pix.fill(QColor('#111017'))
            q=QPainter(pix);q.setRenderHint(QPainter.Antialiasing)
            if not dark():q.fillRect(0,0,w,h,QColor('#f5f6f8'))
            else:
                base=QLinearGradient(0,0,w,h);base.setColorAt(0,QColor('#15102b'));base.setColorAt(.55,QColor('#0c0b19'));base.setColorAt(1,QColor('#231036'));q.fillRect(0,0,w,h,base)
                for x,y,r,color in ((.96,.72,.56,QColor(137,40,198,120)),(.59,.02,.57,QColor(68,66,182,105)),(.03,.24,.42,QColor(99,47,190,115)),(.12,1.10,.40,QColor(122,40,167,90))):
                    halo=QRadialGradient(w*x,h*y,max(w,h)*r);halo.setColorAt(0,color);halo.setColorAt(1,QColor(0,0,0,0));q.fillRect(0,0,w,h,halo)
                # A distant, softly glowing optical ribbon along the far-right edge.
                q.setPen(Qt.NoPen)
                ribbon=QPainterPath(QPointF(w*.61,h*1.04));ribbon.cubicTo(w*.82,h*.93,w*.98,h*.80,w*1.015,h*.28);ribbon.lineTo(w*1.03,h*1.03);ribbon.closeSubpath()
                fill=QLinearGradient(w*.65,h,w,h*.46);fill.setColorAt(0,QColor(57,27,83,0));fill.setColorAt(.60,QColor(103,46,149,28));fill.setColorAt(1,QColor(185,100,235,62));q.fillPath(ribbon,fill)
                edge=QPainterPath(QPointF(w*.61,h*1.04));edge.cubicTo(w*.82,h*.93,w*.98,h*.80,w*1.015,h*.28)
                for width,alpha in ((46,5),(26,8),(12,13),(4,30),(1,94)):
                    pen=QPen(QColor(193,117,239,alpha),width);pen.setCapStyle(Qt.RoundCap);q.setPen(pen);q.drawPath(edge)
            q.end();self._cache=pix;self._key=key
            # A blurred copy of the actual background, cached per size / DPI.
            small=pix.toImage().scaled(max(1,w//14),max(1,h//14),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            small.setDevicePixelRatio(1)
            self.frost=QPixmap.fromImage(small.scaled(w,h,Qt.IgnoreAspectRatio,Qt.SmoothTransformation));self.frost.setDevicePixelRatio(1)
        p.drawPixmap(0,0,self._cache)

class GlassSurface(QFrame):
    """A translucent surface with a real, antialiased specular edge inside the UI."""
    def paintEvent(self,event):
        super().paintEvent(event)
        if not dark():return
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        r=QRectF(self.rect()).adjusted(.7,.7,-.7,-.7)
        if r.width()<4 or r.height()<4:return
        name=self.objectName()
        radius=24 if name=='sidebar' else 13 if name in ('accountTile','songRow','projectRow','exportRow') else 19
        path=QPainterPath();path.addRoundedRect(r,radius,radius)
        p.setClipPath(path)
        root=self.parentWidget()
        while root is not None and not isinstance(root,GlassBackdrop):root=root.parentWidget()
        if root is not None and root.frost is not None:
            origin=self.mapTo(root,QPoint(0,0));p.drawPixmap(QRectF(self.rect()),root.frost,QRectF(origin.x(),origin.y(),self.width(),self.height()))
            p.fillPath(path,QColor(12,9,24,125 if name=='sidebar' else 70))
            # Displace the sampled artwork near the glass lip to give the edge depth.
            if self.width()>24 and self.height()>24:
                p.setOpacity(.34)
                p.drawPixmap(QRectF(0,0,self.width(),9),root.frost,QRectF(origin.x()+3,origin.y()+4,self.width(),16))
                p.drawPixmap(QRectF(0,self.height()-8,self.width(),8),root.frost,QRectF(origin.x()-3,origin.y()+self.height()-16,self.width(),16))
                p.setOpacity(1.)
        light=QLinearGradient(0,0,r.width(),r.height())
        light.setColorAt(0,QColor(183,167,255,31));light.setColorAt(.28,QColor(124,101,227,12));light.setColorAt(.66,QColor(55,30,113,6));light.setColorAt(1,QColor(194,83,251,26))
        p.fillPath(path,light);p.setClipping(False)
        outline=QLinearGradient(0,0,r.width()*.4,r.height())
        outline.setColorAt(0,QColor(217,199,255,125));outline.setColorAt(.43,QColor(144,112,206,27));outline.setColorAt(1,QColor(203,114,252,76))
        p.setBrush(Qt.NoBrush);p.setPen(QPen(outline,1));p.drawPath(path)
        if self.property('selected') or self.property('active'):
            p.fillPath(path,QColor(134,81,220,37));p.setPen(QPen(QColor('#b68afa'),1.4));p.drawPath(path)

class AnimatedButton(QPushButton):
    def __init__(self,text='',parent=None):
        super().__init__(text,parent);self._hover=0.
        self.motion=QPropertyAnimation(self,b'hoverLevel',self);self.motion.setDuration(150);self.motion.setEasingCurve(QEasingCurve.OutCubic)
    def get_hover(self):return self._hover
    def set_hover(self,value):self._hover=float(value);self.update()
    hoverLevel=Property(float,get_hover,set_hover)
    def animate(self,end):
        self.motion.stop();self.motion.setStartValue(self._hover);self.motion.setEndValue(float(end));self.motion.start()
    def enterEvent(self,e):super().enterEvent(e);self.animate(1)
    def leaveEvent(self,e):super().leaveEvent(e);self.animate(0)
    def paintEvent(self,e):
        super().paintEvent(e)
        if self._hover<.01 or not self.isEnabled():return
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
        p.setBrush(QColor(255,255,255,round(16*self._hover)) if dark() else QColor(90,60,145,round(12*self._hover)))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),12,12)

class AudioWave(QWidget):
    seek=Signal(float)
    def __init__(self,parent=None):
        super().__init__(parent);self.setMinimumSize(88,42);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor);self.peaks=[];self.fraction=0.;self.process=None
    def load(self,path):
        self.peaks=[];self.fraction=0.;self.update()
        if self.process is not None:
            old=self.process;self.process=None;old.kill()
        proc=QProcess(self);self.process=proc
        proc.finished.connect(lambda code,status,p=proc:self.decoded(p,code))
        proc.errorOccurred.connect(lambda error,p=proc:self.failed(p,error))
        proc.start('ffmpeg',['-v','error','-nostdin','-i',str(path),'-vn','-ac','1','-ar','4000','-f','s16le','-t','180','-'])
    def failed(self,proc,error):
        if error==QProcess.FailedToStart:
            if self.process is proc:self.process=None;self.update()
            proc.deleteLater()
    def decoded(self,proc,code):
        if self.process is proc:
            self.process=None
            if code==0:
                raw=bytes(proc.readAllStandardOutput());samples=array.array('h');samples.frombytes(raw[:len(raw)//2*2])
                step=max(1,math.ceil(len(samples)/110))
                self.peaks=[max(abs(v) for v in samples[i:i+step])/32768. for i in range(0,len(samples),step)]
            self.update()
        proc.deleteLater()
    def set_fraction(self,f):self.fraction=max(0.,min(1.,float(f)));self.update()
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:self.seek.emit(max(0.,min(1.,e.position().x()/max(1,self.width()))))
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);w,h=self.width(),self.height()
        if not self.peaks:
            p.setPen(QPen(QColor('#77717f' if dark() else '#b3adbc'),1));p.drawLine(4,h//2,w-4,h//2);return
        n=min(len(self.peaks),max(1,w//4))
        for i in range(n):
            x=4+(w-8)*(i+.5)/n;half=2+min(1.,self.peaks[min(len(self.peaks)-1,i*len(self.peaks)//n)])*h*.42
            color=('#d6b3ff' if dark() else '#7446af') if i/n<=self.fraction else ('#82768f' if dark() else '#b2a7c3')
            pen=QPen(QColor(color),2);pen.setCapStyle(Qt.RoundCap);p.setPen(pen);p.drawLine(round(x),round(h/2-half),round(x),round(h/2+half))

class Cover(QWidget):
    def __init__(self,path='',parent=None):
        super().__init__(parent);self.pix=QPixmap(str(path)) if path else QPixmap()
        self.setFixedHeight(104);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        clip=QPainterPath();clip.addRoundedRect(QRectF(self.rect()),11,11);p.setClipPath(clip)
        p.fillRect(self.rect(),QColor('#282531' if dark() else '#e4e0ea'))
        if not self.pix.isNull():
            pix=self.pix.scaled(self.size(),Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
            p.drawPixmap((self.width()-pix.width())//2,(self.height()-pix.height())//2,pix)
        else:
            p.setPen(QColor('#b6a9c5' if dark() else '#756582'));p.drawText(self.rect(),Qt.AlignCenter,'Проект CapCut')

class SpacePlayback(QObject):
    def __init__(self,editor,action):
        super().__init__(editor);self.editor=editor;self.action=action;QApplication.instance().installEventFilter(self)
    def eventFilter(self,obj,e):
        if e.type()!=QEvent.KeyPress or e.key()!=Qt.Key_Space or e.modifiers()!=Qt.NoModifier:return False
        app=QApplication.instance();focus=app.focusWidget()
        if not self.editor.isVisible() or focus is None:return False
        if focus is not self.editor and not self.editor.isAncestorOf(focus):return False
        if app.activePopupWidget() is not None:return False
        modal=app.activeModalWidget()
        if modal is not None and modal is not self.editor and not modal.isAncestorOf(self.editor):return False
        cur=focus
        while cur is not None and cur is not self.editor:
            if isinstance(cur,(QLineEdit,QTextEdit,QPlainTextEdit,QAbstractSpinBox,QComboBox)):return False
            if isinstance(cur,QAbstractItemView) and cur.state()==QAbstractItemView.State.EditingState:return False
            cur=cur.parentWidget()
        if not e.isAutoRepeat():self.action()
        e.accept();return True

class GlassSwitch(QCheckBox):
    """Accessible native checkbox with a custom animated switch appearance."""
    def __init__(self,text='',parent=None):
        super().__init__(text,parent);self._level=0.
        self.motion=QPropertyAnimation(self,b'switchLevel',self);self.motion.setDuration(170);self.motion.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self.slide);self.setCursor(Qt.PointingHandCursor)
    def get_level(self):return self._level
    def set_level(self,value):self._level=float(value);self.update()
    switchLevel=Property(float,get_level,set_level)
    def slide(self,checked):
        self.motion.stop();self.motion.setStartValue(self._level);self.motion.setEndValue(float(checked));self.motion.start()
    def sizeHint(self):
        return QSize(60+self.fontMetrics().horizontalAdvance(self.text()),34)
    def hitButton(self,pos):return self.rect().contains(pos)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
        y=(self.height()-24)/2
        a=QColor('#48404f' if dark() else '#c9c4ce');b=QColor('#a263cc' if dark() else '#9761ba')
        t=self._level
        p.setBrush(QColor(round(a.red()+(b.red()-a.red())*t),round(a.green()+(b.green()-a.green())*t),round(a.blue()+(b.blue()-a.blue())*t)))
        p.drawRoundedRect(QRectF(2,y,44,24),12,12)
        p.setBrush(QColor('#faf6ff'));p.drawEllipse(QRectF(5+20*t,y+3,18,18))
        p.setPen(QColor('#f2edf7' if dark() else '#24212a'));p.drawText(QRectF(55,0,max(0,self.width()-55),self.height()),Qt.AlignVCenter,self.text())
        if self.hasFocus():
            p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor('#aa78c8'),1));p.drawRoundedRect(QRectF(self.rect()).adjusted(0,0,-1,-1),8,8)

def fade_page(page):
    # Reuse a disabled effect instead of deleting a running QObject in its slot.
    if not hasattr(page,'_fade_effect'):
        if page.graphicsEffect() is not None:return
        effect=QGraphicsOpacityEffect(page);page.setGraphicsEffect(effect)
        anim=QPropertyAnimation(effect,b'opacity',effect);anim.setDuration(155)
        anim.setStartValue(.84);anim.setEndValue(1.);anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda:effect.setEnabled(False))
        page._fade_effect=effect;page._fade_animation=anim
    page._fade_animation.stop();page._fade_effect.setOpacity(.84);page._fade_effect.setEnabled(True);page._fade_animation.start()


class WindowChrome(QFrame):
    def __init__(self,host,parent=None):
        super().__init__(parent);self.host=host;self.setObjectName('windowChrome');self.setFixedHeight(39)
        self.controls=QHBoxLayout(self);self.controls.setContentsMargins(12,0,7,0);self.controls.setSpacing(5)
        self.controls.addStretch()
        for title,tip,action in [('−','Свернуть',host.showMinimized),('□','Развернуть',self.toggle),('×','Закрыть',host.close)]:
            b=AnimatedButton(title,self);b.setObjectName('windowClose' if title=='×' else 'windowControl');b.setFixedSize(38,30);b.setToolTip(tip);b.clicked.connect(action);self.controls.addWidget(b)
    def toggle(self):
        if self.host.isMaximized():self.host.showNormal()
        else:self.host.showMaximized()
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton and self.host.windowHandle():
            self.host.windowHandle().startSystemMove();event.accept();return
        super().mousePressEvent(event)
    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton:self.toggle();event.accept();return
        super().mouseDoubleClickEvent(event)

class EdgeResize(QObject):
    def __init__(self,host):
        super().__init__(host);self.host=host;QApplication.instance().installEventFilter(self)
    def eventFilter(self,obj,event):
        if event.type()!=QEvent.MouseButtonPress or event.button()!=Qt.LeftButton or self.host.isMaximized():return False
        if not isinstance(obj,QWidget) or obj.window() is not self.host:return False
        p=self.host.mapFromGlobal(event.globalPosition().toPoint());m=7;edge=Qt.Edge(0)
        if p.x()<m:edge|=Qt.LeftEdge
        elif p.x()>=self.host.width()-m:edge|=Qt.RightEdge
        if p.y()<m:edge|=Qt.TopEdge
        elif p.y()>=self.host.height()-m:edge|=Qt.BottomEdge
        if edge and self.host.windowHandle() and self.host.windowHandle().startSystemResize(edge):
            event.accept();return True
        return False

def account_avatar(key,name):
    avatar=QLabel((name or '?')[:1].upper())
    avatar.setObjectName('accountAvatar');avatar.setAlignment(Qt.AlignCenter);avatar.setFixedSize(42,42)
    pairs={'1':('#7750e6','#382275'),'2':('#d78b51','#6e2b37'),'3':('#61a8ea','#3444a1'),'4':('#25bd8b','#14564f')}
    a,b=pairs.get(str(key),pairs['1'])
    avatar.setStyleSheet('QLabel {color:white;font-size:19px;font-weight:700;border-radius:13px;border:1px solid rgba(255,255,255,70);background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 '+a+',stop:1 '+b+');}')
    return avatar
