"""Layout for reviewed media, generated type posters, and Codex usage summaries."""
from datetime import date, timedelta
import re

if __package__:
    from .studio_i18n import tr, current_lang, month, short_date, token_unit, count
else:
    from studio_i18n import tr, current_lang, month, short_date, token_unit, count


def number(n):
    if type(n) is not int or not 0 <= n <= 9007199254740991:
        raise ValueError(tr("Token 数值应是非负安全整数", "Token counts must be nonnegative safe integers", "トークン数には安全な範囲の非負整数を指定してください"))
    return n


def check_usage(u, d):
    if (u['year'], u['offset']) != (d['year'], d.get('offset')):
        raise ValueError(tr("用量统计与年报的年份和时区不一致", "Usage and yearbook must have the same year and time zone", "使用量の集計と年報の年またはタイムゾーンが一致しません"))
    if not number(u['total']):
        raise ValueError(tr("没有已核实的 Token，请省略 --tokens", "No verified tokens. Omit --tokens", "確認済みのトークンがありません。--tokens を省いてください"))
    for r in [u, *u['projects']]:
        seen={k:number(r[k]) for k in ('input','output','cached','reasoning') if r.get(k) is not None}
        if (('input' in seen and 'output' in seen and seen['input']+seen['output']!=number(r['total']))
            or any(seen[k]>seen[t] for k,t in [('cached','input'),('reasoning','output')] if k in seen and t in seen)
            or len(r['monthly']) != 12 or sum(map(number,r['monthly'])) != number(r['total'])):
            raise ValueError(tr("请核实输入、输出、缓存、推理和月度 Token", "Check the input, output, cached, reasoning and monthly token counts", "入力、出力、キャッシュ、推論、月別のトークン数を確認してください"))
    for key in ('total','input','cached','output','reasoning'):
        values=[p.get(key) for p in u['projects']]
        if u.get(key) is not None and (None in values or sum(values)!=u[key]):
            raise ValueError(tr("项目合计与总用量不一致", "Project totals do not match overall usage", "プロジェクト別の合計が総使用量と一致しません"))
    if any(sum(p['monthly'][i] for p in u['projects']) != m for i,m in enumerate(u['monthly'])):
        raise ValueError(tr("月度项目用量未对齐", "Monthly project totals do not match", "月別のプロジェクト使用量の合計が一致しません"))


def amount(n):
    return f'{n:,}' if n is not None else tr("未知", "Unknown", "不明")


