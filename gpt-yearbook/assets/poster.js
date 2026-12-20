/* Offline artwork and privacy-safe export. */

(()=>{
'use strict';
const $=s=>document.querySelector(s),root=document.documentElement;
const poster=$('#poster'),share=$('#share');
if(!poster||!share)return;
const year=Number($('.year')?.getAttribute('aria-label'));
if(!(year>=1000&&year<=9999))return;
const read=s=>String(s||'').split(',').map(n=>Number.isSafeInteger(+n)&&+n>0?+n:0);
const [messages=0,talks=0,days=0,tokens=0,works=0,skills=0,stories=0]=read(root.dataset.stats);
const months=read(root.dataset.pulse).slice(0,12);
const kind=({code:'code',play:'play',paper:'paper',album:'album'})[root.dataset.kind]||'album';
const tau=Math.PI*2,cos=Math.cos,sin=Math.sin;
const assets=$$('.tray .print img'),memo=$$('.stories .card');
function $$(s){return Array.from(document.querySelectorAll(s))}
const focus=Math.max(0,+$('.studio')?.dataset.focus||0);
const mark=assets[focus]||assets[0];
const privateTitle=$('.quote-deck #word-0 h2 span')?.textContent||$('.studio h1')?.textContent||'我的这一年';
const count=$('.quote-deck #word-0 h2 b')?.textContent||'';
const group=(n,open)=>!open||n<10?n.toLocaleString('en-US'):n>=1e8?(Math.floor(n/1e7)/10)+' 亿+':n>=1e4?Math.floor(n/10000)+' 万+':n>=1e3?Math.floor(n/1000)+' 千+':n>=100?Math.floor(n/100)*100+'+':Math.floor(n/10)*10+'+';
function facts(open){
  const rows=[[tokens,'Token'],[messages,'条消息'],[talks,'段对话'],[days,'个活跃日'],[works||assets.length,'件作品'],[skills,'项技能']];
  return rows.filter(p=>p[0]>0&&(!open||p[0]>=10||p[1]==='件作品')).map(([v,k])=>[group(v,open),k]);
}
function colors(){
 if(root.dataset.theme==='tide')return ['#eeeee6','#12264b','#2647e8','#816bff','#089394'];
 if(root.dataset.theme==='pulse')return ['#fa583a','#1a0c23','#fffccb','#2e165a','#ffa3dd'];
 if(kind==='code')return ['#080f19','#e1ffff','#63f4d6','#4b76fb','#baadff'];
 if(kind==='play')return ['#0f1013','#fff8f5','#e2ff54','#ac8eff','#ff6ba5'];
 return ['#0e1014','#faf9f0','#e1ff50','#99afff','#729688'];
}
function draw(open){
 const canvas=document.createElement('canvas');canvas.width=1500;canvas.height=2000;
 const c=canvas.getContext('2d',{alpha:false});c.scale(1.25,1.25);
 const [paper,ink,hi,lo,mid]=(!open&&window.yearbookArtColors)||colors();
 const series=months.map(v=>Math.max(0,Math.min(10,Math.round(v/100))));
 const rows=facts(open);
 const base=series.reduce((a,v,i)=>a+(1+i)*v,0)+year+rows.length*7+kind.length;
 const seed=open?base:Array.from(privateTitle+memo.map(el=>el.textContent).join('')).reduce((v,ch)=>(v*31+ch.codePointAt(0))%9973,base);
 const head='Butter,Round,sans-serif',sans='Round,sans-serif',latin='Grotesk,Round,sans-serif';
 function text(str,x,y,size,font=latin,color=ink,align='left',weight=500,max=1040,tracking=0){
   c.fillStyle=color;c.textAlign=align;c.textBaseline='alphabetic';c.font=weight+' '+size+'px '+font;
   c.letterSpacing=tracking+'px';c.fillText(str,x,y,max);c.letterSpacing='0px';
 }
 function line(x,y,u,v,a=.38,w=1,color=ink){
   c.save();c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.globalAlpha=a;c.strokeStyle=color;c.lineWidth=w;c.stroke();c.restore();
 }
 function star(x,y,r,color,blades=16){
   c.save();c.translate(x,y);c.fillStyle=color;
   for(let i=0;i<blades;i++){c.rotate(tau/blades);c.fillRect(-r*.084,r*.32,r*.168,r*.68)}
   c.restore();
 }
 c.fillStyle=paper;c.fillRect(0,0,1200,1600);
 const halo=c.createRadialGradient(595,735,5,595,735,574);halo.addColorStop(0,lo+'42');halo.addColorStop(1,lo+'00');
 c.fillStyle=halo;c.fillRect(0,0,1200,1600);
 text('YEARBOOK',66,87,39,latin,ink,'left',800,390,-1.8);
 text(open?'年度记忆':'个人年鉴',1133,87,32,sans,ink,'right');
 line(68,120,1132,120,.47);
 text(String(year).slice(0,2),48,386,321,latin,ink,'left',800,433,-25);
 text(String(year).slice(-2),1124,386,321,latin,ink,'right',800,433,-25);
 star(600,267,109,hi,kind==='paper'?25:16);
 // A woven, closed family of orbits. The twelve monthly intensities bend the surface.
 const stroke=c.createLinearGradient(-515,-350,500,350);
 stroke.addColorStop(0,mid);stroke.addColorStop(.28,hi);stroke.addColorStop(.58,lo);stroke.addColorStop(.84,mid);stroke.addColorStop(1,hi);
 c.save();c.translate(600,799);c.rotate(-.24);
 const bends=kind==='paper'?3:kind==='code'?6:kind==='play'?5:4;
 const offset=seed%19/11;
 function profile(t){
   const u=(t/tau*12+120)%12,i=u|0,f=u-i;
   const value=i=>series[i%12]||0;
   return (value(i)*(1-f)+value(i+1)*f)/10;
 }
 const full=kind==='code'?116:167,steps=kind==='code'?72:320;
 const wave=Array.from({length:steps+1},(_,j)=>{
   const t=j*tau/steps;
   return {t,amp:profile(t),x:cos(t),y:sin(t)};
 });
 for(let n=0;n<full;n++){
   const r=n/(full-1),a=tau*r;
   c.beginPath();
   for(const {t,amp,x,y} of wave){
     const wave=bends*t+offset+a*1.28;
     const radius=210+238*r+53*cos(wave)+31*sin(t*2-a*1.9)+46*amp;
     const tx=1.11*radius*x+36*sin(a+t*2),ty=radius*y*.776+45*cos(wave+a)+12*sin(a-t);
     c.lineTo(tx,ty);
   }
   c.closePath();c.lineWidth=kind==='paper'?1.7:2.15;
   c.strokeStyle=n%19===0?hi:stroke;c.globalAlpha=.45+.46*Math.pow(sin(a*2.1+.2),2);c.stroke();
 }
 c.restore();
 c.fillStyle=paper;c.beginPath();c.arc(600,798,139,0,tau);c.fill();
 if(!open&&mark?.naturalWidth){
   c.save();c.beginPath();c.arc(600,798,122,0,tau);c.clip();
   const s=Math.min(mark.naturalWidth,mark.naturalHeight);
   c.drawImage(mark,(mark.naturalWidth-s)*.5,(mark.naturalHeight-s)*.5,s,s,478,676,244,244);
   c.restore();
 }else{
   star(600,798,98,hi,12);
   c.fillStyle=lo;c.beginPath();c.arc(600,798,19,0,tau);c.fill();
 }
 for(let i=0;i<12;i++){
   const amp=series[i]||0;
   line(81+94*i,1247,81+94*i,1241-amp*3,.98,4,amp?hi:lo);
 }
 const heading=open?'我和 AI 的这一年':privateTitle;
 text(heading,67,1393,heading.length<=5?142:117,head,ink,'left',400,count&&!open?695:1050,-1.5);
 if(count&&!open)text('× '+count,1124,1390,100,latin,hi,'right',700,333,-4);
 line(68,1432,1132,1432,.45);
 if(!rows.length)text('一年，一张独有的图案',68,1530,44,head);
 rows.slice(0,3).forEach(([v,k],i)=>{
   const x=68+Math.min(510,1066/Math.min(3,rows.length))*i;
   text(v,x,1510,54,latin,i===0?hi:ink,'left',700,316,-2);
   text(k,x,1557,27,sans);
 });
 return canvas;
}
const native=window.chrome?.webview;
function tell(s){
 const n=$('#toast');if(!n)return;n.textContent=s;n.hidden=false;setTimeout(()=>{if(n.textContent===s)n.hidden=true},3800)
}
native?.addEventListener('message',e=>{
 if(e.data==='asset-saved')tell('已保存到本机');
 if(e.data==='asset-error')tell('保存失败，请重新选择位置');
});
function save(blob,name){
 if(native){
   const r=new FileReader();
   r.onload=()=>native.postMessage((name.endsWith('.png')?'poster-png:':'share-html:')+r.result.split(',')[1]);
   r.onerror=()=>tell('文件生成失败');r.readAsDataURL(blob);return;
 }
 const a=document.createElement('a'),url=URL.createObjectURL(blob);
 a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),25000);
}
const dialog=document.createElement('dialog');dialog.id='artview';dialog.setAttribute('aria-label','年度海报');
dialog.innerHTML='<div><button type="button">保存海报</button><button type="button">关闭</button></div>';
document.body.appendChild(dialog);
dialog.lastChild.lastChild.onclick=()=>dialog.close();
dialog.lastChild.firstChild.onclick=()=>dialog.querySelector('canvas').toBlob(blob=>{if(blob)save(blob,'Yearbook-Poster-'+year+'.png')});
dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
dialog.addEventListener('keydown',e=>e.stopPropagation());
poster.onclick=async()=>{
 await document.fonts.ready;
 if(mark&&!mark.complete)await mark.decode().catch(()=>{});
 dialog.querySelector('canvas')?.remove();
 const c=draw(false);
 dialog.prepend(c);dialog.showModal();
 if(!matchMedia('(prefers-reduced-motion:reduce)').matches&&!root.classList.contains('still'))c.animate([{transform:'translateY(40px) rotate(-5deg) scale(.9)',opacity:.08},{transform:'none',opacity:1}],{duration:620,easing:'cubic-bezier(.17,.89,.21,1)'});
};

