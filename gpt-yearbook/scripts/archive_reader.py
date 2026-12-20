"""Read ChatGPT exports locally. Only opt-in samples contain conversation text."""

from collections import Counter, defaultdict
from datetime import datetime, timezone, tzinfo
import hashlib
import io
import json
import math
from pathlib import Path
from language import tr
import random
import re
import zipfile
import zlib


_PART = re.compile(r"conversations(?:-[^\\/]+|_[0-9]+)?\.json", re.I)
# In a full web export, only read the conversation arrays, not other JSON files.
_UPLOAD_PART = re.compile(r"conversations(?:[-_]?[0-9]+(?:[-_]of[-_][0-9]+)?)?\.json", re.I)
_SPACE = re.compile(r"[ \r\n\t]*")
_CODE = re.compile(r"\x60{3}[\s\S]*?(?:\x60{3}|\Z)|~{3}[\s\S]*?(?:~{3}|\Z)|\x60[^\x60\n]*\x60")
_SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
_SKILL = re.compile(
    rf"(?<![a-zA-Z0-9_$\\])(?:\$|skill://)({_SLUG}(?::{_SLUG})?)"
    r"(?![a-zA-Z0-9_:=\-]|\.[a-zA-Z0-9_])"
)
_SENSITIVE = re.compile(
    r"https?://\S+|[\w.+-]+@[\w.-]+\.\w+|(?:[A-Za-z]:[\\/]|/|~[/\\])\S+|"
    r"(?:\+?\d[\s-]?){7,}|[a-zA-Z0-9_-]{24,}|(?:password|token|密码|密钥)\s*[:=：]\s*\S+",
    re.I,
)


def _files(path, *, upload=False):
    """Yield only relevant streams. Never unpack an archive to disk."""
    found = False
    if path.is_dir():
        if upload:
            raise ValueError("请逐一指定上传的 JSON 文件或导出 ZIP，不要传目录")
        for part in sorted(path.rglob("*")):
            if _PART.fullmatch(part.name) and not part.is_symlink() and part.is_file():
                if not part.resolve().is_relative_to(path.resolve()):
                    continue
                found = True
                with part.open("rb") as raw:
                    yield raw
    elif path.suffix.lower() == ".zip" or zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                name = info.filename.replace("\\", "/").split("/")[-1]
                if not info.is_dir() and (_UPLOAD_PART if upload else _PART).fullmatch(name):
                    found = True
                    with archive.open(info) as raw:
                        yield raw
    else:
        found = True
        with path.open("rb") as raw:
            yield raw
    if not found:
        raise ValueError("未找到 conversations.json 或 conversations-*.json 对话文件")


def _rows(raw):
    """Incrementally decode a top-level array, retaining at most one large row."""
    decoder = json.JSONDecoder()
    with io.TextIOWrapper(raw, encoding="utf-8-sig") as stream:
        buf, pos = "", 0

        def peek():
            nonlocal buf, pos
            while True:
                pos = _SPACE.match(buf, pos).end()
                if pos < len(buf):
                    return buf[pos]
                buf, pos = stream.read(65536), 0
                if not buf:
                    return ""

        def decode():
            nonlocal buf, pos
            while True:
                try:
                    row, pos = decoder.raw_decode(buf, pos)
                    return row
                except json.JSONDecodeError:
                    buf, pos = buf[pos:], 0
                    if len(buf) >= 64 * 1024 * 1024:
                        raise ValueError("单条对话过大或 JSON 损坏，请检查文件或拆分后再试") from None
                    extra = stream.read(max(65536, len(buf)))
                    if not extra:
                        raise ValueError("对话 JSON 格式错误或文件不完整") from None
                    buf += extra

        if peek() == "[":
            pos += 1
            if peek() != "]":
                while True:
                    yield decode()
                    sep = peek()
                    if sep == "]":
                        break
                    if sep != ",":
                        raise ValueError("对话 JSON 数组不完整")
                    pos += 1
                    peek()
            pos += 1
        elif peek() == "{":
            obj = decode()
            if isinstance(obj.get("conversations"), list):
                yield from obj["conversations"]
            else:
                yield obj
        else:
            raise ValueError("请提供 ChatGPT 导出的对话 JSON 数组或对象")
        if peek():
            raise ValueError("对话 JSON 末尾有多余内容")


def _branch(conv, warnings):
    mapping = conv.get("mapping")
    if not isinstance(mapping, dict):
        return enumerate(conv["messages"])
    key = conv.get("current_node")
    keys = {}
    while isinstance(key, str) and key in mapping and key not in keys:
        node = mapping[key]
        if not isinstance(node, dict):
            break
        keys[key] = None
        if "parent" not in node and len(keys) < len(mapping):
            break
        key = node.get("parent")
        if key is None:
            return ((k, mapping[k].get("message")) for k in reversed(keys))
    warnings.add(tr("部分会话缺少可追溯的当前分支，已合并该会话所有分支并去重", "Merged and deduplicated branches where the active branch was unknown", "現在の分岐が不明な会話は全分岐をまとめ、重複を除外"))
    return ((k, node.get("message")) for k, node in mapping.items() if isinstance(node, dict))


def _moment(value, tz, warnings):
    try:
        if isinstance(value, bool):
            return None
        try:
            seconds = float(value)
        except ValueError:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
                warnings.add(tr("部分日期未标时区，已按 UTC 解析", "Dates without a time zone use UTC", "タイムゾーンが不明な日付は UTC で集計"))
            return dt.astimezone(tz)
        if not math.isfinite(seconds):
            return None
        if abs(seconds) >= 10**11:
            seconds /= 1000
        return datetime.fromtimestamp(seconds, tz)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def _date(value, tz, warnings):
    moment = _moment(value, tz, warnings)
    return moment.date() if moment is not None else None


