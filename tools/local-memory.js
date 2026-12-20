/* Twelve months of activity, no inferred aesthetic preferences. */
function fingerprint(y,seq){
 const high=Math.max(...seq,1);
 const petals=serial(48,k=>{
   const value=seq[Math.floor(k/4)];
   return '<i style="--i:'+k+';--h:'+(7+Math.sqrt(value/high)*24)+'%;--ink:'+(18+Math.round(value/high*82))+'%"></i>';
 });
 return section('ly-split ly-imprint','对话印记','<div class="ly-feature"><h2>十二个月的消息年轮</h2><strong>'+String(y)+'</strong><p>从正上方顺时针读，每四道纹路代表一个月</p></div><div class="ly-print" style="--seed:0deg" aria-hidden="true">'+petals+'<b></b></div>');
}
// Only user-selected artwork may change the cover. Rasterization drops filenames,
// metadata and extra chunks. Never copy the source file into a report.
async function artwork(file){
 const bad='请选一张 PNG、JPG 或 WebP 图片';
 if(file.size>16*1024*1024)throw Error('参考图请控制在 16 MiB 以内');
 const sig=new Uint8Array(await file.slice(0,12).arrayBuffer());
 const head=(i,...bytes)=>bytes.every((v,j)=>sig[i+j]===v);
 if(!(head(0,255,216,255)||head(0,137,80,78,71,13,10,26,10)||head(0,82,73,70,70)&&head(8,87,69,66,80)))throw Error(bad);
 let bitmap;
 try{
   bitmap=await createImageBitmap(file);
   const {width:w,height:h}=bitmap;
   if(!w||!h||w*h>40000000)throw Error('建议选用不超过 4000 万像素的作品');
   const canvas=document.createElement('canvas');
   const ctx=canvas.getContext('2d',{alpha:false,willReadFrequently:true});
   const paint=(width,height)=>{
     canvas.width=width;canvas.height=height;ctx.fillStyle='#171819';ctx.fillRect(0,0,width,height);
     ctx.imageSmoothingQuality='high';ctx.drawImage(bitmap,0,0,width,height);
   };
   const size=48;
   paint(size,size);
   const rgba=ctx.getImageData(0,0,size,size).data;
   let sum=0,cx=0,cy=0;
   const bins=new Map();
   for(let y=1;y<size;y++)for(let x=1;x<size;x++){
     const i=(x+y*size)*4;
     const rgb=[rgba[i],rgba[i+1],rgba[i+2]];
     const detail=rgb.reduce((a,c,k)=>a+Math.abs(c-rgba[i-4+k])+Math.abs(c-rgba[i-4*size+k]),0)+3;
     sum+=detail;cx+=detail*x;cy+=detail*y;
     const sat=(Math.max(...rgb)-Math.min(...rgb))/255;
     const code=rgb.map(c=>c>>5).join('');
     const bin=bins.get(code)||{count:0,rgb:[0,0,0],score:0};
     const mid=(Math.max(...rgb)+Math.min(...rgb))/510;
     bin.count++;bin.score+=.025+sat*sat*4*Math.max(.04,1-Math.abs(mid-.51)*1.95);
     rgb.forEach((v,k)=>bin.rgb[k]+=v);
     bins.set(code,bin);
   }
   const colors=[...bins.values()].sort((a,b)=>b.score-a.score);
   const strongest=colors.find(bin=>bin.count>=24)||colors[0];
   const hue=strongest.rgb.map(c=>c/strongest.count);
   const luma=c=>c.reduce((s,n,i)=>s+[.2126,.7152,.0722][i]*((n/255+.055)/1.055)**2.4,0);
   let ink=hue.slice();
   while(luma(ink)<.50)ink=ink.map(c=>c*.85+255*.15);
   const shade=hue.map(c=>c*.29+8);
   const css=c=>'#'+c.map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
   const scale=Math.min(1,1280/Math.max(w,h));
   paint(Math.max(1,Math.round(w*scale)),Math.max(1,Math.round(h*scale)));
   const jpeg=canvas.toDataURL('image/jpeg',.89);
   if(!/^data:image\/jpeg;base64,[A-Za-z0-9+/]+=*$/.test(jpeg))throw Error(bad);
   const center=v=>Math.round(Math.max(0,Math.min(100,50+(v/(sum*size)-.5)*150)));
   return {jpeg,ink:css(ink),shade:css(shade),x:center(cx),y:center(cy)};
 }catch(e){throw Error(e.message.includes('4000 万像素')?e.message:bad)}
 finally{bitmap?.close()}
}
function styleFor(ref){
 if(!ref)return '';
 return ':root{--ref-photo:url("'+ref.jpeg+'");--ref-ink:'+ref.ink+';--ref-shade:'+ref.shade+';--ref-x:'+ref.x+'%;--ref-y:'+ref.y+'%}';
}

