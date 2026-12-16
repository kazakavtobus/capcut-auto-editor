"""CapCut Auto Editor V7 — dark neon Qt desktop shell.

Only the UI changes here. The existing Python pipeline remains reusable and
performs its heavy work in a worker thread. No Chrome window is shown for search;
login, if required, is user-initiated from Settings.
"""
from __future__ import annotations

import os
import time
import json
import subprocess
import sys
import uuid
import logging
import traceback
import zipfile
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QPoint, QTimer, QUrl, QDateTime
from PySide6.QtGui import QFont, QColor, QIcon, QDesktopServices, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QLineEdit, QComboBox,
    QCheckBox, QFileDialog, QMessageBox, QStackedWidget, QScrollArea,
    QTextEdit, QProgressBar, QGraphicsDropShadowEffect, QSizePolicy,
    QDialog, QTableWidget, QTableWidgetItem, QHeaderView, QDoubleSpinBox,
    QAbstractItemView, QSizeGrip, QSpinBox, QAbstractSpinBox, QMenu
)
from auto_pipeline import load_settings, save_settings
from studio_media import MediaLibrary
from studio_pipeline import render_batch, factory_project_root
from studio_ui import MediaDialog, ProjectsDialog, ProfilesDialog, theme_style
from desktop_ui import MediaPage, SongsPage, Ring, ProjectCount, icon, apply_appearance, panel
from composition_preview import CompositionPreview
from glass_ui import GlassBackdrop, AnimatedButton, AudioWave, Cover, SpacePlayback, GlassSwitch, fade_page, GlassSurface, load_ui_font, WindowChrome, EdgeResize, account_avatar, flatten_workspace, round_window, transition_to, PhraseTable, FilterMenuButton, filter_chips
from account_names import account_name,validate_account_name
from native_export import receipt as export_receipt,verify_mp4,file_digest,export_root
from remotion_export import render_batch_background, import_lut, lut_label, import_caption_font, caption_font_status
from export_names import manual_metadata
from telegram_delivery import load_config as load_telegram,save_config as save_telegram,discover as discover_telegram,send_export,caption as telegram_caption,chat_ids,validate_token
from subtitle_editor import _project_data, apply_changes
from diagnostics import install_crash_logger, report_exception, LOG_FILE
from version import VERSION
from builder import template_zip, USER_TEMPLATE_ZIP
from updater import check_release,download_installer,launch_installer
from semantic_captions import clean_caption
from song_library import SongLibrary, project_song, import_project_corrections
from waveform_editor import WaveformTimeline, waveform_peaks, timeline_panel, PhrasePreview
from alignment import align_existing, AlignmentUnavailable
try:
    from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
except ImportError:
    QMediaPlayer = QAudioOutput = None

SETTINGS = load_settings()

def accessible_project_folder(value):
    """Windows can raise WinError 448 for an inaccessible junction."""
    if not value or not str(value).strip():return False
    try:return Path(value).is_dir()
    except (OSError,ValueError):return False

SETTINGS['provider'] = 'local'
SETTINGS['api_key'] = ''
SETTINGS['export_engine'] = 'remotion'

C = {
    'bg': '#080C17', 'shell': '#0C1120', 'sidebar': '#0D1324',
    'card': '#121A2D', 'card2': '#172137', 'line': '#29354C',
    'text': '#F3F5FF', 'muted': '#8996B2', 'primary': '#8868FF',
    'blue': '#38C9FF', 'success': '#49E3BE', 'error': '#FF6D94'
}

STYLES = """
* {font-family: 'Inter Tight', 'Segoe UI'; color: #F3F5FF; font-size: 13px;}
QWidget#background {background: transparent;}
QFrame#windowShell {background: #0C1120; border: 1px solid #29354C; border-radius: 23px;}
QFrame#header {background: #0D1424; border-top-left-radius: 22px; border-top-right-radius: 22px; border-bottom: 1px solid #26324B;}
QFrame#sidebar {background: #0D1324; border-bottom-left-radius: 22px; border-right: 1px solid #26324B;}
QWidget#page {background: transparent;}
QFrame#card {background: #121A2D; border: 1px solid #29354C; border-radius: 21px;}
QFrame#cardGlow {background: #161D37; border: 1px solid #5549AC; border-radius: 22px;}
QFrame#smallCard {background: #172137; border: 1px solid #273652; border-radius: 15px;}
QFrame#uploadZone {background: #141D35; border: 1px dashed #6559B3; border-radius: 19px;}
QLabel#muted {color: #8996B2;}
QLabel#micro {font-size: 11px; color: #8493B5; letter-spacing: 1px; font-weight: 700;}
QLabel#heading {font-size: 27px; font-weight: 800;}
QLabel#cardHeading {font-size: 17px; font-weight: 700;}
QLabel#badge {color: #A9DCFF; background: #1C3251; border-radius: 11px; padding: 5px 10px; font-size: 11px; font-weight: 700;}
QLabel#successBadge {color: #30a46c; background: #153D3D; border-radius: 11px; padding: 5px 10px; font-weight: 700;}
QPushButton {border: none; border-radius: 14px; background: #212C45; padding: 11px 16px; font-weight: 650;}
QPushButton:hover {background: #344360;}
QPushButton:disabled {color: #6E788F; background: #1A2233;}
QPushButton#primary {border-radius: 17px; padding: 15px 25px; background: #8361FA; font-size: 15px; font-weight: 800;}
QPushButton#primary:hover {background: #9F80FF;}
QPushButton#primary:disabled {background: #6F36EA; color: #FFFFFF; border: 2px solid #39DDFF; font-weight: 850;}
QPushButton#primary[working="true"] {background: #7038ED; color: #FFFFFF; border: 2px solid #3CE1FF;}
QPushButton#secondary {border: 1px solid #3F5070; background: #192238; border-radius: 15px;}
QPushButton#secondary:hover {border-color: #9C89FF; background: #293354;}
QPushButton#circle {border-radius: 19px; min-width: 38px; max-width: 38px; min-height: 38px; max-height: 38px; background: #202A42; padding: 0; font-size: 18px;}
QPushButton#circle:hover {background: #373A6E;}
QPushButton#close {border-radius: 19px; min-width: 38px; max-width: 38px; min-height: 38px; max-height: 38px; background: #202A42; padding: 0; font-size: 18px;}
QPushButton#close:hover {background: #B83260;}
QPushButton#nav {background: transparent; color: #A3B0CF; text-align: left; border-radius: 13px; padding: 13px 16px;}
QPushButton#nav:hover {background: #1E2840; color: white;}
QPushButton#nav:checked {background: #27254B; color: #E4DFFF; border-left: 3px solid #9274FF;}
QLineEdit, QComboBox, QDoubleSpinBox {background: #0E172B; color: #F2F5FF; border: 1px solid #34415C; border-radius: 12px; padding: 10px 12px; selection-background-color: #8063EF;}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {border: 1px solid #9479FF;}
QComboBox QAbstractItemView {background: #18243A; selection-background-color: #6044BA;}
QCheckBox {spacing: 10px; color: #C4CEE5;}
QCheckBox::indicator {width: 18px; height: 18px; border: 1px solid #536587; border-radius: 6px; background: #101A30;}
QCheckBox::indicator:checked {background: #8868FF; border-color: #8868FF;}
QTextEdit {background: #0B1222; border: 1px solid #2B3954; border-radius: 15px; color: #B9C9E3; padding: 12px; font-family: Consolas; font-size: 12px;}
QProgressBar {border: none; background: #222B43; border-radius: 4px; max-height: 7px; min-height: 7px; text-align: center;}
QProgressBar::chunk {border-radius: 4px; background: #9272FF;}
QScrollArea {border: none; background: transparent;}
QScrollBar:vertical {width: 8px; background: transparent;}
QScrollBar::handle:vertical {background: #394667; border-radius: 4px;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height: 0;}
QTableWidget {background: #10182B; border: 1px solid #30415D; border-radius: 12px; alternate-background-color: #152035; gridline-color: #2C3B55; selection-background-color: #56469F;}
QHeaderView::section {background: #1C2842; border: none; padding: 10px; font-weight: 700;}
QDialog {background: #0C1120;}
"""


def label(text, kind=None, wrap=False):
    x = QLabel(text)
    if kind: x.setObjectName(kind)
    x.setWordWrap(wrap)
    return x


def vertical(parent=None, space=12, margins=(0, 0, 0, 0)):
    l = QVBoxLayout(parent)
    l.setContentsMargins(*margins)
    l.setSpacing(space)
    return l


def horizontal(parent=None, space=12, margins=(0, 0, 0, 0)):
    l = QHBoxLayout(parent)
    l.setContentsMargins(*margins)
    l.setSpacing(space)
    return l


def card(glow=False):
    x=GlassSurface()
    x.setObjectName('cardGlow' if glow else 'card')
    return x


def btn(text, style='secondary', handler=None):
    b=AnimatedButton(text)
    b.setObjectName(style)
    b.setCursor(Qt.PointingHandCursor)
    if handler: b.clicked.connect(handler)
    return b


