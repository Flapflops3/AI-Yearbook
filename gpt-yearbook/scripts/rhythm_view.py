"""Anonymous, offline day-of-week x hour activity view."""
from datetime import datetime
from html import escape

if __package__:
    from .studio_i18n import tr, weekdays, month_day, token_unit, count
else:
    from studio_i18n import tr, weekdays, month_day, token_unit, count



def rhythm_html(data):
    """Build from aggregate cells only, never interpolate labels or thread data."""
    grid = data["grid"]
    hour = int(data["frequent_hour"])
    days = int(data["hours"][hour]["days"])
    active_days = int(data["active_days"])
    high = max(int(cell["total"]) for row in grid for cell in row)
    if high <= 0:
        return ""
    peak = next((w, h) for w, row in enumerate(grid)
                for h, cell in enumerate(row) if int(cell["total"]) == high)
    blocks = []
    for half in range(2):
        parts = ['<div class="rh-half">']
        for weekday, label in enumerate(weekdays()):
            parts.append(f'<span class="rh-day">{label}</span>')
            for h in range(12 * half, 12 * half + 12):
                cell = grid[weekday][h]
                total = int(cell["total"])
                n, records = int(cell["days"]), int(cell["responses"])
                if not 0 <= total <= high:
                    raise ValueError(tr("节律数据异常","Invalid hourly usage","時間帯別の使用量が無効です"))
                active = (weekday, h) == peak
                stamp = f"{label} {h:02}:00–{h+1:02}:00"
                detail = " · ".join((count(total, "token"), count(records, "response"), count(n, "day")))
                if active:
                    initial_stamp, initial_detail = stamp, detail
                level = 12 + 88 * (total / high) ** .57 if total else 0
                parts.append(
                    f'<button type="button" data-rh="{weekday*24+h}" data-at="{stamp}" '
                    f'data-detail="{detail}" aria-label="{stamp} · {detail}" '
                    f'aria-pressed="{str(active).lower()}" tabindex="{0 if active else -1}" '
                    f'style="--rh-level:{level:.1f}%;--rh-delay:{h*21+weekday*19}ms"></button>')
        parts.append('<span></span>')
        parts.extend(f'<span class="rh-hour">{h:02}</span>' for h in range(12*half, 12*half+12))
        parts.append('</div>')
        blocks.append("".join(parts))
    window = data["rolling_hour"]
    start = datetime.fromisoformat(window["start"])
    end = datetime.fromisoformat(window["end"])
    span = f"{month_day(start)} {start:%H:%M:%S}–{end:%H:%M:%S}"
    if start.date() != end.date():
        span = f"{start:%m/%d %H:%M:%S}–{end:%m/%d %H:%M:%S}"
    window_name = (tr("用量最高的 60 分钟", "Busiest 60 minutes", "使用量が最多の60分間")
                   if (end-start).total_seconds() == 3600 else tr("统计时段用量", "Usage in this window", "この時間帯の使用量"))
    team = int(data.get("team_tasks") or 0)
    if team and data.get("team_task_total") is not None:
        ratio = int(data["team_task_total"])/int(data["total"])
        tasks = int(data["tasks"])
        team_detail = tr(f"{tasks:,} 个任务里，{team:,} 个有子代理参与",
                         f"Subagents helped with {team:,} of {tasks:,} tasks",
                         f"{tasks:,}件中{team:,}件でサブエージェントが参加")
        second = (f'<span>{tr("协作任务用量占比","Usage on team tasks","共同作業の使用量の割合")}</span><b>{ratio:.2%}</b>'
                  f'<small>{team_detail}</small>')
    else:
        day = data["peak_day"]
        second = (f'<span>{tr("单日用量最高","Peak day","使用量が最多の日")}</span><b>{int(day["total"]):,}<em>{token_unit(day["total"])}</em></b>'
                  f'<small>{datetime.fromisoformat(day["date"]):%m/%d} · {count(int(day["responses"]), "response")}</small>')
    day_info = tr(f"{active_days} 个活跃日中有 {days} 天",
                  f"On {days} of {active_days} active days",
                  f"活動した{active_days}日のうち{days}日")
    return f'''<div class="rh-sheet">
      <div class="rh-head">
        <h2>{hour:02}:00</h2>
        <div><strong>{tr("最常活跃的时段","Most frequent hour","よく使う時間帯")}</strong><p>{day_info}</p></div>
      </div>
      <div class="rh-key"><span>{tr("每小时累计用量","Usage by hour","時間帯別の累計使用量")} · UTC{escape(data["offset"])}</span>
        <span>{tr("少","Low","少")}<i></i>{tr("多","High","多")}</span></div>
      <div class="rh-grid" role="group" aria-label="{tr("每周各时段累计用量，可用方向键选择","Usage by weekday and hour. Select a cell with the arrow keys","曜日と時間帯ごとの使用量。矢印キーで選択できます")}">{"".join(blocks)}</div>
      <output class="rh-detail"><b>{initial_stamp}</b><span>{initial_detail}</span></output>
      <div class="rh-facts">
        <div><span>{window_name}</span><b>{int(window["total"]):,}<em>{token_unit(window["total"])}</em></b>
          <small>{span} · {count(int(window["responses"]), "response")}</small></div>
        <div>{second}</div>
      </div>
    </div>'''
