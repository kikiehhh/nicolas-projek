#!/usr/bin/env bash
# Commit ONLY Kisah Nicol's own state back to nicolas-projek main (engine files copied by overlay are never committed).
set -uo pipefail
MSG="${1:-nicol state $(date -u +%F)}"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
PATHS=(drama_auto/config.json drama_auto/episodes drama_auto/meta drama_auto/published.json drama_auto/state.json
       drama_auto/episodes_log.json drama_auto/key_cooldown.json drama_auto/world/bible.json drama_auto/bgm_state.json drama_auto/ambient_state.json
       drama_assets/v3/audio drama_assets/v3/voice_bank_manifest.json drama_assets/v3/fallback_lines.json)
for p in "${PATHS[@]}"; do [ -e "$p" ] && git add -f -- "$p" 2>/dev/null; done
git reset -q -- drama_assets/v3/audio/_shared 2>/dev/null || true   # shared bank copies stay in drama-shared
git diff --cached --quiet && { echo "no state change"; exit 0; }
git commit -q -m "$MSG"
for attempt in 1 2 3 4 5; do
  # untracked engine files are left alone by rebase (they are not part of this repo)
  if git pull -q --rebase --autostash origin main && git push -q origin HEAD:main; then echo "state saved"; exit 0; fi
  git rebase --abort >/dev/null 2>&1 || true
  sleep $((attempt * 5))
done
echo "::error::Failed to save Nicol state to main"
exit 1
