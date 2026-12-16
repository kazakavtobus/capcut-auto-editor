"""Live bridge to existing production workers; no simulated writes."""
import json,sys
from pathlib import Path
from PySide6.QtCore import Slot,Signal,Property,QTimer,QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QApplication
from datetime import datetime
from glass_lab.run import WindowBridge
from studio_media import MediaLibrary
from song_library import SongLibrary
from account_names import account_name
from native_export import receipt

class ProductionBridge(WindowBridge):
    stateChanged=Signal()
    error=Signal(str)
    def __init__(self,root,native,settings):
        super().__init__(root)
        self.native=native
        self.settings=settings
        self._data={}
        self._status='Glass · интеграционная сборка'
        self._busy=False
        self._visible=False
        self._show_archive=False
        self.refresh()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(250)
    @Property('QVariantMap',notify=stateChanged)
    def state(self):return self._data
    def library(self):return MediaLibrary(self.settings.get('media_root') or None)
    def update(self,values):
        if any(self._data.get(k)!=v for k,v in values.items()):
            self._data={**self._data,**values}
            self.stateChanged.emit()
    @Slot()
    def refresh(self):
        if self.native.busy():return
        try:
            lib=self.library()
            clips=lib.clips()
            projects=lib.projects()
            songs=[]
            titles={}
            for file in sorted(SongLibrary().directory.glob('*.json')):
                try:
                    doc=json.loads(file.read_text(encoding='utf-8'))
                    title=Path(doc.get('filename') or file.stem).stem
                    titles[file.stem]=title
                    songs.append([title,str(len(doc.get('captions',[])))+' фраз',bool(doc.get('verified')),file.stem])
                except (OSError,ValueError,TypeError):continue
            byid={r['id']:r for r in clips}
            rows=[];recent=[]
            for row in projects:
                path=Path(row['path']);title=titles.get(row.get('song'),path.name)
                name=account_name(self.settings,str(row['account']))
                rows.append([title,name,'Готово' if receipt(path) else 'Без экспорта' if path.is_dir() else 'Нет папки',str(path)])
                if len(recent)<3:
                    try:
                        seq=json.loads(row.get('sequence') or '[]')
                        image=byid.get(seq[0],{}).get('preview','') if seq else ''
                    except (ValueError,TypeError):image=''
                    recent.append({'name':title,'account':name,'path':str(path),'image':QUrl.fromLocalFile(image).toString() if image else ''})
            self.native.refresh_export_list()
            cutoff=float(self.settings.get('export_clear_before',0))
            deliveries={r['path']:{'name':r['song'],'account':account_name(self.settings,r['account']),'state':r['delivery_state'],
                'date':datetime.fromtimestamp(r['exported_at']).strftime('%d.%m.%Y %H:%M')} for r in self.native.export_rows
                if self._show_archive or r['exported_at']>cutoff}
            self.update(dict(accounts=[account_name(self.settings,a) for a in ('1','2','3','4')],
                counts=[self.native.counts[a].value() for a in ('1','2','3','4')],
                hidden=[a in self.native.hidden_accounts for a in ('1','2','3','4')],
                autoExport=self.native.auto_export.isChecked(),
                automatic=self.settings.get('delivery_mode')=='auto',
                metrics=[sum(r['enabled'] for r in clips),len(songs),len(projects)],
                media=[{'name':r['name'],'image':QUrl.fromLocalFile(r['preview']).toString(),'duration':round(r['duration_us']/1e6,1),'enabled':bool(r['enabled']),'id':r['id']} for r in reversed(clips)],
                projects=rows,recent=recent,songs=songs,deliveries=deliveries,showArchive=self._show_archive))
        except Exception as exc:self.error.emit('Ошибка обновления данных: '+str(exc))
    def tick(self):
        n=self.native
        busy=n.busy() or bool(n.pending_exports)
        visible=n.isVisible()
        self.update(dict(busy=busy,progress=n.progress.value() if n.progress.maximum()>0 else -1,task=n.task_summary.text(),
                         deliveryTask=n.tg_batch_status.text(),title=n.drop.title.text(),clock=n.drop.sub.text(),
                         batchTask=n.batch_tasks.text(),log=n.log.toPlainText()[-24000:],canRetry=bool(n.retry_export_paths),
                         playing=n.drop.play.text()=='Ⅱ',fraction=n.drop.wave.fraction,peaks=list(n.drop.wave.peaks),hasAudio=bool(n.audio)))
        if (self._busy and not busy) or (self._visible and not visible):self.refresh()
        self._busy=busy;self._visible=visible
    @Slot(int)
    def openNative(self,index):
        if self.native.busy() and index not in (8,9):
            self.error.emit('Сначала заверши обработку.');return
        self.native.change_page(index)
        self.native.show();self.native.raise_();self.native.activateWindow()
    @Slot()
    def pickAudio(self):
        self.native.drop.pick();self.refresh();self.tick()
    @Slot(str)
    def useSong(self,key):
        if self.native.busy():return
        path=self.library().find_song(key)
        if not path:self.error.emit('Аудиофайл отсутствует. Добавь его заново.');return
        self.native.set_audio(str(path));self.tick()
    @Slot(str,result='QVariantMap')
    def loadCaptions(self,key):
        if self.native.busy():return {}
        path=self.library().find_song(key)
        if not path:
            self.error.emit('Аудиофайл отсутствует.');return {}
        try:
            from builder import media_info
            record=SongLibrary().load(path) or {}
            duration=media_info(path,'audio')['duration']/1e6
            self.native.set_audio(str(path))
            return {'key':key,'title':Path(record.get('filename') or path.name).stem,'duration':duration,
                    'verified':bool(record.get('verified')),
                    'rows':[{'start':f'{a/1e6:.3f}','end':f'{b/1e6:.3f}','phrase':text} for a,b,text in record.get('rows',[])]}
        except Exception as exc:
            self.error.emit('Не удалось открыть субтитры: '+str(exc));return {}
    @Slot(str,'QVariantList',result=bool)
    def saveCaptions(self,key,items):
        if self.native.busy():return False
        path=self.library().find_song(key)
        if not path:self.error.emit('Аудиофайл отсутствует.');return False
        try:
            from builder import media_info
            from manual_lyrics import validate_manual_rows
            duration=media_info(path,'audio')['duration']
            values=[(round(float(str(x['start']).replace(',','.'))*1e6),round(float(str(x['end']).replace(',','.'))*1e6),x['phrase']) for x in items]
            rows=validate_manual_rows(values,duration)
            if QMessageBox.question(self.native,'Сохранить проверенный текст?','Ты проверил слова и таймкоды? Этот текст будет использоваться во всех следующих роликах с этой песней.')!=QMessageBox.Yes:return False
            record=SongLibrary().load(path) or {}
            SongLibrary().save(path,rows,verified=True,source='manual-library',display_name=record.get('filename') or path.name)
            self.refresh()
            return True
        except Exception as exc:
            self.error.emit('Проверь субтитры: '+str(exc));return False
    @Slot(str)
    def editSong(self,key):
        if self.native.busy():return
        path=self.library().find_song(key)
        if not path:self.error.emit('Аудиофайл отсутствует.');return
        self.native.open_manual(str(path));self.openNative(5)
    @Slot()
    def togglePlay(self):self.native.drop.toggle()
    @Slot(float)
    def seek(self,fraction):self.native.drop.seek(max(0.,min(1.,fraction)))
    @Slot(int,int)
    def adjustCount(self,index,delta):
        if not 0<=index<4 or self.native.busy():return
        key=str(index+1)
        if key in self.native.hidden_accounts:return
        c=self.native.counts[key];c.setValue(max(0,min(40,c.value()+delta)))
        self.update({'counts':[self.native.counts[a].value() for a in ('1','2','3','4')]})
    @Slot(bool)
    def setAutoExport(self,value):
        if self.native.busy():return
        self.native.auto_export.setChecked(value)
        self.update({'autoExport':self.native.auto_export.isChecked()})
    @Slot()
    def createProjects(self):
        if self.native.busy():return
        if not self.native.audio:self.error.emit('Сначала выбери песню.');return
        if not 1<=sum(self.native.selected_counts().values())<=40:self.error.emit('Выбери от 1 до 40 проектов.');return
        self.native.start()
        if self.native.pages.currentIndex()==5:self.openNative(5)
        self.tick()
    @Slot(str)
    def openProject(self,path):
        if any(r[3]==path for r in self._data.get('projects',[])) and Path(path).is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
    def _media_page(self):
        if self.native.media_page is None:
            self.native.change_page(3)
        return self.native.media_page
    @Slot(bool)
    def importMedia(self,folder):
        if self.native.busy():return
        page=self._media_page()
        if folder:page.pick_folder()
        else:page.pick()
        self.tick()
    @Slot(str)
    def previewClip(self,key):
        row=next((r for r in self.library().clips() if r['id']==key),None)
        if row and Path(row['path']).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(row['path']))
        else:self.error.emit('Файл фрагмента отсутствует.')
    @Slot(str)
    def renderProject(self,path):
        if self.native.busy():return
        if not any(r[3]==path for r in self._data.get('projects',[])) or not Path(path).is_dir():
            self.error.emit('Папка проекта недоступна.');return
        self.native.begin_export([path])
        self.tick()
    @Slot(str)
    def openVideo(self,path):
        if not any(r[3]==path for r in self._data.get('projects',[])):return
        row=receipt(Path(path))
        if row and Path(row['path']).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(row['path']))
        else:self.error.emit('Готовое видео отсутствует.')
    @Slot()
    def retryExport(self):
        self.native.retry_export()
        self.tick()
    @Slot()
    def openLogs(self):self.native.open_logs()
    @Slot()
    def copyLog(self):QApplication.clipboard().setText(self.native.log.toPlainText())
    @Slot()
    def openExportFolder(self):self.native.open_export_folder()
    @Slot(bool)
    def showArchive(self,value):
        if self.native.busy():return
        self._show_archive=value
        self.refresh()
    @Slot()
    def clearExports(self):
        if self.native.busy():return
        self.native.clear_export_list()
        self._show_archive=False
        self.refresh()
    @Slot(str,bool)
    def enableClip(self,key,value):
        if self.native.busy():return
        if any(r['id']==key for r in self.library().clips()):
            self.library().enabled(key,value);self.refresh()
    @Slot(int)
    def deliveryMode(self,index):
        if self.native.busy():return
        self.native.delivery_mode.setCurrentIndex(index)
        self.update({'automatic':self.settings.get('delivery_mode')=='auto'})
    @Slot('QVariantList')
    def send(self,paths):
        if self.native.busy():return
        self.native.refresh_export_list()
        ready={r['path'] for r in self.native.export_rows if r['delivery_state']=='ready' and r['path'] in self._data.get('deliveries',{})}
        self.native.export_selected=set(paths)&ready
        self.native.send_export_selection()
    @Slot(result=bool)
    def canClose(self):
        if self.native.busy() or self.native.pending_exports:
            self.error.emit('Сейчас идёт обработка.');return False
        return True
    @Slot()
    def checkUpdates(self):
        self._status='Интеграционная ветка · стабильный канал не изменён'
        self.changed.emit()

