"""Glass-inspired native Qt surfaces, subtle motion and safe playback shortcuts."""
from PySide6.QtCore import Qt, QObject, QEvent, Property, QPropertyAnimation, QEasingCurve, QRectF, QProcess, Signal, QSize, QPointF, QPoint
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient, QLinearGradient, QPen, QPixmap, QFont, QFontDatabase, QRawFont, QRegion, QBrush, QImage
from PySide6.QtWidgets import (QApplication,QWidget,QPushButton,QLineEdit,QTextEdit,QPlainTextEdit,
    QAbstractSpinBox,QAbstractItemView,QComboBox,QSizePolicy,QCheckBox,QGraphicsOpacityEffect,QFrame,QLabel,QHBoxLayout,QTableWidget,QStyledItemDelegate,QStyle,QMenu,QButtonGroup,QHeaderView)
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
                base=QLinearGradient(0,0,w,h);base.setColorAt(0,QColor('#181a21'));base.setColorAt(.55,QColor('#101116'));base.setColorAt(1,QColor('#1e1724'));q.fillRect(0,0,w,h,base)
                for x,y,r,color in ((.96,.76,.55,QColor(99,43,123,83)),(.57,.02,.53,QColor(60,77,112,86)),(.02,.24,.46,QColor(88,63,109,66)),(.12,1.10,.40,QColor(97,46,99,51))):
                    halo=QRadialGradient(w*x,h*y,max(w,h)*r);halo.setColorAt(0,color);halo.setColorAt(1,QColor(0,0,0,0));q.fillRect(0,0,w,h,halo)
                # A distant, softly glowing optical ribbon along the far-right edge.
                q.setPen(Qt.NoPen)
                ribbon=QPainterPath(QPointF(w*.61,h*1.04));ribbon.cubicTo(w*.82,h*.93,w*.98,h*.80,w*1.015,h*.28);ribbon.lineTo(w*1.03,h*1.03);ribbon.closeSubpath()
                fill=QLinearGradient(w*.65,h,w,h*.46);fill.setColorAt(0,QColor(57,27,83,0));fill.setColorAt(.60,QColor(103,46,149,28));fill.setColorAt(1,QColor(158,109,187,45));q.fillPath(ribbon,fill)
                edge=QPainterPath(QPointF(w*.61,h*1.04));edge.cubicTo(w*.82,h*.93,w*.98,h*.80,w*1.015,h*.28)
                for width,alpha in ((46,5),(26,8),(12,13),(4,30),(1,94)):
                    pen=QPen(QColor(169,127,204,alpha),width);pen.setCapStyle(Qt.RoundCap);q.setPen(pen);q.drawPath(edge)
            q.end();self._cache=pix;self._key=key
            # A blurred copy of the actual background, cached per size / DPI.
            small=pix.toImage().scaled(max(1,w//14),max(1,h//14),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
            small.setDevicePixelRatio(1)
            # The renderer already bundles Pillow; a small Gaussian pass gives
            # true blur of the shared ambient artwork, then upscale once.
            try:
                from PIL import Image,ImageFilter
                rgba=small.convertToFormat(QImage.Format_RGBA8888)
                blurred=Image.frombytes('RGBA',(rgba.width(),rgba.height()),bytes(rgba.bits())).filter(ImageFilter.GaussianBlur(radius=2.2))
                raw=blurred.tobytes();small=QImage(raw,rgba.width(),rgba.height(),rgba.width()*4,QImage.Format_RGBA8888).copy()
            except Exception:
                pass
            self.frost=QPixmap.fromImage(small.scaled(w,h,Qt.IgnoreAspectRatio,Qt.SmoothTransformation));self.frost.setDevicePixelRatio(1)
        p.drawPixmap(0,0,self._cache)

class GlassSurface(QFrame):
    """Spatially aligned frosted surface; only interactive cards animate."""
    def __init__(self,parent=None):
        super().__init__(parent);self._shine=0.
        self._motion=QPropertyAnimation(self,b'shine',self);self._motion.setDuration(240);self._motion.setEasingCurve(QEasingCurve.OutCubic)
    def get_shine(self):return self._shine
    def set_shine(self,value):self._shine=float(value);self.update()
    shine=Property(float,get_shine,set_shine)
    def hover_to(self,value):
        self._motion.stop();self._motion.setStartValue(self._shine);self._motion.setEndValue(float(value));self._motion.start()
    def enterEvent(self,e):
        super().enterEvent(e)
        if self.objectName() in ('accountTile','recentCard','projectRow','songRow','exportRow'):self.hover_to(1)
    def leaveEvent(self,e):
        super().leaveEvent(e)
        if self._shine or self._motion.state()==QPropertyAnimation.State.Running:self.hover_to(0)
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
            p.fillPath(path,QColor(18,19,25,100 if name=='sidebar' else 48))
            # Displace the sampled artwork near the glass lip to give the edge depth.
            if self.width()>24 and self.height()>24:
                p.setOpacity(.34)
                p.drawPixmap(QRectF(0,0,self.width(),9),root.frost,QRectF(origin.x()+3,origin.y()+4,self.width(),16))
                p.drawPixmap(QRectF(0,self.height()-8,self.width(),8),root.frost,QRectF(origin.x()-3,origin.y()+self.height()-16,self.width(),16))
                p.setOpacity(1.)
        light=QLinearGradient(0,0,r.width(),r.height())
        light.setColorAt(0,QColor(230,235,255,35));light.setColorAt(.28,QColor(152,163,203,10));light.setColorAt(.66,QColor(48,41,70,6));light.setColorAt(1,QColor(173,112,207,18))
        p.fillPath(path,light);p.setClipping(False)
        outline=QLinearGradient(0,0,r.width()*.4,r.height())
        outline.setColorAt(0,QColor(235,236,255,115));outline.setColorAt(.43,QColor(154,154,184,30));outline.setColorAt(1,QColor(184,144,211,61))
        p.setBrush(Qt.NoBrush);p.setPen(QPen(outline,1));p.drawPath(path)
        if self._shine:
            p.fillPath(path,QColor(220,216,255,round(16*self._shine)));p.setPen(QPen(QColor(210,196,245,round(105*self._shine)),1.2));p.drawPath(path)
        if self.property('selected') or self.property('active'):
            p.fillPath(path,QColor(134,100,185,29));p.setPen(QPen(QColor('#b5a0e2'),1.4));p.drawPath(path)

class AnimatedButton(QPushButton):
    def __init__(self,text='',parent=None):
        super().__init__(text,parent);self._hover=0.
        self.motion=QPropertyAnimation(self,b'hoverLevel',self);self.motion.setDuration(220);self.motion.setEasingCurve(QEasingCurve.OutCubic)
        self._selected=0.;self.select_motion=QPropertyAnimation(self,b'selectLevel',self);self.select_motion.setDuration(250);self.select_motion.setEasingCurve(QEasingCurve.OutCubic);self.toggled.connect(self.animate_select)
    def get_hover(self):return self._hover
    def set_hover(self,value):self._hover=float(value);self.update()
    hoverLevel=Property(float,get_hover,set_hover)
    def get_selected(self):return self._selected
    def set_selected(self,value):self._selected=float(value);self.update()
    selectLevel=Property(float,get_selected,set_selected)
    def animate_select(self,on):
        self.select_motion.stop();self.select_motion.setStartValue(self._selected);self.select_motion.setEndValue(float(on));self.select_motion.start()
    def animate(self,end):
        self.motion.stop();self.motion.setStartValue(self._hover);self.motion.setEndValue(float(end));self.motion.start()
    def enterEvent(self,e):super().enterEvent(e);self.animate(1)
    def leaveEvent(self,e):super().leaveEvent(e);self.animate(0)
    def paintEvent(self,e):
        super().paintEvent(e)
        if not self.isEnabled() or (self._hover<.01 and self._selected<.01 and not self.isDown()):return
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(Qt.NoPen)
        r=QRectF(self.rect()).adjusted(1,1,-1,-1)
        sheen=QLinearGradient(0,0,r.width(),r.height());sheen.setColorAt(0,QColor(240,232,255,round(34*self._hover)));sheen.setColorAt(1,QColor(190,158,235,round(7*self._hover)))
        p.setBrush(QBrush(sheen) if dark() else QBrush(QColor(90,60,145,round(12*self._hover))))
        p.drawRoundedRect(r,12,12)
        if self.objectName() in ('nav','filterChip') and self._selected:
            p.setBrush(QColor(159,132,215,round(30*self._selected)));p.setPen(QPen(QColor(207,187,249,round(75*self._selected)),1));p.drawRoundedRect(r,12,12);p.setPen(Qt.NoPen)
        if self.isDown():p.setBrush(QColor(0,0,0,24));p.drawRoundedRect(r,12,12)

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


def flatten_workspace(widget):
    """Embedded dialogs must not inherit the standalone QDialog canvas."""
    widget.setObjectName('embeddedPage')
    widget.setAutoFillBackground(False)
    widget.setAttribute(Qt.WA_StyledBackground,True)
    widget.setStyleSheet('QDialog#embeddedPage {background:transparent;border:0;} QFrame#windowShell,QFrame#editorShell {background:transparent;border:0;}')
    for shell in widget.findChildren(QFrame):
        if shell.objectName() in ('windowShell','editorShell'):
            shell.setObjectName('editorShell');shell.setAutoFillBackground(False);shell.setAttribute(Qt.WA_StyledBackground,True);shell.setStyleSheet('QFrame#editorShell {background:transparent;border:0;}')

def round_window(host):
    """Native DWM corners when available; shape fallback for older Windows."""
    if host.isMaximized() or host.isFullScreen():
        host.clearMask();return
    if sys.platform=='win32':
        try:
            import ctypes
            from ctypes import wintypes
            preference=ctypes.c_int(2)
            result=ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(int(host.winId())),33,ctypes.byref(preference),ctypes.sizeof(preference))
            if result==0:
                host.clearMask();return
        except (OSError,AttributeError):pass
    if QApplication.platformName()=='offscreen':return
    path=QPainterPath();path.addRoundedRect(QRectF(host.rect()),16,16)
    host.setMask(QRegion(path.toFillPolygon().toPolygon()))

class PageTransition(QWidget):
    """Crossfade the old rendered page over the live new one. No disabled input."""
    def __init__(self,host,pix):
        super().__init__(host);self.pix=pix;self._amount=1.
        self.setAttribute(Qt.WA_TransparentForMouseEvents,True)
        self.setAttribute(Qt.WA_NoSystemBackground,True)
        self.setGeometry(host.rect());self.show();self.raise_()
        self.animation=QPropertyAnimation(self,b'amount',self)
        self.animation.setDuration(280);self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.setStartValue(1.);self.animation.setEndValue(0.)
        self.animation.finished.connect(self.deleteLater)
        self.animation.start()
    def get_amount(self):return self._amount
    def set_amount(self,value):self._amount=float(value);self.update()
    amount=Property(float,get_amount,set_amount)
    def paintEvent(self,event):
        p=QPainter(self);p.setOpacity(self._amount)
        p.drawPixmap(QRectF(self.rect()),self.pix,QRectF(self.pix.rect()))

def transition_to(stack,index):
    for overlay in stack.findChildren(PageTransition,options=Qt.FindDirectChildrenOnly):
        overlay.hide();overlay.deleteLater()
    old=stack.currentWidget()
    image=stack.grab() if stack.isVisible() and old is not None and stack.currentIndex()!=index else QPixmap()
    stack.setCurrentIndex(index)
    if not image.isNull():PageTransition(stack,image)

class FilterMenuButton(AnimatedButton):
    """Compact popup filter with checked choices; keeps the original combo model."""
    def __init__(self,combo,title):
        super().__init__();self.combo=combo;self.title=title
        self.setObjectName('filterChip');self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.open_choices)
        combo.currentIndexChanged.connect(self.sync);combo.model().dataChanged.connect(self.sync);self.sync()
    def sync(self,*_):
        self.setText(self.combo.currentText()+'  ˅')
        self.setProperty('filtered',self.combo.currentIndex()>0);self.style().unpolish(self);self.style().polish(self)
        self.setToolTip(self.title);self.setAccessibleName(self.title+': '+self.combo.currentText())
    def open_choices(self):
        menu=QMenu(self)
        for i in range(self.combo.count()):
            action=menu.addAction(self.combo.itemText(i));action.setCheckable(True);action.setChecked(i==self.combo.currentIndex())
            action.triggered.connect(lambda checked=False,index=i:self.combo.setCurrentIndex(index))
        menu.exec(self.mapToGlobal(self.rect().bottomLeft()))

