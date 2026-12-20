"""Aggregate only supplied ChatGPT export files, without writing conversation data."""
from collections import Counter, defaultdict
from datetime import timedelta, timezone
from pathlib import Path
import re

from archive_reader import _read_archives
from language import tr


# Only literal matches may be published. Avoid returning arbitrary user input,
# usernames, quotations, code fragments, titles, paths or assistant messages.
_SAFE = frozenset((
    "继续", "继续吧", "请继续", "继续说", "继续写", "再来", "再来一个", "下一步",
    "重试", "重来", "换一个", "换个风格", "再试试", "再改改", "再想想", "再详细点",
    "简短点", "精简一下", "举个例子", "翻译一下", "为什么", "然后呢", "还有吗",
    "可以", "可以的", "好", "好的", "好呀", "行", "是的", "没问题", "明白了",
    "知道了", "谢谢", "谢谢你", "感谢", "很好", "不错", "太好了", "很棒",
    "Continue", "continue", "Go on", "go on", "Keep going", "keep going", "Please continue",
    "Try again", "Again", "Thanks", "thanks", "Thank you", "thank you", "Next", "next",
    "続けて", "続けてください", "もう一度", "ありがとう", "ありがとうございます", "はい", "次へ", "お願いします",
    "你好", "早安", "晚安", "ok", "OK", "Ok", "yes", "Yes", "hi", "Hi",
))


def _echoes(trails):
    """Keep only the times and safe phrases. A non-match breaks a run."""
    counts, runs, threads = Counter(), Counter(), Counter()
    dates = defaultdict(set)
    for events in trails.values():
        previous, run, used = None, 0, set()
        for moment, phrase in sorted(events, key=lambda row: row[0]):
            run = run + 1 if phrase == previous else 1
            previous = phrase
            if phrase:
                used.add(phrase)
                counts[phrase] += 1
                runs[phrase] = max(runs[phrase], run)
                dates[phrase].add(moment.date())
        threads.update(used)
    short = [
        dict(text=p, exactCount=n, count=n, days=len(dates[p]), threads=threads[p], run=runs[p])
        for p, n in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:4] if n >= 2
    ]
    return {"short": short, "long": [], "restricted": True} if short else None


def analyze(paths, year, offset, *, phrases=False, personalize=False):
    """Read named uploads only. Hours and weekdays include attachment-only messages.

    Length buckets count only nonempty text after discarding whitespace, in
    Unicode code points, with inclusive upper bounds of 10, 50, 200 and infinity.
    """
    if year != "auto" and (type(year) is not int or not 1000 <= year <= 9999):
        raise ValueError("请提供四位数字年份")
    if not isinstance(offset, str) or not re.fullmatch(r"[+-](?:[01][0-9]|2[0-3]):[0-5][0-9]", offset):
        raise ValueError("请提供 UTC 偏移，如 +08:00 或 -05:00")
    if type(phrases) is not bool or type(personalize) is not bool:
        raise ValueError("短句统计需要明确的布尔值")
    if not isinstance(paths, (list, tuple)) or not paths:
        raise ValueError("请提供对话 JSON 文件或导出 ZIP 的路径列表")
    files = []
    for value in paths:
        if not isinstance(value, (str, Path)):
            raise ValueError("上传文件路径无效")
        path = Path(value)
        if path.suffix.lower() not in {".json", ".zip"} or path.is_symlink() or not path.is_file():
            raise ValueError("请仅指定已上传的 JSON 文件或导出 ZIP，不要提供目录或链接")
        files.append(path)
    delta = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    tz = timezone(delta if offset[0] == "+" else -delta)
    if year == "auto":
        found=set()
        _read_archives(files, 2000, tz, observe=True, locate_years=found)
        if not found:
            raise ValueError("没有可用的用户消息日期，请确认数据文件")
        year=max(found)
    if personalize:
        from identity import Topics
        profile=Topics()
    hours, weekdays, lengths = [0] * 24, [0] * 7, [0] * 4
    size = Counter()
    trails = defaultdict(list)

    def count(cid, moment, text):
        if personalize:
            profile.add(cid,moment,text)
        size[cid] += 1
        hours[moment.hour] += 1
        weekdays[moment.weekday()] += 1
        length = 0
        for char in text:
            if not char.isspace():
                length += 1
                if length > 200:
                    break
        if length:
            lengths[(length > 10) + (length > 50) + (length > 200)] += 1
        if phrases:
            phrase = text.strip() if length <= 16 else ""
            trails[cid].append((moment, phrase if phrase in _SAFE else None))

    result = _read_archives(files, year, tz, observe=count)
    if not result["messages"]:
        raise ValueError(f"所给对话中未找到 {year} 年有时间记录的用户消息，请核对年份或补充文件")
    result.pop("skills")
    result.pop("samples")
    result.update(
        year=year, offset=offset, source=tr("你提供的 ChatGPT 导出记录","Your ChatGPT export","ChatGPT のエクスポート"),
        web=dict(hours=hours, weekdays=weekdays, lengths=lengths,
                 followups=sum(n > 1 for n in size.values()), longest=max(size.values())),
    )
    if personalize:
        profile.describe(result)
    if phrases:
        echoes = _echoes(trails)
        if echoes:
            result["echoes"] = echoes
    return result
