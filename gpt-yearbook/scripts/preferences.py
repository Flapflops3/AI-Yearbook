"""Suggest preferences from explicit requests, never emit message text."""
import argparse
from collections import Counter
from datetime import timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import zipfile
import zlib

from archive_reader import _branch, _CODE, _date, _files, _key, _rows, _text


# Canonical label first, followed by equivalent spellings. All matches are literals.
VOCAB = {
    "fonts": [
        "站酷庆科黄油体|ZCOOL QingKe HuangYou|黄油体", "资源圆体|Resource Han Rounded CN|Resource Han Rounded", "站酷快乐体|ZCOOL KuaiLe",
        "Manrope", "Cormorant Garamond", "优设标题黑", "霞鹜新致宋", "粉圆体|粉圆|Huninn",
        "思源宋体|Source Han Serif|Source Han Serif SC", "思源黑体|Source Han Sans|Source Han Sans SC",
        "苹方|苹方简|PingFang SC|PingFang", "微软雅黑|Microsoft YaHei", "宋体|SimSun",
        "黑体|SimHei", "楷体|KaiTi", "仿宋|FangSong", "霞鹜文楷|LXGW WenKai",
        "站酷酷黑", "阿里巴巴普惠体|Alibaba PuHuiTi", "鸿蒙黑体|HarmonyOS Sans|HarmonyOS Sans SC",
        "OPPO Sans", "MiSans", "得意黑|Smiley Sans", "江城圆体", "方正兰亭黑", "方正书宋",
        "Noto Sans SC", "Noto Serif SC", "Inter", "Arial", "Roboto", "Georgia",
        "Helvetica Neue", "Helvetica", "Times New Roman", "Montserrat", "Poppins",
        "SF Pro Display", "SF Pro", "Space Grotesk", "JetBrains Mono", "DIN", "Bodoni", "Futura",
    ],
    "colors": [
        "黑白|黑白配色|black and white", "蓝白|蓝白配色", "黑金|黑金配色", "莫兰迪|莫兰迪色",
        "深色|暗色|深色模式|dark mode", "浅色|浅色模式|light mode", "暖色|暖色调|warm tones",
        "冷色|冷色调|cool tones", "米白色|米白|ivory", "奶油色|cream", "墨绿色|墨绿",
        "浅蓝色|浅蓝|light blue", "深蓝色|深蓝|navy", "黑色|black", "白色|white",
        "蓝色|blue", "红色|red", "橙色|orange", "绿色|green", "紫色|purple", "粉色|pink",
        "黄色|yellow", "金色|gold", "灰色|grey|gray", "渐变色|渐变配色|gradient colors",
    ],
    "layouts": [
        "双栏|两栏|双列|two-column layout|two columns", "单栏|单列|single column",
        "左右分栏|左右布局|split screen", "左图右文", "左文右图", "网格|网格布局|grid layout",
        "瀑布流|masonry", "卡片式|卡片布局|卡片式布局|card layout", "杂志风|杂志排版|杂志式|杂志风格|editorial layout",
        "极简|极简风|极简主义|极简风格|minimalist layout", "大留白|大量留白", "全屏|全屏布局|full screen",
        "居中排版|居中布局|centered layout", "便当盒|Bento Grid|Bento 布局",
    ],
    "buttons": [
        "胶囊按钮|胶囊形按钮|胶囊式按钮|pill buttons|pill button", "圆角按钮|圆角矩形按钮|rounded buttons|rounded button",
        "圆形按钮|circular buttons", "直角按钮|square buttons", "描边按钮|线框按钮|outline buttons",
        "悬浮按钮|floating button", "玻璃按钮|玻璃拟态按钮|glass buttons", "实心按钮|solid buttons",
    ],
    "motion": [
        "渐显|淡入|fade-in|fade in", "淡入淡出|渐隐渐现|crossfade", "视差滚动|滚动视差|parallax|parallax scrolling",
        "滚动揭示|滚动入场|scroll reveal", "错峰入场|交错入场|staggered entrance", "翻页|翻页动效|page flip",
        "数字滚动|数字递增|count-up", "打字机效果|打字机动效|typewriter effect", "弹性动效|spring animation",
        "悬停放大|hover zoom", "悬停上浮|hover lift", "粒子动效|粒子效果|particles", "GSAP", "Framer Motion",
    ],
}