def filter_chips(combo):
    box=QWidget();box.setObjectName('filterGroup');layout=QHBoxLayout(box);layout.setContentsMargins(0,0,0,0);layout.setSpacing(4)
    group=QButtonGroup(box);group.setExclusive(True)
    for i in range(combo.count()):
        button=AnimatedButton(combo.itemText(i));button.setObjectName('filterChip');button.setCheckable(True)
        button.setChecked(i==combo.currentIndex());group.addButton(button,i);layout.addWidget(button)
    group.idClicked.connect(combo.setCurrentIndex)
    def sync(index):
        btn=group.button(index)
        if btn:btn.setChecked(True)
    combo.currentIndexChanged.connect(sync)
    return box

class PhraseDelegate(QStyledItemDelegate):
    """Phrase rows as rounded strips with compact timing fields, not spreadsheet cells."""
    def paint(self,p,option,index):
        p.save();p.setRenderHint(QPainter.Antialiasing)
        r=QRectF(option.rect).adjusted(2,3,-2,-3)
        selected=bool(option.state&QStyle.State_Selected)
        hot=bool(option.state&QStyle.State_MouseOver)
        if selected or hot:
            p.setPen(Qt.NoPen);p.setBrush(QColor(148,119,205,65 if selected else 25) if dark() else QColor(125,94,180,35))
            p.drawRoundedRect(r,8,8)
        elif index.row()%2==0:
            p.setPen(Qt.NoPen);p.setBrush(QColor(220,220,240,9) if dark() else QColor(55,41,85,5));p.drawRoundedRect(r,8,8)
        font=QFont(option.font);font.setPixelSize(15 if index.column()==2 else 13);font.setWeight(QFont.Medium if index.column()==2 else QFont.Normal)
        p.setFont(font);p.setPen(QColor('#f2eff8' if dark() else '#28232f') if index.column()==2 else QColor('#b7aecb' if dark() else '#6c6379'))
        text=str(index.data(Qt.DisplayRole) or '')
        if index.column()<2:
            chip=r.adjusted(6,7,-6,-7);p.setBrush(QColor(198,180,230,17) if dark() else QColor(100,77,145,12));p.setPen(Qt.NoPen);p.drawRoundedRect(chip,7,7)
            p.setPen(QColor('#d2c8e5' if dark() else '#655875'));p.drawText(chip,Qt.AlignCenter,text)
        else:
            text=p.fontMetrics().elidedText(text,Qt.ElideRight,max(1,int(r.width()-18)))
            p.drawText(r.adjusted(9,0,-9,0),Qt.AlignVCenter|Qt.AlignLeft,text)
        p.restore()

class PhraseTable(QTableWidget):
    def __init__(self,rows,columns,parent=None):
        super().__init__(rows,columns,parent);self.setItemDelegate(PhraseDelegate(self))
        self.setMouseTracking(True);self.viewport().setMouseTracking(True)
        self.setMinimumHeight(155);self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.horizontalHeader().setFixedHeight(34)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
    def paintEvent(self,event):
        super().paintEvent(event)
        if self.rowCount()==0:
            p=QPainter(self.viewport());p.setRenderHint(QPainter.Antialiasing)
            font=QFont(self.font());font.setPixelSize(18);font.setWeight(QFont.Medium);p.setFont(font);p.setPen(QColor('#c7bed7' if dark() else '#756a83'))
            p.drawText(self.viewport().rect(),Qt.AlignCenter,'Здесь появятся фразы песни')