class TitleBar(QFrame):
    def __init__(self, host, caption='TikTok Factory'):
        super().__init__()
        self.host = host
        self._start = None
        self.setObjectName('header')
        self.setFixedHeight(75)
        l=horizontal(self, 12, (22, 0, 21, 0))
        logo=QLabel()
        logo_path=Path(__file__).resolve().parent / 'assets' / 'app_icon.png'
        if logo_path.is_file():
            from PySide6.QtGui import QPixmap
            logo.setPixmap(QPixmap(str(logo_path)).scaled(38,38,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        else:
            logo.setText('✦')
            logo.setStyleSheet('color: #AC87FF; font-size: 27px; font-weight: 900;')
        l.addWidget(logo)
        block=QWidget(); cols=vertical(block, 2)
        a=label(caption); a.setStyleSheet('font-size: 14px; font-weight: 800;')
        b=label('ЛОКАЛЬНАЯ СТУДИЯ', 'micro')
        cols.addWidget(a); cols.addWidget(b)
        l.addWidget(block)
        l.addStretch()
        self.status=label('●  Готов к работе')
        self.status.setStyleSheet('font-size: 12px; color: #30a46c;')
        l.addWidget(self.status)
        l.addSpacing(16)
        for symbol,action,name in [('−',host.showMinimized,'circle'),('□',self.toggle_max,'circle'),('×',host.close,'close')]:
            b=btn(symbol,name,action)
            b.setToolTip({'−':'Свернуть','□':'Развернуть','×':'Закрыть'}[symbol])
            l.addWidget(b)

    def toggle_max(self):
        self.host.showNormal() if self.host.isMaximized() else self.host.showMaximized()

    def mousePressEvent(self, event):
        if event.button()==Qt.LeftButton:
            self._start=event.globalPosition().toPoint()-self.host.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if self._start is not None and event.buttons()&Qt.LeftButton and not self.host.isMaximized():
            self.host.move(event.globalPosition().toPoint()-self._start)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        self._start=None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.LeftButton:self.toggle_max()
        super().mouseDoubleClickEvent(event)


class DropZone(GlassSurface):
    chosen=Signal(str)
    def __init__(self,library=None):
        super().__init__();self.setObjectName('songStrip');self.setAcceptDrops(True);self.setMinimumHeight(102)
        self.player=QMediaPlayer(self) if QMediaPlayer else None;self.audio_path=''
        if self.player:
            self.output=QAudioOutput(self);self.output.setVolume(.6);self.player.setAudioOutput(self.output)
            self.player.positionChanged.connect(self.update_position);self.player.durationChanged.connect(self.update_position);self.player.playbackStateChanged.connect(self.update_play)
        l=horizontal(self,13,(16,12,16,12))
        self.play=btn('▶','songPlay',self.toggle);self.play.setFixedSize(48,48);self.play.setEnabled(False);self.play.setToolTip('Прослушать песню');l.addWidget(self.play)
        box=vertical(space=4);self.title=label('Выбери песню','cardHeading');self.title.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.sub=label('Перетащи аудио или выбери файл','muted');self.sub.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        box.addWidget(self.title);box.addWidget(self.sub);l.addLayout(box,2)
        self.wave=AudioWave(self);self.wave.seek.connect(self.seek);l.addWidget(self.wave,2)
        self.library=btn('Из библиотеки','secondary',library);l.addWidget(self.library)
        choose=btn('','secondary',self.pick);choose.setIcon(icon('plus','#a78ebc',20));choose.setFixedSize(40,40);choose.setToolTip('Выбрать аудиофайл');l.addWidget(choose)
    def set_track(self,path,title=None):
        self.audio_path=str(path);self.title.setText(Path(title or path).stem);self.title.setToolTip(str(path));self.sub.setText('Готово к монтажу')
        if self.player:
            self.player.stop();self.player.setSource(QUrl.fromLocalFile(str(path)));self.play.setEnabled(True)
        self.wave.load(path)
    def toggle(self):
        if not self.player or not self.audio_path:return
        if self.player.playbackState()==QMediaPlayer.PlayingState:self.player.pause()
        else:self.player.play()
    def update_play(self,*_):
        if self.player:self.play.setText('Ⅱ' if self.player.playbackState()==QMediaPlayer.PlayingState else '▶')
    def update_position(self,*_):
        if not self.player:return
        dur=self.player.duration();pos=self.player.position();self.wave.set_fraction(pos/dur if dur else 0)
        if dur>0:
            clock=lambda n:f'{n//60000:02d}:{(n//1000)%60:02d}'
            self.sub.setText(clock(pos)+' / '+clock(dur))
    def seek(self,f):
        if self.player and self.player.duration()>0:self.player.setPosition(round(self.player.duration()*f))
    def pick(self):
        p,_=QFileDialog.getOpenFileName(self,'Выбрать песню','','Аудио (*.mp3 *.wav *.m4a *.flac *.ogg);;Все файлы (*)')
        if p:self.chosen.emit(p)
    def dragEnterEvent(self,event:QDragEnterEvent):
        if event.mimeData().hasUrls() and any(x.isLocalFile() for x in event.mimeData().urls()):event.acceptProposedAction()
    def dropEvent(self,event:QDropEvent):
        for u in event.mimeData().urls():
            p=u.toLocalFile()
            if Path(p).suffix.lower() in ('.mp3','.wav','.m4a','.flac','.ogg'):
                self.chosen.emit(p);event.acceptProposedAction();return


class RenderWorker(QThread):
    update=Signal(str)
    result=Signal(object,object)
    failed=Signal(str)
    def __init__(self,audio,settings,counts):
        super().__init__()
        self.audio=audio
        self.settings=settings.copy()
        self.counts=counts.copy()
    def run(self):
        try:
            s=self.settings
            project,info=render_batch(self.audio,s,self.counts,progress=self.update.emit)
            self.result.emit(project,info)
        except Exception as exc:
            report_exception(exc, 'Ошибка сборки проекта')
            self.failed.emit(f'{exc}\n\nПодробности: {LOG_FILE}')


class LoginWorker(QThread):
    done=Signal(str)
    def run(self):
        try:
            from pinterest_source import login_once
            login_once()
            self.done.emit('Окно входа закрыто. Если вход выполнен, сессия сохранена.')
        except Exception as exc:
            report_exception(exc, 'Ошибка Pinterest')
            self.done.emit('Ошибка авторизации: '+str(exc))


class UpdateWorker(QThread):
    progress=Signal(int,int)
    def __init__(self,mode='check',release=None):
        super().__init__()
        self.mode=mode
        self.release=release
        self.result=None;self.error=None
    def run(self):
        try:
            if self.mode=='check':self.result=check_release()
            else:self.result=str(download_installer(self.release,self.progress.emit))
        except Exception as exc:
            report_exception(exc,'Ошибка обновления')
            self.error=str(exc)


class ExportWorker(QThread):
    ready=Signal(object)
    update=Signal(str)
    def __init__(self,projects,settings):
        super().__init__();self.projects=list(projects);self.settings=dict(settings)
    def run(self):
        renderer=render_batch_background
        try:self.ready.emit(renderer(self.projects,self.settings,self.update.emit))
        except Exception as exc:
            report_exception(exc,'Ошибка экспорта')
            self.ready.emit({'rows':[],'error':str(exc),'remaining':self.projects})

class DeliveryBatchWorker(QThread):
    ready=Signal(object)
    update=Signal(str)
    def __init__(self,rows,token,chats,settings,production_seconds=None):
        super().__init__();self.rows=rows;self.token=token;self.chats=chats;self.settings=dict(settings);self.production_seconds=production_seconds
    def run(self):
        from telegram_delivery import batch_report,send_batch_report
        from datetime import datetime
        batch=datetime.now().strftime('%d%m-%H%M%S')+'-'+uuid.uuid4().hex[:4]
        ids=chat_ids(self.chats);states={cid:[] for cid in ids}
        results=[]
        try:
            for row in self.rows:
                self.update.emit('Отгрузка: '+row['song'])
                try:
                    if file_digest(row['path'])!=row.get('export_sha256'):raise ValueError('MP4 изменён после экспорта.')
                    if row.get('engine','').endswith('-direct-original_mp3'):raise ValueError('Повторно экспортируй ролик с AAC.')
                    verify_mp4(row['path'],row['duration'],row.get('fps',30))
                    result=send_export(self.token,self.chats,row['path'],self.settings,row['account'],row['song'],self.update.emit,row.get('exported_at'),batch)
                    results.extend(row['song']+' · '+cid+': '+state for cid,state in result)
                    by_chat=dict(result)
                    for cid in ids:states[cid].append(by_chat.get(cid,'Нет подтверждения'))
                except Exception:
                    results.append(row['song']+': не удалось подтвердить или отправить MP4')
                    for cid in ids:states[cid].append('Нет подтверждения')
            for cid in ids:
                # Don't send repeated summaries for a batch containing only already-delivered files.
                if not any(s=='Отправлено' for s in states[cid]):continue
                try:send_batch_report(self.token,cid,batch_report(self.settings,self.rows,states[cid],batch,self.production_seconds))
                except Exception:results.append(cid+': итоговый отчёт не подтверждён. MP4 повторно не отправляются.')
        finally:self.token=''
        self.ready.emit(results)

class TelegramWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    update=Signal(str)
    def __init__(self,mode,token,chats='',path='',settings=None,account='1',song=''):
        super().__init__()
        self.mode=mode;self.token=token;self.chats=chats;self.path=path
        self.settings=settings or {};self.account=account;self.song=song
    def run(self):
        try:
            if self.mode=='discover':result=discover_telegram(self.token)
            else:result=send_export(self.token,self.chats,self.path,self.settings,self.account,self.song,self.update.emit)
            self.ready.emit(result)
        except Exception as exc:
            from telegram_delivery import TelegramError
            # Never pass untrusted exceptions containing a Bot API URL to the log.
            self.failed.emit(str(exc) if isinstance(exc,TelegramError) else 'Ошибка локальной отправки. Проверь файл, доступ к сети и настройки.')
        finally:self.token=''


class AlignmentWorker(QThread):
    ready=Signal(object)
    failed=Signal(str)
    update=Signal(str)
    def __init__(self,audio,rows):
        super().__init__()
        self.audio=audio
        self.rows=rows
    def run(self):
        try:
            self.ready.emit(align_existing(self.audio,self.rows,progress=self.update.emit))
        except Exception as exc:
            report_exception(exc,'Ошибка выравнивания WhisperX')
            self.failed.emit(str(exc))


class SubtitleDialog(QDialog):
    def __init__(self,parent,project=None):
        super().__init__(parent)
        self.setWindowTitle('Редактор субтитров')
        self.resize(970,680)
        icon_path=Path(__file__).resolve().parent / 'assets' / 'app_icon.ico'
        if icon_path.is_file():self.setWindowIcon(QIcon(str(icon_path)))
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground,True)
        self.rows=[]
        self.project=None
        self.audio_source=None
        self.alignment_worker=None
        self.audio_player=None
        self.audio_output=None
        if QMediaPlayer is not None:
            self.audio_player=QMediaPlayer(self)
            self.audio_output=QAudioOutput(self)
            self.audio_player.setAudioOutput(self.audio_output)
            self.audio_output.setVolume(0.6)
            self.audio_player.positionChanged.connect(self._audio_position)
        outer=vertical(self,0,(9,9,9,9))
        shell=QFrame();shell.setObjectName('windowShell')
        outer.addWidget(shell)
        container=vertical(shell,0,(0,0,0,0))
        container.addWidget(TitleBar(self,'Редактор субтитров'))
        body=QWidget();body.setObjectName('page')
        container.addWidget(body,1)
        l=vertical(body,10,(20,12,20,12))
        header=horizontal(space=10)
        title=label('Редактор текста','hero')
        header.addWidget(title);header.addStretch()
        header.addWidget(btn('Открыть проект','secondary',self.browse))
        save_library=btn('В библиотеку','quiet',self.import_capcut);save_library.setToolTip('Сохранить текст песни в библиотеке');header.addWidget(save_library)
        l.addLayout(header)
        self.pathlabel=label('Открой проект, чтобы начать','muted',True)
        l.addWidget(self.pathlabel)
        self.table=PhraseTable(0,3)
        self.table.setObjectName('phrases');self.table.setHorizontalHeaderLabels(['Начало','Конец','Фраза']);self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        self.table.setColumnWidth(0,95);self.table.setColumnWidth(1,95)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(43)
        self.table.setToolTip('Дважды нажми на ячейку, чтобы изменить текст или время')
        self.table.setShowGrid(False);self.table.setAlternatingRowColors(True);self.table.verticalHeader().setDefaultSectionSize(46)
        split=horizontal(space=12);split.addWidget(self.table,1)
        side=QWidget();side.setObjectName('page');side.setFixedWidth(184);pv=vertical(side,6,(5,0,5,0));pv.setAlignment(Qt.AlignTop);pv.addWidget(label('Предпросмотр','cardHeading'))
        self.preview_account=QComboBox()
        for key in ('1','2','3','4'):self.preview_account.addItem(account_name(SETTINGS,key),key)
        pv.addWidget(self.preview_account);self.preview=PhrasePreview(150);pv.addWidget(self.preview,0,Qt.AlignHCenter);pv.addStretch()
        split.addWidget(side);l.addLayout(split,1)
        editor_actions=horizontal(space=7)
        add=btn('','iconAction',self.add_subtitle);add.setIcon(icon('plus','#ffffff',20));add.setFixedSize(38,38);add.setToolTip('Добавить фразу');add.setAccessibleName('Добавить фразу');editor_actions.addWidget(add)
        editor_actions.addWidget(btn('Дублировать','quiet',self.duplicate_subtitle))
        editor_actions.addWidget(btn('Удалить','quiet',self.delete_subtitle))
        editor_actions.addStretch()
        l.addLayout(editor_actions)
        self.wave=WaveformTimeline(self)
        l.addWidget(timeline_panel(self.wave))
        self.preview_account.currentIndexChanged.connect(self.update_preview)
        self.wave.seekRequested.connect(self.seek_audio)
        self.wave.subtitleSelected.connect(self.table.selectRow)
        self.wave.subtitleEdited.connect(self._wave_timing_changed)
        playback=horizontal(space=9)
        self.play_btn=btn('▶  Прослушать','primary',self.toggle_audio)
        self.play_btn.setEnabled(self.audio_player is not None)
        playback.addWidget(self.play_btn)
        self.play_label=label('00:00 / 00:00','muted')
        playback.addWidget(self.play_label)
        playback.addStretch()
        self.align_btn=btn('Уточнить тайминги','secondary',self.align_subtitles);self.align_btn.setToolTip('Уточнить время фраз с помощью WhisperX')
        playback.addWidget(self.align_btn)
        l.addLayout(playback)
        self.library_badge=label('Исправления сохраняются в библиотеке песен','muted')
        self.library_badge.hide();l.addWidget(self.library_badge)
        self.table.itemSelectionChanged.connect(self.update_preview)
        self.table.itemChanged.connect(self.update_preview)
        controls=horizontal(space=10)
        controls.addWidget(label('Сдвиг всех фраз, сек.','muted'))
        self.shift=QDoubleSpinBox();self.shift.setRange(-5,5);self.shift.setSingleStep(.05)
        self.shift.setDecimals(2);self.shift.setValue(.20)
        controls.addWidget(self.shift)
        controls.addWidget(btn('Сдвинуть', 'secondary', self.shift_all))
        controls.addStretch()
        controls.addWidget(btn('Сохранить','primary',self.save))
        l.addLayout(controls)
        note=label('Запятые в конце фраз удаляются автоматически. Изменяется только текстовая дорожка.','muted',True)
        note.hide();l.addWidget(note)
        self.space_playback=SpacePlayback(self,self.toggle_audio)
        self.play_btn.setToolTip('Воспроизведение / пауза · Пробел')
        if project:self.open_project(Path(project))

    def browse(self):
        p=QFileDialog.getExistingDirectory(self,'Папка проекта')
        if p:self.open_project(Path(p))

    def open_project(self,project):
        try: rows,_=_project_data(project)
        except Exception as e: QMessageBox.warning(self,'Не удалось открыть проект',str(e));return
        self.rows=rows;self.project=project
        try:
            account=str(json.loads((Path(project)/'AutoAssets'/'sources.json').read_text(encoding='utf-8')).get('account','1'))
            ix=self.preview_account.findData(account)
            if ix>=0:self.preview_account.setCurrentIndex(ix)
        except (OSError,ValueError):pass
        self.pathlabel.setText(str(project))
        self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,v in enumerate((f"{row['start']:.3f}",f"{row['end']:.3f}",row['text'])):
                self.table.setItem(i,j,QTableWidgetItem(v))
        if rows:self.table.selectRow(0)
        try:
            self.audio_source=project_song(project)
            from builder import media_info
            duration=media_info(self.audio_source,'audio')['duration']/1_000_000
            self.wave.set_audio(waveform_peaks(self.audio_source),duration)
            if self.audio_player:
                self.audio_player.stop()
                self.audio_player.setSource(QUrl.fromLocalFile(str(self.audio_source)))
            rec=SongLibrary().load(self.audio_source)
            self.library_badge.setText('✓  Исправленные субтитры уже сохранены' if rec and rec['verified'] else
                                       'Черновик — правки сохранятся после нажатия «Сохранить»')
        except Exception as exc:
            self.audio_source=None
            self.library_badge.setText('Волна недоступна: '+str(exc)[:130])
        self.update_preview()

    def update_preview(self,*_):
        r=self.table.currentRow()
        text=clean_caption(self.table.item(r,2).text()) if r>=0 and self.table.item(r,2) else ''
        self.preview.set_phrase(text,self.preview_account.currentData() or '1')
        self.wave.set_captions(self._current_rows())
        self.wave.set_selected(r)

    def _current_rows(self):
        rows=[]
        for i in range(self.table.rowCount()):
            try:
                rows.append({'start':float(self.table.item(i,0).text().replace(',','.')),
                             'end':float(self.table.item(i,1).text().replace(',','.')),
                             'text':self.table.item(i,2).text(),'table_index':i})
            except (AttributeError,ValueError):
                continue
        return rows

    def _wave_timing_changed(self,index,start,end):
        if index<0 or index>=self.table.rowCount():return
        self.table.blockSignals(True)
        self.table.item(index,0).setText(f'{start:.3f}')
        self.table.item(index,1).setText(f'{end:.3f}')
        self.table.blockSignals(False)

    def seek_audio(self,seconds):
        if self.audio_player:
            self.audio_player.setPosition(round(seconds*1000))
        self.wave.set_position(seconds)

    def _audio_position(self,position):
        secs=position/1000
        self.wave.set_position(secs)
        dur=self.wave.duration
        self.play_label.setText(f'{int(secs//60):02d}:{secs%60:04.1f} / {int(dur//60):02d}:{dur%60:04.1f}')
        active=next((r for r in self.wave.rows if r['start']<=secs<r['end']),None)
        self.preview.set_phrase(clean_caption(active['text']) if active else '',self.preview_account.currentData() or '1')

    def toggle_audio(self):
        if not self.audio_player or not self.audio_source:return
        if self.audio_player.playbackState()==QMediaPlayer.PlayingState:
            self.audio_player.pause()
            self.play_btn.setText('▶  Прослушать')
        else:
            self.audio_player.play()
            self.play_btn.setText('Ⅱ  Пауза')

    def import_capcut(self):
        if self.project is None:
            return self.browse()
        if QMessageBox.question(self,'Сохранить текст из проекта?',
             'Все слова и таймкоды из текущего проекта '
             'будут сохранены как проверенная версия песни. Продолжить?')!=QMessageBox.Yes:return
        try:
            count,_=import_project_corrections(self.project)
        except Exception as exc:
            QMessageBox.warning(self,'Ошибка импорта',str(exc));return
        self.open_project(self.project)
        QMessageBox.information(self,'Библиотека песен',
            f'Сохранено {count} фраз. Для следующего ролика с этой песней они загрузятся автоматически.')

    def align_subtitles(self):
        if not self.audio_source:
            QMessageBox.warning(self,'Нет музыки','В проекте отсутствует исходная песня.');return
        if self.alignment_worker and self.alignment_worker.isRunning():return
        rows=self._current_rows()
        if not rows:return
        if QMessageBox.question(self,'Уточнить тайминги?',
              'WhisperX предложит новые временные границы для существующего текста. '
              'Слова не изменятся. Результат можно проверить перед сохранением.')!=QMessageBox.Yes:return
        self.align_btn.setEnabled(False)
        self.align_btn.setText('◌  Выравниваю…')
        self.alignment_worker=AlignmentWorker(self.audio_source,rows)
        self.alignment_worker.update.connect(self.library_badge.setText)
        self.alignment_worker.ready.connect(self._alignment_ready)
        self.alignment_worker.failed.connect(self._alignment_failed)
        self.alignment_worker.finished.connect(self._alignment_finished)
        self.alignment_worker.start()

    def _alignment_ready(self, rows):
        self.table.blockSignals(True)
        for i,(a,b,_) in enumerate(rows):
            if i<self.table.rowCount():
                self.table.item(i,0).setText(f'{a/1_000_000:.3f}')
                self.table.item(i,1).setText(f'{b/1_000_000:.3f}')
        self.table.blockSignals(False)
        self.update_preview()
        self.library_badge.setText('Временные границы обновлены. Проверь и нажми «Сохранить в проект».')

    def _alignment_failed(self,message):
        QMessageBox.warning(self,'Выравнивание недоступно',message)

    def _alignment_finished(self):
        self.align_btn.setEnabled(True)
        self.align_btn.setText('◷  Уточнить тайминги (WhisperX)')

    def add_subtitle(self):
        last_end=0.0
        for i in range(self.table.rowCount()):
            try:last_end=max(last_end,float(self.table.item(i,1).text().replace(',','.')))
            except (ValueError,AttributeError):pass
        self._append_row({'id':str(uuid.uuid4()).upper(), 'start':last_end+0.05,
                          'end':last_end+1.25, 'text':'Новый субтитр'})

    def duplicate_subtitle(self):
        row=self.table.currentRow()
        if row<0:return self.add_subtitle()
        txt=self.table.item(row,2).text() if self.table.item(row,2) else 'Новый субтитр'
        self.add_subtitle()
        self.table.item(self.table.rowCount()-1,2).setText(txt)

    def delete_subtitle(self):
        row=self.table.currentRow()
        if row<0:return
        self.table.removeRow(row)
        self.rows.pop(row)
        if self.table.rowCount():self.table.selectRow(min(row,self.table.rowCount()-1))
        self.update_preview()

    def _append_row(self,row):
        i=self.table.rowCount()
        self.rows.append(row)
        self.table.insertRow(i)
        for j,v in enumerate((f"{row['start']:.3f}",f"{row['end']:.3f}",row['text'])):
            self.table.setItem(i,j,QTableWidgetItem(v))
        self.table.selectRow(i)
        self.table.scrollToBottom()
        self.table.editItem(self.table.item(i,2))

    def shift_all(self):
        delta=self.shift.value()
        if not self.rows:return
        for i in range(self.table.rowCount()):
            for col in (0,1):
                item=self.table.item(i,col)
                try: val=float(item.text().replace(',','.'))+delta
                except Exception:continue
                item.setText(f'{val:.3f}')

    def closeEvent(self,event):
        if self.alignment_worker and self.alignment_worker.isRunning():
            QMessageBox.information(self,'Выравнивание','Дождись окончания синхронизации, прежде чем закрывать редактор.')
            event.ignore()
            return
        if self.audio_player:self.audio_player.stop()
        event.accept()

    def save(self):
        if self.project is None:return self.browse()
        values=[]
        try:
            for i,row in enumerate(self.rows):
                start=float(self.table.item(i,0).text().replace(',','.'))
                end=float(self.table.item(i,1).text().replace(',','.'))
                words=clean_caption(self.table.item(i,2).text())
                self.table.item(i,2).setText(words)
                values.append({**row,'start':start,'end':end,'text':words})
        except (ValueError,AttributeError):
            QMessageBox.warning(self,'Ошибка','Проверь текст и время всех строк.');return
        if QMessageBox.question(self,'Сохранить изменения?',
              'Сохранить изменения субтитров?') != QMessageBox.Yes:return
        try: count=apply_changes(self.project,values)
        except Exception as e: QMessageBox.critical(self,'Ошибка сохранения',str(e));return
        QMessageBox.information(self,'Сохранено',f'Текстовые блоки сохранены в {count} файлах проекта.')
        # Reload stable IDs generated by the writer, so newly added captions
        # can be edited and saved again without duplicating their materials.
        self.open_project(self.project)


class ManualSongDialog(QDialog):
    """An audio-synchronized human editor for the local verified-song library."""
    def __init__(self,parent,audio=None):
        super().__init__(parent)
        self.setWindowTitle('Добавить песню вручную')
        self.resize(990,785)
        self.setMinimumSize(850,680)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground,True)
        self.library=SongLibrary()
        self.song=None
        self.duration_us=0
        self.player=QMediaPlayer(self) if QMediaPlayer else None
        if self.player:
            self.output=QAudioOutput(self)
            self.output.setVolume(.6)
            self.player.setAudioOutput(self.output)
            self.player.positionChanged.connect(self.show_position)
        shellpad=vertical(self,0,(9,9,9,9))
        shell=QFrame();shell.setObjectName('windowShell');shellpad.addWidget(shell)
        base=vertical(shell,0,(0,0,0,0))
        base.addWidget(TitleBar(self,'Добавление песни · без Whisper'))
        page=QWidget();page.setObjectName('page');base.addWidget(page,1)
        layout=vertical(page,8,(20,12,20,12))
        h=horizontal(space=10)
        h.addWidget(label('Разметим новую песню','heading'));h.addStretch()
        h.addWidget(btn('Выбрать MP3','secondary',self.choose))
        layout.addLayout(h)
        self.filename=label('Нужно выбрать аудиофайл. Он остаётся на компьютере.','muted',True)
        layout.addWidget(self.filename)
        layout.addWidget(label('Вставь текст: одна строка — один субтитр. Или загрузи готовый SRT.','muted',True))
        self.lyrics=QTextEdit();self.lyrics.setFixedHeight(76)
        self.lyrics.setPlaceholderText('Первая фраза\nВторая фраза\nТретья фраза')
        layout.addWidget(self.lyrics)
        h=horizontal(space=8)
        h.addWidget(btn('Разметить примерно','secondary',self.distribute))
        h.addWidget(btn('Импортировать SRT','secondary',self.from_srt))
        h.addWidget(btn('Разметка под музыку','secondary',self.start_tap))
        h.addStretch();layout.addLayout(h)
        self.hint=label('Начальные таймкоды ПРИБЛИЗИТЕЛЬНЫЕ. Обязательно проверь их по звуку.','muted',True)
        layout.addWidget(self.hint)
        self.table=PhraseTable(0,3)
        self.table.setObjectName('phrases');self.table.setHorizontalHeaderLabels(['Начало','Конец','Фраза']);self.table.verticalHeader().hide()
        self.table.setColumnWidth(0,95);self.table.setColumnWidth(1,95)
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False);self.table.setAlternatingRowColors(True);self.table.verticalHeader().setDefaultSectionSize(46)
        split=horizontal(space=12);split.addWidget(self.table,1)
        side=QWidget();side.setObjectName('page');side.setFixedWidth(184);pv=vertical(side,6,(5,0,5,0));pv.setAlignment(Qt.AlignTop);pv.addWidget(label('Предпросмотр','cardHeading'))
        self.preview_account=QComboBox()
        for key in ('1','2','3','4'):self.preview_account.addItem(account_name(SETTINGS,key),key)
        pv.addWidget(self.preview_account);self.preview=PhrasePreview(150);pv.addWidget(self.preview,0,Qt.AlignHCenter);pv.addStretch()
        split.addWidget(side);layout.addLayout(split,1)
        actions=horizontal(space=8)
        actions.addWidget(btn('＋ Фраза','secondary',self.add_row))
        actions.addWidget(btn('− Удалить','secondary',self.delete_row))
        actions.addWidget(btn('Начало = курсор','secondary',lambda:self.mark(0)))
        actions.addWidget(btn('Конец = курсор','secondary',lambda:self.mark(1)))
        actions.addWidget(btn('Следующая фраза (Enter)','secondary',self.tap))
        actions.addStretch();layout.addLayout(actions)
        self.wave=WaveformTimeline(self);layout.addWidget(timeline_panel(self.wave))
        self.preview_account.currentIndexChanged.connect(self.redraw)
        self.wave.seekRequested.connect(self.seek)
        self.wave.subtitleSelected.connect(self.table.selectRow)
        self.wave.subtitleEdited.connect(self.wave_changed)
        h=horizontal(space=8)
        self.play_button=btn('▶ Слушать','primary',self.play_pause)
        self.play_button.setEnabled(self.player is not None)
        h.addWidget(self.play_button)
        self.time_label=label('00:00 / 00:00','muted');h.addWidget(self.time_label)
        h.addStretch()
        h.addWidget(btn('✓ Сохранить в библиотеку','primary',self.save))
        layout.addLayout(h)
        self.table.itemChanged.connect(self.redraw)
        self.table.itemSelectionChanged.connect(self.redraw)
        self.tap_lines=[];self.tap_times=[]
        from PySide6.QtGui import QShortcut,QKeySequence
        self.tap_shortcut=QShortcut(QKeySequence('Return'),self)
        self.tap_shortcut.setEnabled(False);self.tap_shortcut.activated.connect(self.tap)
        self.space_playback=SpacePlayback(self,self.play_pause)
        self.play_button.setToolTip('Воспроизведение / пауза · Пробел')
        if audio and Path(audio).is_file():self.load_song(Path(audio))

    def start_tap(self):
        if not self.song or not self.player:return
        lines=[clean_caption(t) for t in self.lyrics.toPlainText().splitlines() if clean_caption(t)]
        if not lines:
            QMessageBox.information(self,'Текст','Вставь слова построчно.');return
        if QMessageBox.question(self,'Разметить под музыку?','Нажимай Enter в начале каждой фразы. Старая разметка заменится только после завершения всех фраз.')!=QMessageBox.Yes:return
        self.tap_lines=lines;self.tap_times=[]
        self.player.setPosition(0);self.tap_shortcut.setEnabled(True);self.hint.setText('Enter: '+lines[0]);self.player.play()

    def tap(self):
        if not self.tap_lines or not self.player:return
        pos=int(self.player.position()*1000)
        if self.tap_times and pos-self.tap_times[-1]<100_000:return
        if pos>=self.duration_us:return
        self.tap_times.append(pos)
        if len(self.tap_times)<len(self.tap_lines):
            self.hint.setText('Enter: '+self.tap_lines[len(self.tap_times)]);return
        self.player.pause();self.tap_shortcut.setEnabled(False)
        self.set_rows([(a,b,t) for a,b,t in zip(self.tap_times,self.tap_times[1:]+[self.duration_us],self.tap_lines)])
        self.tap_lines=[];self.tap_times=[]
        self.hint.setText('Разметка записана. Уточни границы фраз.')

    def choose(self):
        chosen,_=QFileDialog.getOpenFileName(self,'Выбери песню','',
            'Аудио (*.mp3 *.wav *.m4a *.flac *.ogg);;Все файлы (*)')
        if chosen:self.load_song(Path(chosen))

    def load_song(self,path):
        try:
            from builder import media_info
            duration=int(media_info(path,'audio')['duration'])
            if duration<=0 or duration>180_000_000:
                raise ValueError('Поддерживаются песни длительностью до 3 минут.')
            existing=self.library.load(path)
        except Exception as exc:
            QMessageBox.warning(self,'Не удалось открыть песню',str(exc));return
        self.song=Path(path)
        self.duration_us=duration
        self.filename.setText(f'{path.name} · {duration/1_000_000:.1f} сек')
        try:self.wave.set_audio(waveform_peaks(path),duration/1_000_000)
        except Exception:self.wave.set_audio([.02]*300,duration/1_000_000)
        if self.player:
            self.player.stop()
            self.player.setSource(QUrl.fromLocalFile(str(path)))
        if existing and existing.get('rows'):
            self.set_rows(existing['rows'])
            self.lyrics.setPlainText('\n'.join(t for _,_,t in existing['rows']))
            self.hint.setText('Найдены сохранённые фразы. Исправь текст или время, затем сохрани.')
        else:
            self.set_rows([]);self.lyrics.clear()
        self.time_label.setText(f'0.0 / {duration/1_000_000:.1f} сек')

    def set_rows(self,rows):
        self.table.blockSignals(True)
        try:
            self.table.setRowCount(len(rows))
            for i,(start,end,words) in enumerate(rows):
                for col,value in enumerate((f'{start/1_000_000:.3f}',f'{end/1_000_000:.3f}',words)):
                    self.table.setItem(i,col,QTableWidgetItem(value))
        finally:self.table.blockSignals(False)
        if rows:self.table.selectRow(0)
        self.redraw()

    def distribute(self):
        if not self.song:
            QMessageBox.warning(self,'Нет песни','Сначала выбери MP3.');return
        from manual_lyrics import text_to_draft_rows
        try:rows=text_to_draft_rows(self.lyrics.toPlainText(),self.duration_us)
        except ValueError as exc:
            QMessageBox.warning(self,'Ошибка текста',str(exc));return
        if self.table.rowCount() and QMessageBox.question(self,'Сбросить таймкоды?',
            'Текущие интервалы будут заменены приблизительной разметкой. Продолжить?')!=QMessageBox.Yes:return
        self.set_rows(rows)
        self.hint.setText('ВНИМАНИЕ: время распределено примерно, а не по вокалу. Подстрой границы на волне.')

    def from_srt(self):
        if not self.song:
            QMessageBox.warning(self,'Нет песни','Сначала выбери MP3.');return
        path,_=QFileDialog.getOpenFileName(self,'Выбери готовые субтитры','','SRT (*.srt)')
        if not path:return
        from manual_lyrics import import_srt_rows
        try:rows=import_srt_rows(Path(path),self.duration_us)
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,'Некорректный SRT',str(exc));return
        self.set_rows(rows)
        self.lyrics.setPlainText('\n'.join(t for _,_,t in rows))
        self.hint.setText('SRT импортирован с таймкодами. Проверь их по звуку.')

    def current_rows(self):
        result=[]
        for i in range(self.table.rowCount()):
            try:
                start=float(self.table.item(i,0).text().replace(',','.'))
                end=float(self.table.item(i,1).text().replace(',','.'))
                words=self.table.item(i,2).text()
                if end>start>=0:result.append({'start':start,'end':end,'text':words,'table_index':i})
            except (ValueError,AttributeError):continue
        return result

    def redraw(self,*args):
        self.wave.set_captions(self.current_rows())
        r=self.table.currentRow();self.wave.set_selected(r)
        self.preview.set_phrase(clean_caption(self.table.item(r,2).text()) if r>=0 and self.table.item(r,2) else '',self.preview_account.currentData() or '1')

    def wave_changed(self,i,a,b):
        if i<0 or i>=self.table.rowCount():return
        self.table.blockSignals(True)
        try:
            self.table.item(i,0).setText(f'{a:.3f}')
            self.table.item(i,1).setText(f'{b:.3f}')
        finally:self.table.blockSignals(False)
        self.redraw()

    def seek(self,seconds):
        if self.player:self.player.setPosition(round(seconds*1000))
        self.wave.set_position(seconds)

    def show_position(self,millis):
        sec=millis/1000
        self.wave.set_position(sec)
        self.time_label.setText(f'{sec:.1f} / {self.duration_us/1_000_000:.1f} сек')
        active=next((r for r in self.wave.rows if r['start']<=sec<r['end']),None)
        self.preview.set_phrase(clean_caption(active['text']) if active else '',self.preview_account.currentData() or '1')

    def play_pause(self):
        if not self.player or not self.song:return
        if self.player.playbackState()==QMediaPlayer.PlayingState:
            self.player.pause();self.play_button.setText('▶ Слушать')
        else:self.player.play();self.play_button.setText('Ⅱ Пауза')

    def mark(self,col):
        i=self.table.currentRow()
        if i<0 or not self.player:
            QMessageBox.information(self,'Не выбрана строка','Выбери строку субтитров.');return
        self.table.item(i,col).setText(f'{self.player.position()/1000:.3f}')

    def add_row(self):
        if not self.song:return
        current=self.current_rows()
        start=current[-1]['end'] if current else 0
        duration=self.duration_us/1_000_000
        if duration-start<.2:
            QMessageBox.information(self,'Нет места','Сократи предыдущие фразы.');return
        i=self.table.rowCount();self.table.insertRow(i)
        for col,text in enumerate((f'{start:.3f}',f'{min(duration,start+1):.3f}','Новая фраза')):
            self.table.setItem(i,col,QTableWidgetItem(text))
        self.table.selectRow(i);self.redraw()

    def delete_row(self):
        i=self.table.currentRow()
        if i<0:return
        self.table.removeRow(i)
        if self.table.rowCount():self.table.selectRow(min(i,self.table.rowCount()-1))
        self.redraw()

    def save(self):
        if not self.song:
            QMessageBox.warning(self,'Нет песни','Выбери MP3.');return
        from manual_lyrics import validate_manual_rows
        try:
            values=[]
            for i in range(self.table.rowCount()):
                a=round(float(self.table.item(i,0).text().replace(',','.'))*1_000_000)
                b=round(float(self.table.item(i,1).text().replace(',','.'))*1_000_000)
                values.append((a,b,self.table.item(i,2).text()))
            rows=validate_manual_rows(values,self.duration_us)
        except (ValueError,AttributeError,OverflowError) as exc:
            QMessageBox.warning(self,'Проверь субтитры',str(exc));return
        if QMessageBox.question(self,'Сохранить проверенную версию?',
            'Ты проверил слова и тайминги? Они будут использоваться во всех следующих '
            'роликах с этой MP3 БЕЗ Whisper. Сохранить?')!=QMessageBox.Yes:return
        try:
            MediaLibrary(SETTINGS.get('media_root') or None).store_song(self.song)
            existing=self.library.load(self.song)
            title=existing.get('filename',self.song.name) if existing else self.song.name
            self.library.save(self.song,rows,verified=True,
                              source='manual-library',display_name=title)
        except Exception as exc:
            QMessageBox.critical(self,'Не удалось сохранить',str(exc));return
        QMessageBox.information(self,'Сохранено',f'{len(rows)} фраз в библиотеке. '
            'Создавай новый проект с этой песней — Whisper будет пропущен.')
        self.accept()

    def closeEvent(self,event):
        if self.player:self.player.stop()
        super().closeEvent(event)


class SongLibraryDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('Библиотека песен')
        self.resize(1100,540)
        self.library=SongLibrary()
        layout=vertical(self,14,(22,22,22,22))
        layout.addWidget(label('Библиотека исправленных песен','heading'))
        layout.addWidget(label('Слова и таймкоды сохраняются локально и доступны после обновлений. '
                               'Проверенные правки не заменяются автоматикой.','muted',True))
        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['ПЕСНЯ','ФРАЗ','СТАТУС','ОБНОВЛЕНО'])
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table,1)
        row=horizontal(space=10)
        row.addWidget(btn('＋ Добавить песню','primary',self.add_song))
        row.addWidget(btn('Редактировать','secondary',self.edit_song))
        row.addWidget(btn('Выбрать для монтажа','secondary',self.use_song))
        row.addWidget(btn('↻ Обновить','secondary',self.refresh))
        row.addWidget(btn('↗ Открыть папку библиотеки','secondary',self.open_folder))
        row.addStretch()
        row.addWidget(btn('Удалить запись','secondary',self.remove))
        layout.addLayout(row)
        self.entries=[]
        self.refresh()

    def add_song(self):
        editor=ManualSongDialog(self)
        if editor.exec()==QDialog.Accepted:self.refresh()

    def selected_audio(self):
        i=self.table.currentRow()
        if not 0<=i<len(self.entries):return None
        _,doc=self.entries[i]
        lib=MediaLibrary(SETTINGS.get('media_root') or None)
        saved=lib.find_song(doc['sha256'])
        if saved:return saved
        path,_=QFileDialog.getOpenFileName(self,'Выбери исходное аудио песни','','Аудио (*.mp3 *.wav *.m4a *.flac *.ogg)')
        if not path:return None
        from song_library import song_hash
        if song_hash(Path(path))!=doc['sha256']:
            QMessageBox.warning(self,'Другой файл','Содержимое аудио не совпадает с песней.');return None
        return lib.store_song(Path(path))

    def edit_song(self):
        path=self.selected_audio()
        if path and ManualSongDialog(self,path).exec()==QDialog.Accepted:self.refresh()

    def use_song(self):
        path=self.selected_audio()
        if path:
            self.parent().set_audio(str(path))
            _,doc=self.entries[self.table.currentRow()]
            self.parent().drop.title.setText(doc.get('filename',path.name))
            self.accept()

    def refresh(self):
        self.entries=[]
        if self.library.directory.exists():
            for file in self.library.directory.glob('*.json'):
                try:
                    import json
                    doc=json.loads(file.read_text(encoding='utf-8'))
                    self.entries.append((file,doc))
                except (OSError,ValueError):continue
        self.entries.sort(key=lambda x:x[1].get('edited_utc',''),reverse=True)
        self.table.setRowCount(len(self.entries))
        for i,(_,d) in enumerate(self.entries):
            for col,text in enumerate((d.get('filename','—'),str(len(d.get('captions',[]))),
                                      '✓ Проверено' if d.get('verified') else 'Авто-черновик',
                                      d.get('edited_utc','')[:16].replace('T',' '))):
                self.table.setItem(i,col,QTableWidgetItem(text))

    def open_folder(self):
        self.library.directory.mkdir(parents=True,exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.library.directory)))

    def remove(self):
        i=self.table.currentRow()
        if i<0 or i>=len(self.entries):return
        file,doc=self.entries[i]
        if QMessageBox.question(self,'Удалить исправления?',
              'Удалить сохранённые субтитры для «'+doc.get('filename','')+'»? '
              'Новый монтаж потребует распознавания заново.')!=QMessageBox.Yes:return
        file.unlink()
        self.refresh()


