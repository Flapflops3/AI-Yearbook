"""Layout for reviewed media, generated type posters, and Codex usage summaries."""
from datetime import date, timedelta
import re


def number(n):
    if type(n) is not int or not 0 <= n <= 9007199254740991:
        raise ValueError("Token 数值应是非负安全整数")
    return n


def check_usage(u, d):
    if (u['year'], u['offset']) != (d['year'], d.get('offset')):
        raise ValueError("用量统计与年报的年份和时区不一致")
    if not number(u['total']):
        raise ValueError("没有已核实的 Token，请省略 --tokens")
    for r in [u, *u['projects']]:
        seen={k:number(r[k]) for k in ('input','output','cached','reasoning') if r.get(k) is not None}
        if (('input' in seen and 'output' in seen and seen['input']+seen['output']!=number(r['total']))
            or any(seen[k]>seen[t] for k,t in [('cached','input'),('reasoning','output')] if k in seen and t in seen)
            or len(r['monthly']) != 12 or sum(map(number,r['monthly'])) != number(r['total'])):
            raise ValueError("请核实输入、输出、缓存、推理和月度 Token")
    for key in ('total','input','cached','output','reasoning'):
        values=[p.get(key) for p in u['projects']]
        if u.get(key) is not None and (None in values or sum(values)!=u[key]):
            raise ValueError("项目合计与总用量不一致")
    if any(sum(p['monthly'][i] for p in u['projects']) != m for i,m in enumerate(u['monthly'])):
        raise ValueError("月度项目用量未对齐")


def amount(n):
    return f'{n:,}' if n is not None else "未知"


def compact(n):
    return f'{n/1e8:.2f} 亿' if n >= 100000000 else f'{n/1e4:.2f} 万' if n >= 10000 else f'{n:,}'


