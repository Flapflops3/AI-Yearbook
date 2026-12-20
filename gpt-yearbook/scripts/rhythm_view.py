"""Anonymous, offline day-of-week x hour activity view."""
from datetime import datetime
from html import escape


def rhythm_html(data):
    """Build from aggregate cells only, never interpolate labels or thread data."""
    grid = data["grid"]
    hour = int(data["frequent_hour"])
    days = int(data["hours"][hour]["days"])
    count = int(data["active_days"])
    high = max(int(cell["total"]) for row in grid for cell in row)
    if high <= 0:
        return ""
    peak = next((w, h) for w, row in enumerate(grid)
                for h, cell in enumerate(row) if int(cell["total"]) == high)
    blocks = []
    for half in range(2):
        parts = ['<div class="rh-half">']
        for weekday, label in enumerate("一二三四五六日"):
            parts.append(f'<span class="rh-day">周{label}</span>')
            for h in range(12 * half, 12 * half + 12):
                cell = grid[weekday][h]
                total = int(cell["total"])
                n, records = int(cell["days"]), int(cell["responses"])
                if not 0 <= total <= high:
                    raise ValueError("节律数据异常")
                active = (weekday, h) == peak
                stamp = f"周{label} {h:02}:00–{h+1:02}:00"
                detail = f"{total:,} Token · {records:,} 次响应 · {n} 天"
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
    span = f"{start.month} 月 {start.day} 日 {start:%H:%M:%S}–{end:%H:%M:%S}"
    if start.date() != end.date():
        span = f"{start:%m/%d %H:%M:%S}–{end:%m/%d %H:%M:%S}"
    window_name = "用量最高的 60 分钟" if (end-start).total_seconds() == 3600 else "统计时段用量"
    team = int(data.get("team_tasks") or 0)
    if team and data.get("team_task_total") is not None:
        ratio = int(data["team_task_total"])/int(data["total"])
        second = (f'<span>协作任务用量占比</span><b>{ratio:.2%}</b>'
                  f'<small>{int(data["tasks"]):,} 个任务里，{team:,} 个有子代理参与</small>')
    else:
        day = data["peak_day"]
        second = (f'<span>单日用量最高</span><b>{int(day["total"]):,}<em>Token</em></b>'
                  f'<small>{datetime.fromisoformat(day["date"]):%m/%d} · {int(day["responses"]):,} 次响应</small>')
    return f'''<div class="rh-sheet">
      <div class="rh-head">
        <h2>{hour:02}:00</h2>
        <div><strong>最常活跃的时段</strong><p>{count} 个活跃日中有 {days} 天</p></div>
      </div>
      <div class="rh-key"><span>每小时累计用量 · UTC{escape(data["offset"])}</span>
        <span>少<i></i>多</span></div>
      <div class="rh-grid" role="group" aria-label="每周各时段累计用量，可用方向键选择">{"".join(blocks)}</div>
      <output class="rh-detail"><b>{initial_stamp}</b><span>{initial_detail}</span></output>
      <div class="rh-facts">
        <div><span>{window_name}</span><b>{int(window["total"]):,}<em>Token</em></b>
          <small>{span} · {int(window["responses"]):,} 次响应</small></div>
        <div>{second}</div>
      </div>
    </div>'''
