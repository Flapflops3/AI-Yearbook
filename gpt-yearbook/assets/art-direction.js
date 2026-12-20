(() => {
'use strict';
const plan=/*__ART_BRIEF__*/{};
const root=document.documentElement, studio=document.querySelector('.studio');
if(!root.hasAttribute('data-artwork')||!Array.isArray(plan.refs))return;
const photos=Array.from(document.querySelectorAll('.tray .print .exhibit>img'));
const set=(key,value)=>root.style.setProperty('--art-'+key,value);
const cap=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const choose=(key,suggestion)=>plan[key]??suggestion;
const mix=(a,b,k)=>a.map((n,i)=>Math.round(n*(1-k)+b[i]*k));
const hex=a=>'#'+a.map(n=>n.toString(16).padStart(2,'0')).join('');
function light(rgb) {
 const val=rgb.map(v=>v<=10.31475?v/3294.6:((v/255+.055)/1.055)**2.4);
 return .2126*val[0]+.7152*val[1]+.0722*val[2];
}
function safe(original,back,foreground,min) {
 const y=light(back)+.05;
 for(let step=0;step<=32;step++){
   const c=mix(original,foreground,step/32),r=(light(c)+.05)/y;
   if(Math.max(r,1/r)>=min)return c;
 }
 return foreground;
}
function sample(image) {
 if(!image?.naturalWidth||!image.naturalHeight)return null;
 const size=36,sheet=document.createElement('canvas');
 sheet.width=size;sheet.height=size;
 const c=sheet.getContext('2d',{willReadFrequently:true});
 c.drawImage(image,0,0,size,size);
 const pixels=c.getImageData(0,0,size,size).data;
 const bins=new Map(),lumas=[];
 let dx=0,dy=0,n=0;
 for(let i=0;i<size*size;i++) {
   const x=i%size,y=Math.floor(i/size),o=i*4;
   if(pixels[o+3]<96)continue;
   const r=pixels[o],g=pixels[o+1],b=pixels[o+2];
   const l=(.2126*r+.7152*g+.0722*b)/255;
   lumas[i]=l;
   if(x&&lumas[i-1]!==undefined)dx+=Math.abs(l-lumas[i-1]);
   if(y&&lumas[i-size]!==undefined)dy+=Math.abs(l-lumas[i-size]);
   const key=(r>>5)*64+(g>>5)*8+(b>>5);
   if(!bins.has(key))bins.set(key,{key,total:0,rgb:[0,0,0],edge:0});
   const row=bins.get(key);row.total++;
   row.rgb[0]+=r;row.rgb[1]+=g;row.rgb[2]+=b;
   if(x<3||y<3||x>=size-3||y>=size-3)row.edge++;
   n++;
 }
 if(n<10)return null;
 for(const row of bins.values()){
   row.rgb=row.rgb.map(v=>Math.round(v/row.total));
   row.fraction=row.total/n;
 }
 const colors=Array.from(bins.values()).sort((a,b)=>(b.edge*2+b.total)-(a.edge*2+a.total));
 return {image,colors,bins,aspect:image.naturalWidth/image.naturalHeight,detail:cap((dx+dy)*3.4/n),
         slope:cap((dx-dy)/Math.max(1,dx+dy),-1,1)};
}
function centrality(a,b) {
 let common=0;
 for(const row of a.colors)common+=Math.min(row.fraction,b.bins.get(row.key)?.fraction||0);
 return common-.18*Math.abs(a.detail-b.detail)-.1*Math.abs(a.slope-b.slope);
}
function artColors(exemplar,all){
 const base=exemplar.colors[0].rgb;
 const dark=light(base)<.205,white=[255,255,255],black=[0,0,0];
 const paper=mix(base,dark?black:white,dark?.4:.65),ink=mix(dark?white:black,base,.065);
 for(const row of exemplar.colors){
   const support=all.reduce((n,b)=>n+(b.bins.has(row.key)?1:0),0)/all.length;
   const sat=(Math.max(...row.rgb)-Math.min(...row.rgb))/255;
   const contrast=(.05+light(row.rgb))/(.05+light(paper));
   row.rank=(.35+support)*(.08+sat)*Math.sqrt(Math.max(contrast,1/contrast))*Math.pow(row.fraction,.24);
 }
 const ranked=[...exemplar.colors].sort((a,b)=>b.rank-a.rank);
 const vivid=ranked[0].rgb;
 const alt=ranked.find(b=>b.rgb.some((k,i)=>Math.abs(k-vivid[i])>83))?.rgb||ink;
 const accent=safe(vivid,paper,ink,5.5);
 const second=safe(alt,paper,ink,5.5);
 return [paper,ink,accent,second,mix(accent,second,.5)].map(hex);
}
function graphic(el) {
 const tile=document.createElement('canvas'),ratio=Math.min(1,1440/Math.max(el.naturalWidth,el.naturalHeight));
 tile.width=Math.max(1,Math.round(el.naturalWidth*ratio));
 tile.height=Math.max(1,Math.round(el.naturalHeight*ratio));
 const pen=tile.getContext('2d');pen.fillStyle=getComputedStyle(root).getPropertyValue('--paper').trim();
 pen.fillRect(0,0,tile.width,tile.height);pen.drawImage(el,0,0,tile.width,tile.height);
 const url=tile.toDataURL('image/jpeg',.89);
 tile.width=1;tile.height=1;
 return 'url("'+url+'")';
}
function styling(d,slope){
 const den=choose('density',d),thickness=choose('stroke',.7+den*.6);
 const scale=choose('title_scale',1),split=choose('split',0),hatch=choose('hatch',0);
 const chars=Array.from(studio?.querySelector('h1')?.textContent||'').length;
 set('title',(chars<=7?5.1:chars<=14?4.52:3.47)+'vw');
 if(scale!==1){
   set('title-scale',scale);
   root.setAttribute('data-art-title','');
 }
 if(split>0){
   set('split-gap',(3+14*split).toFixed(2)+'px');
   set('split-cut',(57+18*split).toFixed(2)+'%');
   set('split-line',(1+3.2*split).toFixed(2)+'px');
   set('split-bar',(55+27*split).toFixed(2)+'%');
   root.setAttribute('data-art-split','');
   const cards=Array.from(studio?.querySelectorAll('.tray .print')||[]);
   const arrange=()=>{
     const focus=Math.max(0,cards.findIndex(el=>el.classList.contains('current')));
     const n=cards.length;
     cards.forEach((el,k)=>{
       let order=(k-focus+n)%n;
       el.dataset.pane=order===0?'lead':order===1?'next':order===2?'third':'rest';
     });
     const pic=photos[focus];
     const ratio=pic?.naturalWidth/pic?.naturalHeight||1.51;
     // Match a portrait print to a tall pane and leave landscape art wide.
     const w=cap(46+18*split+(ratio-1.2)*24,37,76);
     set('split-lead',w+'%');set('split-max',(cap(w*.55/ratio,22,55)+3)+'vw');
   };
   if(cards.length){
     root.dataset.artPanes=String(Math.min(3,cards.length));
     const observer=new MutationObserver(arrange);
     for(const card of cards)observer.observe(card,{attributes:true,attributeFilter:['class']});
     arrange();
   }
 }
 if(hatch>0){
   set('hatch-step',(10-6*hatch).toFixed(2)+'px');
   set('hatch-tilt',(39+24*slope).toFixed(2)+'deg');
   set('hatch-opacity',(.11+.44*hatch).toFixed(3));
   root.setAttribute('data-art-hatch','');
 }
 const texture=choose('texture',.22+den*.29);
 const grain=plan.pattern==='grain';
 set('echo',(.07+.17*texture).toFixed(3));
 set('gutter',(6+15*(1-den)).toFixed(2)+'px');
 set('radius',choose('radius',Math.round(18*(1-den)))+'px');
 set('space',choose('letter_spacing',(.025-.027*den).toFixed(3))+'em');
 set('stroke',thickness+'px');set('relief',(.17*texture).toFixed(3));
 set('step',(grain?92:5+15*(1-den)).toFixed(2)+'px');
 set('pane',(1.24+1.04*den).toFixed(2)+'fr');
 set('band',(4+8*den).toFixed(2)+'%');
 set('anchor',choose('anchor',.5)*100+'%');
 if(plan.pattern==='dot')set('surface','radial-gradient(var(--ink) '+Math.max(.7,thickness)+'px,transparent '+Math.max(1,thickness+.5)+'px)');
 if(plan.pattern==='line')set('surface','linear-gradient('+Math.round(45+44*slope)+'deg,var(--ink) 10%,transparent 11%, transparent 89%,var(--ink) 90%)');
 if(grain){
   const noise=document.createElement('canvas');noise.width=noise.height=88;
   const ctx=noise.getContext('2d');let seed=413;
   for(let i=0;i<88*88;i++){
     seed=(seed*48271)%2147483647;
     ctx.fillStyle=seed%2?'white':'black';ctx.globalAlpha=(seed%119)/120;ctx.fillRect(i%88,Math.floor(i/88),1,1);
   }
   set('surface','url("'+noise.toDataURL()+'")');
 }
}
function install(items) {
 const unique=[];
 for(const item of items){
   if(item&&!unique.some(other=>centrality(item,other)>.992))unique.push(item);
 }
 if(!unique.length){if(!plan.refs.length)styling(.45,0);return}
 const avg=field=>unique.reduce((n,a)=>n+a[field],0)/unique.length;
 const ranked=unique.map(a=>({a,value:unique.reduce((total,b)=>total+centrality(a,b),0)}));
 const primary=ranked.sort((a,b)=>b.value-a.value)[0].a;
 styling(avg('detail'),avg('slope'));
 const colors=artColors(primary,unique);
 if(!plan.fixed) {
   ['paper','text','accent','second'].forEach((k,i)=>set(k,colors[i]));
   root.setAttribute('data-art-colors','');
   window.yearbookArtColors=colors.slice();
 }else{
   const styles=getComputedStyle(root);
   const fixed=['--paper','--ink','--red','--b'].map(k=>styles.getPropertyValue(k).trim());
   if(fixed.every(v=>/^#[\da-f]{6}$/i.test(v)))window.yearbookArtColors=[...fixed,colors[4]];
 }
 const focus=photos[Number(studio?.dataset.focus)]||primary.image;
 const ratio=cap(focus.naturalWidth/focus.naturalHeight||primary.aspect,.65,2.1);
 const w=100*choose('width',cap(.481+(ratio-1.5)*.07,.402,.532));
 set('width',w+'vw');set('height',(w/ratio)+'vw');set('h-limit',(ratio*61)+'svh');
 set('narrow-h',(77/ratio)+'vw');set('narrow-w',(37*ratio)+'svh');
 const swatches=unique.slice(0,5).map(a=>graphic(a.image));
 set('imprint',swatches[0]);
 if(studio){
   const echo=document.createElement('div');echo.className='art-overprint';
   echo.setAttribute('aria-hidden','true');studio.prepend(echo);
 }
 const pages=[...document.querySelectorAll('main>section.page:not(.cover)')];
 const joins=new Set([Math.floor(pages.length*.25),Math.floor(pages.length*.67)]);
 const inlays=[];
 pages.forEach((p,i)=>{
   const a=swatches[(i+1)%swatches.length];
   p.classList.add('art-selvedge');p.style.setProperty('--art-slice',a);
   if(!joins.has(i)||i===0||i===pages.length-1)return;
   const panel=document.createElement('div');panel.className='art-cut'+(inlays.length?' art-inset':'');
   panel.setAttribute('aria-hidden','true');
   for(let j=0;j<2;j++) {
     const strip=document.createElement('span');
     if(j)strip.className='art-detail';
     strip.style.setProperty('--art-stamp',swatches[(2*inlays.length+j)%swatches.length]);
     panel.append(strip);
   }
   p.prepend(panel);inlays.push(panel);
 });
 root.setAttribute('data-art-ready','');
 // The carousel measures its own cards, including when a font or media query changes.
 window.dispatchEvent(new Event('resize'));
 const pace=choose('motion',.36+.49*(1-avg('detail')));
 if(pace&&CSS.supports('animation-timeline','view()')){
   set('travel',(pace*9).toFixed(2)+'%');root.setAttribute('data-art-drift','');
 }
}
const load=el=>!el?Promise.resolve(null):el.complete?Promise.resolve(el):new Promise(resolve=>{
 el.addEventListener('load',()=>resolve(el),{once:true});el.addEventListener('error',()=>resolve(null),{once:true});
});
Promise.all(plan.refs.map(k=>load(photos[k]))).then(imgs=>{
 install(imgs.map(el=>{try{return sample(el)}catch{return null}}));
}).catch(()=>{
 root.removeAttribute('data-art-colors');root.removeAttribute('data-art-ready');
});
})();
