"""Read only explicitly supplied DSH session-log exports. See references/dsh.md."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile, is_zipfile
import zlib


_LOG = re.compile(r"session(?:\.v[0-9]+)?\.jsonl")
_MAX_LOG = 512 * 1024 * 1024
_MAX_LINE = 32 * 1024 * 1024


@contextmanager
def _open(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("请选择明确授权的 DSH 日志文件")
    if is_zipfile(p):
        with ZipFile(p) as z:
            # The official archive puts the main log at root. Do not inspect
            # attachments, metadata sidecars or subagents/*/session.vN.jsonl.
            logs = [x for x in z.infolist() if _LOG.fullmatch(x.filename)]
            if len(logs) != 1:
                raise ValueError("请提供只含一个根会话日志的 DSH 导出包")
            log = logs[0]
            if log.file_size > _MAX_LOG or log.flag_bits & 1:
                raise ValueError("DSH 日志过大或已加密")
            with z.open(log) as f:
                yield f
    elif p.suffix.lower() == ".jsonl" and p.stat().st_size <= _MAX_LOG:
        with p.open('rb') as f:
            yield f
    else:
        raise ValueError("请提供 DSH 导出 ZIP 或不超过 512 MiB 的 JSONL 日志")


def _events(f):
    n = 0
    while line := f.readline(_MAX_LINE+1):
        n += 1
        if len(line) > _MAX_LINE:
            raise ValueError("DSH 日志单行超过 32 MiB")
        if not line.strip():
            continue
        try:
            event = json.loads(line.decode("utf-8-sig"))
            if not isinstance(event, dict):
                raise ValueError()
            yield event
        except (ValueError, RecursionError):
            raise ValueError(f"DSH 日志第 {n} 行格式不正确") from None


def _session(events):
    header = next(events, {})
    if (header.get("type") != "session" or not isinstance(header.get("id"), str)
            or not header['id'].strip() or type(header.get("version")) is not int):
        raise ValueError("无法识别 DSH 会话头")
    return header


def recognizes(path):
    """Recognize the official main log without examining messages."""
    try:
        with _open(path) as f:
            _session(_events(f))
        return True
    except (ValueError, OSError, BadZipFile, RuntimeError, EOFError, zlib.error):
        return False


def _extract(events):
    h = _session(events)
    if not 0 <= h["version"] <= 4:
        raise ValueError("尚未核验这个 DSH 日志版本")
    if h.get("origin") == "subagent" or h.get("delegationDepth", 0) != 0:
        raise ValueError("请选择主会话日志，子智能体记录不作为用户会话")
    own = []
    inherited = False
    for e in events:
        data = e.get("data")
        if e.get("type") == "session":
            raise ValueError("请分别提供各会话日志，不要拼接 JSONL")
        if not isinstance(data, dict):
            continue
        if e.get("type") == "session/end-seed" and data.get("inherited") is True:
            # Last tagged marker ends the inherited prefix, including nested forks.
            own.clear()
            inherited = True
            continue
        if e.get("type") != "user/message" or e.get("surfaceOp") != "append":
            continue
        source = data.get("source")
        if not isinstance(source, dict) or source.get('kind') != 'user' or data.get("role") != "user":
            continue
        mid = data.get("id")
        ms = e.get("time")
        if not isinstance(mid, str) or not mid or not isinstance(data.get('content'), list):
            raise ValueError("DSH 用户消息缺少标识或内容结构异常")
        try:
            if type(ms) not in (int, float) or not math.isfinite(ms):
                raise ValueError()
            stamp = datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()
        except (ValueError, OverflowError, OSError):
            raise ValueError("DSH 用户消息缺少有效毫秒时间戳") from None
        # Image/file-only sends count as a message. Never copy file paths or attachment names.
        parts = [b['text'] for b in data['content'] if isinstance(b, dict) and
                 b.get("type") == "text" and isinstance(b.get("text"), str)]
        own.append(dict(id=mid, role="user", content="\n\n".join(parts), create_time=stamp))
    if h.get("isSeeded") and not inherited:
        raise ValueError("分叉会话缺少继承边界，无法排除重复记录")
    return h['id'], own


def convert(paths, destination):
    """Write a new temporary JSON file. The caller owns its immediate removal."""
    sessions = {}
    try:
        for path in paths:
            with _open(path) as f:
                sid, messages = _extract(_events(f))
            if not messages:
                continue
            group = sessions.setdefault(sid, {})
            for message in messages:
                if group.setdefault(message["id"], message) != message:
                    raise ValueError("重复的 DSH 消息标识对应不同内容，请只用一份版本")
    except (OSError, BadZipFile, RuntimeError, EOFError, zlib.error):
        raise ValueError("DSH 会话文件无法读取，请核对导出包") from None
    if not sessions:
        raise ValueError("所给 DSH 日志中没有可统计的用户消息")
    out = Path(destination)
    if out.suffix.lower() != ".json":
        raise ValueError("临时输出需为新的 JSON 文件")
    rows = [dict(id=sid, messages=list(group.values())) for sid, group in sessions.items()]
    with open(out, 'x', encoding='utf8', opener=lambda path, flags: os.open(path, flags, 0o600)) as target:
        json.dump(rows, target, ensure_ascii=True, separators=(',', ':'))
    return out
