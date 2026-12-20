"""Bind trusted, locally authored HTML to reviewed facts without picking a style."""
import argparse
import json
from pathlib import Path

MARKER = "<!--YEARBOOK:DATA-->"


def bind(page, facts):
    """No layout, runtime, theme, component library or copy is inserted."""
    if page.count(MARKER) != 1:
        raise ValueError("在你编写的 HTML 中单独放置一次 " + MARKER)
    if not isinstance(facts, dict) or not facts:
        raise ValueError("仅接受已复核的统计对象")
    raw = json.dumps(facts, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    # A user quote may contain an HTML closing tag or a legacy script escape.
    safe = raw.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    return page.replace(MARKER, '<script type="application/json" id="yearbook-data">' + safe + '</script>')


def run():
    p = argparse.ArgumentParser(description="把核实过的统计嵌入本次独立编写的页面，不增加任何视觉样式")
    p.add_argument("--page", required=True, type=Path, help="只用本次自行编写或逐行审阅的页面")
    p.add_argument("--facts", required=True, type=Path, help="只用可进入个人成品的 JSON")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    try:
        for src in (a.page, a.facts):
            if src.is_symlink() or not src.is_file():
                raise ValueError("请选择本次准备的普通文件")
        if a.out.suffix.lower() != ".html" or a.out.is_symlink():
            raise ValueError("请指定新 HTML 文件")
        page = a.page.read_text(encoding="utf-8-sig")
        facts = json.loads(a.facts.read_text(encoding="utf-8-sig"))
        ready = bind(page, facts)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x", encoding="utf8", newline="\n") as fp:
            fp.write(ready)
        print(a.out.name)
    except FileExistsError:
        p.error("文件已存在，请指定新文件名")
    except (OSError, TypeError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    run()