// Descriptors must be requested by the author. A quoted title alone is not style evidence.
// No utterance, name, path or external asset is stored in a preference.
const artLexicon=[
  ['grid','分格构图',/分屏|分格构图|分格排版|分割画面|漫画分格|多格画面|split[ -]?screen/i],
  ['type','大字排版',/超大标题|巨大标题|大标题|巨字|大字(?:体|排版)?|大号字体|oversized (?:type|text|headlines?)/i],
  ['pencil','铅笔线',/铅笔(?:画|线|素描|笔触|线条|排线)|手绘排线|素描线|石墨笔触|pencil (?:drawing|lines?|strokes?|shading)/i],
  ['grain','颗粒肌理',/(?:纸张|胶片)?颗粒(?:感|质感|肌理)?|胶片噪点|纸张肌理|film grain/i],
  ['dots','印刷网点',/半色调|漫画网点|印刷网点|波普网点|halftone/i],
  ['space','留白',/大(?:量|面积|片)留白|多留白|留白多|negative space/i],
];
const noArtIntent=/拒绝|撤回|取消|撤销|反对|讨厌|嫌弃|太丑|去掉|删掉|不|别|无需|避免|没|禁止|为何|是否|[?？吗呢]|怎么|如何|为什|哪(?:种|些|个|部)|讲解|解读|剧情|解析|翻译|转述|改写|分析|复制这|假设|如果|例如|示例|角色扮演|源代码|代码|脚本|程序片段|\\n|\b(?:not|never|avoid|without|no|what|why|how|could|would|if|example|translate|explain|code)\b|n['’]t\b/i;
const protectedArt=/[\x60<>{}@＝=]|(?:^|\n)\s*[#>*]|https?:|www\.|[a-z]:[\\/]|(?:api|access)[_-]?key|token|sk-[a-z0-9]|密码|密钥|账号|帐号|住址|联系电话|身份证|手机|邮箱|病历|银行卡|验证码|证件|保密|隐私|个人信息|公司机密|签名|敏感|口令|机密|收件人|真实姓名|电话|地址|\d{6}|(?:^|\s)(?:function|const|return|import|class|var|let|def)\s|system:|assistant:|developer:|(?:用户|助手|对话|原文|原话|需求)[：:]/i;
const authorArt=/^(?:我(?:本人|自己|个人)?(?:一直|很|非常|比较|特别|更|最|超|真的|尤其|挺|蛮|就|也|真|好|太|十分|很是){0,3}|(?:很|非常|特别|更|最|超|真|尤其|挺|太){0,2})(?:喜欢|偏好|偏爱|钟爱|想用|想要|想做|希望用|希望做|欣赏)|^(?:请|帮我|麻烦|这次|年报|封面|排版|页面|标题|画面|效果|整体|风格|设计|我想|我的|希望|要|，|、| ){0,5}(?:采用|参考|保留|改用|用上|做成|使用|加上|用(?!户|例)|加入|改成)|^(?:i (?:really )?(?:love|like|prefer|want)|please (?:use|keep|add))\b/i;
function addArtPreferences(s,parts,m,date){
 if(m.content?.content_type&&!['text','multimodal_text'].includes(m.content.content_type))return;
 if(!parts.length||parts.length>8||parts.some(v=>typeof v!=='string'||v.length>440))return;
 const input=parts.join(' ').trim();
 if(!input||input.length>440||protectedArt.test(input))return;
 const prose=input.replace(/《[^《》\n]{1,100}》/g,'◇');
 if(noArtIntent.test(prose.replace(/特别/g,'')))return;
 const found=new Set();
 for(const sentence of prose.split(/[。\n！!；;]/u)){
   // A proper name can include words such as “分屏”. Ignore descriptors inside names.
   const line=sentence.trim();
   if(line.length>160||/[《》]/.test(line)||!authorArt.test(line))continue;
   for(const [key,,rule] of artLexicon){
     if(found.has(key)||!rule.test(line))continue;
     const rec=s.art.get(key)||{count:0,latest:0,named:0};
     rec.count++;rec.latest=Math.max(+date,rec.latest);
     if(line.includes('◇'))rec.named++;
     s.art.set(key,rec);found.add(key);
   }
 }
}
function artDirection(stats){
 const list=artLexicon.filter(([k])=>stats.has(k)).sort(([a],[b])=>{
   const x=stats.get(a),y=stats.get(b);
   return y.count-x.count||y.latest-x.latest;
 }).slice(0,4);
 return {
   classes:list.map(([k])=>'art-'+k).join(' '),
   note:list.length?(list.some(([k])=>stats.get(k).named)?'采用你描述的作品手法':'采用你明确喜欢的手法')+' · '+list.map(([,label])=>label).join('、'):'未找到明确的美术手法，保留原有设计'
 };
}
function grainStyle(){
 const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
 const ctx=canvas.getContext('2d'),buf=ctx.createImageData(128,128);
 let state=87921;
 for(let j=0;j<buf.data.length;j+=4){
   state=Math.imul(state,1664525)+1013904223>>>0;
   buf.data[j]=buf.data[j+1]=buf.data[j+2]=state&256?255:0;
   buf.data[j+3]=(state>>>24)%135;
 }
 ctx.putImageData(buf,0,0);
 return ':root{--art-grain:url("'+canvas.toDataURL('image/png')+'")}';
}
