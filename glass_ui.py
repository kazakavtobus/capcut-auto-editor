"""Glass-inspired native Qt surfaces, subtle motion and safe playback shortcuts."""
from PySide6.QtCore import Qt, QObject, QEvent, Property, QPropertyAnimation, QEasingCurve, QRectF, QProcess, Signal, QSize
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient, QLinearGradient, QPen, QPixmap
from PySide6.QtWidgets import (QApplication,QWidget,QPushButton,QLineEdit,QTextEdit,QPlainTextEdit,
    QAbstractSpinBox,QAbstractItemView,QComboBox,QSizePolicy,QCheckBox,QGraphicsOpacityEffect)
import array, math

def dark():
    return bool(QApplication.instance().property('studioDark'))

class GlassBackdrop(QWidget):
    def paintEvent(self,event):
        p=QPainter(self)
        w,h=max(1,self.width()),max(1,self.height())
        if not dark():p.fillRect(self.rect(),QColor('#f5f6f8'));return
        g=QLinearGradient(0,0,w,h)
        g.setColorAt(0,QColor('#191520'));g.setColorAt(.55,QColor('#111019'));g.setColorAt(1,QColor('#191121'))
        p.fillRect(self.rect(),g)
        for x,y,r,color in ((.96,.89,.52,QColor(131,48,167,90)),(.53,.10,.55,QColor(90,64,139,62)),(.04,1.05,.40,QColor(100,48,142,72))):
            g=QRadialGradient(w*x,h*y,max(w,h)*r)
            g.setColorAt(0,color);g.setColorAt(1,QColor(0,0,0,0));p.fillRect(self.rect(),g)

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
        p.setPen(self.palette().color(self.foregroundRole()));p.drawText(QRectF(55,0,max(0,self.width()-55),self.height()),Qt.AlignVCenter,self.text())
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
