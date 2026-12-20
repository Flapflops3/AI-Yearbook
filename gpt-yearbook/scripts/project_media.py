"""Private shortlist of local deliverables from explicitly consented Codex projects.

Only the registered project name and path are queried. Eligibility uses directory
and file names, not file contents. Confirm the picture before including a candidate.
"""
import argparse
from collections import Counter
from contextlib import closing
from datetime import date
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile

if __package__:
    from .media_index import IMAGES, VIDEOS, NOISE, SKIP, linked, local_path, project_day
else:
    from media_index import IMAGES, VIDEOS, NOISE, SKIP, linked, local_path, project_day


MAX_DEPTH, MAX_DIRS, MAX_ENTRIES = 5, 1500, 20000
BROAD = set("users user home documents chatgpt codex downloads desktop root work public shared "
            "projects repos tmp temp media music movies photos pictures videos windows system "
            "programdata appdata library applications data documents 文档 桌面 图片 下载 项目 共享".split())
BLOCK = re.compile(
    r"(?:^|[ _.-])(?:src|source[s]?|code|node_modules|scripts?|scripts?-src|modules?|packages?|"
    r"private|personal|secrets?|chats?|history|messages?|logs?|passwords?|tokens?|auth|cookies?|"
    r"login|sign[-_ ]?in|avatars?|face|photos?|selfie|users?|profile|emails?|session[s]?|"
    r"qr[-_ ]?code|qr|receipts?|contacts?|dm|mail|finance|identity|docs?|records?|credentials?|"
    r"cache|backups?|bak|tmp|temp|test[s]?|drafts?|raw|refs?|references?|assets?|resources?|"
    r"thumbs?|thumbnails?|data|input[s]?|materials?|frames?|sprites?|intermediate|staging|"
    r"qa|review|study|sample[s]?-source|cut|clips?|transitions?|art|recordings?|reports?|"
    r"debug|build|dist|bin|obj|config|settings|lib[s]?|vendor|venv|env|deps|fonts?|audio|"
    r"models?|db|tools?|windows|mac|server|client|plugins?|runtime|system|attachments?|"
    r"archive|downloads?|cloud|sync|appdata|packages?|workspace)(?:$|[ _.-])|"
    r"私人|个人|隐私|聊天|会话|对话|通讯录|自拍|照片|相册|家庭|日记|身份证|证件|银行|账单|"
    r"财务|医疗|病历|合同|发票|收据|密码|授权|登录|登陆|账户|账号|邮箱|邮件|微信|私信|付款|"
    r"二维码|扫码|签名|验证码|地址|证书|简历|工资|社保|密钥|人脸|真人|头像|本地分享|直播间|"
    r"源码|源代码|代码库|依赖|脚本|系统|配置|原片|原图|原始|原件|底图|源文件|原稿|原镜头|参考|"
    r"素材|材料|资料|数据|档案|备份|录屏|录制|录播|附件|实拍|下载|缓存|临时|样本|草稿|逐帧|"
    r"关键帧|首帧|末帧|序列帧|帧序列|缩略图|工作|调试|制作包|审片|试剪|控制台|对照|日志", re.I)
READY = re.compile(
    r"(?:^|[ _.-])(?:outputs?|exports?|deliverables?|release[s]?|finals?|demos?|showcase|"
    r"screenshots?|screen[-_ ]?captures?|previews?|renders?|posters?|finished|artwork|"
    r"showreels?|published|mockups?|screencaps?|presentation[s]?)(?:$|[ _.-])|"
    r"^covers?$|成品|宣传片|海报|效果图|截图|预览|展示|渲染图|演示|作品集|交付|成片|导出|"
    r"封面|定稿|最终|终稿|成稿|发布版|终版|样片|完成版|成图|样张|样图|完成稿|预告片", re.I)
FINAL = re.compile(r"成片|全片|终版|定稿|最终|发布版|导演剪辑版|\bfinal\b", re.I)
COVER = re.compile(r"(?:^|[ _.-])covers?(?:[ _.-]*\d+)?$", re.I)
FRAME = re.compile(r"^(?:[a-z]{0,2}[-_ ]?)?\d{1,8}(?:[._-]\d+)*$|(?:frame|shot|tile|帧)[-_ ]?\d+", re.I)


def check_chain(path, hidden=True):
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        if linked(info) or (hidden and part.name and (part.name.startswith(".") or getattr(info, "st_file_attributes", 0) & 6)):
            raise ValueError("拒绝链接、隐藏或系统目录")
    return info


def registered(state):
    db = local_path(state)
    if not re.fullmatch(r"state_\d+\.sqlite", db.name) or not stat.S_ISREG(check_chain(db, False).st_mode):
        raise ValueError("需要明确指定本机 Codex 状态数据库")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("PRAGMA query_only=ON")
        connection.execute("PRAGMA trusted_schema=OFF")
        return connection.execute("SELECT p.name, r.path FROM project_roots AS r "
                                  "JOIN projects AS p ON p.id = r.project_id").fetchall()


