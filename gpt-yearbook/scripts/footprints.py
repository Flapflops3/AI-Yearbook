"""An activity timeline from confirmed project-day totals, without reading files."""
from datetime import date, timedelta
from html import escape
import re


def _runs(days):
    spans = []
    for day in days:
        if not spans or (day - spans[-1][1]).days > 1:
            spans.append((day, day))
        else:
            spans[-1] = (spans[-1][0], day)
    return spans


def _days(a, b):
    return (b - a).days + 1


def _projects(tokens):
    result = []
    for record in tokens.get('projects', []):
        if record.get('origin') != 'project' or not record.get('daily'):
            continue
        dates = []
        for key, amount in record['daily'].items():
            if type(amount) is not int or amount < 0:
                raise ValueError("请核实项目每日用量")
            if amount:
                day = date.fromisoformat(key)
                if day.year != tokens.get('year', day.year):
                    raise ValueError("项目日期跨年")
                dates.append(day)
        if not dates:
            continue
        if 'total' in record and sum(record['daily'].values()) != record['total']:
            raise ValueError("项目每日用量与总量不符")
        dates = sorted(set(dates))
        spans = _runs(dates)
        name = ' '.join((record.get('name') or '').split())
        if not name or re.search(r'^(?:https?[-:]|[a-z]:[\\/]|[/\\]|[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-)', name,re.I):
            name = f'项目 {len(result)+1:02}'
        result.append(dict(name=escape(name[:200]), first=dates[0], last=dates[-1],
                           count=len(dates), spans=spans, streak=max(_days(*s) for s in spans)))
    return sorted(result, key=lambda p: (p['first'], -p['streak'], -p['count']))


def _stamp(start,end):
    return f'{start:%m.%d} – {end:%m.%d}' if start!=end else f'{start:%m.%d}'


def footprints_html(tokens):
    projects = _projects(tokens or {})
    if not projects:
        return ""
    selected = max(projects, key=lambda p: (p['streak'], p['count']))
    low, high = projects[0]['first'], max(p['last'] for p in projects)
    duration = _days(low, high)

    def pct(n):
        return f'{n/duration*100:.5f}%'

    # Evenly spaced calendar labels. Sparse screens retain both end dates.
    ticks = []
    intervals = min(5, max(1, duration//10))
    if intervals == 2:
        intervals = 3
    for i in range(1, intervals):
        offset = round(i*(duration-1)/intervals)
        stamp = low + timedelta(days=offset)
        ticks.append(f'<i style="left:{pct(offset+.5)}">{stamp:%m.%d}</i>')
    last = f'<span>{high:%m.%d}</span>' if high != low else ''
    tracks = []
    for index, p in enumerate(projects):
        first, final, active = p['first'],p['last'],p is selected
        stamp = _stamp(first,final)
        blocks = []
        for a,b in p['spans']:
            width = _days(a,b)
            blocks.append(f'<i style="left:{pct((a-low).days)};width:{pct(width)}" '
                          f'title="{_stamp(a,b)} · {width} 天"></i>')
        name = p['name']
        span = _days(first,final)
        summary = f'{name}　{stamp}　跨度 {span} 天　活跃 {p["count"]} 天　最长连续 {p["streak"]} 天'
        tracks.append(f'''<button type="button" class="fp-row" data-path-project="{index}"
            aria-pressed="{str(active).lower()}" aria-label="{summary}" tabindex="{0 if active else -1}"
            data-dates="{stamp}" data-span="{span}" data-active="{p['count']}" data-streak="{p['streak']}">
            <span class="fp-label">{name}</span>
            <span class="fp-track" aria-hidden="true" style="--from:{pct((first-low).days)};--to:{pct((high-final).days)}">{''.join(blocks)}</span>
            <span class="fp-count">{p['count']}</span></button>''')
    return f'''<div class="fp-sheet" style="--fp-day:{pct(1)}">
      <div class="fp-head" aria-live="polite" aria-atomic="true">
        <div class="fp-project"><h2>项目足迹</h2><strong>{selected["name"]}</strong>
          <span>{_stamp(selected['first'],selected['last'])}</span></div>
        <div class="fp-numbers">
          <div>跨度<b data-fp="span">{_days(selected['first'],selected['last'])}</b></div>
          <div>活跃<b data-fp="active">{selected['count']}</b></div>
          <div>最长连续<b data-fp="streak">{selected['streak']}</b></div>
        </div>
      </div>
      <div class="fp-scale"><span>项目</span>
         <div><span>{low:%m.%d}</span>{''.join(ticks)}{last}</div><span>活跃天数</span></div>
      <div class="fp-rows" role="group" aria-label="各项目活跃日期">{''.join(tracks)}</div>
    </div>'''
