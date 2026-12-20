"""Run the supplied tool ZIP directly. Never expands user uploads into the tool folder."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import runpy
import sys

def main():
    if sys.version_info < (3,10):
        raise SystemExit("需要 Python 3.10 或更新版本，亦可直接使用 Yearbook-Local.html")
    here=Path(__file__).resolve().parent
    if len(sys.argv)==1 and here.is_dir() and (here/'Yearbook-Local.html').is_file():
        print("用浏览器打开同级 Yearbook-Local.html，导入 ChatGPT 导出 ZIP 或对话 JSON。也可把 AI-Yearbook.zip 直接拖给 Codex 并输入「用这个做我的年报」")
        return
    if len(sys.argv)==1 and not here.is_dir():
        target=Path("Yearbook-Local.html")
        with ZipFile(here) as app:
            if not target.exists():
                with target.open("xb") as out:
                    out.write(app.read("Yearbook-Local.html"))
            elif target.is_symlink() or target.read_bytes()!=app.read("Yearbook-Local.html"):
                raise SystemExit("同名文件已存在，请保留原文件并改用空目录")
        print("已准备 Yearbook-Local.html，打开后导入 ChatGPT 导出 ZIP 或对话 JSON。也可把 AI-Yearbook.zip 直接拖给 Codex，输入「用这个做我的年报」")
        return
    if here.is_dir():
        runpy.run_path(str(here/"gpt-yearbook/generate.py"),run_name="__main__")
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
                    raise ValueError("请检查年报工具包")
                out=dest.joinpath(*parts)
                if not out.resolve().is_relative_to(dest.resolve()):
                    raise ValueError("请检查年报工具包路径")
                out.parent.mkdir(parents=True,exist_ok=True)
                with out.open("xb") as f:
                    f.write(app.read(item))
        runpy.run_path(str(dest/"gpt-yearbook/generate.py"),run_name="__main__")
if __name__=="__main__":
    main()
