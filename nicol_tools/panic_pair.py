from pathlib import Path

pair_guard = "def _nicol_panic_pair(ep, si, sc):\n    if not (ep.get(\"id\") == \"ep06\" and ep.get(\"story_revision\") == \"rescue-crossover-v1-nicol-panic-staged-exit-voice-four-lobby-hit-nicol-inner\"\n            and si in (6, 7) and sc.get(\"kind\") == \"silent\" and sc.get(\"set\") == \"rs_lorong\"\n            and sc.get(\"arc_blackout\") is True and not (sc.get(\"card\") or \"\").strip()):\n        return False\n    cast, direction = ({\"bayu\", \"suzuki\"}, \"left\") if si == 6 else ({\"nicol\", \"iqbal\"}, \"right\")\n    steps = sc.get(\"steps\") or []\n    return (set(sc.get(\"cast\") or []) == cast and len(steps) == 2\n            and all(x.get(\"do\") == \"run\" and x.get(\"direction\") == direction for x in steps)\n            and {x.get(\"who\") for x in steps} == cast)\n"
def patch(source, old, new, count=1):
    if source.count(old) != count:
        raise SystemExit("Pinned engine changed; recheck Nicol panic staging.")
    return source.replace(old, new)

p = Path("drama_satpam.py")
s = p.read_text()
s = patch(s, "def auto_fix(ep, names=None, places=None):", pair_guard + "\n\ndef auto_fix(ep, names=None, places=None):")
walk = '            walkers = {x.get("who") for x in _steps(sc) if x.get("do") == "walk"}\n'
s = patch(s, walk, walk + '            if _nicol_panic_pair(ep, si, sc):\n                walkers.update(x["who"] for x in sc["steps"])\n', 2)
compile(s, str(p), "exec")
p.write_text(s)

p = Path("drama_auto_produce.py")
s = p.read_text()
old = '            ST.prepare_silent_scene(sc, ST.EMOS, set(R.GESTURES), max_total=30.0 if sc.get("long") else None)'
new = '            if panic_pair:\n                sc["steps"] = ST.sanitize_steps(sc["steps"], set(sc["cast"]), ST.EMOS, set(R.GESTURES), max_total=ST.SILENT_SCENE_MAX)\n            else:\n    ' + old
s = patch(s, '        silent = sc.get("kind") == "silent"\n', '        silent = sc.get("kind") == "silent"\n        panic_pair = __import__("drama_satpam")._nicol_panic_pair(ep, si, sc)\n')
s = patch(s, old, new)
s = patch(s, '        if not sc.get("run_continuation"):\n            beats.append(("wait", 0.4))', '        if not sc.get("run_continuation") and not panic_pair:\n            beats.append(("wait", 0.4))')
compile(s, str(p), "exec")
p.write_text(s)

# Preserve the authored first travel leg for this one two-leg chase.
# The final compiled exit and continuity checks still run unchanged.
p = Path("drama_run_gate.py")
s = p.read_text()
old = '        if exit_run:\n            for st in runs:\n'
new = '''        if exit_run:
            from drama_satpam import _nicol_panic_pair
            preserve_two_legs = (si == 6 and _nicol_panic_pair(ep, si, sc)
                                 and all(set(st.get("with", [])) == set(sc["cast"]) - {st["who"]} for st in runs))
            for st in ([] if preserve_two_legs else runs):
'''
s = patch(s, old, new)
compile(s, str(p), "exec")
p.write_text(s)
