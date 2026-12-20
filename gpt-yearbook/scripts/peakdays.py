"""An interactive desk calendar based on disjoint, local civil days."""
from datetime import date
import re
from html import escape

def peakdays_html(tokens):
    if not tokens or not tokens.get("daily"):
        return ""
    records=[]
    for key, value in tokens["daily"].items():
        dt=date.fromisoformat(key)
        if type(value) is not int or value<0 or dt.year!=tokens["year"]:
            raise ValueError("请检查每日用量和年份")
        if value:
            records.append((dt,value))
    if sum(v for _,v in records)!=tokens["total"]:
        raise ValueError("每日用量与总用量不符")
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
        stamp=day.strftime('%m.%d')
        title="星期"+"一二三四五六日"[day.weekday()]
        if active:
            name=active[0][1]
            if re.search(r'^(?:https?[-:]|[a-zA-Z]:|[/\\]|[\da-f]{8}-[\da-f]{4}-)',name,re.I):
                name='未命名项目'
            other=f' 等 {len(active)} 个项目' if len(active)>1 else ''
            summary=f'{escape(name)}{other}'
        else:
            summary=f'占总用量 {value/tokens["total"]:.2%}'
        tabs.append(f'<button data-peak="{i}" aria-label="{day.month} 月 {day.day} 日，{value:,} Token" aria-pressed="{str(i==0).lower()}" aria-controls="leaf{i}">{stamp}</button>')
        pages.append(f'''<div class="leaf" id="leaf{i}" {"hidden" if i else ""}>
         <div class="leaf-meta"><span>{day.year}　/　{day.month:02} 月</span><span>{title}</span></div>
         <time datetime="{day.isoformat()}">{day.day:02}</time>
         <strong>{value:,} <small>Token</small></strong>
         <div class="leaf-note">{summary}</div></div>''')
    return f'''<div class="peak-copy">
        <h2>用量最高的 {len(top)} 天</h2>
        <div class="peak-num">{amount/tokens["total"]:.2%}</div>
        <p>共 {amount:,} Token</p>
        <div class="peak-tabs" role="group" aria-label="按用量选择日期">{"".join(tabs)}</div>
        </div>
        <div class="date-stack">
         <div class="tearoff" aria-live="polite">{"".join(pages)}</div>
         <span class="binding" aria-hidden="true">{"<i></i>"*8}</span>
        </div>'''
