import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from studio_pipeline import build_factory,reference_style,factory_project_root
from remotion_export import timeline,raster_caption
from PIL import Image

class FactoryTests(unittest.TestCase):
    def test_build_without_external_editor_or_template(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);audio=root/'song.mp3';audio.write_bytes(b'music')
            clips=[]
            for i in range(5):
                p=root/f'v{i}.mp4';p.write_bytes(b'video');clips.append(p)
            with patch('studio_pipeline.profile_template',side_effect=FileNotFoundError),patch('studio_pipeline.media_info',return_value={'duration':5000000}):
                style=reference_style('1')
                project,info=build_factory(audio,clips,root,'factory',[1000000,2000000,3000000,4000000,5000000],[(0,1000000,'Тест')],'1',style)
            (project/'AutoAssets'/'sources.json').write_text(json.dumps({'account':'1'}))
            plan=timeline(project)
            self.assertEqual(plan['fontName'],'InterTight-SemiBoldItalic.ttf')
            self.assertEqual(plan['durationFrames'],150)
            self.assertEqual(len(plan['videos']),5)
            self.assertEqual(info['captions'],1)
            self.assertTrue((project/'AutoAssets'/'song.mp3').is_file())
    def test_raster_font_pixels_differ(self):
        import os
        fonts=Path(os.environ['WINDIR'])/'Fonts'
        with tempfile.TemporaryDirectory() as temp:
            a=Path(temp)/'a.png';b=Path(temp)/'b.png'
            cap={'fontSize':69,'text':'Съешь ещё этих мягких булок','color':'#ffffff'}
            raster_caption(cap,fonts/'arial.ttf',a);raster_caption(cap,fonts/'times.ttf',b)
            self.assertNotEqual(a.read_bytes(),b.read_bytes())
            with Image.open(a) as im:self.assertIsNotNone(im.getbbox())
    def test_timeline_move_and_trim(self):
        from waveform_editor import retime
        self.assertEqual(retime(2,4,'move',1,0,7),(3,5))
        self.assertEqual(retime(2,4,'move',10,0,7),(5,7))
        self.assertEqual(retime(2,4,'start',-.97,0,7,(1,),.05),(1,4))
        self.assertEqual(retime(2,4,'end',10,0,7),(2,7))
    def test_ember_uses_mono_footage_centered_russo_without_backplate(self):
        from studio_pipeline import prepare_cycle_files
        from studio_media import MediaLibrary,ffmpeg
        from remotion_export import find_font,stage_caption_font
        import av
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);lib=MediaLibrary(root/'library')
            original=root/'color.mp4'
            ffmpeg(['-f','lavfi','-i','color=c=red:size=180x320:rate=30:duration=5','-c:v','libx264','-pix_fmt','yuv420p',original])
            self.assertEqual(lib.import_video(original,'Город'),1)
            row=lib.choose(1,require_original=True)[0]
            paths=prepare_cycle_files([row],root,color=False)
            def chroma(path):
                with av.open(str(path)) as container:
                    rgb=next(container.decode(video=0)).to_ndarray(format='rgb24').astype('int16')
                    return abs(rgb[:,:,0]-rgb[:,:,1]).mean()
            self.assertLess(chroma(row['path']),4)
            self.assertLess(chroma(paths[0]),4)
            audio=root/'song.mp3';audio.write_bytes(b'music')
            with patch('studio_pipeline.media_info',return_value={'duration':5000000}):
                project,_=build_factory(audio,paths,root,'ember',[1800000,3400000,5000000],[(0,1000000,'Тест')],'2',reference_style('2'))
            (project/'AutoAssets'/'sources.json').write_text(json.dumps({'account':'2'}))
            plan=timeline(project)
            self.assertEqual(plan['fontName'],'RussoOne-Regular.ttf')
            self.assertEqual(plan['fontWeight'],400)
            self.assertTrue(all(not v['lut'] and v['look']=='ember-v1' for v in plan['videos']))
            self.assertEqual((plan['captions'][0]['x'],plan['captions'][0]['y']),(0,0))
            font=find_font(plan['fontName'],'Тест')
            staged,_=stage_caption_font(font,plan['fontName'],root)
            img=raster_caption(plan['captions'][0],staged,None)
            self.assertIsNotNone(img.getbbox())
            self.assertEqual(img.getpixel((0,0))[3],0)
            self.assertEqual(img.getpixel((img.width-1,img.height-1))[3],0)
    def test_frozen_profile_and_exact_font(self):
        from remotion_export import find_font,stage_caption_font
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);audio=root/'song.mp3';audio.write_bytes(b'music')
            source=root/'v.mp4';source.write_bytes(b'video')
            with patch('studio_pipeline.media_info',return_value={'duration':5000000}):
                project,_=build_factory(audio,[source],root,'frozen',[2500000,5000000],[(0,2000000,'Первая фраза'),(2000000,5000000,'Вторая фраза')],'3',reference_style('3'))
            (project/'AutoAssets'/'sources.json').write_text(json.dumps({'account':'3'}))
            plan=timeline(project)
            self.assertEqual(plan['account'],'3')
            self.assertEqual(plan['fps'],60)
            self.assertEqual(plan['durationFrames'],300)
            self.assertEqual(plan['audio']['frames'],300)
            self.assertEqual(plan['captions'][1]['start'],120)
            self.assertEqual(plan['fontName'],'SegoeUI-Semibold.ttf')
            self.assertEqual(plan['fontWeight'],600)
            self.assertEqual(plan['captions'][0]['fontSize'],46.0)
            self.assertTrue(all(v['look']=='frozen-v1' and not v['lut'] for v in plan['videos']))
            self.assertEqual(len(plan['captions']),2)
            self.assertEqual(plan['sceneSeed'],timeline(project)['sceneSeed'])
            font=find_font(plan['fontName'],'Первая фраза')
            staged,_=stage_caption_font(font,plan['fontName'],root)
            img=raster_caption(plan['captions'][0],staged,None)
            self.assertIsNotNone(img.getbbox())
            self.assertEqual(img.getpixel((0,0))[3],0)
    def test_original_mp3_mux_preserves_packets(self):
        from remotion_export import audio_mode,audio_packets,mux_original_audio
        from studio_media import ffmpeg
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'song.mp3';video=root/'silent.mp4'
            ffmpeg(['-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=1','-ac','2','-c:a','libmp3lame','-b:a','320k',source])
            ffmpeg(['-f','lavfi','-i','color=black:s=360x640:r=30:d=1','-an','-c:v','libx264','-pix_fmt','yuv420p',video])
            self.assertEqual(audio_mode({}),'aac320')
            self.assertEqual(audio_mode({'export_audio_mode':'original_mp3'}),'aac320')
            out=mux_original_audio(video,source,root/'original.mp4','original_mp3')
            self.assertEqual(audio_packets(source)[1:],audio_packets(out)[1:])
            self.assertIn(audio_packets(out)[0],('mp3','mp3float'))
            self.assertEqual(audio_packets(out)[1],44100)
            self.assertEqual(audio_packets(out)[2],2)
            aac=mux_original_audio(video,source,root/'aac.mp4','aac320')
            self.assertEqual(audio_packets(aac)[0],'aac')
            self.assertEqual(audio_packets(aac)[1:3],(44100,2))
    def test_green_profile_beats_font_and_timeline(self):
        from remotion_export import find_font,stage_caption_font
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);audio=root/'song.mp3';audio.write_bytes(b'music')
            source=root/'v.mp4';source.write_bytes(b'video')
            with patch('studio_pipeline.media_info',return_value={'duration':5000000}):
                project,_=build_factory(audio,[source],root,'green',[2700000,5000000],[(0,2000000,'Первая фраза'),(2000000,5000000,'Вторая фраза')],'4',reference_style('4'),beats=[500000,1000000,2000000,3000000])
            (project/'AutoAssets'/'sources.json').write_text(json.dumps({'account':'4'}))
            plan=timeline(project)
            self.assertEqual(plan['account'],'4')
            self.assertEqual(plan['fps'],30)
            self.assertEqual(plan['beats'],[15,30,60,90])
            self.assertEqual(plan['durationFrames'],150)
            self.assertEqual(plan['fontName'],'SegoeUI-Regular.ttf')
            self.assertEqual(plan['fontWeight'],400)
            self.assertTrue(all(v['look']=='green-v1' and not v['lut'] for v in plan['videos']))
            self.assertTrue(all(c['look']=='green-v1' and c['x']==0 and c['y']==0 for c in plan['captions']))
            font=find_font(plan['fontName'],'Первая фраза')
            staged,_=stage_caption_font(font,plan['fontName'],root)
            img=raster_caption(plan['captions'][0],staged,None)
            self.assertIsNotNone(img.getbbox())
            self.assertEqual(img.getpixel((0,0))[3],0)
if __name__=='__main__':unittest.main()

