"""Fail-closed ep08 private review. No queue, upload or writeback to main."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ENGINE = "69c3de35b2d7cdec82041a10e61d756e109471f0"
CONTRACT = "drama_auto/review_contracts/ep08.json"
SCRIPT = "drama_auto/episodes/ep08.json"
COMPONENT_TEST = "nicol_tools/check_nicol_v9_components.py"
SCHEMA = "nicol-ep08-private-review-v1"
REQUIRED_FILES = frozenset({
    "drama_auto_produce.py", "drama_yt.py", "drama_auto_stage.py",
    "drama_master_world.py", "drama_master_locations.json",
    "drama_rescue_art.py", "drama_rig.py", "drama_soundscape.py",
    "drama_auto_review.py", "drama_producer.py", "drama_satpam.py",
    "drama_voice_identity.py", "drama_audio_qa.py",
    "tools/drama_visual_preflight.py", "tools/drama_score_policy.py",
    "bayu_review_drive.py", "bayu_review_encrypted.py",
    "drama_auto/roster.json", "drama_auto/cast_looks.json",
    "drama_auto/world/hospital-routes.json",
    "drama_auto/world/hospital-background-bank.json",
    COMPONENT_TEST,
})
RULES = frozenset({
    "camera_midpoint_and_zoom", "chase_natural_exit",
    "door_contact_and_black_transition", "cabinet_foreground_occlusion",
    "torch_off_and_whisper_when_hidden", "ara_visible_and_carry_consistency",
    "headset_diegetic_timing", "approved_horror_ambience",
    "group_ten_meter_approach", "exact_scene_marks",
    "accepted_bayu_shared_beats",
})

class ReviewBlocked(RuntimeError):
    """No review package may be emitted."""

def sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def normalized_file(path):
    pos = PurePosixPath(path) if isinstance(path, str) else None
    return pos is not None and not pos.is_absolute() and path == pos.as_posix() and ".." not in pos.parts and "." not in pos.parts

def verify_context(cfg, ep, ledger, contract, episode, expected_script, actual_script, expected_bayu):
    if episode != "ep08" or ep.get("id") != episode:
        raise ReviewBlocked("ep08 explicit source required")
    if cfg.get("repo") != "kikiehhh/nicolas-projek" or cfg.get("enabled") is not False or cfg.get("upload_enabled") is not False:
        raise ReviewBlocked("Nicol must remain paused with upload disabled")
    for field in ("producer_enabled", "producer_judge", "producer_vision", "review_enabled"):
        if cfg.get(field) is not True:
            raise ReviewBlocked("mandatory production gate disabled")
    if type(cfg.get("producer_max_fail_lines")) is not int or cfg["producer_max_fail_lines"] != 0 or float(cfg.get("episode_min_seconds", 0)) < 300:
        raise ReviewBlocked("strict existing voice/duration gates required")
    if not isinstance(contract, dict) or contract.get("schema") != SCHEMA:
        raise ReviewBlocked("accepted Bayu and current Nicol alignment contract missing")
    if contract.get("episode") != episode or contract.get("bayu_episode") != "ep25":
        raise ReviewBlocked("shared episode identity mismatch")
    if ep.get("owner_review_required") is not True or contract.get("review_only") is not True:
        raise ReviewBlocked("exact script must be explicitly marked review-only")
    if not (sha256(expected_script) and expected_script == actual_script == contract.get("script_sha256")):
        raise ReviewBlocked("exact reviewed Nicol source hash mismatch")
    if not (sha256(expected_bayu) and expected_bayu == contract.get("approved_bayu_master_sha256")):
        raise ReviewBlocked("accepted Bayu master hash mismatch")
    if contract.get("engine_commit") != ENGINE:
        raise ReviewBlocked("engine pin mismatch; revalidate before changing it")
    if not isinstance(ep.get("scenes"), list) or not ep["scenes"]:
        raise ReviewBlocked("current Nicol script empty")
    if any(row.get("episode_id") == episode for key in ("videos", "scheduled") for row in (ledger.get(key) or [])):
        raise ReviewBlocked("Nicol ep08 already published or scheduled")
    files = contract.get("overlay_files")
    bed = contract.get("approved_horror_asset")
    if (not isinstance(files, dict) or not REQUIRED_FILES <= files.keys()
            or not all(normalized_file(p) and sha256(h) for p,h in files.items())
            or not normalized_file(bed) or bed not in files
            or not bed.startswith("drama_assets/") or not bed.lower().endswith((".wav", ".mp3", ".flac", ".ogg"))):
        raise ReviewBlocked("reviewed renderer/assets hash manifest incomplete")
    return contract

def verify_engine(contract, checked_engine, hash_reader):
    if checked_engine != ENGINE or contract["engine_commit"] != checked_engine:
        raise ReviewBlocked("engine checkout not exact")
    for name, expected in contract["overlay_files"].items():
        try:
            if hash_reader(name) != expected:
                raise ReviewBlocked("reviewed renderer/asset hash mismatch")
        except OSError as e:
            raise ReviewBlocked("reviewed renderer/asset missing") from e

def verify_component_report(report, contract):
    if (not isinstance(report, dict) or report.get("schema") != "nicol-v9-components-v1"
            or report.get("status") != "pass" or report.get("engine_commit") != contract["engine_commit"]
            or report.get("script_sha256") != contract["script_sha256"]
            or type(report.get("gemini_requests")) is not int or report.get("gemini_requests") != 0
            or not isinstance(report.get("passed"), list)
            or not all(isinstance(name, str) for name in report["passed"])
            or len(report["passed"]) != len(RULES)
            or set(report["passed"]) != RULES):
        raise ReviewBlocked("complete actual V9 component evidence required")

def digest_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ReviewBlocked("required exact review JSON missing or unreadable") from e

def repo_hash(name):
    path = ROOT / name
    if not normalized_file(name) or not path.is_file() or path.is_symlink() or ROOT not in path.resolve().parents:
        raise OSError("invalid reviewed asset/source path")
    return digest_file(path)

def read_context(args):
    cfg = read_json(ROOT/"drama_auto/config.json")
    ep = read_json(ROOT/SCRIPT)
    ledger = read_json(ROOT/"drama_auto/published.json")
    contract = read_json(ROOT/CONTRACT)
    verify_context(cfg, ep, ledger, contract, args.episode, args.script_sha256, repo_hash(SCRIPT), args.bayu_master_sha256)
    return cfg, ep, contract

def render(args):
    cfg, ep, contract = read_context(args)
    engine = subprocess.check_output(["git","-C",str(ROOT/"_engine"),"rev-parse","HEAD"], text=True).strip()
    verify_engine(contract, engine, repo_hash)
    # No API tokens or upload credentials are necessary for deterministic component checks.
    test_env = {k:v for k,v in os.environ.items()
                if not re.search(r"KEY|TOKEN|SECRET|PASSWORD|AUTH", k, re.I)}
    with tempfile.TemporaryDirectory(prefix="nicol-review-preflight-") as tmp:
        report = Path(tmp)/"components.json"
        try:
            subprocess.run([sys.executable, str(ROOT/COMPONENT_TEST),
                            "--episode", str(ROOT/SCRIPT),
                            "--report", str(report)],
                           cwd=ROOT, env=test_env, check=True, timeout=600)
        except (subprocess.SubprocessError, OSError) as e:
            raise ReviewBlocked("canonical V9 component suite did not pass") from e
        verify_component_report(read_json(report), contract)
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from tools import drama_visual_preflight as preflight
        roster = {c["id"]:c for c in read_json(ROOT/"drama_auto/roster.json")["cast"]}
        visual = preflight.run(deepcopy(ep), roster, cfg, Path(tmp)/"visual")
        if visual.get("status") != "pass" or visual.get("gemini_requests") != 0 or visual.get("sampled_frames", 0) < 1:
            raise ReviewBlocked("exact episode silent visual preflight failed")
    # Original online QA and encryption helpers only. No main workflow and no queue.
    from bayu_review_drive import require_qa_inputs, produce_review_pair, voice_review_proof
    from bayu_review_encrypted import check_recipient, check_output_directory, secure_package
    from tools import drama_score_policy as score
    check_recipient(args.recipient)
    if ROOT == args.artifact_dir.resolve() or ROOT in args.artifact_dir.resolve().parents:
        raise ReviewBlocked("private ciphertext destination must be outside repository")
    check_output_directory(args.artifact_dir)
    private_cfg = dict(cfg, enabled=True)  # in memory only: require_qa_inputs expects enabled
    require_qa_inputs(private_cfg, os.environ)
    state_paths = ("drama_auto/config.json", "drama_auto/published.json", SCRIPT, CONTRACT)
    state_before = {path:repo_hash(path) for path in state_paths}
    # Pinned helper uses finish_episode(..., offline=False, make_short=True,
    # require_short=True, queue_release=False), verifies full/Short pair and all QA.
    full, short, _, _ = produce_review_pair("ep08", private_cfg, ROOT/SCRIPT)
    if any(repo_hash(path) != h for path,h in state_before.items()):
        raise ReviewBlocked("review mutated protected config/ledger/source")
    proof = voice_review_proof(score.read_meta(ROOT/"drama_auto/meta/ep08.json"),
                               score.read_meta(ROOT/"drama_auto/meta/short_ep08.json"))
    secure_package("ep08", full, short, args.recipient, args.artifact_dir, proof)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--script-sha256", required=True)
    ap.add_argument("--bayu-master-sha256", required=True)
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--recipient")
    ap.add_argument("--artifact-dir", type=Path)
    args = ap.parse_args()
    os.umask(0o077)
    try:
        read_context(args)
        if args.preflight_only:
            print("Exact source/alignment contract passed; no render or TTS performed.")
            return 0
        if not args.recipient or args.artifact_dir is None:
            raise ReviewBlocked("validated native age public recipient and private artifact destination required")
        render(args)
        print("Private full/Short review passed standard QA and ciphertext packaged.")
        return 0
    except ReviewBlocked as e:
        print("Private review held:", str(e), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
