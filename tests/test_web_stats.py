"""Synthetic web uploads. No account exports or personal paths are used."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "gpt-yearbook" / "scripts"))
from web_stats import analyze


def user(mid, body, stamp="2026-01-05T00:20:00Z", role="user"):
    return dict(id=mid, role=role, content=body, create_time=stamp)


def conv(cid, *msgs):
    return dict(id=cid, messages=list(msgs), title="PRIVATE_TITLE")


class WebStats(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def part(self, name, *rows):
        path = self.folder / name
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8-sig")
        return path

    def test_visible_only_across_uploads(self):
        repeated = user("aa", "继续", "2025-12-31T16:00:00Z")
        branch = {
            "conversation_id": "a",
            "current_node": "sel",
            "mapping": {
                "root": {"parent": None, "message": repeated},
                "sel": {"parent": "root", "message": user("ab", "$PRIVATE_SKILL")},
                "unused": {"parent": "root", "message": user("ac", "unused")},
            },
        }
        hidden = user("b0", "hidden")
        hidden["metadata"] = {"is_visually_hidden_from_conversation": True}
        old = user("b1", "old", "2025-12-31T15:59:59Z")
        new = user("b2", "new", "2026-12-31T16:00:00Z")
        content = {"content_type": "user_editable_context", "text": "not a prompt"}
        other = conv("b", old, new, hidden, user("b3", content), user("b4", "answer", role="assistant"),
                     user("b5", "bad", None), user("b6", "继续", "2026-12-31T15:59:59Z"))
        first = self.part("conversations-000.json", branch, other)
        path = self.folder / "data.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as f:
            f.writestr("sub/conversations_1.json", json.dumps([branch, conv("a", repeated, user("ad", "继续"))]))
            f.writestr("sub/conversations-002.json", json.dumps({"conversations":[conv("c", user("c0", "hi"))]}))
            f.writestr("sub/conversations-metadata.json", "this is not JSON")
            f.writestr("settings.json", "this is not JSON")
            f.writestr("chat.html", "should never be opened")
        self.part("conversations-003.json", conv("not-supplied", user("1", "ignored")))
        with patch.object(Path, "rglob", side_effect=AssertionError("must not scan")):
            d = analyze([first, str(path), first], 2026, "+08:00")
        self.assertFalse((self.folder / "sub").exists())
        self.assertEqual((d["messages"], d["days"], d["conversations"]), (5, 3, 3))
        self.assertEqual(d["daily"], {"2026-01-01": 1, "2026-01-05": 3, "2026-12-31": 1})
        self.assertEqual(d["monthly"], [4] + [0]*10 + [1])
        self.assertTrue(d["warnings"])
        self.assertNotIn("skills", d)
        self.assertNotIn("echoes", d)
        self.assertNotIn("samples", d)
        self.assertNotIn("PRIVATE", str(d))
        self.assertNotIn("继续", str(d))
        self.assertNotIn(str(self.folder), str(d))
        hours = [0]*24
        hours[0], hours[8], hours[23] = 1, 3, 1
        self.assertEqual(d["web"], dict(
            hours=hours, weekdays=[3,0,0,2,0,0,0], lengths=[4,1,0,0], followups=1, longest=3))

    def test_lengths(self):
        prompts = ["甲", "甲"*5+" \t\n"+"乙"*5,
                   "甲"*11, {"parts": [{"type": "text", "text": "B"*50}]},
                   [{"type": "input_text", "text": "B"*51}], "丙"*200,
                   "丁"*201, "A"*5000, {"parts": [{"asset_pointer": "asset"}]}, "   "]
        row = conv("1", *(user(i+1, body, stamp=1767225600000) for i, body in enumerate(prompts)))
        p = self.part("conversations.json", row)
        data = analyze([p], 2025, "-04:30")
        self.assertEqual(data["web"]["lengths"], [2,2,2,2])
        self.assertEqual(data["web"]["hours"][19], 10)
        self.assertEqual(data["web"]["longest"], 10)
        self.assertEqual(data["messages"], 10)
        self.assertEqual(data["web"]["weekdays"][2], 10)
        self.assertEqual(data["offset"], "-04:30")

    def test_permission_and_runs(self):
        marker = "EXCLUDED_STORY"
        text = "<script>EXCLUDED_STORY</script>"
        p1 = self.part("conversations_000.json",
                       conv("1", user(1, "继续"), user(2, "继续"), user(3, text)),
                       conv("2", user(1, "继续", "2026-01-06T09:30:00Z")))
        p2 = self.part("conversations_001.json",
                       conv("1", user(4, "继续"), user(5, text), user(6, text), user(7, " 好的 "),
                            user(8, "好的"), user(9, "好的，请继续")))
        d = analyze([p1,p2], 2026, "+00:00", phrases=True)
        self.assertNotIn(marker, str(d))
        self.assertNotIn("好的，请继续", str(d))
        self.assertTrue(d["echoes"]["restricted"])
        self.assertEqual(d["echoes"]["short"], [
            dict(text="继续", exactCount=4, count=4, threads=2, days=2, run=2),
            dict(text="好的", exactCount=2, count=2, threads=1, days=1, run=2)])
        p3 = self.part("conversations.json", conv("3", user(1, text), user(2, text)))
        self.assertNotIn("echoes", analyze([p3], 2026, "+00:00", phrases=True))
        with self.assertRaises(ValueError):
            analyze([p1], 2026, "+00:00", phrases="false")

    def test_bad_inputs(self):
        good = self.part("conversations.json", conv("c", user(1,"hello")))
        bad = self.part("other.json", {})
        self.part("d.json", conv("empty"))
        z = self.folder / "kit.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("other.json", "[]")
        for paths in [None, [], [self.folder], [z], [bad], [self.folder/"d.json"], [self.folder/"missing.json"]]:
            with self.assertRaises(ValueError):
                analyze(paths, 2026, "+08:00")
        for year in [True, 2024, 999, None, "2026"]:
            with self.assertRaises(ValueError):
                analyze([good], year, "+08:00")
        for offset in ["+24:00", "GMT", "08:00", "+08:60", 8]:
            with self.assertRaises(ValueError):
                analyze([good], 2026, offset)


if __name__ == "__main__":
    unittest.main()
