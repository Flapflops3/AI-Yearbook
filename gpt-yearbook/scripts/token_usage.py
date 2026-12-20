"""Local Codex token counters. No chat text, paths, identifiers or raw logs in the result."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import posixpath
import re
import sqlite3


# Whitelist the physical envelope BEFORE decoding anything. A discussion containing
# the words "token_count" or even an escaped copy of a rollout is never a candidate.
_HEADER = re.compile(
    rb'^\s*\{\s*(?:"timestamp"\s*:\s*"([^"]+)"\s*,\s*)?'
    rb'(?:"ordinal"\s*:\s*\d+\s*,\s*)?'
    rb'"type"\s*:\s*"(session_meta|turn_context|event_msg|token_usage_record)"\s*,\s*'
    rb'(?:"timestamp"\s*:\s*"([^"]+)"\s*,\s*)?"payload"\s*:\s*\{\s*')
_COUNT = re.compile(rb'"type"\s*:\s*"token_count"\s*[,}]')
_META = re.compile(
    rb'(?<!\\)"(id|session_id|parent_thread_id|forked_from_id|cwd|timestamp)"\s*:\s*'
    rb'("(?:[^"\\]|\\.)*")')
_CWD = re.compile(rb'(?<!\\)"cwd"\s*:\s*("(?:[^"\\]|\\.)*")')
_KEYS = ("total", "input", "cached", "output", "reasoning")
_FIELDS = ("total_tokens", "input_tokens", "cached_input_tokens",
           "output_tokens", "reasoning_output_tokens")
_ZERO = (0,) * len(_KEYS)


def _time(value):
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return stamp if stamp.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def _zone(offset):
    if not re.fullmatch(r"[+-](?:0\d|1\d|2[0-3]):[0-5]\d", offset):
        raise ValueError("请按 ±HH:MM 指定时区")
    delta = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return timezone(-delta if offset[0] == "-" else delta)


def _vector(data):
    if not isinstance(data, dict):
        return None
    values = [data.get(field) for field in _FIELDS]
    if any(n is not None and (type(n) is not int or n < 0) for n in values):
        return None
    if values[0] is None:
        if values[1] is None or values[3] is None:
            return None
        values[0] = values[1] + values[3]
    return tuple(values)


def _linked(path):
    try:
        return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)
    except OSError:
        return True


class MissingZstdError(OSError):
    """The optional decoder is only required by compressed Codex rollouts."""


def _local_path(path):
    # Do not dereference a link or touch a UNC share to determine its type.
    path = Path(path)
    if str(path).replace("\\", "/").startswith("//") or re.match(
            r"^[a-zA-Z][a-zA-Z0-9+.-]+:", str(path)):
        return False
    path = path.absolute()
    if os.name == "nt":
        import ctypes
        if path.drive.startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 4:
            return False
    return not any(_linked(p) for p in (*reversed(path.parents), path))


@contextmanager
def open_events(path):
    """Yield binary JSONL lines from a local plain or Zstandard rollout in memory."""
    path = Path(path)
    if not _local_path(path) or not path.is_file() or path.suffix not in (".jsonl", ".zst"):
        raise OSError("仅支持本地无链接的 Codex 会话文件")
    with path.open("rb") as raw:
        if path.suffix != ".zst":
            yield raw
            return
        try:
            from compression import zstd
        except ImportError:
            try:
                import zstandard as zstd
            except ImportError:
                raise MissingZstdError("压缩日志需要 Python 3.14 或 zstandard") from None
            decoder = zstd.ZstdDecompressor()
            stream = io.BufferedReader(decoder.stream_reader(raw, read_across_frames=True, closefd=False))
        else:
            stream = zstd.ZstdFile(raw, "rb")
        try:
            with stream:
                yield stream
        except (zstd.ZstdError, EOFError) as exc:
            raise OSError("无法读取压缩用量记录") from exc


def _files(roots, warnings):
    # Bound traversal to the specifically authorized local directories.
    seen = set()
    for root in map(Path, roots):
        if not _local_path(root) or not root.is_dir():
            warnings.add("部分会话目录不存在或无法读取")
            continue
        for folder, dirs, files in os.walk(
                root, onerror=lambda _: warnings.add("部分会话目录无法读取")):
            dirs[:] = sorted(d for d in dirs if not _linked(Path(folder, d)))
            for name in sorted(files):
                if not name.endswith((".jsonl", ".zst")):
                    continue
                path = Path(folder, name)
                if path not in seen and not _linked(path) and path.is_file():
                    seen.add(path)
                    yield path


def _read(stream, warnings):
    meta, snapshots, responses = {}, [], []
    fallback = None
    for line in stream:
        line = line.removeprefix(b"\xef\xbb\xbf")
        h = _HEADER.match(line[:512])
        if not h:
            continue
        kind = h[2]
        if kind == b"event_msg" and not _COUNT.match(line, h.end()):
            continue
        try:
            if kind == b"session_meta":
                # Inherited history may contain more metadata. Only the first
                # envelope identifies this file. Do not decode base instructions.
                if not meta:
                    for field in _META.finditer(line, h.end()):
                        meta.setdefault(field[1].decode(), json.loads(field[2]))
                    meta["start"] = _time(meta.get("timestamp") or (h[1] or h[3] or b"").decode())
                    history = re.search(rb'(?<!\\)"history_base"\s*:\s*\{([^}]*)', line)
                    if history and (base := re.search(rb'"thread_id"\s*:\s*"([^"]+)"', history[1])):
                        meta["base_thread"] = base[1].decode()
                    meta["inherited"] = bool(meta.get("forked_from_id") or history)
                continue
            if kind == b"turn_context":
                if not fallback and not meta.get("cwd") and (match := _CWD.search(line, h.end())):
                    fallback = json.loads(match[1])
                continue
            row = json.loads(line)
            stamp, payload = _time(row.get("timestamp")), row.get("payload")
            if not isinstance(payload, dict):
                raise ValueError
            if kind == b"token_usage_record":
                amount = _vector(payload.get("usage"))
                rid = payload.get("response_id")
                owner = payload.get("thread_id")
                if not (amount and stamp and isinstance(rid, str) and rid):
                    raise ValueError
                responses.append((owner if isinstance(owner, str) else None, rid, stamp, amount))
            elif payload.get("type") == "token_count":
                info = payload.get("info")
                if info is None:  # rate limit only
                    continue
                total = _vector(info.get("total_token_usage"))
                last = _vector(info.get("last_token_usage"))
                if total is None:
                    warnings.add("部分旧记录缺少累计值，无法可靠去重，已跳过")
                    continue
                snapshots.append((stamp, total, last))
        except (ValueError, AttributeError, OverflowError, RecursionError):
            warnings.add("已跳过格式或时间戳异常的用量记录")
    if not meta.get("cwd"):
        meta["cwd"] = fallback
    return meta, snapshots, responses


def _legacy(meta, snapshots, warnings, parent, zone):
    """Difference in physical order, including dates outside the target year."""
    previous = _ZERO
    initial = True
    start = meta.get("start")
    # A copied prefix can have new write timestamps in the child's file. Compare
    # complete vectors only at the beginning, and only against its known origin.
    inherited = {values for stamp, values, _ in parent
                 if not start or (stamp and stamp <= start)}
    copying = True
    for stamp, current, last in snapshots:
        prior, previous = previous, current
        if not stamp:
            warnings.add("缺少时间戳的旧快照只用于后续差分")
            initial = False
            continue
        if (start and stamp < start) or (copying and current in inherited):
            # A fork can contain a copy of the parent's prior usage events.
            initial = False
            continue
        if current[0] == prior[0]:
            continue
        copying = False
        if current[0] < prior[0]:
            warnings.add("部分旧计数器回退，已重新建立基线")
            initial = True
        missing_prefix = start and start.astimezone(zone).year < stamp.astimezone(zone).year
        if initial and (meta.get("inherited") or current[0] < prior[0] or missing_prefix):
            # No local prefix but an inherited counter. Never sum repeated last
            # values. At the first boundary only use a validated last increment.
            delta = last if last and all(
                a is None or b is None or a <= b for a, b in zip(last, current)
            ) and (None in (last[1], last[3]) or last[1] + last[3] == last[0]) else None
            warnings.add("部分旧线程首条累计值含继承或缺失历史，仅统计可辨认的增量")
        else:
            delta = tuple(a - b if a is not None and b is not None and a >= b else None
                          for a, b in zip(current, prior))
        initial = False
        if delta and delta[0]:
            yield stamp, delta


def _project(cwd):
    if not isinstance(cwd, str) or not cwd.strip():
        return "", None
    win = "\\" in cwd or re.match(r"^[A-Za-z]:", cwd)
    cwd = posixpath.normpath(cwd.replace("\\", "/").removeprefix("//?/"))
    if re.fullmatch(r"(?:[A-Za-z]:)?/?(?:users|home)(?:/[^/]+)?|/root|[A-Za-z]:|[/~.]+", cwd, re.I):
        return "", None
    parts = cwd.split("/")
    for i in range(2, len(parts)):
        if parts[i - 2].casefold() == "codex" and re.fullmatch(r"\d{4}-\d\d-\d\d", parts[i - 1]):
            parts = parts[:i + 1]
            break
    key = "/".join(parts)
    return key.casefold() if win else key, parts[-1]


def _labels(projects):
    counts = Counter(projects.values())
    names, used = {}, set()
    for key, label in sorted(projects.items()):
        if label and counts[label] > 1:
            match = re.search(r"/(\d{4}-\d\d-\d\d)/[^/]+$", key)
            if match and not label.endswith(match[1]):
                label += " · " + match[1]
        label = re.sub(r"[\x00-\x1f\x7f]", "", label or "")[:80].strip() or "未归属项目"
        name = label
        n = 1
        while name in used:
            n += 1
            name = f"{label} · {n}"
        names[key] = name
        used.add(name)
    return names


def _safe_name(value, fallback):
    if not isinstance(value, str):
        return fallback
    value = re.sub(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", value).strip()
    if not value or re.search(
            r"[/\\@<>]|^([a-z]:|https?[-:])|\d{8}|[a-f0-9]{8}-[a-f0-9]{4}-|"
            r"[a-f0-9]{24,}|(?:^|[-_])(?:api[-_]?key|sk|token)[-_]", value, re.I):
        return fallback
    return value[:80]


def _load_state(state, limit):
    """Read the explicitly authorized local project index. Never use its token counters."""
    path = Path(state)
    if not _local_path(path) or not path.is_file():
        raise ValueError("项目索引须为本地无链接的 Codex SQLite 文件")
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = path.with_name(path.name + suffix)
        if sidecar.is_symlink() or (sidecar.exists() and _linked(sidecar)):
            raise ValueError("项目索引的附属文件不可为链接")
    projects, links = {}, {}
    try:
        with closing(sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            tables = {r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('threads','projects')")}
            if tables != {"threads", "projects"}:
                raise ValueError("项目索引缺少所需表，请检查版本或省略 --state")

            def query(table, fields):
                sql = f"SELECT {fields} FROM {table}"
                columns = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
                if limit and "created_at_ms" in columns:
                    sql += " WHERE created_at_ms IS NULL OR created_at_ms < ?"
                    return db.execute(sql, (int(limit.timestamp() * 1000),))
                return db.execute(sql)

            for pid, name in query("projects", "id, name"):
                if pid:
                    projects[str(pid)] = _safe_name(name, "已登记项目")
            for tid, pid in query("threads", "id, project_id"):
                if tid and pid:
                    links[str(tid)] = str(pid)
    except sqlite3.Error:
        raise ValueError("无法只读查询项目索引，请检查文件及 Codex 版本") from None
    return projects, links


def _owner(thread, threads, links, projects):
    """Use a direct ID or a consistent explicit parent chain, never a path or a fork."""
    if thread in links:
        pid = links[thread]
        return (pid, "direct") if pid in projects else (None, "unresolved")
    current = thread
    visited, ancestors = {thread}, set()
    group = threads.get(thread, {}).get("session_id")
    while parent := threads.get(current, {}).get("parent_thread_id"):
        if parent in visited:
            return None, "conflict"
        visited.add(parent)
        current = parent
        if current in links:
            ancestors.add(links[current])
    if len(ancestors) > 1 or (ancestors and group and group != current):
        return None, "conflict"
    if ancestors:
        pid = next(iter(ancestors))
        return (pid, "inherited") if pid in projects else (None, "unresolved")
    return None, "unassigned"


def _bucket():
    return dict.fromkeys(_KEYS, 0) | dict(monthly=[0] * 12, sessions=set(), threads=set(),
                                          responses=0, child_total=0, daily=Counter())


def _add(bucket, root, thread, stamp, amount, modern):
    bucket["sessions"].add(root)
    bucket["threads"].add(thread)
    bucket["monthly"][stamp.month - 1] += amount[0]
    bucket["daily"][stamp.date().isoformat()] += amount[0]
    bucket["responses"] += int(modern)
    if thread != root:
        bucket["child_total"] += amount[0]
    for field, value in zip(_KEYS, amount):
        bucket[field] = None if value is None or bucket[field] is None else bucket[field] + value


def _finish(bucket):
    for key in ("sessions", "threads"):
        bucket[key] = len(bucket[key])
    bucket["daily"] = dict(sorted(bucket["daily"].items()))
    return bucket


def aggregate(roots, year, offset, *, allow_local=False, exclude_ids=(), before=None, state=None):
    if not allow_local:
        raise PermissionError("请先征得用户对本地 Codex 用量与项目归属的读取许可")
    zone = _zone(offset)
    if not 1 <= year <= 9999:
        raise ValueError("年份无效")
    limit = _time(before) if before else None
    if before and not limit:
        raise ValueError("截止时间须包含日期、时间与时区")
    cutoff = datetime(year + 1, 1, 1, tzinfo=zone) if year < 9999 else None
    if limit and (not cutoff or limit < cutoff):
        cutoff = limit
    registered, links = _load_state(state, cutoff) if state is not None else ({}, {})
    warnings, excluded = set(), set(exclude_ids)
    threads, snapshots = {}, {}
    records = {}
    for path in _files(roots, warnings):
        try:
            with open_events(path) as stream:
                meta, old, new = _read(stream, warnings)
        except MissingZstdError as exc:
            warnings.add(f"{exc}，已跳过压缩记录，汇总不完整")
            continue
        except OSError:
            warnings.add("部分会话文件无法读取")
            continue
        tid = meta.get("id") or meta.get("session_id")
        if tid:
            threads.setdefault(tid, meta)
            # Active and archived directories sometimes hold the same rollout.
            if len(old) > len(snapshots.get(tid, ())):
                snapshots[tid] = old
        elif old and not new:
            warnings.add("已跳过无法确定线程的旧用量记录")
        for owner, rid, stamp, usage in new:
            owner = owner or tid
            if not owner:
                warnings.add("已跳过无法确定线程的响应")
                continue
            key = owner, rid
            if key not in records or records[key][0] > stamp:
                records[key] = stamp, usage

    def lineage(thread):
        chain = []
        group = threads.get(thread, {}).get("session_id")
        while thread and thread not in chain:
            chain.append(thread)
            meta = threads.get(thread, {})
            parent = meta.get("parent_thread_id")
            thread = parent or meta.get("session_id")
        if group and group not in chain:
            chain.append(group)
        return chain

    modern = defaultdict(list)
    for (owner, _), (stamp, usage) in records.items():
        modern[owner].append((stamp, usage))
    totals, groups, labels = _bucket(), defaultdict(_bucket), {}
    tagged_folders, active = set(), set()
    attribution = Counter()
    dates = set()
    for thread in sorted(set(modern) | set(snapshots)):
        chain = lineage(thread)
        if excluded.intersection(chain):
            continue
        meta = threads.get(thread, {})
        # One authority per thread. In mixed files token_count often restates
        # the exact responses already represented by token_usage_record.
        direct = thread in modern
        origin = meta.get("base_thread") or meta.get("forked_from_id")
        events = modern[thread] if direct else _legacy(
            meta, snapshots[thread], warnings, snapshots.get(origin, ()), zone)
        cwd = next((threads[t]["cwd"] for t in chain if threads.get(t, {}).get("cwd")), None)
        folder, label = _project(cwd)
        pid, method = _owner(thread, threads, links, registered)
        if pid:
            project = "project:" + pid
            label = registered[pid]
        elif folder:
            project = "folder:" + folder
            date = re.search(r"/codex/(\d{4}-\d\d-\d\d)/[^/]+$", folder, re.I)
            if state is not None and date:
                label = "临时会话 · " + date[1]
            else:
                label = _safe_name(label, "本地目录")
        else:
            project = "unknown:"
        for stamp, amount in events:
            if limit and stamp >= limit:
                continue
            local = stamp.astimezone(zone)
            if local.year != year or amount[0] == 0:
                continue
            if not direct:
                warnings.add("缺少逐响应记录的旧线程按累计快照差分统计")
            if None in amount:
                warnings.add("部分用量明细不完整，对应分项留空")
            elif amount[1] + amount[3] != amount[0]:
                warnings.add("部分输入输出之和与上报总量不同，采用上报总量")
            if pid:
                active.add(pid)
                if folder:
                    tagged_folders.add(folder)
            attribution[method] += amount[0]
            labels.setdefault(project, label)
            dates.add(local.date().isoformat())
            for bucket in (totals, groups[project]):
                _add(bucket, chain[-1], thread, local, amount, direct)
    if not dates:
        warnings.add("所选范围内没有可核实的本地 Codex 用量")
    for pid, name in registered.items():
        labels.setdefault("project:" + pid, name)
    shared = {"folder:" + folder for folder in tagged_folders} & set(groups)
    for key in groups:
        if key in shared:
            labels[key] = "共享目录 · " + labels[key]
        elif key.startswith("folder:") and labels[key] in registered.values():
            labels[key] = "同名目录 · " + labels[key]
    names = _labels(labels)
    projects = [dict(name=names[key], origin=key.split(":", 1)[0], shared=key in shared,
                     **_finish(bucket)) for key, bucket in groups.items()]
    projects.sort(key=lambda row: (-row["total"], row["name"]))
    coverage = dict(
        indexed=state is not None, project_count=len(registered), active_project_count=len(active),
        project_total=attribution["direct"] + attribution["inherited"],
        direct_total=attribution["direct"], inherited_total=attribution["inherited"],
        folder_total=sum(p["total"] for p in projects if p["origin"] == "folder"),
        unknown_total=sum(p["total"] for p in projects if p["origin"] == "unknown"),
        conflict_total=attribution["conflict"], unresolved_total=attribution["unresolved"],
        no_usage_projects=sorted(names["project:" + pid] for pid in registered.keys() - active))
    return dict(year=year, offset=offset, before=before, **_finish(totals),
                first=min(dates, default=None), last=max(dates, default=None),
                projects=projects, coverage=coverage, warnings=sorted(warnings))


def main():
    parser = argparse.ArgumentParser(description="在设备上汇总已获准读取的 Codex 用量与项目归属")
    parser.add_argument("--allow-local", action="store_true", required=True,
                        help="仅在用户明确同意读取本地 Codex 用量与项目归属后指定")
    parser.add_argument("--sessions", action="append", required=True, type=Path)
    parser.add_argument("--state", type=Path, help="仅在用户允许读取本地项目归属时指定 Codex 项目索引")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--offset", required=True, help="例如 --offset=+08:00")
    parser.add_argument("--exclude-id", action="append", default=[], help="排除此会话及其子代理，可重复")
    parser.add_argument("--before", help="只统计此 ISO 8601 时间之前的记录，须带时区")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.suffix.lower() != ".json":
        parser.error("请将汇总写入独立的 .json 文件")
    try:
        result = aggregate(args.sessions, args.year, args.offset, allow_local=args.allow_local,
                           exclude_ids=args.exclude_id, before=args.before, state=args.state)
        for warning in result["warnings"]:
            print(warning)
        if any("已跳过压缩记录" in w for w in result["warnings"]):
            parser.error("请先启用 Zstandard 解码后重跑，本次没有写入不完整的汇总")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (PermissionError, OSError):
        parser.error("无法写入本地用量汇总，请检查输出目录权限")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
