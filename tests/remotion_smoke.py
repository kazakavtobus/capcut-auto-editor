"""Real headless renderer smoke test; no private fonts, LUTs, music or video."""
import json, os, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
work=ROOT/'remotion-smoke';work.mkdir(exist_ok=True)
public=work/'public';public.mkdir(exist_ok=True)
def run(*args):
    subprocess.run(list(map(str,args)),check=True)
font=Path(os.environ['WINDIR'])/'Fonts'/'timesbi.ttf'
shutil.copy2(font,public/'caption.ttf')
from PIL import Image,ImageDraw,ImageFont
img=Image.new('RGBA',(800,130));ImageDraw.Draw(img).text((20,20),'Тест Remotion',font=ImageFont.truetype(str(font),69),fill='white');img.save(public/'caption.png')
run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=360x640:rate=30:duration=1',
    '-an','-c:v','libx264','-pix_fmt','yuv420p',public/'clip.mp4')
run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','sine=frequency=440:duration=1',
    '-c:a','pcm_s16le',public/'audio.wav')
plan=dict(durationFrames=30,font='caption.ttf',fontFamily='StudioCaptionExactSmoke',fontStyle='italic',fontWeight=700,
    videos=[dict(file='clip.mp4',start=0,frames=15,sourceFrame=0,transition=6),
            dict(file='clip.mp4',start=15,frames=15,sourceFrame=15,transition=0)],
    captions=[dict(start=0,frames=30,text='Тест Remotion',image='caption.png',imageWidth=800,imageHeight=130,fontSize=69,color='#ffffff',x=0,y=0,enter=5,exit=6)],
    audio=dict(file='audio.wav',start=0,frames=30,sourceFrame=0,volume=1))
manifest=work/'manifest.json';manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
output=work/'output.mp4'
runtime=os.environ.get('STUDIO_SMOKE_RUNTIME')
if runtime:
    runtime=Path(runtime)
    run(runtime/'node.exe',runtime/'render.cjs',manifest,public,output,'cpu','',runtime/'browser'/'chrome-headless-shell.exe')
else:
    run('node',ROOT/'assets'/'remotion'/'render.cjs',manifest,public,output,'cpu')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
v=next(x for x in info['streams'] if x['codec_type']=='video')
a=next(x for x in info['streams'] if x['codec_type']=='audio')
assert (v['width'],v['height'],v['avg_frame_rate'])==(1080,1920,'30/1'),v
assert a['codec_name']=='aac',a
assert abs(float(info['format']['duration'])-1)<.15,info['format']
print('Remotion output validated:',output)
# Render the new profile too, using the same offline engine and synthetic assets.
for i,video in enumerate(plan['videos']):video.update(look='ember-v1',motion=i,transition=0)
plan['captions'][0].update(look='ember-v1',enter=7,exit=3)
manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
output=work/'ember.mp4'
if runtime:
    run(runtime/'node.exe',runtime/'render.cjs',manifest,public,output,'cpu','',runtime/'browser'/'chrome-headless-shell.exe')
else:
    run('node',ROOT/'assets'/'remotion'/'render.cjs',manifest,public,output,'cpu')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
v=next(x for x in info['streams'] if x['codec_type']=='video')
assert (v['width'],v['height'],v['avg_frame_rate'])==(1080,1920,'30/1'),v
assert abs(float(info['format']['duration'])-1)<.15,info['format']
a=next(x for x in info['streams'] if x['codec_type']=='audio')
assert a['codec_name']=='aac',a
# Compression-friendly profile must retain the intended format and exact duration.
assert v['pix_fmt']=='yuv420p',v
print('Ember PNG / x264 animation render validated:',output)

# Render actual 60-fps composition, keeping the original one-second duration.
plan.update(fps=60,durationFrames=60)
for i,video in enumerate(plan['videos']):
    video.update(look='frozen-v1',motion=i,transition=0,start=video['start']*2,frames=video['frames']*2,sourceFrame=video['sourceFrame']*2)
plan['audio']['frames']=60
plan['captions']=[dict(plan['captions'][0],start=0,frames=30,look='frozen-v1'),dict(plan['captions'][0],start=30,frames=30,look='frozen-v1')]
plan['sceneSeed']=471
manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
output=work/'frozen.mp4'
if runtime:
    run(runtime/'node.exe',runtime/'render.cjs',manifest,public,output,'cpu','',runtime/'browser'/'chrome-headless-shell.exe')
else:
    run('node',ROOT/'assets'/'remotion'/'render.cjs',manifest,public,output,'cpu')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
v=next(x for x in info['streams'] if x['codec_type']=='video')
assert (v['width'],v['height'],v['avg_frame_rate'])==(1080,1920,'60/1'),v
assert abs(float(info['format']['duration'])-1)<.15,info['format']
print('Frozen Memories animation render validated:',output)
# Check decoded frames: a real scene motion and snow render must change across the cut.
import av
with av.open(str(output)) as container:
    decoded={};count=0
    for i,frame in enumerate(container.decode(video=0)):
        count+=1
        if i in (16,30,31):decoded[i]=frame.to_ndarray(format='rgb24')
assert count==60,count
assert (decoded[16]!=decoded[30]).any(), 'Frozen scene must advance across the phrase change'
assert (decoded[30]!=decoded[31]).any(), 'Adjacent 60fps animation frames must differ'

# Exercise the exact video-only branch used by direct audio muxing.
plan['videoOnly']=True
manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
output=work/'video-only.mp4'
if runtime:
    run(runtime/'node.exe',runtime/'render.cjs',manifest,public,output,'cpu','',runtime/'browser'/'chrome-headless-shell.exe')
else:
    run('node',ROOT/'assets'/'remotion'/'render.cjs',manifest,public,output,'cpu')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(output)]))
assert len(info['streams'])==1 and info['streams'][0]['codec_type']=='video',info
assert info['streams'][0]['avg_frame_rate']=='60/1',info
print('Video-only composition validated:',output)

# Green Music: 30 fps, two cuts, real beat-frame inputs, silent video render.
plan.update(fps=30,durationFrames=30,beats=[0,7,15,23],videoOnly=True)
for i,v in enumerate(plan['videos']):
    v.update(look='green-v1',motion=i,start=i*15,frames=15,sourceFrame=i*15,transition=3 if not i else 0)
plan['captions']=[dict(plan['captions'][0],start=i*15,frames=15,look='green-v1',enter=5,exit=3) for i in range(2)]
plan['audio']['frames']=30
manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
output=work/'green.mp4'
if runtime:
    run(runtime/'node.exe',runtime/'render.cjs',manifest,public,output,'cpu','',runtime/'browser'/'chrome-headless-shell.exe')
else:
    run('node',ROOT/'assets'/'remotion'/'render.cjs',manifest,public,output,'cpu')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
assert len(info['streams'])==1,info
v=info['streams'][0]
assert (v['width'],v['height'],v['avg_frame_rate'],v['pix_fmt'])==(1080,1920,'30/1','yuv420p'),v
assert abs(float(info['format']['duration'])-1)<.15,info
print('Green Music 30fps video validated:',output)
