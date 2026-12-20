"""Select local WOFF2 slices by Unicode range. See assets/fonts/SOURCES.txt."""
from base64 import b64encode
from bisect import bisect_left
import json
from pathlib import Path
from zipfile import ZipFile

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FAMILIES = {
    "CormorantGaramond": ("Year", "italic", "300 700"),
    "Manrope": ("Grotesk", "normal", "200 800"),
    "ResourceHanRoundedCN": ("Round", "normal", "400"),
    "ZCOOLQingKeHuangYou": ("Butter", "normal", "400"),
    "ZCOOLKuaiLe": ("Playful", "normal", "400"),
}


def _matches(ranges, codes):
    for spec in ranges.split(","):
        ends = spec[2:].split("-")
        pos = bisect_left(codes, int(ends[0], 16))
        if pos < len(codes) and codes[pos] <= int(ends[-1], 16):
            return True
    return False


def font_css(chars: str, families=None) -> str:
    """Embed local slices for the selected families; by default enable all five."""
    codes = sorted(map(ord, set(chars)))
    if isinstance(families, str):
        families = {families}
    elif families is not None:
        families = set(families)
    index = json.loads((FONTS / "index.json").read_text(encoding="utf-8"))
    chunks = ["/*\n" + (FONTS / "SOURCES.txt").read_text(encoding="utf-8")]
    for license_path in sorted(FONTS.glob("*-OFL.txt")):
        chunks.append(license_path.name + "\n" + license_path.read_text(encoding="utf-8"))
    chunks.append("*/")
    with ZipFile(FONTS / "slices.zip") as archive:
        for name, info in index.items():
            family, style, weight = FAMILIES[name.split("-")[0]]
            if families is not None and family not in families:
                continue
            if family not in {"Year", "Grotesk"} and not _matches(info["range"], codes):
                continue
            data = b64encode(archive.read(name + ".woff2")).decode("ascii")
            chunks.append(
                f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};"
                f"font-display:swap;src:url(data:font/woff2;base64,{data}) format('woff2');"
                f"unicode-range:{info['range']};}}"
            )
    return "\n".join(chunks)


def custom_css(path,role):
    if role not in {"title","body","year"}:
        raise ValueError("未知的字体用途")
    raw = Path(path).read_bytes()
    kind = {b"wOF2":"woff2", b"wOFF":"woff", b"\x00\x01\x00\x00":"truetype", b"OTTO":"opentype"}.get(raw[:4])
    if not kind:
        raise ValueError("请提供可嵌入的 TTF、OTF、WOFF 或 WOFF2 字体文件")
    family = "Custom"+role.title()
    mime = {"truetype":"ttf","opentype":"otf"}.get(kind,kind)
    data = b64encode(raw).decode("ascii")
    return (f"@font-face{{font-family:'{family}';font-weight:400;font-style:normal;"
            f"src:url(data:font/{mime};base64,{data}) format('{kind}');}}"
            f":root{{--{role}-custom:'{family}'}}")
