"""Single-file entry point for assistants. Python 3.10+; no installation or network."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from yearbook import render, zone
from web_stats import analyze


def supplied(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("只接受本次明确提供的普通文件")
    return path


def source_type(path):
    import dsh_import
    if dsh_import.recognizes(path):
        return "dsh"
    if path.suffix.lower() == ".zip" or path.stem.lower().startswith("conversations"):
        return "chatgpt"
    if path.suffix.lower() == ".json":
        with path.open("rb") as f:
            head = f.read(65536)
        if any(key in head for key in (b'"mapping"',b'"conversations"')):
            return "chatgpt"
    return "agent"


def stats(paths, kind, year, offset, phrases, personalize=False):
    if kind == "auto":
        kinds={source_type(p) for p in paths}
        if len(kinds)!=1:
            raise ValueError("请按来源分别制作，避免不同平台重复计入")
        kind=kinds.pop()
    with TemporaryDirectory(prefix="yearbook-") as temp:
        if kind != "chatgpt":
            if kind == "dsh":
                from dsh_import import convert
            else:
                from agent_import import convert
            temp_path=Path(temp)/"conversations.json"
            convert(paths, temp_path)
            paths=[temp_path]
        d=analyze(paths,"auto" if year is None else year,offset,phrases=phrases,personalize=personalize)
    platform={"chatgpt":"ChatGPT","dsh":"DeepSeek Harness","agent":"AI 助手"}[kind]
    d["source"]=platform+" · 所给对话记录"
    d["brand"]={"chatgpt":"GPT","dsh":"DSH","agent":"AI"}[kind]
    d["title"]={"chatgpt":"我和 GPT 的这一年","dsh":"我和 DSH 的这一年","agent":"我和 AI 的这一年"}[kind]
    d["intro"]=f"这一年，有 {d['days']:,} 天你发来了消息"
    return d


def pictures(images,year):
    if not images:
        return None
    if len(images)>12:
        raise ValueError("一次最多选择十二件图片作品")
    try:
        import base64,io
        from PIL import Image,ImageOps
    except ImportError:
        raise ValueError("图片模式需要 Pillow，可以去掉 --image 生成纯文字与数据版") from None
    cards=[]
    for i,(name,raw) in enumerate(images,1):
        if not 1<=len(name.strip())<=24:
            raise ValueError("作品短标题请控制在 1 到 24 字")
        with Image.open(supplied(Path(raw)),formats=("PNG","WEBP","JPEG","GIF")) as im:
            if im.width*im.height>40_000_000:
                raise ValueError("单幅图片请控制在 4000 万像素以内")
            im.thumbnail((1440,1440))
            pic=ImageOps.exif_transpose(im).convert("RGBA")
            clean=Image.new("RGB",pic.size,(244,243,238))
            clean.paste(pic,mask=pic.getchannel("A"))
            buf=io.BytesIO()
            clean.save(buf,format="JPEG",quality=88,optimize=True)
            poster=base64.b64encode(buf.getvalue()).decode("ascii")
        cards.append(dict(title=name,kindlabel="作品",date=f"{year}",caption=name,
                          pixels=clean.size,
                          poster="data:image/jpeg;base64,"+poster, video=""))
    return cards


def generate(args):
    zone(args.offset)
    now=datetime.now(zone(args.offset))
    year=args.year or now.year
    facts={"year":year, "offset":args.offset, "source":"本次选定的作品", "title":"我和 AI 的这一年", "brand":"AI"}
    if args.files:
        facts=stats([supplied(p) for p in args.files],args.format,args.year,args.offset,args.phrases,args.personalize)
        year=facts['year']
    if not args.files and not args.image:
        raise ValueError("请指定对话导出或允许展示的作品，使用 Codex 时先读 START.md")
    if args.facts_out:
        if args.image or args.out is not None:
            raise ValueError("统计导出与嵌图、网页输出分开进行")
        target=args.facts_out
        if target.suffix.lower()!='.json' or target.is_symlink():
            raise ValueError("请选择新的 JSON 文件")
        # Hand the author facts without preset prose, presentation choices or attachments.
        fields=('year','offset','source','messages','conversations','days','monthly','daily','hours',
                'web','weekdays','lengths','skills','echoes','discoveries','warnings','longest','followups','peak','sizes')
        evidence={k:facts[k] for k in fields if k in facts}
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("x",encoding="utf8") as target_file:
            json.dump(evidence,target_file,ensure_ascii=False,indent=2,allow_nan=False)
        print(f"{target.name} · {year} · 仅供本次创作的本地统计")
        return
    gallery=pictures(args.image,year)
    facts['portable']=True
    result,theme,pages=render(facts,gallery=gallery)
    out=args.out or Path("Yearbook.html")
    if out.suffix.lower()!=".html" or out.is_symlink():
        raise ValueError("输出请指定新的 .html 文件")
    if pages!=10 or not all(key in result for key in ('id="music"','id="savefilm"','id="remix"')):
        raise ValueError("年报生成未完成")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(result)
    print(f"{out.name} · {year} · UTC{args.offset} · {pages} 个阅读区 · 保底版")
    if args.files:
        print(f"所给记录中有 {facts['conversations']} 段对话，{facts['messages']} 条用户消息，{facts['days']} 个活跃日")
        for warning in facts.get("warnings",[]):print(warning)


def main():
    parser=argparse.ArgumentParser(description="从明确提供的文件生成离线互动年报")
    parser.add_argument("files",type=Path,nargs="*",help="同一来源的对话记录，可传多份分片")
    parser.add_argument("--format",choices=("auto","chatgpt","dsh","agent"),default="auto")
    parser.add_argument("--year",type=int)
    parser.add_argument("--offset",default="+08:00")
    parser.add_argument("--image",nargs=2,action="append",metavar=("标题","图片"))
    parser.add_argument("--phrases",action="store_true",help="经同意仅统计白名单中的常用短句")
    parser.add_argument("--personalize",action="store_true",help="获准后识别常见主题与变化，不输出原文")
    parser.add_argument("--out",type=Path,help="需要现成保底页面时指定 HTML 文件")
    parser.add_argument("--facts-out",type=Path,help="只输出统计 JSON，交给当前助手自行创作")
    args=parser.parse_args()
    try:
        generate(args)
    except FileExistsError:
        parser.error("年报已存在，请用 --out 指定新文件")
    except (OSError,TypeError,ValueError,KeyError,RuntimeError,zipfile.BadZipFile) as e:
        parser.error(str(e))

if __name__=="__main__":
    main()