class MainWindow(QMainWindow):
    # Existing rendering and update functions remain in use; the shell is rebuilt.
    TITLES=['Монтаж','Настройки','О программе','Медиатека','Песни','Субтитры','Эталоны','Проекты','Обработка','Отгрузка']
    def __init__(self):
        super().__init__()
        self.setWindowTitle('TikTok Factory · '+VERSION)
        self.setWindowFlags(self.windowFlags() | Qt.FramelessWindowHint)
        self.setWindowIcon(QIcon(str(Path(__file__).resolve().parent/'assets'/'app_icon.ico')))
        self.resize(1440,940);self.setMinimumSize(820,580)
        self.worker=None;self.login_worker=None;self.update_worker=None;self.telegram_worker=None;self.export_worker=None;self.pending_exports=[];self.retry_export_paths=[];self._auto_export_requested=False
        self.last_project=None;self.audio='';self._updating=False
        self.batch_clock=None;self._auto_delivery_paths=set()
        self.media_page=None;self.songs_page=None;self.subtitle_page=None;self.manual_page=None
        self.profiles_page=None;self.projects_page=None
        outer=GlassBackdrop();outer.setObjectName('desktop');self.setCentralWidget(outer)
        layout=horizontal(outer,10,(10,10,10,10))
        self.sidebar=GlassSurface();self.sidebar.setObjectName('sidebar');self.sidebar.setFixedWidth(238);layout.addWidget(self.sidebar)
        main=QWidget();main.setObjectName('page');layout.addWidget(main,1);mainlayout=vertical(main,0)
        self.header=WindowChrome(self);self.header.setFixedHeight(45);self.chrome=self.header
        self.edge_resize=EdgeResize(self)
        top=self.header.controls
        self.breadcrumb=label('Монтаж','cardHeading');top.insertWidget(0,self.breadcrumb)
        self.header.status=label('Готово к работе','muted');top.insertWidget(2,self.header.status)
        self.ring=Ring();self.ring.setFixedSize(26,26);self.ring.set_value(0);top.insertWidget(3,self.ring)
        top.insertWidget(4,btn('Обработка','quiet',lambda:self.change_page(8)))
        self.ring.hide()
        mainlayout.addWidget(self.header)
        self.pages=QStackedWidget();self.pages.setObjectName('workspaceStack');mainlayout.addWidget(self.pages,1)
        self._make_nav()
        self._make_main_page();self._make_settings_page();self._make_about_page()
        for i in range(3,8):self.pages.addWidget(QWidget())
        self._make_tasks_page()
        self._make_telegram_page()
        self.change_page(0)
        self.batch_timer=QTimer(self);self.batch_timer.timeout.connect(self.update_batch_clock);self.batch_timer.start(500)
        QTimer.singleShot(450,self.initial_check)

    def _make_nav(self):
        l=vertical(self.sidebar,6,(14,18,14,16))
        brand=horizontal(space=9)
        glyph=QLabel();glyph.setPixmap(QIcon(str(Path(__file__).resolve().parent/'assets'/'app_icon.png')).pixmap(36,36));brand.addWidget(glyph)
        self.brand=label('TikTok Factory','cardHeading');brand.addWidget(self.brand);brand.addStretch();l.addLayout(brand)
        l.addSpacing(20)
        self.nav={};self.nav_data={}
        for title,index,key in [('Монтаж',0,'montage'),('Медиатека',3,'media'),('Песни',4,'songs'),('Субтитры',5,'captions'),('Эталоны',6,'profiles'),('Проекты',7,'projects'),('Отгрузка',9,'send'),('Обработка',8,'tasks'),('Настройки',1,'settings'),('О программе',2,'about')]:
            b=btn(title,'nav',lambda _=False,i=index:self.change_page(i));b.setCheckable(True);b.setToolTip(title)
            self.nav[index]=b;self.nav_data[index]=(title,key);l.addWidget(b)
        l.addStretch()
        self.theme_toggle=btn('Сменить тему','nav',self.toggle_theme)
        self.theme_toggle.setIcon(icon('sun'));l.addWidget(self.theme_toggle)
        self.version_label=label('Версия '+VERSION,'muted');l.addWidget(self.version_label)
        self.refresh_icons()

    def refresh_icons(self):
        color='#c6bdcf' if SETTINGS.get('theme')=='dark' else '#637083'
        for i,b in self.nav.items():b.setIcon(icon(self.nav_data[i][1],color,20))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.isVisible():round_window(self)
        if not hasattr(self,'nav'):return
        compact=self.width()<1050
        self.sidebar.setFixedWidth(72 if compact else 238)
        self.brand.setVisible(not compact);self.version_label.setVisible(not compact)
        self.theme_toggle.setText('' if compact else 'Сменить тему')
        for i,b in self.nav.items():b.setText('' if compact else self.nav_data[i][0])
        if hasattr(self,'drop'):self.drop.wave.setVisible(self.width()>=1120)
        if hasattr(self,'metric_strip'):self.metric_strip.setVisible(self.width()>=1100)
        if hasattr(self,'hidden_note'):self.layout_accounts()

    def showEvent(self,event):
        super().showEvent(event);round_window(self)

    def toggle_theme(self):
        self.theme.setCurrentIndex(0 if self.theme.currentIndex() else 1)

    def scroll_page(self):
        page=QScrollArea();page.setObjectName('page');page.setWidgetResizable(True);page.viewport().setObjectName('workspaceViewport')
        content=QWidget();content.setObjectName('page');page.setWidget(content)
        self.pages.addWidget(page);return content

    def _make_main_page(self):
        content=self.scroll_page();l=vertical(content,24,(38,32,38,32))
        greeting=horizontal(space=14);intro=vertical(space=4)
        intro.addWidget(label('Привет, Данил!','muted'))
        intro.addWidget(label('Что сегодня монтируем?','hero',True))
        intro.addWidget(label('Выбери песню и аккаунты — остальное сделает Завод.','muted',True))
        greeting.addLayout(intro,1)
        self.metric_strip=QFrame();self.metric_strip.setObjectName('metricStrip')
        stats=horizontal(self.metric_strip,12,(12,8,12,8))
        for key,title,glyph,page in [('asset_metric','Фрагменты','media',3),('song_metric','Песни','songs',4),('project_metric','Проекты','projects',7)]:
            value=btn('—','metricButton',lambda _=False,i=page:self.change_page(i));value.setToolTip(title+' в локальной базе');value.setAccessibleName(title);value.setIcon(icon(glyph,'#a78ebc',17));setattr(self,key,value);stats.addWidget(value)
        greeting.addWidget(self.metric_strip,0,Qt.AlignTop);l.addLayout(greeting)
        self.drop=DropZone(self.open_library);self.drop.chosen.connect(self.set_audio);l.addWidget(self.drop)
        self.file_name=label('');self.file_name.hide();l.addWidget(self.file_name)
        accounts=QWidget();accounts.setObjectName('page');al=vertical(accounts,12,(0,0,0,0))
        h=horizontal();h.addWidget(label('Аккаунты для монтажа','cardHeading'));h.addStretch()
        self.manage_accounts=btn('Управление','quiet',self.account_menu);self.manage_accounts.setIcon(icon('chevron','#a78ebc',16));h.addWidget(self.manage_accounts);al.addLayout(h)
        self.account_grid=QGridLayout();self.account_grid.setContentsMargins(0,0,0,0);self.account_grid.setSpacing(10);al.addLayout(self.account_grid)
        self.counts={};self.profile_status={};self.account_titles={};self.account_cards={}
        self.hidden_accounts={a for a in SETTINGS.get('montage_hidden_accounts',[]) if a in ('1','2','3','4')}
        saved_counts=SETTINGS.get('montage_counts',{})
        for a in ('1','2','3','4'):
            c=GlassSurface(accounts);c.setObjectName('accountTile');cl=horizontal(c,10,(12,12,12,12))
            title=label(account_name(SETTINGS,a),'cardHeading',True);self.account_titles[a]=title
            st=label('Проверка эталона…','muted',True);self.profile_status[a]=st
            avatar=account_avatar(a,account_name(SETTINGS,a));cl.addWidget(avatar)
            c.avatar=avatar;stack=vertical(space=4);stack.addWidget(title);stack.addWidget(st);cl.addLayout(stack,1)
            raw=saved_counts.get(a,1 if a=='1' else 0)
            n=ProjectCount(raw if type(raw) is int else 0);self.counts[a]=n;cl.addWidget(n);self.account_cards[a]=c
        self.hidden_note=label('','muted',True);al.addWidget(self.hidden_note)
        l.addWidget(accounts);self.layout_accounts()
        # Existing LUT migration and selection remain available in the Remotion toolbar.
        engine=horizontal(space=8)
        engine.addWidget(label('Remotion · локальный рендер','muted'))
        engine.addStretch()
        engine.addWidget(btn('Выбрать LUT','quiet',self.pick_remotion_lut))
        # Migrate the old absolute source path to durable app storage when possible.
        if SETTINGS.get('remotion_lut'):
            try:
                source=Path(SETTINGS['remotion_lut'])
                from remotion_export import LUT_DIR
                if source.parent!=LUT_DIR:
                    SETTINGS['remotion_lut']=str(import_lut(source));save_settings(SETTINGS)
            except Exception as exc:report_exception(exc,'Перенос LUT в локальное хранилище')
        self.lut_status=label(lut_label(SETTINGS),'muted',True);engine.addWidget(self.lut_status,1)
        l.addLayout(engine)
        controls=GlassSurface();controls.setObjectName('actionStrip');h=horizontal(controls,12,(14,10,14,10))
        self.auto_export=GlassSwitch('Автоэкспорт');self.auto_export.setToolTip('1080×1920 / 30–60 FPS (по стилю аккаунта). Для проверенных песен. Отправка в Telegram — только после подтверждения.')
        self.auto_export.setChecked(SETTINGS.get('auto_export',False));self.auto_export.toggled.connect(self.save_export_mode);h.addWidget(self.auto_export)
        h.addStretch();self.project_btn=btn('Последний проект','secondary',self.open_project_folder);self.project_btn.setEnabled(False);h.addWidget(self.project_btn)
        self.build_btn=btn('Создать проекты','primary',self.start);self.build_btn.setMinimumHeight(52);self.build_btn.setMinimumWidth(210);self.build_btn.setMaximumWidth(360);h.addWidget(self.build_btn);l.addWidget(controls)
        self.activity=GlassSurface();self.activity.setObjectName('glassPanel');activity=vertical(self.activity,7,(14,11,14,11))
        self.stage=label('Ожидает запуска','cardHeading');activity.addWidget(self.stage)
        self.status=label('Выбери песню и количество проектов.','muted',True);activity.addWidget(self.status)
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.setValue(0);self.progress.setTextVisible(False);self.progress.setFixedHeight(9)
        self.progress_text=label('0%','muted');self.progress_text.setMinimumWidth(50);self.progress_text.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        pr=horizontal(space=12);pr.addWidget(self.progress,1);pr.addWidget(self.progress_text);activity.addLayout(pr)
        self.progress.valueChanged.connect(lambda v:self.progress_text.setText(str(max(0,v))+'%' if self.progress.maximum()>0 else '…'))
        self.batch_main=label('Время партии появится после запуска','muted',True);activity.addWidget(self.batch_main)
        self.activity.hide();l.addWidget(self.activity)
        h=horizontal();h.addWidget(label('Недавние проекты','sectionHeading'));h.addStretch();h.addWidget(btn('Все проекты  ↗','quiet',self.open_projects));l.addLayout(h)
        self.recent_layout=horizontal(space=12);l.addLayout(self.recent_layout);l.addStretch()
        for n in self.counts.values():n.valueChanged.connect(self.count_changed)
        self.update_build_label()

    def layout_accounts(self):
        while self.account_grid.count():self.account_grid.takeAt(0)
        active=[(a,c) for a,c in self.account_cards.items() if a not in self.hidden_accounts]
        columns=2 if self.width()>=1150 and len(active)>1 else 1
        self.account_grid.setColumnStretch(0,1);self.account_grid.setColumnStretch(1,1 if columns==2 else 0)
        for a,c in self.account_cards.items():c.setVisible(a not in self.hidden_accounts)
        for i,(a,c) in enumerate(active):self.account_grid.addWidget(c,i//columns,i%columns)
        self.hidden_note.setVisible(bool(self.hidden_accounts));self.hidden_note.setText('Скрыто аккаунтов: '+str(len(self.hidden_accounts))+' · Верни их через «Управление».')
        if hasattr(self,'build_btn'):self.update_build_label()

    def account_menu(self):
        if self.busy():return
        menu=QMenu(self)
        for a in self.account_cards:
            action=menu.addAction(account_name(SETTINGS,a));action.setCheckable(True);action.setChecked(a not in self.hidden_accounts)
            action.toggled.connect(lambda visible,key=a:self.set_account_visible(key,visible))
        menu.addSeparator();menu.addAction('Настроить аккаунты',lambda:self.change_page(1))
        menu.exec(self.manage_accounts.mapToGlobal(self.manage_accounts.rect().bottomLeft()))

    def set_account_visible(self,key,visible):
        if visible:self.hidden_accounts.discard(key)
        else:self.hidden_accounts.add(key)
        SETTINGS['montage_hidden_accounts']=sorted(self.hidden_accounts);save_settings(SETTINGS);self.layout_accounts()

    def selected_counts(self):
        return {a:n.value() if a not in self.hidden_accounts else 0 for a,n in self.counts.items()}

    def count_changed(self,*args):
        SETTINGS['montage_counts']={a:n.value() for a,n in self.counts.items()};save_settings(SETTINGS);self.update_build_label()

    def refresh_recent(self,projects,clips):
        while self.recent_layout.count():
            item=self.recent_layout.takeAt(0)
            if item.widget():item.widget().deleteLater()
        import json
        byid={r['id']:r for r in clips}
        rows=[r for r in projects if accessible_project_folder(r['path'])][:4]
        if not rows:
            self.recent_layout.addWidget(label('Здесь появятся твои первые проекты.','muted',True),1);return
        for row in rows:
            try:seq=json.loads(row.get('sequence') or '[]');preview=byid.get(seq[0],{}).get('preview','') if seq else ''
            except (ValueError,TypeError,IndexError,KeyError):preview=''
            c=GlassSurface();c.setObjectName('recentCard');cl=vertical(c,6,(9,9,9,10));cl.addWidget(Cover(preview))
            path=Path(row['path']);key=str(row.get('song',''));name=path.name
            if len(key)==64 and all(ch in '0123456789abcdef' for ch in key):
                try:name=Path(json.loads((SongLibrary().directory/(key+'.json')).read_text(encoding='utf-8')).get('filename') or name).stem
                except (OSError,ValueError,TypeError):pass
            account=account_name(SETTINGS,str(row.get('account','1')))
            for sep in (' — ',' - '):
                if name.startswith(account+sep):name=name[len(account+sep):];break
            title=btn(name,'quiet',lambda _=False,p=path:QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))))
            title.setToolTip(name+'\n'+str(path));title.setObjectName('recentTitle');title.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);cl.addWidget(title)
            meta=horizontal(space=5);avatar=account_avatar(str(row.get('account','1')),account);avatar.setFixedSize(23,23);avatar.setStyleSheet(avatar.styleSheet().replace('19px','12px').replace('13px','7px'));meta.addWidget(avatar)
            tag=label(account,'accountTag');tag.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);tag.setToolTip(account);meta.addWidget(tag,1)
            created=QDateTime.fromSecsSinceEpoch(int(row.get('created') or 0)).toString('dd.MM, HH:mm');meta.addWidget(label(created,'muted'));cl.addLayout(meta);self.recent_layout.addWidget(c,1)

    def save_export_mode(self,enabled):
        SETTINGS['auto_export']=bool(enabled);save_settings(SETTINGS)

    def pick_caption_font(self,account):
        if self.busy():return
        path,_=QFileDialog.getOpenFileName(self,'Точный шрифт для '+account_name(SETTINGS,account),'','Шрифты (*.ttf *.otf)')
        if not path:return
        try:
            import_caption_font(account,path);self.font_status[account].setText(caption_font_status(account))
        except Exception as exc:
            report_exception(exc,'Импорт шрифта');QMessageBox.warning(self,'Шрифт не подходит',str(exc))

    def pick_remotion_lut(self):
        if self.busy():return
        path,_=QFileDialog.getOpenFileName(self,'Локальный LUT Clayton 33',SETTINGS.get('remotion_lut',''),'LUT (*.cube *.CUBE)')
        if not path:return
        try:
            saved=import_lut(path);SETTINGS['remotion_lut']=str(saved);save_settings(SETTINGS)
            self.lut_status.setText(lut_label(SETTINGS));self.note('LUT сохранён локально: '+Path(path).name)
        except Exception as exc:
            report_exception(exc,'Импорт LUT');QMessageBox.warning(self,'Не удалось импортировать LUT',str(exc))

    def begin_export(self,projects,continue_batch=False):
        if self.busy() or not projects:return
        if not continue_batch or not self.batch_clock:self.start_batch_clock(len(projects),'render')
        else:self.batch_clock.update(phase='render',phase_start=time.perf_counter())
        self.update_batch_clock()
        self.export_worker=ExportWorker(projects,SETTINGS)
        self.export_worker.update.connect(self.export_progress)
        self.export_worker.ready.connect(self.export_finished)
        self.export_worker.finished.connect(self.auto_deliver_finished_batch)
        self._export_engine_running='remotion'
        self.activity.show()
        self.stage.setText('●  Экспорт видео')
        self.build_btn.setEnabled(False)
        self.progress.setRange(0,0);self.progress_text.setText('…')
        self.set_task('Автоэкспорт '+self._export_engine_running+' · 1080p / 30–60 FPS',None)
        self.export_worker.start()

    def export_progress(self,msg):
        import re
        m=re.search(r'Рендер Remotion: (\d+)%',msg)
        percent=int(m[1]) if m else None
        self.status.setText(msg)
        if percent is None:
            self.progress.setRange(0,0);self.progress_text.setText('…')
        else:
            self.progress.setRange(0,100);self.progress.setValue(percent);self.progress_text.setText(str(percent)+'%')
        self.set_task(msg,percent)

    def retry_export(self):
        if self.busy() or not self.retry_export_paths:return
        self.begin_export(list(self.retry_export_paths))

    def export_finished(self,result):
        self.build_btn.setEnabled(True)
        self.progress.setRange(0,100);self.progress.setValue(0 if result.get('error') else 100)
        self.progress_text.setText('Ошибка' if result.get('error') else '100%')
        self.stage.setText('!  Ошибка экспорта' if result.get('error') else '✓  Экспорт готов')
        self.status.setText(result.get('error') or 'Видео готово к отгрузке.')
        rows=result.get('rows',[])
        self.retry_export_paths=list(result.get('remaining',[]))
        self.retry_export_btn.setEnabled(bool(self.retry_export_paths))
        self.change_page(9)
        if result.get('error'):
            self.set_task('Экспорт остановлен: '+result['error'],0)
            self.tg_batch_status.setText('Готово: '+str(len(rows))+'; '+result['error']+'\nОставшиеся проекты доступны в истории.')
            self.last_export_error=result['error']
        else:
            self.set_task('Экспорт завершён: '+str(len(rows)),100)
            self.tg_batch_status.setText('Готово к проверке: '+str(len(rows))+'. Отметь ролики и подтверди отправку.')
        paths={r['path'] for r in rows}
        self.export_selected={r['path'] for r in self.export_rows if r['path'] in paths and r['delivery_state']=='ready'}
        if any(r['path'] in paths and r['exported_at']<=float(SETTINGS.get('export_clear_before',0)) for r in self.export_rows):self.export_archive.setChecked(True)
        self.render_export_cards()
        if self.batch_clock:self.batch_clock['export_paths']=paths
        self.end_batch_phase(len(rows),bool(result.get('error')))
        # Only a successfully completed, newly rendered batch is eligible.
        self._auto_delivery_paths=paths if not result.get('error') and SETTINGS.get('delivery_mode')=='auto' else set()
        if self._auto_delivery_paths:self.tg_batch_status.setText('Ролики готовы. Отправляю только эту партию…')

    def auto_deliver_finished_batch(self):
        if not self._auto_delivery_paths:return
        if self.export_worker is not None:self.export_worker.wait()
        paths=self._auto_delivery_paths;self._auto_delivery_paths=set()
        if SETTINGS.get('delivery_mode')!='auto':return
        if self.busy():
            self.tg_batch_status.setText('Автоотправка пропущена: выполняется другая задача. Ролики можно отправить вручную.');return
        config=load_telegram()
        try:
            token=validate_token(config['token']);ids=chat_ids(config['chats'])
            if token!=validate_token(self.tg_token.text()) or ids!=chat_ids(self.tg_chats.text()):raise ValueError('Несохранённое подключение')
        except Exception:
            self.tg_batch_status.setText('Автоотправка не запущена. Сохрани подключение к Telegram и отправь ролики вручную.');return
        self.refresh_export_list()
        rows=[r for r in self.export_rows if r['path'] in paths and r['delivery_state']=='ready']
        if not rows:
            self.tg_batch_status.setText('Нет новых роликов для автоотправки. Проверь историю.');return
        self.dispatch_delivery(rows,token,ids)

    def set_delivery_mode(self,index):
        mode='auto' if index==1 else 'review'
        if mode=='auto':
            config=load_telegram()
            try:
                token=validate_token(config['token']);ids=chat_ids(config['chats'])
                if token!=validate_token(self.tg_token.text()) or ids!=chat_ids(self.tg_chats.text()):raise ValueError()
            except Exception:
                QMessageBox.information(self,'Сначала подключим Telegram','Сохрани токен и Chat ID, затем включи автоотправку.')
                self.delivery_mode.blockSignals(True);self.delivery_mode.setCurrentIndex(0);self.delivery_mode.blockSignals(False);return
            if QMessageBox.question(self,'Отправлять автоматически?','После успешного рендера новая партия будет отправляться без ручной проверки в чаты: '+', '.join(ids)+'. Старые видео не отправятся.')!=QMessageBox.Yes:
                self.delivery_mode.blockSignals(True);self.delivery_mode.setCurrentIndex(0);self.delivery_mode.blockSignals(False);return
        SETTINGS['delivery_mode']=mode;save_settings(SETTINGS)
        self.delivery_hint.setText('Новая партия отправится после успешного рендера.' if mode=='auto' else 'Ты выбираешь, какие ролики отправить.')

    def after_render_finished(self):
        if not self.pending_exports:return
        # finished can be delivered before the native thread has fully stopped.
        # Keep the batch instead of silently discarding it when busy() is still true.
        if self.worker is not None and self.worker.isRunning():
            QTimer.singleShot(100,self.after_render_finished);return
        projects=self.pending_exports;self.pending_exports=[]
        if self.busy():
            self.end_batch_phase(failed=True)
            self.set_task('Автоэкспорт не запущен: другая задача уже выполняется. Проекты сохранены.',0)
            QMessageBox.warning(self,'Автоэкспорт','Другая задача ещё выполняется. Повтори экспорт из раздела «Проекты».')
            return
        self.begin_export(projects,continue_batch=True)

    def start_batch_clock(self,count,phase):
        now=time.perf_counter()
        self.batch_clock={'count':count,'done':0,'start':now,'phase_start':now,'phase':phase,'montage':0.,'render':0.}
        self.update_batch_clock()

    def end_batch_phase(self,done=None,failed=False):
        if not self.batch_clock:return
        b=self.batch_clock;now=time.perf_counter()
        if b['phase'] in ('montage','render'):b[b['phase']]+=now-b['phase_start']
        b.update(phase='failed' if failed else 'done',elapsed=now-b['start'])
        if done is not None:b['done']=done
        self.update_batch_clock()
        self.log.append('• '+self.batch_main.text())

    def update_batch_clock(self):
        if not self.batch_clock:return
        b=self.batch_clock;phase=b['phase'];now=time.perf_counter()
        active=phase in ('montage','render','waiting')
        montage=b['montage']+(now-b['phase_start'] if phase=='montage' else 0)
        render=b['render']+(now-b['phase_start'] if phase=='render' else 0)
        total=now-b['start'] if active else b.get('elapsed',montage+render)
        def fmt(sec):
            sec=max(0,int(sec));return f'{sec//60:02d}:{sec%60:02d}'
        text=f"Партия: {b['count']} рол. · Монтаж {fmt(montage)} · Рендер {fmt(render)} · Всего {fmt(total)}"
        if not active:
            text+=f" · Готово {b['done']}/{b['count']}"
            if b['done']:text+=f" · В среднем {fmt(total/b['done'])}/рол."
            if phase=='failed':text+=' · Ошибка'
        for name in ('batch_main','batch_tasks','batch_delivery'):
            w=getattr(self,name,None)
            if w:w.setText(text)

    def _make_tasks_page(self):
        content=self.scroll_page();l=vertical(content,14,(30,26,30,26))
        l.addWidget(label('Завод за работой','hero'));l.addWidget(label('Здесь видно, что происходит с твоими роликами.','muted',True))
        self.task_summary=label('Нет активных задач','cardHeading',True);l.addWidget(self.task_summary)
        self.batch_tasks=label('Время партии появится после запуска','muted',True);l.addWidget(self.batch_tasks)
        self.log=QTextEdit();self.log.setReadOnly(True);self.log.setMinimumHeight(320);self.log.setPlaceholderText('Здесь появятся этапы обработки.');l.addWidget(self.log,1)
        l.addWidget(btn('Открыть полный журнал ошибок','secondary',self.open_logs),0,Qt.AlignLeft)
        l.addWidget(btn('Скопировать журнал этой сессии','secondary',lambda:QApplication.clipboard().setText(self.log.toPlainText())),0,Qt.AlignLeft)
        self.retry_export_btn=btn('Повторить оставшийся экспорт','secondary',self.retry_export)
        self.retry_export_btn.setEnabled(False);l.addWidget(self.retry_export_btn,0,Qt.AlignLeft)

    def _make_telegram_page(self):
        content=self.scroll_page();l=vertical(content,14,(24,22,24,22))
        title=horizontal(space=10);title.addWidget(label('Ролики к отправке','hero'));title.addStretch();l.addLayout(title)
        config=load_telegram()
        c=card();cl=vertical(c,10,(18,16,18,16))
        cl.addWidget(label('ПОДКЛЮЧЕНИЕ БОТА','micro'))
        cl.addWidget(label('Токен из BotFather','muted'))
        self.tg_token=QLineEdit(config['token']);self.tg_token.setEchoMode(QLineEdit.Password);self.tg_token.setPlaceholderText('Вставить токен');cl.addWidget(self.tg_token)
        cl.addWidget(label('Chat ID — личный чат или закрытая группа, через запятую','muted',True))
        self.tg_chats=QLineEdit(config['chats']);self.tg_chats.setPlaceholderText('123456789, -1001234567890');cl.addWidget(self.tg_chats)
        cl.addWidget(label('Вы и брат должны нажать /start у бота или добавить его в закрытую группу и отправить /start. Затем нажми «Найти чаты» и скопируй нужные ID.','muted',True))
        h=horizontal(space=8)
        self.tg_find=btn('Найти чаты','secondary',self.telegram_find)
        self.tg_save=btn('Сохранить подключение','secondary',self.telegram_save)
        h.addWidget(self.tg_find);h.addWidget(self.tg_save);cl.addLayout(h)
        self.tg_found=QTextEdit();self.tg_found.setReadOnly(True);self.tg_found.setMaximumHeight(115);self.tg_found.setPlaceholderText('Найденные чаты появятся здесь');cl.addWidget(self.tg_found)
        self.connection_panel=c;c.hide()
        c=card();cl=vertical(c,10,(18,16,18,16))
        cl.addWidget(label('Добавить отдельный MP4','cardHeading'))
        cl.addWidget(label('Название песни и аккаунт определяются по выбранному MP4. При необходимости можно исправить вручную.','muted',True))
        self.tg_file=QLineEdit();self.tg_file.setReadOnly(True);self.tg_file.setPlaceholderText('Выбери экспортированный MP4')
        h=horizontal(space=8);h.addWidget(self.tg_file,1);h.addWidget(btn('Выбрать MP4','secondary',self.telegram_pick));cl.addLayout(h)
        self.tg_account=QComboBox()
        self.tg_account.setPlaceholderText('Выбери аккаунт')
        for a in ('1','2','3','4'):self.tg_account.addItem(account_name(SETTINGS,a),a)
        self.tg_account.setCurrentIndex(-1)
        cl.addWidget(self.tg_account)
        self.tg_song=QLineEdit();self.tg_song.setMaxLength(180);self.tg_song.setPlaceholderText('Название песни');cl.addWidget(self.tg_song)
        self.tg_preview=QLabel();self.tg_preview.setTextFormat(Qt.PlainText);self.tg_preview.setWordWrap(True);cl.addWidget(self.tg_preview)
        self.tg_song.textChanged.connect(self.telegram_preview);self.tg_account.currentIndexChanged.connect(self.telegram_preview)
        self.tg_send=btn('Отправить готовый ролик','primary',self.telegram_send);cl.addWidget(self.tg_send)
        self.tg_status=QLabel('До 50 МБ на файл.');self.tg_status.setTextFormat(Qt.PlainText);self.tg_status.setWordWrap(True);cl.addWidget(self.tg_status)
        self.manual_delivery_panel=c;c.hide()
        title.addWidget(btn('Подключение','quiet',lambda:self.connection_panel.setVisible(self.connection_panel.isHidden())))
        title.addWidget(btn('＋ MP4','quiet',lambda:self.manual_delivery_panel.setVisible(self.manual_delivery_panel.isHidden())))
        review=QWidget();review.setObjectName('page');rl=vertical(review,10,(0,0,0,0))
        mode=horizontal(space=10);mode.addWidget(label('Режим отправки','cardHeading'));mode.addStretch()
        self.delivery_mode=QComboBox();self.delivery_mode.addItems(['С проверкой','Автоматически']);self.delivery_mode.setCurrentIndex(1 if SETTINGS.get('delivery_mode')=='auto' else 0);mode.addWidget(self.delivery_mode);rl.addLayout(mode)
        self.delivery_hint=label('Новая партия отправится после успешного рендера.' if SETTINGS.get('delivery_mode')=='auto' else 'Ты выбираешь, какие ролики отправить.','muted',True);rl.addWidget(self.delivery_hint)
        self.delivery_mode.currentIndexChanged.connect(self.set_delivery_mode)
        rl.addWidget(label('Готовые экспорты','sectionHeading'))
        self.export_location=label(str(export_root(SETTINGS)),'muted',True);self.export_location.setTextInteractionFlags(Qt.TextSelectableByMouse);rl.addWidget(self.export_location)
        self.export_location.hide();rl.addWidget(btn('Открыть папку видео','quiet',self.open_export_folder),0,Qt.AlignLeft)
        self.export_rows=[];self.export_selected=set();self.export_cards={}
        self.batch_delivery=label('Время последней партии','muted',True);rl.addWidget(self.batch_delivery)
        filters=horizontal(space=8)
        self.export_search=QLineEdit();self.export_search.setPlaceholderText('Найти ролик');self.export_search.setClearButtonEnabled(True);self.export_search.addAction(icon('search'),QLineEdit.LeadingPosition);filters.addWidget(self.export_search,1)
        self.export_filter=QComboBox();self.export_filter.addItem('Все аккаунты','')
        for account in ('1','2','3','4'):self.export_filter.addItem(account_name(SETTINGS,account),account)
        self.export_filter.setParent(review);self.export_filter.hide();filters.addWidget(FilterMenuButton(self.export_filter,'Аккаунт'))
        filters.addWidget(btn('Сбросить','quiet',self.reset_export_filters));rl.addLayout(filters)
        options=horizontal(space=8)
        self.export_state=QComboBox();self.export_state.addItem('Все ролики','');self.export_state.addItem('К отправке','ready');self.export_state.addItem('Отправленные','sent');self.export_state.addItem('Проверить отправку','pending')
        self.export_state.setParent(review);self.export_state.hide();options.addWidget(filter_chips(self.export_state),1);options.addWidget(btn('Обновить','quiet',self.refresh_export_list));rl.addLayout(options)
        archive=horizontal(space=8);self.export_archive=QCheckBox('Показать архив');archive.addWidget(self.export_archive,1)
        archive.addWidget(btn('Очистить список','secondary',self.clear_export_list));rl.addLayout(archive)
        self.export_count=label('','muted',True);rl.addWidget(self.export_count)
        self.export_list=QWidget();self.export_list.setObjectName('page');self.export_layout=vertical(self.export_list,8)
        sc=QScrollArea();sc.setObjectName('workspaceScroll');sc.viewport().setObjectName('workspaceViewport');sc.setWidgetResizable(True);sc.setMinimumHeight(300);sc.setWidget(self.export_list);rl.addWidget(sc)
        self.export_search.textChanged.connect(self.render_export_cards);self.export_filter.currentIndexChanged.connect(self.render_export_cards);self.export_state.currentIndexChanged.connect(self.render_export_cards)
        self.export_archive.toggled.connect(self.render_export_cards)
        self.tg_batch_send=btn('Подтвердить и отправить выбранные','primary',self.send_export_selection);rl.addWidget(self.tg_batch_send)
        self.tg_batch_status=label('','muted',True);self.tg_batch_status.setTextFormat(Qt.PlainText);rl.addWidget(self.tg_batch_status)
        l.addWidget(review);l.addWidget(self.connection_panel);l.addWidget(self.manual_delivery_panel);l.addStretch();self.telegram_preview()

    def open_export_folder(self):
        try:
            root=export_root(SETTINGS);root.mkdir(parents=True,exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(root)))
        except OSError as exc:QMessageBox.warning(self,'Папка экспорта',str(exc))

    def reset_export_filters(self):
        self.export_search.clear();self.export_filter.setCurrentIndex(0);self.export_state.setCurrentIndex(0);self.export_archive.setChecked(False)

    def refresh_export_list(self):
        from telegram_delivery import history_db
        from datetime import datetime
        self.export_location.setText(str(export_root(SETTINGS)))
        for i,account in enumerate(('1','2','3','4'),1):
            name=account_name(SETTINGS,account)
            if self.export_filter.itemText(i)!=name:self.export_filter.setItemText(i,name)
        self.export_rows=[]
        states={}
        try:
            token=validate_token(self.tg_token.text());ids=chat_ids(self.tg_chats.text())
            db=history_db()
            try:
                for chat,account,digest,status in db.execute('SELECT chat,account,digest,status FROM deliveries WHERE bot=?',(token.split(':',1)[0],)):
                    if chat in ids:states.setdefault((account,digest),{})[chat]=status
            finally:db.close()
        except Exception:ids=[]
        for project in MediaLibrary(SETTINGS.get('media_root') or None).projects():
            row=export_receipt(project['path'])
            if not row:continue
            try:row['exported_at']=float(row.get('exported_at') or Path(row['path']).stat().st_mtime)
            except (OSError,ValueError,TypeError):continue
            sent=states.get((row['account'],row.get('export_sha256')), {})
            row['delivery_state']='sent' if ids and all(sent.get(chat)=='sent' for chat in ids) else 'pending' if any(x=='pending' for x in sent.values()) else 'ready'
            if row.get('engine','').endswith('-direct-original_mp3'):row['delivery_state']='reexport'
            self.export_rows.append(row)
        self.export_rows.sort(key=lambda r:r['exported_at'],reverse=True)
        self.export_selected.intersection_update(r['path'] for r in self.export_rows if r['delivery_state']=='ready')
        self.render_export_cards()

    def clear_export_list(self):
        if self.busy():return
        if QMessageBox.question(self,'Очистить список?','Все текущие экспорты будут скрыты в архиве. MP4, проекты и история Telegram останутся на диске. Продолжить?')!=QMessageBox.Yes:return
        SETTINGS['export_clear_before']=time.time();save_settings(SETTINGS)
        self.export_selected.clear();self.export_archive.setChecked(False);self.render_export_cards()

    def render_export_cards(self,*args):
        if getattr(self,'glass_mode',False) and not self.isVisible():return
        from datetime import datetime,timedelta
        self.export_cards={}
        while self.export_layout.count():
            item=self.export_layout.takeAt(0)
            if item.widget():item.widget().deleteLater()
        q=self.export_search.text().strip().casefold();account=self.export_filter.currentData();state=self.export_state.currentData()
        cutoff=float(SETTINGS.get('export_clear_before',0))
        rows=[r for r in self.export_rows if (self.export_archive.isChecked() or r['exported_at']>cutoff) and (not account or r['account']==account) and (not state or r['delivery_state']==state) and q in (r['song']+' '+Path(r['path']).name+' '+account_name(SETTINGS,r['account'])).casefold()]
        today=datetime.now().date();last=None
        for row in rows:
            dt=datetime.fromtimestamp(row['exported_at'])
            if dt.date()!=last:
                last=dt.date();day='Сегодня' if last==today else 'Вчера' if last==today-timedelta(days=1) else dt.strftime('%d.%m.%Y')
                self.export_layout.addWidget(label(day,'micro'))
            box=GlassSurface();box.setObjectName('exportRow');v=vertical(box,5,(14,10,14,10));h=horizontal(space=9)
            check=QCheckBox();check.setChecked(row['path'] in self.export_selected);check.setEnabled(row['delivery_state']=='ready');check.setAccessibleName('Выбрать '+row['song'])
            check.toggled.connect(lambda on,p=row['path']:self.toggle_export_selection(p,on));h.addWidget(check,0,Qt.AlignTop)
            mark=account_avatar(row['account'],account_name(SETTINGS,row['account']));h.addWidget(mark,0,Qt.AlignVCenter)
            body=QWidget();b=vertical(body,4)
            title=label(row['song'],'cardHeading',True);title.setTextFormat(Qt.PlainText);b.addWidget(title)
            meta=label(account_name(SETTINGS,row['account'])+' · '+dt.strftime('%d.%m.%Y, %H:%M:%S'),'muted',True);b.addWidget(meta)
            title.setToolTip(row['path']);h.addWidget(body,1)
            actions=h
            status={'ready':'К отправке','sent':'✓ Отправлено','pending':'Проверь Telegram','reexport':'Нужен повторный экспорт AAC'}[row['delivery_state']]
            actions.addWidget(label(status,'verifiedBadge' if row['delivery_state']=='sent' else 'muted'))
            actions.addWidget(btn('Смотреть','quiet',lambda checked=False,p=row['path']:QDesktopServices.openUrl(QUrl.fromLocalFile(p))))
            actions.addWidget(btn('Папка','quiet',lambda checked=False,p=row['path']:QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(p).parent)))))
            v.addLayout(h);self.export_layout.addWidget(box);self.export_cards[row['path']]=check
        if not rows:self.export_layout.addWidget(label('Нет готовых роликов по выбранным фильтрам.','muted',True))
        self.export_layout.addStretch();self.update_export_count(len(rows))

    def toggle_export_selection(self,path,on):
        if on:self.export_selected.add(path)
        else:self.export_selected.discard(path)
        self.update_export_count(len(self.export_cards))

    def update_export_count(self,visible):
        self.export_count.setText(f'Показано: {visible} из {len(self.export_rows)} · выбрано: {len(self.export_selected)}')

    def send_export_selection(self):
        if self.busy():return
        rows=[r for r in self.export_rows if r['path'] in self.export_selected and r['delivery_state']=='ready']
        if not rows:
            QMessageBox.information(self,'Отгрузка','Отметь готовые ролики в списке.');return
        try:token=validate_token(self.tg_token.text());ids=chat_ids(self.tg_chats.text())
        except Exception:QMessageBox.warning(self,'Отгрузка','Настрой токен и Chat ID.');return
        if QMessageBox.question(self,'Подтвердить отгрузку',f'Отправить {len(rows)} роликов в Telegram?\nЧаты: '+', '.join(ids))!=QMessageBox.Yes:return
        self.dispatch_delivery(rows,token,ids)

    def dispatch_delivery(self,rows,token,ids):
        self.telegram_controls(False);self.tg_batch_status.setText('Отправляю ролики…')
        clock=self.batch_clock or {}
        selected_paths={r['path'] for r in rows}
        production_seconds=clock.get('elapsed') if clock.get('phase')=='done' and selected_paths==clock.get('export_paths') else None
        self.telegram_worker=DeliveryBatchWorker(rows,token,', '.join(ids),SETTINGS,production_seconds)
        self.telegram_worker.update.connect(self.tg_batch_status.setText)
        self.telegram_worker.ready.connect(lambda results:(self.tg_batch_status.setText('\n'.join(results)),self.refresh_export_list()))
        self.telegram_worker.finished.connect(lambda:self.telegram_controls(True));self.telegram_worker.start()

    def telegram_preview(self,*args):
        account=self.tg_account.currentData()
        if account not in ('1','2','3','4'):
            self.tg_preview.setText('Выбери аккаунт для этого ролика.');return
        self.tg_preview.setText(telegram_caption(SETTINGS,account,self.tg_song.text(),'номер_ролика',self.tg_file.text() or None))

    def open_delivery(self,project=None):
        self.change_page(9)
        if project:
            self.manual_delivery_panel.show()
            self.tg_file.clear()
            i=self.tg_account.findData(str(project.get('account','1')))
            if i>=0:self.tg_account.setCurrentIndex(i)
            title=Path(project.get('path','')).name
            try:
                import json
                key=project.get('song','')
                if len(key)==64 and all(ch in '0123456789abcdef' for ch in key):
                    data=json.loads((SongLibrary().directory/(key+'.json')).read_text(encoding='utf-8'))
                    title=Path(data.get('filename',title)).stem
            except (OSError,ValueError):pass
            self.tg_song.setText(title[:180])
            saved=export_receipt(project['path'])
            if saved:
                self.tg_file.setText(saved['path']);self.tg_song.setText(saved['song'][:180]);self.telegram_preview()

    def telegram_pick(self):
        if self.busy():return
        root=export_root(SETTINGS)
        previous=Path(self.tg_file.text()).parent if self.tg_file.text() else root
        try:root.mkdir(parents=True,exist_ok=True)
        except OSError:pass
        path,_=QFileDialog.getOpenFileName(self,'Готовый экспорт MP4',str(previous if previous.is_dir() else root),'Видео MP4 (*.mp4)')
        if path:
            self.tg_file.setText(path)
            account,song=manual_metadata(path,SETTINGS)
            self.tg_account.setCurrentIndex(self.tg_account.findData(account) if account else -1)
            self.tg_song.setText(song[:180])
            self.tg_status.setText('Ролик выбран. Проверь название песни и аккаунт.' if account else 'Аккаунт не определён по имени файла. Выбери его вручную.')
            self.telegram_preview()

    def telegram_save(self):
        if self.busy():return
        try:save_telegram(self.tg_token.text(),self.tg_chats.text())
        except Exception:
            QMessageBox.warning(self,'ТикТок Завод','Проверь токен и числовые Chat ID. Не удалось сохранить подключение.');return
        if SETTINGS.get('delivery_mode')=='auto':
            SETTINGS['delivery_mode']='review';save_settings(SETTINGS);self.delivery_mode.setCurrentIndex(0)
        self.tg_status.setText('Подключение сохранено на этом компьютере.')

    def telegram_controls(self,enabled):
        for w in (self.tg_token,self.tg_chats,self.tg_find,self.tg_save,self.tg_send,self.tg_batch_send,self.tg_account,self.tg_song,self.delivery_mode):w.setEnabled(enabled)

    def telegram_find(self):
        if self.busy():return
        try:token=validate_token(self.tg_token.text())
        except ValueError:return
        except Exception:QMessageBox.warning(self,'ТикТок Завод','Вставь токен из BotFather.');return
        self.telegram_controls(False);self.tg_status.setText('Проверяю подключение…')
        self.telegram_worker=TelegramWorker('discover',token)
        self.telegram_worker.ready.connect(self.telegram_found);self.telegram_worker.failed.connect(self.telegram_failed)
        self.telegram_worker.finished.connect(lambda:self.telegram_controls(True));self.telegram_worker.start()

    def telegram_found(self,result):
        rows=[result['bot']]+[name+' — '+cid for cid,name in result['chats'].items()]
        if len(rows)==1:rows.append('Нет новых сообщений. Открой бота и отправь /start.')
        self.tg_found.setPlainText('\n'.join(rows));self.tg_status.setText('Выбери нужные Chat ID вручную.')

    def telegram_send(self):
        if self.busy():return
        try:
            token=validate_token(self.tg_token.text());ids=chat_ids(self.tg_chats.text())
            p=Path(self.tg_file.text())
            if not p.is_file() or p.suffix.lower()!='.mp4':raise ValueError()
        except Exception:
            QMessageBox.warning(self,'ТикТок Завод','Укажи токен, Chat ID и готовый MP4.');return
        account=self.tg_account.currentData();song=self.tg_song.text().strip() or p.stem
        if account not in ('1','2','3','4'):
            QMessageBox.warning(self,'ТикТок Завод','Выбери аккаунт для этого ролика.');return
        if QMessageBox.question(self,'Подтверждение отгрузки','Отправить файл '+p.name+'\nАккаунт: '+account_name(SETTINGS,account)+'\nПолучатели: '+', '.join(ids)+'?')!=QMessageBox.Yes:return
        self.telegram_controls(False);self.tg_status.setText('Отправляю готовый MP4…')
        self.telegram_worker=TelegramWorker('send',token,', '.join(ids),str(p),dict(SETTINGS),account,song)
        self.telegram_worker.update.connect(lambda msg:self.tg_status.setText(msg))
        self.telegram_worker.ready.connect(self.telegram_sent);self.telegram_worker.failed.connect(self.telegram_failed)
        self.telegram_worker.finished.connect(lambda:self.telegram_controls(True));self.telegram_worker.start()

    def telegram_sent(self,result):
        self.tg_status.setText('\n'.join(cid+': '+status for cid,status in result))

    def telegram_failed(self,msg):
        self.tg_status.setText(msg)

    def update_build_label(self,*args):
        counts=self.selected_counts()
        for key,tile in self.account_cards.items():
            active=counts[key]>0
            if tile.property('active')!=active:
                tile.setProperty('active',active);tile.style().unpolish(tile);tile.style().polish(tile);tile.update()
        if not (self.worker and self.worker.isRunning()):
            self.build_btn.setText('Создать проекты · '+str(sum(counts.values()))+'  →')

    def refresh_dashboard(self):
        try:
            lib=MediaLibrary(SETTINGS.get('media_root') or None)
            clips=lib.clips();projects=lib.projects()
            self.asset_metric.setText(str(sum(r['enabled'] for r in clips)))
            self.song_metric.setText(str(len(list(SongLibrary().directory.glob('*.json')))))
            self.project_metric.setText(str(len(projects)))
            self.refresh_recent(projects,clips)
        except Exception:self.asset_metric.setText('—')
        from studio_profiles import active_template
        for a,w in self.profile_status.items():
            self.account_titles[a].setText(account_name(SETTINGS,a))
            self.account_cards[a].avatar.setText(account_name(SETTINGS,a)[:1].upper())
            if a=='4':w.setText('Green Phantom · ЧБ, зелёный свет и монтаж в ритм')
            elif a=='3':w.setText('Frozen Memories · снег и 2.5D · 60 FPS')
            elif a=='2':w.setText('Ember Noir · ЧБ, дымка и динамичный монтаж')
            else:
                try:active_template(a);w.setText('Эталон подключён')
                except FileNotFoundError:w.setText('Встроенный стиль Factory')
        self.update_build_label()

    def set_task(self,msg,percent=None):
        self.header.status.setText(msg[:65]);self.ring.set_value(percent)
        self.ring.setVisible(percent is None or 0<percent<100)
        self.task_summary.setText(msg);self.log.append('• '+msg)

    def busy(self):
        workers=[self.worker,self.update_worker,self.telegram_worker,self.export_worker,self.login_worker,getattr(self,'glass_alignment_worker',None)]
        for p in (self.media_page,self.profiles_page,self.subtitle_page,self.manual_page):
            if p is not None:
                workers.extend([getattr(p,'worker',None),getattr(p,'alignment_worker',None)])
        return any(w is not None and w.isRunning() for w in workers)

    def embed(self,index,w):
        old=self.pages.widget(index)
        # Dialog contents are embedded as a normal QWidget, not a separate window.
        w.setWindowFlags(Qt.Widget);w.setAttribute(Qt.WA_TranslucentBackground,False)
        w.setMinimumSize(0,0)
        for title in w.findChildren(TitleBar):title.hide()
        scroll=QScrollArea();scroll.setObjectName('workspaceScroll');scroll.viewport().setObjectName('workspaceViewport');scroll.viewport().setAutoFillBackground(False);scroll.setWidgetResizable(True);scroll.setWidget(w)
        self.pages.removeWidget(old);self.pages.insertWidget(index,scroll);old.deleteLater()
        flatten_workspace(w)
        if not isinstance(w,ManualSongDialog):w.rejected.connect(lambda:QTimer.singleShot(0,w.show))
        w.show();return w

    def open_manual(self,audio=None):
        if self.busy():return
        if self.drop.player:self.drop.player.pause()
        if self.manual_page is not None:
            if QMessageBox.question(self,'Открыть другую песню?','Несохранённые изменения текущего редактора будут потеряны.')!=QMessageBox.Yes:
                self.pages.setCurrentIndex(5);return
            if self.manual_page.player:self.manual_page.player.stop()
        if self.subtitle_page is not None and self.subtitle_page.audio_player:self.subtitle_page.audio_player.stop()
        self.subtitle_page=None
        w=ManualSongDialog(self,audio);self.manual_page=w
        w.accepted.connect(self.manual_saved)
        w.rejected.connect(self.manual_saved)
        self.embed(5,w);transition_to(self.pages,5);self.breadcrumb.setText('Субтитры')
        for i,b in self.nav.items():b.setChecked(i==5)

    def manual_saved(self):
        if self.manual_page and self.manual_page.player:self.manual_page.player.stop()
        self.manual_page=None
        self.change_page(4)

    def _make_settings_page(self):
        content=self.scroll_page();l=vertical(content,18,(30,22,30,25))
        l.addWidget(label('Настроим под тебя','hero'))
        l.addWidget(label('Здесь всё, что нужно настроить один раз.','muted'))
        storage=GlassSurface();storage.setObjectName('glassPanel');sl=vertical(storage,10,(18,15,18,16))
        sl.addWidget(label('Где хранятся твои файлы','sectionHeading'))
        self.folder=QLineEdit(str(factory_project_root(SETTINGS)))
        self.media_root=QLineEdit(SETTINGS.get('media_root',''));self.media_root.setPlaceholderText('Папка медиатеки по умолчанию')
        self.export_folder=QLineEdit(SETTINGS.get('export_root',''));self.export_folder.setPlaceholderText('Папка экспорта по умолчанию')
        for title,field,action,tip in [('Проекты',self.folder,self.pick_folder,'Папка новых проектов'),('Медиатека',self.media_root,self.pick_media_root,'Другая папка создаёт отдельную базу. Для переноса копируй всю медиатеку.'),('Готовые видео',self.export_folder,self.pick_export_folder,'Уже сохранённые видео не перемещаются.')]:
            row=horizontal(space=10);name=label(title,'muted');name.setMinimumWidth(110);row.addWidget(name)
            field.setToolTip(tip);row.addWidget(field,1);pick=btn('Обзор','secondary',action);pick.setToolTip(tip);row.addWidget(pick);sl.addLayout(row)
        l.addWidget(storage)
        options=GlassSurface();options.setObjectName('glassPanel');ol=vertical(options,10,(18,15,18,16));ol.addWidget(label('Монтаж и внешний вид','sectionHeading'))
        self.model=QComboBox();self.model.addItems(['medium','large-v3']);self.model.setCurrentText(SETTINGS.get('whisper_model','medium'));self.model.setToolTip('large-v3 точнее на некоторых песнях, но работает дольше.')
        self.theme=QComboBox();self.theme.addItems(['Светлая','Тёмная']);self.theme.setCurrentIndex(1 if SETTINGS.get('theme')=='dark' else 0);self.theme.currentIndexChanged.connect(self.apply_theme)
        self.audio_mode=QComboBox();self.audio_mode.addItem('AAC 320 кбит/с · FFmpeg','aac320');self.audio_mode.setToolTip('AAC-LC, стерео, 320 кбит/с. Старые ролики с MP3 нужно повторно экспортировать.')
        for title,field in [('Распознавание текста',self.model),('Тема',self.theme),('Звук при экспорте',self.audio_mode)]:
            row=horizontal(space=12);row.addWidget(label(title,'muted'),1);field.setMinimumWidth(190);row.addWidget(field);ol.addLayout(row)
        self.demucs=GlassSwitch('Отделять вокал (Demucs)');self.demucs.setChecked(SETTINGS.get('separate_vocals',False));self.demucs.setToolTip('Требуется установленный Demucs.');ol.addWidget(self.demucs)
        l.addWidget(options)
        local=GlassSurface();local.setObjectName('glassPanel');lt=vertical(local,10,(18,15,18,16));h=horizontal(space=8);h.addWidget(label('Твои аккаунты','sectionHeading'),1);h.addWidget(btn('Эталоны','quiet',self.open_profiles));lt.addLayout(h)
        self.account_inputs={};self.font_status={}
        for account in ('1','2','3','4'):
            row=horizontal(space=10);row.addWidget(account_avatar(account,account_name(SETTINGS,account)))
            field=QLineEdit(account_name(SETTINGS,account));field.setMaxLength(40);self.account_inputs[account]=field;row.addWidget(field,1)
            status=label(caption_font_status(account),'muted',True);self.font_status[account]=status;row.addWidget(status,1)
            row.addWidget(btn('Шрифт','quiet',lambda checked=False,key=account:self.pick_caption_font(key)));lt.addLayout(row)
        l.addWidget(local)
        l.addWidget(btn('Сохранить настройки','primary',self.store_settings),0,Qt.AlignRight);l.addStretch()

    def _make_about_page(self):
        content=self.scroll_page();l=vertical(content,16,(29,28,29,25))
        l.addWidget(label('Твой TikTok Factory','hero'))
        c=card();body=vertical(c,15,(25,24,25,24))
        mark=QLabel();mark.setPixmap(QIcon(str(Path(__file__).resolve().parent/'assets'/'app_icon.png')).pixmap(72,72));body.addWidget(mark,0,Qt.AlignLeft)
        body.addWidget(label('Монтаж без рутины','sectionHeading'))
        body.addWidget(label('Автономный монтаж из локальной медиатеки: музыка, субтитры, эффекты и экспорт Remotion.','muted',True))
        body.addWidget(label('Твои материалы, твои стили. Всё работает локально.','muted',True))
        body.addWidget(label('Текст можно уточнить в редакторе субтитров.','muted',True))
        body.addWidget(label('Версия '+VERSION,'muted'))
        body.addWidget(btn('Открыть журнал ошибок','secondary',self.open_logs),0,Qt.AlignLeft)
        self.updates_btn=btn('↻  Проверить обновления','primary',self.check_updates)
        body.addWidget(self.updates_btn,0,Qt.AlignLeft)
        body.addWidget(label('Обновления загружаются из публичных GitHub Releases. При установке программа закроется, проекты и модели сохранятся.','muted',True))
        l.addWidget(c);l.addStretch()

    def check_updates(self):
        if self.busy():
            QMessageBox.information(self,'Выполняется задача','Проверка обновлений доступна после завершения обработки.');return
        if self.update_worker is not None and self.update_worker.isRunning():return
        self.updates_btn.setEnabled(False)
        self.updates_btn.setText('Проверяю GitHub…')
        self.update_worker=UpdateWorker('check')
        self.update_worker.finished.connect(self._update_finished)
        self.update_worker.start()

    def _update_finished(self):
        worker=self.update_worker
        if worker is None:return
        # The QThread has finished before any modal dialog or replacement.
        worker.wait()
        self.update_worker=None
        mode,result,error=worker.mode,worker.result,worker.error
        worker.deleteLater()
        if error is not None:self._update_failed(error)
        elif mode=='check':self._release_checked(result)
        else:self._installer_ready(result)

    def _update_progress(self,received,total):
        if total>0:
            percent=min(100,round(received*100/total))
            self.updates_btn.setText(f'Загрузка обновления · {percent}% ({received//1048576}/{total//1048576} МБ)')
        else:self.updates_btn.setText(f'Загрузка обновления · {received//1048576} МБ')

    def _update_failed(self,why):
        self._updating=False
        self.updates_btn.setEnabled(True)
        self.updates_btn.setText('↻  Проверить обновления')
        QMessageBox.warning(self,'Проблема обновления',why)

    def _release_checked(self,release):
        self.updates_btn.setEnabled(True)
        self.updates_btn.setText('↻  Проверить обновления')
        if release is None:
            QMessageBox.information(self,'Обновления','У тебя последняя версия '+VERSION)
            return
        if QMessageBox.question(self,'Доступна '+release['tag'],
                'Найдено обновление '+release['tag']+'. Скачать и установить?\n\n'+release['notes'][:350]) != QMessageBox.Yes:
            return
        if self.busy():
            QMessageBox.warning(self,'Занято','Дождись окончания монтажа.')
            return
        self._updating=True
        self.updates_btn.setEnabled(False)
        self.updates_btn.setText('Загружаю установщик…')
        self.update_worker=UpdateWorker('download',release)
        self.update_worker.progress.connect(self._update_progress)
        self.update_worker.finished.connect(self._update_finished)
        self.update_worker.start()

    def _installer_ready(self,path):
        self.updates_btn.setEnabled(True)
        self.updates_btn.setText('↻  Проверить обновления')
        if self.busy():
            self._updating=False
            QMessageBox.information(self,'Обновление скачано','Заверши текущую задачу и повтори проверку обновлений. Установщик уже сохранён.')
            return
        if self.manual_page is not None or self.subtitle_page is not None:
            if QMessageBox.question(self,'Установить обновление?','Сохрани изменения в редакторе перед установкой. Закрыть программу и установить обновление?')!=QMessageBox.Yes:
                self._updating=False
                return
        try:
            self.updates_btn.setText('Запускаю установщик…')
            self.updates_btn.setEnabled(False)
            launch_installer(Path(path))
        except Exception as exc:
            self._update_failed(str(exc))
            return
        # Do not keep the app executable locked after the installer starts.
        QApplication.instance().quit()

    def change_page(self,index):
        previous=self.pages.currentIndex()
        if previous==0 and index!=0 and hasattr(self,'drop') and self.drop.player:self.drop.player.pause()
        if self.pages.currentIndex()==5 and index!=5:
            for editor in (self.manual_page,self.subtitle_page):
                if editor:
                    player=getattr(editor,'player',None) or getattr(editor,'audio_player',None)
                    if player:player.pause()
        if index==3:
            if self.media_page is None:
                self.media_page=MediaPage(SETTINGS.get('media_root'),self)
                self.media_page.task.connect(self.set_task)
                old=self.pages.widget(3);self.pages.removeWidget(old);self.pages.insertWidget(3,self.media_page);old.deleteLater()
            else:self.media_page.refresh()
        elif index==4:
            if self.songs_page is None:
                self.songs_page=SongsPage(self,SETTINGS.get('media_root'))
                old=self.pages.widget(4);self.pages.removeWidget(old);self.pages.insertWidget(4,self.songs_page);old.deleteLater()
            else:self.songs_page.refresh()
        elif index==5:
            if self.manual_page is None and self.subtitle_page is None:
                self.subtitle_page=self.embed(5,SubtitleDialog(self,self.last_project))
        elif index==6:
            if self.profiles_page is None:
                self.profiles_page=self.embed(6,ProfilesDialog(self,self.folder.text().strip(),SETTINGS))
                self.profiles_page.task.connect(self.set_task)
            else:self.profiles_page.refresh()
        elif index==7:
            if self.projects_page is None:self.projects_page=self.embed(7,ProjectsDialog(self,SETTINGS.get('media_root'),SETTINGS))
            else:
                self.projects_page.refresh()
        if index==9:
            for i,a in enumerate(('1','2','3','4')):self.tg_account.setItemText(i,account_name(SETTINGS,a))
            self.telegram_preview();self.refresh_export_list()
        transition_to(self.pages,index)
        self.breadcrumb.setText(self.TITLES[index])
        for i,b in self.nav.items():b.setChecked(i==index)
        if index==0:self.refresh_dashboard()

    def set_audio(self,p):
        if self.busy():return False
        try:
            source=Path(p);lib=MediaLibrary(SETTINGS.get('media_root') or None)
            saved=lib.store_song(source)
            library=SongLibrary();library.register_audio(saved,source.name)
            record=library.load(saved) or {};title=record.get('filename',source.name)
        except Exception as exc:
            report_exception(exc,'Сохранение аудио в библиотеку')
            QMessageBox.warning(self,'Не удалось сохранить песню',str(exc));return False
        self.audio=str(saved)
        self.drop.set_track(str(saved),title)
        self.file_name.setText(str(saved))
        self.note('Песня сохранена в библиотеке. Готов к монтажу.')
        if self.songs_page:self.songs_page.refresh()
        return True

    def note(self,msg):
        self.status.setText(msg)
        if self.activity.isHidden() and self.busy():self.activity.show()
        self.log.append('• '+msg)
        bar=self.log.verticalScrollBar();bar.setValue(bar.maximum())

    def initial_check(self):
        try:factory_project_root(SETTINGS).mkdir(parents=True,exist_ok=True)
        except OSError as exc:
            self.note('Папка проектов недоступна: '+str(exc));self.change_page(1)

    def open_profiles(self):
        self.change_page(6)

    def import_template(self,account='1'):
        filename,_=QFileDialog.getOpenFileName(self,'ZIP проекта CapCut для аккаунта '+account,'',
                                               'Архив проекта (*.zip)')
        if not filename:return
        try:
            with zipfile.ZipFile(filename) as z:
                if not any(x.endswith('/draft_content.json') for x in z.namelist()):
                    raise ValueError('Это не ZIP-шаблон CapCut с draft_content.json.')
            from builder import load_original_zip
            data=load_original_zip(filename)[0]
            if [t['type'] for t in data['tracks'][:3]]!=['video','text','audio']:
                raise ValueError('Нужны дорожки video, text, audio в порядке исходного проекта.')
            dest=USER_TEMPLATE_ZIP if account=='1' else MediaLibrary().root/'account_2.zip'
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_suffix('.new');shutil.copy2(filename,tmp);tmp.replace(dest)
        except Exception as exc:
            QMessageBox.warning(self,'Не удалось импортировать',str(exc));return
        QMessageBox.information(self,'Шаблон сохранён',
            'Импортировано локально. При последующих обновлениях шаблон останется на компьютере.')

    def open_logs(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOG_FILE.parent)))

    def pick_folder(self):
        current=self.folder.text().strip()
        p=QFileDialog.getExistingDirectory(self,'Папка проектов TikTok Factory',current if accessible_project_folder(current) else str(Path.home()))
        if p:self.folder.setText(p)

    def store_settings(self):
        p=self.folder.text().strip()
        try:
            if not p:raise ValueError('Укажи папку проектов.')
            Path(p).mkdir(parents=True,exist_ok=True)
        except (OSError,ValueError) as exc:
            QMessageBox.warning(self,'Папка недоступна',str(exc));return False
        if self.busy():
            QMessageBox.warning(self,'Занято','Сначала заверши обработку.');return False
        try:names={a:validate_account_name(f.text()) for a,f in self.account_inputs.items()}
        except ValueError as exc:QMessageBox.warning(self,'Аккаунты',str(exc));return False
        previous_root=SETTINGS.get('media_root','')
        for a,name in names.items():SETTINGS['account_'+a+'_name']=name
        SETTINGS.update({'provider':'local','api_key':'','factory_projects_folder':p,
                         'media_root':self.media_root.text().strip(),'export_root':self.export_folder.text().strip(),'theme':'dark' if self.theme.currentIndex() else 'light',
                         'whisper_model':self.model.currentText(),'export_audio_mode':self.audio_mode.currentData(),
                         'separate_vocals':self.demucs.isChecked()})
        save_settings(SETTINGS)
        if previous_root!=SETTINGS.get('media_root',''):
            for index in (3,4):
                old=self.pages.widget(index);self.pages.removeWidget(old);self.pages.insertWidget(index,QWidget());old.deleteLater()
            self.media_page=None;self.songs_page=None
        if self.profiles_page:
            self.profiles_page.folder=Path(p);self.profiles_page.set_names(SETTINGS)
        self.note('Настройки сохранены.')
        self.change_page(0)
        return True

    def apply_theme(self,index):
        SETTINGS['theme']='dark' if index else 'light'
        apply_appearance(bool(index))
        self.refresh_icons()
        if self.media_page:self.media_page.grid.viewport().update()
        if self.subtitle_page:self.subtitle_page.wave.update()
        if self.manual_page:self.manual_page.wave.update()
        save_settings(SETTINGS)

    def pick_export_folder(self):
        p=QFileDialog.getExistingDirectory(self,'Папка готовых MP4')
        if p:self.export_folder.setText(p)

    def pick_media_root(self):
        p=QFileDialog.getExistingDirectory(self,'Папка медиатеки')
        if p:self.media_root.setText(p)

    def open_media(self):
        self.change_page(3)

    def open_projects(self):
        self.change_page(7)

    def start(self):
        if self.busy():
            self.status.setText('Другая задача выполняется.');return
        if not self.audio or not Path(self.audio).is_file():
            QMessageBox.warning(self,'Нет музыки','Сначала выбери аудиофайл.');return
        try:factory_project_root(SETTINGS).mkdir(parents=True,exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(self,'Папка проектов недоступна',str(exc));self.change_page(1);return
        self._auto_export_requested=self.auto_export.isChecked()
        if self._auto_export_requested:
            try:record=SongLibrary().load(Path(self.audio))
            except Exception:record=None
            if not record or not record.get('verified') or not record.get('rows'):
                QMessageBox.information(self,'Проверь песню','Для автоэкспорта сначала сохрани проверенный текст и таймкоды в библиотеке. Можно отключить автоэкспорт для чернового монтажа.')
                self.open_manual(self.audio);return
        counts=self.selected_counts()
        if not sum(counts.values()):
            QMessageBox.information(self,'Аккаунт','Выбери количество проектов.');return
        if self.drop.player:self.drop.player.pause()
        self.activity.show()
        self.start_batch_clock(sum(counts.values()),'montage')
        self.build_btn.setText('◌   Создаю проекты…')
        self.build_btn.setProperty('working', True)
        self.build_btn.style().unpolish(self.build_btn)
        self.build_btn.style().polish(self.build_btn)
        self.build_btn.setEnabled(False)
        self.stage.setText('●  В процессе')
        self.header.status.setText('●  Монтирую')
        self.progress.setRange(0,0);self.progress_text.setText('…')
        self.note('Запускаю автоматическую сборку...')
        self.set_task('Подготовка монтажа',None)
        self.worker=RenderWorker(self.audio,SETTINGS,counts)
        self.worker.update.connect(self.render_status)
        self.worker.result.connect(self.finish)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.after_render_finished)
        self.worker.start()

    def render_status(self,msg):
        import re
        m=re.match(r'Готово проектов: (\d+)/(\d+)',msg)
        percent=round(int(m[1])*100/int(m[2])) if m else None
        self.status.setText(msg);self.set_task(msg,percent)
        if percent is not None:
            self.progress.setRange(0,100);self.progress.setValue(percent)

    def finish(self,path,info):
        self.last_project=Path(path)
        self.build_btn.setEnabled(True)
        self.build_btn.setProperty('working', False)
        self.build_btn.setText('✓   Проект готов — создать ещё')
        self.build_btn.style().unpolish(self.build_btn)
        self.build_btn.style().polish(self.build_btn)
        self.project_btn.setEnabled(True)
        self.progress.setRange(0,100);self.progress.setValue(100)
        self.stage.setText('✓  Готово')
        self.header.status.setText('●  Готово')
        self.note(f"Проект собран: {info.get('clips',0)} видеофрагментов, {info.get('captions',0)} субтитров.")
        self.set_task('Готово проектов: '+str(info.get('total',1)),100)
        self.refresh_dashboard()
        if self._auto_export_requested:
            if self.batch_clock:
                now=time.perf_counter();self.batch_clock['montage']+=now-self.batch_clock['phase_start'];self.batch_clock.update(phase='waiting',phase_start=now)
            self.pending_exports=info.get('projects',[str(path)])
            return
        self.end_batch_phase(info.get('total',1))
        QMessageBox.information(self,'Проект готов',
           f"Создано проектов: {info.get('total',1)}. Проекты доступны в истории.\n\n"+'\n'.join(info.get('projects',[str(path)])))

    def failed(self,msg):
        self.end_batch_phase(failed=True)
        self.build_btn.setEnabled(True)
        self.build_btn.setProperty('working', False)
        self.build_btn.setText('✦   Создать проект')
        self.build_btn.style().unpolish(self.build_btn)
        self.build_btn.style().polish(self.build_btn)
        self.progress.setRange(0,100);self.progress.setValue(0)
        self.stage.setText('!  Ошибка')
        self.header.status.setText('●  Ожидает')
        self.note('ОШИБКА: '+msg)
        self.set_task('Ошибка монтажа: '+msg,0)
        QMessageBox.critical(self,'Не удалось создать проект',msg)
        if any(s in msg for s in ('Whisper распознал слишком мало',
                                  'Whisper не смог', 'Не удалось надёжно распознать')):
            if QMessageBox.question(self,'Ручной ввод текста?',
                    'Whisper не смог распознать эту песню. Открыть редактор библиотеки '
                    'и вручную сохранить слова с таймкодами?')==QMessageBox.Yes:
                QTimer.singleShot(150,lambda:self.open_manual(self.audio))

    def open_project_folder(self):
        if self.last_project and self.last_project.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_project)))

    def open_captions(self):
        self.change_page(5)

    def open_library(self):
        self.change_page(4)


    def closeEvent(self,event):
        if self.busy():
            QMessageBox.information(self,'Выполняется задача',
                'Сейчас идёт обработка. Дождись её завершения, чтобы не повредить проект.')
            event.ignore()
            return
        event.accept()


