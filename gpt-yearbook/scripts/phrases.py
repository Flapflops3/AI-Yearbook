"""Optional, local-only whole-message statistics for the yearbook.

The CLI never prints conversation text. A dry run with --review-safe allows
inspection of repeated phrases assembled only from a small public vocabulary.
Pass only reviewed, non-identifying phrases with --quote for the final export.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
from statistics import median

from token_usage import _files, _time, _zone, open_events, MissingZstdError


_ENVELOPE = re.compile(
    rb'^\s*\{\s*(?:"timestamp"\s*:\s*"[^"]+"\s*,\s*)?'
    rb'(?:"ordinal"\s*:\s*\d+\s*,\s*)?'
    rb'"type"\s*:\s*"(response_item|event_msg)"\s*,\s*'
    rb'(?:"timestamp"\s*:\s*"[^"]+"\s*,\s*)?"payload"\s*:\s*\{\s*'
    rb'"type"\s*:\s*"(message|user_message)"\s*,')
_ROLE = re.compile(rb'(?:\s*"id"\s*:\s*(?:null|"[^"]*")\s*,)?\s*"role"\s*:\s*"user"')
_REQUEST = re.compile(r"^## My request(?: for Codex)?\s*:[ \t]*(?:\r?\n)?", re.M | re.I)
_IAB = re.compile(r"<in-app-browser-context\b[^>]*>.*?</in-app-browser-context>", re.S)
_IMAGE = re.compile(r"</?image(?:\s[^>]*)?>|<image\b[^>]*/>", re.I)
_AUTO = re.compile(
    r"^(\s*<|\s*#\s*AGENTS\.md|\s*#\s*Instructions for|\s*Message Type:\s*"
    r"(NEW_TASK|MESSAGE|FINAL_ANSWER)|\s*This is an automated|\s*Automation:|"
    r"\s*这是用户的\s*\S*Pilot\b.{0,60}(?:操作|作业|模式|客户端))", re.I)
_HAN = re.compile("[\u3400-\u9fff]")
_END = "。！？.,，!?；;"
# Conservative, compositional review list. No paths, handles, names, URLs,
# digits, code, arbitrary Latin words or free-text fields in a review file.
_WORDS = re.compile(
    r"(?:继续吧|继续|好的|可以|行|好|好吧|ok|OK|开始|来吧|做吧|执行|学习|这个|"
    r"帮我|请|试试|再|一遍|重新|一个|一下|看看|打开|测试|现在|这样|已经|完成|"
    r"怎么|为什么|意思|功能|效果|还|什么|有|吗|呢|能|不|要|没|给|和|去|用|的|"
    r"让|它|你|我|自己|更|先|后|再来|修改|调整|改进|优化|修复|检查|实现|添加|"
    r"删除|保留|设计|生成|做|作图|出图|页面|界面|字体|配色|按钮|动效|动画|视频|"
    r"图像|图片|中间帧|关键帧|过渡|连贯|自然|清晰|好看|流畅|简洁|[，,、 ])+")


def _reviewable(text):
    return bool(0 < len(text) <= 48 and _WORDS.fullmatch(text))


def _normalized(text):
    # Preserve internal punctuation, spaces, letter case and all other words.
    key = text.strip().rstrip(_END).rstrip()
    return key or text.strip()


def _user_text(payload):
    """Return a whole typed message, without machine-provided context."""
    if payload.get("type") == "user_message":
        value = payload.get("message")
    elif payload.get("type") == "message" and payload.get("role") == "user":
        meta = payload.get("internal_chat_message_metadata_passthrough") or {}
        kinds = meta.get("content_item_kinds") or []
        if kinds and "user.text" not in kinds:
            return None
        parts = []
        for i, part in enumerate(payload.get("content") or []):
            if part.get("type") != "input_text" or not isinstance(part.get("text"), str):
                continue
            if i < len(kinds) and kinds[i] != "user.text":
                continue
            parts.append(part["text"])
        value = "\n".join(parts)
    else:
        return None
    if not isinstance(value, str):
        return None
    value = _IAB.sub("", value)
    if value.lstrip().startswith("#") and _AUTO.match(value):
        return None
    if value.lstrip().startswith("#") and ("## My request" in value or value.lstrip().startswith(
            ("# Files mentioned by the user:", "# Context from my IDE setup:", "# Browser context:"))):
        mark = _REQUEST.search(value)
        if not mark:
            return None
        value = value[mark.end():]
    value = _IMAGE.sub("", value)
    if not value.strip() or _AUTO.match(value) or "<send_user_message_question_reply>" in value:
        return None
    return value


def _read(stream, excluded, warnings):
    first = json.loads(next(stream, b""))
    meta = first.get("payload")
    if first.get("type") != "session_meta" or not isinstance(meta, dict):
        raise ValueError
    sid = meta.get("id") or meta.get("session_id")
    if not isinstance(sid, str) or not sid:
        raise ValueError
    source = meta.get("source")
    if (sid in excluded or meta.get("parent_thread_id") or meta.get("thread_source") == "subagent"
            or source == "subagent" or isinstance(source, dict) and "subagent" in source):
        return None
    parent = meta.get("forked_from_id") or (meta.get("history_base") or {}).get("thread_id")
    if parent == sid:
        parent = None  # self history_base is a continuation of the same thread
    start = _time(meta.get("timestamp") or first.get("timestamp"))
    records, legacy = [], []
    for line in stream:
        header = _ENVELOPE.match(line[:512])
        if not header:
            continue
        modern = header[1] == b"response_item" and header[2] == b"message"
        if modern:
            if not _ROLE.match(line, header.end()):
                continue
        elif (header[1], header[2]) != (b"event_msg", b"user_message"):
            continue
        try:
            row = json.loads(line)
            payload = row["payload"]
            stamp = _time(row.get("timestamp"))
            if stamp is None:
                raise ValueError
            text = _user_text(payload)
            if text is None:
                continue
            if parent and start and stamp < start:
                continue
            ident = payload.get("id")
            (records if modern else legacy).append((stamp, ident if isinstance(ident, str) else None, text))
        except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
            warnings.add("部分消息格式或时间异常，已跳过")
    # Older writers may emit both streams. Never count the same request twice.
    return sid, parent, start, records or legacy


def _unique_threads(roots, excluded, warnings):
    threads = {}
    for path in _files(roots, warnings):
        if not path.name.startswith("rollout-") or not path.name.endswith((".jsonl", ".jsonl.zst")):
            continue
        try:
            with open_events(path) as stream:
                entry = _read(stream, excluded, warnings)
            if entry:
                sid, parent, start, messages = entry
                # Resuming a session can create multiple disjoint rollouts.
                # Retain all unique records, even in a short continuation.
                old_parent, old_start, merged = threads.get(sid, (None, None, {}))
                occurrence = Counter()
                for stamp, ident, text in messages:
                    occurrence[stamp, text] += 1
                    key = ident or (stamp, text, occurrence[stamp, text])
                    merged.setdefault(key, (stamp, ident, text))
                threads[sid] = (old_parent or parent, min(filter(None, (old_start, start)),
                                                          default=None), merged)
        except MissingZstdError:
            raise
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            warnings.add("部分会话文件无法读取，已跳过")
    for sid, (parent, start, merged) in threads.items():
        messages = sorted(merged.values(), key=lambda r: r[0])
        if parent in threads:
            # A fork may replay its parent's prefix with rewritten timestamps.
            # Compare only inherited rows; matching text alone is not evidence.
            source = threads[parent][2].values()
            ids = {ident for stamp, ident, _ in source if ident and (not start or stamp <= start)}
            seen = {(stamp, text) for stamp, _, text in source}
            messages = [(ts, ident, text) for ts, ident, text in messages
                        if ident not in ids and (ts, text) not in seen]
        yield sid, messages


def _streak(dates):
    best = run = 0
    prev = None
    for day in sorted(dates):
        run = run + 1 if prev and day == prev + timedelta(days=1) else 1
        prev, best = day, max(run, best)
    return best


def aggregate(roots, year, offset, *, allow_messages=False, before=None,
              exclude_ids=(), quotes=(), review_safe=False):
    if not allow_messages:
        raise PermissionError("需明确获准统计本地用户消息")
    zone = _zone(offset)
    year_start = datetime(year, 1, 1, tzinfo=zone)
    limit = _time(before) if before else None
    if before and not limit:
        raise ValueError("截止时间须为带时区的 ISO 8601 时间")
    approved = set(quotes)
    if any(not _reviewable(q) for q in approved):
        raise ValueError("原句不在安全词表内，已拒绝写入")
    warnings = set()
    totals, exact, runs, hours = Counter(), Counter(), Counter(), Counter()
    raw_forms = defaultdict(Counter)
    threads, days = defaultdict(set), defaultdict(set)
    dates, sessions, lengths = set(), set(), []
    for sid, records in _unique_threads(roots, set(exclude_ids), warnings):
        prev, run = None, 0
        for stamp, _, raw in records:
            local = stamp.astimezone(zone)
            if local < year_start or local.year != year or (limit and stamp >= limit):
                continue
            day, key = local.date(), _normalized(raw)
            lengths.append(len(raw.strip()))
            hours[local.hour] += 1
            dates.add(day)
            sessions.add(sid)
            totals[key] += 1
            # Codex appends a newline to many but not all user messages.
            exact[raw.strip()] += 1
            raw_forms[key][raw] += 1
            threads[key].add(sid)
            days[key].add(day)
            run = run + 1 if prev == key else 1
            runs[key] = max(runs[key], run)
            prev = key
    short, long = [], []
    for key, count in totals.most_common():
        if count < 2:
            break
        if key not in approved and not (review_safe and _reviewable(key)):
            continue
        # Quote only spellings that were actually sent, never a composite.
        if not exact[key]:
            continue
        bucket = long if len(_HAN.findall(key)) >= 10 else short
        longer = sum(n for text, n in totals.items() if text != key and text.startswith(key))
        bucket.append(dict(text=key, count=count, exactCount=exact[key], longerPrefixCount=longer,
                           rawExactCount=max(raw_forms[key].values()),
                           threads=len(threads[key]), days=len(days[key]), run=runs[key]))
    peak = max(sorted(hours), key=hours.get, default=None)
    return dict(year=year, offset=offset, before=before, messageCount=len(lengths),
                distinctCount=len(totals), onceCount=sum(n == 1 for n in totals.values()),
                threadCount=len(sessions), activeDays=len(dates),
                medianLength=median(lengths) if lengths else None, longestStreak=_streak(dates),
                peakHour=peak, peakHourCount=hours[peak], short=short, long=long,
                warnings=sorted(warnings))


def main():
    parser = argparse.ArgumentParser(description="在本机统计经授权的 Codex 用户整条消息")
    parser.add_argument("--allow-messages", action="store_true", required=True,
                        help="仅用户同意统计全部本地 Codex 用户消息后指定")
    parser.add_argument("--sessions", action="append", required=True, type=Path)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--offset", required=True)
    parser.add_argument("--before")
    parser.add_argument("--exclude-id", action="append", default=[])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--review-safe", action="store_true", help="仅供本地审核安全词表内的重复原句")
    group.add_argument("--quote", action="append", default=[], help="逐条给出已审阅、无敏感信息的原句")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.suffix.lower() != ".json":
        parser.error("请指定独立的本地 JSON 文件")
    try:
        result = aggregate(args.sessions, args.year, args.offset, allow_messages=args.allow_messages,
                           before=args.before, exclude_ids=args.exclude_id, review_safe=args.review_safe,
                           quotes=args.quote)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except MissingZstdError:
        parser.error("请先启用 Zstandard 解码以涵盖压缩记录")
    except OSError:
        parser.error("本地会话或输出文件无法访问")
    except ValueError as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