def ledgers(u, txt, d):
    check_usage(u, d)
    total=u['total']
    projects=sorted(u['projects'],key=lambda p:-p['total'])
    coverage=u.get('coverage',{})
    indexed=bool(coverage.get('indexed'))
    registered=[p for p in projects if p.get("origin")=="project"]
    folders=[p for p in projects if p.get("origin")!="project"]
    missing=coverage.get("no_usage_projects",[]) if indexed else []
    if indexed:
        projects=registered+folders
    first,last=date.fromisoformat(u['first']),date.fromisoformat(u['last'])
    if first.year!=d["year"] or last.year!=d["year"] or last<first:
        raise ValueError("请检查用量日期")
    daily=(last-first).days<124 and 'daily' in u
    days=[first+timedelta(days=i) for i in range((last-first).days+1)] if daily else []
    labels=[v.strftime('%m.%d') for v in days] if daily else [f'{i+1:02}' for i in range(12)]
    def series(v):
        values=[number(v['daily'].get(dt.isoformat(),0)) for dt in days] if daily else v['monthly']
        if sum(values)!=v['total']:
            raise ValueError("日期范围与用量不符")
        return values
    main=series(u)
    columns=list(zip(*map(series,projects)))
    if len(columns)!=len(main) or any(sum(c)!=m for c,m in zip(columns,main)):
        raise ValueError("项目用量日期未对齐")
    rows=[]
    for i,r in enumerate([dict(u,name="全部用量"), *projects]):
        name=txt(r['name'], 200)
        if re.search(r'^(?:https?[-:]|[a-zA-Z]:[\\/]|[/\\]|[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-)', name,re.I):
            name=f"项目 {i:02}"
        if i==1:
            leader=name
        n=r['total']
        ratio=100*n/total
        kind="all" if not i else "project" if not indexed or r.get('origin')=="project" else "folder"
        slot=i if kind!="folder" else i-len(registered)
        seat=f'{slot:02}' if i else 'Σ'
        pr=f'{ratio:.2f}%' if ratio>=.01 or not n else '&lt;0.01%'
        rows.append(f'''<button class="project" data-kind="{kind}" aria-pressed="{str(not i).lower()}" data-months="{','.join(map(str,series(r)))}"
          data-input="{amount(r.get('input'))}" data-cache="{amount(r.get('cached'))}" data-output="{amount(r.get('output'))}" data-think="{amount(r.get('reasoning'))}">
          <small>{seat}</small><span>{name}</span><b>{n:,}</b><em>{pr}</em>
          <i style="--share:{ratio:.6f}%"></i></button>''')
    top=projects[0]
    tie=sum(p['total']==top['total'] for p in (registered or projects))
    lead=f'{leader}{f" 等 {tie} 个项目并列第一，每项" if tie>1 else ""}用了 <b>{compact(top["total"])}</b>，占{"" if tie==1 else "比各为"} {100*top["total"]/total:.2f}%'
    if len(projects)==1:
        lead=f'全部用量来自 {leader}'
    note="按工作目录分组"
    title=f'<span>用量分组　{len(projects)}</span>'
    if indexed:
        if registered:
            lead=f'<b>{leader}</b> 用量最高，{compact(top["total"])}，占 {100*top["total"]/total:.2f}%' if tie==1 else lead
        else:
            lead="现有记录仅能归到工作目录"
        note="" if d.get("reviewed") else f'已关联项目 {number(coverage["project_total"])/total:.2%}'
        for k in missing:
            name=txt(k,200)
            if re.match(r'^(?:https?[-:]|[a-zA-Z]:|[/\\])',name,re.I):
                name="未命名项目"
            rows.append(f'<div class="unlinked" data-kind="project"><small>·</small><span>{name}</span><em>无项目 ID</em></div>')
        title=f'<button data-set="project" aria-pressed="true">项目 <b>{len(registered)+len(missing)}</b></button>'
        if folders:
            title+=f'<button data-set="folder" aria-pressed="false">目录 <b>{len(folders)}</b></button>'
    bar=f'<div class="switches">{title}<label class="lookup"><input type="search" placeholder="搜索" aria-label="搜索项目或目录" autocomplete="off"></label></div>'
    kpis=''.join(f'<div>{label}<b id="v-{k}">{amount(u.get(key))}</b></div>' for label,k,key in (
        ('输入','input','input'),('其中命中缓存','cache','cached'),('输出','output','output'),('其中推理','think','reasoning')))
    peak=max(main)
    step=max(1,(len(labels)-1+3)//4)
    def tick(i):
        return labels[i] if not daily or i==len(labels)-1 or (i%step==0 and len(labels)-1-i>=step*.7) else ''
    bars=''.join(f'<button class="period" data-label="{labels[i]}{"" if daily else " 月"}" style="--frac:{n/peak:.7f}"><i></i><small>{tick(i)}</small></button>' for i,n in enumerate(main))
    span=txt(d.get("usage_period"), 72) or (txt(str(u['first']),40)+' 至 '+txt(str(u['last']),40))
    check=''
    if d.get('profile'):
        profile=d['profile']
        entries="".join(f'<div><span>{txt(k,14)}</span><b>{txt(v,25)}</b></div>' for k,v in profile.items())
        detail=txt(d.get("profile_note"),110)
        caption=f'<p class="measure">{detail}</p>' if detail else ''
        check=f'<aside class="account"><div class="overline">个人页记录</div><div class="accountvalues">{entries}</div>{caption}</aside>'
    foot=f'<div class="measure">{note}</div>' if note else ''
    return f'''<div class="ledger">
    <div class="tally">
      <div class="overline">本地 Codex 用量 <span>{span}　UTC{txt(d.get("offset"),6)}</span></div>
      <h2><span class="counter" data-amount="{total}">{total:,}</span> <small>Token</small></h2>
      <p>{lead}</p>
    </div>
    <div class="analytics">
      <div class="ranking">
        {bar}{rows[0]}<div class="entries" tabindex="0" aria-label="用量明细">{''.join(rows[1:])}<div class="nomatch" hidden>没有匹配项</div></div><i class="track" aria-hidden="true"></i>
      </div>
      <div class="scope">
       <div class="cap"><b id="chosen">全部用量</b><span id="monthread" aria-live="polite">{labels[main.index(peak)]}{"" if daily else " 月"} · {peak:,}</span></div>
       <div class="frequencies{" days" if daily else ""}" style="--len:{len(labels)}">{bars}</div>
       <div class="kpis">{kpis}</div>
      </div>
    </div>
    {foot}{check}</div>'''


def typeprints(d, tokens):
    items=[]
    def add(title, kind, caption, tag=""):
        items.append(dict(title=title,kindlabel=kind,caption=caption,date=tag or str(d['year'])))
    for s in d.get("stories",[])[:6]:
        add(s['title'],s.get('tag') or '年度片段',s['body'],s.get('date'))
    if tokens:
        add(compact(number(tokens['total'])), "Token", "输入与输出合计")
        if tokens.get('daily'):
            dates=[k for k,v in tokens['daily'].items() if v]
            if dates:
                add(f'{len(dates)} 天',"活跃","有用量记录的天数")
        if tokens.get("responses"):
            add(f'{number(tokens["responses"]):,}',"响应","全年响应记录")
    for key,kind,label in [('messages','消息','用户消息'),('days','活跃','有消息的天数'),('conversations','对话','发过消息的对话')]:
        if d.get(key):
            add(f'{d[key]:,}',kind,label)
    for mode in ('skills','local_skills'):
        for name,n in sorted(d.get(mode,{}).items(), key=lambda p:-p[1])[:3]:
            if n:
                add(name, "Skill", f'{n} 个主会话请求读取' if mode=='local_skills' else f'{n} 段对话点名')
    return items[:7]


def reel(items, focus, year, title, intro, txt, actual, has_tokens):
    size=len(items)
    if not 0 <= focus < size:
        raise ValueError("focus 必须是从 0 开始的展品序号")
    cards=[]
    for i,w in enumerate(items):
        n=txt(w['title'],64)
        cap=txt(w['caption'],100)
        kind=txt(w["kindlabel"],24)
        day=txt(w["date"],16).replace("-",".")
        color=w.get('color','#efede6')
        if not re.fullmatch(r"#[\dA-Fa-f]{6}",color):
            raise ValueError("无效的作品底色")
        if actual:
            clip=f'<video preload="none" playsinline muted loop disablepictureinpicture src="{w["video"]}"></video>' if w.get("video") else ""
            contents=f'<img src="{w["poster"]}" alt="{n}" draggable="false">{clip}'
        else:
            motif=''.join(f'<i style="--i:{j}"></i>' for j in range(24))
            contents=f'<span class="press p{i%5}"><small>{kind} &nbsp; {day}</small><b>{n}</b><em>{motif}</em></span>'
        cards.append(f'''<button class="print" style="--board:{color}" type="button"
          data-name="{n}" data-kind="{kind}" data-date="{day}" data-caption="{cap}" aria-label="{n}">
          <span class="exhibit">{contents}</span></button>''')
    default=items[focus]
    ticks=''.join(f'<button data-idx="{i}" aria-label="{txt(w["title"],64)}"><i></i></button>' for i,w in enumerate(items))
    mark='<i class="iris" aria-hidden="true">'+''.join(f'<b style="--i:{j}"></b>' for j in range(16))+'</i>'
    digits=f'<span>{str(year)[:2]}</span>{mark}<span>{str(year)[2:]}</span>'
    index_name="作品索引" if actual else "年度字图"
    gallery_nav=f'<button class="mosaic" aria-label="{index_name}"><i></i></button>' if actual or size>2 else ''
    return f'''<div class="studio" data-focus="{focus}">
        <div class="mast"><h1>{title}</h1><div class="year" aria-label="{year}">{digits}</div><p class="intro">{intro}</p></div>
        <div class="tray">{''.join(cards)}</div>
        <div class="legendline">
          <div class="scrub"><b id="reelnum">{focus+1:02}</b><div class="markers">{ticks}</div><span>{size:02}</span></div>
          <div class="signature" aria-live="polite"><b id="workname">{txt(default["title"],64)}</b><span id="workkind">{txt(default["kindlabel"],24)}</span></div>
          <div class="shortcuts">{gallery_nav}<button class="start" aria-label="向下滚动"><i class="wheel" aria-hidden="true"></i></button></div>
        </div>
        <dialog id="viewer" aria-labelledby="viewtitle">
          <div class="viewerbar"><b id="viewtitle"></b><span id="viewdate"></span><button id="playclip" aria-label="暂停" hidden></button><button id="dismiss" aria-label="收起作品"><i></i></button></div>
          <div class="projection"></div><p id="viewcopy"></p>
        </dialog>
      </div>'''


def collection(gallery, txt, typographic=False):
    cards=[]
    heading="年度字图" if typographic else "作品索引"
    tag="年度字图" if typographic else "作品集"
    year=txt(gallery[0]["date"][:4],4)
    for i,item in sorted(enumerate(gallery),key=lambda x:x[0] if typographic else x[1]["date"]):
        name=txt(item["title"],64)
        day=txt(item['kindlabel'],24) if typographic else txt(item["date"][5:].replace("-",".") or year,12)
        y=item.get("thumbnail_y")
        anchor=f' style="--thumb-y:{y}%"' if type(y) is int and 0 <= y <= 100 else ""
        cards.append(f'<button class="specimen" data-work="{i}"><span class="thumbnail"{anchor}></span><span class="tagline"><b>{name}</b><small>{day}</small></span></button>')
    return f'''<div class="contact">
    <div class="collection-head"><h2>{heading}</h2><span>{len(cards):02}</span></div>
    <div class="sheets">
    <div class="arcposter" aria-hidden="true">
      <svg viewBox="0 0 400 240" preserveAspectRatio="xMidYMid slice">
       <defs>
        <path id="inroute" d="M-520 153 H160 A151 151 0 0 0 311 2 V-500"/>
        <path id="outroute" d="M-520 204 H160 A202 202 0 0 0 362 2 V-500"/>
       </defs>
       <text><textPath href="#inroute" startOffset="440">{tag}　·　{year}　·　{tag}　·　{year}　·　{tag}</textPath></text>
       <text><textPath href="#outroute" startOffset="490">STUDIO　/　GPT　/　STUDIO　/　GPT　/　STUDIO</textPath></text>
      </svg>
    </div>
    {''.join(cards)}</div></div>'''