def compact(n):
    if current_lang() == 'en':
        for divisor, symbol in ((10**12,'T'), (10**9,'B'), (10**6,'M'), (10**3,'K')):
            if n >= divisor:
                return f'{n/divisor:.2f}{symbol}'
    if n >= 100000000:
        return f'{n/1e8:.2f}' + tr(' 亿', '', '億')
    return f'{n/1e4:.2f}' + tr(' 万', '', '万') if n >= 10000 else f'{n:,}'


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
        raise ValueError(tr("请检查用量日期", "Check the usage dates", "使用日を確認してください"))
    daily=(last-first).days<124 and 'daily' in u
    days=[first+timedelta(days=i) for i in range((last-first).days+1)] if daily else []
    labels=[short_date(v) for v in days] if daily else [f'{i+1:02}' for i in range(12)]
    period_names=labels if daily else [month(i+1) for i in range(12)]
    def series(v):
        values=[number(v['daily'].get(dt.isoformat(),0)) for dt in days] if daily else v['monthly']
        if sum(values)!=v['total']:
            raise ValueError(tr("日期范围与用量不符", "The date range does not match usage", "集計期間と使用量が一致しません"))
        return values
    main=series(u)
    columns=list(zip(*map(series,projects)))
    if len(columns)!=len(main) or any(sum(c)!=m for c,m in zip(columns,main)):
        raise ValueError(tr("项目用量日期未对齐", "Project usage does not match the totals by date", "日付ごとのプロジェクト使用量の合計が一致しません"))
    rows=[]
    for i,r in enumerate([dict(u,name=tr("全部用量", "All usage", "全体")), *projects]):
        name=txt(r['name'], 200)
        if re.search(r'^(?:https?[-:]|[a-zA-Z]:[\\/]|[/\\]|[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-)', name,re.I):
            name=tr("项目","Project","プロジェクト") + f" {i:02}"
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
    value, share = compact(top["total"]), f'{100*top["total"]/total:.2f}%'
    if tie > 1:
        lead=tr(f'{leader} 等 {tie} 个项目并列第一，每项用了 <b>{value}</b>，占比各为 {share}',
                f'{tie} projects tied for first, including {leader}, at <b>{value}</b> tokens each ({share})',
                f'{leader}ほか{tie-1}件が同率首位。各<b>{value}</b>トークンで全体の{share}')
    else:
        lead=tr(f'{leader}用了 <b>{value}</b>，占 {share}',
                f'{leader} used <b>{value}</b> {token_unit(top["total"])} ({share})',
                f'{leader}で<b>{value}</b>トークンを使用。全体の{share}')
    if len(projects)==1:
        lead=tr(f'全部用量来自 {leader}', f'All usage came from {leader}', f'全使用量が{leader}に該当')
    note=tr("按工作目录分组", "Grouped by working folder", "作業フォルダーごとに集計")
    title=f'<span>{tr("用量分组","Groups","グループ")}　{len(projects)}</span>'
    if indexed:
        if registered:
            if tie==1:
                lead=tr(f'<b>{leader}</b> 用量最高，{value}，占 {share}',
                        f'<b>{leader}</b> led with {value} {token_unit(top["total"])} ({share})',
                        f'最多は<b>{leader}</b>の{value}トークン。全体の{share}')
        else:
            lead=tr("现有记录仅能归到工作目录", "Only working folders could be identified", "作業フォルダーのみ特定できました")
        note="" if d.get("reviewed") else tr("已关联项目", "Linked to projects", "プロジェクトに紐づく割合") + f' {number(coverage["project_total"])/total:.2%}'
        for k in missing:
            name=txt(k,200)
            if re.match(r'^(?:https?[-:]|[a-zA-Z]:|[/\\])',name,re.I):
                name=tr("未命名项目", "Untitled project", "無題のプロジェクト")
            rows.append(f'<div class="unlinked" data-kind="project"><small>·</small><span>{name}</span><em>{tr("无项目 ID","No ID","ID なし")}</em></div>')
        title=f'<button data-set="project" aria-pressed="true">{tr("项目","Projects","プロジェクト")} <b>{len(registered)+len(missing)}</b></button>'
        if folders:
            title+=f'<button data-set="folder" aria-pressed="false">{tr("目录","Folders","フォルダー")} <b>{len(folders)}</b></button>'
    bar=f'<div class="switches">{title}<label class="lookup"><input type="search" placeholder="{tr("搜索","Search","検索")}" aria-label="{tr("搜索项目或目录","Search projects or folders","プロジェクトやフォルダーを検索")}" autocomplete="off"></label></div>'
    kpis=''.join(f'<div>{label}<b id="v-{k}">{amount(u.get(key))}</b></div>' for label,k,key in (
        (tr('输入','Input','入力'),'input','input'),
        (tr('其中命中缓存','Cached input','キャッシュ分'),'cache','cached'),
        (tr('输出','Output','出力'),'output','output'),
        (tr('其中推理','Reasoning','推論分'),'think','reasoning')))
    peak=max(main)
    step=max(1,(len(labels)-1+3)//4)
    def tick(i):
        return labels[i] if not daily or i==len(labels)-1 or (i%step==0 and len(labels)-1-i>=step*.7) else ''
    bars=''.join(f'<button class="period" data-label="{period_names[i]}" style="--frac:{n/peak:.7f}"><i></i><small>{tick(i)}</small></button>' for i,n in enumerate(main))
    span=txt(d.get("usage_period"), 72) or (txt(str(u['first']),40)+tr(' 至 ', ' to ', '〜')+txt(str(u['last']),40))
    check=''
    if d.get('profile'):
        profile=d['profile']
        entries="".join(f'<div><span>{txt(k,14)}</span><b>{txt(v,25)}</b></div>' for k,v in profile.items())
        detail=txt(d.get("profile_note"),110)
        caption=f'<p class="measure">{detail}</p>' if detail else ''
        check=f'<aside class="account"><div class="overline">{tr("个人页记录","Profile stats","プロフィールの記録")}</div><div class="accountvalues">{entries}</div>{caption}</aside>'
    foot=f'<div class="measure">{note}</div>' if note else ''
    return f'''<div class="ledger">
    <div class="tally">
      <div class="overline">{tr("本地 Codex 用量","Local Codex usage","ローカルの Codex 使用量")} <span>{span}　UTC{txt(d.get("offset"),6)}</span></div>
      <h2><span class="counter" data-amount="{total}">{total:,}</span> <small>{token_unit(total)}</small></h2>
      <p>{lead}</p>
    </div>
    <div class="analytics">
      <div class="ranking">
        {bar}{rows[0]}<div class="entries" tabindex="0" aria-label="{tr("用量明细","Usage details","使用量の内訳")}">{''.join(rows[1:])}<div class="nomatch" hidden>{tr("没有匹配项","No matches","一致する項目がありません")}</div></div><i class="track" aria-hidden="true"></i>
      </div>
      <div class="scope">
       <div class="cap"><b id="chosen">{tr("全部用量","All usage","全体")}</b><span id="monthread" aria-live="polite">{period_names[main.index(peak)]} · {peak:,}</span></div>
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
        add(s['title'],s.get('tag') or tr('年度片段','Highlight','今年の一場面'),s['body'],s.get('date'))
    if tokens:
        add(compact(number(tokens['total'])), token_unit(tokens["total"]), tr("输入与输出合计","Total input and output","入出力の合計"))
        if tokens.get('daily'):
            dates=[k for k,v in tokens['daily'].items() if v]
            if dates:
                add(count(len(dates),"day"),tr("活跃","Activity","活動"),tr("有用量记录的天数","Days with recorded usage","使用記録のある日数"))
        if tokens.get("responses"):
            add(f'{number(tokens["responses"]):,}',tr("响应","Responses","応答"),tr("全年响应记录","Responses this year","年間の応答数"))
    for key,kind,label in (
        ('messages',tr('消息','Messages','メッセージ'),tr('用户消息','Messages you sent','送信したメッセージ')),
        ('days',tr('活跃','Activity','活動'),tr('有消息的天数','Days you sent messages','メッセージを送った日数')),
        ('conversations',tr('对话','Chats','会話'),tr('发过消息的对话','Chats you wrote in','メッセージを送った会話'))):
        if d.get(key):
            add(f'{d[key]:,}',kind,label)
    for mode in ('skills','local_skills'):
        for name,n in sorted(d.get(mode,{}).items(), key=lambda p:-p[1])[:3]:
            if n:
                caption = (tr(f'{n} 个主会话请求读取', f'Requested in {n} main session{"s" if n!=1 else ""}', f'{n}件のメインセッションで読み込みを要求')
                           if mode=='local_skills' else tr(f'{n} 段对话点名', f'Named in {n} chat{"s" if n!=1 else ""}', f'{n}件の会話で指定'))
                add(name, tr("Skill","Skill","スキル"), caption)
    return items[:7]


def reel(items, focus, year, title, intro, txt, actual, has_tokens):
    size=len(items)
    if not 0 <= focus < size:
        raise ValueError(tr("focus 必须是从 0 开始的展品序号", "Use a valid zero-based item index for focus", "focus は 0 から始まる有効な作品番号で指定してください"))
    cards=[]
    for i,w in enumerate(items):
        n=txt(w['title'],64)
        cap=txt(w['caption'],100)
        kind=txt(w["kindlabel"],24)
        day=txt(w["date"],16).replace("-",".")
        color=w.get('color','#efede6')
        if not re.fullmatch(r"#[\dA-Fa-f]{6}",color):
            raise ValueError(tr("无效的作品底色", "Invalid background color", "作品の背景色が無効です"))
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
    index_name=tr("作品索引", "Work index", "作品一覧") if actual else tr("年度字图", "Year in type", "数字で振り返る一年")
    gallery_nav=f'<button class="mosaic" aria-label="{index_name}"><i></i></button>' if actual or size>2 else ''
    return f'''<div class="studio" data-focus="{focus}">
        <div class="mast"><h1>{title}</h1><div class="year" aria-label="{year}">{digits}</div><p class="intro">{intro}</p></div>
        <div class="tray">{''.join(cards)}</div>
        <div class="legendline">
          <div class="scrub"><b id="reelnum">{focus+1:02}</b><div class="markers">{ticks}</div><span>{size:02}</span></div>
          <div class="signature" aria-live="polite"><b id="workname">{txt(default["title"],64)}</b><span id="workkind">{txt(default["kindlabel"],24)}</span></div>
          <div class="shortcuts">{gallery_nav}<button class="start" aria-label="{tr("向下滚动","Scroll down","下にスクロール")}"><i class="wheel" aria-hidden="true"></i></button></div>
        </div>
        <dialog id="viewer" aria-labelledby="viewtitle">
          <div class="viewerbar"><b id="viewtitle"></b><span id="viewdate"></span><button id="playclip" aria-label="{tr("暂停","Pause","一時停止")}" hidden></button><button id="dismiss" aria-label="{tr("收起作品","Close viewer","作品を閉じる")}"><i></i></button></div>
          <div class="projection"></div><p id="viewcopy"></p>
        </dialog>
      </div>'''


def collection(gallery, txt, typographic=False):
    cards=[]
    heading=tr("年度字图", "Year in type", "数字で振り返る一年") if typographic else tr("作品索引", "Work index", "作品一覧")
    tag=tr("年度字图", "Year in type", "数字で振り返る一年") if typographic else tr("作品集", "Portfolio", "作品集")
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
