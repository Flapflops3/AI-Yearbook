"""Synthetic log tests. No live Codex files are used."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gpt-yearbook" / "scripts"))
import token_usage as usage

START = "2026-01-01T00:00:00Z"
PREV = "2025-12-31T15:59:59Z"
FIRST = "2025-12-31T16:00:00Z"
SECOND = "2026-02-01T05:00:00Z"


def row(kind, payload, stamp=START):
    return dict(timestamp=stamp, ordinal=0, type=kind, payload=payload)


def meta(tid, cwd="C:\\Users\\Private\\project", stamp=START, **kw):
    return row("session_meta", dict(id=tid, cwd=cwd, timestamp=stamp, **kw), stamp)


def vector(n):
    return dict(total_tokens=n * 10, input_tokens=n * 8, cached_input_tokens=n * 6,
                output_tokens=n * 2, reasoning_output_tokens=n)


def snap(n, last, stamp=START):
    info = dict(total_token_usage=vector(n), last_token_usage=vector(last))
    return row("event_msg", dict(type="token_count", info=info), stamp)


def response(tid, rid, n, stamp=START):
    return row("token_usage_record", dict(thread_id=tid, response_id=rid, usage=vector(n)), stamp)


class UsageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def save(self, name, *rows):
        folder = self.root / name.split("-")[0]
        folder.mkdir(exist_ok=True)
        path = folder / ("rollout-" + name + ".jsonl")
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return path

    def summary(self, **kw):
        result = usage.aggregate([self.root, self.root], 2026, "+08:00", allow_local=True, **kw)
        exported = json.dumps(result, ensure_ascii=False)
        for key in ("Private", "thread_id", "response_id", "session_id", "original-chat"):
            self.assertNotIn(key, exported)
        self.assertEqual(sum(result["monthly"]), result["total"])
        for bucket in [result] + result["projects"]:
            self.assertEqual(sum(bucket["daily"].values()), bucket["total"])
            self.assertEqual(list(bucket["daily"]), sorted(bucket["daily"]))
            for month, value in enumerate(bucket["monthly"], 1):
                self.assertEqual(value, sum(v for d, v in bucket["daily"].items()
                                            if d.startswith(f"2026-{month:02d}-")))
        for day, value in result["daily"].items():
            self.assertEqual(value, sum(p["daily"].get(day, 0) for p in result["projects"]))
        for key in ("total", "child_total", "responses"):
            self.assertEqual(result[key], sum(p[key] for p in result["projects"]))
        c = result["coverage"]
        self.assertEqual(c["direct_total"] + c["inherited_total"], c["project_total"])
        self.assertEqual(c["project_total"] + c["folder_total"] + c["unknown_total"],
                         result["total"])
        self.assertEqual(c["active_project_count"] + len(c["no_usage_projects"]),
                         c["project_count"])
        return result

    def state(self, projects, links):
        path = self.root / "state_5.sqlite"
        conn = sqlite3.connect(path)
        try:
            conn.executescript("""
                CREATE TABLE projects(id TEXT PRIMARY KEY, name TEXT, created_at_ms INTEGER);
                CREATE TABLE threads(id TEXT PRIMARY KEY, project_id TEXT, title TEXT, tokens_used INTEGER);
            """)
            conn.executemany("INSERT INTO projects VALUES (?, ?, ?)", projects)
            conn.executemany("INSERT INTO threads VALUES (?, ?, 'original-chat', 900000000)", links)
            conn.commit()
        finally:
            conn.close()
        return path

    def test_state_mapping_parent_chain_shared_folder_and_missing(self):
        state = self.state([("p1", "音乐", 0), ("p2", "绘画", 0), ("p3", "资料", 0),
                            ("p4", "未来", 1950000000000)],
                           [("a", "p1"), ("b", "p2"), ("c", None)])
        raw = state.read_bytes()
        self.save("a", meta("a"), response("a", "1", 10))
        self.save("b", meta("b"), response("b", "1", 3))
        self.save("c", meta("c", parent_thread_id="a", session_id="a"), response("c", "1", 2))
        self.save("d", meta("d", parent_thread_id="c", session_id="a"), response("d", "1", 1))
        self.save("e", meta("e", forked_from_id="a"), response("e", "1", 1))
        self.save("f", meta("f", session_id="b"), response("f", "1", 2))
        self.save("g", meta("g", cwd=None), response("g", "1", 4))
        plain = self.summary()
        named = self.summary(state=state)
        self.assertEqual(raw, state.read_bytes())
        self.assertEqual({k: plain[k] for k in plain if k not in ("projects", "coverage")},
                         {k: named[k] for k in named if k not in ("projects", "coverage")})
        coverage = named["coverage"]
        self.assertEqual(coverage["project_total"], 160)
        self.assertEqual(coverage["direct_total"], 130)
        self.assertEqual(coverage["inherited_total"], 30)
        self.assertEqual(coverage["folder_total"], 30)
        self.assertEqual(coverage["unknown_total"], 40)
        self.assertEqual(coverage["no_usage_projects"], ["资料"])
        self.assertEqual(named["projects"][0]["name"], "音乐")
        self.assertEqual(named["projects"][0]["total"], 130)
        shared = [p["name"] for p in named["projects"] if p["shared"]]
        self.assertEqual(shared, ["共享目录 · project"])

    def test_ambiguous_parent_and_dangling_id(self):
        state = self.state([("p", "标签 A", 0), ("q", "标签 B", 0)],
                           [("a", "p"), ("b", "q"), ("d", "MISSING")])
        self.save("a", meta("a"), response("a", "1", 1))
        self.save("b", meta("b", parent_thread_id="a", session_id="a"), response("b", "1", 2))
        self.save("c", meta("c", parent_thread_id="b", session_id="a"), response("c", "1", 3))
        self.save("d", meta("d", parent_thread_id="a", session_id="a"), response("d", "1", 4))
        result = self.summary(state=state)
        self.assertEqual(result["coverage"]["conflict_total"], 30)
        self.assertEqual(result["coverage"]["unresolved_total"], 40)
        self.assertEqual(result["coverage"]["folder_total"], 70)
        self.assertEqual(result["coverage"]["project_total"], 30)

    def test_state_project_names_do_not_leak_directories_or_ids(self):
        state = self.state([("sensitive-id", r"C:\Users\Private\data", 0),
                            ("p", "project", 0)], [("a", "sensitive-id"), ("b", "p")])
        self.save("a", meta("a", cwd=None), response("a", "1", 2))
        self.save("b", meta("b", cwd="/root/other"), response("b", "1", 1))
        self.save("c", meta("c"), response("c", "1", 3))
        self.save("d", meta("d", cwd="/Codex/2026-03-01/Private-slug"), response("d", "1", 1))
        result = self.summary(state=state)
        self.assertNotIn("sensitive-id", json.dumps(result))
        self.assertEqual({p["name"] for p in result["projects"]},
                         {"已登记项目", "project", "同名目录 · project", "临时会话 · 2026-03-01"})

    def test_index_permission_gate_and_bad_state(self):
        with patch.object(usage, "_load_state", side_effect=AssertionError):
            with self.assertRaises(PermissionError):
                usage.aggregate([self.root], 2026, "+08:00", state=self.root / "missing")
        with self.assertRaises(ValueError):
            self.summary(state=self.root / "missing")
        with patch.object(usage.sqlite3, "connect", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                self.summary(state="//server/share/state_5.sqlite")

    def test_permission_before_local_io(self):
        with patch.object(usage, "_files", side_effect=AssertionError):
            with self.assertRaises(PermissionError):
                usage.aggregate([self.root], 2026, "+08:00")
        out = self.root / "no.json"
        run = subprocess.run([sys.executable, "-B", usage.__file__, "--sessions", self.root,
                              "--out", out, "--year", "2026", "--offset=+08:00"],
                             capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"--allow-local", run.stderr)
        self.assertFalse(out.exists())

    def test_zstd_multiple_frames_legacy_and_plain_dedup(self):
        try:
            from compression.zstd import compress
        except ImportError:
            try:
                import zstandard
            except ImportError:
                self.skipTest("optional zstd decoder unavailable")
            compress = zstandard.ZstdCompressor().compress
        plain = self.save("a", meta("a"), response("a", "repeated", 5))
        packed = plain.with_suffix(".jsonl.zst")
        extra = (json.dumps(response("a", "new", 2, SECOND)) + "\n").encode()
        packed.write_bytes(compress(plain.read_bytes()) + compress(extra))
        old = self.save("b", meta("b", stamp=PREV), snap(4, 4, PREV), snap(6, 2, FIRST))
        old.with_suffix(".zst").write_bytes(compress(old.read_bytes()))
        old.unlink()
        with usage.open_events(packed) as stream:
            self.assertEqual(list(stream), plain.read_bytes().splitlines(keepends=True) + [extra])
        result = self.summary()
        self.assertEqual((result["responses"], result["total"]), (2, 90))
        self.assertEqual(result["monthly"][:2], [70, 20])
        self.assertFalse(old.exists())
        self.assertEqual(len([f for f in self.root.rglob("*") if f.is_file()]), 3)

    def test_missing_decoder_discloses_partial_total(self):
        self.save("a", meta("a"), response("a", "r", 2))
        (self.root / "dummy.zst").write_bytes(b"not used")
        with patch.dict(sys.modules, {"compression": None, "zstandard": None}):
            result = self.summary()
        self.assertEqual(result["total"], 20)
        self.assertTrue(any("zstandard" in msg for msg in result["warnings"]))

    def test_network_and_link_paths_rejected_before_open(self):
        plain = self.save("a", meta("a"))
        with patch.object(Path, "open", side_effect=AssertionError):
            with self.assertRaises(OSError):
                with usage.open_events("//server/share/test.jsonl"):
                    self.fail()
            with patch.object(usage, "_linked", side_effect=lambda p: p == plain.parent):
                with self.assertRaises(OSError):
                    with usage.open_events(plain):
                        self.fail()

    def test_ignore_chat_before_json_decoding(self):
        self.save("chat", meta("a", base_instructions="original-chat"),
                  row("turn_context", dict(cwd="x", context="original-chat")),
                  row("event_msg", dict(type="user_message", message="original-chat token_count")),
                  row("response_item", dict(type="message", message=response("a", "fake", 4))),
                  response("a", "valid", 1))
        original = json.loads

        def guard(data, *args, **kwargs):
            self.assertNotIn("original-chat", str(data))
            self.assertNotIn("response_item", str(data))
            return original(data, *args, **kwargs)

        with patch.object(usage.json, "loads", side_effect=guard):
            self.assertEqual(self.summary()["total"], 10)

    def test_one_response_source_per_thread(self):
        rows = (meta("a"), snap(39, 39), response("a", "same", 5), snap(91, 10))
        self.save("live", *rows)
        self.save("archived", *rows)
        self.save("child", meta("b", session_id="a", parent_thread_id="a"),
                  meta("a", cwd="hidden/incorrect"),
                  response("a", "same", 5), response("b", "same", 3))
        result = self.summary()
        self.assertEqual((result["total"], result["input"], result["output"]), (80, 64, 16))
        self.assertEqual((result["cached"], result["reasoning"]), (48, 8))
        self.assertEqual((result["sessions"], result["threads"], result["responses"]), (1, 2, 2))
        self.assertEqual(result["child_total"], 30)
        self.assertEqual([p["name"] for p in result["projects"]], ["project"])

    def test_exclude_even_if_intermediate_parent_missing(self):
        for child, parent in (("child", "a"), ("deep", "child"), ("orphan", "missing")):
            self.save(child, meta(child, session_id="a", parent_thread_id=parent),
                      response(child, "x", 2))
        self.save("a", meta("a"), response("a", "x", 1))
        self.save("keep", meta("b"), response("b", "x", 4))
        self.assertEqual(self.summary(exclude_ids=["a"])["total"], 40)

    def test_legacy_difference_before_local_year_and_cutoff(self):
        rows = (meta("a", stamp=PREV), snap(10, 10, PREV), snap(12, 1, FIRST),
                snap(12, 10, FIRST), snap(14, 5, SECOND),
                snap(15, 1, "2026-12-31T16:00:00Z"))
        self.save("live", *rows)
        self.save("backup", *rows[:-1])
        result = self.summary()
        self.assertEqual(result["total"], 40)
        self.assertEqual(result["monthly"][:2], [20, 20])
        self.assertEqual((result["first"], result["last"]), ("2026-01-01", "2026-02-01"))
        self.assertEqual(self.summary(before=SECOND)["total"], 20)
        self.assertTrue(result["warnings"])

    def test_legacy_copied_and_retimestamped_forks(self):
        self.save("parent", meta("a"), snap(3, 3), snap(7, 4))
        self.save("fork", meta("b", stamp=SECOND, forked_from_id="a"),
                  snap(3, 3), snap(7, 4), snap(9, 2, SECOND))
        self.save("newstamp", meta("c", stamp=SECOND, forked_from_id="a"),
                  snap(3, 3, SECOND), snap(7, 4, SECOND), snap(8, 1, SECOND))
        self.save("nocopy", meta("d", stamp=SECOND, history_base=dict(thread_id="a")),
                  snap(10, 3, SECOND), snap(10, 3, SECOND))
        self.assertEqual(self.summary()["total"], 130)

    def test_direct_cutoff_and_month(self):
        self.save("a", meta("a", stamp=PREV), response("a", "1", 1, PREV),
                  response("a", "2", 2, FIRST), response("a", "3", 3, SECOND))
        self.assertEqual(self.summary()["monthly"][:2], [20, 30])
        self.assertEqual(self.summary(before=SECOND)["total"], 20)
        with self.assertRaises(ValueError):
            self.summary(before="2026-01-01")

    def test_daily_by_project_in_local_time(self):
        midnight = "2026-01-01T16:00:00Z"
        self.save("a", meta("a", cwd="/a", stamp=FIRST),
                  response("a", "late", 2, midnight), response("a", "early", 1, FIRST))
        self.save("b", meta("b", cwd="/b"), snap(3, 3), snap(8, 5, midnight))
        result = self.summary()
        self.assertEqual(result["daily"], {"2026-01-01": 40, "2026-01-02": 70})
        self.assertEqual(result["projects"][0]["daily"], {"2026-01-01": 30, "2026-01-02": 50})
        self.assertEqual(self.summary(before=midnight)["daily"], {"2026-01-01": 40})

    def test_basename_collision_and_home_redaction(self):
        cwd = r"C:\Users\Private\Documents\Codex\2026-04-01\example"
        self.save("a", meta("a", cwd + r"\subfolder"), response("a", "z", 4))
        self.save("b", meta("b", cwd.lower()), response("b", "z", 3))
        self.save("c", meta("c", cwd.replace("-04-", "-05-")), response("c", "z", 2))
        self.save("d", meta("d", r"C:\Users\Private"), response("d", "z", 1))
        result = self.summary()
        self.assertEqual([p["total"] for p in result["projects"]], [70, 20, 10])
        self.assertEqual([p["name"] for p in result["projects"]],
                         ["example · 2026-04-01", "example · 2026-05-01", "未归属项目"])

    def test_turn_context_fallback_missing_detail_and_malformed(self):
        rec = response("a", "1", 4)
        rec["payload"]["usage"].pop("cached_input_tokens")
        path = self.save("a", meta("a", cwd=None), row("turn_context", dict(cwd="/Private/中文")),
                         rec, response("a", "future", 2, stamp="invalid"))
        with path.open("a", encoding="utf-8") as f:
            f.write('{"type":"token_usage_record","payload":{')
        result = self.summary()
        self.assertIsNone(result["cached"])
        self.assertEqual(result["projects"][0]["name"], "中文")
        self.assertEqual(result["total"], 40)
        self.assertTrue(result["warnings"])

    def test_no_verifiable_data_has_no_dates(self):
        self.save("a", meta("a"), row("event_msg", dict(type="token_count", info=None)))
        result = self.summary()
        self.assertEqual(result["total"], 0)
        self.assertIsNone(result["first"])
        self.assertTrue(result["warnings"])


if __name__ == "__main__":
    unittest.main()