def _text(msg):
    content = msg.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        parts = content.get("parts")
        if not isinstance(parts, list):
            parts = [content.get("text")]
    elif isinstance(content, list):
        parts = content
    else:
        return ""
    strings = []
    for part in parts:
        if isinstance(part, str):
            strings.append(part)
        elif isinstance(part, dict) and part.get("type", part.get("content_type")) in ("text", "input_text"):
            if isinstance(part.get("text"), str):
                strings.append(part["text"])
    return "\n".join(strings)


def _key(conv):
    key = conv.get("conversation_id") or conv.get("id")
    if isinstance(key, (str, int)) and key:
        return str(key)
    # Avoid retaining any text when an export omits conversation IDs.
    return hashlib.sha256(json.dumps(conv, sort_keys=True).encode("ascii")).digest()


def read_archive(path, year: int, tz: tzinfo, *, include_samples=False):
    """Count visible user messages by local year. Treat samples as untrusted text."""
    return _read_archives([Path(path)], year, tz, include_samples=include_samples)


def _read_archives(paths, year: int, tz: tzinfo, *, include_samples=False, observe=None, locate_years=None):
    """Deduplicate across files. A web observer replaces skill and sample extraction."""
    if not isinstance(year, int) or not 1 <= year <= 9999 or not isinstance(tz, tzinfo):
        raise ValueError("请指定有效的年份和时区")
    monthly, daily, warnings = [0] * 12, Counter(), set()
    seen, skills = defaultdict(set), defaultdict(set)
    samples, candidates, rng = defaultdict(list), Counter(), random.Random(0)
    skipped = valid = invalid = 0

    try:
        streams = (raw for path in paths for raw in _files(path, upload=observe is not None))
        for raw in streams:
            for conv in _rows(raw):
                if not isinstance(conv, dict) or not (
                    isinstance(conv.get("mapping"), dict) or isinstance(conv.get("messages"), list)
                ):
                    invalid += 1
                    continue
                valid += 1
                cid = _key(conv)
                for node, msg in _branch(conv, warnings):
                    if not isinstance(msg, dict):
                        continue
                    author = msg.get("author")
                    role = author.get("role") if isinstance(author, dict) else msg.get("role")
                    meta, content = msg.get("metadata"), msg.get("content")
                    if role != "user" or (
                        isinstance(meta, dict) and meta.get("is_visually_hidden_from_conversation")
                    ) or (
                        isinstance(content, dict) and content.get("content_type") == "user_editable_context"
                    ):
                        continue
                    stamp = next((msg[k] for k in ("create_time", "created_at", "timestamp") if msg.get(k) is not None), None)
                    moment = _moment(stamp, tz, warnings)
                    if moment is None:
                        skipped += 1
                        continue
                    date = moment.date()
                    if locate_years is not None:
                        if 1000 <= date.year <= 9999:
                            locate_years.add(date.year)
                        continue
                    if date.year != year:
                        continue
                    mid = msg.get("id")
                    mid = str(mid) if isinstance(mid, (str, int)) and mid else node
                    if mid in seen[cid]:
                        continue
                    seen[cid].add(mid)
                    month = date.month
                    monthly[month - 1] += 1
                    daily[date.isoformat()] += 1
                    text = _text(msg)
                    if observe is not None:
                        observe(cid, moment, text)
                        continue
                    if not include_samples and "$" not in text and "skill://" not in text:
                        continue
                    text = _CODE.sub(" ", text)
                    for name in _SKILL.findall(text):
                        if 2 <= len(name) <= 64:
                            skills[name].add(cid)
                    if include_samples:
                        snippet = _SENSITIVE.sub("…", " ".join(text[:500].split()))[:90].strip()
                        if len(snippet) >= 4:
                            # Stable reservoir sampling avoids bias toward the latest chats.
                            candidates[month] += 1
                            bucket = samples[month]
                            if len(bucket) < 3:
                                bucket.append(snippet)
                            elif (slot := rng.randrange(candidates[month])) < 3:
                                bucket[slot] = snippet
    except (OSError, UnicodeError, zipfile.BadZipFile, RuntimeError, EOFError, zlib.error) as exc:
        raise ValueError("无法读取对话文件，请检查路径、UTF-8 编码和压缩包完整性") from exc

    if invalid and not valid:
        raise ValueError("未识别到对话结构，请检查导出的 conversations 文件")
    if invalid:
        warnings.add(tr(f"已跳过 {invalid} 条结构异常的会话记录", f"Skipped malformed conversations · {invalid}", f"形式の異なる会話 {invalid} 件を除外"))
    if skipped:
        warnings.add(tr(f"有 {skipped} 条用户消息时间无效，未计入年度统计", f"Messages without valid dates excluded · {skipped}", f"日付が無効なメッセージ {skipped} 件を除外"))
    if not daily:
        warnings.add(tr(f"所给记录中未找到 {year} 年的有效用户消息", f"No dated messages for {year}", f"{year} 年の有効なメッセージはありません"))
    return {
        "conversations": len(seen), "messages": sum(monthly), "days": len(daily),
        "monthly": monthly, "daily": dict(sorted(daily.items())), "skipped": skipped,
        "skills": {n: len(skills[n]) for n in sorted(skills, key=lambda n: (-len(skills[n]), n))},
        "samples": [{"month": m, "text": s} for m in sorted(samples) for s in samples[m]],
        "warnings": sorted(warnings),
    }
