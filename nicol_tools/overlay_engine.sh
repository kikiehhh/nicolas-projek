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
# world: engine copy only where this series has none yet (sync_shared then refreshes the shared parts)
mkdir -p drama_auto/world drama_auto/episodes drama_auto/meta drama_assets/v3/audio
for f in "$E"/drama_auto/world/*.json; do [ -e "drama_auto/world/$(basename "$f")" ] || cp "$f" drama_auto/world/; done
[ -f drama_auto/published.json ] || echo '{"videos": []}' > drama_auto/published.json
echo "engine overlay: bayu-projek@$(git -C "$E" rev-parse --short HEAD) -> Kisah Nicol"