function publicFaces(){
 // Select bundled, licensed faces for a fixed public alphabet. Ignore custom fonts.
 const css=$('style')?.textContent||'';
 const glyphs=Array.from('YEARBOOK0123456789我和的年度印记月相对活跃度分享版仅展示概略统计千亿万条消息段对话个日件作品项技能Token').map(v=>v.codePointAt(0));
 const pick=spec=>spec.split(',').some(segment=>{
   const [lo,hi]=segment.substring(2).split('-').map(v=>parseInt(v,16));
   return glyphs.some(x=>x>=lo&&x<=(hi||lo));
 });
 const license=css.startsWith('/*')?css.slice(0,css.indexOf('*/')+2):'';
 const faces=[];
 for(const m of css.matchAll(/@font-face\{font-family:'(?:Butter|Round|Grotesk)';font-style:normal;font-weight:[0-9 ]+;font-display:swap;src:url\(data:font\/woff2;base64,[a-zA-Z0-9+/=]+\) format\('woff2'\);unicode-range:([A-Fa-f0-9U+, -]+);\}/g)){
   if(pick(m[1]))faces.push(m[0]);
 }
 return license+faces.join('');
}
share.onclick=async()=>{
 if(share.disabled)return;
 share.disabled=true;
 try{
   await document.fonts.ready;
   // Rebuild from numeric bands and constant copy. Never clone or scrub the source report.
   const image=draw(true).toDataURL('image/png');
   const safe=facts(true);
   const [paper,ink,hi]=colors();
   const rows=safe.map(([v,k])=>'<div><b>'+v+'</b> '+k+'</div>').join('');
   const series=months.map(v=>Math.min(10,Math.round(v/100)));
   const bars=series.some(Boolean)?'<figure>'+series.map((v,i)=>'<i style="height:'+(v*10)+'%"><small>'+(i+1)+'</small></i>').join('')+'</figure><p>每月相对活跃度</p>':'';
   const track=$('#yearbook-score')?.textContent||'';
   const player=/^[a-zA-Z0-9+/]+=*$/.test(track)&&track.length<3000000?'<audio aria-label="年报配乐" controls loop preload="none" src="data:audio/ogg;base64,'+track+'"></audio>':'';
   const html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; media-src data:; font-src data:; base-uri \'none\'; form-action \'none\'"><title>'+year+' · 我和 AI 的这一年</title><style>'+publicFaces()+
   '*{box-sizing:border-box}body{margin:0;background:'+paper+';color:'+ink+';font:16px/1.6 Grotesk,Round,sans-serif}main{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);max-width:1420px;margin:auto;align-items:center;gap:6vw;padding:3vh 4vw;min-height:100svh}img{width:100%;max-height:92svh;object-fit:contain}section{padding:3vh 0}h1{font:400 clamp(38px,4vw,68px) Butter,Round,sans-serif;letter-spacing:-.01em;line-height:1.12}b{font-size:clamp(24px,3vw,43px);letter-spacing:-.05em;color:'+hi+';margin-right:10px}div{border-top:1px solid currentColor;padding:.4em 0}audio{max-width:100%;margin-top:18px;height:38px}figure{height:12vh;margin:32px 0 30px;display:flex;gap:2.5%;align-items:flex-end}i{position:relative;background:'+hi+';border-radius:3px;flex:1;min-height:2px;transform-origin:bottom}small{font:12px Grotesk,sans-serif;position:absolute;top:calc(100% + 7px);width:100%;text-align:center}p{font-size:14px;opacity:.8}@media(max-width:760px){main{display:block;padding:10px 6vw}section{padding-inline:4vw}}@media(prefers-reduced-motion:no-preference){img{animation:unfold 1s cubic-bezier(.2,.9,.4,1)}i,div{animation:unfold 1.4s cubic-bezier(.2,.9,.4,1)}}@keyframes unfold{from{opacity:0;transform:translateY(38px) scale(.94)}to{opacity:1;transform:none}}</style>'+
   '<main><img alt="年度艺术海报" src="'+image+'"><section>YEARBOOK　/　'+year+'<h1>我的年度印记</h1>'+rows+bars+'<p>分享版 · 仅展示概略统计</p>'+player+'</section></main></html>';
   save(new Blob([html],{type:'text/html;charset=utf-8'}),'Yearbook-Share-'+year+'.html');
   if(!native)tell('脱敏版已生成，仅含概略统计和年度图案');
 }catch{tell('未能生成脱敏版，请重试')}
 finally{share.disabled=false}
};
})();
