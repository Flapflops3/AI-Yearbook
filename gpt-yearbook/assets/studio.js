(()=>{
"use strict";
const $=(s,el=document)=>el.querySelector(s), list=(s,el=document)=>Array.from(el.querySelectorAll(s));
const root=document.documentElement, studio=$('.studio'), still=()=>root.classList.contains('still'), quiet=()=>still()||root.dataset.motion==='calm';
const ease='cubic-bezier(.19,1,.22,1)', clamp=(a,b,v)=>Math.min(b,Math.max(a,v));
const short=(e,from,to,d=500,delay=0)=>{if(!quiet())return e.animate([from,to],{duration:d,delay,easing:ease,fill:'backwards'})};
if(studio){
 studio.style.setProperty('--title-chars',Math.max(1,Array.from($('h1',studio).textContent).length));
 const tray=$('.tray'),cards=list('.print',tray),dots=list('.markers button'),n=cards.length,modal=$('#viewer'),screen=$('.projection'),play=$('#playclip');
 const mod=v=>(v%n+n)%n,wrap=v=>mod(v+n/2)-n/2;
 let target=+studio.dataset.focus,cursor=target,index=target,mouse=0,drift=0,raise=-1,opened=null,manual=false;
 let drag=null,busy=0,frame=0,last=0,intro=-3000,anchor=null;
 const labelPlay=label=>play.setAttribute('aria-label',label);
 const reducedVideo=()=>quiet()&&!manual;
 function soundless(){
   for(const clip of list('.studio video')){
     const use=opened?screen.contains(clip):cards[index].contains(clip);
     const run=use&&!reducedVideo()&&!document.hidden&&(!!opened||scrollY<innerHeight*.86);
     if(run){
       if(clip.paused)clip.play().catch(()=>{if(opened)labelPlay('播放')});
     }else{
       clip.pause();
       if(!use||still())clip.classList.remove('live');
     }
   }
 }
 for(const v of list('.studio video')){
   v.muted=true;
   v.onplaying=()=>{v.classList.add('live');labelPlay('暂停')};
   v.onpause=()=>{if(opened&&screen.contains(v))labelPlay('播放')};
   v.onerror=()=>v.classList.remove('live');
 }
 function paint(t){
   const dt=Math.min(50,Math.max(1,t-last));last=t;frame=0;
   const snap=quiet()||!!drag;
   const follow=snap?1:1-Math.exp(-.012*dt);
   const now=trajectory(t);
   cursor+=(target-cursor)*follow;
   if(Math.abs(target-cursor)<.001)cursor=target;
   drift+=((quiet()?0:mouse)-drift)*(snap?1:1-Math.exp(-.007*dt));
   const w=cards[0].offsetWidth,h=cards[0].offsetHeight;
   const persp=Math.max(w*2.65,740);
   const y=quiet()?0:clamp(0,1,scrollY/Math.max(1,innerHeight));
   const tight=innerWidth<=780||innerHeight>innerWidth;
   const step=tight?w*.36:Math.max(.24*w,Math.min(.46*w,innerWidth*.128));
   const prog=Math.min(1,now/1350);
   const film=root.hasAttribute('data-remix');
   const ang=cursor*22.5+drift*16+y*86+360*(1-Math.pow(1-prog,4));
   studio.style.setProperty('--ang',ang+'deg');
   $('.mast').style.transform='translateY('+y*h*.56+'px) scale('+(1-y*.34)+')';
   $('.mast').style.opacity=1-clamp(0,1,y*2.25);
   cards.forEach((el,i)=>{
     const v=wrap(i-cursor),a=Math.abs(v),s=Math.sign(v);
     const hover=raise===i&&a>.6&&!quiet()&&!drag?1:0;
     el.rise=(el.rise||0)+(hover-(el.rise||0))*follow;
     const lift=el.rise;
     if(Math.abs(lift-hover)>.002)redraw();
     const o=clamp(0,1,(now-55-a*67)/935),f=1-Math.pow(1-o,4);
     const part=f*(1-.58*y);
     const dx=(a*step+(1-Math.exp(-a*2))*w*.083)*s*part;
     const dy=(a*a*h*.017-h*.071*lift)*part;
     const scale=(1-.095*Math.min(4.3,a))*(.82+.18*f)*(1-.13*y);
     const px=dx+drift*w*(.018+a*.009);
     const py=dy+h*(1-f)*.6+y*h*.42;
     const angle=(v*6.5+.65*drift)*part-11*(1-f);
     const yaw=-s*Math.min(50,a*13)*part+drift*5*(1-Math.min(1,a));
     const tilt=(1-f)*44+2*Math.sin(v*1.7);
     const style=el.style;
     style.transform='translate3d('+px+'px,'+py+'px,0) perspective('+persp+'px) rotateZ('+angle+'deg) rotateY('+yaw+'deg) rotateX('+tilt+'deg) scale('+scale+')';
     if(!film&&!quiet()){
       const shape=root.dataset.kind;
       if(shape==='play'){
         const spring=Math.sin(f*Math.PI*2)*h*.073;
         style.transform+=' translateY('+(-spring-h*.018*Math.sin(v*2))+'px) rotateZ('+(2*Math.sin(v*2.2))+'deg)';
       }else if(shape==='paper'){
         style.transform='translate3d('+px+'px,'+py+'px,0) perspective('+persp+'px) rotateY('+(-s*Math.min(a*9,27)+56*(1-f))+'deg) rotateZ('+(angle*.36)+'deg) scale('+scale+')';
       }else if(shape==='code'){
         style.transform='translate3d('+px+'px,'+(dy*.45+y*h*.42+h*.32*(1-f))+'px,0) scale('+scale+')';
       }
     }
     if(film){
       const sep=tight?.83:1.018;
       const d=v*sep*w+drift*w*.034;
       const track=Math.min(1,Math.abs(v));
       const tx=d+(1-f)*w*1.1;
       const ty=(h*track*.043+h*(1-f)*.38+y*h*.32)-lift*h*.052;
       const depth=(1-track*(tight?.22:.08))*(1-.13*y);
       style.transform='translate3d('+tx+'px,'+ty+'px,0) perspective('+persp+'px) rotateY('+(-8*clamp(-1,1,v))+'deg) rotateX('+((1-f)*48)+'deg) scale('+depth+')';
     }
     style.zIndex=100-Math.round(a*12);
     const fade=n>4?clamp(0,1,(Math.min(4.35,n*.5)-a)*2.5):1;
     style.opacity=String(Math.min(1,4*o)*fade);
     const pos=clamp(-1,1,v);
     const pic=$('img',el);
     const aspect=pic?pic.naturalWidth/pic.naturalHeight:1.5;
     style.setProperty('--pos',(50+(aspect>1.99?-26:30)*pos)+'%');
     if(pic&&aspect<1.24){
       pic.style.objectFit='contain';pic.style.transform='translateX('+pos*27+'%) scale('+(1-Math.abs(pos)*.11)+')';
       const video=$('video',el);if(video)video.style.objectFit='contain';
     }
     if(pic&&aspect>1.99){
       pic.style.objectPosition='center';
       pic.style.transform='translateX('+(pos*10)+'%) scale('+(1+Math.abs(pos)*.28)+')';
     }
     style.setProperty('--zoom',1+Math.min(1,a)*.06);
     style.pointerEvents=fade<.2?'none':'';
   });
   if(cursor!==target||Math.abs(drift-(quiet()?0:mouse))>.001||prog<1)redraw();
 }
 function trajectory(t){return quiet()?1600:t-intro}
 function redraw(){if(!frame)frame=requestAnimationFrame(paint)}
 function choose(id,force=false){
   id=mod(id);
   if(id===index&&!force)return;
   if(!force)window.yearbookSound?.pick(id);
   index=id;
   const now=cards[id].dataset;
   dots.forEach((dot,i)=>dot.setAttribute('aria-pressed',i===id));
   cards.forEach((el,i)=>{el.tabIndex=i===id?0:-1;el.classList.toggle('current',i===id)});
   $('#reelnum').textContent=String(id+1).padStart(2,'0');
   $('#workname').textContent=now.name;
   $('#workname').classList.toggle('latin',/^[\x20-\x7f]+$/.test(now.name));
   $('#workkind').textContent=now.kind;
   const sig=$('.signature');sig.getAnimations().forEach(a=>a.cancel());
   short(sig,{opacity:.15,transform:'translateY(6px)'},{opacity:1,transform:'none'},410);
   manual=false;soundless();
 }
 function select(id){
   if(opened)return;
   target=cursor+wrap(id-cursor);target=Math.round(target);raise=-1;
   choose(target);redraw();
 }
 function opening(){
   if(opened)return;
   intro=performance.now();target=cursor=+studio.dataset.focus;drift=mouse=0;
   choose(target,true);
   const v=$('video',cards[index]);if(v&&v.readyState)v.currentTime=0;
   for(const [j,el] of list('.year span').entries()){
     short(el,{clipPath:'inset(99% 0 0)',transform:'translateY(16%)'},{clipPath:'inset(0 0 0)',transform:'none'},850,60+j*80);
   }
   short($('.iris'),{opacity:0,scale:'.06'},{opacity:1,scale:'1'},900,110);
   for(const el of list('.legendline,.directions,.intro,h1'))short(el,{opacity:0,transform:'translateY(9px)'},{opacity:1,transform:'translateY(0)'},650,420);
   redraw();
 }
 function big(source=null,id=index){
   if(opened||drag||busy)return;
   const el=cards[id],ex=$('.exhibit',el),v=$('video',el),r=(source||ex).getBoundingClientRect();
   anchor=source||el;
   opened=el;
   $('#viewtitle').textContent=el.dataset.name;
   $('#viewdate').textContent=el.dataset.date;
   $('#viewcopy').textContent=el.dataset.caption;
   play.hidden=!v;
   for(const el of list('img,video',ex))el.style.removeProperty('transform');
   screen.append(ex);
   modal.showModal();
   $('#dismiss').focus({preventScroll:true});
   const q=ex.getBoundingClientRect();
   const origin='translate('+(r.left-q.left+(r.width-q.width)/2)+'px,'+(r.top-q.top+(r.height-q.height)/2)+'px) scale('+r.width/q.width+','+r.height/q.height+')';
   short(ex,{transform:origin,borderRadius:'22px'},{transform:'none',borderRadius:'6px'},610);
   short(modal,{backgroundColor:'transparent'},{backgroundColor:getComputedStyle(modal).backgroundColor},520);
   for(const row of list('.viewerbar,#viewcopy'))short(row,{opacity:0},{opacity:1},330,150);
   if(v){labelPlay(quiet()?'播放':'暂停');if(!quiet())soundless()}
 }
 async function small(){
   if(!opened||busy)return;
   busy=1;
   const el=opened,ex=$('.exhibit',screen),r=anchor.getBoundingClientRect(),q=screen.getBoundingClientRect();
   const transform='translate('+(r.left-q.left+(r.width-q.width)/2)+'px,'+(r.top-q.top+(r.height-q.height)/2)+'px) scale('+r.width/q.width+','+r.height/q.height+')';
   short(modal,{backgroundColor:getComputedStyle(modal).backgroundColor},{backgroundColor:'transparent'},400);
   const a=short(ex,{transform:'none'},{transform},400);
   if(a)await a.finished.catch(()=>{});
   el.append(ex);modal.close();opened=null;busy=0;manual=false;anchor.focus({preventScroll:true});anchor=null;soundless();redraw();
 }
 const collection=$('.archive');
 if(collection&&$('.mosaic')){
   $('.mosaic').onclick=()=>collection.scrollIntoView({behavior:quiet()?'instant':'smooth',block:'start'});
   const thumbs=list('.specimen',collection);
   const appear=new IntersectionObserver(entries=>{
     for(const ent of entries)if(ent.isIntersecting){
       const panel=ent.target,idx=thumbs.indexOf(panel);
       short(panel,{opacity:.32,transform:'translateY(22px)'},{opacity:1,transform:'none'},620,(idx%4)*55);
       appear.unobserve(panel);
     }
   });
   for(const tile of thumbs){
     const id=+tile.dataset.work,card=cards[id],im=$('img,.press',card).cloneNode(true),host=$('.thumbnail',tile);
     im.style.cssText='';im.setAttribute('aria-hidden','true');
     if(im.tagName==='IMG'){im.alt='';im.loading='lazy'}
     host.style.backgroundColor=card.style.getPropertyValue('--board');
     if($('video',card))host.classList.add('moving');
     host.append(im);tile.onclick=()=>big(tile,id);appear.observe(tile);
   }
   // Two continuous horizontal / circular / vertical tracks. Each uses native glyph advances.
   const paths=list('textPath',collection);
   function route(){
     if(!paths.length)return;
     const r=$('.arcposter').getBoundingClientRect(),p=quiet()?.3:clamp(0,1,(innerHeight-r.top)/(innerHeight+r.height));
     paths.forEach((path,i)=>path.setAttribute('startOffset',Math.round((i?274:180)+p*(i?182:347))));
   }
   window.addEventListener('scroll',route,{passive:true});
   window.addEventListener('resize',route);window.addEventListener('yearbook:motion',route);route();
 }
 const recStop=$('#stop'),popupStop=document.createElement('button');
 popupStop.textContent='停止录制';popupStop.hidden=recStop.hidden;
 popupStop.onclick=()=>recStop.click();
 play.before(popupStop);
 new MutationObserver(()=>{popupStop.hidden=recStop.hidden;popupStop.disabled=recStop.disabled;popupStop.textContent=recStop.textContent}).observe(recStop,{attributes:true,childList:true});
 play.onclick=()=>{
   const v=$('video',screen);if(!v)return;
   if(!v.paused){v.pause();manual=false}
   else{manual=true;v.play().catch(()=>labelPlay('无法播放'))}
 };
 $('#dismiss').onclick=screen.onclick=small;
 modal.oncancel=e=>{e.preventDefault();small()};
 modal.addEventListener('keydown',e=>{e.stopPropagation()});
 tray.onpointerdown=e=>{
   if(!e.isPrimary||e.button!==0||opened)return;
   const hit=e.target.closest('.print');
   if(!hit)return;
   tray.setPointerCapture(e.pointerId);
   drag={x:e.clientX,x0:e.clientX,pointer:e.pointerId,start:cursor,last:performance.now(),v:0,id:cards.indexOf(hit),moved:false};
 };
 tray.onpointermove=e=>{
   if(!drag){
     const el=e.target.closest('.print');
     const id=cards.indexOf(el);if(raise!==id){raise=id;redraw()}return;
   }
   if(e.pointerId!==drag.pointer)return;
   const d=drag.x0-e.clientX;
   if(!drag.moved&&Math.abs(d)<6)return;
   drag.moved=true;
   const now=performance.now(),dt=Math.max(1,now-drag.last);
   drag.v=.45*drag.v+.55*(drag.x-e.clientX)/dt;
   drag.x=e.clientX;drag.last=now;
   target=cursor=drag.start+d/Math.max(105,cards[0].offsetWidth*.5);
   choose(Math.round(target));redraw();
 };
 tray.onpointerleave=()=>{raise=-1;redraw()};
 function end(e){
   if(!drag||drag.pointer!==e.pointerId)return;
   const g=drag;drag=null;
   if(g.moved||e.type==='pointercancel'){
     const add=performance.now()-g.last<84?clamp(-1.15,1.15,g.v*.33):0;
     select(Math.round(cursor+add));
   }else if(g.id===index)big();else select(g.id);
 }
 tray.onpointerup=tray.onpointercancel=end;
 cards.forEach((el,i)=>el.onclick=e=>{if(e.detail===0)(i===index?big():select(i))});
 dots.forEach((d,i)=>d.onclick=()=>select(i));
 const markers=$('.markers');
 markers.onpointerdown=e=>{markers.setPointerCapture(e.pointerId)};
 markers.onpointermove=e=>{
   if(!markers.hasPointerCapture(e.pointerId))return;
   const r=markers.getBoundingClientRect();
   select(clamp(0,n-1,Math.floor((e.clientX-r.left)*n/r.width)));
 };
 markers.onpointerup=e=>{
   const r=markers.getBoundingClientRect();
   select(clamp(0,n-1,Math.floor((e.clientX-r.left)*n/r.width)));
 };
 document.addEventListener('keydown',e=>{
   if(opened||e.altKey||e.metaKey||e.ctrlKey||scrollY>innerHeight*.57||e.target.closest('.tools'))return;
   if(['ArrowRight','ArrowLeft','Home','End'].includes(e.key)){
     e.preventDefault();select(e.key==='Home'?0:e.key==='End'?n-1:index+(e.key==='ArrowRight'?1:-1));
     if(e.target.closest('.print'))cards[index].focus({preventScroll:true});
   }
 });
 window.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&!opened&&!drag&&!quiet()&&scrollY<innerHeight*.8){mouse=e.clientX/innerWidth*2-1;redraw()}},{passive:true});
 document.addEventListener('pointerleave',()=>{mouse=0;redraw()});
 window.addEventListener('scroll',()=>{if(scrollY<innerHeight*1.1)redraw();if(!opened)soundless()},{passive:true});
 window.addEventListener('resize',redraw);
 window.addEventListener('yearbook:motion',()=>{soundless();redraw()});
 window.addEventListener('yearbook:replay',opening);
 document.addEventListener('visibilitychange',soundless);
 opening();
}
const pair=$('.pair');
if(pair){
  const slider=$('input',pair), cards=list('.print');
  const getshot=i=>{const copy=$('img',cards[i]).cloneNode();copy.removeAttribute('style');return copy};
  $('.leftshot',pair).append(getshot(+pair.dataset.before));
  $('.rightshot',pair).append(getshot(+pair.dataset.after));
  let touched=false, run=0;
  const move=v=>{
    slider.value=v;
    pair.style.setProperty('--split',v+'%');
    slider.setAttribute('aria-valuetext',$('figcaption button',pair).textContent+' '+Math.round(v)+'%');
  };
  function sweep(start,end,len){
    const stamp=performance.now();
    cancelAnimationFrame(run);
    if(quiet()){move(end);return}
    function step(t){
      const at=clamp(0,1,(t-stamp)/len);
      move(start+(end-start)*(.5-.5*Math.cos(Math.PI*at)));
      if(at<1)run=requestAnimationFrame(step);
    }
    step(stamp)
  }
  slider.onpointerdown=()=>{touched=true;cancelAnimationFrame(run)};
  slider.oninput=()=>{touched=true;cancelAnimationFrame(run);move(+slider.value)};
  for(const button of list('[data-place]',pair))button.onclick=()=>{touched=true;sweep(+slider.value,+button.dataset.place,690)};
  window.addEventListener('yearbook:motion',()=>{if(quiet())cancelAnimationFrame(run)});
  move(52);
  new IntersectionObserver((entries,obs)=>{
    if(entries.some(e=>e.isIntersecting)){
      obs.disconnect();
      if(!touched&&!quiet())sweep(98,44,1450);
    }
  },{threshold:.5}).observe(pair);
}
// Move the emphasis down the Skill list once. Real line boxes expand with the type.
for(const panel of list('.skills ol')){
 const lines=list('li',panel);if(!lines.length)continue;
 let raf=0,stamp=0;
 function wave(t){
   const pos=(t-stamp)/212-1.8;
   lines.forEach((li,i)=>{
     const w=quiet()?0:Math.exp(-Math.pow((i-pos)/.96,2));
     li.style.setProperty('--wave',w.toFixed(3));
   });
   if(!quiet()&&pos<lines.length+2)raf=requestAnimationFrame(wave);else clear();
 }
 function clear(){cancelAnimationFrame(raf);lines.forEach(li=>li.style.setProperty('--wave','0'))}
 function run(){if(quiet())return;clear();stamp=performance.now();raf=requestAnimationFrame(wave)}
 new IntersectionObserver(([e])=>{if(e.isIntersecting)run();else clear()},{threshold:.32}).observe(panel);
 panel.addEventListener('pointermove',e=>{
   if(e.pointerType!=='mouse'||quiet())return;
   const li=e.target.closest('li');if(!li)return;
   clear();
   const j=lines.indexOf(li);
   lines.forEach((el,i)=>el.style.setProperty('--wave',i===j?'1':Math.abs(i-j)===1?'.28':'0'));
 });
 panel.addEventListener('pointerleave',clear);
 window.addEventListener('yearbook:motion',clear);
}
const ledger=$('.ledger');
if(ledger){
 const periods=list('.period'),projects=list('.project'),counter=$('.counter');
 let monthly=[];
 const switches=list('[data-set]',ledger),entries=$('.entries'),input=$('.lookup input');
 const track=$('.track',ledger);
 function scroller(){
   const visible=entries.clientHeight,full=entries.scrollHeight;
   track.hidden=visible>=full-1;
   track.style.top=entries.offsetTop+'px';
   track.style.height=visible+'px';
   track.style.setProperty('--reach',(100*visible/Math.max(full,1))+'%');
   track.style.setProperty('--scrolltop',(100*entries.scrollTop/Math.max(full,1))+'%');
 }
 entries.addEventListener('scroll',scroller,{passive:true});
 new ResizeObserver(scroller).observe(entries);
 let filter=switches[0]?.dataset.set||'project';
 function match(){
   const q=input.value.trim().toLocaleLowerCase();
   let hits=0;
   for(const row of list('[data-kind]',entries)){
     const valid=(q?$('span',row).textContent.toLocaleLowerCase().includes(q):row.dataset.kind===filter);
     row.hidden=!valid;if(valid)hits++;
   }
   $('.nomatch',ledger).hidden=hits>0;
   switches.forEach(b=>b.setAttribute('aria-pressed',!q&&filter===b.dataset.set));
   entries.scrollTop=0;scroller();
   if(projects.some(p=>p.hidden&&p.getAttribute('aria-pressed')==='true'))show(projects[0]);
 }
 for(const tab of switches)tab.onclick=()=>{finish();filter=tab.dataset.set;input.value='';match();show(projects[0])};
 input.oninput=()=>{finish();match()};
 match();
 function month(i){
   periods.forEach((el,j)=>{el.classList.toggle('active',i===j);el.tabIndex=i===j?0:-1;el.setAttribute('aria-pressed',i===j)});
   $('#monthread').textContent=periods[i].dataset.label+' · '+(monthly[i]?monthly[i].toLocaleString('en-US'):'无记录');
 }
 function show(btn){
   projects.forEach(p=>p.setAttribute('aria-pressed',btn===p));
   const data=btn.dataset;
   $('#chosen').textContent=$('span',btn).textContent;
   for(const key of ['input','output','cache','think']){
     const node=$('#v-'+key);node.textContent=data[key];
     short(node,{opacity:.25,transform:'translateY(7px)'},{opacity:1,transform:'none'},425);
   }
   monthly=data.months.split(',').map(Number);
   const peak=Math.max(...monthly);
   periods.forEach((el,i)=>{
     el.style.setProperty('--frac',peak?monthly[i]/peak:0);
     el.setAttribute('aria-label',el.dataset.label+' '+(monthly[i]?monthly[i].toLocaleString('en-US')+' Token':'无记录'));
   });
   month(monthly.indexOf(peak));
 }
 projects.forEach(b=>b.onclick=()=>{finish();show(b)});
 periods.forEach((b,i)=>{
   b.onclick=b.onfocus=()=>month(i);
   b.onpointermove=e=>{if(e.pointerType==='mouse')month(i)};
   b.onkeydown=e=>{
     if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
     e.preventDefault();
     periods[e.key==='Home'?0:e.key==='End'?periods.length-1:clamp(0,periods.length-1,i+(e.key==='ArrowRight'?1:-1))].focus({preventScroll:true});
   };
 });
 const freqs=$('.frequencies');
 function scrubday(e){
   const r=freqs.getBoundingClientRect();
   month(clamp(0,periods.length-1,Math.floor((e.clientX-r.left)*periods.length/r.width)));
 }
 freqs.onpointerdown=e=>{if(e.pointerType==='touch'){freqs.setPointerCapture(e.pointerId);scrubday(e)}};
 freqs.onpointermove=e=>{if(freqs.hasPointerCapture(e.pointerId))scrubday(e)};
 show(projects[0]);
 // Vertical type rolls. Keep punctuation on its own baseline and the final value accessible.
 const total=Number(counter.dataset.amount),fmt=new Intl.NumberFormat('en-US');
 const dest=fmt.format(total);
 const rows=projects.map(el=>{const b=$('b',el);return [b,Number(b.textContent.replaceAll(',',''))]});
 const reels=[], digits=String(total).length;
 const stagger=Math.min(66,680/Math.max(1,digits-1)), tail=stagger*.47;
 const run=855, span=run+(digits-1)*(stagger+tail);
 let tokenFrame=0,inView=false,armed=true;
 counter.setAttribute('aria-label',dest);
 counter.style.setProperty('--digits',digits);
 function build(){
   if(reels.length)return;
   const frag=document.createDocumentFragment();
   for(const ch of dest){
     const viewport=document.createElement('span');
     viewport.setAttribute('aria-hidden','true');
     if(ch===','){
       viewport.className='comma';viewport.textContent=ch;
     }else{
       const i=reels.length,steps=10+Number(ch);
       viewport.className='place';
       const tape=document.createElement('span');tape.className='tape';
       for(let k=0;k<=steps;k++){
         const g=document.createElement('i');g.textContent=k%10;tape.append(g);
       }
       const start=stagger*i, duration=run+tail*i;
       viewport.dataset.stop=Math.round(start+duration);
       viewport.append(tape);reels.push({viewport,tape,start,duration,steps});
     }
     frag.append(viewport);
   }
   counter.replaceChildren(frag);counter.classList.add('rolled');
 }
 function roll(ms){
   for(const [i,slot] of reels.entries()){
     const {viewport,tape,start,duration,steps}=slot;
     const t=clamp(0,1,(ms-start)/duration);
     if(slot.progress===t)continue;
     slot.progress=t;
     // A gentle pickup, a rapid middle and a short, exact registration on the baseline.
     const p=t===1?1:1-Math.pow(1-t,2.12)*(1+2.12*t);
     tape.style.transform='translate3d(0,'+(-100*p*steps)+'%,0)';
     viewport.classList.toggle('locked',t===1);
     viewport.style.opacity=t===0&&i<reels.length-1?'0':String(Math.min(1,.15+t*12));
     if(!t&&i===reels.length-1)viewport.style.opacity='1';
   }
   counter.classList.toggle('marking',ms>80);
 }
 function draw(p){
   for(const [el,n] of rows)if(p===1||!el.parentElement.hidden)el.textContent=fmt.format(p===1?n:Math.floor(n*p));
   ledger.style.setProperty('--meter',p.toFixed(6));
   ledger.style.setProperty('--fade',Math.min(1,.12+2.5*p));
 }
 function finish(){
   cancelAnimationFrame(tokenFrame);tokenFrame=0;
   ledger.classList.remove('counting');
   roll(span+10);draw(1);
 }
 function prepare(){
   if(quiet()){finish();return}
   build();ledger.classList.add('counting');roll(0);draw(0);
 }
 function count(){
   if(quiet()||!armed)return;
   armed=false;
   prepare();
   const t0=performance.now()+85;
   window.yearbookSound?.roll(reels);
   function tick(t){
     const ms=Math.max(t-t0,0),u=clamp(0,1,ms/span);
     if(u>=1||quiet()){finish();return}
     roll(ms);
     draw(1-Math.pow(1-u,2.7)*(1+1.65*u));
     tokenFrame=requestAnimationFrame(tick);
   }
   tokenFrame=requestAnimationFrame(tick);
 }
 window.addEventListener('yearbook:motion',finish);
 window.addEventListener('beforeprint',finish);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)finish()});
 function reset(){
   if(tokenFrame)finish();
   armed=true;prepare();
 }
 window.addEventListener('yearbook:replay',reset);
 if(!quiet()&&counter.getBoundingClientRect().top>=innerHeight)prepare();
 const io=new IntersectionObserver(entries=>{
   for(const e of entries){
     if(e.isIntersecting&&e.intersectionRatio>.49){inView=true;count()}
     else if(!e.isIntersecting){
       if(inView||tokenFrame)finish();
       if(e.boundingClientRect.top>=innerHeight*.94&&inView)reset();
       inView=false;
     }
   }
 },{threshold:[0,.5,1]});io.observe(counter);
 // Deep links and fast scrolling can skip the counter entirely.
 new IntersectionObserver(entries=>{
   if(entries.some(e=>e.isIntersecting)&&counter.getBoundingClientRect().bottom<0){armed=false;finish()}
 },{threshold:0}).observe($('.analytics'));
}
})();
