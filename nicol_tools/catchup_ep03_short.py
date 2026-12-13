"""Rebuild and verify one requested Short from the already-public Nicol Eps. 3."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = "UCsYXONkxl1DxkmvkLUdhmnA"
EPISODE = "ep03"
SHORT = "short_ep03"
SOURCE_ID = "QkH-YZjXqOs"
SOURCE_SHA = "7027cad1f128bbca1b47ca6b995457491c6d4aca8ecfddfc397d77aac5a16108"
MARKS_SHA = "bde922ea93690307cbb056dbf027f618d17da32540c154d33a1d2244953fb32a"
SCORE_SHA = "b01e5cc01c48aad773b2e358abd17f2a5ef40008a801d39570a86a4c36c0c387"
TITLE = "Udin Membela, Malah Makin Parah | Kisah Nicol Eps. 3 #Shorts"
FS = 48000
START, END, LENGTH = 88.11, 148.29, 60.208333

TAKES = (
    (2, 9, 'nicol', 'line_7980b190be2b9b91.wav', 'e3ff85d6a5afb227', 0.451) ,
    (4, 0, 'udin', 'line_71a528e1641f9e2a.wav', 'ea8ba5137bf94f3f', 20.2643) ,
    (4, 1, 'darmi', 'line_bb706ade12190cf6.wav', '2e2999b715eb6d9c', 29.8773) ,
    (4, 2, 'udin', 'line_96fcacb96f9d05a0.wav', 'c449e2d8f22b5433', 31.9638) ,
    (4, 3, 'udin', 'line_572a764d9f884203.wav', '62dfd8c58fddab6c', 37.4943) ,
    (4, 4, 'nicol', 'line_ac1dfe2d92061697.wav', '69b587bce3e5e05f', 41.8665) ,
    (4, 5, 'darmi', 'line_7012714006cfc300.wav', 'fe7ca44ffe38a1d8', 47.3407) ,
    (5, 0, 'sumi', 'line_34da4d982aae374e.wav', '9eb882ed758775c4', 53.7781) ,
    (5, 1, 'sumi', 'line_bc6b000e38eab1d0.wav', '7885a71174851215', 57.5119) ,
)


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def digest(path, method="sha256"):
    with path.open("rb") as f:
        return hashlib.file_digest(f, method).hexdigest()


def run(*args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    require(result.returncode == 0, f"{args[0]}: requested media operation did not pass")
    return result.stdout


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_state(root):
    cfg = load(root / "drama_auto/config.json")
    require(cfg.get("channel_id") == CHANNEL and cfg.get("privacy", "public") == "public"
            and cfg.get("upload_enabled") is True, "Configured publishing channel or privacy changed")
    pub = load(root / "drama_auto/published.json")
    all_rows = pub["videos"] + pub.get("scheduled", [])
    require(not any(r.get("episode_id") == SHORT for r in all_rows), "Short already recorded; do not duplicate")
    require(any(r.get("episode_id") == EPISODE and r.get("video_id") == SOURCE_ID for r in pub["videos"]),
            "Full film does not match the published source")
    meta = load(root / "drama_auto/meta/short_ep03.json")
    require(meta.get("episode_id") == SHORT and meta.get("source_episode") == EPISODE
            and meta.get("title") == TITLE and meta.get("playlist") == "Kisah Nicol Shorts",
            "Existing title, parent and playlist do not match the requested Short")
    meta["description"] = meta["description"].replace("{FULL_URL}", "https://youtu.be/" + SOURCE_ID)
    return meta


def extract_assets(root, episode, audio_dir):
    verification = load(audio_dir / "asr_verified.json")
    for scene, line, character, wav, checksum, start in TAKES:
        row = episode["scenes"][scene]["lines"][line]
        require(row["who"] == character, "Dialogue order mismatch")
        key = hashlib.sha1(f"g1|{row['who']}|{row['text']}".encode()).hexdigest()[:16]
        require(wav == f"line_{key}.wav", "Dialogue archive file is not the original line")
        rec = verification.get(wav, {})
        require(rec.get("ok") is True and rec.get("sha") == checksum and rec.get("cid") == character
                and digest(audio_dir / wav, "sha1")[:16] == checksum,
                "Archived take did not match verified original")
        yield start, audio_dir / wav


def inspect_dialogue(media, takes, minimum):
    sr = 8000
    pcm = np.frombuffer(run("ffmpeg", "-v", "error", "-i", str(media), "-map", "0:a:0",
                            "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"), dtype="<i2") / 32768.0
    bp = signal.butter(3, [160, 3250], fs=sr, btype="bandpass", output="sos")
    ref = signal.sosfiltfilt(bp, pcm)
    metrics = []
    for start, path in takes:
        src_sr, src = wavfile.read(path)
        needle = signal.sosfiltfilt(bp, signal.resample_poly(src / 32768.0, sr, src_sr))
        center = round(start * sr)
        begin = max(0, center - round(.040 * sr))
        finish = center + len(needle) + round(.040 * sr)
        window = ref[begin:finish]
        seq = signal.fftconvolve(window, needle[::-1], mode="valid")
        e = np.r_[0., np.cumsum(window ** 2)]
        seq /= np.sqrt(np.maximum(1e-10, e[len(needle):] - e[:-len(needle)]) * np.dot(needle, needle))
        peak = int(np.argmax(seq))
        require(seq[peak] >= minimum and abs((begin + peak - center) / sr) <= .025,
                "Original dialogue and video timing did not match")
        metrics.append(float(seq[peak]))
    return min(metrics)


def media_quality(media, visual_reference):
    streams = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(media)))
    require(57 <= float(streams["format"]["duration"]) <= 63.2, "Short duration outside limits")
    require([(x.get("codec_name"), x.get("width"), x.get("height")) for x in streams["streams"]
             if x["codec_type"] == "video"] == [("h264", 1080, 1920)], "Short video stream not vertical H.264")
    require([(x.get("codec_name"), x.get("channels")) for x in streams["streams"] if x["codec_type"] == "audio"]
             == [("aac", 2)], "Short audio not stereo AAC")
    run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(media), "-f", "null", "-")
    def video_hash(p):
        return run("ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v:0", "-c", "copy", "-f", "hash", "-")
    require(video_hash(media) == video_hash(visual_reference), "Video or subtitles changed during audio remix")


def mix(root, takes, out):
    vi = np.zeros(round(FS * LENGTH))
    for start, p in takes:
        src_sr, x = wavfile.read(p)
        x = signal.resample_poly(x.astype(np.float64) / 32768, FS, src_sr)
        rms = np.sqrt(np.mean(x[np.abs(x) > .015] ** 2))
        x *= np.clip(.112 / max(rms, .01), .65, 1.5)
        k = round(FS * start)
        f = round(.008 * FS)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        require(k >= 0 and k + len(x) <= len(vi), "Archived dialogue doesn't fit clip")
        vi[k:k+len(x)] += x

    s = root / "drama_assets/score/Lorong-Nada-Gesek.mp3"
    require(digest(s) == SCORE_SHA, "Approved score integrity check failed")
    cue_audio = np.frombuffer(run("ffmpeg", "-v", "error", "-i", str(s), "-f", "f32le",
                                  "-ac", "2", "-ar", str(FS), "-"), dtype="<f4").reshape(-1, 2)
    audio = np.stack([vi, vi], axis=-1)
    for start, end, db, offset in ((0., 9.20, -39, 2.), (51.20, 60.15, -38, 8.)):
        a, b, j = (round(x * FS) for x in (start, end, offset))
        cue = cue_audio[j:j+b-a].astype(np.float64)
        require(len(cue) == b-a, "Approved music excerpt does not fit")
        scale = 10 ** (db/20) / np.sqrt(np.mean(cue ** 2))
        f = round(.62 * FS)
        cue[:f] *= np.linspace(0, 1, f)[:, None]
        cue[-f:] *= np.linspace(1, 0, f)[:, None]
        audio[a:b] += cue * scale
    rng = np.random.default_rng(17703)
    lowpass = signal.butter(3, 110, fs=FS, output="sos")
    room = signal.sosfilt(lowpass, rng.normal(0, 1, len(vi)))
    room *= .0033 / np.sqrt(np.mean(room ** 2))
    room *= np.clip(np.minimum(np.arange(len(vi)), np.arange(len(vi))[::-1]) / (FS * .25), 0, 1)
    audio += room[:, None]
    require(np.max(np.abs(audio)) < .95, "Audio clipping risk")
    wavfile.write(out, FS, np.round(audio * 32767).astype("<i2"))


def rebuild(root, full, marks, base_cut=None):
    from tools import drama_score_policy as score
    meta = validate_state(root)
    ep = load(root / "drama_auto/episodes/ep03.json")
    takes = list(extract_assets(root, ep, root / "drama_assets/v3/audio/ep03"))
    work = full.parent
    if base_cut is None:
        require(digest(full) == SOURCE_SHA and digest(marks) == MARKS_SHA,
                "Historical full film or original timing marks changed")
        import drama_auto_short
        points = load(marks)
        require(len(points["lines"]) == sum(len(x.get("lines") or []) for x in ep["scenes"]) == 43,
                "Historical timing marks do not correspond to the episode")
        original_picker = drama_auto_short.pick_window
        # Reproduce the fixed, verified native cut; never use arbitrary workflow input.
        drama_auto_short.pick_window = lambda _ep, _marks: (START, END)
        try:
            base_cut = work / "visual-source.mp4"
            meta["window"] = drama_auto_short.make_short(ep, 3, full, marks, base_cut)
        finally:
            drama_auto_short.pick_window = original_picker
    else:
        meta["window"] = {"start": START, "end": END, "duration": 60.2}
    inspect_dialogue(base_cut, takes, .70)
    wav, out = work / "rebuilt-mix.wav", work / "short_ep03.mp4"
    mix(root, takes, wav)
    run("ffmpeg", "-y", "-v", "error", "-i", str(base_cut), "-i", str(wav),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=10,aresample=48000",
        "-c:a", "aac", "-b:a", "160k", "-t", "60.209", "-movflags", "+faststart", str(out))
    media_quality(out, base_cut)
    margin = inspect_dialogue(out, takes, .96)
    print(f"Visual/decode gates passed; all 9 original takes matched in sync, minimum correlation {margin:.3f}.")
    meta.update(score.stamp(out))  # only the verified replacement mix is stamped
    require(score.current(meta, out), "Final score checksum mismatch")
    mp = work / "short_ep03.meta.json"
    mp.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return out, mp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--publish", action="store_true")
    opts = ap.parse_args()
    require(Path.cwd() == ROOT, "Run from the Nicol checkout")
    out, meta = rebuild(ROOT, opts.source_dir / "ep03.mp4", opts.source_dir / "ep03_marks.json")
    import drama_publish
    original = drama_publish.access_token()
    drama_publish.channel_guard(original, CHANNEL)
    if not opts.publish:
        print("Verified approved Pararel Story channel; dry run only, no upload.")
        return
    require(os.environ.get("GITHUB_ACTIONS") == "true", "Publishing must use the controlled Actions job")
    result = drama_publish.main(["--video", str(out), "--meta", str(meta)])
    require(result == 0, "Existing publisher stopped or rejected upload; do not force")
    ledger = load(ROOT / "drama_auto/published.json")
    row = next((r for r in ledger["videos"] if r.get("episode_id") == SHORT), None)
    require(row and row.get("video_id"), "No new verified Short receipt")
    params = f"part=snippet,status&id={row['video_id']}"
    status, info, _ = drama_publish.http("GET", "https://www.googleapis.com/youtube/v3/videos?" + params, original)
    found = info.get("items", []) if status == 200 else []
    require(len(found) == 1 and found[0]["snippet"]["channelId"] == CHANNEL
            and found[0]["status"]["privacyStatus"] == "public",
            "YouTube did not confirm the expected public Short; do not submit again")
    print(f"Public readback confirmed for {row['url']}")


if __name__ == "__main__":
    main()
