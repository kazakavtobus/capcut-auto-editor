"""Visual regression checks: actual Qt raster output, controls and navigation.
Screenshots use generated sample assets only, never a user's library.
"""
import os,sys,tempfile,json,unittest
from unittest.mock import patch
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
# Isolate every profile, library and settings write before importing application.
ROOT=tempfile.TemporaryDirectory()
os.environ['LOCALAPPDATA']=ROOT.name
from PySide6.QtWidgets import QApplication,QComboBox,QAbstractSpinBox,QAbstractItemView,QStyleOptionViewItem,QStyle
from PySide6.QtCore import Qt,QRect
from PySide6.QtTest import QTest
from PySide6.QtGui import QColor,QImage,QPalette,QPainter,QRawFont,QFont,QFontInfo,QLinearGradient,QPen
from app import MainWindow,SETTINGS
from desktop_ui import apply_appearance,asset_colors
from glass_ui import load_ui_font
from studio_media import MediaLibrary

def rgb(pixel):
    return (pixel.red(),pixel.green(),pixel.blue())

def near(a,b,tolerance=12):
    return max(abs(x-y) for x,y in zip(a,b))<=tolerance

def count_color(img,hex_color,tolerance=20):
    target=rgb(QColor(hex_color))
    return sum(near(rgb(img.pixelColor(x,y)),target,tolerance)
               for y in range(img.height()) for x in range(img.width()))

class VisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=QApplication.instance() or QApplication([])
        cls.q.setStyle('Fusion')
        family=load_ui_font()
        if (Path(__file__).parent/'assets'/'fonts'/'InterTight.ttf').exists():
            assert family=='Inter Tight',f'Bundled typeface was not selected: {family}'
        raw=QRawFont.fromFont(QFont(family,14))
        assert raw.isValid() and all(raw.glyphIndexesForString('Что сегодня монтируем? 0123456789')), 'Missing Cyrillic / digits in actual font'
        SETTINGS['media_root']=str(Path(ROOT.name)/'media')
        SETTINGS['projects_folder']=ROOT.name
        SETTINGS['factory_projects_folder']=ROOT.name
        cls.library=MediaLibrary(SETTINGS['media_root'])
        for i in range(6):
            k=f'sample{i}';preview=cls.library.root/'previews'/(k+'.jpg')
            # Uniform mid-gray proves the cover fills its frame: no bars.
            image=QImage(180,320,QImage.Format_RGB32);image.fill(QColor('#999999'));image.save(str(preview))
            path=cls.library.root/'clips'/(k+'.mp4');path.write_bytes(b'fixture')
            with cls.library.connect() as c:
                c.execute('INSERT INTO sources VALUES(?,?,?,?)',(k,'Ночной город '+str(i+1),str(path),'Город'))
                c.execute('INSERT INTO clips(id,source,idx,path,preview) VALUES(?,?,?,?,?)',(k,k,i,str(path),str(preview)))
        from song_library import SongLibrary
        sl=SongLibrary();sl.directory.mkdir(parents=True,exist_ok=True)
        (sl.directory/('a'*64+'.json')).write_text(json.dumps({'sha256':'a'*64,'filename':'Тестовая песня.mp3','verified':True,'captions':[{'start':0,'end':1,'text':'Текст'}]},ensure_ascii=False),encoding='utf-8')
        cls.out=Path(os.environ.get('STUDIO_VISUAL_DIR','visual-results'));cls.out.mkdir(parents=True,exist_ok=True)
    def settle(self):
        for _ in range(4):self.q.processEvents()
    def test_render_all_pages_both_themes_and_sizes(self):
        # Replace before construction: QTimer captures the callback at startup.
        with patch.object(MainWindow,'initial_check',lambda self:None):
            w=MainWindow()
        w.show();w.activateWindow();self.settle()
        w.change_page(1)
        w.account_inputs['1'].setText('Ночной Хулиган')
        w.account_inputs['2'].setText('Второй канал')
        w.account_inputs['3'].setText('Frozen Test')
        w.account_inputs['4'].setText('Green Music')
        self.assertTrue(w.store_settings())
        self.assertEqual(w.account_titles['1'].text(),'Ночной Хулиган')
        self.assertEqual(w.account_titles['2'].text(),'Второй канал')
        self.assertEqual(w.account_titles['3'].text(),'Frozen Test')
        self.assertEqual(w.account_titles['4'].text(),'Green Music')
        self.assertEqual(set(w.counts),{'1','2','3','4'})
        self.assertTrue(w.windowFlags()&Qt.FramelessWindowHint)
        self.assertEqual(w.delivery_mode.currentIndex(),0)
        self.assertTrue(w.connection_panel.isHidden());self.assertTrue(w.manual_delivery_panel.isHidden())
        w.change_page(6)
        self.assertEqual(w.profiles_page.titles['2'].text(),'Второй канал')
        # Choosing a new export must overwrite the previous song and infer account.
        w.change_page(9)
        w.tg_song.setText('Старое название')
        w.tg_account.setCurrentIndex(0)
        sample=str(Path(ROOT.name)/'Аккаунт 2 — Ночной Хулиган - Сумасшедшая (TT).mp4')
        with patch('app.QFileDialog.getOpenFileName',return_value=(sample,'')):
            w.telegram_pick()
        self.assertEqual(w.tg_account.currentData(),'2')
        self.assertEqual(w.tg_song.text(),'Ночной Хулиган - Сумасшедшая (TT)')
        with patch('app.QFileDialog.getOpenFileName',return_value=(str(Path(ROOT.name)/'Новая песня.mp4'),'')):
            w.telegram_pick()
        self.assertIsNone(w.tg_account.currentData())
        self.assertEqual(w.tg_song.text(),'Новая песня')
        for dark in (False,True):
            theme='dark' if dark else 'light'
            w.theme.setCurrentIndex(int(dark));apply_appearance(dark)
            for width,height in ((820,620),(1150,760),(1536,900)):
                w.resize(width,height);self.settle()
                self.assertEqual(w.width(),width)
                w.change_page(0);QTest.qWait(310);self.settle()
                self.assertTrue(all(QRawFont.fromFont(w.account_titles['1'].font()).glyphIndexesForString('Ночной Хулиган 0123')))
                # Read and inspect real drawn digits, not just the backing number.
                for account in ('1','2','3','4'):
                    control=w.counts[account]
                    for value in (0,1,9,10,20):
                        control.setValue(value);self.settle()
                        self.assertEqual(control.number.text(),str(value))
                        self.assertEqual(control.minus.isEnabled(),value>0)
                        self.assertEqual(control.plus.isEnabled(),value<20)
                        img=control.number.grab().toImage()
                        self.assertGreater(count_color(img,'#eef0f4' if dark else '#20242c'),12,(theme,width,value))
                    control.setValue(1 if account=='1' else 0)
                w.counts['1'].plus.click();self.assertEqual(w.counts['1'].value(),2)
                w.set_account_visible('1',False);self.assertEqual(w.selected_counts()['1'],0);self.assertEqual(w.counts['1'].value(),2)
                w.set_account_visible('1',True);self.assertEqual(w.selected_counts()['1'],2)
                w.counts['3'].setValue(2);w.set_account_visible('3',False);self.assertEqual(w.selected_counts()['3'],0);self.assertEqual(w.counts['3'].value(),2)
                w.set_account_visible('3',True);self.assertEqual(w.selected_counts()['3'],2);w.counts['3'].setValue(0)
                self.assertIn('2',w.build_btn.text());w.counts['1'].minus.click()
                for page in (0,3,4,5,6,7,8,9,1,2):
                    w.change_page(page);QTest.qWait(310);self.settle()
                    self.assertEqual(w.pages.currentIndex(),page)
                    self.assertTrue(w.pages.currentWidget().isVisible())
                    img=w.grab();self.assertTrue(img.save(str(self.out/f'{theme}-{width}-{page}.png')))
                    if page==3:
                        grid=w.media_page.grid
                        self.assertEqual(grid.count(),6)
                        self.assertTrue(w.media_page.search.isHidden());self.assertTrue(w.media_page.filter.isHidden())
                        grid.clearSelection();self.settle()
                        grid.scrollToItem(grid.item(0),QAbstractItemView.ScrollHint.PositionAtTop);self.settle()
                        rect=grid.visualItemRect(grid.item(0))
                        self.assertTrue(rect.isValid(),(theme,width,rect))
                        # Real viewport snapshot: assert that the first cover is visible,
                        # sampling only coordinates that are inside the viewport.
                        im=grid.viewport().grab().toImage();dpr=im.devicePixelRatio()
                        # Sample the cover away from its play/menu/duration overlays.
                        # The delegate paints its image at y=13, height=card height-48.
                        cover_y=13+max(60,rect.height()-10-48)//2
                        for x in (rect.left()+22,rect.right()-22):
                            px,py=round(x*dpr),round((rect.top()+cover_y)*dpr)
                            self.assertTrue(0<=px<im.width() and 0<=py<im.height(),(theme,width,rect))
                            self.assertTrue(near(rgb(im.pixelColor(px,py)),(153,153,153),25),(theme,width,rect))
                        # Also render the complete card independently of scroll clipping.
                        # Use the exact delegate and item model from the visible gallery.
                        def check_full_card(selected=False):
                            card=QImage(rect.width(),rect.height(),QImage.Format.Format_RGB32)
                            card.fill(QColor('#ff00ff'))
                            opt=QStyleOptionViewItem()
                            opt.rect=QRect(0,0,rect.width(),rect.height())
                            opt.font=grid.font();opt.palette=grid.palette()
                            opt.state=QStyle.StateFlag.State_Selected if selected else QStyle.StateFlag.State_None
                            painter=QPainter(card)
                            try:grid.itemDelegate().paint(painter,opt,grid.indexFromItem(grid.item(0)))
                            finally:painter.end()
                            for x in (22,card.width()-22):
                                self.assertTrue(near(rgb(card.pixelColor(x,cover_y)),(153,153,153),25),(theme,width,selected,x,cover_y,rgb(card.pixelColor(x,cover_y))))
                            # Sample outside the text and away from the rounded corners.
                            footer=rgb(card.pixelColor(card.width()//2,card.height()-9))
                            self.assertTrue(near(footer,rgb(QColor(asset_colors(dark,selected)['surface'])),25),(theme,width,selected,footer))
                            self.assertTrue(card.save(str(self.out/f'{theme}-{width}-card-{selected}.png')))
                        check_full_card()
                        grid.setCurrentRow(0);self.settle()
                        self.assertTrue(grid.item(0).isSelected())
                        grid.viewport().grab().save(str(self.out/f'{theme}-{width}-selected.png'))
                        check_full_card(True)
                        # Search and empty state must also render correctly.
                        w.media_page.search.setText('не существует');self.settle()
                        self.assertEqual(grid.count(),0);self.assertTrue(w.media_page.empty.isVisible())
                        w.media_page.clear_media_filters();self.settle();self.assertEqual(grid.count(),6)
                    if page==4:
                        w.songs_page.song_state.setCurrentIndex(1);w.songs_page.clear_song_filters();self.assertEqual(w.songs_page.song_state.currentIndex(),0)
                    if page==7:
                        self.assertEqual(w.projects_page.objectName(),'embeddedPage');w.projects_page.sort_filter.setCurrentIndex(2);w.projects_page.clear_filters();self.assertEqual(w.projects_page.sort_filter.currentIndex(),0)
                    if page==5:
                        editor=w.subtitle_page;self.assertEqual(editor.objectName(),'embeddedPage');self.assertEqual(type(editor.table).__name__,'PhraseTable');hits=[];editor.space_playback.action=lambda:hits.append(1)
                        editor.table.setFocus();self.settle();QTest.keyClick(editor.table,Qt.Key_Space);self.assertEqual(hits,[1])
                    if page==1:
                        w.model.showPopup();self.settle()
                        self.assertTrue(w.model.view().isVisible())
                        w.model.view().grab().save(str(self.out/f'{theme}-{width}-combo.png'))
                        w.model.hidePopup();self.settle()
                w.open_manual();self.settle()
                self.assertIsNotNone(w.manual_page)
                self.assertTrue(w.manual_page.isVisible())
                editor=w.manual_page;hits=[];editor.space_playback.action=lambda:hits.append(1)
                editor.table.setFocus();self.settle();QTest.keyClick(editor.table,Qt.Key_Space);self.assertEqual(hits,[1])
                editor.lyrics.setFocus();self.settle();QTest.keyClick(editor.lyrics,Qt.Key_Space);self.assertEqual(hits,[1]);self.assertIn(' ',editor.lyrics.toPlainText())
                w.grab().save(str(self.out/f'{theme}-{width}-manual.png'))
                w.manual_page.reject();self.settle()
        w.close();self.settle()


    def test_showcase_populated_dashboard(self):
        import math, random, struct, wave, time
        from PySide6.QtCore import QRectF
        # The regression check above uses gray fixtures for pixel assertions.
        # This second capture shows the actual widgets with deterministic sample data.
        for i in range(6):
            rng=random.Random(i+10)
            preview=self.library.root/'previews'/f'sample{i}.jpg'
            image=QImage(320,560,QImage.Format_RGB32)
            painter=QPainter(image);painter.setRenderHint(QPainter.Antialiasing)
            gradient=QLinearGradient(0,0,320,560);gradient.setColorAt(0,QColor('#191b26'));gradient.setColorAt(.62,QColor('#4c4a51'));gradient.setColorAt(1,QColor('#14151b'));painter.fillRect(image.rect(),gradient)
            # Original abstract city illustration, generated only for test screenshots.
            for j in range(10):
                x=j*34-10;height=rng.randint(80,240);top=360-height
                painter.fillRect(x,top,29,height,QColor(rng.randint(20,40),rng.randint(21,40),rng.randint(28,48)))
                for wy in range(top+12,345,17):
                    for wx in range(x+4,x+24,8):
                        if rng.random()<.30:painter.fillRect(wx,wy,4,6,QColor('#a39b85'))
            painter.fillRect(0,360,320,200,QColor('#25262a'))
            painter.setPen(QPen(QColor('#b2a8b7'),2));painter.drawLine(150,365,45,559);painter.drawLine(170,365,275,559)
            painter.setPen(QPen(QColor('#dedbe0'),2))
            for j in range(170):painter.drawPoint(rng.randrange(320),rng.randrange(560))
            painter.end();image.save(str(preview))
        with self.library.connect() as c:
            for i in range(4):
                path=Path(ROOT.name)/f'Ночной город — тест TT{i+1}';path.mkdir(exist_ok=True)
                c.execute('INSERT OR IGNORE INTO renders(account,path,created,sequence,song) VALUES(?,?,?,?,?)',('1',str(path),time.time()-i*600,json.dumps([f'sample{i}']),'a'*64))
        track=Path(ROOT.name)/'Тестовая песня.wav'
        with wave.open(str(track),'wb') as audio:
            audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(8000)
            audio.writeframes(b''.join(struct.pack('<h',int(12000*(.15+.85*abs(math.sin(i/1100)))*math.sin(i*2*math.pi*220/8000))) for i in range(8000*12)))
        SETTINGS['theme']='dark';SETTINGS['montage_hidden_accounts']=[];SETTINGS['montage_counts']={'1':3,'2':2,'3':1,'4':1}
        apply_appearance(True)
        with patch.object(MainWindow,'initial_check',lambda self:None):
            w=MainWindow()
        w.resize(1440,940);w.show();w.activateWindow()
        w.set_audio(str(track));w.refresh_dashboard()
        # Real decoder runs asynchronously; capture only after it has a chance to finish.
        for _ in range(30):
            QTest.qWait(100)
            if w.drop.wave.peaks:break
        self.assertTrue(w.drop.wave.peaks,'Real sample waveform was not decoded')
        w.grab().save(str(self.out/'showcase-montage.png'))
        w.change_page(3);QTest.qWait(250);self.settle()
        w.grab().save(str(self.out/'showcase-media.png'))
        w.close();self.settle()

if __name__=='__main__':
    unittest.main(verbosity=2)
