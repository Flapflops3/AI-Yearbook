"""Self-contained, synthetic street atlas. No files, user records or network."""
from collections import Counter
from datetime import datetime, timedelta, timezone

if __package__:
    from . import rhythms, token_usage
else:
    import rhythms, token_usage


def showcase():
    """Return fresh demo inputs only when the caller explicitly requests a demo."""
    start = datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=8)))
    stop = start.replace(year=2027)
    period = dict(year=start.year, offset="+08:00", before=stop.isoformat())
    names = {"map": "巷口手绘地图", "rain": "雨棚下的声音", "bell": "单车铃声采样"}
    sketch = "早餐铺招牌集"
    clues = [
        ("目录", sketch, "招牌原稿单独存放"),
        ("推断", names["rain"], "多次提到雨棚录音"),
        ("主题", "街头速写", "未指明是哪条街"),
        ("混合", "地图与声音", "同一轮调整路线和音效"),
    ]
    # Reuse the report's in-memory reducers. Each synthetic response contributes
    # exactly once to its own group and once to the grand total.
    whole = token_usage._bucket()
    groups = {key: token_usage._bucket() for key in (*names, None)}
    events, residual = [], Counter()
    for i in range(99):
        day = start.replace(month=9, day=1) + timedelta(days=i)
        slots = [
            ("map", 8 + i % 5, i % 9 < 5 or 39 <= i < 51),
            ("rain", 19 if i % 3 else 20, 13 <= i <= 82 and i % 7 < 4),
            ("bell", 14 + i % 4, i >= 28 and i % 10 < 6),
            (None, 21, i % 5 == 2),
        ]
        for j, (pid, hour, active) in enumerate(slots):
            if not active:
                continue
            root = f"sample-{i}-{j}"
            for k in range(2 + (i + j) % 5):
                child = pid is not None and k > 0 and (i + j) % 4 == 0
                thread = root + "-child" if child else root
                at = day.replace(hour=hour, minute=k * 9)
                amount = 2700 + (i * 4099 + j * 233 + k * 877) % 11320
                if i in (17, 42, 47, 60, 74, 81, 94):
                    amount *= 8
                output = amount // 12
                vector = (amount, amount - output, amount // 2, output, output // 3)
                for bucket in (whole, groups[pid]):
                    token_usage._add(bucket, root, thread, at, vector, True)
                if pid is None:
                    residual[i % len(clues)] += amount
                events.append(rhythms.Event(at, amount, thread, child, (root, "sample"), pid))

    stats = rhythms._summarize(sorted(events, key=lambda e: e.at), start, stop, names, set())
    projects = [dict(name=names.get(pid, "散步手记"), origin="project" if pid else "folder",
                     shared=False, **token_usage._finish(bucket)) for pid, bucket in groups.items()]
    associated = whole["total"] - groups[None]["total"]
    coverage = dict(indexed=True, project_count=len(names) + 1, active_project_count=len(names),
                    project_total=associated, direct_total=associated - whole["child_total"],
                    inherited_total=whole["child_total"], folder_total=groups[None]["total"],
                    unknown_total=0, unresolved_total=0, conflict_total=0, no_usage_projects=[sketch])
    tokens = dict(**period, **token_usage._finish(whole), projects=projects, coverage=coverage,
                  first=stats["first"], last=stats["last"], warnings=[])
    rows = [dict(name=name, method=method, total=residual[i], reason=reason)
            for i, (method, name, reason) in enumerate(clues)]
    report = dict(
        year=period["year"], offset=period["offset"], demo=True, source="演示数据 · 虚构的街角声音地图",
        title="听见一条街", intro="先听雨落在棚顶，再猜是哪一站",
        local_skills={"street-atlas": 36, "sound-editing": 29, "field-recording": 21,
                      "map-lettering": 15, "street-sketch": 12, "print-layout": 8, "bell-loop": 4},
        rhythms=dict(**period, **stats),
        reviewed=dict(rows=rows, missing=[dict(name=sketch, reason="工作目录中有一组独立的招牌原稿")]),
        echoes=dict(**period,
                    short=[dict(text="再来", count=24, exactCount=24, days=15, threads=17, run=3,
                                longerPrefixCount=9)],
                    long=[dict(text="保留这个，调整配色，让动效更自然", count=5, exactCount=5,
                               days=4, threads=4, run=2)]),
    )
    return report, tokens, None
