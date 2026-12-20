(()=>{
 'use strict';
 const root=document.documentElement;
 const $=s=>document.querySelector(s),list=s=>Array.from(document.querySelectorAll(s));
 const simple=()=>root.classList.contains('still')||root.dataset.motion==='calm';
 const base=root.dataset.theme;
 const remix=$('#remix'),restore=$('#restorelook');
 let changing=false;
 function switchLook(b){
   if(changing||root.dataset.film)return;
   const box=b.getBoundingClientRect();
   const alt=!root.hasAttribute('data-remix');
   function apply(){
     root.toggleAttribute('data-remix',alt);
     root.dataset.theme=base;
     restore.hidden=!alt;
     $('#replay').click();
     const main=$('.print.current')||$('.start');
     main?.focus({preventScroll:true});
   }
   if(simple()||!document.startViewTransition){apply();return}
   changing=true;
   root.setAttribute('data-switch','');
   root.style.setProperty('--ix',box.left+box.width*.5+'px');
   root.style.setProperty('--iy',box.top+box.height*.5+'px');
   let done=false;
   const update=()=>{if(!done){done=true;apply()}};
   const end=()=>{root.removeAttribute('data-switch');changing=false};
   try{
     const tr=document.startViewTransition(update);
     tr.ready.catch(()=>{});
     tr.finished.catch(update).finally(end);
   }catch{update();end()}
 }
 remix.onclick=()=>switchLook(remix);
 restore.onclick=()=>switchLook(restore);
 const words=list('[data-phrase]'),cards=list('.quote-deck .lastline');
 words.forEach((button,i)=>{
   button.onclick=()=>{
     if(button.getAttribute('aria-pressed')==='true')return;
     words.forEach((other,index)=>{
       other.setAttribute('aria-pressed',index===i);
       cards[index].hidden=index!==i;
     });
   };
   button.onkeydown=e=>{
     const target={ArrowLeft:(i+words.length-1)%words.length,ArrowRight:(i+1)%words.length,Home:0,End:words.length-1}[e.key];
     if(typeof target!=='number')return;
     e.preventDefault();words[target].focus({preventScroll:true});words[target].click();
   };
 });
 const buttons=list('[data-proof]'),sections=list('.proofset');
 const easing='cubic-bezier(.19,1,.22,1)';
 buttons.forEach((b,i)=>b.onclick=()=>{
   if(b.getAttribute('aria-pressed')==='true')return;
   buttons.forEach((v,j)=>{v.setAttribute('aria-pressed',i===j);sections[j].hidden=i!==j});
   if(!simple())sections[i].animate([{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'none'}],{duration:420,easing});
 });
 // The three lines arrive as offset exposures and settle into a single text layer.
 const observer=new IntersectionObserver(entries=>{
   for(const e of entries){
     if(!e.isIntersecting||simple())continue;
     const words=[...e.target.querySelectorAll('h2 span,h2 em,h2 b')];
     words.forEach((el,i)=>{
       const frames=el.closest('.frames');
       const lean=frames?(-1+i%2*2):1;
       const from=frames?'translateX('+lean*.72+'em)':'translateY(.5em) scale(.87)';
       el.animate([
         {opacity:0,transform:from,clipPath:'inset(0 100% 0 0)',textShadow:'none'},
         {opacity:1,transform:'translateX(0)',clipPath:'inset(-30%)',textShadow:frames?'.3em 0 var(--wash),.6em 0 var(--line)':'none',offset:.53},
         {opacity:1,transform:'none',clipPath:'inset(-30%)',textShadow:'none'}],
         {duration:frames?1100:810,delay:i*(frames?210:130),easing:'cubic-bezier(.16,.68,.27,1)',fill:'backwards'});
     });
   }
 },{threshold:.3});
 for(const el of list('.frames,.lastline'))observer.observe(el);
})();
