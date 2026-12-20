"""Local, opt-in anonymized evidence for human review. Never assign projects."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3

import token_usage as u


# Only the labels on the left can be exported. No matched text or free-form labels.
RULES = {label: re.compile(pattern, re.I) for label, pattern in {
    "语言学习": r"\bJLPT\b|日语|日本語|语法|听力|真题|备考|背单词",
    "音乐创作": r"哼唱|音高|五线谱|旋律|编曲|作曲|\bMIDI\b",
    "音乐播放": r"播放器|唱片机|专辑|播放列表|Apple Music",
    "三维制作": r"三维|3D\s*建模|建模|捏脸|面部动画|Blender",
    "棋类研究": r"\bchess\b|国际象棋|棋谱|棋盘|棋局|围棋",
    "产品设计": r"界面|交互设计|组件库|\bUI\b|视觉规范",
    "视觉创作": r"海报|插画|封面|调色|配色|字体|键盘皮肤",
    "影像制作": r"剪辑|分镜|动效|视频|动画|转场",
    "开发工具": r"编程|调试|报错|插件|脚本|终端|浏览器扩展|GitHub",
    "研究写作": r"论文|文献|研究报告|调研|写作|文案",
    "运营推广": r"运营|营销|竞品分析|小红书|推广",
    "资讯整理": r"新闻|日报|周报|资讯",
    "游戏制作": r"游戏|模组|关卡|玩法",
    "数据分析": r"数据分析|可视化|统计|回测|股票|交易策略",
}.items()}
# Identify only approved message roles before decoding their JSON. Avoid decoding
# tools, injected context, hidden reasoning and all other participants.
MESSAGE = re.compile(
    rb'^\s*\{\s*"timestamp"\s*:\s*"([^"]+)"\s*,\s*(?:"ordinal"\s*:\s*\d+\s*,\s*)?'
    rb'"type"\s*:\s*"response_item"\s*,\s*"payload"\s*:\s*\{\s*'
    rb'"type"\s*:\s*"message"\s*,\s*(?:"id"\s*:\s*(?:null|"[^"]*")\s*,\s*)?'
    rb'"role"\s*:\s*"(user|assistant)"')
EVENT = re.compile(rb'"type"\s*:\s*"(task_started|task_complete|turn_aborted|user_message)"')
TURN = re.compile(rb'(?<!\\)"turn_id"\s*:\s*("(?:[^"\\]|\\.)*")')
MISMATCH = "逐响应计量、项目归属或范围不一致，已停止复核"


def tags(text):
    if not isinstance(text, str):
        return set()
    text = text.split("## My request:")[-1].strip()
    if text.startswith(("# AGENTS.md", "<", "[AUTOMATION", "You are ")):
        return set()
    return {label for label, rule in RULES.items() if rule.search(text)}


def scan(path, selected, role, year, zone, end, start):
    """Write labels only to the already metered turns of a verified root."""
    current = None
    with u.open_events(path) as stream:
        for line in stream:
            head = line[:512]
            h = u._HEADER.match(head)
            event = None
            if h and h[2] in (b"event_msg", b"turn_context"):
                if h[2] == b"event_msg":
                    match = EVENT.match(head, h.end())
                    if not match:
                        continue
                    event = match[1]
                stamp = u._time((h[1] or h[3] or b"").decode())
            elif current in selected and (message := MESSAGE.match(head)) and message[2] == role.encode():
                stamp = u._time(message[1].decode())
            else:
                continue
            if not stamp or (start and stamp < start) or stamp >= end or stamp.astimezone(zone).year != year:
                continue
            if h and event != b"user_message":
                turn = TURN.search(line)
                current = json.loads(turn[1]) if turn and event in (None, b"task_started") else None
                continue
            if event == b"user_message" and role != "user":
                continue
            if current not in selected:
                continue
            p = json.loads(line)["payload"]
            if p.get("turn_id") and p["turn_id"] != current:
                continue
            dest = selected[current][role]
            if event == b"user_message":
                dest.update(tags(p.get("message")))
            elif p.get("role") == role and p.get("type") == "message":
                kind = "input_text" if role == "user" else "output_text"
                for block in p.get("content", []):
                    if block.get("type") == kind:
                        dest.update(tags(block.get("text")))


def review(roots, state, usage, *, allow_unassigned=False, allow_assistant=False, exclude_ids=()):
    if not allow_unassigned:
        raise PermissionError("需要用户明确授权复核未关联主会话")
    if not u._local_path(usage) or not Path(usage).is_file():
        raise ValueError("需要本地用量汇总")
    report = json.loads(Path(usage).read_text(encoding="utf-8"))
    c = report["coverage"]
    year, zone = report["year"], u._zone(report["offset"])
    limit = u._time(report.get("before"))
    if not limit or not c["indexed"] or not report["responses"]:
        raise ValueError("需要已指定截止时间、项目索引和逐响应计量的用量汇总")
    end = min(limit, datetime(year + 1, 1, 1, tzinfo=zone))
    projects, links = u._load_state(state, end)
    with closing(sqlite3.connect(Path(state).absolute().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        unassigned = {r[0] for r in db.execute(
            "SELECT id FROM threads WHERE project_id IS NULL OR project_id=''")}

    # Pass one is accounting only, including all projects for reconciliation.
    meta, records, paths = {}, {}, defaultdict(list)
    excluded, warnings = set(exclude_ids), set()
    for path in u._files(roots, warnings):
        with u.open_events(path) as stream:
            m = u._read([next(stream, b"")], warnings)[0]
            tid = m.get("id") or m.get("session_id")
            if not tid:
                raise ValueError(MISMATCH)
            meta.setdefault(tid, m)
            paths[tid].append((path, m.get("start")))
            for line in stream:
                if b'"token_usage_record"' not in line[:180]:
                    continue
                h = u._HEADER.match(line[:512])
                if not h or h[2] != b"token_usage_record":
                    continue
                row = json.loads(line)
                stamp, p = u._time(row["timestamp"]), row["payload"]
                if not stamp or not p.get("response_id") or not (amount := u._vector(p.get("usage"))):
                    raise ValueError(MISMATCH)
                key = p.get("thread_id") or tid, p["response_id"]
                if key not in records or records[key][0] > stamp:
                    records[key] = stamp, p.get("turn_id"), p.get("root_turn_id"), amount[0]
    if warnings:
        raise ValueError(MISMATCH)

    def lineage(tid):
        group = meta.get(tid, {}).get("session_id")
        chain = []
        while tid and tid not in chain:
            chain.append(tid)
            m = meta.get(tid, {})
            tid = m.get("parent_thread_id") or m.get("session_id")
        if group and group not in chain:
            chain.append(group)
        return chain

    groups, daily = defaultdict(dict), Counter()
    total = confirmed = child = count = 0
    for (tid, _), (stamp, turn, root_turn, n) in records.items():
        chain = lineage(tid)
        local = stamp.astimezone(zone)
        if not n or stamp >= end or local.year != year or excluded.intersection(chain):
            continue
        root = chain[-1]
        daily[local.date().isoformat()] += n
        total += n
        count += 1
        if root != tid:
            child += n
        if u._owner(tid, meta, links, projects)[0]:
            confirmed += n
            continue
        key = root_turn or (turn if root == tid else None)
        if (not key or root not in unassigned or root not in paths or
                any(node in links for node in chain) or meta[root].get("parent_thread_id")):
            raise ValueError(MISMATCH)
        entry = groups[root].setdefault(key, dict(time=local, total=0, child=0, user=set(), assistant=set()))
        entry["time"] = min(entry["time"], local)
        entry["total"] += n
        if root != tid:
            entry["child"] += n

    pending = c["folder_total"] + c["unknown_total"]
    if (total != report["total"] or confirmed != c["project_total"] or confirmed + pending != total
            or count != report["responses"] or child != report["child_total"] or daily != report["daily"]
            or sum(p["total"] for p in report["projects"] if p["origin"] == "project") != confirmed
            or sum(t["total"] for group in groups.values() for t in group.values()) != pending):
        raise ValueError(MISMATCH)

    # Only now may the verified, unassigned root files be read for topic labels.
    sessions = []
    for number, (root, turns) in enumerate(sorted(groups.items(), key=lambda pair:
            (-sum(t["total"] for t in pair[1].values()), pair[0])), 1):
        for path, start in paths[root]:
            scan(path, turns, "user", year, zone, end, start)
        if allow_assistant:
            fallback = {k: v for k, v in turns.items() if not v["user"]}
            if fallback:
                for path, start in paths[root]:
                    scan(path, fallback, "assistant", year, zone, end, start)
        rows = []
        for i, t in enumerate(sorted(turns.values(), key=lambda t: t["time"]), 1):
            rows.append(dict(turn=i, time=t["time"].isoformat(timespec="minutes"),
                             total=t["total"], child=t["child"], user=sorted(t["user"]),
                             assistant=sorted(t["assistant"])))
        sessions.append(dict(session=number, total=sum(t["total"] for t in rows), turns=rows))
    return dict(total=total, project_total=confirmed, unassigned_total=pending, sessions=sessions)


def main():
    parser = argparse.ArgumentParser(description="仅在授权后复核未关联主会话的主题线索")
    parser.add_argument("--allow-unassigned", action="store_true", required=True)
    parser.add_argument("--allow-assistant", action="store_true")
    parser.add_argument("--sessions", type=Path, action="append", required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--usage", type=Path, required=True)
    parser.add_argument("--exclude-id", action="append", default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.out.suffix.lower() != ".json" or not u._local_path(args.out.parent)
            or args.out.exists() or args.out.is_symlink()):
        parser.error("请在已存在的本地私有目录中指定新的 JSON 文件")
    try:
        data = review(args.sessions, args.state, args.usage, allow_unassigned=args.allow_unassigned,
                      allow_assistant=args.allow_assistant, exclude_ids=args.exclude_id)
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
    except (OSError, ValueError, sqlite3.Error, TypeError, KeyError, AttributeError, OverflowError):
        parser.error("复核中止，请核对逐响应计量、解压支持、项目索引、截止时间与排除范围")


if __name__ == "__main__":
    main()
