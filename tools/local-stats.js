/* No text enters a statistics report except opt-in exact matches from this set.
   All other words are used only to compute the four length buckets in memory. */
const allowedPhrases=new Set(@@ALLOWLIST@@);
const longestPhrase=Math.max(...Array.from(allowedPhrases,v=>Array.from(v.replace(/\s/gu,'')).length));
const topicList=Object.entries(@@TOPICS@@).map(([name,rx])=>({name,pattern:new RegExp(rx,'i')}));
const zeros=n=>Array(n).fill(0);
const pad2=n=>String(n).padStart(2,'0');
function displayDay(day){
 const m=Math.floor(day/100),d=day%100;
 return say((m+1)+' 月 '+d+' 日',monthName(m)+' '+d,(m+1)+'月'+d+'日');
}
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
 if(quotes&&chars>0&&chars<=longestPhrase){
    const v=parts.filter(x=>typeof x==='string').join('\n').trim();
    if(!allowedPhrases.has(v))return;
    if(!s.phrases.has(v))s.phrases.set(v,{n:0,days:new Set(),chats:new Set()});
    const q=s.phrases.get(v);
    q.n++;q.days.add(day);q.chats.add(id);
 }
}
async function analyzeLocal(){
 if(!chosen.length)throw Error(t('chooseError'));
 const years=new Map(),quotes=$('quotes').checked;
 let skipped=0,unsupported=0;
 for await(const [j,file] of partitions(chosen)){
   note.textContent=say('正在统计第 '+(j+1)+' 份对话记录','Analyzing conversation file '+(j+1),(j+1)+' 件目の会話ファイルを集計中');
   const json=await file.text();
   let raw;
   try{raw=JSON.parse(json.replace(/^\uFEFF/,''))}catch{throw Error(t('jsonError'))}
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
 if(!options.length)throw Error(t('datesError'));
 const y=manualYear?+year.value:options[0];
 year.value=String(y);draw();
 $('choice').innerHTML=options.length>1||!years.has(y)?options.slice(0,20).map(n=>'<button type="button" data-year="'+n+'" aria-pressed="'+(y===n)+'">'+n+'</button>').join(''):'';
 if(!years.has(y))throw Error(t('emptyYear'));
 const extra=(skipped?' · '+say('跳过 '+skipped+' 条无效时间','Skipped '+unit(skipped,'invalid timestamp'),'日時が無効な '+skipped+' 件を除外'):'')+
             (unsupported?' · '+say('跳过 '+unsupported+' 段不完整记录','Skipped '+unit(unsupported,'incomplete record'),'不完全な記録 '+unsupported+' 件を除外'):'');
 return statsEdition(years.get(y),y,extra);
}
function phrasePanel(rows){
 const cards=rows.map(([word,q],i)=>{
  const info=say(q.days.size+' 天，'+fmt(q.chats.size)+' 段对话',dayCount(q.days.size)+' · '+unit(q.chats.size,'chat'),q.days.size+' 日間 · '+fmt(q.chats.size)+' 件の会話');
  const size=word.length<=3?'brief':word.length>=9?'longer extended':'longer';
  return '<div class="lastline '+size+'" id="word-'+i+'" '+(i?'hidden':'')+'><div class="echo-label">'+say('你常发的一句话','Words you kept coming back to','何度も送ったひとこと')+'</div><h2><span>'+esc(word)+'</span><em>×</em><b>'+fmt(q.n)+'</b></h2><p>'+info+'</p></div>';
 }).join('');
 const tabs=rows.map(([word],i)=>'<button type="button" data-phrase="'+i+'" aria-controls="word-'+i+'" aria-pressed="'+(!i)+'">'+esc(word)+'</button>').join('');
 return section('catchphrase',say('口头禅','Favorite phrases','よく使う言葉'),'<div class="quote-deck" aria-live="polite">'+cards+'</div>'+(rows.length>1?'<div class="quote-switch" role="group" aria-label="'+say('常发的原句','Repeated phrases','よく送ったフレーズ')+'">'+tabs+'</div>':''));
}
function dateGrid(y,s){
 const peak=Math.max(...s.dates.values());let streak=0,current=0;
 const months=serial(12,m=>{
   const lead=(new Date(y,m,1).getDay()+6)%7;
   const cells=serial(new Date(y,m+1,0).getDate(),i=>{
     const num=s.dates.get(m*100+i+1)||0;
     current=num?current+1:0;streak=Math.max(streak,current);
     return '<i class="l'+Math.ceil(4*Math.sqrt(num/peak))+'" title="'+displayDay(m*100+i+1)+' · '+messages(num)+'"'+(i?'':' style="grid-column-start:'+(lead+1)+'"')+'></i>';
   });
   return '<div class="cal"><b>'+monthName(m)+'</b><div>'+cells+'</div></div>';
 });
 const best=say('最长连续 '+streak+' 天','Longest streak · '+dayCount(streak),'最長 '+streak+' 日連続');
 const peakText=say('周一至周日　·　单日最高 '+fmt(peak)+' 条','Mon to Sun · Daily high of '+messages(peak),'月曜から日曜 · 1 日の最多件数は '+fmt(peak)+' 件');
 return section('calendar loc-cal',say('活跃日历','Activity calendar','活動カレンダー'),'<div><p class="ly-caption">'+say('有消息的日子','Days you sent a message','メッセージを送った日')+'</p><h2>'+best+'</h2></div><div class="months">'+months+'</div><p class="small">'+peakText+'</p>');
}
function feature(title,num,sub){
 return '<div class="ly-feature"><h2>'+title+'</h2><strong>'+num+'</strong><p>'+sub+'</p></div>';
}
function dial(hours){
 const max=Math.max(...hours),i=hours.indexOf(max),leaders=hours.filter(v=>v===max).length;
 const tags=serial(24,k=>'<i style="--angle:'+k*15+'deg;--val:'+(hours[k]/max).toFixed(4)+'" title="'+pad2(k)+':00 · '+messages(hours[k])+'"></i>');
 const until=pad2((i+1)%24)+':00';
 const tie=leaders>1?' · '+say(leaders+' 个时段并列',leaders+' hours tied',leaders+' つの時間帯が同数'):'';
 const info=say('到 '+until+' 为止，共 '+messages(max),messages(max)+' in the hour ending at '+until,until+' までの 1 時間に '+fmt(max)+' 件')+tie;
 return section('ly-split',say('时段','Time of day','時間帯'),feature(say('一天中，你在这时聊得最多','Your busiest hour','一番よく話した時間帯'),pad2(i)+':00',info)+
  '<div class="ly-clock" aria-label="'+say('每小时消息分布','Messages by hour','時間帯別のメッセージ数')+'" role="img">'+tags+'<span>'+say(fmt(max)+' 条',fmt(max),fmt(max)+' 件')+'</span><b>00</b><b>06</b><b>12</b><b>18</b></div>');
}
function bars(names,counts){
 return '<div class="ly-hist">'+counts.map((n,i)=>'<div><span>'+names[i]+'</span><i><em style="--fraction:'+(n/Math.max(...counts)).toFixed(6)+';--lag:'+i+'"></em></i><b>'+fmt(n)+'</b></div>').join('')+'</div>';
}
function monthly(s,extra){
 const counts=s.months,mx=Math.max(...counts),total=sum(counts);
 const heading=say('你发来了 '+messages(total),'You sent '+messages(total),'送ったメッセージは '+fmt(total)+' 件');
 const title=say('每月用户消息','Messages by month','月別の送信数');
 const selected=monthName(counts.indexOf(mx))+' · '+say(fmt(mx)+' 条',messages(mx),fmt(mx)+'件');
 const caption=say('按设备本地时间统计','Based on your device’s local time','端末の現地時刻で集計');
 const sticks=counts.map((v,i)=>'<button class="col" data-month="'+(i+1)+'" data-n="'+fmt(v)+'" aria-label="'+monthName(i)+' · '+messages(v)+'" aria-pressed="'+(i===counts.indexOf(mx))+'"><span class="stick" style="height:'+100*v/mx+'%"><b>'+fmt(v)+'</b></span><span class="mon">'+(i+1)+'</span></button>').join('');
 return section('counts',say('对话','Messages','メッセージ'),'<div class="headline"><h2>'+heading+'</h2></div><div class="chart"><div class="legend"><b id="picked" aria-live="polite">'+selected+'</b><span>'+title+'</span></div><div class="bars">'+sticks+'</div></div><p class="small">'+caption+extra+'</p>');
}
function depth(s,turns){
 const multi=[...s.chats.values()].filter(group=>group.size>=2).length,n=s.chats.size;
 const info=say(fmt(n)+' 段对话中，你在 '+fmt(multi)+' 段里发过不止一条消息',
    n===1?'You sent '+messages(turns)+' in your only chat':'You sent more than one message in '+fmt(multi)+' of your '+unit(n,'chat'),
    n===1?'1 件の会話で '+fmt(turns)+' 件のメッセージを送りました':fmt(n)+' 件の会話のうち、'+fmt(multi)+' 件で 2 回以上メッセージを送りました');
 return section('ly-split',say('对话深度','Follow-ups','会話の続き'),feature(say('有多少次聊了下去','How often you kept the conversation going','会話が続いた割合'),percent(multi,n),info)+
  '<div class="ly-depth" style="--dial:'+360*multi/n+'deg"><div><b>'+fmt(turns)+'</b>'+say('单段最多消息数','Most messages in one chat','1 件の会話での最多送信数')+'</div></div>');
}
function writing(s){
 const bins=s.sizes,n=sum(bins),peak=Math.max(...bins);
 if(!n){
   const max=Math.max(...s.week);
   const tie=s.week.filter(x=>x===max).length>1?say('，有多天并列',' · Tied with other days',' · 同数の曜日あり'):'';
   return section('ly-split',say('一周节奏','Weekly rhythm','1 週間のリズム'),
     feature(say('一周里聊得最多的一天','Your busiest day of the week','一番よく話した曜日'),days()[s.week.indexOf(max)],messages(max)+tie)+bars(days(),s.week));
 }
 const names=['1–10','11–50','51–200','201+'],i=bins.indexOf(peak);
 const info=say(
   fmt(n)+' 条文字消息中，有 '+fmt(peak)+' 条'+['不超过 10 个字符','在 11 至 50 个字符之间','在 51 至 200 个字符之间','超过 200 个字符'][i],
   (n===1?'Your only text message':fmt(peak)+' of your '+unit(n,'text message'))+' contained '+['up to 10','11 to 50','51 to 200','more than 200'][i]+' characters',
   'テキストを含む '+fmt(n)+' 件のうち '+fmt(peak)+' 件が '+['10 文字以内','11〜50 文字','51〜200 文字','201 文字以上'][i]+'でした');
 return section('ly-split',say('文字长度','Message length','文字数'),feature(say('你的消息有多长','Your most common message length','最も多かったメッセージの長さ'),percent(peak,n),info)+bars(names,bins));
}
function compareEnds(s){
 const active=s.months.map((v,i)=>v>0?i:-1).filter(i=>i>=0);
 if(active.length===1){
   if(sum(s.sizes)>0){
     const total=sum(s.months),n=s.week.filter(Boolean).length;
     const info=say('按星期汇总，共 '+messages(total),messages(total)+' grouped by day of the week',fmt(total)+' 件のメッセージを曜日別に集計');
     return section('ly-split',say('一周节奏','Weekly rhythm','1 週間のリズム'),
       feature(say('消息分布在一周里的','Days of the week you sent messages','メッセージを送った曜日'),say(dayCount(n),n+' of 7',n+' / 7'),info)+bars(days(),s.week));
   }
   const top=Math.max(...s.dates.values()),month=monthName(active[0]);
   const names=say(['1–10 日','11–20 日','21 日起'],['1–10','11–20','21+'],['1〜10 日','11〜20 日','21 日以降']);
   const info=say(month+'，单日最多 '+fmt(top)+' 条',month+' · Daily high of '+messages(top),month+' の 1 日の最多件数は '+fmt(top)+' 件');
   return section('ly-split',say('月内分布','Within the month','月内の分布'),
     feature(say('有消息的日子','Days you sent a message','メッセージを送った日'),dayCount(s.dates.size),info)+
     bars(names,[0,1,2].map(k=>[...s.dates].filter(([d])=>Math.min(2,Math.floor((d%100-1)/10))===k).reduce((a,[d,n])=>a+n,0))));
 }
 const months=[active[0],active.at(-1)],values=months.map(m=>s.months[m]);
 const [first,last]=values,diff=last-first,n=fmt(Math.abs(diff));
 const byMonth=months.map(m=>'<div class="ly-month"><h3>'+monthName(m)+'</h3><b>'+say(fmt(s.months[m])+' 条',messages(s.months[m]),fmt(s.months[m])+' 件')+'</b><div>'+serial(31,i=>{const v=s.dates.get(m*100+i+1)||0;return '<i style="--fill:'+(v?Math.max(.24,Math.sqrt(v/Math.max(...s.dates.values()))):0)+'"></i>'})+'</div></div>').join('');
 const change=diff===0?say('一样多','No change','同じ件数'):say((diff>0?'多':'少')+n+' 条',n+(diff>0?' more':' fewer'),n+' 件'+(diff>0?'増':'減'));
 const title=say('首尾两个有记录的月份','Your first and last active months','最初と最後に記録がある月');
 const detail=say('只算所给记录中两个自然月的消息总量','Comparing the message totals for these two months in your export','取り込んだ記録から、この 2 か月の送信数を比較しました');
 return section('ly-split ly-change',say('前后变化','Change over time','送信数の変化'),feature(title,change,detail)+'<div class="ly-months">'+byMonth+'</div>');
}
function statsEdition(s,y,extra){
 const ordered=[...s.dates].sort(([a],[b])=>a-b);
 const [topDay,topCount]=[...ordered].sort((a,b)=>b[1]-a[1])[0];
 const date=displayDay(topDay),total=sum(s.months);
 let turns=0;
 for(const mids of s.chats.values())turns=Math.max(turns,mids.size);
 const words=[...s.phrases].filter(([p,r])=>r.n>=2).sort((a,b)=>b[1].n-a[1].n).slice(0,4);
 const pages=words.length?[phrasePanel(words),depth(s,turns),monthly(s,extra),dial(s.hours),dateGrid(y,s),compareEnds(s)]:[depth(s,turns),monthly(s,extra),dial(s.hours),writing(s),dateGrid(y,s),compareEnds(s)];
 const firstDay=displayDay(ordered[0][0]),lastDay=displayDay(ordered.at(-1)[0]),months=s.months.filter(Boolean).length;
 const items=[
   [say(fmt(s.chats.size)+' 段对话',unit(s.chats.size,'chat'),fmt(s.chats.size)+' 件の会話'),
    say('你在 '+firstDay+' 发来了这份记录中的第一条消息','The first message you sent in these records was on '+firstDay,'この記録で最初にメッセージを送ったのは '+firstDay+' でした'),
    say('对话','Chats','会話')],
   [dayCount(s.dates.size),
    say('最近一次发来消息是 '+lastDay+'，有记录的月份共 '+months+' 个','You sent messages in '+unit(months,'month')+'. Your last one was on '+lastDay,months+' か月にわたって記録があり、最後に送ったのは '+lastDay+' でした'),
    say('活跃','Activity','活動日')],
   [date,say('这天你发了 '+messages(topCount)+'，达到所给记录的单日最高值','You sent '+messages(topCount)+' that day, your highest daily total in these records','この日の送信数は '+fmt(topCount)+' 件で、記録の中で最も多い日でした'),
    say('高峰','Peak day','最多送信日')]
 ];
 const subjects=[...s.topics.values()].sort((a,b)=>b.n-a.n||a.first-b.first);
 if(subjects.length){
   const winner=subjects[0];
   const fresh=subjects.filter(t=>t.name!==winner.name&&t.first>winner.first).sort((a,b)=>b.first-a.first)[0];
   const topicInfo=say(messages(winner.n)+'提到了这一主题，分布在 '+winner.days.size+' 天',
    'You mentioned this topic in '+messages(winner.n)+' across '+dayCount(winner.days.size),
    winner.days.size+' 日間で '+fmt(winner.n)+' 件のメッセージにこのテーマが登場しました');
   items[2]=[topicName(winner.name),topicInfo,say('常聊的话题','Top topic','よく話したテーマ')];
   if(fresh){
     const name=topicName(fresh.name),when=displayDay(fresh.first);
     items[1]=[name,say('在所给记录里，'+when+' 第一次出现了和「'+name+'」相关的表达',
       'The first mention of this topic in your records was on '+when,
       'この記録で「'+name+'」に関する言葉が初めて出てきたのは '+when+' でした'),say('新话题','New topic','新しいテーマ')];
   }
   extra+=' · '+say('话题按关键词匹配','Topics matched by keyword','キーワードからテーマを集計');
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
 const intro=say('从 '+firstDay+' 开始的 '+messages(total),messages(total)+' since '+firstDay,firstDay+' から始まった '+messages(total));
 return {items,summary,pulse:s.months.map(n=>Math.round(n/Math.max(...s.months)*1000)),stats:[total,s.chats.size,s.dates.size],chart:pages.join(''),poster:fingerprint(y,s.months),intro};
}
