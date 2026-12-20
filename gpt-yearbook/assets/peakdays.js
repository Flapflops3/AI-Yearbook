;(()=>{
 for(const scene of document.querySelectorAll('.peakdays')){
   const tabs=[...scene.querySelectorAll('[data-peak]')];
   const leaves=[...scene.querySelectorAll('.leaf')],stack=scene.querySelector('.date-stack');
   const silent=()=>document.documentElement.matches('.still,[data-motion="calm"],[data-motion="still"]');
   let current=0;
   const flip=next=>{
     if(current===next)return;
     const old=leaves[current],fresh=leaves[next],sign=next>current?1:-1;
     current=next;
     tabs.forEach((b,i)=>b.setAttribute('aria-pressed',i===next));
     for(const e of leaves){
       e.getAnimations().forEach(a=>a.cancel());
       e.hidden=e!==fresh;e.style.zIndex='';e.removeAttribute('aria-hidden');
     }
     if(silent())return;
     old.hidden=false;old.setAttribute('aria-hidden','true');old.style.zIndex='2';
     const frames=[{transform:'rotateX(0) rotateZ(0)',opacity:1},{transform:'rotateX(54deg) rotateZ('+sign*1.3+'deg)',opacity:1,offset:.55},{transform:'rotateX(104deg) rotateZ('+sign*2.8+'deg)',opacity:0}];
     const anim=old.animate(frames,{duration:540,easing:'cubic-bezier(.39,.05,.43,.95)',fill:'forwards'});
     anim.onfinish=()=>{if(leaves[current]!==old){old.hidden=true;old.style.zIndex=''}anim.cancel()};
     fresh.animate([{filter:'brightness(.82)',transform:'translateY(1.5%)'},{filter:'brightness(1)',transform:'none'}],{duration:475,easing:'ease-out'});
   };
   tabs.forEach((tab,i)=>{
     tab.onclick=()=>flip(i);
     tab.onkeydown=e=>{
       const n={Home:0,End:tabs.length-1,ArrowRight:(i+1)%tabs.length,ArrowLeft:(i+tabs.length-1)%tabs.length}[e.key];
       if(typeof n!=='number')return;
       e.preventDefault();tabs[n].focus({preventScroll:true});flip(n);
     };
   });
   if('IntersectionObserver' in window){
     const io=new IntersectionObserver(([entry])=>{
       if(!entry.isIntersecting||silent())return;
       stack.animate([{transform:'translateY(8%) rotate(-6deg)',opacity:0},{transform:'none',opacity:1}],{duration:810,easing:'cubic-bezier(.19,1,.22,1)'});
       tabs.forEach((el,i)=>el.animate([{transform:'translateY(8px)',opacity:0},{transform:'none',opacity:1}],{duration:420,delay:i*52,fill:'backwards'}));
     },{threshold:.26});
     io.observe(scene);
   }
 }
})();
