"""Optional chapters from already verified counts. No file access or raw messages."""
from collections import Counter
from datetime import date
from statistics import median

if __package__:
    from .studio_i18n import tr, count, month_day, weekdays, short_date
else:
    from studio_i18n import tr, count, month_day, weekdays, short_date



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
        label = f'{name} · {count(value,unit)}'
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
            raise ValueError(tr("对话汇总与消息总数不符","Chat summaries do not match the message total","会話の集計とメッセージ総数が一致しません"))
        if multi and qty:
            share=multi/qty
            ring=f'<div class="sp-ring" aria-hidden="true" style="--sp-h:{share:.5%}"></div>'
            out.append(_scene(tr('对话深度','Follow-ups','会話の深さ'),'reply',
                              tr('有多少次聊了下去','Chats you kept going','やり取りが続いた会話'), f'{share:.1%}',
                              tr(f'{qty:,} 段对话中，你在 {multi:,} 段里发过不止一条消息<br>发得最多的那一段，你写了 {longest:,} 条',
                                 f'You sent follow-ups in {multi:,} of {qty:,} chat{"s" if qty != 1 else ""}<br>Your longest thread had {longest:,} messages from you',
                                 f'全{qty:,}件の会話のうち{multi:,}件で2回以上送信<br>一つの会話で送ったメッセージは最多で{longest:,}件'),ring))
        peak=max(hours)
        if all_msgs>=2 and hours.count(peak)<=3:
            leaders=[f"{i:02d}:00" for i,n in enumerate(hours) if n==peak]
            face=''.join(f'<i style="--angle:{15*i}deg;--amp:{n/peak:.5f}" title="{i:02d}:00 · {count(n,"message")}"></i>' for i,n in enumerate(hours))
            clock_label=tr("每天 24 小时的消息分布","Messages by hour of day","24時間のメッセージ分布")
            peak_label=tr(f"{peak:,} 条", f"{peak:,}", f"{peak:,}件")
            face=f'<div class="sp-clock" role="img" aria-label="{clock_label}">{face}<b>{peak_label}</b></div>'
            listed=tr("、", ", ", "、").join(leaders)
            description=(tr(f'{listed} 起的时段并列，每个时段 {peak:,} 条消息',
                            f'{listed} tied with {count(peak,"message")} each',
                            f'{listed}からの各1時間にそれぞれ{peak:,}件を送信')
                         if len(leaders)>1 else
                         tr(f'从这一刻算起的一小时，共 {peak:,} 条消息',
                            f'{count(peak,"message")} in this hour across the year',
                            f'この時間帯の1時間に合計{peak:,}件を送信'))
            out.append(_scene(tr('一天之中','Time of day','時間帯'),'hour',
                              tr('你最常发消息的时段','Your busiest hour','よくメッセージを送る時間帯'), leaders[0], description, face))
        if sum(x>0 for x in lengths)>1:
            short=lengths[0]
            number=short if short else sum(lengths[2:])
            desc=(tr('不超过 10 个字符的消息','10 characters or fewer','10文字以内のメッセージ') if short else
                  tr('超过 50 个字符的消息','Over 50 characters','50文字を超えるメッセージ'))
            out.append(_scene(tr('长话短说','Message length','文章の長さ'),'length',desc,f'{number/sum(lengths):.1%}',
                              tr(f'{sum(lengths):,} 条文字消息中，有 {number:,} 条',
                                 f'{number:,} of {sum(lengths):,} text messages',
                                 f'テキストメッセージ{sum(lengths):,}件のうち{number:,}件'),
                              _bars(['1–10','11–50','51–200','201+'],lengths,'message')))
        if len(messages)>=3:
            top=sorted(messages.items(),key=lambda p:-p[1])[:5]
            n=top[0][1]
            out.append(_scene(tr('最忙的日子','Busy days','忙しい日'),'busy',
                              tr('单日最多发了','Most messages in a day','1日の最多送信数'), tr(f'{n:,} 条',f'{n:,}',f'{n:,}件'),
                              tr('这一天是 ', '', '')+month_day(top[0][0]) if n>top[1][1] else tr('有多天并列第一','Several days tied for first','複数の日が同率首位'),
                              _bars([short_date(k) for k,n in top],[n for k,n in top],'message')))
    sample = days or messages
    unit = 'token' if days else 'message'
    if len(sample) >= 7 and (max(sample)-min(sample)).days >= 13:
        week = [0]*7
        labels = weekdays()
        for dt, value in sample.items():
            week[dt.weekday()] += value
        peak = max(week)
        leaders = [s for s, value in zip(labels, week) if value == peak]
        if len(leaders) < 4:
            listed=tr("、", ", ", "・").join(leaders)
            tied=len(leaders)>1
            headline=tr(listed + ('并列' if tied else '') + ('用量最高' if days else '消息最多'),
                        ('Peak usage on ' if days else 'Most messages on ') + listed,
                        listed + '曜日' + ('の使用量が最多' if days else 'の送信数が最多'))
            value=count(peak, unit)
            detail=tr('各 '+value, value+' each', '各'+value) if tied else value
            out.append(_scene(tr('一周节奏','Weekdays','曜日別の傾向'),'week',headline,
                              f'{peak/sum(week):.1%}', detail, _bars(labels, week, unit)))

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
        sizes = tr(['1 项', '2 项', '3 项', '4 项以上'], ['1','2','3','4+'], ['1件','2件','3件','4件以上'])[:max(group)]
        most=max(counts.values())
        out.append(_scene(tr('同日项目','Project mix','同日の作業'),'mix',
                          tr('同一天做了多个项目','Multiple projects in a day','複数のプロジェクトに取り組んだ日'), count(multi, "day"),
                          tr(f'单日最多 {most} 个登记项目', f'Up to {most} registered projects in one day', f'1日で最多{most}件の登録プロジェクトを進行'),
                          _bars(sizes,[group[i+1] for i in range(len(sizes))],'day')))

    if days:
        run = max(_runs(days), key=len)
        if len(run) >= 3:
            width = min(len(run), 40)
            tiles = ''.join(f'<i style="--sp-h:{days[dt]/max(days.values()):.6%}"></i>' for dt in run)
            graphic = f'<div class="sp-ticks" aria-hidden="true" style="--sp-width:{width}">{tiles}</div>'
            first, last = run[0], run[-1]
            out.append(_scene(tr('连续活跃','Streak','連続利用'),'streak',
                              tr('最长连续活跃','Longest active streak','最長連続利用日数'), count(len(run), "day"),
                              month_day(first)+tr('至',' – ','〜')+month_day(last), graphic))

    child = usage.get('child_total')
    if metered and _valid(child) and 0 < child < total:
        p = child/total
        ratio = '&lt;0.01%' if p < .0001 else '&gt;99.99%' if p > .9999 else f'{p:.2%}'
        graphic = f'<div class="sp-ring" aria-hidden="true" style="--sp-h:{p:.6%}"></div>'
        out.append(_scene(tr('子代理','Subagents','サブエージェント'),'child',
                          tr('子代理用量占比','Share used by subagents','サブエージェントの使用割合'),ratio, count(child, "token"), graphic))

    monthly = (usage if metered else d).get('monthly')
    expected = total if metered else d.get('messages')
    if (isinstance(monthly,list) and len(monthly) == 12 and all(map(_valid, monthly))
            and (expected is None or expected == sum(monthly))):
        q = [sum(monthly[i:i+3]) for i in range(0, 12, 3)]
        if sum(n > 0 for n in q) > 1 and q.count(max(q)) == 1:
            k = q.index(max(q))
            headline = tr(f'第{"一二三四"[k]}季度' + ('用量最高' if metered else '消息最多'),
                          ('Peak usage in ' if metered else 'Most messages in ') + f'Q{k+1}',
                          f'第{k+1}四半期' + ('の使用量が最多' if metered else 'の送信数が最多'))
            q_unit = 'token' if metered else 'message'
            out.append(_scene(tr('季度分布','Quarters','四半期別'),'quarter', headline,
                              f'{max(q)/sum(q):.1%}', count(max(q), q_unit),
                              _bars(['Q1','Q2','Q3','Q4'],q,q_unit)))

    if len(messages) >= 5:
        center = median(messages.values())
        pretty = f'{center:,}' if center % 1 else f'{int(center):,}'
        bins = Counter(sum(n >= limit for limit in (5, 10, 20, 50)) for n in messages.values())
        total_messages=sum(messages.values())
        out.append(_scene(tr('发言习惯','Message habits','送信傾向'),'volume',
                          tr('活跃日消息中位数','Median messages per active day','利用日あたりの送信数の中央値'),
                          tr(f'{pretty} 条',pretty,f'{pretty}件'),
                          tr(f'{len(messages)} 天，共 {total_messages:,} 条消息',
                             f'{total_messages:,} messages over {len(messages)} days',
                             f'{len(messages)}日で合計{total_messages:,}件を送信'),
                          _bars(['1–4','5–9','10–19','20–49','50+'],[bins[i] for i in range(5)],'day')))
    return out
