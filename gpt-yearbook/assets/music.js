(() => {
'use strict';
const btn=document.getElementById('music');
const data=document.getElementById('yearbook-score');
const Engine=window.AudioContext||window.webkitAudioContext;
if(!btn||!Engine||!data?.textContent){if(btn)btn.hidden=true;return}
const bars=Array.from(btn.querySelectorAll('i'));
const track=document.documentElement.dataset.track;
const tune=track==='paper'?['页边雨',-7]:track==='pulse'?['跳格子',-2]:['继续',0];
const quiet=matchMedia('(prefers-reduced-motion:reduce)');
let ctx,master,meter,speakers,source,audio,loading,bus,sink;
let state='ready',pos=0,start=0,seq=0,raf=0,last=0,lastPick=-1;
let exporting=false,returnTo=0,waiting=false,started=false,takeStarted=false;
function set(next){
  state=next;
  btn.dataset.sound=state;
  const on=state==='playing';
  btn.setAttribute('aria-pressed',String(on));
  btn.title=on?'关闭配乐':'播放配乐 · '+tune[0];
  btn.setAttribute('aria-label',btn.title);
  if(!on){cancelAnimationFrame(raf);raf=0;bars.forEach(el=>el.style.removeProperty('transform'))}
  else if(!raf&&!exporting)raf=requestAnimationFrame(levels);
}
const fft=new Uint8Array(512);
function levels(t){
  raf=0;
  if(quiet.matches||document.documentElement.dataset.motion==='still'||document.hidden||state!=='playing'||exporting)return;
  if(t-last>40){
    last=t;
    meter.getByteFrequencyData(fft);
    const bins=[1,4,9,20,46,158];
    bars.forEach((el,i)=>{
      let v=0;
      for(let j=bins[i];j<bins[i+1];j++)v=Math.max(v,fft[j]);
      el.style.transform='scaleY('+Math.min(1,.15+.84*Math.pow(v/255,1.65)*(1+i*.16))+')';
    });
  }
  raf=requestAnimationFrame(levels);
}
function unlock(){
  if(!ctx){
    ctx=new Engine({latencyHint:'playback'});
    master=ctx.createGain();meter=ctx.createAnalyser();speakers=ctx.createGain();
    meter.fftSize=1024;meter.smoothingTimeConstant=.58;meter.minDecibels=-87;meter.maxDecibels=-15;
    speakers.gain.value=.56;
    master.connect(meter);meter.connect(speakers);speakers.connect(ctx.destination);
  }
  if(ctx.state!=='running')ctx.resume().catch(()=>{});
  if(!loading){
    const bytes=Uint8Array.from(atob(data.textContent),ch=>ch.charCodeAt(0));
    loading=ctx.decodeAudioData(bytes.buffer).then(b=>{audio=b;return true},()=>{loading=null;return false});
  }
  return loading;
}
function offset(){
  return source?(ctx.currentTime-start)%audio.duration:pos;
}
function retire(slow=.12){
  if(!source)return;
  pos=offset();const src=source,out=bus,now=ctx.currentTime;
  out.gain.cancelScheduledValues(now);
  out.gain.setTargetAtTime(0,now,slow/4);
  src.stop(now+slow+.02);src.onended=()=>{src.disconnect();out.disconnect()};
  source=bus=null;
}
function play(from,fade=.44){
  retire(.065);
  const now=ctx.currentTime;
  source=ctx.createBufferSource();source.buffer=audio;source.loop=true;
  bus=ctx.createGain();bus.gain.setValueAtTime(0,now);bus.gain.linearRampToValueAtTime(1,now+fade);
  source.connect(bus);bus.connect(master);
  pos=from%audio.duration;start=now-pos;
  source.start(now,pos);
  set('playing');
}
async function listen(){
  if(exporting||waiting||state==='playing'||document.hidden)return;
  const ticket=++seq;
  waiting=true;started=true;
  set('loading');
  let good=false;
  try{good=await unlock()}catch{}
  if(ticket!==seq)return;
  waiting=false;
  if(good&&ctx.state==='running'&&!document.hidden)play(pos);
  else set(good?'ready':'muted');
}
function engage(e){
  if(!e.isTrusted||state!=='ready'||exporting||e.target?.closest?.('#music,#min,#quit,#capture,#savefilm'))return;
  if(e.type==='keydown'&&(e.ctrlKey||e.metaKey||e.altKey||['Tab','Shift','Escape','Control','Alt','Meta'].includes(e.key)))return;
  if(e.type==='pointerdown'&&(e.button!==0||e.pointerType!=='mouse'))return;
  listen();
}
// The first click, touch or key unlocks audio. Some hosts also allow the first wheel.
for(const name of ['pointerdown','click','keydown','touchend'])document.addEventListener(name,engage,{capture:true,passive:true});
document.addEventListener('wheel',engage,{passive:true,once:true});
btn.addEventListener('click',()=>{
  if(exporting)return;
  if(state==='playing'||waiting){
    ++seq;waiting=false;retire();set('muted');
  }else listen();
});
document.addEventListener('visibilitychange',()=>{
  if(!ctx||exporting)return;
  if(document.hidden){cancelAnimationFrame(raf);raf=0;ctx.suspend().catch(()=>{})}
  else if(state==='playing'){
    ctx.resume().catch(()=>set('ready'));
    if(!raf)raf=requestAnimationFrame(levels);
  }
});
window.addEventListener('pageshow',()=>{if(ctx&&state==='playing'&&!document.hidden)ctx.resume().catch(()=>{})});
function accent(notes,gain){
  if(!source||state!=='playing'||exporting||document.hidden||ctx.state!=='running')return;
  const now=ctx.currentTime;
  for(const [n,dt] of notes){
    const t=now+dt,v=ctx.createGain(),s=ctx.createOscillator();
    s.type='sine';s.frequency.value=440*Math.pow(2,(n+tune[1]-69)/12);
    v.gain.setValueAtTime(.0001,t);v.gain.linearRampToValueAtTime(gain,t+.005);
    v.gain.exponentialRampToValueAtTime(.0001,t+.32);
    s.connect(v);v.connect(bus);s.start(t);s.stop(t+.33);
    s.onended=()=>{v.disconnect();s.disconnect()};
  }
}
window.yearbookSound={
  pick(id){
    if(!ctx||ctx.currentTime-lastPick<.14)return;
    lastPick=ctx.currentTime;
    accent([[[69,71,74,76,78,81,83,86][id%8],.01]],.029);
  },
  roll(reels){
    if(!source||(track==='continue'&&Math.abs(offset()-27.5)<1.35))return;
    const scale=[62,66,69,71,74,78,81,83,86,90];
    accent(reels.map((r,i)=>[scale[Math.round(i*9/Math.max(1,reels.length-1))],.085+(r.start+r.duration)/1000]),.036);
  },
  prepare(){
    exporting=true;btn.hidden=true;++seq;waiting=false;
    takeStarted=false;
    if(state==='muted')return false;
    try{unlock()}catch{set('muted');return false}
    return true;
  },
  async track(){
    if(!exporting||state==='muted')return null;
    if(!await loading||ctx.state!=='running')throw Error('Score unavailable');
    sink=ctx.createMediaStreamDestination();
    return sink.stream.getAudioTracks()[0];
  },
  begin(){
    if(!exporting||state==='muted'||!ctx)return;
    returnTo=offset();
    const run=()=>{
      if(!exporting||!audio)return;
      takeStarted=true;
      if(source){source.stop();source.disconnect();bus.disconnect();source=bus=null}
      if(sink)master.connect(sink);
      play(0,.28);
    };
    if(audio)run();else loading?.then(run);
  },
  fade(seconds){
    if(!exporting||!bus||seconds<=0)return;
    const now=ctx.currentTime;
    bus.gain.setValueAtTime(1,now+seconds-Math.min(seconds/3,1.2));
    bus.gain.linearRampToValueAtTime(0,now+seconds);
  },
  finish(){
    if(!exporting)return;
    if(sink){master.disconnect(sink);sink.stream.getTracks().forEach(t=>t.stop());sink=null}
    btn.hidden=false;exporting=false;
    if(state==='muted')return;
    if(!takeStarted){
      if(state==='loading')set('ready');
      if(state==='playing')set('playing');
      return;
    }
    if(source&&started&&audio)play(returnTo,.34);
    else{retire();pos=0;set('ready')}
    if(document.hidden&&ctx)ctx.suspend().catch(()=>{});
  }
};
set('ready');
})();
