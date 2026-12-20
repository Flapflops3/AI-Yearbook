"""Run the supplied tool ZIP directly. Never expands user uploads into the tool folder."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import runpy
import sys

def main():
    if sys.version_info < (3,10):
        raise SystemExit("需要 Python 3.10 或更新版本，也可打开 Yearbook-Local.html\n"
                         "Use Python 3.10 or later, or open Yearbook-Local.html directly\n"
                         "Python 3.10 以降を使用するか、Yearbook-Local.html を直接開いてください")
    here=Path(__file__).resolve().parent
    sys.dont_write_bytecode=True
    base=here.parent if here.is_dir() and here.name=='tools' and not (here/'gpt-yearbook').exists() else here
    # Python imports from a ZIP prefix as well as an extracted directory
    sys.path.insert(0,str(base/'gpt-yearbook'/'scripts'))
    try:
        from language import resolve_lang
    finally:
        sys.path.pop(0)
    lang=resolve_lang()
    def message(zh,en,ja):
        return {'zh-CN':zh,'en':en,'ja':ja}[lang]
    hint=message(
        "用浏览器打开 Yearbook-Local.html，导入 ChatGPT 导出 ZIP 或对话 JSON。也可把 AI-Yearbook.zip 拖给 Codex，输入「用这个做我的年报」",
        'Open Yearbook-Local.html in a browser and choose a ChatGPT export ZIP or conversation JSON. Or drag AI-Yearbook.zip into Codex and type “Use this to make my yearbook in English”',
        'Yearbook-Local.html をブラウザーで開き、ChatGPT のエクスポート ZIP または会話の JSON を選びます。AI-Yearbook.zip を Codex にドラッグし「これを使って私の年鑑を日本語で作って」と入力することもできます')
    if len(sys.argv)==1 and here.is_dir() and (here/'Yearbook-Local.html').is_file():
        print(hint)
        return
    if len(sys.argv)==1 and not here.is_dir():
        target=Path("Yearbook-Local.html")
        with ZipFile(here) as app:
            if not target.exists():
                with target.open("xb") as out:
                    out.write(app.read("Yearbook-Local.html"))
            elif target.is_symlink() or target.read_bytes()!=app.read("Yearbook-Local.html"):
                raise SystemExit(message("同名文件已存在，请保留原文件并改用空目录",
                    "A different file already exists here. Keep it and run the toolkit in an empty directory",
                    "同じ名前のファイルがあります。元のファイルは残し、空のフォルダーで実行してください"))
        print(hint)
        return
    if here.is_dir():
        runpy.run_path(str(base/"gpt-yearbook/generate.py"),run_name="__main__")
        return
    with TemporaryDirectory(prefix="yearbook-app-") as folder:
        dest=Path(folder)
        with ZipFile(here) as app:
            total=0
            for item in app.infolist():
                key=item.filename
                if not key.startswith(("gpt-yearbook/scripts/","gpt-yearbook/assets/","gpt-yearbook/generate.py")) or item.is_dir():
                    continue
                parts=key.split("/")
                total+=item.file_size
                if total>40_000_000 or "\\" in key or ":" in key or any(v in ("",".","..") for v in parts):
                    raise ValueError(message("请检查年报工具包","Check the yearbook toolkit","年鑑のツール一式をご確認ください"))
                out=dest.joinpath(*parts)
                if not out.resolve().is_relative_to(dest.resolve()):
                    raise ValueError(message("请检查年报工具包路径","Check the file paths in the toolkit","ツール内のファイルパスをご確認ください"))
                out.parent.mkdir(parents=True,exist_ok=True)
                with out.open("xb") as f:
                    f.write(app.read(item))
        runpy.run_path(str(dest/"gpt-yearbook/generate.py"),run_name="__main__")
if __name__=="__main__":
    main()
