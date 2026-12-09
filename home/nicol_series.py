"""Kisah Nicol (Komplek Diamond) series engine for nicolas-projek - t869u/t871u.

Publishes to YouTube Pararel Story (same channel as Bayu) at its own slots, one new episode per day:
  19:00 WITA  new Nicol episode   (Bayu owns 06:00 / 06:30 in bayu-projek)
  19:30 WITA  its Short (best vertical hook moment of that episode, varied title, links to the full episode)
Production runs ahead: finished masters wait in the release `nicol-queue`; uploads are private + publishAt
(held until the slot). Every video carries a marker "[Kisah Nicol: knNN]" / "[Kisah Nicol: knNN-short]";
the channel is searched for it before any upload, so a video is never uploaded twice.

t872u/t873u: numbering restarted at Eps. 1 with the new arc 1-2 scripts (Loki v1). The old Diamond Ep.1 (deleted
by the owner) and the old nd02 private draft are NOT part of this series and are never touched or counted.
Episodes: home/episodes/knNN.json (kn01 = Kisah Nicol Eps. 1). Manifest: {episode_id, title, description?, short_title?,
tags?, next_caption?, scenes: [{render_staging: {set, caption, cast[]}, dialogue: [{character, text, direction?, expr?}]}]}.
Commands:  plan  |  publish  |  thumb <master> <out.jpg> <n>  |  short <master> <out.mp4>
"""
from __future__ import annotations

import array
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release as R  # noqa: E402

EPS_DIR = Path("home/episodes")
INPUTS = Path("home-inputs")
QUEUE = os.environ.get("NICOL_QUEUE_TAG", "nicol-queue")
SLOT_EP = (int(os.environ.get("NICOL_SLOT_HOUR", "19")), 0)
SHORT_DELAY_MIN = 30
STAGE_HOURS_BEFORE = 6          # private upload + publishAt from 13:00 WITA for the 19:00 slot
CATCHUP_MIN = 40                # 19:00-19:40 a missed slot still goes out; later -> next day's 19:00
MAX_BACKLOG = int(os.environ.get("NICOL_MAX_BACKLOG", "3"))
SERIES_TAGS = ["Komplek Diamond", "Kisah Nicol", "Nicol", "Kartun Indonesia", "Pararel Story"]
SHORT_TITLES = [   # rotated per episode so Shorts never look mass-produced next to Bayu's "{hook} | Bayu Vlog" Shorts
    "Nicol Nggak Nyangka Bakal Begini", "Komplek Diamond Langsung Heboh", "Detik Ini Bikin Nicol Diam",
    "Mantan Preman Kena Mental", "Om Dedi Cuma Bisa Geleng", "Udin, Kamu Ngapain?!", "Nicol Lagi Diuji",
]


def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"gh {' '.join(args[:2])} gagal: {r.stderr[:200]}")
    return r.stdout


def num(epid):
    return int(re.fullmatch(r"kn(\d+)", epid).group(1))


def master_name(epid):
    return f"Kisah-Nicol-{epid}.mp4"


def episodes():
    """[{id, n, manifest, title, description, marker}] in broadcast order."""
    out = []
    for p in sorted((q for q in EPS_DIR.glob("kn*.json") if re.fullmatch(r"kn\d+", q.stem)), key=lambda q: num(q.stem)):
        m = json.loads(p.read_text(encoding="utf-8"))
        if m.get("status") in ("draft", "hold"):
            continue
        n = num(p.stem)
        core = re.sub(r"\s*\|.*$", "", str(m.get("title") or f"Episode {n}")).strip()
        title = f"{core} | Kisah Nicol Eps. {n}"[:100]
        desc = (str(m.get("description") or core) + "\n\nKisah Nicol: mantan preman yang belajar hidup baru di Komplek "
                "Diamond, bersama Udin, Sarah, Om Dedi dan warga. Episode baru tiap hari 19.00 WITA di Pararel Story.\n\n"
                "Cerita, karakter dan gambar orisinal. Suara karakter dibuat dengan AI text-to-speech.\n\n"
                "#KomplekDiamond #KisahNicol #KartunIndonesia")
        out.append(dict(id=p.stem, n=n, manifest=p, title=title, description=desc, marker=f"[Kisah Nicol: {p.stem}]",
                        short_title=m.get("short_title"), tags=m.get("tags") or []))
    return out


