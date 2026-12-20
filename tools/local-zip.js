/* Read only the central directory and recognized chat partitions.
   No archive paths are written to disk. Decoding is bounded per partition. */
const LIMIT=100*1024*1024;
const badZip='无法读取这个 ZIP，请检查导出文件是否完整';
function check(ok,message=badZip){if(!ok)throw Error(message)}
const crcLut=Uint32Array.from({length:256},(_,n)=>{
  for(let j=0;j<8;j++)n=(n>>>1)^((n&1)?0xedb88320:0);
  return n;
});
function checksum(bytes){
  let c=0xffffffff;
  for(let i=0;i<bytes.length;i++)c=crcLut[(c^bytes[i])&255]^(c>>>8);
  return (c^0xffffffff)>>>0;
}
async function view(file,start,size){
  check(Number.isSafeInteger(start)&&start>=0&&size>=0&&start+size<=file.size);
  return new DataView(await file.slice(start,start+size).arrayBuffer());
}
const u16=(v,i)=>v.getUint16(i,true),u32=(v,i)=>v.getUint32(i,true);
function u64(v,i){
  const val=u32(v,i)+u32(v,i+4)*4294967296;
  check(Number.isSafeInteger(val));
  return val;
}
async function unzip(f,item,dir){
  const {offset,packed,size,method,crc,name}=item;
  check(size>0&&size<=LIMIT&&packed<=LIMIT+1024*1024,'单份对话 JSON 需在 100 MiB 以内，较大的记录可改用通用包');
  const local=await view(f,offset,30);
  check(u32(local,0)===0x04034b50&&u16(local,8)===method&&!(u16(local,6)&1));
  const start=offset+30+u16(local,26)+u16(local,28);
  check(start+packed<=dir&&new TextDecoder().decode(await f.slice(offset+30,offset+30+u16(local,26)).arrayBuffer())===name);
  let bytes;
  if(method===0){
    check(packed===size);
    bytes=new Uint8Array(await f.slice(start,start+packed).arrayBuffer());
  }else{
    check(method===8,'暂不支持这种压缩方式，请选择解压后的对话 JSON');
    let codec;
    try{codec=new DecompressionStream('deflate-raw')}catch{throw Error('当前浏览器不支持直接解压，请选择解压后的对话 JSON')}
    const reader=f.slice(start,start+packed).stream().pipeThrough(codec).getReader();
    bytes=new Uint8Array(size);
    let pos=0;
    try{
      while(true){
        const {done,value}=await reader.read();if(done)break;
        check(pos+value.length<=size);
        bytes.set(value,pos);pos+=value.length;
      }
      check(pos===size);
    }catch{await reader.cancel().catch(()=>{});throw Error(badZip)}
  }
  check(checksum(bytes)===crc,'ZIP 数据校验未通过，请重新下载导出文件');
  return new TextDecoder('utf-8',{fatal:true}).decode(bytes);
}
async function members(f){
  const start=Math.max(0,f.size-65557),end=await view(f,start,f.size-start);
  let at=end.byteLength-22;
  while(at>=0&&(u32(end,at)!==0x06054b50||at+22+u16(end,at+20)!==end.byteLength))at--;
  check(at>=0&&!u16(end,at+4)&&!u16(end,at+6));
  let count=u16(end,at+10),dir=u32(end,at+16),size=u32(end,at+12);
  if(count===65535||dir===0xffffffff||size===0xffffffff){
    const loc=await view(f,start+at-20,20);check(u32(loc,0)===0x07064b50&&u32(loc,16)===1);
    const rec=await view(f,u64(loc,8),56);check(u32(rec,0)===0x06064b50&&!u32(rec,16)&&!u32(rec,20));
    count=u64(rec,32);size=u64(rec,40);dir=u64(rec,48);
  }
  check(count<=250000&&size<=64*1024*1024,'导出目录太大，请选择解压后的对话 JSON');
  check(dir+size<=start+at);
  const v=await view(f,dir,size),items=[],decoder=new TextDecoder();
  let p=0,isKit=false;
  for(let i=0;i<count;i++){
    check(p+46<=size&&u32(v,p)===0x02014b50);
    const nameLen=u16(v,p+28),extra=p+46+nameLen,limit=extra+u16(v,p+30),next=limit+u16(v,p+32);
    check(next<=size);
    const name=decoder.decode(new Uint8Array(v.buffer,p+46,nameLen));
    if(name==='Yearbook-Local.html'||name==='gpt-yearbook/generate.py')isKit=true;
    if(/^(?:[^/\\]+[/\\])*conversations(?:[-_]\d+)?\.json$/i.test(name)&&!name.startsWith('__MACOSX/')){
      check(!(u16(v,p+8)&1),'请先解密 ZIP，选取其中的 conversations.json 文件');
      const item={name,offset:u32(v,p+42),size:u32(v,p+24),packed:u32(v,p+20),crc:u32(v,p+16),method:u16(v,p+10)};
      for(let j=extra;j+4<=limit;){
        const endField=j+4+u16(v,j+2);check(endField<=limit);
        if(u16(v,j)===1){
          let k=j+4;
          for(const prop of ['size','packed','offset'])if(item[prop]===0xffffffff){
            check(k+8<=endField);item[prop]=u64(v,k);k+=8;
          }
          break;
        }
        j=endField;
      }
      items.push(item);
    }
    p=next;
  }
  check(items.length>0,isKit?'选到年报工具包了，请换成自己从 ChatGPT 导出的数据 ZIP':'ZIP 中没有找到 conversations.json 或编号分片');
  return items.map(item=>({text:()=>unzip(f,item,dir)}));
}
async function* partitions(files){
  let n=0;
  for(const file of files){
    if(/\.json$/i.test(file.name)){
      check(file.size<=LIMIT,'单份 JSON 需在 100 MiB 以内');
      yield [n++,file];
    }else if(/\.zip$/i.test(file.name)){
      const list=await members(file);
      for(const part of list)yield [n++,part];
    }else throw Error('请选择 ChatGPT 导出的 ZIP 或对话 JSON');
  }
}
