"""Index explicitly authorized local artwork. No media is opened, copied, or embedded.

Prefer the Codex project day (yyyy-mm-dd or a separately authorized
Codex-yyyy-mm-dd archive root), else use the local modification date.
Never follow links. A relocated day must be explicitly named by its real path.
Rank candidates for manual review by location, filename, format, and size only.
Keep the JSON private: it contains paths. Counts describe candidates, not works.
"""
import argparse
from collections import Counter
from datetime import date
import json
import os
from pathlib import Path
import re
import stat
import tempfile


IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".heic", ".heif", ".bmp"}
VIDEOS = {".mp4", ".m4v", ".webm", ".mov", ".mkv"}
SKIP = {
    "node_modules", "vendor", "deps", "dependencies", "site-packages", "venv", "env",
    "cache", "__pycache__", "temp", "tmp", "work", "scratch", "intermediate", "frames",
    "thumbnails", "thumbs", "icons", "sprites", "临时", "缓存", "逐帧", "图标", "缩略图",
}
# A plain page number (1000.png) is not enough to call an image a frame.
NOISE = re.compile(r"^0\d{3,5}$|(?:^|[-_ .])(?:frames?|帧)[-_ .]*\d+(?=$|[-_ .])|"
                   r"(?:^|[-_ .])(?:favicon|icon|thumb|thumbnail|sprite)(?:[-_ .\d]|$)|缩略图|图标", re.I)
FINAL = re.compile(r"(?:^|[-_. ])(?:final|cover|poster|master|export)(?:$|[-_. ])|成片|终版|最终|封面|定稿", re.I)


def project_day(value):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return None


def archive_day(value):
    return project_day(value[6:]) if value.casefold().startswith("codex-") else None


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) &
                                             stat.FILE_ATTRIBUTE_REPARSE_POINT)


def local_path(value):
    """Reject URI, UNC, mapped network drives and Windows device paths before I/O."""
    raw = os.fspath(value)
    portable = raw.replace("\\", "/")
    drive = os.name == "nt" and re.match(r"^[a-zA-Z]:/", portable)
    if not raw or "\x00" in raw or portable.startswith("//") or ":" in portable[2 if drive else 0:]:
        raise ValueError("请使用本机文件路径，不能使用网址或网络路径")
    p = Path(os.path.abspath(raw))
    if os.name == "nt":
        import ctypes
        if p.drive.startswith("\\") or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) == 4:
            raise ValueError("不能读取网络磁盘")
    return p


