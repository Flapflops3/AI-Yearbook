"""Print a generated self-contained HTML yearbook using a local Chromium browser."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def browsers(selected):
    if selected:
        path = shutil.which(selected)
        if not path:
            raise ValueError("未找到指定浏览器，请用 --browser 指向浏览器可执行文件")
        yield Path(path).resolve()
        return

    paths = []
    if os.name == "nt":
        for root in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            if os.environ.get(root):
                paths.extend(Path(os.environ[root]) / app for app in (
                    "Google/Chrome/Application/chrome.exe",
                    "Microsoft/Edge/Application/msedge.exe",
                    "Chromium/Application/chrome.exe",
                ))
    elif sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            for app in ("Google Chrome", "Microsoft Edge", "Chromium"):
                paths.append(root / f"{app}.app/Contents/MacOS/{app}")
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable", "msedge", "chrome"):
        if path := shutil.which(name):
            paths.append(Path(path))
    yield from dict.fromkeys(p.resolve() for p in paths if p.is_file())


def print_pdf(source, target, browser=None):
    source, target = Path(source).resolve(), Path(target).absolute()
    if source.suffix.lower() not in {".htm", ".html"} or not source.is_file():
        raise ValueError("请指定可读取的本地 HTML 年报文件")
    if target.suffix.lower() != ".pdf" or target.is_dir() or target.resolve() == source:
        raise ValueError("请为输出文件指定独立的 .pdf 路径")
    engines = list(browsers(browser))
    if not engines:
        raise ValueError("未找到 Chrome、Edge 或 Chromium，可用 --browser 指定路径，或打开年报选择打印并另存为 PDF")
    target.parent.mkdir(parents=True, exist_ok=True)
    failures = []
    for engine in engines:
        # Never share cookies, extensions, settings or a running browser instance.
        with tempfile.TemporaryDirectory(prefix="yearbook-", ignore_cleanup_errors=True) as profile, \
             tempfile.TemporaryDirectory(dir=target.parent, prefix=".print-",
                                         ignore_cleanup_errors=True) as staging:
            partial = Path(staging) / "report.pdf"
            command = [
                str(engine), "--headless=new", "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--disable-extensions", "--disable-sync",
                "--disable-component-update", "--no-pdf-header-footer",
                f"--user-data-dir={profile}", f"--print-to-pdf={partial}", source.as_uri(),
            ]
            try:
                result = subprocess.run(
                    command, timeout=60, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except subprocess.TimeoutExpired:
                failures.append(f"{engine.name} 打印超时")
                continue
            except OSError:
                failures.append(f"{engine.name} 启动失败")
                continue
            if result.returncode == 0 and partial.is_file():
                with partial.open("rb") as stream:
                    valid = stream.read(5) == b"%PDF-"
                    stream.seek(max(0, partial.stat().st_size - 1024))
                    valid = valid and b"%%EOF" in stream.read()
                if valid:
                    # Existing PDFs remain intact unless printing completed successfully.
                    partial.replace(target)
                    return
            failures.append(f"{engine.name} 未生成完整 PDF")
    raise ValueError("，".join(failures) + "，请换用 --browser 指定其他浏览器，或在网页中打印并另存为 PDF")


def main():
    parser = argparse.ArgumentParser(description="使用本机浏览器生成离线年报的 PDF")
    parser.add_argument("html", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--browser", help="Chrome、Edge 或 Chromium 可执行文件路径")
    args = parser.parse_args()
    try:
        print_pdf(args.html, args.pdf, args.browser)
    except ValueError as error:
        parser.error(str(error))
    except OSError:
        parser.error("请检查输入文件、临时目录和输出目录的读写权限，并关闭正在占用目标 PDF 的应用")
    print(args.pdf)


if __name__ == "__main__":
    main()
