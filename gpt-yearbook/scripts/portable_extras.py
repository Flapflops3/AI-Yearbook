"""Compose additional offline spreads from already selected, displayable content."""
from datetime import date
from html import escape
import re


def _safe(s):
    return escape(" ".join(str(s or "").split()).rstrip("。；，！？.!?;:："))


def _mark(seed,style=0):
    n=sum((i+1)*ord(c) for i,c in enumerate(seed))
    tiles=''.join(f'<i style="--i:{i}"></i>' for i in range(13))
    return f'<div class="px-mark form-{style%3}" style="--px-rot:{8+n%11}deg;--px-base:{n%75}deg" aria-hidden="true">{tiles}</div>'


def _spread(label,title,subtitle,graphic,cls="px-art"):
    return label,cls,(f'<div class="px-copy"><small>{_safe(label)}</small>'
                      f'<h2>{_safe(title)}</h2><p>{_safe(subtitle)}</p></div>{graphic}')


def _ring(values):
    data=[max(0,int(n)) for n in values]
    peak=max(data+[1])
    rays=''.join(f'<i style="--a:{360*k/len(data):.4f}deg;--v:{v/peak:.5f}"></i>' for k,v in enumerate(data))
    return f'<div class="px-dial" aria-hidden="true">{rays}</div>'


def _records(d,known):
    web=d.get('web') or {}
    days=sorted(date.fromisoformat(k) for k,n in (d.get('daily') or {}).items() if n)
    if not days or not web:
        return
    first,last=days[0],days[-1]
    weekday='一二三四五六日'
    label='这一年的第一条记录'
    yield _spread(label,f'{first.month} 月 {first.day} 日',f'星期{weekday[first.weekday()]}',_mark(first.isoformat()))
    if first!=last:
        span=(last-first).days+1
        yield _spread('首尾两天',f'跨度 {span:,} 天',f'{first.month} 月 {first.day} 日至 {last.month} 月 {last.day} 日，含首尾两天',_ring(d['monthly']))
    hours=web['hours']
    if 'supp-week' not in known:
        weekdays=web['weekdays']
        count=sum(bool(n) for n in weekdays)
        if count>1:
            weekend=sum(weekdays[-2:])
            yield _spread('工作日与周末',f'{weekend/sum(weekdays):.1%}',f'周六和周日共收到 {weekend:,} 条消息',_ring(weekdays))
    if 'supp-length' not in known:
        bins=web['lengths']
        if sum(bins):
            title=['不超过 10 字','11 至 50 字','51 至 200 字','超过 200 字'][bins.index(max(bins))]
            yield _spread('消息长度',title,f'所给记录中的 {sum(bins):,} 条文字消息都在这个范围',_mark(title,2))
    if 'supp-hour' not in known:
        hits=[h for h,n in enumerate(hours) if n]
        if hits:
            yield _spread('时钟上的位置',f'{hits[0]:02d}:00' if len(hits)==1 else f'{len(hits)} 个时段','按每小时统计消息分布',_ring(hours))
    if 'supp-reply' not in known and d['conversations']>1:
        yield _spread('每次都从新问题开始','一段一句','在所选年份里，每段对话只记录到一条用户消息',_mark(str(d['conversations']),2))
    if first==last:
        ordinal=first.timetuple().tm_yday
        limit=date(year:=first.year,12,31).timetuple().tm_yday
        marks=''.join('<i'+(' class="px-lit"' if k==ordinal else '')+'></i>' for k in range(1,limit+1))
        yield _spread('这一天在年历上',f'第 {ordinal} 天',f'{year} 年的 {limit} 天里，这份记录只覆盖了这一天',f'<div class="px-days" aria-hidden="true">{marks}</div>')
    if sum(hours)>=2:
        yield _spread('对话印记',str(d['year']),'从正上方顺时针读，每道纹路对应一小时的消息量',_ring(hours))