def channel_index(session, token):
    from drama_publish import channel_guard
    ch = channel_guard(token, R.PARAREL_CHANNEL)
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    found = {}
    for it in R.pages(session, f"{R.YOUTUBE}/playlistItems", {"part": "snippet", "playlistId": uploads,
                                                               "maxResults": 50}, "items"):
        sn = it["snippet"]
        for mk in re.findall(r"\[Kisah Nicol: (kn\d+(?:-short)?)\]", sn.get("description", "")):
            found.setdefault(mk, []).append(sn["resourceId"]["videoId"])
    for k, v in found.items():
        if len(set(v)) > 1:
            raise SystemExit(f"Ada lebih dari satu video untuk {k} di Pararel Story. Cek di Studio (tidak ada unggah baru).")
    return {k: v[0] for k, v in found.items()}


def state_of(session, vid):
    if not vid:
        return "none", {}
    st = R.video_record(session, vid)["status"]
    if st["privacyStatus"] == "public":
        return "public", st
    return ("scheduled" if st.get("publishAt") else "draft"), st


def queue_assets():
    out = gh("release", "view", QUEUE, "--json", "assets", check=False)
    try:
        return {a["name"] for a in json.loads(out or "{}").get("assets", [])}
    except json.JSONDecodeError:
        return set()


def plan():
    session, token = R.session_for("PARAREL_YT")
    idx = channel_index(session, token)
    assets = queue_assets()
    eps = episodes()
    rows = []
    for e in eps:
        s, _ = state_of(session, idx.get(e["id"]))
        rows.append(dict(id=e["id"], yt=s, master=master_name(e["id"]) in assets, short=idx.get(e["id"] + "-short")))
    pub = next((r for r in rows if r["yt"] != "public" or not r["short"]), None)
    backlog = sum(1 for r in rows if r["master"] and r["yt"] == "none")
    prod = next((r for r in rows if r["yt"] == "none" and not r["master"]), None)
    if prod and backlog >= MAX_BACKLOG:
        print(f"Antrean Nicol penuh ({backlog}/{MAX_BACKLOG} master menunggu slot) -> tidak produksi dulu.")
        prod = None
    for r in rows:
        print(f"  {r['id']}: YouTube={r['yt']} master_di_antrean={r['master']} short={'ada' if r['short'] else '-'}")
    res = dict(produce=prod["id"] if prod else "", publish=pub["id"] if pub else "", backlog=backlog)
    print("Plan Nicol:", res)
    if out := os.environ.get("GITHUB_OUTPUT"):
        with open(out, "a") as f:
            f.write(f"produce={res['produce']}\npublish={res['publish']}\n")
    return res


def slot_for(now):
    today = now.replace(hour=SLOT_EP[0], minute=SLOT_EP[1], second=0, microsecond=0)
    if now <= today + timedelta(minutes=CATCHUP_MIN):
        return today
    return today + timedelta(days=1)


def audio_energy(master):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(master), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("h", raw)
    sec = 8000
    return [sum(abs(x) for x in a[i:i + sec:8]) / (sec / 8) for i in range(0, len(a) - sec, sec)]


def best_window(energy, length=30, head=8, tail=12):
    """Start second of the liveliest `length`-second window (skips title card and outro)."""
    n = len(energy)
    lo, hi = head, max(head, n - tail - length)
    if hi <= lo:
        return max(0, (n - length) // 2)
    best, best_s = lo, -1.0
    for s in range(lo, hi + 1):
        w = energy[s:s + length]
        score = sum(w) + 0.5 * sum(abs(w[i] - w[i - 1]) for i in range(1, len(w)))   # loud + lively (dialogue swings)
        if score > best_s:
            best, best_s = s, score
    return best


def make_short(master, out):
    start = best_window(audio_energy(master))
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(master), "-t", "30", "-filter_complex",
        "[0:v]split=2[bg][fg];[bg]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=16[back];"
        "[fg]scale=720:-2[front];[back][front]overlay=0:(H-h)/2",
        "-map", "0:a:0", "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-movflags", "+faststart", str(out)], check=True)
    print(f"Short Nicol dari detik {start}-{start + 30} (momen paling hidup)")
    return start


