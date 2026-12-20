"""Anonymous activity statistics for explicitly authorized Codex response meters.

Dates and hours refer to meter timestamps, not human focus time. Each task
groups the same root turn, not every turn in the same session. Child counts
indicate distinct contributing threads, not simultaneous running processes.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import NamedTuple

if __package__:
    from . import token_usage as meter
else:
    import token_usage as meter


class Event(NamedTuple):
    at: datetime
    total: int
    thread: str
    child: bool
    task: tuple | None
    project: str | None


def _ident(val):
    return val if isinstance(val, str) and val.strip() else None


def _read(stream, warnings):
    """Only decode a meter record after confirming its physical envelope."""
    meta, responses = {}, []
    for line in stream:
        line = line.removeprefix(b"\xef\xbb\xbf")
        head = meter._HEADER.match(line[:512])
        if not head:
            continue
        if head[2] == b"session_meta" and not meta:
            # Extract only the three identifiers needed for parent resolution.
            for field in meter._META.finditer(line, head.end()):
                if field[1] in (b"id", b"parent_thread_id", b"session_id"):
                    meta.setdefault(field[1].decode(), _ident(json.loads(field[2])))
            meta["seen"] = True
        elif head[2] == b"token_usage_record":
            try:
                row = json.loads(line)
                payload = row["payload"]
                stamp = meter._time(row.get("timestamp"))
                amount = meter._vector(payload.get("usage"))
                rid = _ident(payload.get("response_id"))
                if not stamp or not amount or not rid:
                    raise ValueError
                responses.append((_ident(payload.get("thread_id")), rid, stamp, amount[0],
                                  _ident(payload.get("root_turn_id")), _ident(payload.get("turn_id"))))
            except (ValueError, AttributeError, KeyError, TypeError, RecursionError):
                warnings.add("已跳过格式或时间戳异常的响应记录")
    return meta, responses


def _load(roots, start, stop, state, excluded, warnings):
    projects, links = meter._load_state(state, stop) if state is not None else ({}, {})
    threads, unique = {}, {}
    for path in meter._files(roots, warnings):
        try:
            with meter.open_events(path) as stream:
                meta, responses = _read(stream, warnings)
        except meter.MissingZstdError as exc:
            raise ValueError(str(exc)) from None
        except (OSError, ValueError, RecursionError):
            warnings.add("部分响应统计文件无法读取")
            continue
        fallback = meta.get("id") or meta.get("session_id")
        if fallback:
            threads.setdefault(fallback, meta)
        for tid, rid, stamp, total, root_turn, turn in responses:
            key = (tid or fallback, rid)
            if not key[0]:
                warnings.add("部分记录缺少线程标识")
                continue
            # Copies in archived files or inherited history count only once.
            if key not in unique or stamp < unique[key][0]:
                unique[key] = stamp, total, root_turn, turn

    by_thread, result = {}, []
    for (tid, _), (stamp, total, root_turn, turn) in unique.items():
        if not total or not start <= stamp < stop:
            continue
        if tid not in by_thread:
            path, node = [], tid
            while node and node not in path:
                path.append(node)
                meta = threads.get(node, {})
                node = meta.get("parent_thread_id") or meta.get("session_id")
            session = threads.get(tid, {}).get("session_id")
            if session and session not in path:
                path.append(session)
            project, _ = meter._owner(tid, threads, links, projects)
            by_thread[tid] = (path[-1], project, bool(excluded.intersection(path)))
        root, project, skip = by_thread[tid]
        if skip:
            continue
        # A child's local turn without a root identifier cannot identify the task.
        turn_id = root_turn or (turn if tid == root else None)
        task = (root, turn_id) if turn_id else None
        result.append(Event(stamp.astimezone(start.tzinfo), total, tid, tid != root, task, project))
    return sorted(result, key=lambda e: e.at), projects


def _basic(events):
    return dict(total=sum(e.total for e in events), responses=len(events),
                days=len({e.at.date() for e in events}))


def _detail(events, names):
    owners = {e.project for e in events}
    project = names.get(next(iter(owners))) if len(owners) == 1 else None
    return dict(**_basic(events), children=len({e.thread for e in events if e.child}),
                child_total=sum(e.total for e in events if e.child), project=project)


def _windows(events, start, stop, projects):
    """Maximize either total tokens or number of responses in [t,t+1h)."""
    width = min(stop - start, timedelta(hours=1))
    last = stop - width
    right, amount, best = 0, 0, [None, None]
    for left, ev in enumerate(events):
        a = min(ev.at, last)
        b = a + width
        while right < len(events) and events[right].at < b:
            amount += events[right].total
            right += 1
        for i, value in enumerate((amount, right-left)):
            if best[i] is None or value > best[i][0]:
                best[i] = value, left, right, a, b
        if a == last:
            break
        amount -= ev.total
    return [dict(start=a.isoformat(), end=b.isoformat(), **_detail(events[l:r], projects))
            for _, l, r, a, b in best]


def _task(events, projects):
    if not events:
        return None
    return dict(start=events[0].at.isoformat(), last=events[-1].at.isoformat(),
                **_detail(events, projects))


def _summarize(events, start, stop, projects, warnings):
    if not events:
        raise ValueError("没有可核实的逐响应记录，不能生成活动节奏统计")
    cells, hours, weekdays = defaultdict(list), defaultdict(list), defaultdict(list)
    days, turns = defaultdict(list), defaultdict(list)
    for event in events:
        day, hour, weekday = event.at.date(), event.at.hour, event.at.weekday()
        cells[weekday, hour].append(event)
        hours[hour].append(event)
        weekdays[weekday].append(event)
        days[day].append(event)
        if event.task:
            turns[event.task].append(event)
    hourly = [_basic(hours[h]) for h in range(24)]
    weekly = [_basic(weekdays[w]) for w in range(7)]
    grid = [[_basic(cells[w, h]) for h in range(24)] for w in range(7)]
    peak = max(range(24), key=lambda i: hourly[i]["total"])
    frequent = max(range(24), key=lambda i: (hourly[i]["days"], hourly[i]["responses"]))
    daily = {d: dict(date=d.isoformat(), **_detail(v, projects)) for d, v in days.items()}
    rolling, busiest = _windows(events, start, stop, projects)
    largest = max(turns.values(), key=lambda v: sum(e.total for e in v), default=None)
    assisted = [rows for rows in turns.values() if any(e.child for e in rows)]
    team = max(assisted, key=lambda v: (len({e.thread for e in v if e.child}),
                                        sum(e.total for e in v)), default=None)
    unknown = sum(e.total for e in events if e.task is None)
    if unknown:
        warnings.add("部分响应无法归到根轮次，未计入单任务统计")
    # Do not infer overlapping execution from response timestamps.
    top = sorted(daily.values(), key=lambda d: -d["total"])[:7]
    distinct = max(days, key=lambda d: len({e.project for e in days[d] if e.project}))
    mix = len({e.project for e in days[distinct] if e.project})
    return dict(total=sum(e.total for e in events), responses=len(events), active_days=len(days),
                first=min(days).isoformat(), last=max(days).isoformat(),
                child_total=sum(e.total for e in events if e.child),
                children=len({e.thread for e in events if e.child}),
                grid=grid, hours=hourly, weekdays=weekly, peak_hour=peak, frequent_hour=frequent,
                peak_day=top[0], top_days=top,
                team_day=max(daily.values(), key=lambda d: d["children"]),
                mix_day=dict(date=distinct.isoformat(), projects=mix) if mix else None,
                rolling_hour=rolling, busiest_hour=busiest,
                tasks=len(turns), ungrouped_total=unknown,
                team_tasks=len(assisted),
                team_task_total=sum(e.total for rows in assisted for e in rows),
                peak_task=_task(largest, projects), team_task=_task(team, projects),
                warnings=sorted(warnings))


def aggregate(roots, year, offset, *, allow_local=False, exclude_ids=(), before=None, state=None,
              expected_total=None):
    if allow_local is not True:
        raise PermissionError("请先取得读取本地用量与项目归属的许可")
    zone = meter._zone(offset)
    if not 1 <= year < 9999:
        raise ValueError("年份超出范围")
    start, stop = datetime(year, 1, 1, tzinfo=zone), datetime(year+1, 1, 1, tzinfo=zone)
    if before:
        cutoff = meter._time(before)
        if not cutoff or cutoff <= start:
            raise ValueError("须提供带时区并晚于年初的截止时间")
        stop = min(stop, cutoff.astimezone(zone))
    warnings = set()
    events, projects = _load(roots, start, stop, state, set(exclude_ids), warnings)
    result = _summarize(events, start, stop, projects, warnings)
    if expected_total is not None and result["total"] != expected_total:
        raise ValueError("逐响应总量与主报表不一致，请检查归档、截止范围和旧版快照")
    return dict(year=year, offset=offset, before=before, **result)


def main():
    parser = argparse.ArgumentParser(description="按本地逐响应计量记录汇总活动时段与任务分工")
    parser.add_argument("--sessions", type=Path, action="append", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--offset", required=True)
    parser.add_argument("--before")
    parser.add_argument("--state", type=Path)
    parser.add_argument("--exclude-id", action="append", default=[])
    parser.add_argument("--expected-total", type=int)
    parser.add_argument("--allow-local", action="store_true", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".json" or args.out.is_symlink():
            raise ValueError("请用单独的本地 JSON 文件存放统计")
        result = aggregate(args.sessions, args.year, args.offset, allow_local=args.allow_local,
                           exclude_ids=args.exclude_id, before=args.before, state=args.state,
                           expected_total=args.expected_total)
        for message in result["warnings"]:
            print(message)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    except ValueError as exc:
        parser.error(str(exc))
    except OSError:
        parser.error("请检查允许访问的目录与汇总文件位置")


if __name__ == "__main__":
    main()
