"""Synthetic fixtures only. Run with Python -B to avoid writing a script cache."""
from datetime import timezone, timedelta
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "gpt-yearbook" / "scripts"))
from archive_reader import read_archive, _rows

TZ = timezone(timedelta(hours=8))


def msg(mid, text, when="2025-01-01T12:00:00Z", role="user"):
    return {"id": mid, "author": {"role": role}, "create_time": when,
            "content": {"content_type": "text", "parts": [text]}}


def conv(cid, *messages):
    mapping = {"root": {"message": None, "parent": None}}
    parent = "root"
    for i, m in enumerate(messages):
        name = str(i)
        mapping[name] = {"parent": parent, "message": m}
        parent = name
    return {"conversation_id": cid, "mapping": mapping, "current_node": parent}


class TestReader(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.path = self.base / "conversations.json"

    def read(self, data, **opts):
        self.path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8-sig")
        return read_archive(self.path, 2025, TZ, **opts)

    def test_branch_and_timestamp(self):
        row = conv("A", msg("a", "$imagegen", "2024-12-31T16:00:00Z"),
                   msg("b", "$outside", "2025-12-31T16:00:00Z"),
                   msg("c", "请用 skill://pdf:pdf 和 $imagegen", 1735689600000),
                   msg("d", "$other", role="assistant"), msg("e", "$missing", None),
                   msg("f", "$other", role="system"), msg("g", "$other", role="tool"),
                   msg("h", "$before", "2024-12-31T15:59:59Z"),
                   msg("i", "$imagegen", "2025-12-31T15:59:59Z"))
        row["mapping"]["alternative"] = {"parent": "0", "message": msg("X", "$not-counted")}
        data = self.read([row])
        self.assertEqual(data["conversations"], 1)
        self.assertEqual(data["messages"], 3)
        self.assertEqual(data["days"], 2)
        self.assertEqual(data["skipped"], 1)
        self.assertEqual(data["monthly"], [2] + [0] * 10 + [1])
        self.assertEqual(data["daily"], {"2025-01-01": 2, "2025-12-31": 1})
        self.assertEqual(data["skills"], {"imagegen": 1, "pdf:pdf": 1})
        self.assertEqual(data["samples"], [])
        self.assertNotIn("$missing", str(data))

    def test_zip_and_directory(self):
        a = conv("a", msg("one", "用 $gsap-timeline 做动效"))
        b = conv("b", msg("one", "用 $gsap-timeline 和 [$imagegen](skill://imagegen) 做封面"))
        zfile = self.base / "data.zip"
        with zipfile.ZipFile(zfile, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("data/conversations-000.json", json.dumps([a, b]))
            z.writestr("data/conversations-001.json", json.dumps([a]))
            z.writestr("chat.html", "<h1>ignored</h1>")
            z.writestr("notes.json", json.dumps([conv("c", msg("x", "$ignored"))]))
        data = read_archive(zfile, 2025, TZ)
        self.assertFalse((self.base / "data").exists())
        self.assertEqual(data["messages"], 2)
        self.assertEqual(data["conversations"], 2)
        self.assertEqual(data["skills"], {"gsap-timeline": 2, "imagegen": 1})
        self.read([a])
        self.path.with_name("conversations-extra.json").write_text(json.dumps([b]), encoding="utf-8")
        self.assertEqual(read_archive(self.base, 2025, TZ), data)

    def test_private_content_and_samples(self):
        hidden = msg("0", "$hidden")
        hidden["metadata"] = {"is_visually_hidden_from_conversation": True}
        custom = msg("1", "$custom")
        custom["content"]["content_type"] = "user_editable_context"
        attached = msg("2", {"asset_pointer": "file://$imagegen"})
        visible = msg("3", "请整理记录 john@example.com 手机 13812345678 密码:HELLO " +
                      "使用 $design-taste-frontend，不要 $PATH 价格 $123 和 \x60$inline\x60 " +
                      "\x60\x60\x60bash\n$in-code\n\x60\x60\x60")
        row = conv("k", hidden, custom, attached, visible)
        data = self.read(row)
        self.assertEqual(data["messages"], 2)
        self.assertEqual(data["skills"], {"design-taste-frontend": 1})
        self.assertNotIn("请整理", str(data))
        samples = self.read(row, include_samples=True)["samples"]
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["month"], 1)
        self.assertIn("请整理", samples[0]["text"])
        for s in ["13812345678", "HELLO", "john@example.com", "in-code"]:
            self.assertNotIn(s, samples[0]["text"])
        many = self.read([conv("n", *(msg(str(i), f"这是一条消息 {i}") for i in range(30)))],
                         include_samples=True)
        self.assertEqual(len(many["samples"]), 3)

    def test_fallback(self):
        a = conv("a", msg("0", "$one"), msg("1", "$one"), msg("0", "$one"))
        a.pop("current_node")
        b = conv("b", msg("0", "$one"))
        b["mapping"]["0"]["parent"] = "0"
        c = {"messages": [{"role": "user", "content": "$two", "timestamp": "1735689600"}]}
        data = self.read({"conversations": [a, b, c, c, "bad"]})
        self.assertEqual(data["messages"], 4)
        self.assertEqual(data["skills"], {"one": 2, "two": 1})
        self.assertGreaterEqual(len(data["warnings"]), 2)
        data = self.read([conv("a", msg("one", "$example", "abc"))])
        self.assertEqual(data["conversations"], 0)
        self.assertEqual(data["days"], 0)
        self.assertEqual(data["skipped"], 1)
        self.assertTrue(data["warnings"])
        self.assertEqual(self.read([])["messages"], 0)

    def test_invalid(self):
        for data in ["", "[", "[{},]", "[{}] []", "{bad}", '"oops"', "{}", "[null]"]:
            self.path.write_text(data, encoding="utf-8")
            with self.assertRaises(ValueError, msg=data):
                read_archive(self.path, 2025, TZ)
        with zipfile.ZipFile(self.base / "bad.zip", "w") as f:
            f.writestr("secret.json", "[]")
        with self.assertRaises(ValueError):
            read_archive(self.base / "bad.zip", 2025, TZ)

    def test_streaming(self):
        item = conv("0", msg("1", "甲" * 180000))
        buffer = io.BytesIO(json.dumps([item, item, item], ensure_ascii=False).encode())
        rows = _rows(buffer)
        self.assertEqual(next(rows), item)
        self.assertLess(buffer.tell(), len(buffer.getvalue()))
        self.assertEqual(len(list(rows)), 2)
        for n in [65530, 65531, 65532, 65533, 65534, 65535, 65536, 65537]:
            raw = (" " * n + "[  {},\n{} \r\n] ").encode()
            self.assertEqual(list(_rows(io.BytesIO(raw))), [{}, {}])


if __name__ == "__main__":
    unittest.main()
