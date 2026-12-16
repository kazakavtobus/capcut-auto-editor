"""Independent, non-destructive Qt Quick experiment. No production imports."""
import argparse
from pathlib import Path
import sys
import json
from PySide6.QtCore import QObject, QTimer, QUrl, QPointF, QRectF, Qt, Slot, Signal, Property
from PySide6.QtGui import QGuiApplication, QFontDatabase, QIcon, QPainterPath, QRegion, QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6 import QtSvg  # bundle the SVG image plugin dependencies in the portable build
import shiboken6

class WindowBridge(QObject):
    changed=Signal()

    def __init__(self,root):
        super().__init__()
        self.window=None
        self.manager=QNetworkAccessManager(self)
        self._checking=False
        self._update_url=''
        self._status='Glass Lab 6 · отдельный тестовый канал'
        build=root/'qml'/'art'/'build.txt'
        self.revision=build.read_text(encoding='utf-8-sig').strip() if build.is_file() else ''

    @Property(str,notify=changed)
    def updateStatus(self):return self._status

    @Property(bool,notify=changed)
    def checking(self):return self._checking

    @Property(bool,notify=changed)
    def updateAvailable(self):return bool(self._update_url)

    def attach(self,window):
        self.window=window
        window.widthChanged.connect(self.roundWindow)
        window.heightChanged.connect(self.roundWindow)
        window.visibilityChanged.connect(self.roundWindow)
        QTimer.singleShot(0,self.roundWindow)

    def roundWindow(self,*_):
        if self.window is None:return
        win=self.window
        if win.windowState() in (Qt.WindowMaximized,Qt.WindowFullScreen):
            win.setMask(QRegion())
            return
        path=QPainterPath()
        path.addRoundedRect(QRectF(0,0,win.width(),win.height()),18,18)
        win.setMask(QRegion(path.toFillPolygon().toPolygon()))

    @Slot()
    def moveWindow(self):
        if self.window is not None:self.window.startSystemMove()

    @Slot(int)
    def resizeWindow(self,edges):
        if self.window is not None:self.window.startSystemResize(Qt.Edge(edges))

    @Slot()
    def checkUpdates(self):
        if self._checking:return
        self._checking=True
        self._update_url=''
        self._status='Проверяем успешные сборки GitHub…'
        self.changed.emit()
        request=QNetworkRequest(QUrl('https://api.github.com/repos/kazakavtobus/capcut-auto-editor/actions/workflows/glass-lab.yml/runs?branch=factory-glass-lab&status=success&per_page=10'))
        request.setRawHeader(b'Accept',b'application/vnd.github+json')
        request.setRawHeader(b'User-Agent',b'TikTok-Factory-Glass-Lab')
        request.setTransferTimeout(15000)
        reply=self.manager.get(request)
        reply.finished.connect(lambda:self._finish(reply))

    def _finish(self,reply):
        try:
            if reply.error()!=QNetworkReply.NetworkError.NoError:raise RuntimeError(reply.errorString())
            data=json.loads(bytes(reply.readAll()))
            runs=data.get('workflow_runs',[])
            if not runs:self._status='Успешные сборки не найдены.'
            elif runs[0].get('head_sha')==self.revision:self._status='Установлена последняя успешная сборка.'
            else:
                run_id=int(runs[0]['id'])
                self._update_url='https://github.com/kazakavtobus/capcut-auto-editor/actions/runs/'+str(run_id)
                self._status='Доступна проверенная сборка. Скачивание вручную.'
        except Exception:
            self._status='Не удалось проверить GitHub. Повтори попытку позже.'
        finally:
            reply.deleteLater()
            self._checking=False
            self.changed.emit()

    @Slot()
    def openUpdate(self):
        if self._update_url:QDesktopServices.openUrl(QUrl(self._update_url))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--grab',type=Path)
    args=parser.parse_args()
    root=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
    app=QGuiApplication([sys.argv[0]])
    app.setApplicationName('TikTok Factory Glass Lab')
    icon_path=root/'qml'/'art'/'factory.svg'
    app.setWindowIcon(QIcon(str(icon_path)))
    font='Segoe UI' if sys.platform=='win32' else 'DejaVu Sans'
    for folder in (root/'fonts',root.parent/'assets'/'fonts'):
        for file in folder.glob('*.ttf'):
            ident=QFontDatabase.addApplicationFont(str(file))
            families=QFontDatabase.applicationFontFamilies(ident)
            if families and 'Inter Tight' in families:font='Inter Tight'
    engine=QQmlApplicationEngine()
    qml_errors=[]
    def record_qml_warnings(warnings):
        for warning in warnings:
            message=warning.toString()
            if 'Main.qml' in message and any(term in message for term in ('ReferenceError:', 'TypeError:', 'Unable to assign', 'Binding loop detected')):
                qml_errors.append(message)
    engine.warnings.connect(record_qml_warnings)
    engine.addImportPath(str(root/'vendor'/'qt'))
    engine.rootContext().setContextProperty('uiFont',font)
    bridge=WindowBridge(root)
    engine.rootContext().setContextProperty('windowBridge',bridge)
    engine.load(QUrl.fromLocalFile(str(root/'qml'/'Main.qml')))
    if not engine.rootObjects():return 1
    obj=engine.rootObjects()[0]
    window=shiboken6.wrapInstance(shiboken6.getCppPointer(obj)[0],QQuickWindow)
    bridge.attach(window)
    if not args.grab:return app.exec()
    out=args.grab;out.mkdir(parents=True,exist_ok=True)
    obj.setProperty('motionEnabled',False)
    obj.setProperty('phase',0.0)
    shots={}
    report={}
    def capture(name):
        img=window.grabWindow()
        if img.isNull() or not img.save(str(out/(name+'.png'))):raise RuntimeError('Empty screenshot: '+name)
        shots[name]=img
    def visual_item(name, root=None):
        # QML Repeater owns delegates independently of their visual parent.
        # Traverse QQuickItem children, not QObject ownership.
        pending=[root if root is not None else window.contentItem()]
        while pending:
            item=pending.pop()
            if item.objectName()==name:return item
            pending.extend(item.childItems())
        raise RuntimeError('Visual item not found: '+name)

    def geometry():
        create=visual_item('createProjects')
        caption=visual_item('createCaption',create)
        counter=visual_item('createCount',create)
        account=visual_item('accountCount0')
        # QQuickText.boundingRect() describes the painted text, not the
        # fixed item slot. Centered glyphs of different widths legitimately
        # have different left edges. Compare item origins and allocated widths.
        origin=QPointF(0,0)
        return [float(create.width()),float(caption.x()),float(counter.width()),float(account.width()),
                float(account.mapToScene(origin).x()),float(create.mapToScene(origin).x()),
                float(caption.mapToScene(origin).x()),float(counter.mapToScene(origin).x()),
                float(account.mapToScene(QPointF(account.width()/2,0)).x())]

    def advance(stage):
        try:
            if qml_errors:raise RuntimeError('QML binding error: '+ ' | '.join(qml_errors[:8]))
            if stage==0:
                capture('glass-montage')
                # QQuickImageBase::Status is not convertible through PySide's
                # QObject.property(). Read the QML boolean and int bridge instead.
                report['ambient_status']=int(obj.property('ambientStatusCode'))
                if not obj.property('ambientReady'):raise RuntimeError('Ambient SVG image did not load; status '+str(report['ambient_status']))
                if not obj.property('brandReady'):raise RuntimeError('Factory brand SVG did not load')
                if not obj.property('navInsetOk'):raise RuntimeError('Navigation gradient leaves menu bounds')
                report['ambient_cycle_ms']=int(obj.property('ambientCycleMs'))
                if report['ambient_cycle_ms']!=30000:raise RuntimeError('Ambient cycle differs from approved slow motion')
                stats=window.findChild(QObject,'statsGlass')
                create=window.findChild(QObject,'createProjects')
                if stats is None or float(stats.property('width'))<230:raise RuntimeError('Statistics capsule missing or too narrow')
                if create is None or 'Создать 5 проектов' not in create.property('text'):raise RuntimeError('Primary action label invalid')
                report['primary_width']=float(create.property('width'))
                if abs(report['primary_width']-258)>1:raise RuntimeError('Primary button width is not stable')
                report['count_geometry_initial']=geometry()
                if report['count_geometry_initial'][1]<16:raise RuntimeError('Primary button caption padding too small')
                if visual_item('recentRow').height()<145:raise RuntimeError('Recent projects area too short')
                if any(abs(a-b)>1 for a,b in zip(report['count_geometry_initial'][:4],[258,7,30,38])):
                    # The caption's exact x may include style padding; require
                    # stable geometry rather than a platform-specific offset.
                    g=report['count_geometry_initial']
                    if abs(g[0]-258)>1 or abs(g[2]-30)>1 or abs(g[3]-38)>1:raise RuntimeError('Unexpected fixed counter widths: '+str(g))
                obj.setProperty('count1',1);obj.setProperty('count2',1)
                QTimer.singleShot(500,lambda:advance(10))
                return
            elif stage==10:
                create=visual_item('createProjects')
                if 'Создать 2 проекта' not in create.property('text'):raise RuntimeError('Primary action count binding invalid')
                report['count_geometry_two']=geometry()
                capture('count-two')
                obj.setProperty('count1',99);obj.setProperty('count2',99)
                QTimer.singleShot(500,lambda:advance(11))
                return
            elif stage==11:
                create=visual_item('createProjects')
                if 'Создать 198 проектов' not in create.property('text'):raise RuntimeError('Three-digit action count invalid')
                report['count_geometry_198']=geometry()
                capture('count-198')
                for key in ('count_geometry_two','count_geometry_198'):
                    if any(abs(a-b)>1 for a,b in zip(report[key],report['count_geometry_initial'])):
                        raise RuntimeError('Counter layout shifts on count: '+key+' '+str(report[key]))
                obj.setProperty('count1',3);obj.setProperty('count2',2)
                QTimer.singleShot(500,lambda:advance(12))
                return
            elif stage==12:
                report['brand_and_layout']='ok'
                report['shaders']={}
                for name in ('navGlass','playerGlass','actionGlass'):
                    glass=window.findChild(QObject,name)
                    if glass is None:raise RuntimeError('Glass missing: '+name)
                    status=glass.property('shaderStatus')
                    report['shaders'][name]={'status':status,'log':glass.property('shaderLog')}
                    if status==2:raise RuntimeError('Shader error: '+str(report['shaders'][name]))
                obj.setProperty('glassEnabled',False)
                QTimer.singleShot(900,lambda:advance(1))
                return
            elif stage==1:
                capture('bare-montage')
                a,b=shots['glass-montage'],shots['bare-montage']
                dpr=a.devicePixelRatio()
                diffs=[]
                for x in range(35,220,4):
                    for y in range(520,730,4):
                        px,py=int(x*dpr),int(y*dpr)
                        if px>=a.width() or py>=a.height():continue
                        c,d=a.pixelColor(px,py),b.pixelColor(px,py)
                        diffs.append((abs(c.red()-d.red())+abs(c.green()-d.green())+abs(c.blue()-d.blue()))/3)
                report['glass_pixel_delta']=sum(diffs)/max(1,len(diffs))
                if report['glass_pixel_delta']<0.7:raise RuntimeError('Glass did not measurably change the backdrop')
                obj.setProperty('glassEnabled',True)
                obj.setProperty('phase',2.4)
            elif stage==2:
                capture('glass-ambient-shift')
                a,b=shots['glass-montage'],shots['glass-ambient-shift']
                diffs=[]
                for x in range(a.width()//3,a.width()-20,16):
                    for y in range(50,a.height()-30,16):
                        c,d=a.pixelColor(x,y),b.pixelColor(x,y)
                        diffs.append((abs(c.red()-d.red())+abs(c.green()-d.green())+abs(c.blue()-d.blue()))/3)
                report['ambient_pixel_delta']=sum(diffs)/max(1,len(diffs))
                if report['ambient_pixel_delta']<0.3:raise RuntimeError('Ambient state did not change')
                # Prove the running animation, not just two forced static states.
                obj.setProperty('motionEnabled',True)
            elif stage==3:
                # Both captures must be from the running animation, after resume.
                report['live_phase_start']=float(obj.property('phase'))
                capture('motion-start')
            elif stage==4:
                capture('motion-end')
                report['live_phase_end']=float(obj.property('phase'))
                if abs(report['live_phase_end']-report['live_phase_start'])<0.08:raise RuntimeError('Live background animation is stalled')
                a,b=shots['motion-start'],shots['motion-end']
                values=[]
                for x in range(a.width()//3,a.width()-20,16):
                    for y in range(50,a.height()-30,16):
                        c,d=a.pixelColor(x,y),b.pixelColor(x,y)
                        values.append((abs(c.red()-d.red())+abs(c.green()-d.green())+abs(c.blue()-d.blue()))/3)
                report['live_pixel_delta']=sum(values)/max(1,len(values))
                if report['live_pixel_delta']<0.5:raise RuntimeError('Live animation not visible in rendered frames')
                marker=window.findChild(QObject,'navMarker')
                report['nav_start']=float(marker.property('y'))
                obj.setProperty('activeTab',8)
            elif stage==5:
                capture('glass-settings')
                marker=window.findChild(QObject,'navMarker')
                report['nav_end']=float(marker.property('y'))
                if abs(report['nav_end']-384)>2:raise RuntimeError('Animated navigation did not settle')
                obj.setProperty('activeTab',0)
                window.resize(1050,790)
            elif stage==6:
                capture('glass-compact')
                stats=window.findChild(QObject,'statsGlass')
                button=window.findChild(QObject,'createProjects')
                if not obj.property('navInsetOk') or not stats.property('visible') or not button.property('visible'):raise RuntimeError('Compact layout lost navigation or controls')
                report['compact_size']=[window.width(),window.height()]
                for i in range(3):
                    if not visual_item('windowControl'+str(i)).isVisible():raise RuntimeError('Custom window control missing')
                report['window_controls']=3
                report['pages']=[]
                obj.setProperty('activeTab',1)
                QTimer.singleShot(800,lambda:advance(21))
                return
            elif stage>=21 and stage<=28:
                tab=stage-20
                name='settingsPage' if tab==8 else 'page'+str(tab)
                page=visual_item(name)
                if not page.isVisible() or page.width()<650 or page.height()<500:raise RuntimeError('Invalid page geometry: '+name)
                capture('page-'+str(tab)+'-compact')
                report['pages'].append({'tab':tab,'size':[page.width(),page.height()]})
                if tab==3:
                    portrait=visual_item('portraitPreview')
                    ratio=portrait.height()/portrait.width()
                    if abs(ratio-16/9)>0.005:raise RuntimeError('Portrait preview ratio invalid: '+str(ratio))
                    report['portrait_ratio']=ratio
                if tab==6:
                    from PySide6.QtTest import QTest
                    def click_item(name):
                        item=visual_item(name)
                        pt=item.mapToScene(QPointF(item.width()/2,item.height()/2)).toPoint()
                        QTest.mouseClick(window,Qt.LeftButton,Qt.NoModifier,pt)
                    click_item('deliveryRow0')
                    click_item('deliveryRow1')
                    if page.property('selectionCount')!=2:raise RuntimeError('Delivery multi-selection failed')
                    capture('delivery-two-selected')
                    click_item('deliverySelectAll')
                    if page.property('selectionCount')!=4:raise RuntimeError('Delivery select all failed')
                    capture('delivery-all-selected')
                    click_item('deliverySelectAll')
                    if page.property('selectionCount')!=0:raise RuntimeError('Delivery clear selection failed')
                    # Exercise the confirmation UI, not only the selection model.
                    click_item('deliveryRow0')
                    click_item('deliveryRow1')
                    click_item('deliverySend')
                    QTest.qWait(350)
                    if not page.property('confirmationVisible'):raise RuntimeError('Delivery confirmation did not open')
                    capture('delivery-confirmation')
                    click_item('deliveryCancel')
                    QTest.qWait(250)
                    if page.property('confirmationVisible') or page.property('selectionCount')!=2 or page.property('readyCount')!=4:raise RuntimeError('Cancellation changed the delivery list')
                    click_item('deliverySend')
                    QTest.qWait(350)
                    click_item('deliveryApprove')
                    QTest.qWait(300)
                    if page.property('selectionCount')!=0 or page.property('readyCount')!=2 or page.property('sentCount')!=4:raise RuntimeError('Demo delivery confirmation did not move exactly the selected videos')
                    report['delivery_multiselect']='ok'
                    report['delivery_confirmation']='ok'
                if tab==8:
                    if not visual_item('checkUpdates').isVisible():raise RuntimeError('Update check button missing')
                    report['update_control']='ok'
                if tab<8:
                    obj.setProperty('activeTab',tab+1)
                    QTimer.singleShot(800,lambda:advance(stage+1))
                    return
                if qml_errors:raise RuntimeError('QML binding error: '+ ' | '.join(qml_errors[:8]))
                report['ok']=True
                (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
                print(report);app.exit(0);return
            QTimer.singleShot(2000 if stage==3 else 900,lambda:advance(stage+1))
        except Exception as exc:
            report.update(ok=False,error=str(exc))
            (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(report,file=sys.stderr);app.exit(1)
    QTimer.singleShot(1800,lambda:advance(0))
    QTimer.singleShot(150000,lambda:app.exit(2))
    return app.exec()

if __name__=='__main__':sys.exit(main())
