"""Optional chapters from already verified counts. No file access or raw messages."""
from collections import Counter
from datetime import date
from statistics import median


def _valid(n):
    return type(n) is int and 0 <= n <= 9007199254740991


def _series(data, year, expected):
    if not isinstance(data, dict):
        return {}
    try:
        days = {date.fromisoformat(k): v for k, v in data.items()}
    except (TypeError, ValueError):
        return {}
    if len(days) != len(data) or any(dt.year != year or not _valid(v) for dt, v in days.items()):
        return {}
    if expected is not None and sum(days.values()) != expected:
        return {}
    return {k: v for k, v in sorted(days.items()) if v}


def _bars(labels, values, unit):
    peak = max(values)
    bars = []
    for name, value in zip(labels, values):
        label = f'{name} · {value:,} {unit}'
        bars.append(f'<span class="sp-col" title="{label}" aria-label="{label}" role="img">'
                    f'<i class="{"sp-high" if value == peak else ""}" style="--sp-h:{value/peak:.6%}"></i>'
                    f'<b>{name}</b></span>')
    return '<div class="sp-bars">' + ''.join(bars) + '</div>'


def _scene(label, key, headline, value, text, graphic):
    return label, 'supp-' + key, (
        f'<div class="sp-text"><h2>{headline}</h2><strong>{value}</strong>'
        f'<p>{text}</p></div>{graphic}')


def _runs(days):
    result = []
    for dt in days:
        if not result or (dt-result[-1][-1]).days != 1:
            result.append([])
        result[-1].append(dt)
    return result


