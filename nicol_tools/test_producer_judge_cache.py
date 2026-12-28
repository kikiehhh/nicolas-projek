"""Offline regression for the exact pinned producer patch; no dependencies or Gemini."""
import ast
import base64
import json
from pathlib import Path
import re
import sys
import types
import unittest
from unittest.mock import Mock

try:
    from patch_producer_judge_cache import patch_source
except ImportError:
    from nicol_tools.patch_producer_judge_cache import patch_source

SOURCE = None

class MemoryPath:
    files = {}
    def __init__(self, path): self.path = str(path)
    def __truediv__(self, name): return MemoryPath(self.path + "/" + str(name))
    def exists(self): return self.path in self.files
    def mkdir(self, **kwargs): pass
    def read_bytes(self): return self.files[self.path]
    def read_text(self): return self.files[self.path]
    def write_text(self, text): self.files[self.path] = text

def valid_row(id):
    return {"id": id, "naturalness": 9, "robotic": False,
            "emotion_match": True, "clipped": False, "note": "test note"}

def ids(parts):
    return [m.group(1) for p in parts if (m := re.match(r"id=(s\d+l\d+) ", p.get("text", "")))]

class JudgeCacheTest(unittest.TestCase):
    def setUp(self):
        MemoryPath.files.clear()
        MemoryPath.files["voice.wav"] = b"fixture voice bytes"
        tree = ast.parse(SOURCE)
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("valid_judgment", "judge_clips")]
        self.mock = Mock(side_effect=lambda parts, *a, **k: {"clips": [valid_row(i) for i in ids(parts)]})
        self.ns = {"Path": MemoryPath, "CACHE": MemoryPath("cache"), "VERSION": "test-pin",
                   "JUDGE_SYSTEM": "fixture contract", "TH": {"naturalness_min": 7},
                   "json": json, "base64": base64, "time": types.SimpleNamespace(sleep=lambda _: None),
                   "log_default": lambda *a: None, "_read_wav": lambda _: (b"voice", 24000),
                   "_wav_bytes": lambda *_: b"fixture voice", "_gemini_json": self.mock}
        exec(compile(ast.fix_missing_locations(ast.Module(body=funcs, type_ignores=[])), "judge", "exec"), self.ns)
        self.names = {"nicol": "Nicol", "iqbal": "Iqbal"}

    def clip(self, id="s1l0", cid="nicol", text="Sini, Bal!", emo="normal", direction="bisik", wav="voice.wav"):
        return (id, cid, text, emo, direction, wav)

    def judge(self, *clips, **kwargs):
        return self.ns["judge_clips"](list(clips), self.names, **kwargs)

    def cache(self):
        return {k: json.loads(v) for k,v in MemoryPath.files.items() if k.startswith("cache/")}

    def test_exact_reuse_across_scene_positions_and_no_sensitive_payload(self):
        self.assertTrue(self.ns["valid_judgment"](self.judge(self.clip())["s1l0"]))
        self.assertEqual(self.mock.call_count, 1)
        self.assertTrue(self.ns["valid_judgment"](self.judge(self.clip(id="s2l2"))["s2l2"]))
        self.assertEqual(self.mock.call_count, 1)
        self.assertEqual(len(self.cache()), 1)
        self.assertEqual(set(next(iter(self.cache().values()))),
                         {"naturalness", "robotic", "emotion_match", "clipped"})

    def test_each_contract_field_invalidates_cache(self):
        self.judge(self.clip())
        self.judge(self.clip(text="Ayo, Bal!"))
        self.judge(self.clip(cid="iqbal"))
        self.judge(self.clip(emo="shock"))
        self.judge(self.clip(direction="teriak"))
        self.names["nicol"] = "Nicol changé"
        self.judge(self.clip())
        self.ns["JUDGE_SYSTEM"] += "new prompt"
        self.judge(self.clip())
        self.ns["TH"] = {"naturalness_min": 8}
        self.judge(self.clip())
        self.ns["VERSION"] += "-new"
        self.judge(self.clip())
        MemoryPath.files["voice.wav"] = b"new fixture voice bytes"
        self.judge(self.clip())
        self.assertEqual(self.mock.call_count, 10)
        self.assertEqual(len(self.cache()), 10)

    def test_malformed_and_duplicate_never_cached(self):
        self.mock.side_effect = lambda parts, *a, **k: {
            "clips": [dict(valid_row(i), naturalness=True) for i in ids(parts)]}
        r = self.judge(self.clip())
        self.assertEqual(r["s1l0"]["error"], "judge_malformed")
        self.assertEqual(self.mock.call_count, 2)
        self.assertFalse(self.cache())
        self.mock.reset_mock()
        self.mock.side_effect = lambda parts, *a, **k: {
            "clips": [row for i in ids(parts) for row in (valid_row(i), valid_row(i))]}
        r = self.judge(self.clip())
        self.assertEqual(r["s1l0"]["error"], "judge_malformed")
        self.assertEqual(self.mock.call_count, 2)
        self.assertFalse(self.cache())

    def test_partial_only_missing_retried(self):
        self.mock.side_effect = [{"clips": [valid_row("s1l0")]}, {"clips": [valid_row("s2l0")]}]
        result = self.judge(self.clip(), self.clip(id="s2l0", text="Lanjut."))
        self.assertEqual(self.mock.call_count, 2)
        second = self.mock.call_args_list[1].args[0]
        self.assertEqual(ids(second), ["s2l0"])
        self.assertTrue(all(self.ns["valid_judgment"](v) for v in result.values()))
        self.assertEqual(len(self.cache()), 2)

    def test_service_error_and_explicit_no_cache(self):
        self.mock.side_effect = RuntimeError("fixture disconnected")
        self.assertEqual(self.judge(self.clip())["s1l0"]["error"], "judge_unavailable")
        self.assertFalse(self.cache())
        self.mock.side_effect = lambda parts, *a, **k: {"clips": [valid_row(i) for i in ids(parts)]}
        self.judge(self.clip(), use_cache=False)
        self.assertFalse(self.cache())
        self.judge(self.clip())
        self.assertEqual(self.mock.call_count, 3)
        self.assertEqual(len(self.cache()), 1)

    def test_cache_io_failure_keeps_live_judgment(self):
        from unittest.mock import patch
        with patch.object(MemoryPath, "mkdir", side_effect=OSError("fixture")):
            r = self.judge(self.clip())
            self.assertTrue(self.ns["valid_judgment"](r["s1l0"]))
        self.assertFalse(self.cache())
        with patch.object(MemoryPath, "write_text", side_effect=OSError("fixture")):
            r = self.judge(self.clip())
            self.assertTrue(self.ns["valid_judgment"](r["s1l0"]))
        self.assertFalse(self.cache())

    def test_old_cache_file_ignored(self):
        import hashlib
        h = hashlib.sha1(MemoryPath.files["voice.wav"]).hexdigest()[:16]
        MemoryPath.files[f"cache/judge_test-pin_{h}_normal.json"] = json.dumps(valid_row("s1l0"))
        self.judge(self.clip())
        self.assertEqual(self.mock.call_count, 1)

    def test_invalid_cached_verdict_is_rejudged(self):
        self.judge(self.clip())
        key = next(iter(self.cache()))
        MemoryPath.files[key] = '{"naturalness": 11}'
        result = self.judge(self.clip())
        self.assertTrue(self.ns["valid_judgment"](result["s1l0"]))
        self.assertEqual(self.mock.call_count, 2)

if __name__ == "__main__":
    source = Path(sys.argv[1] if len(sys.argv)>1 else "drama_producer.py").read_text()
    SOURCE = source if "nicol-exact-voice-judge-v2" in source else patch_source(source)
    unittest.main(argv=[sys.argv[0]])
