"""An interactive desk calendar based on disjoint, local civil days."""
from datetime import date
import re
from html import escape

if __package__:
    from .studio_i18n import tr, weekdays, short_date, month_day, month, token_unit, count
else:
    from studio_i18n import tr, weekdays, short_date, month_day, month, token_unit, count


def peakdays_html(tokens):
    if not tokens or not tokens.get("daily"):
        return ""
    records=[]
    for key, value in tokens["daily"].items():
        dt=date.fromisoformat(key)
        if type(value) is not int or value<0 or dt.year!=tokens["year"]:
            raise ValueError(tr("请检查每日用量和年份", "Check the daily usage and year", "日別の使用量と対象年を確認してください"))
        if value:
            records.append((dt,value))
    if sum(v for _,v in records)!=tokens["total"]:
        raise ValueError(tr("每日用量与总用量不符", "Daily usage does not add up to the total", "日別の使用量の合計が総使用量と一致しません"))
    if len(records)<3:
        return ""
    records.sort(key=lambda r:(-r[1], r[0]))
    top=records[:min(7,max(2,len(records)//2))]
    amount=sum(n for _,n in top)
    pages,tabs=[],[]
    for i,(day,value) in enumerate(top):
        active=[]
        for p in tokens.get("projects",[]):
            usage=p.get('daily',{}).get(day.isoformat(),0)
            if usage and p.get('origin')=='project':
                active.append((usage,p['name']))
        active.sort(reverse=True)
        stamp=short_date(day)
        title=weekdays(full=True)[day.weekday()]
        if active:
            name=active[0][1]
            if re.search(r'^(?:https?[-:]|[a-zA-Z]:|[/\\]|[\da-f]{8}-[\da-f]{4}-)',name,re.I):
                name=tr("未命名项目", "Untitled project", "無題のプロジェクト")
            others=len(active)-1
            other=tr(f' 等 {len(active)} 个项目', f' and {others} more', f' ほか{others}件') if others else ''
            summary=f'{escape(name)}{other}'
        else:
            share=f'{value/tokens["total"]:.2%}'
            summary=tr(f'占总用量 {share}', f'{share} of all tokens', f'総使用量の{share}')
        tab_info=month_day(day)+tr("，", ", ", "、")+count(value, "token")
        tabs.append(f'<button data-peak="{i}" aria-label="{tab_info}" aria-pressed="{str(i==0).lower()}" aria-controls="leaf{i}">{stamp}</button>')
        pages.append(f'''<div class="leaf" id="leaf{i}" {"hidden" if i else ""}>
         <div class="leaf-meta"><span>{day.year}　/　{month(day.month)}</span><span>{title}</span></div>
         <time datetime="{day.isoformat()}">{day.day:02}</time>
         <strong>{value:,} <small>{token_unit(value)}</small></strong>
         <div class="leaf-note">{summary}</div></div>''')
    return f'''<div class="peak-copy">
        <h2>{tr(f"用量最高的 {len(top)} 天", f"Top {len(top)} days by usage", f"使用量の多い上位{len(top)}日")}</h2>
        <div class="peak-num">{amount/tokens["total"]:.2%}</div>
        <p>{tr("共 ", "", "合計")}{count(amount, "token")}</p>
        <div class="peak-tabs" role="group" aria-label="{tr("按用量选择日期","Select a day by usage","使用量から日付を選ぶ")}">{"".join(tabs)}</div>
        </div>
        <div class="date-stack">
         <div class="tearoff" aria-live="polite">{"".join(pages)}</div>
         <span class="binding" aria-hidden="true">{"<i></i>"*8}</span>
        </div>'''
