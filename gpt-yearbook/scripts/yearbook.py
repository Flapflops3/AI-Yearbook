"""Build a private, offline, printable multilingual GPT yearbook. Python 3.10+."""
import argparse
import sys
from pathlib import Path
if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import base64
import json
import math
from embed_fonts import font_css
from language import using_language, current_lang, tr, month, track_name, heading, count
from asset_i18n import localize_asset
from field import landscape
from studio import reel, ledgers, typeprints, collection
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from string import Template

from archive_reader import read_archive
from insights import review_html, echoes, finale
from rhythm_view import rhythm_html
from peakdays import peakdays_html
from footprints import footprints_html
from edition import appearance, compose
from identity import identity, metrics as poster_stats

ASSETS = Path(__file__).resolve().parent.parent / "assets"
NAMES = ("orbit", "tide", "pulse")
from style_profile import legible

def zone(s):
    if not re.fullmatch(r"[+-](?:[01]\d|2[0-3]):[0-5]\d", s):
        raise ValueError("时区格式应为 +08:00 或 -05:00")
    return timezone((1 if s[0] == "+" else -1) * timedelta(hours=int(s[1:3]), minutes=int(s[4:])))


def obj(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("需要一个 JSON 对象")
    return data


def text(v, limit=60):
    if v is None:
        return ""
    if not isinstance(v, str) or len(v.strip()) > limit:
        raise ValueError(f"文案需要是 {limit} 字以内的文字，请按模板精简")
    return escape(" ".join(v.split()).rstrip("。；，！？.!?;:："))


def integer(x, hi=999999999):
    if type(x) is not int or not 0 <= x <= hi:
        raise ValueError("统计值必须是范围内的非负整数")
    return x


def ranking(raw):
    if not isinstance(raw, dict):
        raise ValueError("技能统计需要名称到会话数的映射")
    rows = []
    for name, count in raw.items():
        if not re.fullmatch(r"[a-zA-Z0-9][-a-zA-Z0-9_.:]{0,63}", name):
            raise ValueError("技能标识应使用有效的英文短名称")
        if integer(count):
            rows.append((name, count))
    return sorted(rows, key=lambda pair: (-pair[1], pair[0]))


def asset(name):
    raw = (ASSETS / name).read_text(encoding="utf-8")
    return localize_asset(name, raw, current_lang())

def render(d, theme="auto", *, custom="", cover_image=None, palette=None, tokens=None, gallery=None, lang=None):
    with using_language(lang or d.get("lang")):
        return _render(d, theme, custom, cover_image, palette, tokens, gallery)

def _render(d, theme, custom, cover_image, palette, tokens, gallery):
    d=dict(d)
    year = integer(d["year"], 9999)
    if year < 1000:
        raise ValueError("请输入四位年份")
    offset = d.get("offset")
    tz = ("UTC" + offset) if offset and zone(offset) else ""
    source = text(d.get("source"), tr(48, 84, 64))
    if not source:
        raise ValueError("source 需说明使用了哪些记录")
    demo = d.get("demo") is True
    monthly, messages, days, chats = [d.get(k) for k in ("monthly", "messages", "days", "conversations")]
    if monthly is not None:
        if not isinstance(monthly, list) or len(monthly) != 12:
            raise ValueError("monthly 需包含 12 个月的消息数")
        total = sum(integer(x) for x in monthly)
        if messages is not None and total != messages:
            raise ValueError("月份合计与消息总数不符")
        messages = total
    if messages is not None:
        integer(messages)
    if days is not None:
        integer(days, date(year, 12, 31).timetuple().tm_yday)
    if chats is not None:
        integer(chats)
    if messages is not None and any(n is not None and (n > messages or bool(n) != bool(messages)) for n in (days, chats)):
        raise ValueError("活跃天数、会话数与消息数不符")
    if monthly and days is not None and days < sum(x > 0 for x in monthly):
        raise ValueError("活跃天数少于有记录的月份数")
    daily = d.get("daily")
    if daily:
        check = [0]*12
        for day, n in daily.items():
            dt = date.fromisoformat(day)
            if dt.year != year or not integer(n):
                raise ValueError("逐日统计的日期或数量错误")
            check[dt.month-1] += n
        if check != monthly or len(daily) != days:
            raise ValueError("逐日统计与月度统计或活跃天数不符")
    asked = ranking(d.get("skills", {}))
    local = ranking(d.get("local_skills", {}))
    if asked and chats is not None and asked[0][1] > chats:
        raise ValueError("点名该技能的会话数超过总会话数")
    if theme == "auto":
        theme=d.get("theme","auto")
    if theme == "auto":
        theme="orbit"
    if theme not in NAMES:
        raise ValueError("未知的主题")
    stories = d.get("stories", [])
    if not isinstance(stories, list) or len(stories) > 6:
        raise ValueError("stories 最多 6 项")
    line,last=echoes(d.get("echoes",{}),text)
    if not (line or last or tokens or gallery or stories or messages or days or chats or asked or local or d.get("note")):
        raise ValueError("没有足够的年度素材，请确认年份或选择可核实的对话或作品")
    title = text(d.get("title"), tr(15, 46, 26)) or heading("GPT")
    intro = text(d.get("intro"), tr(45, 100, 60))
    if not intro:
        if days:
            intro = tr(f"这一年，有 {days:,} 天你给 GPT 发过消息",f"You sent messages to GPT on {count(days, 'day')}",f"GPT にメッセージを送ったのは {days:,} 日")
        elif asked or local:
            intro = tr("翻看今年常用的技能", "Your most used skills this year", "今年よく使ったスキル")
        else:
            intro = source
    if (d.get("rhythms") or d.get("reviewed")) and not tokens:
        raise ValueError("复核和节律需要同一份用量汇总")
    for entry in ("rhythms","echoes"):
        if d.get(entry):
            info=d[entry]
            if info.get("year",year)!=year or info.get("offset",offset)!=offset:
                raise ValueError("汇总的年份和时区需要一致")
            if tokens and info.get("before") and tokens.get("before") and info["before"]!=tokens["before"]:
                if datetime.fromisoformat(info["before"])!=datetime.fromisoformat(tokens["before"]):
                    raise ValueError("汇总截止时刻需要一致")
    parts = []

    def page(label, cls, content):
        parts.append((label,cls,content))

    def label(cn):
        return f'<div class="eyebrow"><b>{cn}</b></div>'

    photo = ""
    if cover_image:
        raw = Path(cover_image).read_bytes()
        fmt = "jpeg" if raw.startswith(b"\xff\xd8\xff") else "png" if raw.startswith(b"\x89PNG") else "webp" if raw[8:12]==b"WEBP" else None
        if not fmt:
            raise ValueError("封面图片仅支持 JPG / PNG / WebP")
        photo = f'<img class="userpic" src="data:image/{fmt};base64,{base64.b64encode(raw).decode("ascii")}" alt="">'
    if palette is None:
        palette=d.get("palette")
    if palette:
        palette=legible(palette)
        d["palette"]=palette
        custom += '\nhtml:root[data-theme="'+theme+'"]{--paper:%s;--ink:%s;--red:%s;--a:%s;--b:%s;--c:%s;--muted:color-mix(in srgb,var(--ink) 78%%,var(--paper));--wash:color-mix(in srgb,var(--ink) 16%%,var(--paper));--panel:var(--paper)}' % (*palette[:3],palette[2],palette[3],palette[1])
    kind,track=identity(d,gallery,theme)
    poster_values,pulse=poster_stats(d,tokens,gallery)
    styles = appearance(d)
    for key,opts in {"layout":"auto center editorial poster","button":"auto glass solid quiet square round","motion":"auto calm still","lettering":"auto geometric playful plain"}.items():
        if styles[key] not in opts.split():
            raise ValueError(f"{key} 应选用 {opts}")
    if gallery and cover_image:
        raise ValueError("精选作品与独立封面二选一")
    if gallery and not 1 <= len(gallery) <= 48:
        raise ValueError("精选作品应有 1 至 48 件")
    selected = gallery or ([] if cover_image or d.get('stage')=='sky' else typeprints(d,tokens))
    studio = bool(selected)
    score = "" if studio else landscape(monthly,year)
    cover = f"""
      <div class="covercopy">
        <h1>{title}</h1>
        <div class="year" aria-label="{year}">{''.join(f'<span>{n}</span>' for n in str(year))}</div>
        <p class="intro">{intro}</p>
        <button class="start" type="button" aria-label="{tr('向下滚动','Scroll down','下にスクロール')}"><i class="wheel" aria-hidden="true"></i></button>
      </div>"""
    if studio:
        start_id = integer(d.get("focus",0),47)
        cover = reel(selected,start_id,year,title,text(d.get("intro"),tr(45, 100, 60)),text,bool(gallery),bool(tokens))
    page(tr("卷首", "Cover", "表紙"), "cover", cover)
    if last:
        page(tr("口头禅", "Frequent phrases", "よく使う一言"),"catchphrase",last)
    if line:
        page(tr("高频长句", "Repeated lines", "繰り返した言葉"),"echo",line)
    if d.get("discoveries"):
        from discoveries import render as findings
        body=findings(d["discoveries"])
        if body:
            page(tr("年度发现", "Highlights", "今年の発見"),"discoveries",body)
    if tokens:
        page(tr("用量", "Usage", "使用量"),"usage",ledgers(tokens,text,d))
        page(tr("高峰日", "Peak days", "利用の多い日"),"peakdays",peakdays_html(tokens))
        page(tr("项目足迹", "Project history", "プロジェクトの歩み"),"footprints",footprints_html(tokens))
        if d.get('reviewed'):
            page(tr("项目复核", "Attribution", "集計の内訳"),"audit",review_html(d['reviewed'],tokens,text))
        if d.get('rhythms'):
            stats=d['rhythms']
            if stats['total']!=tokens['total'] or stats['responses']!=tokens['responses'] or stats['offset']!=d['offset']:
                raise ValueError("节律与用量须采用同一批记录、时间窗口和时区")
            page(tr("节律", "Rhythm", "リズム"),"rhythm",rhythm_html(stats))
    if messages or days or chats:
        metrics = [(messages,tr("条用户消息","message" if messages==1 else "messages","メッセージ")),
                   (chats,tr("段对话","chat" if chats==1 else "chats","会話")),
                   (days,tr("个活跃日","active day" if days==1 else "active days","利用日数"))]
        facts = "".join(f'<div class="fact"><strong>{n:,}</strong><span>{unit}</span></div>'
                        for n, unit in metrics if n is not None)
        chart = ""
        if monthly and messages:
            peak = max(monthly)
            m = monthly.index(peak) + 1
            peak_text = f"{m} 月，写下 {peak:,} 条消息" if monthly.count(peak)==1 else f"{monthly.count(peak)} 个月并列最高，每月 {peak:,} 条"
            tied = monthly.count(peak)
            peak_text = tr(peak_text,
                           f"{month(m)} · {count(peak, 'message')}" if tied==1 else f"{tied} months tied at {count(peak, 'message')} each",
                           f"{m}月に {peak:,} 件のメッセージ" if tied==1 else f"{tied} か月が {peak:,} 件で最多")
            bars = []
            for i,n in enumerate(monthly,1):
                active = "active" if i==m else ""
                bars.append(f'<button class="col {active}" data-month="{i}" data-n="{n:,}" '
                    f'aria-label="{month(i)} · {tr(f"{n:,} 条用户消息", count(n, "message"), f"{n:,}件")}" aria-pressed="{str(i==m).lower()}">'
                    f'<span class="stick" style="height:{100*n/peak:.3f}%"><b>{n:,}</b></span>'
                    f'<span class="mon">{i:02}</span></button>')
            chart = (f'<div class="chart"><div class="legend"><b id="picked" aria-live="polite">{month(m)} · {tr(f"{peak:,} 条",count(peak, "message"), f"{peak:,}件")}</b>'
                     f'<span>{tr("每月用户消息","Messages by month","月別のメッセージ数")}</span></div><div class="bars">{"".join(bars)}</div></div>')
        else:
            peak_text = tr("这一年的对话", "A year of chats", "一年の会話")
        page(tr("对话", "Chats", "会話"), "counts", f'<div class="headline">{label(tr("对话节奏", "Monthly activity", "月ごとの会話"))}<h2>{peak_text}</h2></div>'
             f'<div class="figures">{facts}</div>{chart}')
    if daily:
        peak = max(daily.values())
        streak = current = 0
        months = []
        for m in range(1,13):
            first = date(year,m,1)
            grid = []
            for j in range(31):
                dt = first + timedelta(days=j)
                if dt.month != m:
                    break
                val = daily.get(dt.isoformat(),0)
                current = current+1 if val else 0
                streak = max(streak,current)
                l = math.ceil(math.sqrt(val/peak)*4) if val else 0
                space = f' style="grid-column-start:{first.weekday()+1}"' if j==0 else ""
                grid.append(f'<i class="l{l}" title="{dt.isoformat()} · {tr(f"{val:,} 条",count(val, "message"),f"{val:,}件")}"{space}></i>')
            months.append(f'<div class="cal"><b>{tr(f"{m:02} 月", month(m), month(m))}</b><div>{"".join(grid)}</div></div>')
        page(tr("日历", "Calendar", "カレンダー"),"calendar",f'<div>{label(tr("活跃日历", "Activity calendar", "利用カレンダー"))}<h2>{tr(f"最长连续 {streak} 天发来消息",f"Longest streak · {streak} "+("day" if streak==1 else "days"),f"最長 {streak} 日連続で利用")}</h2></div>'
             f'<div class="months">{"".join(months)}</div><p class="small">{tr(f"周一至周日　·　单日最高 {peak:,} 条",f"Mon–Sun · Daily high of {peak:,}",f"月曜から日曜 · 1日の最多は {peak:,} 件")}</p>')
    for group, head, unit, metric in [(asked,tr("你点名的 Skill", "Skills you mentioned", "名前を挙げたスキル"),tr("对话数", "Chats", "会話数"),tr("点名该技能的对话数", "Chats that mention this skill", "このスキルに言及した会話数")),
                                      (local,tr("Codex 技能榜", "Top Codex skills", "よく使った Codex スキル"),tr("主会话数", "Main sessions", "メインセッション数"),tr("请求读取该技能的主会话数", "Main sessions that requested this skill file", "スキルの読み込みを依頼したメインセッション数"))]:
        if not group:
            continue
        rows = []
        for i,(k,n) in enumerate(group[:7]):
            rows.append(f'<li><span class="rank">{i+1:02}</span><span class="slug">{escape(k)}</span>'
                        f'<strong>{n:,}</strong><i style="width:{100*n/group[0][1]:.2f}%"></i></li>')
        page(tr("技能", "Skills", "スキル"),"skills",f'<div>{label(tr(f"共 {len(group)} 项",count(len(group), "skill"),f"全{len(group)}件"))}<h2>{head}</h2></div>'
             f'<div class="skill-list"><div class="skill-unit" title="{metric}">{unit}</div>'
             f'<ol aria-label="{metric}">{"".join(rows)}</ol></div>')

    for block in range(0, len(stories), 3):
        items = stories[block:block+3]
        cards, buttons = [], []
        for i,s in enumerate(items):
            if not isinstance(s, dict) or not s.get("title") or not s.get("body"):
                raise ValueError("每条片段都需要标题和正文")
            tag = text(s.get("tag"), tr(16,32,20)) or tr("年度片段", "Moments", "今年の思い出")
            when = text(s.get("date"), 12) or str(year)
            name = text(s["title"], tr(16,44,24))
            body = text(s["body"], tr(85,220,110))
            cards.append(f'<article class="card" data-stack="{i}"><div class="cardmeta">{when}<span>NO. {block+i+1:02}</span></div>'
                         f'<h3>{name}</h3><p>{body}</p><b>{tag}</b></article>')
            buttons.append(f'<button class="chapter" aria-pressed="{str(not i).lower()}"><span>{block+i+1:02}</span>{name}</button>')
        page(tr("片段", "Moments", "思い出"),"stories",f'<div>{label(tr("年度片段", "Moments", "今年の思い出"))}<h2>{tr("这一年，记得这些事","Moments to remember","心に残った出来事")}</h2>'
             f'<div class="index">{"".join(buttons)}</div></div><div class="stack" tabindex="0" aria-label="{tr("左右切换卡片","Switch cards","カードを切り替え")}">{"".join(cards)}</div>')
    closing = text(d.get("closing"), 24) or tr("把这一年，留在这里", "A year to remember", "この一年をここに")
    note = text(d.get("note"), 72)
    if not note and monthly and messages:
        active_count=sum(v>0 for v in monthly)
        note = tr(f"在有记录的 {active_count} 个月里，你一共发来 {messages:,} 条消息",
                  f"{count(messages, 'message')} across {count(active_count,'active month')}",
                  f"利用した {active_count} か月間で {messages:,} 件のメッセージ")
    notices = "　".join(text(w, 90) for w in d.get("warnings", []))
    if len(notices)>tr(230, 450, 310):
        raise ValueError("请把记录说明精简至 230 字以内")
    comparison = ""
    if d.get("compare") is not None:
        a,b = d["compare"]
        if not gallery or a==b or max(integer(a,47),integer(b,47))>=len(gallery):
            raise ValueError("请提供精选清单中两个不同的作品序号")
        captions=[text(gallery[i]["title"],64) for i in (a,b)]
        comparison = f"""<figure class="pair" data-before="{a}" data-after="{b}">
        <div class="reveal"><div class="leftshot"></div><div class="rightshot"></div>
          <div class="divider"><i></i></div><input type="range" min="0" max="100" value="52" aria-label="{tr('拖动对比两件作品','Drag to compare works','ドラッグして作品を比較')}">
        </div>
        <figcaption><button data-place="100">{captions[0]}</button><button data-place="0">{captions[1]}</button></figcaption>
        </figure>"""
        legend=text(d.get("compare_title"),50)
        caption=text(d.get("compare_note"),90)
        comparison=f'<div class="duet"><div><h2>{legend}</h2><p>{caption}</p></div>{comparison}</div>'
    song = track_name(track)
    music_credit=tr(f"原创配乐《{song}》", f"Original music · {song}", f"オリジナル曲「{song}」")
    creditline=text(d.get("credit"),100)
    if tr("原创配乐《","Original music · ","オリジナル曲「") not in creditline:
        creditline=(creditline+"　·　" if creditline else "")+music_credit
    credit=f'<b>{source}　{tz}</b><span>{notices}</span><span>{creditline}</span>'
    if gallery or len(selected)>2 or (d.get('portable') and selected):
        grid=collection(selected,text,typographic=not gallery)
        if d.get("closing") or d.get("note"):
            credit=f'<span>{text(d.get("closing"),24)}　{text(d.get("note"),72)}</span>'+credit
        page(tr("作品索引", "Selected works", "作品一覧") if gallery else tr("年度字图", "Word art", "言葉のアート"),"archive",
             comparison+grid+finale("", "",credit))
    else:
        page(tr("尾声", "Closing", "おわりに"),"closepage",finale(closing,note,credit))
    contents={**d,'portable_gallery':gallery or [],'edition_track':track_name(track)} if d.get('portable') else d
    pages=compose(parts,tokens,contents,year,source)
    html = asset("book.html")
    if studio:
        html = html.replace('<html lang=', '<html data-studio="true" lang=')
    shell = Template(html)
    studio_css = asset("studio.css") if studio or tokens else ""
    if d.get('portable'):
        studio_css+="\n"+asset("portable.css")
    interactive = asset("studio.js") if studio or tokens else ""
    history = asset("constellation.js") if not studio else ""
    sections={cls for _,cls,body in parts if body}
    if any('class="page supp-' in p[:100] for p in pages):
        studio_css+="\n"+asset("supplement.css")
    for name in [k for k in ("rhythm","peakdays","footprints","discoveries") if k in sections] + ["end","export","edition","poster"]:
        if name!="export":
            studio_css+="\n"+asset((name+".css"))
        if name!="edition":
            interactive+="\n"+asset((name+".js"))
    fontset = re.sub('data:(?:image/webp|video/mp4);base64,[^"]+', '', "".join(pages))
    dynamic = "查看用量阅读年报个人年报演示数据播放暂停收起无记录全部项目本月未检测到用量配乐关闭继续我的年度印记每月相对活跃度分享版仅展示概略统计千亿万条消息段对话个日件作品项技能保存海报《页边雨》《跳格子》"
    return shell.substitute(**styles, year=year, title=title, theme=theme, badge=tr("演示数据", "Sample data", "サンプル") if demo else tr("个人年报", "My yearbook", "私の年鑑"),
                            kind=kind,track=track,stats=poster_values,pulse=pulse,
                            brand=text(d.get('brand','GPT'),6),
                            pages="\n".join(pages), art=score, photo=photo,
                            style=font_css(fontset+dynamic+shell.template+"原版再看一次重试另存下载本次浏览可重新选择未录制屏幕环境请只选择所在的标签页当前浏览器无法录制请用桌面版或新版已取消导出成功生成导出失败权限后重试"+"退出全屏动效开启动效关闭回到开头保存成功停止录制请选择当前标签页已完成视频下载浏览此环境暂不支持录制使用桌面版取消失败请检查权限后再试需安装正在处理仅录年报窗口")+asset("book.css")+studio_css+custom,
                            music=base64.b64encode((ASSETS/(track+".ogg")).read_bytes()).decode("ascii"),
                            sound=asset("music.js"),
                            fx=history+interactive,
                            js=asset("motion.js")), theme, len(pages)


def main():
    cli = argparse.ArgumentParser(description="GPT 年报 · 分析、排版与导出")
    commands = cli.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("analyze")
    scan.add_argument("--lang", default="auto")
    scan.add_argument("archive", type=Path)
    scan.add_argument("--year", type=int, required=True)
    scan.add_argument("--offset", required=True)
    scan.add_argument("--samples", type=Path, help="仅在允许读取对话内容时，另存抽样摘录")
    scan.add_argument("--out", type=Path, required=True)
    for command in ("render","demo","showcase"):
        build = commands.add_parser(command)
        build.add_argument("--lang", default="auto", help="auto, zh-CN, en or ja")
        build.add_argument("--require-ten",action="store_true",help="检查十个阅读区是否完整，不用虚构数据补足")
        if command=="render":
            build.add_argument("input", type=Path)
            build.add_argument("--usage", type=Path)
            build.add_argument("--tokens", type=Path)
            build.add_argument("--reviewed", type=Path, help="已审阅的未关联用量汇总")
            build.add_argument("--rhythms", type=Path, help="与用量同一范围的时段统计")
            build.add_argument("--echoes", type=Path, help="仅传脱敏并获准展示的高频原句汇总")
            build.add_argument("--gallery", type=Path)
            build.add_argument("--root", action="append",default=[])
            build.add_argument("--allow-local", action="store_true", help="仅在使用者已授权指定作品范围后使用")
        build.add_argument("--cover",type=Path)
        for role in ("title","body","year"):
            build.add_argument("--font-"+role,type=Path)
        build.add_argument("--theme", choices=("auto",*NAMES),default="auto")
        build.add_argument("--out", type=Path,required=True)
    args = cli.parse_args()
    with using_language(getattr(args, "lang", "auto")):
        run(args, cli)

def run(args, cli):
    try:
        out = args.out
        out.parent.mkdir(parents=True,exist_ok=True)
        if args.command=="analyze":
            files = [args.archive, out] + ([args.samples] if args.samples else [])
            if len(set(p.resolve() for p in files)) != len(files) or any(p.suffix.lower() != ".json" for p in files[1:]):
                raise ValueError("输入、统计和摘录应分开，输出需为 JSON 文件")
            d = read_archive(args.archive,args.year,zone(args.offset), include_samples=bool(args.samples))
            samples = d.pop("samples")
            d.update(year=args.year,offset=args.offset,source=tr("所给 ChatGPT 导出记录", "ChatGPT export", "ChatGPT のエクスポート"))
            if args.samples:
                args.samples.parent.mkdir(parents=True,exist_ok=True)
                args.samples.write_text(json.dumps(samples,ensure_ascii=False,indent=2),encoding="utf-8")
            body = json.dumps(d,ensure_ascii=False,indent=2)
            for msg in d["warnings"]:
                print(msg)
            print(f'{args.year} · {d["messages"]} 条用户消息')
        else:
            if out.suffix.lower() != ".html":
                raise ValueError("网页需保存为 .html")
            demo = args.command!="render"
            tokens = gallery = None
            if demo:
                from showcase import showcase
                d,tokens,gallery=showcase()
            else:
                d = obj(args.input)
            if not demo and args.input.resolve()==out.resolve():
                raise ValueError("输入与输出文件路径相同")
            if not demo and args.tokens:
                tokens = obj(args.tokens)
                if tokens.get('warnings'):
                    for msg in tokens['warnings']:
                        print(msg)
                    d["warnings"] = d.get("warnings",[]) + [tr("Token 来源有缺口，仅计可核实的记录", "Some token records are missing. Only verified totals are shown", "トークンの記録に欠落があるため、確認できた分だけを集計")]
            if not demo:
                for section in ("reviewed","rhythms","echoes"):
                    if getattr(args,section):
                        d[section]=obj(getattr(args,section))
            if not demo and args.gallery:
                if not args.allow_local or not args.root:
                    raise ValueError("嵌入作品前请先取得读取许可并指定范围")
                from clips import prepare
                picks = json.loads(args.gallery.read_text(encoding="utf-8-sig"))
                if not isinstance(picks, list) or not 1<=len(picks)<=48:
                    raise ValueError("精选清单应是 1 至 48 条作品组成的数组")
                gallery = prepare(picks, args.root, d["year"], allow_local=True)
            if not demo and args.usage:
                u = obj(args.usage)
                if (d.get("year"),d.get("offset")) != (u.get("year"),u.get("offset")):
                    raise ValueError("本地技能统计与报告的年份、时区需要一致")
                d["local_skills"] = u["skills"]
                d["warnings"] = d.get("warnings",[]) + u.get("warnings",[])
            custom = ""
            for role in ("title","body","year"):
                f = getattr(args,"font_"+role)
                if f:
                    from embed_fonts import custom_css
                    custom += custom_css(f,role)
                    if role=="year":
                        custom += " .year{font-style:normal!important;font-weight:400!important}"
            if args.cover is not None and args.cover.resolve()==out.resolve():
                raise ValueError("不能覆盖输入素材")
            body,theme,n = render(d,args.theme,lang=current_lang(),custom=custom,cover_image=args.cover,palette=d.get('palette'),tokens=tokens,gallery=gallery)
            if args.require_ten and n!=10:
                raise ValueError(f"当前素材仅支持 {n} 个阅读区，请检查已授权汇总或取消十区检查")
            print(f"{theme} · {n} " + tr("个章节","sections","セクション"))
        out.write_text(body,encoding="utf-8")
    except (ValueError,OSError,KeyError,TypeError,AttributeError,RuntimeError) as e:
        cli.error(str(e))


if __name__=="__main__":
    main()
