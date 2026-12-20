"""An activity timeline from confirmed project-day totals, without reading files."""
from datetime import date, timedelta
from html import escape
import re

if __package__:
    from .studio_i18n import tr, short_date, count
else:
    from studio_i18n import tr, short_date, count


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
                raise ValueError(tr("请核实项目每日用量", "Check daily usage for this project", "プロジェクトの日別使用量を確認してください"))
            if amount:
                day = date.fromisoformat(key)
                if day.year != tokens.get('year', day.year):
                    raise ValueError(tr("项目日期跨年", "Project dates fall outside the selected year", "プロジェクトに対象年以外の日付があります"))
                dates.append(day)
        if not dates:
            continue
        if 'total' in record and sum(record['daily'].values()) != record['total']:
            raise ValueError(tr("项目每日用量与总量不符", "Daily project usage does not add up to the total", "プロジェクトの日別使用量の合計が総量と一致しません"))
        dates = sorted(set(dates))
        spans = _runs(dates)
        name = ' '.join((record.get('name') or '').split())
        if not name or re.search(r'^(?:https?[-:]|[a-z]:[\\/]|[/\\]|[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-)', name,re.I):
            name = tr("项目", "Project", "プロジェクト") + f' {len(result)+1:02}'
        result.append(dict(name=escape(name[:200]), first=dates[0], last=dates[-1],
                           count=len(dates), spans=spans, streak=max(_days(*s) for s in spans)))
    return sorted(result, key=lambda p: (p['first'], -p['streak'], -p['count']))


def _stamp(start,end):
    return f'{short_date(start)} – {short_date(end)}' if start!=end else short_date(start)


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
        ticks.append(f'<i style="left:{pct(offset+.5)}">{short_date(stamp)}</i>')
    last = f'<span>{short_date(high)}</span>' if high != low else ''
    tracks = []
    for index, p in enumerate(projects):
        first, final, active = p['first'],p['last'],p is selected
        stamp = _stamp(first,final)
        blocks = []
        for a,b in p['spans']:
            width = _days(a,b)
            blocks.append(f'<i style="left:{pct((a-low).days)};width:{pct(width)}" '
                          f'title="{_stamp(a,b)} · {count(width, "day")}"></i>')
        name = p['name']
        span = _days(first,final)
        active_days, streak = p["count"], p["streak"]
        summary = tr(
            f'{name}　{stamp}　跨度 {span} 天　活跃 {active_days} 天　最长连续 {streak} 天',
            f'{name} · {stamp} · Span {count(span,"day")} · Active {count(active_days,"day")} · Longest streak {count(streak,"day")}',
            f'{name}　{stamp}　期間{span}日　活動日数{active_days}日　最長連続{streak}日')
        tracks.append(f'''<button type="button" class="fp-row" data-path-project="{index}"
            aria-pressed="{str(active).lower()}" aria-label="{summary}" tabindex="{0 if active else -1}"
            data-dates="{stamp}" data-span="{span}" data-active="{p['count']}" data-streak="{p['streak']}">
            <span class="fp-label">{name}</span>
            <span class="fp-track" aria-hidden="true" style="--from:{pct((first-low).days)};--to:{pct((high-final).days)}">{''.join(blocks)}</span>
            <span class="fp-count">{p['count']}</span></button>''')
    return f'''<div class="fp-sheet" style="--fp-day:{pct(1)}">
      <div class="fp-head" aria-live="polite" aria-atomic="true">
        <div class="fp-project"><h2>{tr("项目足迹","Project timeline","プロジェクトの歩み")}</h2><strong>{selected["name"]}</strong>
          <span>{_stamp(selected['first'],selected['last'])}</span></div>
        <div class="fp-numbers">
          <div>{tr("跨度","Span","期間")}<b data-fp="span">{_days(selected['first'],selected['last'])}</b></div>
          <div>{tr("活跃","Active","活動日数")}<b data-fp="active">{selected['count']}</b></div>
          <div>{tr("最长连续","Best streak","最長連続")}<b data-fp="streak">{selected['streak']}</b></div>
        </div>
      </div>
      <div class="fp-scale"><span>{tr("项目","Project","プロジェクト")}</span>
         <div><span>{short_date(low)}</span>{''.join(ticks)}{last}</div><span>{tr("活跃天数","Days","活動日数")}</span></div>
      <div class="fp-rows" role="group" aria-label="{tr("各项目活跃日期","Active days by project","プロジェクト別の活動日")}">{''.join(tracks)}</div>
    </div>'''