def packaged_ui_smoke():
    """Run the actual font and widget path, with durable CI diagnostics."""
    import json
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtGui import QRawFont
    result_path=Path(os.environ.get('STUDIO_UI_SMOKE_RESULT',str(LOG_FILE.parent/'ui-smoke.json')))
    result_path.parent.mkdir(parents=True,exist_ok=True)
    messages=[]
    result={'ok':False,'stage':'before QApplication','frozen':bool(getattr(sys,'frozen',False))}
    def save():
        result_path.write_text(json.dumps(result,ensure_ascii=True,indent=2),encoding='utf-8')
    def qt_message(mode,context,message):
        messages.append(str(message))
        if len(messages)>100:messages.pop(0)
        if 'Fatal' in str(mode):
            result['qt_messages']=messages
            save()
    save()
    previous=qInstallMessageHandler(qt_message)
    try:
        # Use the same entry point and font loader as the real GUI.
        QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
        app=QApplication(sys.argv)
        app.setStyle('Fusion')
        result['stage']='font registration';save()
        apply_appearance(True)
        family=load_ui_font()
        registration=app.property('studioFontRegistration') or {}
        result.update(family=family,registration=registration,platform=app.platformName())
        raw=QRawFont.fromFont(QFont(family,14))
        glyphs=raw.glyphIndexesForString('Что сегодня монтируем? 0123456789') if raw.isValid() else []
        result.update(raw_family=raw.familyName() if raw.isValid() else '',glyphs=list(glyphs))
        if family!='Inter Tight' or 'Inter Tight' not in registration.get('InterTight.ttf',[]) or not glyphs or not all(glyphs):
            raise RuntimeError('Bundled Inter Tight Cyrillic font not registered or not selected')
        result['stage']='render label';save()
        sample=QLabel('Что сегодня монтируем? 0123456789')
        sample.setObjectName('hero');sample.resize(800,100);sample.ensurePolished()
        image=sample.grab().toImage()
        if image.isNull():raise RuntimeError('Cannot rasterize UI label')
        result.update(ok=True,stage='complete')
        return 0
    except Exception as exc:
        result.update(error=str(exc),traceback=traceback.format_exc())
        report_exception(exc,'Packaged UI font smoke test')
        return 72
    finally:
        result['qt_messages']=messages
        save()
        qInstallMessageHandler(previous)