def make_thumb(master, out, n):
    """Series-distinct thumbnail: teal 'KISAH NICOL' band + episode badge (Bayu uses his own yellow vlog style)."""
    font = next((f for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if Path(f).is_file()), "")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(master)], capture_output=True, text=True).stdout.strip() or 60)
    t = max(5.0, dur * 0.38)
    ff = f":fontfile={font}" if font else ""
    vf = ("scale=1280:720,eq=saturation=1.25:contrast=1.08,"
          "drawbox=x=0:y=ih-150:w=iw:h=150:color=0x0f766e@0.88:t=fill,"
          f"drawtext=text='KISAH NICOL'{ff}:fontsize=78:fontcolor=white:borderw=4:bordercolor=black:x=40:y=h-128,"
          f"drawtext=text='EPS. {n}'{ff}:fontsize=64:fontcolor=0xfde047:borderw=4:bordercolor=black:x=w-tw-40:y=h-120")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(master), "-frames:v", "1", "-vf", vf,
                    "-q:v", "3", str(out)], check=True)


def set_thumb(session, vid, thumb):
    try:
        r = session.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}&uploadType=media",
                         data=Path(thumb).read_bytes(), headers={"Content-Type": "image/jpeg"}, timeout=60)
        print("thumbnail:", "ok" if r.ok else f"HTTP {r.status_code}")
    except Exception as e:  # noqa - a thumbnail never blocks a release
        print("::warning::thumbnail Nicol gagal:", type(e).__name__)


def schedule(session, vid, when):
    late = when <= datetime.now(R.WITA) + timedelta(minutes=2)    # catch-up inside the slot window -> public now
    status = {"privacyStatus": "public"} if late else {"privacyStatus": "private", "publishAt": when.isoformat()}
    body = {"id": vid, "status": dict(status, selfDeclaredMadeForKids=False, containsSyntheticMedia=True, embeddable=True)}
    r = session.put(f"{R.YOUTUBE}/videos", params={"part": "status"}, json=body, timeout=45)
    if not r.ok:
        print(f"publishAt belum bisa dipasang (HTTP {r.status_code}); run berikutnya mencoba lagi.")
        return False
    got = r.json()["status"]
    if late:
        print(f"{vid} tayang sekarang (catch-up slot):", got.get("privacyStatus"))
        return got.get("privacyStatus") == "public"
    ok = got.get("privacyStatus") == "private" and datetime.fromisoformat(got["publishAt"].replace("Z", "+00:00")) == when
    print(f"{vid} dijadwalkan tayang {when.isoformat()}" if ok else "Jadwal belum terkonfirmasi YouTube.")
    return ok


def fetch_master(epid, dest):
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    gh("release", "download", QUEUE, "-p", dest.name, "-D", str(dest.parent), "--clobber", check=False)
    return dest if dest.is_file() else None


