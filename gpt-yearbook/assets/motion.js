(()=>{
"use strict";
const root=document.documentElement, $=(s,e=document)=>e.querySelector(s), all=(s,e=document)=>Array.from(e.querySelectorAll(s));
const native=window.chrome?.webview, reduced=matchMedia('(prefers-reduced-motion: reduce)');
const ease='cubic-bezier(.23,1,.32,1)',calm=root.dataset.motion==='calm';
let still=reduced.matches||root.dataset.motion==='still',full=false,notice,anims=[];
const send=cmd=>native?.postMessage(cmd);
function motion(el, frames, duration, delay=0, easing=ease, loop=false){
 if(!el||still||!el.animate)return;
 if(calm){if(loop)return;frames=[{opacity:0},{opacity:1}];duration=340;delay=Math.min(delay,100)}
 const a=el.animate(frames,{duration,delay,easing,fill:'backwards',iterations:loop?Infinity:1});
 if(loop)anims.push(a);
 return a;
}
function tell(s){
 clearTimeout(notice);const el=$('#toast');el.textContent=s;el.hidden=!s;
 if(s)notice=setTimeout(()=>el.hidden=true,4100);
}
function travel(el,instant=false){
 el.scrollIntoView({behavior:still||instant?'instant':'smooth',block:'start'});
}
function position(){
 const y=scrollY;
 root.classList.toggle('scrolled',y>60);
 root.classList.toggle('front',y<innerHeight*.54);
 root.style.setProperty('--read',Math.min(1,y/Math.max(1,root.scrollHeight-innerHeight)));
 for(const a of anims){
  if(document.hidden||y>innerHeight){if(a.playState==='running')a.pause()}
  else if(a.playState==='paused')a.play();
 }
}
function opening(){
 document.getAnimations().forEach(a=>a.cancel());anims=[];
 if(still)return;
 if(root.hasAttribute('data-studio')){position();return}
 const type=root.dataset.theme;
 motion($('.field svg'),[{opacity:.2,transform:'scale(1.16)'},{opacity:1,transform:'none'}],1350);
 const shape=type==='orbit'?[5,-4,3]:type==='tide'?[-3,4,-6]:[8,-5,6];
 all('.ribbon,.sparks').forEach((line,i)=>{
  const r=shape[i%3];
  motion(line,[{transform:'translateY(0) rotate(0)'},{transform:'translateY('+r*4+'px) rotate('+r+'deg)'},{transform:'translateY(0) rotate(0)'}],12000+i*1150,0,'ease-in-out',true);
 });
 motion($('.dust'),[{opacity:.55},{opacity:1},{opacity:.55}],6700,0,'ease-in-out',true);
 motion($('h1'),[{opacity:0,transform:'translateY(-8px)'},{opacity:1,transform:'none'}],740,90);
 all('.year span').forEach((el,i)=>motion(el,[{filter:'blur(9px)',opacity:0},{filter:'blur(0px)',opacity:1}],740,740+65*i));
 all('.intro,.start').forEach((el,i)=>motion(el,[{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'none'}],640,980+i*115));
 position();
}
function animateSection(p){
 const cascade=(sel,from,dur,delay,lag)=>all(sel,p).forEach((n,i)=>motion(n,[from,{opacity:1,transform:'none'}],dur,delay+i*lag));
 cascade('.eyebrow,h2,.hint,.summary,.aftermath p,.restart,.credits',{opacity:0,transform:'translateY(15px)'},600,0,65);
 cascade('.fact',{opacity:0,transform:'translateY(18px)'},500,150,94);
 cascade('.stick',{transform:'scaleY(.025)',opacity:.3},600,140,42);
 cascade('.cal',{opacity:0,transform:'translateY(12px)'},470,100,45);
 cascade('li',{opacity:0,transform:'translateX(22px)'},460,45,60);
 cascade('li i',{opacity:.2,transform:'scaleX(0)'},710,165,60);
 cascade('.chapter',{opacity:0,transform:'translateX(-14px)'},440,185,75);
 all('.card',p).forEach((el,i)=>{
  const to=getComputedStyle(el).transform;
  motion(el,[{opacity:0,transform:'translate(12%,10%) rotate(8deg) scale(.93)'},{opacity:1,transform:to}],590,(2-i)*94);
 });
 motion($('.finyear',p),[{transform:'translateX(-8%)',opacity:0},{transform:'none',opacity:.061}],1500);
}
function setMotion(state){
 still=state;root.classList.toggle('still',state);
 if(still){document.getAnimations().forEach(a=>a.cancel());anims=[]}
 else opening();
 window.dispatchEvent(new Event('yearbook:motion'));
}
document.addEventListener('pointermove',e=>{
 if(still||calm||root.hasAttribute('data-studio')||scrollY>innerHeight||e.pointerType!=='mouse')return;
 const field=$('.field');field.style.setProperty('--px',(e.clientX/innerWidth-.5)*36+'px');field.style.setProperty('--py',(e.clientY/innerHeight-.5)*44+'px');
});
reduced.addEventListener('change',()=>setMotion(reduced.matches));

$('.start').onclick=()=>travel(all('.page')[1]);
$('.restart').onclick=()=>travel($('.cover'));
$('#replay').onclick=()=>{
 travel($('.cover'),true);if(!still){opening();window.dispatchEvent(new Event('yearbook:replay'))}
};
all('.col').forEach(c=>{
 function choose(){
  all('.col').forEach(v=>{v.classList.toggle('active',v===c);v.setAttribute('aria-pressed',v===c)});
  $('#picked').textContent=c.dataset.month+' 月 · '+c.dataset.n+' 条';
 }
 c.onpointerenter=e=>{if(e.pointerType==='mouse')choose()};c.onfocus=choose;c.onclick=choose;
});
function swipe(el,cb){
 let start;
 el.addEventListener('pointerdown',e=>start=e.button===0?[e.pointerId,e.clientX,e.clientY]:null);
 el.addEventListener('pointercancel',()=>{start=null});
 el.addEventListener('pointerup',e=>{
  if(!start||e.pointerId!==start[0])return;
  const x=e.clientX-start[1],y=e.clientY-start[2];start=null;
  if(Math.abs(x)>36&&Math.abs(x)>Math.abs(y)*1.35)cb(x<0?1:-1);
 });
}
all('.stories').forEach(p=>{
 const stack=$('.stack',p),list=all('.card',p),tabs=all('.chapter',p);
 const group={p,index:0,list,pick};
 function pick(i,animate=true){
  group.index=(i+list.length)%list.length;
  list.forEach((el,n)=>{
   const from=getComputedStyle(el).transform;
   el.getAnimations().forEach(a=>a.cancel());
   const k=(n-group.index+list.length)%list.length;
   el.dataset.stack=k;el.setAttribute('aria-hidden',k>0);
   tabs[n].setAttribute('aria-pressed',!k);
   if(!animate||still)return;
   const to=getComputedStyle(el).transform;
   motion(el,[{transform:k?from:'translateX(20px) rotate(2deg) scale(.97)',opacity:k?1:.65},{transform:to,opacity:1}],k?400:300);
  });
 }
 const select=i=>{pick(i)};
 tabs.forEach((b,i)=>b.onclick=()=>select(i));
 let lastSwipe=-1000;
 swipe(stack,d=>{lastSwipe=performance.now();select(group.index+d)});
 stack.onclick=e=>{
  const r=stack.getBoundingClientRect(),x=(e.clientX-r.left)/r.width;
  if(performance.now()-lastSwipe>300&&(x<.25||x>.75))select(group.index+(x<.25?-1:1));
 };
 stack.onpointermove=e=>{
  if(still||e.pointerType!=='mouse')return;
  const r=stack.getBoundingClientRect();
  stack.style.setProperty('--x',e.clientX-r.left+'px');stack.style.setProperty('--y',e.clientY-r.top+'px');
 };
 stack.onpointerleave=()=>{stack.style.removeProperty('--x');stack.style.removeProperty('--y')};
 stack.onkeydown=e=>{
  const key=e.key;
  if(['Home','End','ArrowRight','ArrowLeft'].includes(key)){
   e.preventDefault();e.stopPropagation();
   select(key==='Home'?0:key==='End'?list.length-1:group.index+(key==='ArrowRight'?1:-1));
  }
 };
 pick(0,false);
});

let rec=null,download=null;
const capture=$('#capture'),stop=$('#stop');
const sound=window.yearbookSound;
function status(s){
 if(s==='recording'){
  sound?.begin();
  stop.hidden=false;capture.disabled=true;stop.disabled=false;stop.textContent='停止录制';tell('');
  if(scrollY<32&&!still)$('#replay').click();
 }else if(s==='saving'){
  stop.disabled=true;stop.textContent='保存中';
 }else{
  sound?.finish();
  stop.hidden=true;capture.disabled=false;
  const notices={'no-ffmpeg':'桌面录制需要 FFmpeg，可用网页版录制','record-error':'录制失败，请检查权限或保存路径',recorded:'视频已保存',cancelled:''};
  if(s in notices)tell(notices[s]);
 }
 window.dispatchEvent(new CustomEvent('yearbook:capture',{detail:s}));
}
if(native)native.addEventListener('message',e=>{
 if(['recording','saving','recorded','cancelled','record-error','no-ffmpeg'].includes(e.data))status(e.data);
});

capture.onclick=async()=>{
 capture.disabled=true;
 const scored=sound?.prepare();
 if(native){send(scored?'record-start':'record-start-silent');return}
 if(!navigator.mediaDevices?.getDisplayMedia||!window.MediaRecorder){
  status('unsupported');tell('当前浏览器无法录制标签页，请用桌面版或新版 Chrome、Edge');return;
 }
 let stream;
 try{
  stream=await navigator.mediaDevices.getDisplayMedia({video:{displaySurface:'browser',frameRate:{ideal:30,max:30}},audio:false,preferCurrentTab:true,selfBrowserSurface:'include',monitorTypeSurfaces:'exclude',surfaceSwitching:'exclude'});
  const track=stream.getVideoTracks()[0];
  const surface=track.getSettings().displaySurface;
  if(surface!=='browser'){
   track.stop();status('wrong-surface');tell('为保护隐私，请选择本年报所在的标签页');return;
  }
  // If the browser can restrict tab capture to our own document, reject a
  // different tab before any frame is encoded, even if it is another yearbook.
  if(window.CropTarget?.fromElement&&track.cropTo){
   try{const bounds=await CropTarget.fromElement(document.documentElement);await track.cropTo(bounds)}
   catch{track.stop();status('wrong-surface');return}
  }
  // Never request tab/system sound. Attach only the decoded, embedded score.
  if(scored){
   const scoreTrack=await sound.track();
   if(scoreTrack)stream.addTrack(scoreTrack);
  }
  const monitor=document.createElement('video');
  monitor.srcObject=stream;monitor.muted=true;monitor.playsInline=true;
  monitor.play().catch(()=>{});
  const codecs=scored?['video/webm;codecs=vp8,opus','video/webm;codecs=vp9,opus']:['video/webm;codecs=vp8','video/webm;codecs=vp9'];
  const mimeType=[...codecs,'video/webm','video/mp4'].find(m=>MediaRecorder.isTypeSupported(m));
  const data=[];
  rec=new MediaRecorder(stream,{...(mimeType?{mimeType}:{}),videoBitsPerSecond:8000000,...(scored?{audioBitsPerSecond:160000}:{})});
  rec.ondataavailable=e=>{if(e.data.size)data.push(e.data)};
  rec.onstop=()=>{
   monitor.pause();monitor.srcObject=null;
   stream.getTracks().forEach(t=>t.stop());
   const type=data[0]?.type||rec.mimeType;
   rec=null;
   if(!data.length){status('record-error');tell('没有收到录制画面，请保持标签页可见或使用桌面版');return}
   if(download)URL.revokeObjectURL(download);
   download=URL.createObjectURL(new Blob(data,{type}));
   const link=$('#download');
   link.href=download;link.download='GPT-'+$('.year').getAttribute('aria-label')+'-'+Date.now()+(type.includes('mp4')?'.mp4':'.webm');
   link.hidden=false;link.click();status('recorded');tell('视频已生成');
  };
  track.onended=()=>{if(rec?.state==='recording')rec.stop()};
  rec.onerror=()=>{rec.onstop=null;monitor.pause();monitor.srcObject=null;stream.getTracks().forEach(t=>t.stop());rec=null;status('record-error')};
  rec.start(1000);status('recording');
 }catch(e){
  stream?.getTracks().forEach(t=>t.stop());status(e.name==='NotAllowedError'||e.name==='AbortError'?'cancelled':'record-error');
 }
};
stop.onclick=()=>{
 status('saving');
 if(native)send('record-stop');else if(rec?.state==='recording')rec.stop();
};
function fullState(value){
 full=value;root.classList.toggle('maxed',value);

}
function toggleFull(){
 if(native){send('fullscreen');return}
 if(document.fullscreenElement)document.exitFullscreen();else root.requestFullscreen?.().catch(()=>{});
}
window.addEventListener('beforeprint',()=>{document.getAnimations().forEach(a=>a.cancel());anims=[]});
window.addEventListener('afterprint',()=>opening());
document.addEventListener('fullscreenchange',()=>fullState(Boolean(document.fullscreenElement)));
if(native){
 root.classList.add('desktop');
 $('#min').onclick=()=>send('minimize');$('#quit').onclick=()=>send('close');
 native.addEventListener('message',e=>{if(['fullscreen','restored'].includes(e.data))fullState(e.data==='fullscreen')});
 $('header').onpointerdown=e=>{if(!full&&e.button===0&&!e.target.closest('.tools,.windowkeys')){e.preventDefault();send('drag')}};
 for(const d of ['n','s','w','e','ne','nw','sw','se']){
  const z=document.createElement('i');z.className='resize';
  z.style.cursor=d+'-resize';
  const size=d.length>1?'12px':'5px';
  for(const [key,side] of Object.entries({n:'top',s:'bottom',e:'right',w:'left'}))if(d.includes(key))z.style[side]='0';
  if(/[ns]/.test(d))z.style.height=size;else z.style.top=z.style.bottom='0';
  if(/[we]/.test(d))z.style.width=size;else z.style.left=z.style.right='0';
  z.onpointerdown=e=>{if(e.button===0&&!full){e.preventDefault();send('resize-'+d)}};
  document.body.append(z);
 }
}

document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]'))return;

 if(native&&e.ctrlKey&&e.key==='p'){e.preventDefault();send('print')}
 if(native&&e.key==='F1'){e.preventDefault();send('notices')}
 if(native&&e.key==='F11'){e.preventDefault();toggleFull()}
 if(native&&e.key==='Escape')send('restore');
});
root.classList.add('ready');position();
window.addEventListener('scroll',position,{passive:true});
document.addEventListener('visibilitychange',position);
window.addEventListener('resize',position);
if('IntersectionObserver' in window){
 const observer=new IntersectionObserver(entries=>{
  for(const e of entries)if(e.isIntersecting){animateSection(e.target);observer.unobserve(e.target)}
 },{threshold:.15});
 all('.page:not(.cover)').forEach(p=>observer.observe(p));
}
setMotion(still);
})();
