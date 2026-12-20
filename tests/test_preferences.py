import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "gpt-yearbook" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from preferences import vocabulary, requests


class TestPreferences(unittest.TestCase):
    def test_filter(self):
        vocab = vocabulary()
        for text in ["我看到了思源宋体", "请不要用思源宋体", "能用思源宋体吗？", "使用思源宋体怎么样",
                     "之前用了思源宋体", "Avoid using Inter", "Can we use Inter?", "Don't use Inter",
                     "\x60\x60\x60请用蓝色\x60\x60\x60", "> 使用思源宋体", "配色不选蓝色", "去掉翻页动效"]:
            self.assertFalse(requests(text, vocab), text)
        self.assertEqual(requests("不要用红色，改成蓝色。标题用思源宋体，字体用 Source Han Serif", vocab),
                         {("colors", "蓝色"), ("fonts", "思源宋体")})
        self.assertEqual(requests("Use a two-column layout. Add parallax scrolling. Please use Inter", vocab),
                         {("layouts", "双栏"), ("motion", "视差滚动"), ("fonts", "Inter")})

    def test_cli(self):
        with TemporaryDirectory(dir=ROOT) as tmp:
            base = Path(tmp)
            source, vocab, target = base / "in.zip", base / "dict.json", base / "out.json"
            vocab.write_text(json.dumps({"fonts": {"品牌字体": ["Brand Sans"]}, "motion": ["自定义入场"]}))
            msgs = [{"id": i, "role": "user", "create_time": "2025-12-31T16:01:00Z", "content": text}
                    for i, text in enumerate(["请用思源宋体，使用思源宋体", "请用思源宋体，使用思源宋体",
                                              "标题用思源宋体", "字体用 Brand Sans", "按钮改成圆角",
                                              "配色用 #33aa00，布局用双栏。添加自定义入场",
                                              "使用黑体", "私密数据 abc@email.com 使用黑体"])]
            msgs[-2]["role"] = "assistant"
            msgs[-1]["create_time"] = "2025-12-31T15:59:59Z"
            with zipfile.ZipFile(source, "w") as f:
                data = {"id": "test", "messages": msgs}
                f.writestr("conversations-1.json", json.dumps([data, data]))
            subprocess.run([sys.executable, "-B", SCRIPTS / "preferences.py", source,
                            "--year", "2026", "--offset", "+08:00", "--dictionary", vocab, "--out", target],
                           check=True)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")),
                             {"year": 2026, "offset": "+08:00", "fonts": {"思源宋体": 2, "品牌字体": 1},
                              "colors": {"#33AA00": 1}, "layouts": {"双栏": 1},
                              "buttons": {"圆角按钮": 1}, "motion": {"自定义入场": 1}})


if __name__ == "__main__":
    unittest.main()
