import React,{useEffect,useState} from 'react';
import {AbsoluteFill,Audio,Img,Composition,OffthreadVideo,Sequence,registerRoot,staticFile,useCurrentFrame,useVideoConfig,interpolate,delayRender,continueRender,cancelRender} from 'remotion';

const clip=(x)=>Math.max(0,Math.min(1,x));
const VideoLayer=({item,previousTransition})=>{
  const frame=useCurrentFrame();
  const incoming=previousTransition?Math.ceil(previousTransition/2):0;
  const outgoing=item.transition?Math.ceil(item.transition/2):0;
  const blur=12*Math.max(incoming?1-clip(frame/incoming):0,outgoing?clip((frame-item.frames+outgoing)/outgoing):0);
  const glossy=item.look==='glossy-v1';
  const ember=item.look==='ember-v1';
  const frozen=item.look==='frozen-v1';
  const dynamic=glossy||ember||frozen;
  const t=clip(frame/Math.max(1,item.frames-1));
  const zoom=frozen?1.06+.055*t:dynamic?(item.motion===1?1.13-.075*t:1.055+.075*t):(blur?1.035:1);
  const pan=frozen?Math.sin(t*2.7+item.motion)*20:dynamic?(item.motion===2?(t-.5)*36:item.motion===3?(.5-t)*36:0):0;
  return <AbsoluteFill style={{overflow:'hidden',backgroundColor:'#000'}}>
    <OffthreadVideo src={staticFile(item.file)} muted trimBefore={item.sourceFrame}
      style={{width:'100%',height:'100%',objectFit:'cover',filter:frozen?'brightness(.78) contrast(1.05) blur('+Math.min(3,blur*.18)+'px)':dynamic?'none':'blur('+blur+'px)',transform:'translateX('+pan+'px) scale('+zoom+') scaleX('+(item.flip?-1:1)+')'}} />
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
  const reveal=ember?{opacity:opacity*clip(t*2.7),filter:'blur('+ (6*Math.pow(1-t,2)) +'px)',clipPath:'inset('+ (48*(1-ease)) +'% -24px '+(48*(1-ease))+'% -24px)',transform:'translateY('+ (24*(1-ease)) +'px) scaleY('+(.88+.12*ease)+')'}:{opacity,transform:glossy?('translateY('+ (item.enter?18*(1-clip(f/enter)):0) +'px)'):'scale('+scale+')'};

  return <AbsoluteFill style={{display:'flex',alignItems:'center',justifyContent:'center',pointerEvents:'none'}}>
    {item.image?<Img src={staticFile(item.image)} style={{position:'relative',left:item.x,top:item.y,width:item.imageWidth,height:item.imageHeight,...reveal}}/>:<div style={{position:'relative',left:item.x,top:item.y,maxWidth:'82%',whiteSpace:'pre-wrap',overflowWrap:'break-word',
      textAlign:'center',fontFamily,fontStyle,fontWeight,fontSynthesis:'none',fontSize:item.fontSize,lineHeight:1.12,color:item.color,
      textShadow:'3px 3px 0 rgba(0,0,0,0.65)',...reveal}}>{item.text}</div>}
  </AbsoluteFill>;
};
// Slow, deterministic warm haze, independent of captions and anchored to the portrait edges.
const EmberHaze=({videos})=>{
  const f=useCurrentFrame();
  const current=videos.find(v=>v.start<=f&&f<v.start+v.frames);
  const age=current?f-current.start:60;
  const pulse=.5+.5*Math.sin(f/37);
  const drift=.5+.5*Math.sin(f/61+1.4);
  const cutGlow=age<7 ? .07*Math.sin(Math.PI*age/7) : 0;
  const top=.24+.14*pulse+cutGlow;
  const bottom=.27+.15*drift+cutGlow;
  return <AbsoluteFill style={{pointerEvents:'none',background:
    'radial-gradient(ellipse 120% 42% at '+(35+30*drift)+'% -5%, rgba(128,74,45,'+top+'), transparent 100%),'+
    'radial-gradient(ellipse 130% 44% at '+(65-30*pulse)+'% 105%, rgba(111,62,35,'+bottom+'), transparent 100%),'+
    'linear-gradient(180deg, rgba(91,51,30,.12), transparent 35%, transparent 65%, rgba(91,51,30,.13))'}}/>;
};
// Stateless seeded particles: identical frame pixels regardless of render order.
const seeded=(seed)=>{
  let state=seed>>>0;
  return ()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
};
const SnowLayer=({seed=123,near=false})=>{
  const f=useCurrentFrame();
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
  const f=useCurrentFrame();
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
  const f=useCurrentFrame();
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
      const bubble={position:'relative',display:'flex',alignItems:'center',justifyContent:'center',padding:'12px 23px',
        background:blue?'linear-gradient(155deg,#529aff,#2e7ce7 48%,#2264c2)':'linear-gradient(145deg,#55565b,#404247 62%,#383a3f)',
        border:'1px solid '+(blue?'rgba(181,222,255,.35)':'rgba(220,230,245,.16)'),borderRadius:30,
        boxShadow:blue?'0 4px 19px rgba(48,132,255,.30), inset 0 1px 3px rgba(255,255,255,.16)':'0 5px 16px rgba(0,0,0,.40)'};
      const content=c.image?<Img src={staticFile(c.image)} style={{width:w*fit,height:h*fit,display:'block'}}/>:<div style={{fontFamily,fontWeight,fontSize:Math.min(44,c.fontSize),maxWidth:370,color:'#fff',whiteSpace:'pre-wrap',textAlign:'center'}}>{c.text}</div>;
      const shape=<div style={bubble}>{content}<svg width="25" height="27" viewBox="0 0 25 27" style={{position:'absolute',bottom:-1,[blue?'right':'left']:-10,transform:blue?'none':'scaleX(-1)',overflow:'visible',pointerEvents:'none'}} aria-hidden="true"><path d="M1 0 C8 3 12 10 13 16 C14 21 17 24 24 26 C13 27 5 24 1 19 Z" fill={blue?'#2264c2':'#383a3f'}/></svg></div>;
      const transform=p=>'translate(-50%,-50%) scale('+p.scale+') rotateZ('+p.angle+'deg) rotateY('+(blue?-8:8)+'deg)';
      const layer=(p,alpha,blur,key,reflection=false)=><div key={key} style={{position:'absolute',left:p.x,top:p.y,zIndex:reflection?0:Math.round(20-depth*5),opacity:alpha,
        filter:'blur('+blur+'px)',transform:transform(p)}}>
        {shape}
        {reflection&&<div style={{position:'absolute',left:0,right:0,top:'100%',marginTop:46,transform:'scaleY(.62) skewX(-5deg)',transformOrigin:'top',opacity:blue?.40:.22,filter:'blur(8px)',maskImage:'linear-gradient(black,transparent 90%)'}}>{shape}</div>}
      </div>;
      return <React.Fragment key={i}>
        {burst>.08&&[.35,.8,1.3].map((dt,k)=>layer(position(i,f-dt),opacity*burst*(.16-k*.036),4+burst*8,'trail'+k))}
        {layer(pos,opacity,depth*5.2+burst*8,'main',true)}
      </React.Fragment>;
    })}
  </AbsoluteFill>;
};
const FrozenAtmosphere=({captions})=>{
  const f=useCurrentFrame();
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
const Movie=({videos,captions,audio,font,fontFamily='StudioCaptionExact',fontStyle='normal',fontWeight=600,sceneSeed=123})=>{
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
  return <AbsoluteFill style={{backgroundColor:'#000'}}>
    {videos.some(v=>v.look==='frozen-v1')?<FrozenBackground videos={videos} captions={captions}/>:videos.map((v,i)=><Sequence key={i} from={v.start} durationInFrames={v.frames}><VideoLayer item={v} previousTransition={i?videos[i-1].transition:0}/></Sequence>)}
    {videos.some(v=>v.look==='ember-v1')&&<EmberHaze videos={videos}/>}
    {videos.some(v=>v.look==='frozen-v1')?<><FrozenAtmosphere captions={captions}/><SnowLayer seed={sceneSeed}/><FrozenMessages captions={captions} fontFamily={fontFamily} fontWeight={fontWeight}/><SnowLayer seed={sceneSeed} near/></>:captions.map((c,i)=><Sequence key={i} from={c.start} durationInFrames={c.frames}><Caption item={c} fontFamily={fontFamily} fontStyle={fontStyle} fontWeight={fontWeight}/></Sequence>)}
    <Sequence from={audio.start} durationInFrames={audio.frames}><Audio src={staticFile(audio.file)} trimBefore={audio.sourceFrame} volume={audio.volume}/></Sequence>
  </AbsoluteFill>;
};
const Root=()=> <Composition id="StudioMovie" component={Movie} width={1080} height={1920} fps={30} durationInFrames={30}
 defaultProps={{durationFrames:30,videos:[],captions:[],audio:{file:'audio.wav',start:0,frames:30,sourceFrame:0,volume:1},font:'caption.ttf'}}
 calculateMetadata={({props})=>({durationInFrames:props.durationFrames})}/>;
registerRoot(Root);