def start_glass(native,settings):
    root=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'glass_lab'
    engine=QQmlApplicationEngine()
    engine.addImportPath(str(root/'vendor'/'qt'))
    engine.rootContext().setContextProperty('uiFont','Inter Tight')
    bridge=ProductionBridge(root,native,settings)
    engine.rootContext().setContextProperty('windowBridge',bridge)
    engine.load(QUrl.fromLocalFile(str(root/'qml'/'Production.qml')))
    if not engine.rootObjects():raise RuntimeError('Не удалось загрузить Glass.')
    window=engine.rootObjects()[0]
    bridge.attach(window)
    return engine,bridge,window

def smoke_glass(app,engine,bridge,window):
    """Check actual packaged production shell against an isolated empty profile."""
    import os
    result=Path(os.environ['STUDIO_GLASS_SMOKE_RESULT'])
    # Create the output directory before the first QImage.save(), not after it.
    result.parent.mkdir(parents=True,exist_ok=True)
    report={'ok':False,'tabs':[]}
    def finish():
        result.parent.mkdir(parents=True,exist_ok=True)
        result.write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')
        app.exit(0 if report['ok'] else 73)
    def check(index):
        try:
            if index==0:
                assert len(bridge.state.get('accounts',[]))==4
                assert bridge.state.get('songs')==[]
                assert bridge.state.get('projects')==[]
                assert bridge.state.get('media')==[]
                assert not bridge.state.get('deliveries')
            if index==9:
                report['ok']=True;finish();return
            window.setProperty('activeTab',index)
            QTimer.singleShot(500,lambda:grab(index))
        except Exception as exc:
            report['error']=repr(exc);finish()
    def grab(index):
        try:
            image=window.grabWindow()
            if image.isNull():raise RuntimeError('Empty Glass screenshot')
            if not image.save(str(result.parent/f'glass-{index}.png')):raise RuntimeError(f'Cannot save screenshot for tab {index}: {result.parent}')
            report['tabs'].append(index)
            check(index+1)
        except Exception as exc:
            report['error']=repr(exc);finish()
    QTimer.singleShot(600,lambda:check(0))
    return app.exec()
