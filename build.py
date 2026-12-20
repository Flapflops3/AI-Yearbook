"""Build shareable ZIPs from the checked-in Skill and the offline generator."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'gpt-yearbook'
DIST = ROOT / 'dist'

def main():
    DIST.mkdir(exist_ok=True)
    offline = DIST / 'Yearbook-Local.html'
    subprocess.run([sys.executable, str(ROOT / 'tools/build_offline.py'), '--out', str(offline)], check=True)
    allowed = {'.md', '.py', '.js', '.css', '.cjs', '.html', '.ogg', '.txt',
               '.yaml', '.ps1', '.cs'}
    extras = {'assets/fonts/index.json', 'assets/fonts/slices.zip'}
    paths = [src for src in sorted(SOURCE.rglob('*')) if src.is_file()
             and not src.is_symlink() and '__pycache__' not in src.parts
             and (src.suffix in allowed or src.relative_to(SOURCE).as_posix() in extras)]
    start = (SOURCE / 'START.md').read_text(encoding='utf8').replace(
        '(references/', '(gpt-yearbook/references/').replace(
        '和对应的 references/art-direction.md', '和对应的 gpt-yearbook/references/art-direction.md')
    for path in (DIST / 'AI-Yearbook.zip', DIST / 'gpt-yearbook.zip'):
        with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
            if path.name == 'AI-Yearbook.zip':
                archive.writestr('START.md', start)
                archive.write(ROOT / 'tools/portable_main.py', '__main__.py')
                archive.write(offline, offline.name)
            for src in paths:
                archive.write(src, src.relative_to(ROOT).as_posix())
        with ZipFile(path) as archive:
            if archive.testzip():
                raise ValueError('Corrupt archive')
            print(path.name, len(archive.namelist()), 'files')
if __name__ == '__main__':
    main()
