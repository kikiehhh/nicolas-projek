#!/usr/bin/env python3
"""Future-only Nicol scene-level reveal review. Source plan validation, not a release QA receipt."""
import argparse, json
from pathlib import Path
from typing import Iterable

GHOST_ACTORS = frozenset(("kunti","suster_ngesot","hantu_dokter","ara_hantu",
    "pocong","pocong_merah","tuyul","kuntilanak","sundel_bolong_merah"))
MODES = frozenset(("auto","shadow","rgb","torch"))
CLASSIFICATIONS = frozenset(("sudden","continuous","non_startling","shadow_only"))

def is_ghost(cid):
    return isinstance(cid,str) and (cid in GHOST_ACTORS or cid.startswith(("hantu_","pocong_","sundel_")))

def step_lists(scene):
    yield "steps", scene.get("steps",[])
    for i,line in enumerate(scene.get("lines",[])):
        for side in ("before","after"):
            yield f"lines/{i}/{side}",line.get(side,[])

def candidates(episode):
    """Conservative author-review candidates; not a detector of actual pixel visibility."""
    for i,scene in enumerate(episode.get("scenes",[])):
        prefix=f"scenes/{i}"
        # Existing character actors may be continuity, a cut from another POV,
        # a known friendly spirit, or a new reveal. Author classifies explicitly.
        for cid in sorted(set(scene.get("cast",[]))):
            if is_ghost(cid):
                yield dict(path=f"{prefix}/cast/{cid}",ghost=cid,form="actor")
        for path,steps in step_lists(scene):
            for j,step in enumerate(steps):
                kind=step.get("do")
                if kind=="ghost":
                    yield dict(path=f"{prefix}/{path}/{j}",ghost=step.get("variant") or "generic",form="apparition",reveal_mode=step.get("reveal_mode"))
                elif kind=="fx" and step.get("kind") in ("ghost_shadow","chase") and (step.get("kind")=="ghost_shadow" or step.get("ghost")):
                    yield dict(path=f"{prefix}/{path}/{j}",ghost=step.get("ghost") or "shadow",form=step.get("kind"))
                elif kind=="run" and step.get("pursuit"):
                    yield dict(path=f"{prefix}/{path}/{j}",ghost=step.get("pursuit"),form="pursuit")

def validate(episode, plan):
    """Validate declared intent only; human/vision QA must inspect actual timing and visibility."""
    errors=[]; expected={x["path"]:x for x in candidates(episode)}
    if plan.get("version")!="future-reveal-review-v1" or plan.get("episode")!=episode.get("id"):
        errors.append("plan identity/version mismatch")
    # Explicit future scope; do not retrofit currently held or historical episodes.
    import re
    m=re.fullmatch(r"ep([0-9]{2,3})",str(episode.get("id")))
    if not m or int(m[1])<9:
        errors.append("existing/current Nicol episodes are outside future reveal policy")
    rows=plan.get("entries")
    if not isinstance(rows,list):
        return ["entries must be a list"]
    actual=set()
    for r in rows:
        if not isinstance(r,dict):
            errors.append("entry must be an object");continue
        path=r.get("path"); state=r.get("classification")
        if not isinstance(path,str) or path in actual or path not in expected:
            errors.append(f"unexpected or duplicate candidate {path}");continue
        actual.add(path)
        if state not in CLASSIFICATIONS:
            errors.append(f"{path}: declare sudden/continuous/non_startling/shadow_only");continue
        if not isinstance(r.get("reason"),str) or not r["reason"].strip():
            errors.append(f"{path}: reason required (camera/reveal continuity)")
        mode=r.get("mode")
        candidate=expected[path]
        if candidate["form"]=="apparition":
            required_modes={"sudden":("sudden",),"continuous":("continuous",),"non_startling":("gentle","gradual"),"shadow_only":("gentle","gradual")}[state]
            if candidate["reveal_mode"] not in required_modes:
                errors.append(f"{path}: actual ghost step reveal_mode must be one of {required_modes}")
        if state=="sudden":
            if mode not in MODES:
                errors.append(f"{path}: choose one bounded reveal treatment")
            if r.get("sting") not in ("auto_if_gap","authored","speech_safe_deferred"):
                errors.append(f"{path}: use one synchronized sting or document speech-safe timing")
            if r.get("localized_effect") is not True:
                errors.append(f"{path}: effect must be local/brief, no fullscreen flash")
            if r.get("natural_visibility") is not True:
                errors.append(f"{path}: preserve the beam/occlusion/light logic")
        elif mode not in (None,"none") or r.get("sting") not in (None,False,"none"):
            errors.append(f"{path}: no repeat reveal effect/sting for {state}")
    for path in sorted(expected.keys()-actual):
        errors.append(f"{path}: missing explicit reveal/continuity classification")
    return errors

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("episode"); ap.add_argument("--plan")
    a=ap.parse_args(); e=json.loads(Path(a.episode).read_text())
    if not a.plan:
        print(json.dumps(list(candidates(e)),indent=2));return
    p=json.loads(Path(a.plan).read_text()); errors=validate(e,p)
    print(json.dumps(dict(ok=not errors,errors=errors,scope="author_plan_only",visual_qa_required=True,publication_allowed=False),indent=2))
    if errors:raise SystemExit(1)
if __name__=="__main__":main()
