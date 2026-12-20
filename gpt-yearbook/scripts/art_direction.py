"""Bind a reviewed art brief to the embedded, display-approved gallery.

No paths, conversations, arbitrary CSS, script or externally fetched resources
are accepted. The browser samples only sanitized artwork already in the book.
"""
from pathlib import Path
import json
import math
import re

NUMERIC = {
    "radius": (0, 48),
    "stroke": (0, 4),
    "texture": (0, 1),
    "density": (0, 1),
    "motion": (0, 1),
    "letter_spacing": (-.04, .12),
    "anchor": (0, 1),
    "width": (.38, .56),
    "split": (0, 1),
    "title_scale": (.85, 1.35),
    "hatch": (0, 1),
}
PATTERNS = ("auto", "none", "line", "dot", "grain")
FIELDS = set(NUMERIC) | {"enabled", "references", "pattern"}
POSTER = re.compile(r"data:image/(?:png|jpeg|webp);base64,",re.ASCII)


def direction(d, gallery, assets):
    """Return (HTML data attributes, CSS, JS) for an approved edition."""
    empty = "", "", ""
    plan = d.get("art_direction", {})
    if not isinstance(plan, dict) or set(plan) - FIELDS:
        raise ValueError("art_direction 只接受已核实的美术参数")
    if type(plan.get("enabled", True)) is not bool:
        raise ValueError("art_direction.enabled 需要布尔值")
    if plan.get("enabled") is False:
        return empty
    gallery = gallery or []
    candidates = [i for i,row in enumerate(gallery)
                  if isinstance(row,dict) and isinstance(row.get("poster"),str)
                  and POSTER.match(row["poster"])]
    refs = plan.get("references", candidates)
    if not isinstance(refs, list) or any(type(k) is not int or k not in candidates for k in refs):
        raise ValueError("references 只能填写已获准展示的作品序号，从 0 开始")
    if not refs and not (set(plan) & (set(NUMERIC) | {"pattern"})):
        return empty
    params = {"refs": list(dict.fromkeys(refs)), "fixed": bool(d.get("palette"))}
    if ("references" not in plan and params["refs"] and type(d.get("focus")) is int
            and d["focus"] in params["refs"]):
        params["refs"].remove(d["focus"])
        params["refs"].insert(0,d["focus"])
    # At most twelve distinct reference works, retaining the first chosen cover.
    if len(params["refs"]) > 12:
        all_refs = params["refs"]
        params["refs"] = [all_refs[round(i * (len(all_refs)-1)/11)] for i in range(12)]
    for key,(least,most) in NUMERIC.items():
        if key in plan:
            n = plan[key]
            if type(n) not in (int,float) or not least <= n <= most or not math.isfinite(n):
                raise ValueError(f"art_direction.{key} 应介于 {least} 和 {most} 之间")
            params[key] = n
    pattern = plan.get("pattern","auto")
    if type(pattern) is not str or pattern not in PATTERNS:
        raise ValueError("pattern 可选 auto、none、line、dot 或 grain")
    params["pattern"] = pattern
    payload = json.dumps(params,allow_nan=False,ensure_ascii=True,separators=(",",":"))
    assets = Path(assets)
    css = (assets / "art-direction.css").read_text(encoding="utf-8")
    script = (assets / "art-direction.js").read_text(encoding="utf-8")
    return (' data-artwork="works"' if refs else ' data-artwork="brief"',
            "\n"+css, "\n;"+script.replace("/*__ART_BRIEF__*/{}",payload))