def safe_root(name, raw):
    if not raw or not name or not os.path.isabs(raw) or ".." in Path(raw).parts or BLOCK.search(name):
        raise ValueError("不在允许的项目范围")
    path = local_path(raw)
    home = Path.home()
    first = path.parts[1].casefold() if len(path.parts) > 1 else ""
    if (len(path.parts) < 3 or path in (home, *home.parents) or path.name.casefold() in BROAD
            or (first in {"users", "home"} and not path.is_relative_to(home))
            or (first not in {"users", "home", "tmp"} and BLOCK.search(first))
            or any(q.casefold() in {"public", "shared", "program files", "program files (x86)",
                                     "programdata", "system32", "共享", "公共"} for q in path.parts[1:])
            or path.parent.name.casefold() in {"home", "users", "public", "shared"}
            or path.name.casefold() != name.casefold() or any(BLOCK.search(q) for q in path.parts[2:])
            or not stat.S_ISDIR(check_chain(path).st_mode)):
        raise ValueError("不在允许的项目范围")
    return path


def index_projects(state, year, *, allow_local=False):
    if allow_local is not True or not 1000 <= year <= 9999:
        raise ValueError("请先获得读取登记项目成品的授权，并指定年份")
    roots = registered(state)
    items, skipped, seen, coverage = [], Counter(), set(), []

    def visit(folder, project, budget, depth=0, ready="", day=None):
        if budget["folders"] >= MAX_DIRS or budget["entries"] >= MAX_ENTRIES:
            skipped["limit"] += 1
            return
        budget["folders"] += 1
        with os.scandir(folder) as entries:
            for entry in entries:
                if budget["entries"] >= MAX_ENTRIES:
                    skipped["limit"] += 1
                    return
                budget["entries"] += 1
                name = entry.name
                if name.startswith((".", "~", "$")) or name.casefold() in SKIP or BLOCK.search(name):
                    continue
                file = Path(entry.path)
                suffix = file.suffix.lower()
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                    if not is_dir:
                        video = suffix in VIDEOS
                        if not video and suffix not in IMAGES:
                            continue
                        named = READY.search(file.stem) or FINAL.search(file.stem) or COVER.search(file.stem)
                        if depth and not (named or ready == "all" or (ready == "video" and video)):
                            continue
                        if NOISE.search(file.stem) or FRAME.search(file.stem):
                            continue
                    info = file.lstat()
                    if linked(info) or getattr(info, "st_file_attributes", 0) & 6:
                        skipped["links_or_hidden"] += 1
                        continue
                    if is_dir:
                        stamp = project_day(name) or day
                        if depth < MAX_DEPTH and (not stamp or stamp.year == year):
                            scope = ready if depth == 1 else ""
                            if READY.search(name):
                                scope = "video" if re.search("宣传片|样片|成片|预告片", name) else "all"
                            visit(file, project, budget, depth + 1, scope, stamp)
                        continue
                    if not stat.S_ISREG(info.st_mode) or file in seen:
                        continue
                    if info.st_size < (1024 if video else 4096):
                        continue
                    stamp = day or date.fromtimestamp(info.st_mtime)
                    if stamp.year != year:
                        continue
                    score = 50 * bool(FINAL.search(file.stem)) + 30 * bool(READY.search(file.stem))
                    score += 10 * video + max(0, 5 - depth)
                    seen.add(file)
                    items.append(dict(project=project, path=str(file), size=info.st_size, score=score,
                                      kind="video" if video else "image", date=stamp.isoformat(),
                                      date_source="directory" if day else "mtime"))
                except (OSError, OverflowError, ValueError):
                    skipped["unreadable"] += 1

    for name, raw in roots:
        try:
            root = safe_root(name, raw)
        except (ValueError, OSError, TypeError):
            skipped["unsafe_root"] += 1
            continue
        start = len(items)
        try:
            visit(root, name, Counter())
        except OSError:
            skipped["unreadable"] += 1
        coverage.append(dict(project=name, count=len(items) - start))
    items.sort(key=lambda row: (-row["score"], -row["size"], row["path"]))
    return dict(year=year, registered=len(roots), coverage=coverage, items=items, skipped=dict(skipped))


def main():
    cli = argparse.ArgumentParser(description="经授权后，只读登记项目路径，筛选年度成品候选")
    cli.add_argument("--allow-local", action="store_true", required=True)
    cli.add_argument("--state", required=True)
    cli.add_argument("--year", type=int, default=date.today().year)
    cli.add_argument("--out", default="work/project-index.json")
    args = cli.parse_args()
    tmp = None
    try:
        dest = local_path(args.out)
        if dest.suffix.lower() != ".json" or any(q.name.casefold() == "outputs" for q in dest.parents):
            cli.error("私有索引必须保存到交付目录之外")
        result = index_projects(args.state, args.year, allow_local=args.allow_local)
        check_chain(next(parent for parent in dest.parents if parent.exists()), False)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=dest.parent, delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(result, handle, ensure_ascii=False, indent=2)
        os.replace(tmp, dest)
    except (ValueError, OSError, sqlite3.Error):
        cli.error("请检查授权、本地状态库、年份及私有索引保存位置")
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
    print(f"登记 {result['registered']} 个目录，其中 {sum(bool(p['count']) for p in result['coverage'])} "
          f"个有候选，共 {len(result['items'])} 份")


if __name__ == "__main__":
    main()