def main():
    # Bundled FFmpeg and Chromium in the installed Windows EXE distribution.
    if getattr(sys,'frozen',False):
        base=Path(sys.executable).resolve().parent
        os.environ['PATH']=str(base)+os.pathsep+os.environ.get('PATH','')
        browser=base/'ms-playwright'
        if browser.is_dir():os.environ['PLAYWRIGHT_BROWSERS_PATH']=str(browser)
    # Durable crash log, including Qt's hidden Windows launch without console.
    install_crash_logger()
    # This also runs inside the packaged EXE during the Windows build.
    # It catches packaging/codec problems before users download an installer.
    if len(sys.argv) == 3 and sys.argv[1] in ('--self-test-media', '--self-test-video'):
        try:
            from builder import media_info
            if sys.argv[1] == '--self-test-media':
                details = media_info(Path(sys.argv[2]), 'audio')
                if details['duration'] <= 0:
                    raise ValueError('Empty audio duration')
            else:
                import tempfile
                from auto_pipeline import convert_for_capcut
                with tempfile.TemporaryDirectory(prefix='capcut_video_smoke_') as temp:
                    output = Path(temp) / 'converted.mp4'
                    convert_for_capcut(Path(sys.argv[2]), output)
                    result = media_info(output, 'video')
                    if result['width'] != 720 or result['height'] != 1280:
                        raise ValueError(f'Unexpected output resolution: {result}')
            return 0
        except Exception as exc:
            report_exception(exc, 'Packaged audio/video smoke test')
            return 71
    # Give this Python-based app its own Windows taskbar identity and icon.
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('TikTokFactory.Desktop')
        except Exception:
            pass
    if len(sys.argv)==2 and sys.argv[1]=='--self-test-ui':
        return packaged_ui_smoke()
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app=QApplication(sys.argv)
    icon_path = Path(__file__).resolve().parent / 'assets' / 'app_icon.ico'
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    app.setStyle('Fusion')
    app.setFont(QFont('Inter Tight',10))
    apply_appearance(SETTINGS.get('theme')=='dark')
    window=MainWindow()
    if icon_path.is_file():app.setWindowIcon(QIcon(str(icon_path)))
    if icon_path.is_file():window.setWindowIcon(QIcon(str(icon_path)))
    if '--classic' in sys.argv:
        window.show()
    else:
        try:
            from glass_production import start_glass
            glass_engine,glass_bridge,glass_window=start_glass(window,SETTINGS)
            if '--self-test-glass' in sys.argv:
                from glass_production import smoke_glass
                return smoke_glass(app,glass_engine,glass_bridge,glass_window)
        except Exception as exc:
            report_exception(exc,'Glass integration startup')
            if '--self-test-glass' in sys.argv:return 73
            QMessageBox.warning(window,'Glass Factory','Не удалось запустить Glass. Открываю рабочий интерфейс: '+str(exc))
            window.show()
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
