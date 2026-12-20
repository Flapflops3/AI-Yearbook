(()=>{
'use strict';
const root=document.documentElement;
const reduce=matchMedia('(prefers-reduced-motion: reduce)');
const quiet=()=>reduce.matches||root.matches('.still,[data-motion=calm],[data-motion=still]');
const tau=Math.PI*2,{sin,cos}=Math;
for(const book of document.querySelectorAll('.find-book')){
  const notes=[...book.querySelectorAll('.find-note')],keys=[...book.querySelectorAll('[data-discovery]')];
  const strip=book.querySelector('.find-switch'),art=book.querySelector('.find-figure');
  const canvas=art.querySelector('canvas'),ctx=canvas.getContext('2d');
  if(!notes.length||!ctx)continue;
  let current=0,visible=false,first=true,frame=0,last=0,clock=0,ink,back,startX,change=0;
  // The title sets the phase and spacing of the ribs; no original text enters the image.
  const shapes=notes.map(note=>{
    const word=note.querySelector('h2').textContent;
    const seed=Array.from(word).reduce((n,c)=>(n*31+c.codePointAt(0))%997,17)/997;
    const [waves,warp,tilt,oval,twist,turn]=({
      quote:[3,.11,.42,.14,.37,.55],
      revision:[5,.068,.26,.066,.86,1.13],
      first:[7,.073,.1,.092,.54,.29],
      question:[2,.128,.66,.125,.43,.06],
      change:[4,.072,.32,.075,.56,.68],
      portrait:[3,.052,.13,.153,.96,1.08]
    })[note.dataset.kind];
    return Array.from({length:112},(_,j)=>{
      const a=tau*j/112,t=waves*a+seed*tau;
      return [.49+warp*sin(t),a+turn+twist*cos(t),oval+.026*sin(2*t),.297+.034*cos(t+seed),tilt,seed];
    });
  });
  let shape=shapes[0],source=shape;
  function draw(){
    const unit=canvas.width/2;
    ctx.setTransform(unit,0,0,unit,unit,unit);
    ctx.clearRect(-1,-1,2,2);
    ctx.lineWidth=Math.max(.005,1.35/unit);
    ctx.strokeStyle=ink;ctx.fillStyle=back;
    ctx.save();
    const t=quiet()?0:clock;
    ctx.rotate(.2*sin(t*.47)+t*.08-.29);
    for(let j=0;j<shape.length;j++){
      const a=tau*j/shape.length;
      const [r,az,b,rad,tilt,seed]=shape[j];
      const pulse=sin(2*a+t+seed*tau),m=r+.023*pulse;
      const x=m*cos(a),y=m*sin(a)*(1-tilt*.35);
      ctx.beginPath();
      ctx.ellipse(x,y,rad+.018*pulse,b,az+.29*sin(t+a*3),0,tau);
      ctx.globalAlpha=.085;ctx.fill();
      ctx.globalAlpha=.67+.32*cos(a+t*.8);ctx.stroke();
    }
    ctx.restore();
  }
  function paint(now){
    frame=0;
    if(quiet()||!visible||document.hidden){shape=shapes[current];change=0;last=0;draw();return}
    if(!last||now-last>=32){
      if(last)clock+=Math.min(60,now-last)*.001;
      last=now;
      if(change){
        const p=Math.min(1,Math.max(0,(now-change)/680));
        if(p===1){shape=shapes[current];change=0}
        else{
          const s=p*p*(3-2*p);
          shape=source.map((e,j)=>e.map((v,i)=>v+(shapes[current][j][i]-v)*s));
        }
      }
      draw();
    }
    frame=requestAnimationFrame(paint);
  }
  function refresh(){
    const c=getComputedStyle(art);
    ink=c.color;back=c.getPropertyValue('--paper').trim()||'#101112';
    const w=Math.min(1600,Math.round(art.clientWidth*Math.min(2.5,devicePixelRatio||1)));
    if(w&&canvas.width!==w)canvas.width=canvas.height=w;
    if(!frame&&w)frame=requestAnimationFrame(paint);
  }
  function align(){
    if(!strip)return;
    const key=keys[current];
    strip.style.setProperty('--marker-width',key.offsetWidth+'px');
    strip.style.setProperty('--marker-x',key.offsetLeft+'px');
  }
  function arrive(){
    const note=notes[current];
    if(!note.animate||quiet())return;
    for(const [i,node] of [...note.querySelectorAll('h2,p,small')].entries()){
      node.getAnimations().forEach(a=>a.cancel());
      node.animate(i?[{opacity:0,transform:'translateY(9px)'},{opacity:1,transform:'none'}]:
       [{clipPath:'inset(-15% 95% -15% -5%)',transform:'translateX(-.26em)',opacity:.25},
        {clipPath:'inset(-15% -5% -15% -5%)',transform:'none',opacity:1}],
       {duration:i?410:570,delay:85*i,fill:'backwards',easing:'cubic-bezier(.2,.8,.21,1)'});
    }
  }
  function select(i){
    if(current===i)return;
    source=shape;change=performance.now();current=i;
    notes.forEach((el,j)=>el.setAttribute('aria-hidden',String(j!==i)));
    keys.forEach((el,j)=>el.setAttribute('aria-pressed',String(j===i)));
    align();refresh();arrive();
  }
  keys.forEach((key,i)=>{
    key.addEventListener('click',()=>select(i));
    key.addEventListener('keydown',e=>{
      const count=keys.length;
      const next={ArrowLeft:(i+count-1)%count,ArrowRight:(i+1)%count,Home:0,End:count-1}[e.key];
      if(typeof next!=='number')return;
      e.preventDefault();e.stopPropagation();keys[next].focus({preventScroll:true});select(next);
    });
  });
  art.addEventListener('pointerdown',e=>{if(e.isPrimary&&keys.length)startX=e.clientX});
  art.addEventListener('pointercancel',()=>{startX=null});
  art.addEventListener('pointerup',e=>{
    if(startX==null||!e.isPrimary)return;
    const dx=e.clientX-startX;startX=null;
    if(Math.abs(dx)>36)select((current+(dx<0?1:-1)+keys.length)%keys.length);
  });
  book.classList.add('live');
  notes.forEach((n,i)=>n.setAttribute('aria-hidden',String(i!==0)));
  const resize=()=>{align();refresh()};
  resize();
  if(window.ResizeObserver)new ResizeObserver(resize).observe(book);
  else window.addEventListener('resize',resize);
  new MutationObserver(refresh).observe(root,{attributes:true,attributeFilter:['class','data-motion','data-theme','data-remix']});
  document.addEventListener('visibilitychange',refresh);
  reduce.addEventListener('change',refresh);
  if(window.IntersectionObserver)new IntersectionObserver(([e])=>{
    visible=e.isIntersecting;
    if(visible&&first){arrive();first=false}
    refresh();
  }).observe(book);
  else visible=true;
}
})();
