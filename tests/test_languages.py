"""Exercise the offline multilingual yearbook using only synthetic records."""
import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "gpt-yearbook" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from language import current_lang, resolve_lang, using_language
from showcase import showcase
from yearbook import render


class Languages(unittest.TestCase):
    def test_language_precedence(self):
        choices = [
            ("YEARBOOK_LANG", "ja-JP", "ja"),
            ("LC_ALL", "en_US.UTF-8", "en"),
            ("LC_MESSAGES", "zh_CN.UTF-8", "zh-CN"),
            ("LANGUAGE", "ja:en", "ja"),
            ("LANG", "en_GB", "en"),
        ]
        with patch.dict(os.environ, {key: val for key, val, _ in choices}, clear=True):
            self.assertEqual(resolve_lang("zh-CN"), "zh-CN")
            for key, _, expected in choices:
                with self.subTest(key=key):
                    self.assertEqual(resolve_lang("auto"), expected)
                os.environ[key] = "C"
            with self.assertRaises(ValueError):
                resolve_lang("invalid")

    def test_cli_showcase(self):
        labels = {
            "zh-CN": ("听见一条街", "导出视频", "我和 AI 的这一年"),
            "en": ("Street Sounds", "Export video", "My Year with AI"),
            "ja": ("通りの音を聴く", "動画を書き出す", "AI と過ごした一年"),
        }
        with tempfile.TemporaryDirectory() as folder:
            for lang in (*labels, None):
                with self.subTest(lang=lang):
                    auto = "en" if lang == "ja" else "ja"
                    expected = lang or auto
                    out = Path(folder) / f"{lang or 'auto'}.html"
                    command = [sys.executable, "-B", "-X", "utf8", str(SCRIPTS / "yearbook.py"),
                               "showcase", "--require-ten", "--out", str(out)]
                    if lang:
                        command.extend(["--lang", lang])
                    result = subprocess.run(command, env=dict(os.environ, YEARBOOK_LANG=auto),
                                            capture_output=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    html = out.read_text(encoding="utf-8")
                    title, export, shared_title = labels[expected]
                    self.assertRegex(html, rf'<html\b[^>]*\blang="{expected}"')
                    self.assertIn(f"<h1>{title}</h1>", html)
                    self.assertRegex(html, rf'id="savefilm"[^>]*>{export}</button>')
                    self.assertIn(shared_title, html)
                    self.assertEqual(html.count('<section class="page '), 10)

    def test_single_image_in_localized_toolkit(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is optional for text-only reports")
        with tempfile.TemporaryDirectory() as folder:
            picture = Path(folder) / "art.png"
            Image.new("RGB", (60, 80), "#1b508e").save(picture)
            for lang, title in (("en", "My Year with AI"), ("ja", "AI と過ごした一年"),
                                ("zh-CN", "我和 AI 的这一年")):
                with self.subTest(lang=lang):
                    out = Path(folder) / f"{lang}.html"
                    command = [sys.executable, "-B", "-X", "utf8", str(SCRIPTS.parent / "generate.py"),
                               "--image", "青 & Blue", str(picture), "--lang", lang, "--out", str(out)]
                    result = subprocess.run(command, capture_output=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    page = out.read_text(encoding="utf-8")
                    self.assertIn(f"<h1>{title}</h1>", page)
                    self.assertIn('data-name="青 &amp; Blue"', page)
                    self.assertIn("px-swatches", page)
                    self.assertIn("#1b508e", page.lower())
                    self.assertEqual(page.count('<section class="page '), 10)

    def test_render_translates_labels_only(self):
        # Use text that also appears in the UI to catch replacement in user data.
        with using_language("zh-CN"):
            report, tokens, _ = showcase()
        report.update(title="继续 & <Blue>", messages=1235, days=2,
                      monthly=[0, 1, 1234] + [0] * 9,
                      daily={f"{report['year']}-02-01": 1, f"{report['year']}-03-04": 1234})
        report["echoes"]["short"][0]["text"] = "保存海报"
        tokens["projects"][0]["name"] = "年度字图 & <Orig>"
        before = copy.deepcopy((report, tokens))
        counts = {"en": "Mar · 1,234 messages", "ja": "3月 · 1,234件", "zh-CN": "3 月 · 1,234 条"}
        with using_language("ja"):
            for lang, count in counts.items():
                with self.subTest(lang=lang):
                    html, _, _ = render(report, tokens=tokens, lang=lang)
                    self.assertEqual(current_lang(), "ja")
                    self.assertEqual((report, tokens), before)
                    self.assertIn("<h1>继续 &amp; &lt;Blue&gt;</h1>", html)
                    self.assertIn("年度字图 &amp; &lt;Orig&gt;", html)
                    self.assertIn("保存海报", html)
                    self.assertIn('data-month="3" data-n="1,234"', html)
                    self.assertRegex(html, rf'id="picked"[^>]*>{count}</b>')


if __name__ == "__main__":
    unittest.main()
