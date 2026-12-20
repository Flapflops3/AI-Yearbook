import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gpt-yearbook" / "scripts"))
import phrases


def row(kind, payload, stamp="2026-02-02T01:00:00Z"):
    return dict(timestamp=stamp, type=kind, payload=payload)


def msg(text, ident=None, stamp="2026-02-02T01:00:00Z", role="user", kinds=None):
    p = dict(type="message", id=ident, role=role, content=[dict(type="input_text", text=text)])
    if kinds:
        p["internal_chat_message_metadata_passthrough"] = dict(content_item_kinds=kinds)
    return row("response_item", p, stamp)


class TestPhrases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, sid, messages, *, compressed=False, **meta):
        records = [row("session_meta", dict(id=sid, **meta), "2026-01-01T00:00:00Z"), *messages]
        data = b"\n".join(json.dumps(rec, ensure_ascii=False).encode("utf8") for rec in records)
        path = self.root / ("rollout-" + sid + ".jsonl")
        if compressed:
            import zstandard
            data = zstandard.ZstdCompressor().compress(data)
            path = path.with_suffix(".jsonl.zst")
        path.write_bytes(data)

    def scan(self, **opts):
        return phrases.aggregate([self.root], 2026, "+08:00", allow_messages=True,
                                 before="2026-12-19T21:22:00+08:00", **opts)

    def test_consent_and_no_leaks(self):
        with self.assertRaises(PermissionError):
            phrases.aggregate([], 2026, "+08:00")
        self.write("example", [msg("继续"), msg("继续"), msg("private@example.com"), msg("private@example.com")])
        self.assertEqual(self.scan()["short"], [])
        with self.assertRaises(ValueError):
            self.scan(quotes=["private@example.com"])
        data = self.scan(review_safe=True)
        self.assertEqual(data["short"][0]["count"], 2)
        self.assertNotIn("example", json.dumps(data))

    def test_filters(self):
        self.write("old", [row("event_msg", dict(type="user_message", message="继续"))], compressed=True)
        self.write("active", [msg("继续")], source="cli")
        self.write("sub", [msg("继续")], source={"subagent":{}})
        self.write("sub2", [msg("继续")], parent_thread_id="other")
        self.write("main", [
            msg("继续", role="assistant"), msg("继续", kinds=["agents_md.instructions"]),
            msg("<send_user_message_question_reply>确定</send_user_message_question_reply>"),
            msg("这是用户的 AppPilot 远端操作模式"), msg("Message Type: NEW_TASK"),
            msg("<environment_context>injection</environment_context>"), msg("# AGENTS.md instructions"),
            msg("<in-app-browser-context>injection</in-app-browser-context>\n## My request:\n继续"),
            row("event_msg", dict(type="user_message", message="继续")),
            msg("# Files mentioned by the user:\nfile\n## My request for Codex:\n继续"),
            msg("继续", stamp="2026-12-19T13:22:00Z"), msg("继续", stamp="2025-12-31T15:59:59Z"),
        ])
        data = self.scan(quotes=["继续"], exclude_ids=["active"])
        self.assertEqual((data["threadCount"], data["messageCount"]), (2, 3))
        self.assertEqual(data["short"][0]["count"], 3)

    def test_branches_runs_and_normalization(self):
        self.write("one", [msg("继续", "id0"), msg("继续", "id1"), msg("继续吧", "id2")])
        self.write("two", [msg("继续", "id0", stamp="2026-02-03T02:00:00Z"),
                           msg("继续！", "id3", stamp="2026-02-03T02:00:00Z"),
                           msg("继续", "id4", stamp="2026-02-03T02:00:00Z")],
                   forked_from_id="one", timestamp="2026-02-03T01:00:00Z")
        self.write("three", [msg("请帮我设计一个好看的页面")] * 2)
        data = self.scan(review_safe=True)
        self.assertEqual(data["longestStreak"], 2)
        self.assertEqual(data["peakHour"], 9)
        self.assertEqual(data["messageCount"], 7)
        self.assertEqual(data["short"], [dict(text="继续", count=4, exactCount=3, rawExactCount=3,
                                              longerPrefixCount=1,
                                              days=2, threads=2, run=2)])
        self.assertEqual((data["onceCount"], data["distinctCount"]), (1, 3))
        self.assertEqual(data["long"][0]["count"], 2)

    def test_resume(self):
        self.write("one", [msg("继续\n", "id0"), msg("继续\n", "id1")])
        self.write("one", [msg("继续\n", "id1"), msg("继续", "id2")], compressed=True,
                   history_base={"thread_id": "one"})
        data = self.scan(quotes=["继续"])
        self.assertEqual(data["threadCount"], 1)
        self.assertEqual(data["short"], [dict(text="继续", count=3, exactCount=3, rawExactCount=2,
                                              longerPrefixCount=0,
                                              days=1, threads=1, run=3)])


if __name__ == "__main__":
    unittest.main()
