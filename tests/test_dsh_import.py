"""Use synthetic DSH event fixtures only."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gpt-yearbook/scripts"))
from dsh_import import convert, recognizes
from web_stats import analyze


def fixture(mid, ms=1767225600000, *, origin="user", text="继续"):
    return {"type": "user/message", "time": ms, "surfaceOp": "append",
            "data": {"role": "user", "source": {"kind": origin}, "id": mid,
                     "content": [{"type": "text", "text": text},
                                 {"type": "file", "attachment": {"name": "private.docx"}}]}}


def log(*events, **fields):
    head = dict(type="session", id="chat", version=4, isSeeded=False, delegationDepth=0)
    head.update(fields)
    return "\n".join(json.dumps(obj) for obj in (head, *events))


class DshImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.target = self.folder / "tmp.json"

    def save(self, data, name="session.v4.jsonl"):
        path = self.folder / name
        path.write_text(data, encoding="utf8")
        return path

    def test_export_across_years(self):
        zpath = self.folder / "dsh-session-chat.zip"
        a = fixture("a", 1767225599000)
        b = fixture("b")
        replace = fixture("ignored", text="hidden")
        replace['surfaceOp'] = {"op": "replace"}
        img = fixture("img")
        img["data"]["content"] = [{"type": "image", "attachment": {"name": "private.png"}}]
        root = log(a, b, replace, img, fixture("x", origin="plugin", text="hidden"),
                   {"type": "assistant/message", "data": {"text": "hidden"}})
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr('session.v4.jsonl', root)
            z.writestr('subagents/a/session.v4.jsonl', log(fixture("hidden"), id="other"))
            z.writestr('files/filehash/session.v4.jsonl', 'invalid')
            z.writestr('../escape', 'invalid')
        self.assertTrue(recognizes(zpath))
        self.assertEqual(convert([zpath, self.save(root)], self.target), self.target)
        self.assertFalse((self.folder.parent/"escape").is_file())
        s = self.target.read_text("utf8")
        self.assertNotIn("hidden", s)
        self.assertNotIn("private", s)
        self.assertEqual(len(json.loads(s)[0]["messages"]), 3)
        self.assertEqual(analyze([self.target], 2025, "+00:00")["messages"], 1)
        d = analyze([self.target], 2026, "+08:00", phrases=True)
        self.assertEqual(d["messages"], 3)
        self.assertEqual(d["echoes"]["short"][0]["exactCount"], 2)
        self.assertEqual(sum(d["web"]["lengths"]), 2)

    def test_nested_fork(self):
        cut = {"type": "session/end-seed", "data": {"inherited": True}}
        restored = {"type": "session/end-seed", "data": {}}
        child = self.save(log(fixture("a"), cut, fixture("b"), cut, fixture("c"), restored,
                              isSeeded=True, origin="rewind", id="child"))
        parent = self.save(log(fixture("a"), fixture("b"), version=2), "session.v2.jsonl")
        convert([child, parent], self.target)
        d = analyze([self.target], 2026, "+00:00")
        self.assertEqual(d["messages"], 3)
        self.assertEqual(d["conversations"], 2)

    def test_refuse_other_structures_and_conflicts(self):
        for data in ['{}', log(fixture("a", None)), log(fixture("a"), version=9),
                     log(fixture("a"), origin="subagent"), log(fixture("a"), isSeeded=True),
                     log(fixture("a"), fixture("a", text="conflict")), log(fixture("z"))+'\n{']:
            with self.assertRaises(ValueError):
                convert([self.save(data)], self.target)
            self.assertFalse(self.target.exists())
        self.assertFalse(recognizes(self.folder))
        with self.assertRaises(ValueError):
            convert([self.folder], self.target)
        self.target.write_text("keep")
        with self.assertRaises(FileExistsError):
            convert([self.save(log(fixture("u")))], self.target)
        self.assertEqual(self.target.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
