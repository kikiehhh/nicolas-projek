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
path.write_text(source.replace(old, new), encoding="utf-8")

# Keep the hand/phone anchored between deliberate gestures on Nicol.
# Do not change walk swings, gesture easing, or other characters.
rig = Path("drama_yt.py")
source = rig.read_text(encoding="utf-8")
old = '    else:\n        hands = ((rx + 0.6 * noise1(t * 0.7, seed + 5), ry + 0.6 * noise1(t * 0.8, seed + 6)),'
new = '    elif not (cid == "nicol" and not isw and gname in ("idle", "phone_low", "phone_r")):\n        hands = ((rx + 0.6 * noise1(t * 0.7, seed + 5), ry + 0.6 * noise1(t * 0.8, seed + 6)),'
if source.count(old) != 1 or new in source:
    raise SystemExit("Engine pin changed; recheck Nicol idle-hand stabilization.")
rig.write_text(source.replace(old, new), encoding="utf-8")
PY
# world: engine copy only where this series has none yet (sync_shared then refreshes the shared parts)
mkdir -p drama_auto/world drama_auto/episodes drama_auto/meta drama_assets/v3/audio
for f in "$E"/drama_auto/world/*.json; do [ -e "drama_auto/world/$(basename "$f")" ] || cp "$f" drama_auto/world/; done
[ -f drama_auto/published.json ] || echo '{"videos": []}' > drama_auto/published.json
echo "engine overlay: bayu-projek@$(git -C "$E" rev-parse --short HEAD) -> Kisah Nicol"
