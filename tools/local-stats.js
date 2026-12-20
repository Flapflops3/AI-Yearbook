/* No text enters a statistics report except opt-in exact matches from this set.
   All other words are used only to compute the four length buckets in memory. */
const allowedPhrases=new Set(@@ALLOWLIST@@);
const topicList=Object.entries(@@TOPICS@@).map(([name,rx])=>({name,pattern:new RegExp(rx,'i')}));
const zeros=n=>Array(n).fill(0);
const pad2=n=>String(n).padStart(2,'0');
const displayDay=day=>(1+Math.floor(day/100))+' 月 '+day%100+' 日';
const section=(key,name,html)=>'<section class="page '+key+'" aria-label="'+name+'" data-label="'+name+'"><div class="inside">'+html+'</div></section>';
const sum=a=>a.reduce((x,y)=>x+y,0);
const percent=(x,y)=>(100*x/y).toFixed(1).replace(/\.0$/,'')+'%';
const serial=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
function addStat(s,id,key,m,d,quotes){
 if(!s.chats.has(id))s.chats.set(id,new Set());
 const mids=s.chats.get(id),mid=String(m.id??key);
 if(mids.has(mid))return;
 mids.add(mid);
 const month=d.getMonth(),day=month*100+d.getDate();
 s.months[month]++;s.hours[d.getHours()]++;s.week[(d.getDay()+6)%7]++;
 s.dates.set(day,(s.dates.get(day)||0)+1);
 const c=m.content;
 const parts=typeof c==='string'?[c]:Array.isArray(c?.parts)?c.parts:[c?.text];
 if($('topics').checked){
   let fragment='';
   for(const part of parts){
     if(typeof part==='string')fragment+=part.slice(0,1400-fragment.length);
     if(fragment.length>=1400)break;
   }
   for(const {name,pattern} of topicList)if(pattern.test(fragment)){
     if(!s.topics.has(name))s.topics.set(name,{name,n:0,days:new Set(),first:day,last:day});
     const topic=s.topics.get(name);
     topic.days.add(day);topic.n++;topic.first=Math.min(topic.first,day);topic.last=Math.max(topic.last,day);
   }
 }
 let chars=0;
 outer:for(const part of parts)if(typeof part==='string')for(const x of part)if(!/\s/u.test(x)&&++chars>200)break outer;
 if(chars)s.sizes[(chars>10)+(chars>50)+(chars>200)]++;
 if(quotes&&chars>0&&chars<=4){
    const v=parts.filter(x=>typeof x==='string').join('\n').trim();
    if(!allowedPhrases.has(v))return;
    if(!s.phrases.has(v))s.phrases.set(v,{n:0,days:new Set(),chats:new Set()});
    const q=s.phrases.get(v);
    q.n++;q.days.add(day);q.chats.add(id);
 }
}
async function analyzeLocal(){
 if(!chosen.length)throw Error('请选择一份对话记录');
 const years=new Map(),quotes=$('quotes').checked;
 let skipped=0,unsupported=0;
 for await(const [j,file] of partitions(chosen)){
   note.textContent='正在统计第 '+(j+1)+' 份对话记录';
   const json=await file.text();
   let raw;
   try{raw=JSON.parse(json.replace(/^\uFEFF/,''))}catch{throw Error('无法解析对话 JSON，请确认文件是否完整')}
   const rows=Array.isArray(raw)?raw:(Array.isArray(raw?.conversations)?raw.conversations:[raw]);
   for(const [ci,c] of rows.entries()){
     if(!c||(!c.mapping&&!Array.isArray(c.messages))){unsupported++;continue}
     const id=String(c.conversation_id??c.id??('local-'+j+'/'+ci)),list=current(c);
     if(!list.length){unsupported++;continue}
     for(const [key,m] of list){
       if(!m||(m.author?.role??m.role)!=='user'||m.metadata?.is_visually_hidden_from_conversation||m.content?.content_type==='user_editable_context')continue;
       const stamp=m.create_time??m.timestamp??m.created_at;
       if(!['string','number'].includes(typeof stamp)||String(stamp).trim()===''){skipped++;continue}
       const n=Number(stamp);
       const date=Number.isFinite(n)?new Date(n*(Math.abs(n)<1e11?1000:1)):new Date(/T[\d:.]+$/i.test(stamp)?stamp+'Z':stamp);
       const y=date.getFullYear();
       if(!Number.isFinite(+date)||y>9999||y<1000){skipped++;continue}
       if(!years.has(y))years.set(y,{months:zeros(12),hours:zeros(24),week:zeros(7),sizes:zeros(4),chats:new Map(),dates:new Map(),phrases:new Map(),topics:new Map()});
       addStat(years.get(y),id,key,m,date,quotes);
     }
   }
 }
 const options=[...years.keys()].sort((a,b)=>b-a);
 if(!options.length)throw Error('文件中没有带有效日期的用户消息，请检查导出记录');
 const y=manualYear?+year.value:options[0];
 year.value=String(y);draw();
 $('choice').innerHTML=options.length>1||!years.has(y)?options.slice(0,20).map(n=>'<button type="button" data-year="'+n+'" aria-pressed="'+(y===n)+'">'+n+'</button>').join(''):'';
 if(!years.has(y))throw Error('没有找到这个年份的消息，请从可用年份中选择');
 const extra=(skipped?' · 跳过 '+skipped+' 条无效时间':'')+(unsupported?' · 跳过 '+unsupported+' 段不完整记录':'');
 return statsEdition(years.get(y),y,extra);
}
function phrasePanel(rows){
 const cards=rows.map(([word,q],i)=>'<div class="lastline '+(word.length<=3?'brief':'longer')+'" id="word-'+i+'" '+(i?'hidden':'')+'><div class="echo-label">你常发的一句话</div><h2><span>'+esc(word)+'</span><em>×</em><b>'+fmt(q.n)+'</b></h2><p>'+q.days.size+' 天，'+fmt(q.chats.size)+' 段对话</p></div>').join('');
 const tabs=rows.map(([word],i)=>'<button type="button" data-phrase="'+i+'" aria-controls="word-'+i+'" aria-pressed="'+(!i)+'">'+esc(word)+'</button>').join('');
 return section('catchphrase','口头禅','<div class="quote-deck" aria-live="polite">'+cards+'</div>'+(rows.length>1?'<div class="quote-switch" role="group" aria-label="常发的原句">'+tabs+'</div>':''));
}
function dateGrid(y,s){
 const peak=Math.max(...s.dates.values());let streak=0,current=0;
 const months=serial(12,m=>{
   const lead=(new Date(y,m,1).getDay()+6)%7;
   const cells=serial(new Date(y,m+1,0).getDate(),i=>{
     const num=s.dates.get(m*100+i+1)||0;
     current=num?current+1:0;streak=Math.max(streak,current);
     return '<i class="l'+Math.ceil(4*Math.sqrt(num/peak))+'" title="'+(m+1)+' 月 '+(i+1)+' 日 · '+fmt(num)+' 条"'+(i?'':' style="grid-column-start:'+(lead+1)+'"')+'></i>';
   });
   return '<div class="cal"><b>'+pad2(m+1)+' 月</b><div>'+cells+'</div></div>';
 });
 return section('calendar loc-cal','活跃日历','<div><p class="ly-caption">有消息的日子</p><h2>最长连续 '+streak+' 天</h2></div><div class="months">'+months+'</div><p class="small">周一至周日　·　单日最高 '+fmt(peak)+' 条</p>');
}
function feature(title,num,sub){
 return '<div class="ly-feature"><h2>'+title+'</h2><strong>'+num+'</strong><p>'+sub+'</p></div>';
}
function dial(hours){
 const max=Math.max(...hours),i=hours.indexOf(max),leaders=hours.filter(v=>v===max).length;
 const tags=serial(24,k=>'<i style="--angle:'+k*15+'deg;--val:'+(hours[k]/max).toFixed(4)+'" title="'+pad2(k)+':00 · '+fmt(hours[k])+' 条"></i>');
 return section('ly-split','时段',feature('一天中，你在这时聊得最多',pad2(i)+':00','到 '+pad2((i+1)%24)+':00 为止，共 '+fmt(max)+' 条消息'+(leaders>1?' · '+leaders+' 个时段并列':''))+
  '<div class="ly-clock" aria-label="每小时消息分布" role="img">'+tags+'<span>'+fmt(max)+' 条</span><b>00</b><b>06</b><b>12</b><b>18</b></div>');
}
function bars(names,counts){
 return '<div class="ly-hist">'+counts.map((n,i)=>'<div><span>'+names[i]+'</span><i><em style="--fraction:'+(n/Math.max(...counts)).toFixed(6)+';--lag:'+i+'"></em></i><b>'+fmt(n)+'</b></div>').join('')+'</div>';
}
function monthly(s,extra){
 const counts=s.months,mx=Math.max(...counts),total=sum(counts);
 const sticks=counts.map((v,i)=>'<button class="col" data-month="'+(i+1)+'" data-n="'+fmt(v)+'" aria-label="'+(i+1)+' 月 '+fmt(v)+' 条消息" aria-pressed="'+(i===counts.indexOf(mx))+'"><span class="stick" style="height:'+100*v/mx+'%"><b>'+fmt(v)+'</b></span><span class="mon">'+(i+1)+'</span></button>').join('');
 return section('counts','对话','<div class="headline"><h2>你发来了 '+fmt(total)+' 条消息</h2></div><div class="chart"><div class="legend"><b id="picked">'+(counts.indexOf(mx)+1)+' 月 · '+fmt(mx)+' 条</b><span>每月用户消息</span></div><div class="bars">'+sticks+'</div></div><p class="small">按设备本地时间统计'+extra+'</p>');
}
function depth(s,turns){
 const multi=[...s.chats.values()].filter(messages=>messages.size>=2).length;
 const info=fmt(s.chats.size)+' 段对话中，你在 '+fmt(multi)+' 段里发过不止一条消息';
 return section('ly-split','对话深度',feature('有多少次聊了下去',percent(multi,s.chats.size),info)+
  '<div class="ly-depth" style="--dial:'+360*multi/s.chats.size+'deg"><div><b>'+fmt(turns)+'</b>单段最多消息数</div></div>');
}
function writing(s){
 const bins=s.sizes,n=sum(bins),peak=Math.max(...bins);
 if(!n){
   const days=Array.from('一二三四五六日',d=>'周'+d),max=Math.max(...s.week);
   return section('ly-split','一周节奏',feature('一周里聊得最多的一天',days[s.week.indexOf(max)],'共 '+fmt(max)+' 条消息'+(s.week.filter(x=>x===max).length>1?'，有多天并列':''))+bars(days,s.week));
 }
 const names=['1–10','11–50','51–200','201+'];
 return section('ly-split','文字长度',feature('你的消息有多长',percent(peak,n),fmt(n)+' 条文字消息中，有 '+fmt(peak)+' 条'+['不超过 10 个字符','在 11 至 50 个字符之间','在 51 至 200 个字符之间','超过 200 个字符'][bins.indexOf(peak)])+bars(names,bins));
}
function compareEnds(s){
 const active=s.months.map((v,i)=>v>0?i:-1).filter(i=>i>=0);
 if(active.length===1){
   const names=Array.from('一二三四五六日',d=>'周'+d);
   if(sum(s.sizes)>0)return section('ly-split','一周节奏',feature('消息分布在一周里的',s.week.filter(Boolean).length+' 天','按星期汇总，共 '+fmt(sum(s.months))+' 条消息')+bars(names,s.week));
   const top=Math.max(...s.dates.values());
   return section('ly-split','月内分布',feature('有消息的日子',s.dates.size+' 天', (active[0]+1)+' 月，单日最多 '+fmt(top)+' 条')+bars(['1–10 日','11–20 日','21 日起'],[0,1,2].map(k=>[...s.dates].filter(([d])=>Math.min(2,Math.floor((d%100-1)/10))===k).reduce((a,[d,n])=>a+n,0))));
 }
 const months=[active[0],active.at(-1)],values=months.map(m=>s.months[m]);
 const [first,last]=values,diff=last-first;
 const byMonth=months.map(m=>'<div class="ly-month"><h3>'+pad2(m+1)+' 月</h3><b>'+fmt(s.months[m])+' 条</b><div>'+serial(31,i=>{const v=s.dates.get(m*100+i+1)||0;return '<i style="--fill:'+(v?Math.max(.24,Math.sqrt(v/Math.max(...s.dates.values()))):0)+'"></i>'})+'</div></div>').join('');
 return section('ly-split ly-change','前后变化',feature('首尾两个有记录的月份',diff===0?'一样多':(diff>0?'多':'少')+fmt(Math.abs(diff))+' 条','只算所给记录中两个自然月的消息总量')+'<div class="ly-months">'+byMonth+'</div>');
}
function statsEdition(s,y,extra){
 const ordered=[...s.dates].sort(([a],[b])=>a-b);
 const [topDay,topCount]=[...ordered].sort((a,b)=>b[1]-a[1])[0];
 const date=displayDay(topDay),total=sum(s.months);
 let turns=0;
 for(const mids of s.chats.values())turns=Math.max(turns,mids.size);
 const words=[...s.phrases].filter(([p,r])=>r.n>=2).sort((a,b)=>b[1].n-a[1].n).slice(0,4);
 const pages=words.length?[phrasePanel(words),depth(s,turns),monthly(s,extra),dial(s.hours),dateGrid(y,s),compareEnds(s)]:[depth(s,turns),monthly(s,extra),dial(s.hours),writing(s),dateGrid(y,s),compareEnds(s)];
 const items=[[fmt(s.chats.size)+' 段对话','你在 '+displayDay(ordered[0][0])+' 发来了这份记录中的第一条消息','对话'],[fmt(s.dates.size)+' 天','最近一次发来消息是 '+displayDay(ordered.at(-1)[0])+'，有记录的月份共 '+s.months.filter(Boolean).length+' 个','活跃'],[date,'这天你发了 '+fmt(topCount)+' 条消息，达到所给记录的单日最高值','高峰']];
 const subjects=[...s.topics.values()].sort((a,b)=>b.n-a.n||a.first-b.first);
 if(subjects.length){
   const winner=subjects[0];
   const fresh=subjects.filter(t=>t.name!==winner.name&&t.first>winner.first).sort((a,b)=>b.first-a.first)[0];
   items[2]=[winner.name,fmt(winner.n)+' 条消息提到了这一主题，分布在 '+winner.days.size+' 天','常聊的话题'];
   if(fresh)items[1]=[fresh.name,'在所给记录里，'+displayDay(fresh.first)+' 第一次出现了和「'+fresh.name+'」相关的表达','新话题'];
   extra+=' · 话题按关键词匹配';
   pages[words.length?2:1]=monthly(s,extra);
 }
 const summary={
   year:y,messages:total,conversations:s.chats.size,active_days:s.dates.size,
   longest_conversation_messages:turns,
   conversations_with_followup:[...s.chats.values()].filter(group=>group.size>1).length,
   peak_daily_messages:topCount
 };
 // Never serialize the input or the statistics state. Very small sets omit time bins.
 if(s.dates.size>=10){
   summary.messages_by_month_jan_to_dec=[...s.months];
   summary.messages_by_weekday_mon_to_sun=[...s.week];
   summary.messages_by_6h_from_midnight=Array.from({length:4},(_,j)=>sum(s.hours.slice(j*6,j*6+6)));
   summary.text_characters_1_10_11_50_51_200_over_200=[...s.sizes];
 }
 return {items,summary,pulse:s.months.map(n=>Math.round(n/Math.max(...s.months)*1000)),stats:[total,s.chats.size,s.dates.size],chart:pages.join(''),poster:fingerprint(y,s.months),intro:'从 '+displayDay(ordered[0][0])+' 开始的 '+fmt(total)+' 条消息'};
}
