"""Compose additional offline spreads from already selected, displayable content."""
from datetime import date
from html import escape
import re
from language import tr, count as quantity, track_name
from studio_i18n import month_day, weekdays as week_names, month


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
    label=tr('这一年的第一条记录', 'First record of the year', '今年最初の記録')
    yield _spread(label,month_day(first),week_names(True)[first.weekday()],_mark(first.isoformat()))
    if first!=last:
        span=(last-first).days+1
        yield _spread(tr('首尾两天', 'First to last', '最初の日から最後の日まで'),tr(f'跨度 {span:,} 天', f'{span:,} days', f'{span:,} 日間'),tr(f'{first.month} 月 {first.day} 日至 {last.month} 月 {last.day} 日，含首尾两天', f'{month_day(first)} to {month_day(last)}, inclusive', f'{month_day(first)}から{month_day(last)}まで（両日を含む）'),_ring(d['monthly']))
    hours=web['hours']
    if 'supp-week' not in known:
        weekdays=web['weekdays']
        count=sum(bool(n) for n in weekdays)
        if count>1:
            weekend=sum(weekdays[-2:])
            yield _spread(tr('工作日与周末', 'Weekdays and weekends', '平日と週末'),f'{weekend/sum(weekdays):.1%}',tr(f'周六和周日共收到 {weekend:,} 条消息', f'Weekend messages · {weekend:,}', f'土日に送ったメッセージは {weekend:,} 件'),_ring(weekdays))
    if 'supp-length' not in known:
        bins=web['lengths']
        if sum(bins):
            title=[tr('不超过 10 字', 'Up to 10 characters', '10文字以内'),tr('11 至 50 字', '11–50 characters', '11～50文字'),tr('51 至 200 字', '51–200 characters', '51～200文字'),tr('超过 200 字', 'Over 200 characters', '201文字以上')][bins.index(max(bins))]
            yield _spread(tr('消息长度', 'Message length', 'メッセージの長さ'),title,tr(f"此范围内有 {max(bins):,} 条文字消息",f"{quantity(max(bins), 'message')} in this range",f"この範囲のメッセージは {max(bins):,} 件"),_mark(title,2))
    if 'supp-hour' not in known:
        hits=[h for h,n in enumerate(hours) if n]
        if hits:
            yield _spread(tr('时钟上的位置', 'Around the clock', '時間帯'),f'{hits[0]:02d}:00' if len(hits)==1 else tr(f'{len(hits)} 个时段', f'{len(hits)} active hours', f'{len(hits)} つの時間帯'),tr('按每小时统计消息分布', 'Messages by hour', '時間帯別のメッセージ数'),_ring(hours))
    if 'supp-reply' not in known and d['conversations']>1:
        yield _spread(tr('每次都从新问题开始', 'A fresh start', '毎回、新しい会話から'),tr('一段一句', 'One message per chat', '1回の会話に1件'),tr('在所选年份里，每段对话只记录到一条用户消息', 'Each chat contains a single message from you this year', 'この年の記録では、どの会話でもあなたの発言は1回でした'),_mark(str(d['conversations']),2))
    if first==last:
        ordinal=first.timetuple().tm_yday
        limit=date(year:=first.year,12,31).timetuple().tm_yday
        marks=''.join('<i'+(' class="px-lit"' if k==ordinal else '')+'></i>' for k in range(1,limit+1))
        yield _spread(tr('这一天在年历上', 'On the calendar', 'カレンダーの中の一日'),tr(f'第 {ordinal} 天', f'Day {ordinal}', f'{ordinal} 日目'),tr(f'{year} 年的 {limit} 天里，这份记录只覆盖了这一天', f'Only this day has records out of {limit} days in {year}', f'{year}年の {limit} 日のうち記録があるのはこの日だけ'),f'<div class="px-days" aria-hidden="true">{marks}</div>')
    if sum(hours)>=2:
        yield _spread(tr('对话印记', 'Your chat pattern', '会話の模様'),str(d['year']),tr('从正上方顺时针读，每道纹路对应一小时的消息量', 'Read clockwise from the top. Each stroke marks one hour of messages', '上から時計回りに、線の長さで1時間ごとのメッセージ数を表示'),_ring(hours))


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
        tag=s.get('tag') or tr('年度片段', 'Moments', '今年の思い出')
        if room>=2*len(stories):
            add(_spread(tr('片段 ', 'Moment ', '思い出 ')+code,s['title'],s.get('date') or str(year),_mark(s['title']+s['body'],i)))
        if len(extras)<room:
            add((tr('手记 ', 'Note ', 'メモ ')+code,'px-passage',f'<b aria-hidden="true">{code}</b><div><h2>{_safe(tag)}</h2><p>{_safe(s["body"])}</p></div>'))
    for page in _records(d,{p[1] for p in result}):
        add(page)
    for i,img in enumerate(images):
        if len(extras)>=room:break
        title=img['title']
        if room-len(extras)>=2*(len(images)-i):
            add(_spread(tr('作品 ', 'Work ', '作品 ')+f'{i+1:02}',title,'',_mark(title,i)))
        picture=f'<img loading="lazy" alt="{_safe(title)}" src="{img["poster"]}">'
        add(_spread(tr('作品选读', 'Selected work', '選んだ作品'),title,'',picture,'px-focus'))
    if enough:
        names=[s['title'] for s in stories+images]
        signature=[(sum(ord(c)*(i+1) for i,c in enumerate(name))+j*17)%53+12
                   for name in names for j in range(6)]
        add(_spread(tr('年度印记', 'Your mark', '一年のしるし'),str(year),tr('用你选中的标题排成这一年的纹样', 'A pattern made from the titles you chose', '選んだタイトルから生まれた模様'),_ring(signature)))
        if len(images)>=3 and len(extras)<room:
            names=''.join('<p>'+_safe(img['title'])+'</p>' for img in images[:6])
            add((tr('作品目录', 'Index', '作品目録'),'px-passage',f'<b aria-hidden="true">{len(images):02}</b><div><h2>{tr("这一年选出的作品","This year’s selection","今年選んだ作品")}</h2>{names}</div>'))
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
        yield _spread(tr('写下这些片段', 'In your words', '言葉で残した記録'),tr(f'{total:,} 个字符', f'{total:,} characters', f'{total:,} 文字'),tr(f'这 {len(lines)} 段正文，略去空白后计数', f'Passages · {len(lines)} / Spaces excluded', f'本文 {len(lines)} 件から空白を除いて集計'),
                      _mark("".join(lines),2))
    if images:
        pic=images[0]
        colors=[c for c in pic.get('colors',[]) if re.fullmatch(r'#[0-9a-f]{6}',c)]
        if colors:
            swatches=''.join(f'<i style="background:{c}"><b>{c.upper()}</b></i>' for c in colors)
            yield _spread(tr('作品取色', 'Colors', '作品の色'),pic['title'],tr('按取样面积排列', 'Ordered by area', '面積の大きい順'),f'<div class="px-swatches">{swatches}</div>')
        if pic.get('pixels'):
            w,h=pic['pixels']
            yield _spread(tr('放大看', 'A closer look', '拡大して見る'),f'{w} × {h}',tr('年报中的图片尺寸', 'Image size in this yearbook', '年鑑に収録した画像のサイズ'),
                f'<details class="px-zoom"><summary aria-label="{tr("切换局部和全图","Toggle zoom","拡大と全体表示を切り替え")}"><img alt="{_safe(pic["title"])}" src="{pic["poster"]}"></summary></details>')
    score=d.get('edition_track',track_name('continue'))
    yield _spread(tr('这一年的配乐', 'Soundtrack', '今年の音楽'),score,tr('原创配乐', 'Original music', 'オリジナル曲'),f'<div class="px-vinyl" aria-hidden="true"><b>{year}</b></div>')
    if d.get('daily') and d.get('web'):
        day=date.fromisoformat(min(key for key,n in d['daily'].items() if n))
        yield _spread(tr('第一条记录所在的月份', 'First active month', '最初の記録がある月'),month(day.month),tr(f'第 {(day.month-1)//3+1} 季度', f'Quarter {(day.month-1)//3+1}', f'第{(day.month-1)//3+1}四半期'),
                      _ring([int(i==day.month) for i in range(1,13)]))
    title=titles[0] if titles else str(year)
    letters=''.join(f'<b style="--j:{i}">{_safe(c)}</b>' for i,c in enumerate(title[:8]))
    yield _spread(tr('活字试印', 'Type proof', '活字の試し刷り'),title,'',f'<details class="px-stamp"><summary aria-label="{tr("切换凸版和反白印刷","Invert the print","白黒を反転")}">{letters}</summary></details>')
    yield _spread(tr('寄给下一年', 'To next year', '来年の自分へ'),str(int(year)+1),'',
                  f'<details class="px-envelope"><summary><span class="px-read">{tr("拆开信封","Open letter","手紙を開く")}</span><span class="px-shut">{tr("收起信件","Close letter","手紙をしまう")}</span></summary><p>{tr("明年再翻到这一页，你希望哪件事已经有了下文","When you revisit this page next year, which story do you hope to continue","来年このページを開くとき、どの話の続きが生まれていてほしいですか")}</p></details>')
