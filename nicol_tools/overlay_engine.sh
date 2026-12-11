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

# One requested early release. Only the matching push can select this episode.
if [[ "${GITHUB_EVENT_NAME:-}" == push && "${GITHUB_JOB:-}" == publish && "$(git log -1 --format=%s)" == 'Release Kisah Nicol ep02 now on Pararel Story (20261211 single release)' ]]; then
  mv drama_auto_publish.py nicol_regular_publish.py
  cat > drama_auto_publish.py <<'PY'
import os, json, time
import nicol_regular_publish as p
import drama_publish as yt
ep = "ep02"
cfg = json.loads((p.A/"config.json").read_text())
channel = "UCsYXONkxl1DxkmvkLUdhmnA"
if os.environ.get("EPISODE") != ep or cfg["channel_id"] != channel or p.QUEUE_TAG != "nicol-queue" or not cfg["enabled"] or not cfg["upload_enabled"] or cfg["privacy"] != "public":
    raise SystemExit("Unexpected destination or release mode")
def record():
    state = json.loads((p.A/"published.json").read_text())
    return next((v for v in state["videos"] + state.get("scheduled", []) if v["episode_id"] == ep), None)
meta_path = p.A/"meta"/"ep02.json"
meta = json.loads(meta_path.read_text())
if meta["episode_id"] != ep or meta["playlist"] != "Kisah Nicol":
    raise SystemExit("Unexpected metadata")
if not record():
    assets = {v["name"] for v in json.loads(p.gh("release","view",p.QUEUE_TAG,"--json","assets"))["assets"]}
    dest = p.ROOT/"drama_out"/"publish"
    dest.mkdir(exist_ok=True,parents=True)
    if meta["title"].endswith("Penumpang Asli M | Kisah Nicol Eps. 2"):
        meta["title"] = "Order Pertama Nicol Ternyata Udin, Tujuannya Bandara | Kisah Nicol Eps. 2"
        meta_path.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
    print("Release result:",p.attempt_upload(ep,assets,dest))
row = record()
if not row:
    raise SystemExit("No upload recorded for ep02")
vid = row["video_id"]
token = yt.access_token()
for i in range(6):
    _,data = yt.http("GET","https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id="+vid,token)
    for item in data.get("items",[]):
        s = item["status"]
        print("YouTube:",vid,item["snippet"]["title"],s["privacyStatus"],s["uploadStatus"])
        if item["snippet"]["channelId"] == channel and s["privacyStatus"] == "public" and s["uploadStatus"] == "processed":
            raise SystemExit(0)
    time.sleep(10)
raise SystemExit("Check processing status before retrying")
PY
fi
