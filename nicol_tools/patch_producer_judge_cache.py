"""Nicol-only patch: content-addressed voice verdicts for the pinned engine."""
from pathlib import Path
import sys

OLD_INIT = '''    for c in clips:
        h = hashlib.sha1(Path(c[5]).read_bytes()).hexdigest()[:16]
        cp = CACHE / f"judge_{VERSION}_{h}_{c[3]}.json"
'''
NEW_INIT = '''    for c in clips:
        _, cid, text, emo, direction, wav = c
        # Cache identity includes the exact WAV and the complete judging contract.
        # Scene IDs are deliberately excluded: identical audio/context can be reused
        # after a cut or script rearrangement, but changed direction/name/text cannot.
        audio_hash = hashlib.sha256(Path(wav).read_bytes()).hexdigest()
        contract = {
            "cache_schema": "nicol-exact-voice-judge-v2",
            "producer_version": VERSION, "judge_system": JUDGE_SYSTEM,
            "thresholds": TH, "character_id": cid,
            "character_name": names.get(cid, cid), "expected_text": text,
            "emotion": emo, "direction": direction, "audio_sha256": audio_hash,
        }
        h = hashlib.sha256(json.dumps(contract, sort_keys=True, ensure_ascii=False,
                                      separators=(",", ":")).encode("utf-8")).hexdigest()
        cp = CACHE / f"judge_exact_v2_{h}.json"
'''
OLD_WRITE = '            cp.write_text(json.dumps(r, ensure_ascii=False))'
NEW_WRITE = '''            # Persist only the structured verdict. Never put audio, script,
            # model-generated notes, keys or positional IDs in the Actions cache.
            proof = {k: r[k] for k in ("naturalness", "robotic", "emotion_match", "clipped")}
            if use_cache:
                try:
                    cp.write_text(json.dumps(proof, sort_keys=True))
                except OSError:
                    log("  producer: audio verdict cache write failed; keeping live judgment")'''
OLD_MKDIR = '    CACHE.mkdir(parents=True, exist_ok=True)\n    out, todo = {}, []'
NEW_MKDIR = '''    try:
        CACHE.mkdir(parents=True, exist_ok=True)
    except OSError:
        use_cache = False
        log("  producer: audio verdict cache unavailable; judging without cache")
    out, todo = {}, []'''
def patch_source(source):
    for old, new in ((OLD_INIT, NEW_INIT), (OLD_WRITE, NEW_WRITE), (OLD_MKDIR, NEW_MKDIR)):
        if source.count(old) != 1:
            raise ValueError("Pinned Nicol producer cache anchor changed; revalidate before use")
        source = source.replace(old, new, 1)
    compile(source, "drama_producer.py", "exec")
    return source

if __name__ == "__main__":
    p = Path(sys.argv[1]) / "drama_producer.py"
    p.write_text(patch_source(p.read_text(encoding="utf-8")), encoding="utf-8")
