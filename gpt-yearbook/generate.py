"""Single-file entry point for assistants. Python 3.10+; no installation or network."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from language import tr, using_language, resolve_lang, heading, count
from yearbook import render, zone
from web_stats import analyze


def supplied(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(tr("只接受本次明确提供的普通文件",
                            "Choose an existing regular file. Directories and symbolic links are unsupported",
                            "ディレクトリやシンボリックリンクを避け、通常のファイルを指定してください"))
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
            raise ValueError(tr("请按来源分别制作，避免不同平台重复计入",
                                "Process each source separately to avoid counting conversations twice",
                                "重複集計を避けるため、出力元ごとに分けて作成してください"))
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
    platform={"chatgpt":"ChatGPT","dsh":"DeepSeek Harness","agent":tr("AI 助手","AI assistant","AI アシスタント")}[kind]
    d["source"]=platform+tr(" · 所给对话记录"," · Supplied chats"," · 提供された会話")
    d["brand"]={"chatgpt":"GPT","dsh":"DSH","agent":"AI"}[kind]
    d["title"]=heading(d["brand"])
    days=d['days']
    d["intro"]=tr(f"这一年，有 {days:,} 天你发来了消息",f"You sent messages on {count(days, 'day')} this year",f"今年、メッセージを送ったのは {days:,} 日")
    return d


def pictures(images,year):
    if not images:
        return None
    if len(images)>12:
        raise ValueError(tr("一次最多选择十二件图片作品", "Choose up to 12 images at a time",
                            "一度に指定できる画像は 12 点までです"))
    try:
        import base64,io
        from PIL import Image, ImageOps, UnidentifiedImageError
    except ImportError:
        raise ValueError(tr("图片模式需要 Pillow，可以去掉 --image 生成纯文字与数据版",
                            "Images require Pillow. Omit --image to use only text and statistics",
                            "画像には Pillow が必要です。文章と統計だけで作る場合は --image を外してください")) from None
    cards=[]
    for i,(name,raw) in enumerate(images,1):
        if not 1<=len(name.strip())<=24:
            raise ValueError(tr("作品短标题请控制在 1 到 24 字", "Use 1 to 24 characters per image title",
                                "画像のタイトルは 1〜24 文字で指定してください"))
        try:
            source = Image.open(supplied(Path(raw)), formats=("PNG", "WEBP", "JPEG", "GIF"))
        except UnidentifiedImageError:
            raise ValueError(tr(f"无法识别第 {i} 幅图片，请提供 PNG、WebP、JPEG 或 GIF",
                                f"Cannot read image {i}. Choose a PNG, WebP, JPEG or GIF file",
                                f"{i} 点目の画像を読み取れません。PNG、WebP、JPEG、GIF のいずれかを指定してください")) from None
        with source as im:
            if im.width*im.height>40_000_000:
                raise ValueError(tr("单幅图片请控制在 4000 万像素以内", "Each image must be at most 40 megapixels",
                                    "画像は 1 点あたり 4,000 万画素以内にしてください"))
            im.thumbnail((1440,1440))
            pic=ImageOps.exif_transpose(im).convert("RGBA")
            clean=Image.new("RGB",pic.size,(244,243,238))
            clean.paste(pic,mask=pic.getchannel("A"))
            # Use the same flattened image as the poster. Count only occupied palette entries.
            sample = clean.copy()
            sample.thumbnail((160, 160))
            frequencies = sample.quantize(colors=5).convert("RGB").getcolors(5)
            colors = ["#%02x%02x%02x" % rgb for _, rgb in sorted(frequencies, reverse=True)]
            buf=io.BytesIO()
            clean.save(buf,format="JPEG",quality=88,optimize=True)
            poster=base64.b64encode(buf.getvalue()).decode("ascii")
        cards.append(dict(title=name,kindlabel=tr("作品","Work","作品"),date=f"{year}",caption=name,
                          pixels=clean.size, colors=colors,
                          poster="data:image/jpeg;base64,"+poster, video=""))
    return cards


def generate(args):
    try:
        tz = zone(args.offset)
    except ValueError:
        raise ValueError(tr("时区格式应为 +08:00 或 -05:00",
                            "Use a UTC offset such as +08:00 or --offset=-05:00",
                            "UTC との時差は +08:00 または --offset=-05:00 の形式で指定してください")) from None
    now=datetime.now(tz)
    year=args.year or now.year
    facts={"year":year, "offset":args.offset, "source":tr("本次选定的作品","Selected works","選んだ作品"), "title":heading("AI"), "brand":"AI"}
    if args.files:
        facts=stats([supplied(p) for p in args.files],args.format,args.year,args.offset,args.phrases,args.personalize)
        year=facts['year']
    if not args.files and not args.image:
        raise ValueError(tr("请指定对话导出或允许展示的作品，使用 Codex 时先读 START.md",
                            "Provide a chat export or images you can share. For Codex, read START.md first",
                            "エクスポートした会話か、掲載できる作品を指定してください。Codex では先に START.md をお読みください"))
    if args.facts_out:
        if args.image or args.out is not None:
            raise ValueError(tr("请将 --facts-out 与 --image、--out 分开使用",
                                "Run --facts-out separately from --image and --out",
                                "--facts-out は --image や --out と分けて実行してください"))
        target=args.facts_out
        if target.suffix.lower()!='.json' or target.is_symlink():
            raise ValueError(tr("请选择新的 JSON 文件", "Choose a new .json file for --facts-out",
                                "--facts-out には新しい .json ファイルを指定してください"))
        # Hand the author facts without preset prose, presentation choices or attachments.
        fields=('year','offset','source','messages','conversations','days','monthly','daily','hours',
                'web','weekdays','lengths','skills','echoes','discoveries','warnings','longest','followups','peak','sizes')
        evidence={k:facts[k] for k in fields if k in facts}
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("x",encoding="utf8") as target_file:
            json.dump(evidence,target_file,ensure_ascii=False,indent=2,allow_nan=False)
        print(f"{target.name} · {year} · "+tr("仅供本次创作的本地统计","Local statistics for this yearbook","この年鑑用のローカル集計"))
        return
    gallery=pictures(args.image,year)
    facts['portable']=True
    result,theme,pages=render(facts,gallery=gallery)
    out=args.out or Path("Yearbook.html")
    if out.suffix.lower()!=".html" or out.is_symlink():
        raise ValueError(tr("输出请指定新的 .html 文件", "Choose a new .html file for --out",
                            "--out には新しい .html ファイルを指定してください"))
    if pages!=10 or not all(key in result for key in ('id="music"','id="savefilm"','id="remix"')):
        raise ValueError(tr("年报生成未完成", "The yearbook is incomplete", "年鑑の生成が完了しませんでした"))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(result)
    print(f"{out.name} · {year} · UTC{args.offset} · {pages} "+tr("个阅读区 · 保底版","sections","セクション"))
    if args.files:
        c,m,d=facts['conversations'],facts['messages'],facts['days']
        print(tr(f"所给记录中有 {c} 段对话，{m} 条用户消息，{d} 个活跃日",
                 f"{count(c,'chat')} · {count(m,'message')} · {count(d,'active day')}",
                 f"会話 {c} 件 · メッセージ {m} 件 · 利用日数 {d} 日"))
        for warning in facts.get("warnings",[]):print(warning)


class _Formatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix or tr("用法 ", "Usage ", "使い方 "))


class _Parser(argparse.ArgumentParser):
    def fail(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog} · {tr('错误', 'Error', 'エラー')} · {message}\n")

    def error(self, message):
        # Keep argparse translations local to this command, even in an embedded interpreter.
        if message.startswith("unrecognized arguments: "):
            flags = message.partition(": ")[2]
            message = tr(f"无法识别的参数 {flags}", message, f"不明な引数 {flags}")
        elif message.startswith("ambiguous option: "):
            message = tr("参数名不明确，请使用完整的选项名", message, "オプション名を省略せずに指定してください")
        elif match := re.match(r"argument ([\w/-]+): (.*)", message):
            option, detail = match.groups()
            if option == "--image":
                message = tr("--image 需要标题和图片路径", "--image requires a title and an image path",
                             "--image にはタイトルと画像のパスが必要です")
            elif detail.startswith("expected "):
                message = tr(f"{option} 需要一个参数值", message, f"{option} には値が必要です")
            elif detail.startswith("ignored explicit argument"):
                message = tr(f"{option} 无需参数值", message, f"{option} には値を指定できません")
            elif option == "--year":
                message = tr("请提供四位数字年份", "Enter a four-digit year", "西暦を 4 桁で指定してください")
            elif option == "--format":
                message = tr("--format 可选 auto、chatgpt、dsh 或 agent", message,
                             "--format は auto、chatgpt、dsh、agent から選んでください")
        self.fail(message)


def _parser():
    parser = _Parser(add_help=False, formatter_class=_Formatter,
                     description=tr("从明确提供的文件生成离线互动年报",
                                    "Build an offline interactive yearbook from the files you provide",
                                    "指定したファイルからオフラインで読めるインタラクティブな年鑑を作成"))
    inputs = parser.add_argument_group(tr("输入", "Input", "入力"))
    inputs.add_argument("files", type=Path, nargs="*", metavar=tr("文件", "FILE", "ファイル"),
                        help=tr("同一来源的对话记录，可传多份分片", "Chat exports from one source, including split files",
                                "同じサービスの会話記録。分割されたファイルも指定できます"))
    options = parser.add_argument_group(tr("选项", "Options", "オプション"))
    options.add_argument("-h", "--help", action="help",
                         help=tr("显示帮助并退出", "Show this help and exit", "ヘルプを表示して終了"))
    options.add_argument("--format", choices=("auto", "chatgpt", "dsh", "agent"), default="auto",
                         help=tr("对话格式，默认自动识别", "Chat format, automatically detected by default",
                                 "会話の形式。既定では自動判定"))
    options.add_argument("--year", type=int, metavar=tr("年份", "YEAR", "年"),
                         help=tr("四位年份，默认取最新的对话年份", "Four-digit year, defaults to the latest year in the chats",
                                 "西暦 4 桁。省略すると最後に会話した年を使用"))
    options.add_argument("--offset", default="+08:00", metavar=tr("时差", "OFFSET", "時差"),
                         help=tr("UTC 时差，默认 +08:00，负值请用 --offset=-05:00",
                                 "UTC offset, default +08:00. Use --offset=-05:00 for a negative offset",
                                 "UTC との時差。既定は +08:00。負の値は --offset=-05:00 の形式で指定"))
    options.add_argument("--image", nargs=2, action="append",
                         metavar=tr(("标题", "图片"), ("TITLE", "IMAGE"), ("タイトル", "画像")),
                         help=tr("添加允许展示的图片，最多十二幅", "Include up to 12 images you have permission to show",
                                 "掲載許可のある画像を最大 12 点まで追加"))
    options.add_argument("--phrases", action="store_true",
                         help=tr("经同意仅统计白名单中的常用短句", "With consent, count only phrases on the approved list",
                                 "同意を得たうえで、許可リストにある短い表現だけを集計"))
    options.add_argument("--personalize", action="store_true",
                         help=tr("获准后识别常见主题与变化，不输出原文",
                                 "With consent, identify recurring topics and changes without quoting messages",
                                 "許可を得たうえで、原文を引用せずに話題の傾向や変化を分析"))
    options.add_argument("--out", type=Path, metavar="HTML",
                         help=tr("指定新网页，默认 Yearbook.html", "New HTML file, default Yearbook.html",
                                 "新しい HTML ファイル。既定は Yearbook.html"))
    options.add_argument("--facts-out", type=Path, metavar="JSON",
                         help=tr("只输出统计 JSON，交给当前助手自行创作",
                                 "Save only the statistics as JSON for your assistant to design the yearbook",
                                 "アシスタントが年鑑を作れるよう、統計だけを JSON に保存"))
    options.add_argument("--lang", default="auto", metavar=tr("语言", "LANG", "言語"),
                         help=tr("语言可选 auto、zh-CN、en 或 ja，也接受地区标签",
                                 "Language for help and output. Choose auto, zh-CN, en or ja. Regional tags work too",
                                 "ヘルプと出力の言語。auto、zh-CN、en、ja のほか地域付きのタグも指定可能"))
    return parser


def _input_error(error):
    """Localize validation from the importers without changing their public exceptions."""
    message = str(error)
    if isinstance(error, PermissionError):
        return tr("无法访问文件，请检查读写权限", "Check the read and write permissions for the file",
                  "ファイルの読み書き権限を確認してください")
    if isinstance(error, zipfile.BadZipFile):
        return tr("无法读取 ZIP 文件，请检查导出包", "Cannot read the ZIP file. Check the export",
                  "ZIP ファイルを読み取れません。エクスポート内容を確認してください")
    if message in ("请输入四位年份", "请提供四位数字年份"):
        return tr(message, "Enter a four-digit year", "西暦を 4 桁で指定してください")
    if match := re.fullmatch(r"所给对话中未找到 (\d+) 年有时间记录的用户消息，请核对年份或补充文件", message):
        year = match[1]
        return tr(message, f"No dated user messages for {year}. Check the year or add files",
                  f"{year} 年の日付があるユーザーメッセージがありません。年を確認するかファイルを追加してください")
    if match := re.fullmatch(r"DSH 日志第 (\d+) 行格式不正确", message):
        return tr(message, f"Invalid DSH log entry on line {match[1]}", f"DSH ログの {match[1]} 行目の形式が正しくありません")
    translations = {
        "没有可用的用户消息日期，请确认数据文件": ("No user messages with valid dates. Check the export", "日付が有効なユーザーメッセージがありません。ファイルを確認してください"),
        "请仅指定已上传的 JSON 文件或导出 ZIP，不要提供目录或链接": ("Choose a conversation JSON file or an export ZIP", "会話の JSON ファイルかエクスポートした ZIP を指定してください"),
        "未找到 conversations.json 或 conversations-*.json 对话文件": ("Missing conversations.json or conversations-*.json", "conversations.json または conversations-*.json が見つかりません"),
        "单条对话过大或 JSON 损坏，请检查文件或拆分后再试": ("A chat is too large or the JSON is damaged. Check or split the file", "会話が大きすぎるか JSON が破損しています。ファイルを確認するか分割してください"),
        "对话 JSON 格式错误或文件不完整": ("Invalid or incomplete conversation JSON", "会話の JSON の形式が正しくないか、ファイルが不完全です"),
        "对话 JSON 数组不完整": ("Incomplete conversation JSON array", "会話の JSON 配列が不完全です"),
        "请提供 ChatGPT 导出的对话 JSON 数组或对象": ("Provide a JSON array or object from a ChatGPT export", "ChatGPT から出力した JSON 配列またはオブジェクトを指定してください"),
        "对话 JSON 末尾有多余内容": ("Unexpected content at the end of the conversation JSON", "会話の JSON の末尾に余分な内容があります"),
        "无法读取对话文件，请检查路径、UTF-8 编码和压缩包完整性": ("Cannot read chats. Check the path, UTF-8 encoding and archive integrity", "会話を読み取れません。パス、UTF-8 の文字コード、圧縮ファイルの破損を確認してください"),
        "未识别到对话结构，请检查导出的 conversations 文件": ("Unrecognized chat structure. Check the exported conversations file", "会話の構造を認識できません。エクスポートした conversations ファイルを確認してください"),
        "会话元数据不完整": ("Incomplete session metadata", "セッションのメタデータが不足しています"),
        "请逐一指定允许读取的 JSON、JSONL 或 NDJSON 文件": ("Select each authorized JSON, JSONL or NDJSON file individually", "読み取りが許可された JSON、JSONL、NDJSON ファイルを個別に指定してください"),
        "消息日志格式错误，请检查 UTF-8 编码及分行格式": ("Invalid chat log. Check UTF-8 encoding and line breaks", "ログの形式が正しくありません。UTF-8 の文字コードと改行を確認してください"),
        "未找到带有效时间的用户文本消息，请检查导出格式和时间字段": ("No dated user text messages. Check the export format and time fields", "有効な日時付きのユーザーテキストがありません。出力形式と時刻欄を確認してください"),
        "请提供只含一个根会话日志的 DSH 导出包": ("Choose a DSH export with exactly one root session log", "ルートにセッションログが 1 件だけある DSH エクスポートを指定してください"),
        "DSH 日志过大或已加密": ("The DSH log is too large or encrypted", "DSH ログが大きすぎるか暗号化されています"),
        "请提供 DSH 导出 ZIP 或不超过 512 MiB 的 JSONL 日志": ("Choose a DSH ZIP export or a JSONL log up to 512 MiB", "DSH の ZIP または 512 MiB 以下の JSONL ログを指定してください"),
        "DSH 日志单行超过 32 MiB": ("A DSH log line exceeds 32 MiB", "DSH ログに 32 MiB を超える行があります"),
        "无法识别 DSH 会话头": ("Unrecognized DSH session header", "DSH セッションのヘッダーを認識できません"),
        "尚未核验这个 DSH 日志版本": ("This DSH log version has not been verified", "このバージョンの DSH ログは未検証です"),
        "请选择主会话日志，子智能体记录不作为用户会话": ("Choose the main session log. Subagent records are excluded", "メインセッションのログを指定してください。サブエージェントの記録は集計対象外です"),
        "请分别提供各会话日志，不要拼接 JSONL": ("Supply each JSONL session log separately", "セッションごとに個別の JSONL ログを指定してください"),
        "DSH 用户消息缺少标识或内容结构异常": ("A DSH user message has no ID or malformed content", "DSH ユーザーメッセージの ID がないか、内容の形式に問題があります"),
        "DSH 用户消息缺少有效毫秒时间戳": ("A DSH user message lacks a valid millisecond timestamp", "DSH ユーザーメッセージに有効なミリ秒単位のタイムスタンプがありません"),
        "分叉会话缺少继承边界，无法排除重复记录": ("The session branch point is missing, so duplicate records cannot be excluded", "会話の分岐点が不明なため、重複を除外できません"),
        "重复的 DSH 消息标识对应不同内容，请只用一份版本": ("DSH messages with the same ID differ. Select a single version", "同じ ID の DSH メッセージの内容が異なります。どちらか一方を指定してください"),
        "DSH 会话文件无法读取，请核对导出包": ("Cannot read the DSH session. Check the export", "DSH セッションを読み取れません。エクスポート内容を確認してください"),
        "所给 DSH 日志中没有可统计的用户消息": ("No user messages to count in the DSH logs", "DSH ログに集計対象のユーザーメッセージがありません"),
    }
    return tr(message, *translations[message]) if message in translations else message


def main():
    # Read --lang before argparse processes --help, regardless of option order.
    with using_language("auto"):
        probe = _Parser(add_help=False, formatter_class=_Formatter)
        probe.add_argument("--lang", default="auto", metavar=tr("语言", "LANG", "言語"))
        selected, _ = probe.parse_known_args()
        try:
            lang = resolve_lang(selected.lang)
        except ValueError:
            _parser().fail(tr("--lang 可选 auto、zh-CN、en 或 ja", "Choose auto, zh-CN, en or ja for --lang",
                              "--lang は auto、zh-CN、en、ja から選んでください"))
    with using_language(lang):
        parser = _parser()
        args = parser.parse_args()
        try:
            generate(args)
        except FileExistsError:
            flag = "--facts-out" if args.facts_out else "--out"
            parser.fail(tr(f"文件已存在，请用 {flag} 指定新文件",
                           f"The file already exists. Choose a new file with {flag}",
                           f"ファイルが既に存在します。{flag} で新しいファイルを指定してください"))
        except (OSError, TypeError, ValueError, KeyError, RuntimeError, zipfile.BadZipFile) as e:
            parser.fail(_input_error(e))

if __name__=="__main__":
    main()
