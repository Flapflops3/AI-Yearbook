"""Convert explicitly supplied JSON/JSONL transcripts into private analysis input.

No discovery, sidecar reads, tool outputs, assistant messages or network requests.
The caller must supply a private temporary directory and remove the result after use.
"""
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import warnings


_REQUEST = re.compile(r"^## My request(?: for Codex)?\s*:[ \t]*", re.M | re.I)
_AUTO = re.compile(
    r"^(?:<|#\s*(?:AGENTS\.md|Instructions for|Files mentioned by the user:|"
    r"Context from my IDE setup:|Browser context:)|This is an automated|Automation:|"
    r"Message Type:\s*(?:NEW_TASK|MESSAGE|FINAL_ANSWER)|"
    r"\[Request interrupted by user|This session is being continued from a previous conversation)",
    re.I,
)
_SKIP = ("isMeta", "isSidechain", "isCompactSummary", "isApiErrorMessage",
         "is_visually_hidden_from_conversation", "isSynthetic", "isInjected",
         "is_meta", "is_sidechain", "is_compact_summary", "is_system", "is_hidden",
         "parent_tool_use_id", "toolUseResult", "tool_call_id", "tool_use_id")


def _id(row, *keys):
    for key in keys:
        value = row.get(key)
        if type(value) in (str, int) and str(value).strip():
            return str(value).strip()
    return None


def _stamp(row):
    """Normalize only supplied timestamps. Never use file or wall-clock time."""
    for key in ("timestamp", "create_time", "created_at", "createdAt", "time"):
        value = row.get(key)
        if type(value) not in (int, float, str):
            continue
        try:
            try:
                number = float(value)
            except ValueError:
                value = value.strip()
                if not re.match(r"\d{4}-\d\d-\d\d[Tt ]\d\d:\d\d", value):
                    continue  # A date by itself is not evidence of a midnight chat.
                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                # Keep a naive time naive for the reader's normal UTC warning.
                return dt.astimezone(timezone.utc).isoformat() if dt.tzinfo else dt.isoformat()
            if math.isfinite(number):
                if abs(number) >= 10**11:
                    number /= 1000
                return datetime.fromtimestamp(number, timezone.utc).isoformat()
        except (ValueError, OSError, OverflowError):
            continue
    return None


def _skip(row):
    return any(isinstance(obj, dict) and any(obj.get(k) for k in _SKIP)
               for obj in (row, row.get("metadata")))


def _text(value):
    if isinstance(value, list):
        parts = []
        for block in value:
            if isinstance(block, str):
                parts.append(block)
            if isinstance(block, dict):
                if block.get("type") in ("tool_result", "tool_use", "function_call_output"):
                    return ""
                if block.get("type") in ("text", "input_text") and isinstance(block.get("text"), str):
                    parts.append(block["text"])
        value = "\n".join(parts)
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if re.match(r"^#\s*(?:AGENTS\.md|Instructions for)", value, re.I):
        return ""
    if value.startswith("#") and (label := _REQUEST.search(value)):
        value = value[label.end():].strip()
    if _AUTO.match(value) or "<send_user_message_question_reply>" in value:
        return ""
    return value


def _records(path):
    with path.open(encoding="utf-8-sig") as stream:
        if path.suffix.lower() in (".jsonl", ".ndjson"):
            for line in stream:
                if line.strip():
                    yield json.loads(line)
        else:
            data = json.load(stream)
            if isinstance(data, dict) and isinstance(data.get("conversations"), list):
                data = data["conversations"]
            yield from data if isinstance(data, list) else (data,)


def _events(path):
    """Prefer the canonical Codex user event over duplicated response_item input."""
    thread = None
    ignore_thread = False
    for index, row in enumerate(_records(path)):
        if not isinstance(row, dict):
            continue
        kind = row.get("type")
        payload = row.get("payload")
        if kind == "session_meta":
            if not isinstance(payload, dict):
                raise ValueError("会话元数据不完整")
            thread = _id(payload, "id", "session_id", "thread_id")
            source = payload.get("source")
            ignore_thread = bool(
                payload.get("parent_thread_id") or payload.get("thread_source") == "subagent"
                or source == "subagent" or isinstance(source, dict) and "subagent" in source
            )
            continue
        if ignore_thread or _skip(row):
            continue
        sid = _id(row, "session_id", "sessionId", "conversation_id", "thread_id")
        if kind == "event_msg":
            if not isinstance(payload, dict) or payload.get("type") != "user_message" or _skip(payload):
                continue
            mid = _id(payload, "id", "client_id") or _id(row, "id", "ordinal")
            yield ("codex", thread or sid), mid, row, _text(payload.get("message"))
        elif kind == "user" and isinstance(row.get("message"), dict):
            msg = row["message"]
            if msg.get("role", "user") != "user" or _skip(msg):
                continue
            yield ("claude", sid), _id(row, "uuid", "id"), row, _text(msg.get("content"))
        elif kind in (None, "user", "message", "text"):
            if isinstance(row.get("messages"), list):
                scope = sid or _id(row, "id") or ("anonymous", index)
                rows = row["messages"]
            else:
                scope, rows = sid, (row,)
            for msg in rows:
                if (not isinstance(msg, dict) or msg.get("role") != "user" or _skip(msg)
                        or msg.get("type") not in (None, "user", "message", "text")):
                    continue
                body = msg.get("content", msg.get("text", msg.get("message")))
                session = _id(msg, "session_id", "sessionId", "conversation_id", "thread_id")
                yield ("generic", session or scope), _id(msg, "id", "uuid", "message_id"), msg, _text(body)


def convert(paths, destination):
    """Write a new intermediate JSON file, returning the number of accepted messages."""
    sessions = defaultdict(dict)
    invalid = 0
    for entry in paths:
        path = Path(entry)
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in (".jsonl", ".json", ".ndjson"):
            raise ValueError("请逐一指定允许读取的 JSON、JSONL 或 NDJSON 文件")
        local = defaultdict(dict)
        try:
            for key, mid, row, text in _events(path):
                if not text:
                    continue
                stamp = _stamp(row)
                if not stamp:
                    invalid += 1
                    continue
                # Two identical messages at different times remain distinct.
                value = (stamp, text)
                local[key].setdefault(mid if mid is not None else value, value)
        except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
            raise ValueError("消息日志格式错误，请检查 UTF-8 编码及分行格式") from exc
        for (origin, sid), messages in local.items():
            # No session ID: group the file's flat messages, matching exact duplicate exports.
            if not isinstance(sid, str):
                sid = (sid, tuple(messages.items()))
            merged = sessions[origin, sid]
            for mid, value in messages.items():
                merged.setdefault(mid, value)
    if not sessions:
        raise ValueError("未找到带有效时间的用户文本消息，请检查导出格式和时间字段")
    if invalid:
        warnings.warn(f"有 {invalid} 条用户记录的时间缺失或无效，已跳过", stacklevel=2)
    target = Path(destination)
    if target.suffix.lower() != ".json":
        raise ValueError("临时统计文件应使用 .json 扩展名")
    # Replace all source identifiers with local ordinals before writing.
    with target.open("x", encoding="utf-8") as stream:
        stream.write("[")
        for i, messages in enumerate(sessions.values(), 1):
            if i > 1:
                stream.write(",")
            out = [{"role": "user", "id": str(j), "create_time": stamp, "content": text}
                   for j, (stamp, text) in enumerate(messages.values(), 1)]
            json.dump({"id": str(i), "messages": out}, stream, ensure_ascii=False)
        stream.write("]")
    return sum(map(len, sessions.values()))
