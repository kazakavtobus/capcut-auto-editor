"""Exercise production timeline construction, not the QML demonstration."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio_pipeline import build_factory, reference_style
from remotion_export import timeline

class MontageIntegrationTests(unittest.TestCase):
    def test_explicit_sequence_and_offsets_all_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            audio=root/'song.mp3'
            audio.write_bytes(b'audio fixture')
            videos=[]
            for i in range(4):
                p=root/f'clip{i}.mp4'
                p.write_bytes(bytes([i]))
                videos.append(p)
            bounds=[2_200_000,4_600_000,7_300_000,10_000_000]
            sequence=[2,0,3,1]
            offsets=[300_000,600_000,900_000,100_000]
            for account in ('1','2','3','4'):
                with patch('studio_pipeline.media_info',return_value={'duration':10_000_000}),patch('studio_pipeline.profile_template',side_effect=FileNotFoundError):
                    project,_=build_factory(audio,videos,root,'p'+account,bounds,[(0,1_000_000,'Тест')],account,reference_style(account),sequence=sequence,source_offsets=offsets)
                (project/'AutoAssets'/'sources.json').write_text(json.dumps({'account':account}),encoding='utf-8')
                plan=timeline(project)
                fps=plan['fps']
                self.assertEqual(fps,60 if account=='3' else 30)
                self.assertEqual(plan['durationFrames'],10*fps)
                self.assertEqual([Path(v['path']).read_bytes()[0] for v in plan['videos']],sequence)
                self.assertEqual([v['sourceFrame'] for v in plan['videos']],[round(x*fps/1_000_000) for x in offsets])
                self.assertEqual(sum(v['frames'] for v in plan['videos']),10*fps)
                self.assertEqual(len(plan['captions']),1)

if __name__=='__main__':
    unittest.main()
