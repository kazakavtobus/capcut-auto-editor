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
const FrozenMessages=({captions,fontFamily,fontWeight})=>{
  const f=useCurrentFrame();
  return <AbsoluteFill style={{pointerEvents:'none',perspective:1500,overflow:'hidden'}}>
    {captions.map((c,i)=>{
      const age=f-c.start;
      const tail=Math.min(24,Math.max(9,Math.round(c.frames*.3)));
      if(age<0||age>=c.frames+tail)return null;
      const progress=clip(age/Math.max(1,c.frames));
      const settle=1-Math.pow(1-clip(age/7),3);
      const leave=clip((age-c.frames)/tail);
      const active=age<c.frames;
      const blue=i%2===0;
      const w=c.imageWidth||640,h=c.imageHeight||100;
      const opacity=clip((age+1)/5)*(1-leave)*(active?1:.72);
      const x=(blue?620:460)+Math.sin(f*.018+i)*24;
      const y=1190-400*progress-390*leave+38*(1-settle);
      const scale=(.78+.22*settle)*(1-.18*progress-.22*leave);
      const rotation=(blue?-7:7)+Math.sin(age*.025+i)*2;
      const bubble={position:'relative',display:'flex',alignItems:'center',justifyContent:'center',padding:'18px 34px',
        background:blue?'linear-gradient(145deg,#65b0ff 0%,#297bea 36%,#1553ad 100%)':'linear-gradient(145deg,#666970,#3c4047 55%,#2c3037)',
        border:'1.5px solid '+(blue?'rgba(181,222,255,.52)':'rgba(220,230,245,.25)'),borderRadius:42,
        boxShadow:blue?'0 12px 40px rgba(25,112,239,.40), inset 0 2px 6px rgba(255,255,255,.18)':'0 12px 32px rgba(0,0,0,.50), inset 0 2px 6px rgba(255,255,255,.10)'};
      const content=c.image?<Img src={staticFile(c.image)} style={{width:w,height:h,display:'block'}}/>:<div style={{fontFamily,fontWeight,fontSize:c.fontSize,color:'#fff',whiteSpace:'pre-wrap',textAlign:'center'}}>{c.text}</div>;
      return <div key={i} style={{position:'absolute',left:x,top:y,zIndex:active?10:1,opacity,filter:'blur('+ (3.2*(1-settle)+leave*6) +'px)',
        transform:'translate(-50%,-50%) scale('+scale+') rotateZ('+rotation+'deg) rotateY('+(blue?-12:12)+'deg)',transformStyle:'preserve-3d'}}>
        <div style={{...bubble,marginBottom:0}}>
          {content}
          <div style={{position:'absolute',width:24,height:24,bottom:3,[blue?'right':'left']: -7,borderRadius:'5px 5px 12px 5px',background:blue?'#1a60c0':'#34383f',transform:'rotate(32deg)',zIndex:-1}}/>
        </div>
        <div style={{position:'absolute',left:0,right:0,top:'100%',marginTop:16,transform:'scaleY(-.56)',transformOrigin:'top',opacity:.20*(1-leave),filter:'blur(8px)',maskImage:'linear-gradient(to top,black,transparent)'}}>
          <div style={bubble}>{content}</div>
        </div>
      </div>;
    })}
  </AbsoluteFill>;
};
const FrozenAtmosphere=()=> <AbsoluteFill style={{pointerEvents:'none',background:'radial-gradient(ellipse at 50% 45%,transparent 15%,rgba(5,9,20,.48) 100%),linear-gradient(180deg,rgba(49,75,110,.18),transparent 46%,rgba(15,26,47,.32))'}}/>;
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
    {videos.map((v,i)=><Sequence key={i} from={v.start} durationInFrames={v.frames}><VideoLayer item={v} previousTransition={i?videos[i-1].transition:0}/></Sequence>)}
    {videos.some(v=>v.look==='ember-v1')&&<EmberHaze videos={videos}/>}
    {videos.some(v=>v.look==='frozen-v1')?<><FrozenAtmosphere/><SnowLayer seed={sceneSeed}/><FrozenMessages captions={captions} fontFamily={fontFamily} fontWeight={fontWeight}/><SnowLayer seed={sceneSeed} near/></>:captions.map((c,i)=><Sequence key={i} from={c.start} durationInFrames={c.frames}><Caption item={c} fontFamily={fontFamily} fontStyle={fontStyle} fontWeight={fontWeight}/></Sequence>)}
    <Sequence from={audio.start} durationInFrames={audio.frames}><Audio src={staticFile(audio.file)} trimBefore={audio.sourceFrame} volume={audio.volume}/></Sequence>
  </AbsoluteFill>;
};
const Root=()=> <Composition id="StudioMovie" component={Movie} width={1080} height={1920} fps={30} durationInFrames={30}
 defaultProps={{durationFrames:30,videos:[],captions:[],audio:{file:'audio.wav',start:0,frames:30,sourceFrame:0,volume:1},font:'caption.ttf'}}
 calculateMetadata={({props})=>({durationInFrames:props.durationFrames})}/>;
registerRoot(Root);
