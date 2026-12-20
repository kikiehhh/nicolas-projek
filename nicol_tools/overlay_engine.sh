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
# Pinned engine 8dd55923 supports practical torches in the renderer, but its
# staging validator predates blackout in Nicol's hospital lobby. Keep all
# actor/device/fx/vehicle checks intact; extend this set-only rule locally.
python3 - <<'PY'
from pathlib import Path
path = Path("drama_auto_produce.py")
source = path.read_text(encoding="utf-8")
old = 'sc["set"] not in ("rs_lorong", "rs_kamar_mayat") or flashes or sc.get("ride")'
new = 'sc["set"] not in ("rs_lorong", "rs_kamar_mayat", "rs_lobi") or flashes or sc.get("ride")'
if source.count(old) != 1 or new in source:
    raise SystemExit("Engine pin changed; recheck the lobby blackout compatibility patch.")
# The pinned compiler otherwise ignores group_entry in Nicol's rescue scenes.
source = source.replace(old, new)
entry_anchor = "        occ = {c: a[\"x\"]"
walk_anchor = "        _fl = {"
if source.count(entry_anchor) != 1 or source.count(walk_anchor) != 1:
    raise SystemExit("Engine pin changed; recheck Nicol's rescue quartet entrance.")
entry_block = "        if sc.get(\"group_entry\"):\n            if not (silent and quartet and sc[\"set\"] == \"rs_lobi\" and sc.get(\"outage_lights\")):\n                raise ValueError(\"Group entry requires the original rescue quartet in the dark lobby\")\n            for c in cast:\n                actors[c][\"x\"] -= 90.0\n"
walk_block = "        if sc.get(\"group_entry\"):\n            beats += [(\"walk\", c, pos[c], 1.0, False) for c in reversed(cast)]\n"
source = source.replace(entry_anchor, entry_block + entry_anchor, 1)
source = source.replace(walk_anchor, walk_block + walk_anchor, 1)
compile(source, str(path), "exec")
path.write_text(source, encoding="utf-8")

# Some established roster entries (including Ara and Dedi) omit age.
# Keep the character in the writer prompt without inventing an age.
path = Path("drama_auto_writer.py")
source = path.read_text(encoding="utf-8")
old = "({c['age']} th)"
new = "({str(c['age']) + ' th' if c.get('age') is not None else 'usia tidak disebut'})"
if source.count(old) == 1:
    path.write_text(source.replace(old, new), encoding="utf-8")
elif source.count(new) != 1:
    raise SystemExit("Engine pin changed; recheck the writer's optional roster ages.")
PY
# The original Bayu 21 was deleted by its owner; its ledger row is historical,
# not evidence that the required replacement is public. Keep the engine's
# existing channel/release workflow and all normal QA unchanged.
python3 - <<'PY'
from pathlib import Path
path = Path("drama_auto_publish.py")
source = path.read_text(encoding="utf-8")
anchor = '        rows = fetch().get("videos", [])\n        for row in rows:\n'
patch = ('            if episode == "ep06" and row.get("video_id") == "NTg7xzqUY2o":\n'
         '                continue  # removed original Bayu 21, never a release signal\n')
if source.count(anchor) != 1:
    raise SystemExit("Engine pin changed; recheck the Nicol 6 release order.")
source = source.replace(anchor, anchor + patch, 1)
compile(source, str(path), "exec")
path.write_text(source, encoding="utf-8")
PY
python3 nicol_tools/exact_scene_review.py
python3 nicol_tools/steady_hands.py
python3 nicol_tools/panic_pair.py
# world: engine copy only where this series has none yet (sync_shared then refreshes the shared parts)
mkdir -p drama_auto/world drama_auto/episodes drama_auto/meta drama_assets/v3/audio
for f in "$E"/drama_auto/world/*.json; do [ -e "drama_auto/world/$(basename "$f")" ] || cp "$f" drama_auto/world/; done
[ -f drama_auto/published.json ] || echo '{"videos": []}' > drama_auto/published.json
echo "engine overlay: bayu-projek@$(git -C "$E" rev-parse --short HEAD) -> Kisah Nicol"
