#!/usr/bin/env bash
# Kisah Nicol = state repo; the ENGINE (all code, gates, sets, rig, assets) is bayu-projek, checked out at ./_engine.
# Copies the engine over this checkout. This series' own files always win:
#   drama_auto/{config.json, episodes/, meta/, published.json, state.json, episodes_log.json, requests/, world/*}
#   drama_assets/v3/audio + voice_bank_manifest.json (Nicol's own voices; Bayu's lines are reused via drama-shared)
set -euo pipefail
E="${1:-_engine}"
[ -d "$E/drama_auto" ] || { echo "::error::engine checkout missing at $E"; exit 1; }
tar -C "$E" -cf - \
  --exclude=./.git --exclude=./.gitignore --exclude=./.github --exclude='./README*' --exclude=./nicol_tools \
  --exclude=./drama_auto/key_cooldown.json --exclude=./drama_auto/config.json --exclude=./drama_auto/episodes --exclude=./drama_auto/meta \
  --exclude=./drama_auto/published.json --exclude=./drama_auto/state.json --exclude=./drama_auto/episodes_log.json \
  --exclude=./drama_auto/requests --exclude=./drama_auto/world --exclude=./drama_auto/scenarios \
  --exclude=./drama_auto/bgm_state.json --exclude=./drama_auto/ambient_state.json \
  --exclude=./drama_assets/v3/audio --exclude=./drama_assets/v3/voice_bank_manifest.json \
  --exclude=./yt_long_posted.json --exclude=./posted.json --exclude=./horror_posted.json . | tar -xf -
# Current pinned engine has native arc blackout, group entry, exact scene marks,
# steady hands and optional roster ages. Preserve Nicol-specific review/order
# checks and authored panic direction with narrow, fail-closed source patches.
python3 - <<'PY'
from pathlib import Path

def edit(name, changes):
    path=Path(name)
    src=path.read_text(encoding="utf-8")
    for old,new,count in changes:
        if src.count(old)!=count:
            raise SystemExit("Unexpected pinned engine source in "+name+": "+old[:80])
        src=src.replace(old,new)
    compile(src,str(path),"exec")
    path.write_text(src,encoding="utf-8")

producer=Path("drama_auto_produce.py").read_text(encoding="utf-8")
renderer=Path("drama_yt.py").read_text(encoding="utf-8")
writer=Path("drama_auto_writer.py").read_text(encoding="utf-8")
acts=Path("drama_acts.py").read_text(encoding="utf-8")
for marker,source in [
    ('"loker_rs", "loker_rs_open") if sc.get("arc_blackout")', producer),
    ('if sc.get("group_entry"):', producer),
    ('scn["source_scene"] = si', producer),
    ('scene_marks = [', renderer),
    ('No procedural hand drift', renderer),
    ('A held phone is still', acts),
    ("c.get('age') is not None", writer),
]:
    if marker not in source:
        raise SystemExit("Required native engine feature absent: "+marker)

# Full and Short release prerequisites still use the real replacement ledger.
anchor='        rows = fetch().get("videos", [])\n        for row in rows:\n'
edit("drama_auto_publish.py", [(anchor,anchor+
    '            if episode == "ep06" and row.get("video_id") == "NTg7xzqUY2o":\n'
    '                continue  # removed historical upload is not a release signal\n',1)])

# Native compiled marks now replace the old renderer-side patch; fail closed
# unless every Nicol 6 source scene has an exact rendered time boundary.
anchor="    windows = scene_windows(ep, marks, duration)"
exact='''    if epid == "ep06":
        try:
            rows = marks["scenes"]
            bounds = {row["si"]: row for row in rows}
            if len(rows) != len(bounds) or set(bounds) != {w[0] for w in windows}:
                raise ValueError("incomplete compiled scene timeline")
            exact = []
            previous = 0.0
            for si, _, _, sc, core in windows:
                row = bounds[si]
                t0, t1 = float(row["t0"]), float(row["t1"])
                if not 0.0 <= previous <= t0 < t1 <= duration + .2:
                    raise ValueError("invalid compiled scene bounds")
                previous = t1
                exact.append((si, t0, min(t1, duration), sc,
                              core if sc.get("lines") and core is not None and t0 < core < t1 else None))
            windows = exact
        except (KeyError, TypeError, ValueError):
            report["status"] = "deferred"
            report["detail"] = "Nicol 6 requires valid compiled scene timing before vision review"
            return report'''
edit("drama_auto_review.py", [(anchor,anchor+"\n"+exact,1)])

# Authored open-hand wave should not acquire the default phone prop.
fn="def _prop_for(cid, gesture):\n"
if 'if gesture == "wave_r":' not in producer:
    edit("drama_auto_produce.py", [(fn,fn+'    if gesture == "wave_r":\n        return None\n',1)])
PY
# Keep the exact authored two-leg panic split using the current engine's native hard-cut path.
python3 - <<'PY'
from pathlib import Path

pair_guard = "def _nicol_panic_pair(ep, si, sc):\n    if not (ep.get(\"id\") == \"ep06\" and ep.get(\"story_revision\") in (\"rescue-crossover-v1-nicol-panic-split-voice-five\", \"rescue-crossover-v1-nicol-panic-staged-exit-voice-four-lobby-hit-nicol-inner\")\n            and si in (6, 7) and sc.get(\"kind\") == \"silent\" and sc.get(\"set\") == \"rs_lorong\"\n            and sc.get(\"arc_blackout\") is True and not (sc.get(\"card\") or \"\").strip()):\n        return False\n    cast, direction = ({\"bayu\", \"suzuki\"}, \"left\") if si == 6 else ({\"nicol\", \"iqbal\"}, \"right\")\n    steps = sc.get(\"steps\") or []\n    return (set(sc.get(\"cast\") or []) == cast and len(steps) == 2\n            and all(x.get(\"do\") == \"run\" and x.get(\"direction\") == direction for x in steps)\n            and {x.get(\"who\") for x in steps} == cast)\n"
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
anchor = '        # Continuous same-lorong cut: no generated'
s = patch(s, anchor, '        panic_hard_cut = panic_hard_cut or __import__("drama_satpam")._nicol_panic_pair(ep, si, sc)\n' + anchor)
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

PY
# world: engine copy only where this series has none yet (sync_shared then refreshes the shared parts)
mkdir -p drama_auto/world drama_auto/episodes drama_auto/meta drama_assets/v3/audio
for f in "$E"/drama_auto/world/*.json; do [ -e "drama_auto/world/$(basename "$f")" ] || cp "$f" drama_auto/world/; done
[ -f drama_auto/published.json ] || echo '{"videos": []}' > drama_auto/published.json
echo "engine overlay: bayu-projek@$(git -C "$E" rev-parse --short HEAD) -> Kisah Nicol"
