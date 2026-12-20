"""Count distinct Codex main sessions containing explicit skill read requests."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone, tzinfo
import json
import os
from pathlib import Path
import re
import shlex


_PATH = re.compile(r"(?:^|/)skills/(?:\.system/)?([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md$", re.I | re.ASCII)
_READ = {"get-content", "gc", "cat", "head", "tail", "more", "less", "type"}
# Only look in shell command arguments inside Codex's JS tool wrapper.
_CMD = re.compile(
    r"""(?:\b["']?cmd["']?\s*[:=]|\b(?:run|sh|ps|pwsh|shell|exec|runPS)\s*\("""
    r"""|\beval\(\s*load\([^)]*\)\s*\)\s*\()\s*(?P<raw>String\.raw)?"""
    r"""(?P<q>['"\x60])(?P<body>(?:\\.|(?!(?P=q))[^\\])*)(?P=q)""", re.S)


def _name(path):
    if not isinstance(path, str):
        return None
    path = path.replace("\\", "/")
    if any(c in path for c in "*?[]<>|\r\n\x00") or ".." in path.split("/"):
        return None
    if "://" in path or "$(" in path:
        return None
    match = _PATH.search(path)
    if match and len(match[1]) <= 64:
        return match[1].lower()


def _shell(source):
    """Read literal arguments only, without expanding variables or executing logs."""
    end = None
    for line in source.splitlines():
        if end:
            if line.lstrip().startswith(end):
                end = None
            continue
        if line.rstrip().endswith(("@'", '@"')):
            end = line.rstrip()[-1] + "@"
            continue
        if "skill.md" not in line.lower():
            continue
        lexer = shlex.shlex(line, posix=True, punctuation_chars=";&|(){}")
        lexer.escape = ""
        lexer.whitespace_split = True
        lexer.whitespace += ","
        try:
            tokens = list(lexer)
        except ValueError:
            continue
        command = None
        for token in tokens:
            if token and not token.strip(";&|(){}"):
                command = None
            elif command is None:
                command = token.lower()
            elif command in _READ and (skill := _name(token)):
                yield skill


def _calls(payload):
    name = str(payload.get("name", "")).split(".")[-1]
    args = payload.get("arguments", payload.get("input"))
    if name == "exec" and isinstance(args, str):
        for match in _CMD.finditer(args):
            start = args.rfind("\n", 0, match.start()) + 1
            if args[start:match.start()].lstrip().startswith("//"):
                continue
            body = match["body"]
            if not match["raw"]:
                body = re.sub(r"""\\([\\'"\x60nr])""",
                              lambda m: {"n": "\n", "r": "\r"}.get(m[1], m[1]), body)
            yield from _shell(body)
        return
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return
    if not isinstance(args, dict):
        return
    if name in ("read_file", "read_text_file", "read"):
        if skill := _name(args.get("path", args.get("file_path"))):
            yield skill
    if name in ("shell", "shell_command", "exec_command", "exec"):
        cmd = args.get("cmd", args.get("command"))
        if isinstance(cmd, list) and all(isinstance(v, str) for v in cmd):
            cmd = cmd[-1] if len(cmd) >= 3 and cmd[-2] in ("-c", "-lc", "-Command") else shlex.join(cmd)
        if isinstance(cmd, str):
            yield from _shell(cmd)


def _child(meta):
    src = meta.get("source")
    return (meta.get("parent_thread_id") or meta.get("thread_source") == "subagent"
            or src == "subagent" or isinstance(src, dict) and "subagent" in src)


def _linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def scan_sessions(path, year: int, tz: tzinfo, *, exclude_ids=(), before=None):
    """Only the provided directory is searched. No raw records or file names are returned."""
    from token_usage import open_events, MissingZstdError
    from media_index import local_path
    roots = [local_path(item) for item in (path if isinstance(path,list) else [path])]
    if any(not root.is_dir() or any(_linked(x) for x in [root, *root.parents]) for root in roots):
        raise ValueError("请指定本地 Codex sessions 目录")
    if before and before.tzinfo is None:
        raise ValueError("截止时间需包含时区")
    if tz is None:
        raise ValueError("请指定统计时区")
    datetime(year, 1, 1, tzinfo=tz)
    used, seen = defaultdict(set), set()
    files = skipped = 0
    def unreadable(_):
        nonlocal skipped
        skipped += 1

    for folder, dirs, names in (item for root in roots for item in os.walk(root, onerror=unreadable)):
        dirs[:] = sorted(d for d in dirs if not _linked(Path(folder, d)))
        for name in sorted(names):
            if not (name.startswith("rollout-") and name.endswith((".jsonl",".jsonl.zst"))):
                continue
            source = Path(folder, name)
            try:
                if _linked(source) or not source.is_file():
                    continue
                files += 1
                with open_events(source) as stream:
                    first = json.loads(next(stream, b""))
                    meta = first.get("payload")
                    if first.get("type") != "session_meta" or not isinstance(meta, dict):
                        skipped += 1
                        continue
                    sid = meta.get("id") or meta.get("session_id")
                    if not isinstance(sid, str) or not sid:
                        skipped += 1
                        continue
                    if _child(meta) or sid in exclude_ids:
                        continue
                    for line in stream:
                        # Discard texts and responses before decoding candidate tool calls.
                        header = line[:512]
                        if b'"response_item"' not in header:
                            continue
                        if b'"function_call"' not in header and b'"custom_tool_call"' not in header:
                            continue
                        if b"SKILL.md" not in line and b"skill.md" not in line:
                            continue
                        try:
                            row = json.loads(line)
                            p = row.get("payload")
                            if row.get("type") != "response_item" or not isinstance(p, dict):
                                continue
                            if p.get("type") not in ("function_call", "custom_tool_call"):
                                continue
                            stamp = datetime.fromisoformat(str(row.get("timestamp")).replace("Z", "+00:00"))
                            if stamp.tzinfo is None:
                                skipped += 1
                                continue
                            if (before and stamp >= before) or stamp.astimezone(tz).year != year:
                                continue
                            call_id = p.get("call_id")
                            if isinstance(call_id, str) and call_id:
                                if call_id in seen:
                                    continue
                                seen.add(call_id)
                            for skill in _calls(p):
                                used[sid].add(skill)
                        except (ValueError, OverflowError, AttributeError, RecursionError):
                            skipped += 1
            except MissingZstdError as exc:
                raise ValueError(str(exc)) from exc
            except (OSError, ValueError, AttributeError, RecursionError):
                skipped += 1
    warnings = []
    if not files:
        warnings.append("目录中没有可读取的 Codex 会话文件")
    if skipped:
        warnings.append(f"有 {skipped} 个文件或候选记录因格式、权限或时间戳问题跳过")
    counts = Counter(skill for group in used.values() for skill in group)
    ranks = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return {"skills": dict(ranks), "sessions": len(used), "warnings": warnings}


def main():
    cli = argparse.ArgumentParser(description="按主会话聚合技能文件读取请求，无法证明技能执行成功")
    cli.add_argument("--allow-local", action="store_true", required=True, help="仅在用户已允许读取本地技能用量时使用")
    cli.add_argument("--sessions", required=True, type=Path, action="append")
    cli.add_argument("--before", type=datetime.fromisoformat)
    cli.add_argument("--year", required=True, type=int)
    cli.add_argument("--offset", required=True, help="例如 +08:00 或 --offset=-05:00")
    cli.add_argument("--exclude-id", action="append", default=[])
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if not re.fullmatch(r"[+-](?:[01]\d|2[0-3]):[0-5]\d", args.offset):
        cli.error("时区偏移格式应为 ±HH:MM")
    hour, minute = map(int, args.offset[1:].split(":"))
    tz = timezone(timedelta(hours=hour, minutes=minute) * (1 if args.offset[0] == "+" else -1))
    try:
        result = scan_sessions(args.sessions, args.year, tz, exclude_ids=args.exclude_id, before=args.before)
        result.update(year=args.year, offset=args.offset)
        if args.out.suffix.lower() == ".jsonl":
            cli.error("请用独立的 JSON 文件保存统计结果")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except ValueError as err:
        cli.error(str(err))
    except OSError:
        cli.error("请检查年份、会话目录与输出文件权限")


if __name__ == "__main__":
    main()