def supplements(tokens, d):
    """Return ranked extras. A missing observation must never stand in for zero activity."""
    out = []
    usage = tokens or {}
    year = d['year']
    total = usage.get('total')
    metered = bool(_valid(total) and total and usage.get('year', year) == year)
    days = _series(usage.get('daily'), year, total) if metered else {}
    messages = _series(d.get('daily'), year, d.get('messages'))
    if messages and not metered and d.get("web"):
        web=d['web']
        hours, lengths=web['hours'], web['lengths']
        all_msgs=sum(messages.values())
        qty=d["conversations"]
        multi, longest=web["followups"],web["longest"]
        if not (len(hours)==24 and len(lengths)==4 and all(map(_valid,hours+lengths+[multi,longest,qty]))
                and sum(hours)==all_msgs and 0<=sum(lengths)<=all_msgs and 0<=multi<=qty<=all_msgs
                and 1<=longest<=all_msgs):
            raise ValueError("对话汇总与消息总数不符")
        if multi and qty:
            share=multi/qty
            ring=f'<div class="sp-ring" aria-hidden="true" style="--sp-h:{share:.5%}"></div>'
            out.append(_scene('对话深度','reply','有多少次聊了下去', f'{share:.1%}',
                              f'{qty:,} 段对话中，你在 {multi:,} 段里发过不止一条消息<br>发得最多的那一段，你写了 {longest:,} 条',ring))
        peak=max(hours)
        if all_msgs>=2 and hours.count(peak)<=3:
            leaders=[f"{i:02d}:00" for i,n in enumerate(hours) if n==peak]
            face=''.join(f'<i style="--angle:{15*i}deg;--amp:{n/peak:.5f}" title="{i:02d}:00 · {n:,} 条"></i>' for i,n in enumerate(hours))
            face=f'<div class="sp-clock" role="img" aria-label="每天 24 小时的消息分布">{face}<b>{peak:,} 条</b></div>'
            out.append(_scene('一天之中','hour','你最常发消息的时段',leaders[0],
                              ('、'.join(leaders)+' 起的时段并列，每个时段 ' if len(leaders)>1 else '从这一刻算起的一小时，共 ')+f'{peak:,} 条消息',face))
        if sum(x>0 for x in lengths)>1:
            short=lengths[0]
            number=short if short else sum(lengths[2:])
            desc='不超过 10 个字符的消息' if short else '超过 50 个字符的消息'
            out.append(_scene('长话短说','length',desc,f'{number/sum(lengths):.1%}',
                              f'{sum(lengths):,} 条文字消息中，有 {number:,} 条',
                              _bars(['1–10','11–50','51–200','201+'],lengths,'条')))
        if len(messages)>=3:
            top=sorted(messages.items(),key=lambda p:-p[1])[:5]
            out.append(_scene('最忙的日子','busy','单日最多发了', f'{top[0][1]:,} 条',
                              f'这一天是 {top[0][0].month} 月 {top[0][0].day} 日' if top[0][1]>top[1][1] else '有多天并列第一',
                              _bars([k.strftime('%m.%d') for k,n in top],[n for k,n in top],'条')))
    sample = days or messages
    unit = 'Token' if days else '条消息'
    if len(sample) >= 7 and (max(sample)-min(sample)).days >= 13:
        week = [0]*7
        labels = ['周'+v for v in '一二三四五六日']
        for dt, value in sample.items():
            week[dt.weekday()] += value
        peak = max(week)
        leaders = [s for s, value in zip(labels, week) if value == peak]
        if len(leaders) < 4:
            out.append(_scene('一周节奏','week', '、'.join(leaders) + ('并列' if len(leaders)>1 else '') +
                              ('用量最高' if days else '消息最多'), f'{peak/sum(week):.1%}',
                              ('各 ' if len(leaders)>1 else '') + f'{peak:,} {unit}',
                              _bars(labels, week, unit)))

    # Only explicit project associations count. Never merge by directory or title.
    counts = Counter()
    mapped = Counter()
    for row in usage.get('projects', []) if days else ():
        if row.get('origin') != 'project':
            continue
        series = _series(row.get('daily'), year, row.get('total'))
        if not series and row.get('total'):
            counts.clear()
            break
        counts.update(series.keys())
        mapped.update(series)
    multi = sum(n > 1 for n in counts.values())
    if multi and all(n <= days.get(dt, 0) for dt, n in mapped.items()):
        group = Counter(min(v, 4) for v in counts.values())
        sizes = ['1 项', '2 项', '3 项', '4 项以上'][:max(group)]
        out.append(_scene('同日项目','mix','同一天做了多个项目', f'{multi} 天',
                          f'单日最多 {max(counts.values())} 个登记项目',
                          _bars(sizes,[group[i+1] for i in range(len(sizes))],'天')))

    if days:
        run = max(_runs(days), key=len)
        if len(run) >= 3:
            width = min(len(run), 40)
            tiles = ''.join(f'<i style="--sp-h:{days[dt]/max(days.values()):.6%}"></i>' for dt in run)
            graphic = f'<div class="sp-ticks" aria-hidden="true" style="--sp-width:{width}">{tiles}</div>'
            first, last = run[0], run[-1]
            out.append(_scene('连续活跃','streak','最长连续活跃', f'{len(run)} 天',
                              f'{first.month} 月 {first.day} 日至 {last.month} 月 {last.day} 日', graphic))

    child = usage.get('child_total')
    if metered and _valid(child) and 0 < child < total:
        p = child/total
        ratio = '&lt;0.01%' if p < .0001 else '&gt;99.99%' if p > .9999 else f'{p:.2%}'
        graphic = f'<div class="sp-ring" aria-hidden="true" style="--sp-h:{p:.6%}"></div>'
        out.append(_scene('子代理','child','子代理用量占比',ratio, f'{child:,} Token', graphic))

    monthly = (usage if metered else d).get('monthly')
    expected = total if metered else d.get('messages')
    if (isinstance(monthly,list) and len(monthly) == 12 and all(map(_valid, monthly))
            and (expected is None or expected == sum(monthly))):
        q = [sum(monthly[i:i+3]) for i in range(0, 12, 3)]
        if sum(n > 0 for n in q) > 1 and q.count(max(q)) == 1:
            k = q.index(max(q))
            out.append(_scene('季度分布','quarter', f'第{"一二三四"[k]}季度' + ('用量最高' if metered else '消息最多'),
                              f'{max(q)/sum(q):.1%}', f'{max(q):,} ' + ('Token' if metered else '条消息'),
                              _bars(['Q1','Q2','Q3','Q4'],q,'Token' if metered else '条消息')))

    if len(messages) >= 5:
        center = median(messages.values())
        pretty = f'{center:,}' if center % 1 else f'{int(center):,}'
        bins = Counter(sum(n >= limit for limit in (5, 10, 20, 50)) for n in messages.values())
        out.append(_scene('发言习惯','volume','活跃日消息中位数', f'{pretty} 条',
                          f'{len(messages)} 天，共 {sum(messages.values()):,} 条消息',
                          _bars(['1–4','5–9','10–19','20–49','50+'],[bins[i] for i in range(5)],'天')))
    return out
