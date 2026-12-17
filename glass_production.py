"""Live bridge to existing production workers; no simulated writes."""
import json,sys
from pathlib import Path
from PySide6.QtCore import Slot,Signal,Property,QTimer,QUrl,QThread,QPoint,Qt
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtGui import QDesktopServices,QCursor,QGuiApplication
from PySide6.QtWidgets import QMessageBox, QApplication, QFileDialog, QInputDialog
from datetime import datetime
from glass_lab.run import WindowBridge
from studio_media import MediaLibrary
from song_library import SongLibrary
from account_names import account_name
from native_export import receipt

class GlassAlignmentWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    update=Signal(str)
    def __init__(self,audio,rows,parent=None):
        super().__init__(parent);self.audio=audio;self.rows=rows
    def run(self):
        try:
            from alignment import align_existing
            self.ready.emit(align_existing(self.audio,self.rows,progress=self.update.emit))
        except Exception as exc:self.failed.emit(str(exc))

class ProductionBridge(WindowBridge):
    stateChanged=Signal()
    mediaChanged=Signal()
    songsChanged=Signal()
    projectsChanged=Signal()
    recentChanged=Signal()
    deliveriesChanged=Signal()
    peaksChanged=Signal()
    error=Signal(str)
    captionsRequired=Signal(str)
    alignmentReady=Signal('QVariantList')
    def __init__(self,root,native,settings):
        super().__init__(root)
        self.native=native
        self.settings=settings
        self._data={}
        self._live={}
        native.glass_mode=True
        from version import VERSION
        self._status='Установлена версия '+VERSION
        self._release=None
        self._busy=False
        self._visible=False
        self._show_archive=False
        self._project_revisions={}
        self._alignment_ids=[]
        self._window_drag=None
        self.refresh()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(250)
    def placeWindow(self):
        """Start inside the available work area of the monitor with the cursor."""
        win=self.window
        if win is None:return
        screen=QGuiApplication.screenAt(QCursor.pos()) or win.screen()
        if screen is None:return
        area=screen.availableGeometry()
        win.setScreen(screen)
        win.resize(min(win.width(),max(win.minimumWidth(),area.width())),
                   min(win.height(),max(win.minimumHeight(),area.height())))
        win.setPosition(area.x()+max(0,(area.width()-win.width())//2),
                        area.y()+max(0,(area.height()-win.height())//2))
    @Slot(int,int)
    def beginWindowDrag(self,x,y):
        win=self.window
        if win is None:return
        pos=win.position()
        self._window_drag={'pointer':QPoint(x,y),'origin':QPoint(pos),
                           'maximized':win.windowState()==Qt.WindowMaximized,
                           'ratio':max(0.,min(1.,(x-pos.x())/max(1,win.width()))),
                           'offset_y':max(8,min(42,y-pos.y()))}
    @Slot(int,int)
    def updateWindowDrag(self,x,y):
        win=self.window;drag=self._window_drag
        if win is None or drag is None:return
        point=QPoint(x,y)
        delta=point-drag['pointer']
        if not drag.get('started') and delta.manhattanLength()<4:return
        drag['started']=True
        if drag['maximized']:
            win.showNormal()
            origin=QPoint(x-round(win.width()*drag['ratio']),y-drag['offset_y'])
            drag.update(origin=origin,pointer=point,maximized=False)
            win.setPosition(origin)
        else:
            win.setPosition(drag['origin']+delta)
    @Slot()
    def endWindowDrag(self):
        self._window_drag=None
    @Property('QVariantMap',notify=stateChanged)
    def state(self):return self._live
    @Property('QVariantList',notify=mediaChanged)
    def media(self):return self._data.get('media',[])
    @Property('QVariantList',notify=songsChanged)
    def songs(self):return self._data.get('songs',[])
    @Property('QVariantList',notify=projectsChanged)
    def projects(self):return self._data.get('projects',[])
    @Property('QVariantList',notify=recentChanged)
    def recent(self):return self._data.get('recent',[])
    @Property('QVariantMap',notify=deliveriesChanged)
    def deliveries(self):return self._data.get('deliveries',{})
    @Property('QVariantList',notify=peaksChanged)
    def peaks(self):return self._data.get('peaks',[])
    def library(self):return MediaLibrary(self.settings.get('media_root') or None)
    def update(self,values):
        changed={k:v for k,v in values.items() if self._data.get(k)!=v}
        if not changed:return
        self._data.update(changed)
        models=('media','songs','projects','recent','deliveries','peaks')
        live={k:v for k,v in changed.items() if k not in models}
        if live:
            self._live={**self._live,**live}
            self.stateChanged.emit()
        for key in models:
            if key in changed:getattr(self,key+'Changed').emit()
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
            from remotion_export import caption_font_status, lut_label
            from studio_profiles import active_template
            try:
                active_template('1');first_style='Сохранённый локальный стиль'
            except FileNotFoundError:first_style='Встроенный стиль Factory'
            self.update(dict(profileFonts=[caption_font_status(a) for a in ('1','2','3','4')],
                profileStyles=[first_style,'Ember Noir','Frozen Memories · 60 FPS','Green Phantom · 30 FPS'],
                lut=lut_label(self.settings),
                accounts=[account_name(self.settings,a) for a in ('1','2','3','4')],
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
                         telegramStatus=n.tg_status.text(),telegramFound=n.tg_found.toPlainText(),
                         playing=n.drop.play.text()=='Ⅱ',fraction=n.drop.wave.fraction,peaks=list(n.drop.wave.peaks),hasAudio=bool(n.audio),
                         activeSong=Path(n.audio).stem if n.audio else ''))
        if (self._busy and not busy) or (self._visible and not visible):self.refresh()
        self._busy=busy;self._visible=visible
    @Slot(result='QVariantMap')
    def storageSettings(self):
        n=self.native
        return {'projects':n.folder.text(),'media':n.media_root.text(),'exports':n.export_folder.text(),
                'names':[n.account_inputs[a].text() for a in ('1','2','3','4')],
                'visible':[a not in n.hidden_accounts for a in ('1','2','3','4')],
                'model':n.model.currentText(),'vocals':n.demucs.isChecked()}
    @Slot(str,result=str)
    def chooseFolder(self,current):
        if self.native.busy():return ''
        return QFileDialog.getExistingDirectory(self.native,'Выбрать папку',current if current and Path(current).is_dir() else str(Path.home()))
    @Slot('QVariantMap',result=bool)
    def saveStorage(self,values):
        if self.native.busy():return False
        from account_names import validate_account_name
        n=self.native
        before=self.storageSettings()
        try:
            names=[validate_account_name(str(x)) for x in values['names']]
            if len(names)!=4 or len(values['visible'])!=4:raise ValueError('Нужно четыре аккаунта.')
            if values['model'] not in ('medium','large-v3'):raise ValueError('Неизвестная модель.')
            if not str(values['projects']).strip():raise ValueError('Укажи папку проектов.')
            for key,widget in [('projects',n.folder),('media',n.media_root),('exports',n.export_folder)]:
                widget.setText(str(values[key]).strip())
            for a,name in zip(('1','2','3','4'),names):n.account_inputs[a].setText(name)
            n.model.setCurrentText(values['model']);n.demucs.setChecked(bool(values['vocals']))
            if not n.store_settings():raise ValueError('Не удалось сохранить настройки.')
            for a,value in zip(('1','2','3','4'),values['visible']):
                if (a not in n.hidden_accounts)!=bool(value):n.set_account_visible(a,bool(value))
            self.refresh();return True
        except Exception as exc:
            for key,widget in [('projects',n.folder),('media',n.media_root),('exports',n.export_folder)]:widget.setText(before[key])
            for a,name in zip(('1','2','3','4'),before['names']):n.account_inputs[a].setText(name)
            n.model.setCurrentText(before['model']);n.demucs.setChecked(before['vocals'])
            self.error.emit(str(exc));return False
    @Slot(int)
    def profileFont(self,index):
        if 0<=index<4 and not self.native.busy():
            self.native.pick_caption_font(str(index+1));self.refresh()
    @Slot()
    def chooseLut(self):
        if not self.native.busy():self.native.pick_remotion_lut();self.refresh()
    @Slot()
    def importStyle(self):
        if self.native.busy():return
        path,_=QFileDialog.getOpenFileName(self.native,'Сохранённый ZIP стиля','','ZIP (*.zip)')
        if not path:return
        try:
            from studio_profiles import install_template
            install_template('1',path);self.refresh()
        except Exception as exc:self.error.emit(str(exc))
    @Slot(result='QVariantMap')
    def telegramSettings(self):
        from telegram_delivery import load_config
        config=load_config()
        return {'configured':bool(config.get('token')),'chats':config.get('chats','')}
    @Slot(str,str,result=bool)
    def saveTelegram(self,token,chats):
        if self.native.busy():return False
        from telegram_delivery import load_config,save_config,validate_token,chat_ids
        from auto_pipeline import save_settings
        try:
            token=validate_token(token.strip() or load_config().get('token',''))
            chat_ids(chats)
            save_config(token,chats)
            n=self.native;n.tg_token.setText(token);n.tg_chats.setText(chats)
            if self.settings.get('delivery_mode')=='auto':
                self.settings['delivery_mode']='review';save_settings(self.settings);n.delivery_mode.setCurrentIndex(0)
            n.tg_status.setText('Подключение сохранено на этом компьютере.')
            self.refresh();self.tick();return True
        except Exception:
            self.error.emit('Проверь токен и числовые Chat ID.');return False
    @Slot(str)
    def findTelegram(self,token):
        if self.native.busy():return
        from telegram_delivery import load_config,validate_token
        n=self.native
        try:token=validate_token(token.strip() or load_config().get('token',''))
        except Exception:self.error.emit('Вставь токен из BotFather.');return
        old=n.tg_token.text()
        n.tg_token.setText(token)
        try:n.telegram_find()
        finally:n.tg_token.setText(old)
        self.tick()
    @Slot(result='QVariantMap')
    def pickManualVideo(self):
        if self.native.busy():return {}
        n=self.native;n.telegram_pick()
        return {'path':n.tg_file.text(),'song':n.tg_song.text(),'account':n.tg_account.currentIndex()}
    @Slot(str,int,str)
    def sendManualVideo(self,path,index,song):
        if self.native.busy() or not 0<=index<4:return
        n=self.native;n.tg_file.setText(path);n.tg_account.setCurrentIndex(index);n.tg_song.setText(song[:180])
        n.telegram_send();self.tick()
    @Slot(str,str,result='QVariantMap')
    def draftCaptions(self,key,text):
        if self.native.busy():return {}
        path=self.library().find_song(key)
        if not path:return {}
        try:
            from builder import media_info
            from manual_lyrics import text_to_draft_rows,import_srt_rows
            duration=media_info(path,'audio')['duration']
            if text:
                rows=text_to_draft_rows(text,duration)
            else:
                filename,_=QFileDialog.getOpenFileName(self.native,'Импорт SRT','','Субтитры (*.srt)')
                if not filename:return {}
                rows=import_srt_rows(Path(filename),duration)
            return {'rows':[{'uid':'','start':f'{a/1e6:.3f}','end':f'{b/1e6:.3f}','phrase':t} for a,b,t in rows]}
        except Exception as exc:self.error.emit(str(exc));return {}
    @Slot(int)
    def openNative(self,index):
        if self.native.busy() and index not in (8,9):
            self.error.emit('Сначала заверши обработку.');return
        self.native.change_page(index)
        self.native.show();self.native.raise_();self.native.activateWindow()
    @Slot(result=bool)
    def pickAudio(self):
        if self.native.busy():
            self.error.emit('Сначала заверши текущую обработку.');return False
        dialog=QFileDialog()
        dialog.setWindowTitle('Добавить песню')
        dialog.setFileMode(QFileDialog.ExistingFile)
        dialog.setNameFilters(['Аудио (*.mp3 *.wav *.m4a *.flac *.ogg *.aac *.opus)','Все файлы (*)'])
        dialog.winId()
        if self.window and dialog.windowHandle():dialog.windowHandle().setTransientParent(self.window)
        if not dialog.exec():return False
        if not self.native.set_audio(dialog.selectedFiles()[0]):
            self.error.emit('Не удалось добавить песню. Подробности в журнале.');return False
        self.refresh();self.tick();return True
    def _song_record_path(self,key):
        import re
        if not re.fullmatch(r'[a-f0-9]{64}',key):raise ValueError('Неизвестная песня.')
        path=SongLibrary().directory/(key+'.json')
        if not path.is_file():raise ValueError('Запись песни отсутствует.')
        return path
    def _find_song(self,key):
        path=self.library().find_song(key)
        if path:return path
        self._song_record_path(key)
        filename,_=QFileDialog.getOpenFileName(self.native,'Выбери исходное аудио','','Аудио (*.mp3 *.wav *.m4a *.flac *.ogg)')
        if not filename:return None
        from song_library import song_hash
        if song_hash(Path(filename))!=key:raise ValueError('Это другой аудиофайл.')
        return self.library().store_song(Path(filename))
    @Slot(str)
    def renameSong(self,key):
        if self.native.busy():return
        try:
            path=self._song_record_path(key)
            data=json.loads(path.read_text(encoding='utf-8'))
            name,ok=QInputDialog.getText(self.native,'Название песни','Название:',text=data.get('filename',''))
            if not ok or not name.strip():return
            data['filename']=name.strip()[:180]
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
            if self.native.audio and Path(self.native.audio).stem==key:self.native.drop.title.setText(Path(data['filename']).stem)
            self.refresh()
        except Exception as exc:self.error.emit(str(exc))
    @Slot(str)
    def removeSong(self,key):
        if self.native.busy():return
        try:
            path=self._song_record_path(key)
            if QMessageBox.question(self.native,'Удалить запись?','Удалить сохранённый текст и таймкоды? Аудио и проекты останутся.')!=QMessageBox.Yes:return
            path.unlink();self.refresh()
        except Exception as exc:self.error.emit(str(exc))
    @Slot(str,result=bool)
    def useSong(self,key):
        if self.native.busy():return False
        try:
            path=self._find_song(key)
            if not path:return False
            if not self.native.set_audio(str(path)):return False
            self.tick();return True
        except Exception as exc:self.error.emit(str(exc));return False
    @Slot(str,result='QVariantMap')
    def loadCaptions(self,key):
        if self.native.busy():return {}
        try:
            path=self._find_song(key)
            if not path:return {}
            from builder import media_info
            record=SongLibrary().load(path) or {}
            duration=media_info(path,'audio')['duration']/1e6
            self.native.set_audio(str(path));self.tick()
            return {'key':key,'title':Path(record.get('filename') or path.name).stem,'duration':duration,
                    'verified':bool(record.get('verified')),
                    'rows':[{'uid':'','start':f'{a/1e6:.3f}','end':f'{b/1e6:.3f}','phrase':text} for a,b,text in record.get('rows',[])]}
        except Exception as exc:
            self.error.emit('Не удалось открыть субтитры: '+str(exc));return {}
    def _checked_project(self,path):
        if not any(row[3]==path for row in self._data.get('projects',[])):
            raise ValueError('Проект отсутствует в истории.')
        root=Path(path)
        if not root.is_dir():raise ValueError('Папка проекта недоступна.')
        return root
    @Slot(str,result='QVariantMap')
    def loadProjectCaptions(self,path):
        if self.native.busy():return {}
        try:
            from subtitle_editor import _project_data
            from song_library import project_song,song_hash
            from native_export import file_digest
            from builder import media_info
            root=self._checked_project(path)
            rows,draft=_project_data(root)
            audio=project_song(root)
            duration=min(int(draft['duration']),int(media_info(audio,'audio')['duration']))/1e6
            key=song_hash(audio)
            self.native.set_audio(str(audio));self.tick()
            self._project_revisions[path]=file_digest(root/'draft_content.json')
            return {'key':key,'project':path,'title':root.name,'duration':duration,
                    'rows':[{'uid':str(x['id']),'start':f"{x['start']:.3f}",'end':f"{x['end']:.3f}",'phrase':x['text']} for x in rows]}
        except Exception as exc:self.error.emit(str(exc));return {}
    @Slot(str,'QVariantList',result=bool)
    def saveProjectCaptions(self,path,items):
        if self.native.busy():return False
        try:
            from subtitle_editor import apply_changes
            from song_library import project_song
            from native_export import file_digest
            from builder import media_info
            from manual_lyrics import validate_manual_rows
            root=self._checked_project(path)
            digest=file_digest(root/'draft_content.json')
            if self._project_revisions.get(path)!=digest:raise ValueError('Проект изменился на диске. Открой его заново.')
            draft=json.loads((root/'draft_content.json').read_text(encoding='utf-8-sig'))
            duration=min(int(draft['duration']),int(media_info(project_song(root),'audio')['duration']))
            values=[(round(float(str(x['start']).replace(',','.'))*1e6),round(float(str(x['end']).replace(',','.'))*1e6),x['phrase']) for x in items]
            validate_manual_rows(values,duration)
            if any(b>duration for _,b,_ in values):raise ValueError('Фраза выходит за пределы проекта.')
            if QMessageBox.question(self.native,'Сохранить субтитры проекта?','Обновятся текст проекта и проверенная версия песни в библиотеке. Старое MP4 останется на диске, но для отгрузки нужно заново выполнить рендер. Продолжить?')!=QMessageBox.Yes:return False
            rows=[{'id':str(x.get('uid') or ''),'start':a/1e6,'end':b/1e6,'text':t} for x,(a,b,t) in zip(items,values)]
            apply_changes(root,rows)
            self._project_revisions[path]=file_digest(root/'draft_content.json')
            self.refresh();return True
        except Exception as exc:self.error.emit(str(exc));return False
    @Slot(str,'QVariantList')
    def alignCaptions(self,key,items):
        if self.native.busy():return
        try:
            from alignment import available
            from builder import media_info
            from manual_lyrics import validate_manual_rows
            path=self.library().find_song(key)
            if not path:raise ValueError('Аудиофайл отсутствует.')
            if not available():raise ValueError('WhisperX не установлен. Для Python-версии доступен install_alignment.bat. Ручная разметка работает без него.')
            rows=[(round(float(str(x['start']).replace(',','.'))*1e6),round(float(str(x['end']).replace(',','.'))*1e6),x['phrase']) for x in items]
            valid=validate_manual_rows(rows,int(media_info(path,'audio')['duration']))
            if rows!=sorted(rows,key=lambda x:x[0]):raise ValueError('Расположи фразы по времени перед выравниванием.')
            if QMessageBox.question(self.native,'Уточнить тайминги?','WhisperX предложит новые границы. Изменения не будут сохранены автоматически.')!=QMessageBox.Yes:return
            self._alignment_ids=[str(x.get('uid') or '') for x in items]
            worker=GlassAlignmentWorker(path,valid,self)
            self.native.glass_alignment_worker=worker
            worker.ready.connect(self._alignment_ready)
            worker.failed.connect(self.error.emit)
            worker.update.connect(self._alignment_status)
            worker.finished.connect(self._alignment_finished)
            self.native.set_task('WhisperX: уточняю тайминги',None)
            worker.start();self.tick()
        except Exception as exc:self.error.emit(str(exc))
    @Slot(str)
    def _alignment_status(self,message):self.native.set_task(message,None)
    @Slot(object)
    def _alignment_ready(self,rows):
        if len(rows)!=len(self._alignment_ids):
            self.error.emit('WhisperX вернул неполную разметку.');return
        self.alignmentReady.emit([{'uid':uid,'start':f'{a/1e6:.3f}','end':f'{b/1e6:.3f}','phrase':t} for uid,(a,b,t) in zip(self._alignment_ids,rows)])
    @Slot()
    def _alignment_finished(self):
        self.native.set_task('Выравнивание завершено. Проверь результат.',100)
        self.tick()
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
        if self.native.auto_export.isChecked():
            try:record=SongLibrary().load(Path(self.native.audio)) or {}
            except Exception as exc:self.error.emit(str(exc));return
            if not record.get('verified') or not record.get('rows'):
                self.captionsRequired.emit(Path(self.native.audio).stem)
                self.error.emit('Для автоэкспорта сначала проверь и сохрани субтитры.')
                return
        self.native.start()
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
    def renameClip(self,key):
        if self.native.busy():return
        lib=self.library()
        row=next((r for r in lib.clips() if r['id']==key),None)
        if not row:return
        name,ok=QInputDialog.getText(self.native,'Название исходника','Название:',text=Path(row['name']).stem)
        if not ok:return
        try:lib.rename_source(row['source'],name);self.refresh()
        except Exception as exc:self.error.emit(str(exc))
    @Slot(str)
    def removeClip(self,key):
        if self.native.busy():return
        lib=self.library()
        if not any(r['id']==key for r in lib.clips()):return
        box=QMessageBox(self.native);box.setWindowTitle('Удалить материал?')
        box.setText('Материал будет перемещён в корзину медиатеки. Существующие проекты не изменятся.')
        one=box.addButton('Только фрагмент',QMessageBox.DestructiveRole)
        whole=box.addButton('Весь исходник',QMessageBox.DestructiveRole)
        box.addButton('Отмена',QMessageBox.RejectRole);box.exec()
        if box.clickedButton() not in (one,whole):return
        try:lib.remove_media(key,box.clickedButton()==whole);self.refresh()
        except Exception as exc:self.error.emit(str(exc))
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
    @Property(str,constant=True)
    def appVersion(self):
        from version import VERSION
        return VERSION
    @Slot()
    def checkUpdates(self):
        if self.native.busy() or self.native.pending_exports:
            self.error.emit('Сначала заверши обработку.');return
        self._release=None;self._update_url=''
        self._checking=True;self._status='Проверяю GitHub Releases…';self.changed.emit()
        worker=sys.modules[type(self.native).__module__].UpdateWorker('check')
        self.native.update_worker=worker
        worker.finished.connect(self._update_done)
        worker.start()
    @Slot()
    def openUpdate(self):
        if not self._release or self.native.busy() or self.native.pending_exports:return
        if self.window and self.window.property('unsavedCaptions'):
            self.error.emit('Сначала сохрани субтитры.');return
        release=self._release
        self._checking=True;self._status='Загружаю установщик '+release['tag']+'…';self.changed.emit()
        worker=sys.modules[type(self.native).__module__].UpdateWorker('download',release)
        self.native.update_worker=worker
        worker.progress.connect(self._download_progress)
        worker.finished.connect(self._update_done)
        worker.start()
    @Slot(int,int)
    def _download_progress(self,received,total):
        self._status=('Загрузка · '+str(min(100,round(received*100/total)))+'%' if total else 'Загрузка')+' · '+str(received//1048576)+' МБ'
        self.changed.emit()
    @Slot()
    def _update_done(self):
        worker=self.native.update_worker
        if worker is None:return
        worker.wait()
        mode,result,error=worker.mode,worker.result,worker.error
        self.native.update_worker=None
        worker.deleteLater()
        self._checking=False
        if error:
            self._status='Не удалось обновиться: '+error;self.error.emit(self._status)
        elif mode=='check':
            self._release=result
            self._update_url=result['installer'] if result else ''
            self._status='Доступна '+result['tag']+' · нажми «Установить»' if result else 'Установлена последняя версия '+self.appVersion
        elif self.native.busy() or self.native.pending_exports or (self.window and self.window.property('unsavedCaptions')):
            self._status='Установщик сохранён. Заверши обработку и сохрани правки.'
        else:
            try:
                from updater import launch_installer
                launch_installer(Path(result))
                QApplication.instance().quit()
            except Exception as exc:
                self._status='Установка не запущена: '+str(exc);self.error.emit(self._status)
        self.changed.emit();self.tick()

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
    bridge.placeWindow()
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
                assert bridge.songs==[]
                assert bridge.projects==[]
                assert bridge.media==[]
                assert not bridge.deliveries
                assert 'media' not in bridge.state and 'songs' not in bridge.state
                assert len(bridge.state.get('profileFonts',[]))==4
                assert len(bridge.storageSettings()['names'])==4
                assert 'token' not in bridge.telegramSettings()
                before=window.position()
                bridge.beginWindowDrag(before.x()+300,before.y()+30)
                bridge.updateWindowDrag(before.x()+324,before.y()+48)
                assert window.position()==before+QPoint(24,18), 'Window did not follow title drag'
                bridge.endWindowDrag();window.setPosition(before)
                report['window_drag']=True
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
