import json
from datetime import timedelta, timezone
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "gpt-yearbook" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from usage import scan_sessions


def call(name, args, stamp="2026-02-14T19:00:00Z", **kw):
    p = {"name": name, "type": "function_call", "arguments": json.dumps(args)}
    if name == "exec":
        p = {"name": name, "type": "custom_tool_call", "input": args}
    p.update(kw)
    return {"timestamp": stamp, "type": "response_item", "payload": p}


class Usage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=SCRIPTS.parents[1])
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tz = timezone(timedelta(hours=8))

    def save(self, sid, calls, fname=None, **kwargs):
        rows = [{"type": "session_meta", "payload": {"id": sid, **kwargs}}, *calls]
        sub = self.root / "2025" / "12"
        sub.mkdir(parents=True, exist_ok=True)
        file = sub / ("rollout-" + (fname or sid) + ".jsonl")
        file.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def test_calls_and_timezone(self):
        self.save("primary", [
            call("shell", {"command": ["bash", "-lc", "cat ~/.agents/skills/capture/SKILL.md"]},
                 "2025-12-31T16:00:00Z"),
            call("exec_command", {"cmd": r"Get-Content -Encoding UTF8 -Raw -LiteralPath 'C:\A B\.codex\skills\wow\SKILL.md','C:/skills/my-demo/SKILL.md'"}),
            call("exec_command", {"cmd": "cat ~/skills/capture/SKILL.md"}),
            call("read_file", {"path": "skills/.system/skill-creator/SKILL.md"}),
            call("read_file", {"path": "skills/over/SKILL.md"}, "2026-12-31T16:00:00Z"),
            call("exec", 'text(await tools.exec_command({cmd:\x60Get-Content "C:/skills/diagram/SKILL.md"; Get-ChildItem "C:/skills/no/SKILL.md"\x60}))'),
            call("exec", r"""await eval(load("run"))("Get-Content 'C:\\local\\skills\\other\\SKILL.md'")"""),
            call("exec", r"""await tools.exec_command({"cmd":"Get-Content 'C:/skills/render/SKILL.md'"})"""),
        ])
        self.save("next", [call("shell_command", {"command": "head -20 /tmp/skills/wow/SKILL.md"})])
        actual = scan_sessions(self.root, 2026, self.tz)
        self.assertEqual(actual, {"skills": {"wow": 2, "capture": 1, "my-demo": 1, "skill-creator": 1,
                                            "other": 1, "diagram": 1, "render": 1}, "sessions": 2, "warnings": []})
        self.assertEqual(scan_sessions(self.root, 2026, self.tz, exclude_ids=["primary"])["skills"], {"wow": 1})

    def test_ignores_nonreads(self):
        path = "C:/skills/secret/SKILL.md"
        bad = [call("exec_command", {"cmd": cmd}) for cmd in [
            f"Get-ChildItem {path}", f"echo 'cat {path}'", f"echo {path}",
            f"cat other.md; Get-ChildItem {path}", f"cat root.txt # {path}",
            f"Get-Content {path}.bak", "Get-Content ../skills/name/SKILL.md",
            "cat /skills/false--name/SKILL.md", "cat /skills/*/SKILL.md",
            "cat /secrets/foo/SKILL.md", "Get-Content https://test/skills/name/SKILL.md",
            "@'\nGet-Content C:/skills/hello/SKILL.md\n'@",
        ]]
        bad += [call("exec", 'text("Get-Content '+path+'")'),
                call("exec_command", {"cmd": "cat "+path}, type="function_call_output"),
                call("apply_patch", {"cmd": "cat "+path}),
                call("exec_command", {"cmd": "cat "+path}, type="message")]
        self.save("one", bad)
        self.assertEqual(scan_sessions(self.root, 2026, self.tz)["skills"], {})

    def test_ignore_children_and_duplicates(self):
        request = call("read_file", {"path": "skills/motion/SKILL.md"}, call_id="replayed")
        self.save("a", [request])
        self.save("b", [request])
        self.save("child1", [call("read", {"path": "skills/child/SKILL.md"})], parent_thread_id="a")
        self.save("child2", [call("read", {"path": "skills/child/SKILL.md"})], source={"subagent": {"thread_spawn": {}}})
        self.save("child3", [call("read", {"path": "skills/child/SKILL.md"})], thread_source="subagent")
        self.save("broken", [call("read", {"path": "skills/broken/SKILL.md"}, "no-timestamp")])
        (self.root / "rollout-invalid.jsonl").write_text("invalid")
        result = scan_sessions(self.root, 2026, self.tz)
        self.assertEqual(result["sessions"], 1)
        self.assertEqual(result["skills"], {"motion": 1})
        self.assertTrue(result["warnings"])

    def test_cli(self):
        self.save("private", [call("exec_command", {"cmd": "cat /private/skills/roll/SKILL.md"})])
        out = self.root / "output" / "summary.json"
        cmd = [sys.executable, "-B", str(SCRIPTS / "usage.py"), "--sessions", str(self.root),
               "--year", "2026", "--offset", "+08:00", "--out", str(out)]
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertFalse(out.exists())
        done = subprocess.run(cmd+["--allow-local"], check=True, capture_output=True)
        self.assertFalse(done.stdout or done.stderr)
        val = out.read_text(encoding="utf-8")
        self.assertNotIn("private", val)
        self.assertEqual(json.loads(val), {"year": 2026, "offset": "+08:00", "skills": {"roll": 1},
                                          "sessions": 1, "warnings": []})


if __name__ == "__main__":
    unittest.main()