def fill(parts,d,year,source):
    """Called only by the portable entry point after the standard sections are sorted."""
    result=list(parts)
    room=10-len(result)
    if room<=0:
        return result
    extras=[]
    def add(page):
        if len(extras)<room:
            extras.append(page)
    stories=[s for s in d.get('stories',[]) if s.get('body') and s.get('title')]
    images=[i for i in d.get('portable_gallery',[]) if i.get('title') and
            re.fullmatch(r'data:image/(?:jpeg|png|webp);base64,[A-Za-z0-9+/]+=*',i.get('poster',''))]
    # Alternate title art and complete passages only when there is room for a sequence.
    enough=bool(stories or images)
    for i,s in enumerate(stories):
        code=f'{i+1:02}'
        tag=s.get('tag') or '年度片段'
        if room>=2*len(stories):
            add(_spread('片段 '+code,s['title'],s.get('date') or str(year),_mark(s['title']+s['body'],i)))
        if len(extras)<room:
            add(('手记 '+code,'px-passage',f'<b aria-hidden="true">{code}</b><div><h2>{_safe(tag)}</h2><p>{_safe(s["body"])}</p></div>'))
    for page in _records(d,{p[1] for p in result}):
        add(page)
    for i,img in enumerate(images):
        if len(extras)>=room:break
        title=img['title']
        if room-len(extras)>=2*(len(images)-i):
            add(_spread('作品 '+f'{i+1:02}',title,'',_mark(title,i)))
        picture=f'<img loading="lazy" alt="{_safe(title)}" src="{img["poster"]}">'
        add(_spread('作品选读',title,'',picture,'px-focus'))
    if enough:
        names=[s['title'] for s in stories+images]
        signature=[(sum(ord(c)*(i+1) for i,c in enumerate(name))+j*17)%53+12
                   for name in names for j in range(6)]
        add(_spread('年度印记',str(year),'用你选中的标题排成这一年的纹样',_ring(signature)))
        if len(images)>=3 and len(extras)<room:
            names=''.join('<p>'+_safe(img['title'])+'</p>' for img in images[:6])
            add(('作品目录','px-passage',f'<b aria-hidden="true">{len(images):02}</b><div><h2>这一年选出的作品</h2>{names}</div>'))
    if len(extras)<room:
        for item in _interludes(d,stories,images,year):
            add(item)
            if len(extras)>=room:
                break
    marker=next((i for i,p in enumerate(result) if p[1] in ('archive','closepage')),len(result))
    result[marker:marker]=extras
    return result


def _interludes(d,stories,images,year):
    """Small inputs get artwork, not estimates of private activity."""
    titles=[s['title'] for s in stories+images]
    if stories:
        lines=[re.sub(r'\s+', '',s['body']) for s in stories]
        total=sum(map(len,lines))
        yield _spread('写下这些片段',f'{total:,} 个字符',f'这 {len(lines)} 段正文，略去空白后计数',
                      _mark("".join(lines),2))
    if images:
        pic=images[0]
        colors=[c for c in pic.get('colors',[]) if re.fullmatch(r'#[0-9a-f]{6}',c)]
        if colors:
            swatches=''.join(f'<i style="background:{c}"><b>{c.upper()}</b></i>' for c in colors)
            yield _spread('作品取色',pic['title'],'按取样面积排列',f'<div class="px-swatches">{swatches}</div>')
        if pic.get('pixels'):
            w,h=pic['pixels']
            yield _spread('放大看',f'{w} × {h}','年报中的图片尺寸',
                f'<details class="px-zoom"><summary aria-label="切换局部和全图"><img alt="{_safe(pic["title"])}" src="{pic["poster"]}"></summary></details>')
    score=d.get('edition_track','继续')
    yield _spread('这一年的配乐',score,'原创配乐',f'<div class="px-vinyl" aria-hidden="true"><b>{year}</b></div>')
    if d.get('daily') and d.get('web'):
        day=date.fromisoformat(min(key for key,n in d['daily'].items() if n))
        yield _spread('第一条记录所在的月份',f'{day.month} 月',f'第 {(day.month-1)//3+1} 季度',
                      _ring([int(i==day.month) for i in range(1,13)]))
    title=titles[0] if titles else str(year)
    letters=''.join(f'<b style="--j:{i}">{_safe(c)}</b>' for i,c in enumerate(title[:8]))
    yield _spread('活字试印',title,'',f'<details class="px-stamp"><summary aria-label="切换凸版和反白印刷">{letters}</summary></details>')
    yield _spread('寄给下一年',str(int(year)+1),'',
                  '<details class="px-envelope"><summary><span class="px-read">拆开信封</span><span class="px-shut">收起信件</span></summary><p>明年再翻到这一页，你希望哪件事已经有了下文</p></details>')
