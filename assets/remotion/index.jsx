import React,{useEffect,useState} from 'react';
import {AbsoluteFill,Audio,Img,Composition,OffthreadVideo,Sequence,registerRoot,staticFile,useCurrentFrame,useVideoConfig,interpolate,delayRender,continueRender,cancelRender} from 'remotion';

const clip=(x)=>Math.max(0,Math.min(1,x));
// All Frozen animation curves are defined in 30-fps time units, independently of output fps.
const useMotionFrame=()=>{const f=useCurrentFrame();const {fps}=useVideoConfig();return f*30/fps;};
const VideoLayer=({item,previousTransition,beats=[]})=>{
  const frame=useCurrentFrame();
  const incoming=previousTransition?Math.ceil(previousTransition/2):0;
  const outgoing=item.transition?Math.ceil(item.transition/2):0;
  const blur=12*Math.max(incoming?1-clip(frame/incoming):0,outgoing?clip((frame-item.frames+outgoing)/outgoing):0);
  const glossy=item.look==='glossy-v1';
  const ember=item.look==='ember-v1';
  const frozen=item.look==='frozen-v1';
  const green=item.look==='green-v1';
  const dynamic=glossy||ember||frozen;
  const t=clip(frame/Math.max(1,item.frames-1));
  const zoom=frozen?1.06+.055*t:dynamic?(item.motion===1?1.13-.075*t:1.055+.075*t):(blur?1.035:1);
  const pan=frozen?Math.sin(t*2.7+item.motion)*20:dynamic?(item.motion===2?(t-.5)*36:item.motion===3?(.5-t)*36:0):0;
  // Green: brief, damped motion at cuts and actual detected musical accents.
  const global=item.start+frame;
  const beat=green?greenBeat(global,beats):0;
  const cut=green?Math.max(Math.exp(-frame/3.5),item.transition?Math.exp(-Math.max(0,item.frames-1-frame)/2.8)*.72:0):0;
  const impulse=green?Math.min(1,cut+beat*.38):0;
  const greenZoom=1.09+(item.motion%2===0?.045*t:.045*(1-t))+.027*impulse;
  const gx=Math.sin(frame*.052+item.motion*1.7)*11+Math.sin(frame*1.65)*10*impulse;
  const gy=Math.cos(frame*.044+item.motion)*9+Math.cos(frame*1.2)*5*impulse;
  const greenTransform='translate('+gx+'px,'+gy+'px) rotate('+(.28*Math.sin(frame*.065+item.motion)+.38*Math.sin(frame*1.3)*impulse)+'deg) scale('+greenZoom+')';
  return <AbsoluteFill style={{overflow:'hidden',backgroundColor:'#000'}}>
    <OffthreadVideo src={staticFile(item.file)} muted trimBefore={item.sourceFrame}
      style={{width:'100%',height:'100%',objectFit:'cover',filter:green?'grayscale(1) brightness(.91) blur('+(1.15+8.5*cut+1.6*beat)+'px)':frozen?'brightness(.78) contrast(1.05) blur('+Math.min(3,blur*.18)+'px)':dynamic?'none':'blur('+blur+'px)',transform:(green?greenTransform:'translateX('+pan+'px) scale('+zoom+')')+' scaleX('+(item.flip?-1:1)+')'}} />
  </AbsoluteFill>;
};
const Caption=({item,fontFamily,fontStyle,fontWeight})=>{
  const f=useCurrentFrame();
  const enter=Math.max(1,item.enter),exit=Math.max(1,item.exit);
  const scale=item.enter?interpolate(f,[0,enter],[0.82,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'}):1;
  const opacity=item.exit?clip((item.frames-f)/exit):1;
  const glossy=item.look==='glossy-v1';
  const ember=item.look==='ember-v1';
  const t=item.enter?clip(f/Math.min(7,enter)):1;
  const ease=1-Math.pow(1-t,3);
  const green=item.look==='green-v1';
  const out=1-opacity;
  const greenReveal={opacity:Math.min(1,ease*1.25)*opacity,filter:'blur('+(9*(1-ease)+4*out)+'px)',transform:'translateY('+(17*(1-ease)-6*out)+'px) scale('+(.975+.025*ease)+')',letterSpacing:0};
  const reveal=green?greenReveal:ember?{opacity:opacity*clip(t*2.7),filter:'blur('+ (6*Math.pow(1-t,2)) +'px)',clipPath:'inset('+ (48*(1-ease)) +'% -24px '+(48*(1-ease))+'% -24px)',transform:'translateY('+ (24*(1-ease)) +'px) scaleY('+(.88+.12*ease)+')'}:{opacity,transform:glossy?('translateY('+ (item.enter?18*(1-clip(f/enter)):0) +'px)'):'scale('+scale+')'};

  return <AbsoluteFill style={{display:'flex',alignItems:'center',justifyContent:'center',pointerEvents:'none'}}>
    {item.image?<Img src={staticFile(item.image)} style={{position:'relative',left:item.x,top:item.y,width:item.imageWidth,height:item.imageHeight,...reveal}}/>:<div style={{position:'relative',left:item.x,top:item.y,maxWidth:'82%',whiteSpace:'pre-wrap',overflowWrap:'break-word',
      textAlign:'center',fontFamily,fontStyle,fontWeight,fontSynthesis:'none',fontSize:item.fontSize,lineHeight:1.12,color:item.color,
      textShadow:'3px 3px 0 rgba(0,0,0,0.65)',...reveal}}>{item.text}</div>}
  </AbsoluteFill>;
};
// Smooth, sparse musical accents. Beats are saved in the project; no synthetic beat grid.
function greenBeat(f,beats){
  let lo=0,hi=beats.length;
  while(lo<hi){const mid=(lo+hi)>>1;if(beats[mid]<=f)lo=mid+1;else hi=mid;}
  if(!lo)return 0;
  const age=f-beats[lo-1];
  return age<8?Math.exp(-age/2.5):0;
}
const GreenPhantom=({videos,beats})=>{
  const f=useCurrentFrame();
  const v=videos.find(x=>x.start<=f&&f<x.start+x.frames);
  const age=v?f-v.start:60;
  const cut=Math.exp(-age/4);
  const beat=greenBeat(f,beats);
  const breathe=.5+.5*Math.sin(f/95);
  const side=v&&v.motion%2===1?82:18;
  return <AbsoluteFill style={{pointerEvents:'none',background:
    'radial-gradient(ellipse 112% 64% at '+side+'% 9%,rgba(45,206,107,'+(.24+.065*breathe+.06*cut)+'),rgba(25,145,78,.13) 49%,transparent 100%),'+
    'radial-gradient(ellipse 90% 39% at 75% 106%,rgba(65,186,87,.20),transparent 100%),'+
    'radial-gradient(ellipse at 50% 47%,transparent 25%,rgba(0,0,0,.32) 100%)'}}>
    <AbsoluteFill style={{background:'radial-gradient(ellipse 48% 34% at '+(side===18?0:100)+'% 13%,rgba(149,255,86,'+(.085+.045*breathe+.065*cut+.025*beat)+'),rgba(53,211,89,.05) 52%,transparent 100%)',mixBlendMode:'screen'}}/>
    <AbsoluteFill style={{background:'rgba(181,244,193,'+(.023*beat+.037*cut)+')',mixBlendMode:'screen'}}/>
  </AbsoluteFill>;
};
// Slow, deterministic warm haze, independent of captions and anchored to the portrait edges.
// Compression-friendly warm haze: fixed broad gradients, slow luminance-only
// breathing and stationary ordered luminance dither (no animated grain).
const EmberHaze=({videos})=>{
  const f=useCurrentFrame();
  const current=videos.find(v=>v.start<=f&&f<v.start+v.frames);
  const age=current?f-current.start:60;
  const pulse=.5+.5*Math.sin(f/78);
  const drift=.5+.5*Math.sin(f/103+1.4);
  const cutGlow=age<12 ? .018*Math.pow(Math.sin(Math.PI*age/12),2) : 0;
  const top=.29+.045*pulse+cutGlow;
  const bottom=.32+.045*drift+cutGlow;
  return <AbsoluteFill style={{pointerEvents:'none',background:
    'radial-gradient(ellipse 142% 43% at 48% -4%, rgba(128,85,62,'+top+'), rgba(113,81,64,'+(top*.52)+') 44%, transparent 100%),'+
    'radial-gradient(ellipse 142% 43% at 52% 104%, rgba(121,79,56,'+bottom+'), rgba(108,75,58,'+(bottom*.52)+') 44%, transparent 100%),'+
    'linear-gradient(180deg,rgba(108,77,61,.10) 0%,rgba(108,77,61,.04) 18%,transparent 35%,transparent 65%,rgba(108,77,61,.04) 82%,rgba(108,77,61,.10) 100%)'}}>
    <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{position:'absolute',inset:0,pointerEvents:'none'}} aria-hidden="true">
      <defs>
        <pattern id="ember-dither" width="4" height="4" patternUnits="userSpaceOnUse">
          {[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5].map((n,i)=><rect key={i} x={i%4} y={Math.floor(i/4)} width="1" height="1" fill={n<8?'#000':'#fff'} opacity={.004+Math.abs(n-7.5)*.0015}/>)}
        </pattern>
        <linearGradient id="ember-dither-mask" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stopColor="white"/><stop offset="34%" stopColor="white" stopOpacity="0"/><stop offset="66%" stopColor="white" stopOpacity="0"/><stop offset="100%" stopColor="white"/></linearGradient>
        <mask id="ember-edge-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="1080" height="1920"><rect width="1080" height="1920" fill="url(#ember-dither-mask)"/></mask>
      </defs>
      <rect width="1080" height="1920" fill="url(#ember-dither)" mask="url(#ember-edge-mask)"/>
    </svg>
  </AbsoluteFill>;
};
// Stateless seeded particles: identical frame pixels regardless of render order.
const seeded=(seed)=>{
  let state=seed>>>0;
  return ()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
};
const SnowLayer=({seed=123,near=false})=>{
  const f=useMotionFrame();
  const particles=React.useMemo(()=>{
    const rand=seeded(seed+(near?917:0));
    return Array.from({length:near?32:150},(_,i)=>({x:rand()*1080,y:rand()*1920,
      z:near?.76+rand()*.24:rand()*.76,p:rand()*Math.PI*2,k:rand(),i}));
  },[seed,near]);
  const wrap=(v,m)=>((v%m)+m)%m;
  return <AbsoluteFill style={{pointerEvents:'none',overflow:'hidden'}}>
    <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{position:'absolute',inset:0}}>
      <defs><filter id={near?'snowNear':'snowFar'}><feGaussianBlur stdDeviation={near?2.3:.45}/></filter></defs>
      {particles.map(s=>{
        const x=wrap(s.x+f*(.25+s.z*1.1)+Math.sin(f*.023+s.p)*(12+s.z*45),1120)-20;
        const y=wrap(s.y+f*(.65+s.z*4.8),1960)-20;
        const radius=.8+s.z*s.z*(near?9:5);
        return <circle key={s.i} cx={x} cy={y} r={radius} fill="#eef5ff" opacity={(near?.14:.24)+s.k*.34} filter={s.z>.35?'url(#'+(near?'snowNear':'snowFar')+')':undefined}/>;
      })}
    </svg>
  </AbsoluteFill>;
};
// One camera tracks a continuous conversation, not separate entrance animations.
const frozenCamera=(f,captions)=>{
  if(!captions.length)return 0;
  let index=0;
  while(index+1<captions.length&&f>=captions[index+1].start)index++;
  const next=captions[index+1];
  if(!next)return index+Math.min(.10,Math.max(0,f-captions[index].start)*.0015);
  const gap=Math.max(1,next.start-captions[index].start);
  const window=Math.min(11,Math.max(3,Math.round(gap*.34)));
  const begin=next.start-window;
  const drift=.10*clip((f-captions[index].start)/Math.max(1,gap-window));
  const p=clip((f-begin)/window);
  const ease=p*p*(3-2*p);
  return index+drift+(.90)*ease;
};
const frozenState=(f,captions)=>{
  const camera=frozenCamera(f,captions);
  const velocity=Math.abs(frozenCamera(f+.5,captions)-frozenCamera(f-.5,captions));
  return {camera,velocity,burst:clip(velocity*7)};
};
const FrozenBackground=({videos,captions})=>{
  const f=useMotionFrame();
  const {camera,burst}=frozenState(f,captions);
  const sway=Math.sin(camera*1.9);
  return <AbsoluteFill style={{overflow:'hidden'}}>
    <AbsoluteFill style={{transform:'translate('+ (sway*10)+'px,'+(-16*Math.sin(camera*2)-34*burst)+'px) scale('+(1.065+.04*burst)+')',
      filter:'blur('+(burst*4.5)+'px) brightness('+(1+.15*burst)+')'}}>
      {videos.map((v,i)=><Sequence key={i} from={v.start} durationInFrames={v.frames}><VideoLayer item={v} previousTransition={i?videos[i-1].transition:0}/></Sequence>)}
    </AbsoluteFill>
  </AbsoluteFill>;
};
const FrozenMessages=({captions,fontFamily,fontWeight})=>{
  const f=useMotionFrame();
  const {camera,burst}=frozenState(f,captions);
  const position=(i,at)=>{
    const rel=i-frozenCamera(at,captions);
    const blue=i%2===1;
    const depth=Math.abs(rel);
    return {rel,x:(blue?780:300)+Math.sin(at*.012+i*1.7)*12+(blue?1:-1)*Math.min(1.7,depth)*23,
      y:1120+rel*585+Math.sin(at*.022+i)*9,
      scale:(1-.22*Math.min(1.7,depth))*(1+.035*Math.sin(at*.018+i)),
      angle:(blue?5:-7)+Math.sin(at*.012+i)*1.8};
  };
  return <AbsoluteFill style={{pointerEvents:'none',overflow:'hidden',perspective:1600}}>
    {captions.map((c,i)=>{
      if(f<c.start-11)return null;
      const pos=position(i,f);
      const depth=Math.abs(pos.rel);
      if(depth>1.85)return null;
      const blue=i%2===1;
      const focus=clip(1-depth*1.08);
      const opacity=clip((1.85-depth)*1.7)*(.36+.64*focus);
      const w=c.imageWidth||420,h=c.imageHeight||70;
      const fit=Math.min(1,370/w);
      // One closed vector silhouette: body and tail share the same fill, outline and shadow.
      // Mirror the full silhouette for incoming messages, never just a detached tail.
      const W=w*fit+46,H=Math.max(60,h*fit+24),R=Math.min(30,H/2-3);
      const path='M '+R+' 0 H '+(W-R)+' Q '+W+' 0 '+W+' '+R+
        ' V '+(H-23)+' Q '+W+' '+(H-6)+' '+(W+13)+' '+(H+1)+
        ' Q '+(W-7)+' '+(H+2)+' '+(W-21)+' '+(H-8)+
        ' Q '+(W-R)+' '+H+' '+(W-R-6)+' '+H+' H '+R+
        ' Q 0 '+H+' 0 '+(H-R)+' V '+R+' Q 0 0 '+R+' 0 Z';
      const content=c.image?<Img src={staticFile(c.image)} style={{width:w*fit,height:h*fit,display:'block'}}/>:<div style={{fontFamily,fontWeight,fontSize:Math.min(44,c.fontSize),maxWidth:370,color:'#fff',whiteSpace:'pre-wrap',textAlign:'center'}}>{c.text}</div>;
      const shape=(key)=><div style={{position:'relative',width:W,height:H,display:'flex',alignItems:'center',justifyContent:'center'}}>
        <svg width={W+30} height={H+8} viewBox={(-15)+' -3 '+(W+30)+' '+(H+8)} style={{position:'absolute',left:-15,top:-3,overflow:'visible',filter:blue?'drop-shadow(0 4px 12px rgba(48,132,255,.30))':'drop-shadow(0 5px 12px rgba(0,0,0,.4))'}} aria-hidden="true">
          <defs><linearGradient id={'bubble-'+i+'-'+key} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={blue?'#529aff':'#55565b'}/><stop offset="100%" stopColor={blue?'#2264c2':'#383a3f'}/></linearGradient></defs>
          <path d={path} transform={blue?undefined:'translate('+W+' 0) scale(-1 1)'} fill={'url(#bubble-'+i+'-'+key+')'} stroke={blue?'rgba(181,222,255,.35)':'rgba(220,230,245,.16)'} strokeWidth="1" strokeLinejoin="round"/>
        </svg>
        <div style={{position:'relative',zIndex:1}}>{content}</div>
      </div>;
      const transform=p=>'translate(-50%,-50%) scale('+p.scale+') rotateZ('+p.angle+'deg) rotateY('+(blue?-8:8)+'deg)';
      const layer=(p,alpha,blur,key,reflection=false)=><div key={key} style={{position:'absolute',left:p.x,top:p.y,zIndex:reflection?0:Math.round(20-depth*5),opacity:alpha,
        filter:'blur('+blur+'px)',transform:transform(p)}}>
        {shape(key)}
        {reflection&&<div style={{position:'absolute',left:0,right:0,top:'100%',marginTop:46,transform:'scaleY(.62) skewX(-5deg)',transformOrigin:'top',opacity:blue?.40:.22,filter:'blur(8px)',maskImage:'linear-gradient(black,transparent 90%)'}}>{shape(key+'-reflection')}</div>}
      </div>;
      return <React.Fragment key={i}>
        {burst>.08&&[.35,.8,1.3].map((dt,k)=>layer(position(i,f-dt),opacity*burst*(.16-k*.036),4+burst*8,'trail'+k))}
        {layer(pos,opacity,depth*5.2+burst*8,'main',true)}
      </React.Fragment>;
    })}
  </AbsoluteFill>;
};
const FrozenAtmosphere=({captions})=>{
  const f=useMotionFrame();
  const {burst}=frozenState(f,captions);
  const shimmer=.013*(.5+.5*Math.sin(f*.31))+.009*(.5+.5*Math.sin(f*.71));
  return <AbsoluteFill style={{pointerEvents:'none',background:'radial-gradient(ellipse at 50% 45%,transparent 18%,rgba(5,9,20,.48) 100%),linear-gradient(180deg,rgba(49,75,110,.12),transparent 46%,rgba(15,26,47,.26))'}}>
    <AbsoluteFill style={{background:'rgba(214,228,249,'+(shimmer+.095*burst)+')',mixBlendMode:'screen'}}/>
  </AbsoluteFill>;
};
// Compare actual Cyrillic pixels against an intentionally missing family.
const verifyRenderedFont=(family,style,weight)=>{
  const canvas=document.createElement('canvas');
  canvas.width=1500;canvas.height=120;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  const sample='Съешь ещё этих мягких булок Aa09';
  const pixels=(name)=>{
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.font=style+' '+weight+' 60px "'+name+'", sans-serif';
    ctx.fillStyle='#fff';ctx.fillText(sample,8,80);
    return ctx.getImageData(0,0,canvas.width,canvas.height).data;
  };
  const actual=pixels(family),fallback=pixels('__StudioMissingFont__');
  if(!actual.some((value,i)=>value!==fallback[i])){
    throw Error('Caption font renders identically to system fallback: '+family);
  }
};
const Movie=({videos,captions,audio,font,fontFamily='StudioCaptionExact',fontStyle='normal',fontWeight=600,sceneSeed=123,videoOnly=false,beats=[]})=>{
  const [handle]=useState(()=>delayRender('Loading exact local caption font'));
  useEffect(()=>{
    if(captions.length&&captions.every(c=>c.image)){continueRender(handle);return;}
    const face=new FontFace(fontFamily,'url("'+staticFile(font)+'")',{weight:String(fontWeight),style:fontStyle});
    const load=async()=>{
      await face.load();
      document.fonts.add(face);
      const descriptor=fontStyle+' '+fontWeight+' 69px "'+fontFamily+'"';
      const loaded=await document.fonts.load(descriptor,'АБВабвЁёABCabc012');
      await document.fonts.ready;
      if(face.status!=='loaded'||!loaded.includes(face)||!document.fonts.check(descriptor,'АБВабвЁёABCabc012')){
        throw Error('Exact caption font failed to load: '+fontFamily+' '+fontStyle+' '+fontWeight);
      }
      verifyRenderedFont(fontFamily,fontStyle,fontWeight);
      continueRender(handle);
    };
    load().catch(e=>cancelRender(e));
  },[font,fontFamily,fontStyle,fontWeight,handle]);
  const {fps}=useVideoConfig();
  const motionCaptions=React.useMemo(()=>captions.map(c=>({...c,start:c.start*30/fps,frames:c.frames*30/fps})),[captions,fps]);
  return <AbsoluteFill style={{backgroundColor:'#000'}}>
    {videos.some(v=>v.look==='frozen-v1')?<FrozenBackground videos={videos} captions={motionCaptions}/>:videos.map((v,i)=><Sequence key={i} from={v.start} durationInFrames={v.frames}><VideoLayer item={v} beats={beats} previousTransition={i?videos[i-1].transition:0}/></Sequence>)}
    {videos.some(v=>v.look==='green-v1')&&<GreenPhantom videos={videos} beats={beats}/>}
    {videos.some(v=>v.look==='ember-v1')&&<EmberHaze videos={videos}/>}
    {videos.some(v=>v.look==='frozen-v1')?<><FrozenAtmosphere captions={motionCaptions}/><SnowLayer seed={sceneSeed}/><FrozenMessages captions={motionCaptions} fontFamily={fontFamily} fontWeight={fontWeight}/><SnowLayer seed={sceneSeed} near/></>:captions.map((c,i)=><Sequence key={i} from={c.start} durationInFrames={c.frames}><Caption item={c} fontFamily={fontFamily} fontStyle={fontStyle} fontWeight={fontWeight}/></Sequence>)}
    {!videoOnly&&<Sequence from={audio.start} durationInFrames={audio.frames}><Audio src={staticFile(audio.file)} trimBefore={audio.sourceFrame} volume={audio.volume}/></Sequence>}
  </AbsoluteFill>;
};
const Root=()=> <Composition id="StudioMovie" component={Movie} width={1080} height={1920} fps={30} durationInFrames={30}
 defaultProps={{durationFrames:30,videos:[],captions:[],audio:{file:'audio.wav',start:0,frames:30,sourceFrame:0,volume:1},font:'caption.ttf'}}
 calculateMetadata={({props})=>({durationInFrames:props.durationFrames,fps:props.fps===60?60:30})}/>;
registerRoot(Root);