def publish():
    import yt_guard
    from drama_publish import upload
    session, token = R.session_for("PARAREL_YT")
    idx = channel_index(session, token)
    now = datetime.now(R.WITA)
    eps = episodes()
    states = {e["id"]: state_of(session, idx.get(e["id"])) for e in eps}
    prev_public = True     # kn01 is the first episode of the restarted series
    playlist = R.ensure_playlist(session)
    for e in eps:
        s, st = states[e["id"]]
        vid = idx.get(e["id"])
        if s == "public" and idx.get(e["id"] + "-short"):
            prev_public = True
            continue
        if not prev_public:
            print(f"{e['id']}: menunggu episode sebelumnya tayang dulu.")
            return 0
        # one new Nicol episode per WITA day: another episode already went public today -> wait
        slot = slot_for(now)
        if s in ("none", "draft"):
            if any(states[x["id"]][0] == "public" and states[x["id"]][1].get("publishAt", "")[:10] == slot.strftime("%Y-%m-%d")
                   for x in eps if x["id"] != e["id"]):
                slot += timedelta(days=1)
            if now < slot - timedelta(hours=STAGE_HOURS_BEFORE):
                print(f"{e['id']}: menunggu jendela unggah privat ({(slot - timedelta(hours=STAGE_HOURS_BEFORE)).strftime('%d-%m %H:%M')} WITA) untuk slot {slot.strftime('%d-%m %H:%M')} WITA.")
                return 0
        master = Path("home-state") / master_name(e["id"])
        if s == "none":
            if not fetch_master(e["id"], master):
                print(f"{e['id']}: master belum ada di antrean {QUEUE}.")
                return 0
            pre = yt_guard.preflight("pararel", "long", master, e["title"], e["description"], token=token)
            if not pre.ok:
                print("Upload Nicol ditunda:", ", ".join(pre.reasons))
                return 0
            vid = upload(token, master, {"title": e["title"], "description": e["description"] + "\n\n" + e["marker"],
                                         "tags": list(dict.fromkeys(SERIES_TAGS + list(e.get("tags") or [])))[:20]},
                         "private")
            print(f"{e['id']} diunggah privat: https://youtu.be/{vid}")
            yt_guard.record(pre, vid, f"https://youtu.be/{vid}")
            thumb = master.with_suffix(".jpg")
            try:
                make_thumb(master, thumb, e["n"])
                set_thumb(session, vid, thumb)
            except Exception as ex:  # noqa
                print("::warning::thumbnail Nicol tidak dibuat:", type(ex).__name__)
            R.ensure_playlist_item(session, playlist, vid)
            s = "draft"
        if s == "draft":
            schedule(session, vid, slot)
        # its Short: 30 min after the episode, links to it, held private + publishAt as well
        if not idx.get(e["id"] + "-short"):
            ep_time = slot if s != "public" else datetime.fromisoformat(
                (st.get("publishAt") or now.isoformat()).replace("Z", "+00:00")).astimezone(R.WITA)
            short_at = ep_time + timedelta(minutes=SHORT_DELAY_MIN)
            while short_at < now + timedelta(minutes=20):      # missed -> next 19:30 slot, never a random hour
                short_at = short_at.replace(hour=SLOT_EP[0], minute=SLOT_EP[1] + SHORT_DELAY_MIN) + timedelta(days=1)
                if short_at - timedelta(days=1) >= now + timedelta(minutes=20):
                    short_at -= timedelta(days=1)
            if not fetch_master(e["id"], master):
                if s == "public":
                    print(f"::warning::{e['id']}: master tidak ada di {QUEUE} -> Short dilewati, lanjut episode berikutnya.")
                    prev_public = True
                    continue
                print(f"{e['id']}: master tidak ada -> Short Nicol menunggu master.")
                return 0
            sp = master.with_name(f"{e['id']}-short.mp4")
            make_short(master, sp)
            core = re.sub(r"\s*\|.*$", "", e["title"]).strip()
            st_title = e.get("short_title") or SHORT_TITLES[e["n"] % len(SHORT_TITLES)]
            title = f"{st_title} | Kisah Nicol Eps. {e['n']} #Shorts"[:100]
            desc = (f"Cuplikan Kisah Nicol Eps. {e['n']}: {core}.\n\nEpisode lengkap: https://youtu.be/{vid}\n\n"
                    f"#Shorts #KomplekDiamond #KisahNicol\n\n[Kisah Nicol: {e['id']}-short]")
            pre = yt_guard.preflight("pararel", "short", sp, title, desc, token=token)
            if not pre.ok:
                print("Short Nicol ditunda:", ", ".join(pre.reasons))
                return 0
            sid = upload(token, sp, {"title": title, "description": desc, "tags": ["Shorts"] + SERIES_TAGS}, "private")
            yt_guard.record(pre, sid, f"https://youtu.be/{sid}")
            print(f"Short {e['id']} diunggah privat: https://youtu.be/{sid}")
            schedule(session, sid, short_at.replace(second=0, microsecond=0))
        return 0   # one episode per run/day
    print("Semua episode Nicol yang ada sudah tayang. Tambah naskah di home/episodes/knNN.json.")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if cmd == "plan":
        plan()
    elif cmd == "publish":
        sys.exit(publish())
    elif cmd == "thumb":
        make_thumb(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "short":
        make_short(Path(sys.argv[2]), Path(sys.argv[3]))
