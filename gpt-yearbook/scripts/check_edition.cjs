/** Local optional acceptance check. node scripts/check_edition.cjs baseline.html edition.html [browser.exe] */
const {chromium}=require("playwright"),assert=require('node:assert/strict'),{pathToFileURL}=require("node:url"),path=require("node:path");
(async()=>{
 const [baseline,edition,exe]=process.argv.slice(2);
 if(!baseline||!edition)throw Error("需要提供同一批数据的基准版和个人风格版");
 const browser=await chromium.launch({headless:true,...(exe?{executablePath:exe}:{})});
 try {
 for (const width of [360,1360]){
  const p=await browser.newPage({offline:true,reducedMotion:'reduce',viewport:{width,height:width===360?780:850}});
  const errors=[];p.on("pageerror",e=>errors.push(e.name));p.on('request',r=>{if(/^https?:/i.test(r.url()))errors.push('external')});
  const facts=async (file)=>{
   await p.goto(pathToFileURL(path.resolve(file)).href);await p.evaluate(()=>document.fonts.ready);
   if(await p.locator('html[data-artwork]').count())await p.waitForSelector('html[data-art-ready]',{state:'attached',timeout:5000});
   const v=await p.evaluate(()=>{const doc=document.documentElement;
    const selectors=['#poster','#share','#savefilm','#music','#remix'];
    const pages=[...document.querySelectorAll('section.page')];
    return {labels:pages.map(x=>x.dataset.label),stats:doc.dataset.stats,amount:document.querySelector('.counter')?.dataset.amount,
     works:document.querySelectorAll('.specimen').length,
     assets:[...document.querySelectorAll('.tray .print')].map(x=>x.dataset.name),
     controls:selectors.map(q=>{let el=document.querySelector(q);return !!el && !el.disabled}),
     overflow:doc.scrollWidth>innerWidth+1,missing:pages.some(el=>!el.textContent.trim())}
   });
   assert.equal(v.labels.length,10);assert(!v.overflow&&!v.missing&&v.controls.every(Boolean));
   await p.locator('#remix').click({timeout:5000});await p.waitForSelector('html[data-remix]',{state:'attached'});
   await p.locator('#restorelook').click({timeout:5000});await p.waitForSelector('html[data-remix]',{state:'detached'});
   return v
  };
  const a=await facts(baseline),b=await facts(edition);assert(a.labels.join('|')===b.labels.join('|')&&JSON.stringify(a)===JSON.stringify(b),'请检查个人版是否改变了内容或关键交互');
  assert.deepEqual(errors,[]);await p.close();console.log(width,'px · 十页、数字、作品、按钮、换效果和离线加载通过')
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,180));process.exit(1)})
