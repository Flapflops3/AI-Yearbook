(()=>{
'use strict';
const byId=id=>document.getElementById(id);
const save=byId('savefilm'),skip=byId('skipfilm'),note=byId('filmstatus');
const capture=byId('capture'),stop=byId('stop'),root=document.documentElement;
if(!save||!skip||!note||!capture||!stop)return;
// A small, page-local trail of times, normalized positions and approved control
// indices. No keys, pointer coordinates, search strings, URLs or screen buffers.
const list=selector=>Array.from(document.querySelectorAll(selector));
const controls={
 discovery:list('[data-discovery]'),phrase:list('[data-phrase]'),peak:list('[data-peak]'),path:list('[data-path-project]'),proof:list('[data-proof]'),heat:list('[data-rh]'),marker:list('.markers button'),chapter:list('.chapter'),column:list('.col'),
 project:list('.ledger .project'),filter:list('.ledger [data-set]'),
 period:list('.ledger .period'),pair:list('.pair [data-place]'),
 card:list('.tray .print'),tile:list('.archive .specimen')
};
const range=document.querySelector('.pair input[type=range]');
const entries=document.querySelector('.ledger .entries'),viewer=byId('viewer');
const lookup=document.querySelector('.lookup input');
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
const height=()=>Math.max(1,root.scrollHeight-innerHeight);
const pos=()=>clamp(Math.round(scrollY/height()*10000),0,10000);
const jump=y=>window.scrollTo({top:y/10000*height(),behavior:'instant'});
const listPos=()=>entries?Math.round(entries.scrollTop/Math.max(1,entries.scrollHeight-entries.clientHeight)*1000):0;
const progress=()=>performance.now();
let phase='',frame=0,timeout=0,home=0,saved=[],restarted=false,quietUntil=0,tileOpened=-1;
const trail=[{t:progress(),y:0,type:'',id:0}];
const pressed=node=>node.getAttribute('aria-pressed')==='true';
function mark(type='',id=0,force=false){
 if(phase||(!force&&progress()<quietUntil)||!Number.isFinite(id)||id<0)return;
 const t=progress(),y=pos(),last=trail[trail.length-1];
 if(!type&&!force&&Math.abs(y-last.y)<4)return;
 // During a rapid drag, keep only the most recent value of that control.
 if(trail.length>1&&type===last.type&&!force){
   if(type&&last.id===id&&last.y===y)return;
   if(t-last.t<(type?165:90)&&!['tile','card','close'].includes(type)){
     last.id=id;last.y=y;return;
   }
 }
 trail.push({t,y,type,id});
 if(trail.length>280)trail.splice(1,1);
}
window.addEventListener('scroll',()=>mark(),{passive:true});
entries?.addEventListener('scroll',()=>mark('list',listPos()),{passive:true});
range?.addEventListener('input',()=>mark('range',clamp(range.valueAsNumber,0,100)));
controls.pair.forEach((b,i)=>b.addEventListener('click',()=>mark('pair',i)));
// The gallery moves focus to its close button as soon as it opens.
controls.tile.forEach((tile,i)=>tile.addEventListener('click',()=>{
 if(!phase&&viewer?.open)tileOpened=i;
}));
// Observe state transitions instead of capturing the user's clicks or keystrokes.
// This also covers swipes, keyboard selection, and pointer scrubbing.
const watch=new MutationObserver(changes=>{
 if(phase)return;
 for(const {target,oldValue} of changes){
   if(target===viewer){
     if(!viewer.open){tileOpened=-1;mark('close');continue}
     const active=controls.card.findIndex(el=>el.classList.contains('current'));
     if(tileOpened>=0)mark('tile',tileOpened);
     else if(active>=0)mark('card',active);
     tileOpened=-1;
     continue;
   }
   if(oldValue==='true'||!pressed(target))continue;
   for(const key of ['discovery','phrase','peak','path','proof','heat','marker','chapter','column','filter','project','period']){
     const id=controls[key].indexOf(target);
     if(id>=0){mark(key,id);break}
   }
 }
});
for(const key of ['discovery','phrase','peak','path','proof','heat','marker','chapter','column','filter','project','period']){
 for(const el of controls[key])watch.observe(el,{attributeFilter:['aria-pressed'],attributeOldValue:true});
}
if(viewer)watch.observe(viewer,{attributeFilter:['open']});
function snapshot(){
 const state=[];
 for(const type of ['discovery','phrase','peak','path','proof','heat','filter','project','period','column','chapter','marker']){
   controls[type].forEach((el,id)=>{if(pressed(el))state.push({type,id})});
 }
 if(entries)state.push({type:'list',id:listPos()});
 if(range)state.push({type:'range',id:range.valueAsNumber});
 return state;
}
const initial=snapshot();
function apply({type,id}){
 if(!type)return;
 if(type==='close'){if(viewer?.open)byId('dismiss')?.click();return}
 if(viewer?.open)return;
 if(type==='list'){
   if(entries)entries.scrollTop=id/1000*Math.max(0,entries.scrollHeight-entries.clientHeight);
   return;
 }
 if(type==='range'){
   if(range){range.valueAsNumber=id;range.dispatchEvent(new Event('input',{bubbles:true}))}
   return;
 }
 // Avoid clearing a search the reader has left in the ledger.
 if(type==='filter'&&lookup&&!lookup.matches(':placeholder-shown'))return;
 const target=controls[type]?.[id];
 if(!target||target.hidden||target.disabled)return;
 if(type==='card'&&!target.classList.contains('current'))controls.marker[id]?.click();
 if(type==='card'||type==='tile'||type==='pair'||!pressed(target))target.click();
}
function schedule(){
 const viewports=height()/Math.max(1,innerHeight),steps=[];
 let previous=trail[0];
 for(let i=1;i<trail.length;i++){
   const hit=trail[i],next=trail[i+1],moved=hit.y-previous.y;
   const distance=Math.abs(moved)*viewports/10000;
   const elapsed=Math.max(0,hit.t-previous.t);
   // Remove interior points of a continuous scroll, retaining pauses and reversals.
   if(!hit.type&&next&&elapsed<350&&distance<.42&&
       (next.y-hit.y)*moved>=0&&next.t-hit.t<260)continue;
   const popup=hit.type==='card'||hit.type==='tile';
   const pause=popup?1150:hit.type==='close'?520:hit.type==='range'||hit.type==='list'?120:hit.type?350:0;
   const move=distance>.005?clamp(distance*780,130,5000):0;
   if(!move&&!pause&&!hit.type&&i<trail.length-1)continue;
   steps.push({from:previous.y,to:hit.y,hit,move,pause,rest:clamp(elapsed-move,0,1050)});
   previous=hit;
 }
 return steps;
}
function stopFilm(){
 if(phase==='recording'&&!stop.disabled)stop.click();
}
function play(){
 const steps=schedule();
 // Compress idle time first. Keep transitions readable even for a long visit.
 const cost=steps.reduce((sum,s)=>sum+s.move+s.pause+s.rest,0);
 const speed=Math.min(1,30000/Math.max(1,cost));
 const start=progress();
 let cursor=start+1250,index=0;
 for(const s of steps){
   s.begin=cursor+s.rest*speed;
   s.end=s.begin+s.move*speed;
   cursor=s.end+Math.max(s.pause*speed,s.hit.type==='close'?470:0);
 }
 const end=cursor+1050;
 window.yearbookSound?.fade((end-start)/1000);
 function paint(now){
   if(phase!=='recording')return;
   while(index<steps.length){
     const s=steps[index];
     if(now<s.begin)break;
     if(now<s.end){
       const x=(now-s.begin)/(s.end-s.begin);
       const u=s.move>450?x*x*(3-2*x):x;
       jump(s.from+(s.to-s.from)*u);
       break;
     }
     jump(s.to);apply(s.hit);index++;
   }
   if(now>=end){stopFilm();return}
   frame=requestAnimationFrame(paint);
 }
 frame=requestAnimationFrame(()=>{
   if(phase!=='recording')return;
   if(!restarted)byId('replay')?.click();
   frame=requestAnimationFrame(paint);
 });
 // A backgrounded or suspended compositor must not leave capture running.
 timeout=setTimeout(stopFilm,Math.max(5000,end-start+2000));
}
function cancelTimeline(){
 cancelAnimationFrame(frame);clearTimeout(timeout);frame=timeout=0;
}
const result={
 recorded:'视频已生成',cancelled:'已取消导出，可重新选择',
 'record-error':'导出失败，请检查录制权限后重试',
 unsupported:'当前浏览器无法录制，请用桌面版或新版 Chrome、Edge',
 'wrong-surface':'请只选择本年报所在的标签页',
 'no-ffmpeg':'桌面导出需要 FFmpeg，也可使用网页版'
};
function finish(reason){
 cancelTimeline();
 if(viewer?.open)byId('dismiss')?.click();
 const restore=phase!=='waiting';
 delete root.dataset.film;
 if(restore)saved.forEach(apply);
 jump(home);
 phase='';quietUntil=progress()+500;
 save.disabled=skip.disabled=false;
 note.textContent=result[reason]||result['record-error'];
 save.focus({preventScroll:true});
}
window.addEventListener('yearbook:replay',()=>{if(phase)restarted=true});
window.addEventListener('yearbook:capture',e=>{
 if(!phase)return;
 const s=e.detail;
 if(s==='recording'){
   if(phase!=='waiting')return;
   phase=root.dataset.film='recording';
   note.textContent='';
   initial.forEach(apply);
   play();
 }else if(s==='saving'){
   cancelTimeline();phase=root.dataset.film='saving';
 }else finish(s);
});
skip.addEventListener('click',()=>{
 if(!phase)note.textContent='未录制本次浏览';
});
save.addEventListener('click',()=>{
 if(phase||capture.disabled)return;
 mark('',0,true);home=pos();saved=snapshot();restarted=false;
 phase=root.dataset.film='waiting';
 save.disabled=skip.disabled=true;note.textContent='';
 jump(0);
 // Keep the capture request in the original user activation, without an await.
 try{capture.click()}catch{finish('record-error')}
});
document.addEventListener('keydown',e=>{
 if(phase==='recording'&&e.key==='Escape'){
   e.preventDefault();e.stopImmediatePropagation();stopFilm();
 }
},true);
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopFilm()});
window.addEventListener('pagehide',()=>{stopFilm();trail.length=1});
})();
