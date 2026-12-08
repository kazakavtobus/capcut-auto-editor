const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {bundle}=require('@remotion/bundler');
const {selectComposition,renderMedia}=require('@remotion/renderer');
function canUseNvenc(ffmpeg,mode,fps=30){
  if(mode!=='auto'||!ffmpeg)return false;
  const probe=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-nostdin','-f','lavfi','-i','color=black:s=1080x1920:r='+fps,'-frames:v','2','-an','-pix_fmt','yuv420p','-c:v','h264_nvenc','-f','null','-'],{windowsHide:true,timeout:20000,encoding:'utf8'});
  if(probe.status===0&&!probe.error)return true;
  process.stdout.write('ENCODER_PROBE: NVENC unavailable; using CPU\n');
  return false;
}
(async()=>{
  const [manifest,publicDir,output,mode='cpu',ffmpeg,browserExecutable]=process.argv.slice(2);
  if(!manifest||!publicDir||!output||!['cpu','auto'].includes(mode))throw Error('Expected manifest, media directory, output and optional cpu/auto mode.');
  const inputProps=JSON.parse(fs.readFileSync(manifest,'utf8'));
  const ember=(inputProps.videos||[]).some(v=>v.look==='ember-v1');
  const green=(inputProps.videos||[]).some(v=>v.look==='green-v1');
  // Keep the existing Telegram document limit in mind; do not lower the old
  // 10 Mbps target for long tracks just to force them below 50 MB.
  const seconds=inputProps.durationFrames/(inputProps.fps===60?60:30);
  const emberMbps=Math.min(16,Math.max(10,Math.floor(44*8/Math.max(1,seconds)-.32)));
  const gpu=!ember&&!green&&canUseNvenc(ffmpeg,mode,inputProps.fps===60?60:30);
  console.log('STAGE: Подготовка композиции Remotion');
  const serveUrl=await bundle({entryPoint:path.join(__dirname,'index.jsx'),publicDir:path.resolve(publicDir)});
  try{
    console.log('STAGE: Запуск Chromium и загрузка композиции');
    const composition=await selectComposition({serveUrl,id:'StudioMovie',inputProps,browserExecutable});
    const options={composition,serveUrl,inputProps,browserExecutable,codec:'h264',audioCodec:'aac',muted:inputProps.videoOnly===true,outputLocation:path.resolve(output),
      concurrency:mode==='cpu'?2:Math.max(2,Math.min(4,Math.floor(os.availableParallelism()/3))),videoBitrate:ember||green?emberMbps+'M':'10M',audioBitrate:'320k',pixelFormat:'yuv420p',
      ...(ember||green?{imageFormat:'png',x264Preset:'slow'}:{})};
    if(ember)console.log('STAGE: Ember Noir · PNG без потерь · H.264 x264 slow · '+emberMbps+' Мбит/с');
    console.log('STAGE: Потоков рендера: '+options.concurrency);
    async function render(useGpu){
      let last=-1;
      process.stdout.write('ENCODER: '+(useGpu?'NVENC requested':'CPU')+'\n');
      await renderMedia({...options,hardwareAcceleration:useGpu?'if-possible':'disable',onProgress:({progress})=>{
        const pct=Math.floor(progress*100);
        if(pct!==last){last=pct;process.stdout.write('PROGRESS '+pct+'\n');}
      }});
    }
    try{await render(gpu);}
    catch(err){
      if(!gpu)throw err;
      // A successful probe of system FFmpeg does not guarantee Remotion's own
      // FFmpeg can initialize the encoder. Retry once, explicitly on CPU.
      console.warn('GPU render failed; retrying once on CPU:',String(err).slice(-2000));
      fs.rmSync(path.resolve(output),{force:true});
      await render(false);
    }
  }finally{fs.rmSync(serveUrl,{recursive:true,force:true});}
})().catch(err=>{console.error(err);process.exitCode=1;});