def index_media(roots, year, *, allow_local=False, exclude=()):
    if not allow_local or not roots:
        raise ValueError("请先获得读取本地作品的授权，并指定范围")
    if not 1000 <= year <= 9999:
        raise ValueError("年份必须是四位整数")
    skipped, items, seen = Counter(), [], set()
    coverage, visited = {}, set()
    roots = [local_path(p) for p in roots]
    omit = {local_path(p) for p in exclude}

    def excluded(p):
        return any(p == base or base in p.parents for base in omit)

    def inspect(p, *, optional=False):
        if excluded(p):
            skipped["excluded"] += 1
            return None
        try:
            info = p.lstat()
        except OSError as error:
            if optional and isinstance(error, FileNotFoundError):
                skipped["no_outputs"] += 1
                return None
            skipped["unreadable"] += 1
            return None
        if linked(info):
            skipped["links"] += 1
            return None
        return info

    def summary(project):
        if project not in coverage:
            day = project_day(project.parent.name) or archive_day(project.parent.name)
            coverage[project] = dict(date=day.isoformat() if day else "", project=project.name,
                                     count=0, image=0, gif=0, video=0, status="empty")
        return coverage[project]

    def add(p, info, folder=None):
        if p in seen:
            return
        seen.add(p)
        if not stat.S_ISREG(info.st_mode) or p.suffix.lower() not in IMAGES | VIDEOS:
            return
        video = p.suffix.lower() in VIDEOS
        if NOISE.search(p.stem) or info.st_size < (1024 if video else 4096):
            skipped["noise"] += 1
            return
        folder = folder or next((q for q in p.parents if q.name.casefold() == "outputs"), None)
        project = folder.parent if folder else p.parent
        day = project_day(project.parent.name) or archive_day(project.parent.name)
        try:
            stamp = day or date.fromtimestamp(info.st_mtime)
        except (OverflowError, OSError, ValueError):
            skipped["unreadable"] += 1
            return
        if stamp.year != year:
            skipped["other_year"] += 1
            return
        score = 40 * bool(FINAL.search(p.stem)) + 25 * (p.parent == folder)
        score += 12 * video + min(10, info.st_size.bit_length() - 10)
        row = summary(project)
        row["count"] += 1
        row["video" if video else "gif" if p.suffix.lower() == ".gif" else "image"] += 1
        row["status"] = "available"
        items.append(dict(path=str(p), kind="video" if video else "image", size=info.st_size,
                          date=stamp.isoformat(), date_source="directory" if day else "mtime",
                          project=project.name, score=score))

    def walk(p, level, folder=None):
        # Never enumerate a project's other files. Test just its outputs path.
        if p in visited:
            return
        visited.add(p)
        if level == 2:
            out = p / "outputs"
            info = inspect(out, optional=True)
            if info is not None and stat.S_ISDIR(info.st_mode):
                walk(out, 3, out)
            return
        row = summary(folder.parent) if folder else None
        try:
            with os.scandir(p) as entries:
                for e in entries:
                    if row and row["status"] == "empty":
                        row["status"] = "no_candidates"
                    name = e.name.casefold()
                    if name.startswith("."):
                        continue
                    if level == 0:
                        day = project_day(name)
                        if not day or day.year != year:
                            continue
                    if level >= 3 and (name in SKIP or name.endswith(("-deps", "_deps", "-frames", "_frames"))):
                        skipped["ignored_dirs"] += 1
                        continue
                    path = Path(e.path)
                    try:
                        if e.is_symlink():
                            skipped["links"] += 1
                            continue
                        if not e.is_dir(follow_symlinks=False):
                            if level < 3 or path.suffix.lower() not in IMAGES | VIDEOS:
                                continue
                    except OSError:
                        skipped["unreadable"] += 1
                        continue
                    info = inspect(path)
                    if info is None:
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        walk(path, level + 1, folder)
                    elif level >= 3:
                        add(path, info, folder)
        except OSError:
            skipped["unreadable"] += 1
            if row and not row["count"]:
                row["status"] = "unreadable"

    for p in roots:
        base = p.name.casefold() == "codex" and p.parent.name.casefold() == "documents"
        archive = archive_day(p.name)
        outputs = p.name.casefold() == "outputs"
        if not base and not archive and not outputs and p.suffix.lower() not in IMAGES | VIDEOS:
            raise ValueError("仅允许已授权的 Documents/Codex、Codex-YYYY-MM-DD 转存目录、outputs 或具体图片和视频")
        if archive and archive.year != year:
            skipped["other_year"] += 1
            continue
        if any(inspect(parent) is None for parent in reversed(p.parents)):
            continue
        info = inspect(p)
        if info is None:
            continue
        if stat.S_ISDIR(info.st_mode):
            if base or archive or outputs:
                walk(p, 0 if base else 1 if archive else 3, p if outputs else None)
        else:
            add(p, info)
    items.sort(key=lambda m: (-m["score"], -m["size"], m["path"]))
    rows = sorted(coverage.values(), key=lambda row: (row["date"], row["project"]))
    return {"year": year, "items": items, "skipped": dict(skipped), "coverage": rows}


def main():
    cli = argparse.ArgumentParser(description="仅在已获许可时建立私有图片与视频候选索引")
    cli.add_argument("--allow-local", action="store_true", required=True)
    cli.add_argument("--root", action="append", required=True)
    cli.add_argument("--exclude", action="append", default=[])
    cli.add_argument("--year", type=int, required=True)
    cli.add_argument("--out", required=True)
    args = cli.parse_args()
    try:
        out = local_path(args.out)
        if out.suffix.lower() != ".json" or any(q.name.casefold() == "outputs" for q in out.parents):
            cli.error("请将包含本地路径的私有索引保存至工作目录的 JSON 文件")
        result = index_media(args.root, args.year, allow_local=args.allow_local, exclude=args.exclude)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=out.parent, encoding="utf-8", delete=False) as f:
                tmp = Path(f.name)
                json.dump(result, f, ensure_ascii=False, indent=2)
            os.replace(tmp, out)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)
    except ValueError as err:
        cli.error(str(err))
    except OSError:
        cli.error("无法保存私有索引，请检查工作目录权限")
    rows = result["coverage"]
    print(f"检查 {len(rows)} 个项目，其中 {sum(bool(r['count']) for r in rows)} 个有候选素材，"
          f"共 {len(result['items'])} 件，跳过链接 {result['skipped'].get('links', 0)} 项，"
          f"读取受限 {result['skipped'].get('unreadable', 0)} 项")


if __name__ == "__main__":
    main()
