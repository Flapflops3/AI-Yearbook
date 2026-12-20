/* Twelve months of activity, no inferred aesthetic preferences. */
function fingerprint(y,seq){
 const high=Math.max(...seq,1);
 const petals=serial(48,k=>{
   const value=seq[Math.floor(k/4)];
   return '<i style="--i:'+k+';--h:'+(7+Math.sqrt(value/high)*24)+'%;--ink:'+(18+Math.round(value/high*82))+'%"></i>';
 });
 return section('ly-split ly-imprint',say('对话印记','Chat pattern','会話の軌跡'),
   feature(say('十二个月的消息年轮','A year of messages in one circle','12 か月のメッセージを描いた輪'),String(y),
     say('从正上方顺时针读，每四道纹路代表一个月','Start at the top and read clockwise. Each group of four lines represents one month','真上から時計回りに、4 本の線で 1 か月を表します'))+
   '<div class="ly-print" style="--seed:0deg" aria-hidden="true">'+petals+'<b></b></div>');
}
// Only user-selected artwork may change the cover. Rasterization drops filenames,
// metadata and extra chunks. Never copy the source file into a report.
async function artwork(file){
 const bad=t('imageError');
 if(file.size>16*1024*1024)throw Error(t('imageSize'));
 const sig=new Uint8Array(await file.slice(0,12).arrayBuffer());
 const head=(i,...bytes)=>bytes.every((v,j)=>sig[i+j]===v);
 if(!(head(0,255,216,255)||head(0,137,80,78,71,13,10,26,10)||head(0,82,73,70,70)&&head(8,87,69,66,80)))throw Error(bad);
 let bitmap;
 try{
   bitmap=await createImageBitmap(file);
   const {width:w,height:h}=bitmap;
   if(!w||!h||w*h>40000000)throw Error(t('imagePixels'));
   const canvas=document.createElement('canvas');
   const ctx=canvas.getContext('2d',{alpha:false});
   const paint=(width,height)=>{
     canvas.width=width;canvas.height=height;ctx.fillStyle='#171819';ctx.fillRect(0,0,width,height);
     ctx.imageSmoothingQuality='high';ctx.drawImage(bitmap,0,0,width,height);
   };
   const scale=Math.min(1,1920/Math.max(w,h));
   paint(Math.max(1,Math.round(w*scale)),Math.max(1,Math.round(h*scale)));
   const jpeg=canvas.toDataURL('image/jpeg',.89);
   if(!/^data:image\/jpeg;base64,[A-Za-z0-9+/]+=*$/.test(jpeg))throw Error(bad);
   return {jpeg};
 }catch(e){throw Error(e.message===t('imagePixels')?e.message:bad)}
 finally{bitmap?.close()}
}
function photoFor(ref){
 return ref?':root{--cover-image:url("'+ref.jpeg+'")}':'';
}