SKIP = re.compile(
    r"[?？]|\b(?:not|no|never|don['’]t|avoid|stop|instead of|without|if|or|why|whether|example|"
    r"can|could|would|should|did|does|is|was|used|maybe|how|what|want to know|(?:i|we|they|you|people) use|"
    r"const|var|let|print|console\.log)\b|"
    r"不|别|没|禁止|拒绝|避免|去掉|移除|取消|停用|禁用|还是|或者|是否|如果|假如|"
    r"吗|么|呢|为何|如何|哪|怎样|能否|可否|例如|比如|举例|示例|有人|之前|曾经|原来|好看|建议|用了|用过|用的是|"
    r"提到|据说|推荐|比较|介绍|他用|她用|经常用|一直用|常用|别人用|有人用|截图用|原图用|文档中",
    re.I,
)
ACTION = re.compile(
    r"(?:使用|选用|采用|沿用|启用|用上?|选择|指定|加上?|添加|我要|我想要|换成|换为|改成|改为|"
    r"做成|设为|设成|设置为|调整为|保留|套用|搭配|请给我|选|要|"
    r"(?:字体|字号|配色|主色|背景色|版式|布局|按钮|动效|动画|风格|标题|正文)\s*[:：]|"
    r"\b(?:please use|use|choose|add|apply|switch to|change to|set to|keep|make it|i want|"
    r"(?:font|palette|layout|buttons?|motion|animation)\s*:)(?![A-Za-z]))"
    r"\s*(?:a\s+|an\s+|the\s+|一个|一种|一点|上)?\s*[\"'“「《]*$",
    re.I,
)


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def vocabulary(extra=None):
    labels = {}
    for group, entries in VOCAB.items():
        for entry in entries:
            words = entry.split("|")
            for word in words:
                labels[normalize(word)] = (group, words[0])
    if extra is None:
        extra = {}
    if not isinstance(extra, dict):
        raise ValueError("词典必须是 JSON 对象")
    for group, items in extra.items():
        if isinstance(items, list):
            items = {name: [] for name in items}
        if group not in VOCAB or not isinstance(items, dict):
            raise ValueError("请检查词典类别及格式")
        for name, aliases in items.items():
            if not isinstance(aliases, list):
                raise ValueError("别名需写成列表")
            for alias in [name, *aliases]:
                if not isinstance(alias, str) or not 1 <= len(alias.strip()) <= 64:
                    raise ValueError("词典条目需为 1 至 64 个字符")
                labels[normalize(alias)] = (group, name)
    words = "|".join(re.escape(k) for k in sorted(labels, key=len, reverse=True))
    return labels, re.compile(r"(?<![a-z0-9])(?:" + words + r"|胶囊|圆角|圆形|直角|描边|实心|#(?:[a-f0-9]{6}|[a-f0-9]{3}))(?![a-z0-9_-])")


def requests(text, vocab):
    labels, pattern = vocab
    result = set()
    for sentence in re.split(r"(?<=[。!?！？;；\n])|(?<=\.)\s+", _CODE.sub(" ", text)):
        if re.search(r"[?？]|^\s*(?:>|//|# |<!--)|[{}]|https?://", sentence):
            continue
        for part in re.split(r"[,，]", sentence):
            part = normalize(part)
            if not part or len(part) > 500 or SKIP.search(part):
                continue
            for match in pattern.finditer(part):
                lead = part[:match.start()]
                if not ACTION.search(lead):
                    continue
                label = match.group()
                item = labels.get(label, ("colors", label.upper()))
                if label in {"胶囊", "圆角", "圆形", "直角", "描边", "实心"}:
                    if "按钮" not in lead:
                        continue
                    item = ("buttons", label + "按钮")
                result.add(item)
    return result


def preferences(path, year, offset, extra=None):
    if not re.fullmatch(r"[+-](?:[01]\d|2[0-3]):[0-5]\d", offset) or not 1 <= year <= 9999:
        raise ValueError("请检查年份和时区偏移")
    delta = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    tz = timezone(delta if offset[0] == "+" else -delta)
    vocab = vocabulary(extra)
    totals = {k: Counter() for k in VOCAB}
    ids, copies, notes = set(), set(), set()
    for raw in _files(Path(path)):
        for conv in _rows(raw):
            if not isinstance(conv, dict) or not (
                isinstance(conv.get("mapping"), dict) or isinstance(conv.get("messages"), list)
            ):
                continue
            cid = _key(conv)
            for node, msg in _branch(conv, notes):
                if not isinstance(msg, dict):
                    continue
                author = msg.get("author")
                role = author.get("role") if isinstance(author, dict) else msg.get("role")
                meta, content = msg.get("metadata"), msg.get("content")
                if role != "user" or (
                    isinstance(meta, dict) and meta.get("is_visually_hidden_from_conversation")
                ) or (isinstance(content, dict) and content.get("content_type") == "user_editable_context"):
                    continue
                date = _date(msg.get("create_time", msg.get("created_at", msg.get("timestamp"))), tz, notes)
                key = (cid, str(msg.get("id") or node))
                if not date or date.year != year or key in ids:
                    continue
                ids.add(key)
                text = _text(msg)
                if not text:
                    continue
                hits = requests(text, vocab)
                if hits:
                    fingerprint = (cid, hashlib.sha256(normalize(text).encode("utf-8", "replace")).digest())
                    if fingerprint not in copies:
                        copies.add(fingerprint)
                        for group, name in hits:
                            totals[group][name] += 1
    return {"year": year, "offset": offset, **{
        k: dict(sorted(v.items(), key=lambda p: (-p[1], p[0]))) for k, v in totals.items()
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--offset", required=True)
    parser.add_argument("--dictionary", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.out.resolve() in {p.resolve() for p in (args.archive, args.dictionary) if p}:
            parser.error("输出路径不能覆盖输入")
        extra = json.loads(args.dictionary.read_text(encoding="utf-8-sig")) if args.dictionary else None
        data = preferences(args.archive, args.year, args.offset, extra)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError, TypeError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error):
        parser.error("无法生成候选，请检查对话导出、年份、时区偏移、词典格式和输出位置")


if __name__ == "__main__":
    main()
