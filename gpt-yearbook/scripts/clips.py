"""Prepare explicitly selected offline gallery media. Requires FFmpeg with WebP and x264.

The poster time is absolute in the source. Clips start at start, run for up
to 20 s and have no audio. Transparent GIFs use the entry color in the MP4.
Never serialize the input gallery or the private media index into a report.
"""
import base64
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

if __package__:
    from .media_index import index_media, linked, local_path
else:
    from media_index import index_media, linked, local_path


# Force individual media demuxers. Never interpret a disguised playlist or
# sequence, and never allow a MOV to open external track references.
FORMATS = {".png": "png_pipe", ".bmp": "bmp_pipe", ".jpg": "jpeg_pipe",
           ".jpeg": "jpeg_pipe", ".webp": "webp_pipe", ".gif": "gif",
           ".mkv": "matroska", ".webm": "matroska", ".mov": "mov",
           ".m4v": "mov", ".mp4": "mov", ".avif": "mov", ".heif": "mov", ".heic": "mov"}


def _seconds(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value < 0:
        raise ValueError("媒体时间须为非负的秒数")
    return value


def _url(mime, content):
    if not content:
        raise RuntimeError("所选时间没有画面，请检查素材的起点和封面时间")
    return "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")


def _convert(ffmpeg, path, when, filters, options):
    if any(linked(parent.lstat()) for parent in [*reversed(path.parents), path]):
        raise ValueError("素材路径含链接")
    fmt = FORMATS[path.suffix.lower()]
    cmd = [ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file",
           "-f", fmt, "-threads", "4"]
    if fmt == "mov":
        cmd += ["-enable_drefs", "0", "-use_absolute_path", "0"]
    seek = ["-ss", f"{when:.6f}"] if when else []
    if fmt != "gif":
        cmd += seek
    cmd += ["-i", str(path)]
    if fmt == "gif":
        cmd += seek
    cmd += ["-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
            "-map_metadata:s:v", "-1", "-map_chapters", "-1", "-fflags", "+bitexact",
            "-vf", filters, "-threads", "4", *options]
    env = os.environ.copy()
    env.pop("FFREPORT", None)
    try:
        return subprocess.run(cmd, shell=False, check=True, env=env, capture_output=True,
                              timeout=180).stdout
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError("本地媒体转码失败，请检查文件、时间和 FFmpeg 编码支持") from None


def _fit(limit, multiple=1):
    return (f"scale='min({limit},iw)':'min({limit},ih)':force_original_aspect_ratio=decrease:"
            f"force_divisible_by={multiple}:flags=lanczos,setsar=1")


def _clip(ffmpeg, path, start, duration, color):
    filters = _fit(1280, 2) + ",fps=24"
    if path.suffix.lower() == ".gif":
        r, g, b = bytes.fromhex(color[1:])
        filters += (f",format=rgba,split[fg][src];[src]lutrgb=r={r}:g={g}:b={b}:a=255[bg];"
                    "[bg][fg]overlay=shortest=1:format=rgb")
    with tempfile.TemporaryDirectory(prefix="yearbook-") as folder:
        target = local_path(Path(folder) / "clip.mp4")
        _convert(ffmpeg, path, start, filters + ",format=yuv420p",
                 ["-t", f"{duration:.6f}", "-c:v", "libx264", "-preset", "medium",
                  "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                  "-bsf:v", "filter_units=remove_types=6", "-f", "mp4", str(target)])
        return _url("video/mp4", target.read_bytes())


def prepare(gallery, roots, year, *, allow_local=False):
    """Return only public fields and embedded media, in the caller's chosen order."""
    if not gallery:
        return []
    if allow_local is not True or not roots:
        raise ValueError("精选作品需要先获本地读取许可，并指定允许的路径")
    paths = [local_path(entry["path"]) for entry in gallery]
    records = index_media(roots, year, allow_local=True)["items"]
    approved = {Path(record["path"]): record for record in records}
    jobs = []
    for path, entry in zip(paths, gallery):
        if path not in approved:
            raise ValueError("所选作品未命中授权范围内该年度的素材索引")
        color = entry.get("color", "#dedfd7")
        if not isinstance(color, str) or not re.fullmatch(r"#[a-fA-F0-9]{6}", color):
            raise ValueError("背景色须为带 # 的六位十六进制颜色")
        start = _seconds(entry.get("start", 0))
        at = _seconds(entry.get("at", start))
        duration = min(_seconds(entry.get("duration", 10)), 20)
        if duration < 1 / 24:
            raise ValueError("短片时长不能少于一帧")
        info = approved[path]
        public = {key: entry.get(key, "") for key in ("title", "kindlabel", "caption")}
        if not all(isinstance(text, str) for text in public.values()):
            raise ValueError("作品名称、类别和说明须为文本")
        public.update(color=color, date=info["date"])
        if "thumbnail_y" in entry:
            anchor = entry["thumbnail_y"]
            if type(anchor) is not int or not 0 <= anchor <= 100:
                raise ValueError("索引缩略图的纵向取景位置须为 0 至 100 的整数")
            public["thumbnail_y"] = anchor
        animated = info["kind"] == "video" or path.suffix.lower() == ".gif"
        jobs.append((Path(info["path"]), public, at, start, duration, animated))
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("请安装带 libwebp 和 libx264 的 FFmpeg")
    result = []
    for path, public, at, start, duration, animated in jobs:
        poster = _convert(ffmpeg, path, at if animated else 0, _fit(1600),
                          ["-frames:v", "1", "-c:v", "libwebp", "-quality", "92",
                           "-pix_fmt", "bgra", "-f", "webp", "pipe:1"])
        public["poster"] = _url("image/webp", poster)
        public["video"] = _clip(ffmpeg, path, start, duration, public["color"]) if animated else ""
        result.append(public)
    return result
