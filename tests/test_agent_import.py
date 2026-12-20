"""Synthetic, isolated transcripts only."""
from datetime import timezone
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gpt-yearbook" / "scripts"))
from agent_import import convert
from archive_reader import read_archive


class AgentImport(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.out = self.dir / "summary.json"

    def write(self, name, data):
        path = self.dir / name
        if name.endswith(".json"):
            raw = json.dumps(data)
        else:
            raw = "\n".join(json.dumps(x) for x in data)
        path.write_text(raw, encoding="utf-8-sig")
        return path

    def data(self):
        return json.loads(self.out.read_text(encoding="utf-8"))

    def test_flat(self):
        t = 1767225600
        msg = dict(role="user", session_id="private", timestamp=t, text="ok")
        j = self.write("sample.json", [msg, dict(msg, timestamp=t * 1000),
                         dict(msg, timestamp=t+5), dict(msg, role="assistant", text="secret"),
                         dict(msg, text="secret", metadata={"is_visually_hidden_from_conversation": True}),
                         dict(msg, timestamp="unknown", text="secret")])
        k = self.write("second.ndjson", [msg, dict(msg, timestamp=t-1), dict(msg, session_id="foo")])
        with self.assertWarns(UserWarning):
            self.assertEqual(convert([j, k], self.out), 4)
        self.assertEqual(len(self.data()), 2)
        self.assertNotIn("secret", str(self.data()))
        self.assertNotIn("private", str(self.data()))
        self.assertEqual(read_archive(self.out, 2026, timezone.utc)["messages"], 3)
        self.assertEqual(read_archive(self.out, 2025, timezone.utc)["messages"], 1)

    def test_grouped(self):
        msg = dict(role="user", created_at="2026-06-01T00:00:00Z", content="hello")
        j = self.write("sample.json", {"conversations":[{"messages":[msg]},
                       {"messages":[dict(msg, id=i) for i in (1, 2, 2)]}]})
        self.assertEqual(convert([j, j], self.out), 3)
        self.assertEqual(len(self.data()), 2)

    def test_codex(self):
        meta = dict(type="session_meta", payload=dict(id="codex", source="cli"))
        first = dict(type="event_msg", timestamp="2026-04-01T00:00:00Z",
                     payload={"type":"user_message","message":"继续"})
        src = [meta, first, dict(first, type="response_item", payload={"type":"message",
                "role":"user", "content":[{"type":"input_text","text":"继续"}]})]
        for text in ["<environment_context>secret", "# AGENTS.md instructions\nsecret",
                     "# AGENTS.md instructions\n## My request:\nsecret",
                     "Message Type: NEW_TASK\nsecret", "<send_user_message_question_reply>secret",
                     "# Files mentioned by the user:\nsecret\n## My request:\n创作"]:
            src.append(dict(first, payload=dict(type="user_message", message=text)))
        src.extend([dict(meta, payload=dict(id="sub", source={"subagent": {}})), first])
        path = self.write("c.jsonl", src)
        self.assertEqual(convert([path, path], self.out), 2)
        self.assertEqual([m["content"] for m in self.data()[0]["messages"]], ["继续", "创作"])

    def test_claude(self):
        user = dict(type="user", timestamp="2026-02-01T00:00:00+08:00",
                    sessionId="opaque", uuid="u", message={"role":"user","content":"go"})
        src = [user, dict(user, uuid="u2", message={"role":"user", "content":[
               {"type":"text","text":"继续"},{"type":"image","data":"secret"}]}),
               dict(user, uuid="u3", message={"role":"user", "content":[
               {"type":"text","text":"secret"},{"type":"tool_result","content":"secret"}]}),
               dict(user, uuid="u4", message={"content":"<command-name>secret"}),
               dict(user, uuid="u5", type="assistant")]
        for flag in ["isMeta","isSidechain","isCompactSummary","isSynthetic","toolUseResult"]:
            src.append(dict(user, uuid=flag, **{flag: True}))
        path = self.write("cl.jsonl", src)
        self.assertEqual(convert([path], self.out), 2)
        self.assertNotIn("secret", str(self.data()))

    def test_no_discovery_or_overwrite(self):
        path = self.write("good.json", [{"role":"user","timestamp":"2026-01-02T00:00:00Z","content":"ok"}])
        bad = self.write("bad.json", [{"role":"user","content":"no date"},
                         {"role":"user","content":"no hour","timestamp":"2026-01-01"}])
        for candidate in [self.dir, bad]:
            with self.assertRaises(ValueError):
                convert([candidate], self.out)
        with self.assertRaises(FileExistsError):
            convert([path], path)
        self.assertFalse(self.out.exists())
