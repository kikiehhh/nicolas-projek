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
# Current pinned engine has native arc blackout, group entry, exact scene marks,
# steady hands and optional roster ages. Preserve Nicol-specific review/order
# checks and authored panic direction with narrow, fail-closed source patches.
python3 - <<'PY'
from pathlib import Path

def edit(name, changes):
    path=Path(name)
    src=path.read_text(encoding="utf-8")
    for old,new,count in changes:
        if src.count(old)!=count:
            raise SystemExit("Unexpected pinned engine source in "+name+": "+old[:80])
        src=src.replace(old,new)
    compile(src,str(path),"exec")
    path.write_text(src,encoding="utf-8")

producer=Path("drama_auto_produce.py").read_text(encoding="utf-8")
renderer=Path("drama_yt.py").read_text(encoding="utf-8")
writer=Path("drama_auto_writer.py").read_text(encoding="utf-8")
acts=Path("drama_acts.py").read_text(encoding="utf-8")
for marker,source in [
    ('"loker_rs", "loker_rs_open") if sc.get("arc_blackout")', producer),
    ('if sc.get("group_entry"):', producer),
    ('scn["source_scene"] = si', producer),
    ('scene_marks = [', renderer),
    ('No procedural hand drift', renderer),
    ('A held phone is still', acts),
    ("c.get('age') is not None", writer),
]:
    if marker not in source:
        raise SystemExit("Required native engine feature absent: "+marker)

# Full and Short release prerequisites still use the real replacement ledger.
anchor='        rows = fetch().get("videos", [])\n        for row in rows:\n'
edit("drama_auto_publish.py", [(anchor,anchor+
    '            if episode == "ep06" and row.get("video_id") == "NTg7xzqUY2o":\n'
    '                continue  # removed historical upload is not a release signal\n',1)])

# Native compiled marks now replace the old renderer-side patch; fail closed
# unless every Nicol 6/7 source scene has an exact rendered time boundary.
anchor="    windows = scene_windows(ep, marks, duration)"
exact='''    if epid in ("ep06", "ep07"):
        try:
            rows = marks["scenes"]
            bounds = {row["si"]: row for row in rows}
            if len(rows) != len(bounds) or set(bounds) != {w[0] for w in windows}:
                raise ValueError("incomplete compiled scene timeline")
            exact = []
            previous = 0.0
            for si, _, _, sc, core in windows:
                row = bounds[si]
                t0, t1 = float(row["t0"]), float(row["t1"])
                if not 0.0 <= previous <= t0 < t1 <= duration + .2:
                    raise ValueError("invalid compiled scene bounds")
                previous = t1
                exact.append((si, t0, min(t1, duration), sc,
                              core if sc.get("lines") and core is not None and t0 < core < t1 else None))
            windows = exact
        except (KeyError, TypeError, ValueError):
            report["status"] = "deferred"
            report["detail"] = f"{epid} requires valid compiled scene timing before vision review"
            return report'''
edit("drama_auto_review.py", [(anchor,anchor+"\n"+exact,1)])

# Nicol 7 review originally missed the silent ward-door and exit actions, sampling
# mostly dialogue frames. Require compiled inspection phases, include the action
# and post-dialogue walking tail, and preserve the strict vision verdict.
phase_anchor='    action_samples = {}'
phase_code='''    if epid == "ep07":
        try:
            door = bounds[1]
            phases, = door["inspection_phases"]
            opened, = door["inspection"]
            a, b = float(door["t0"]), float(door["t1"])
            p0, p1, p2 = map(float, phases)
            opened = float(opened)
            if not a < p0 < p1 < p2 < opened < b:
                raise ValueError("invalid ordered ward door phases")
            # Closed leaf, reach, swing, open hold, then actual entry.
            action_samples[1] = [max(a+.1, p0-2.3), p0, p1, p2, opened,
                                 min(b-.1, opened+1.3), b-2.0, b-.15]
            # Final line ends before the authored group exit. Capture the walking
            # tail, never adjacent shots; retain full dialogue samples as well.
            row = bounds[4]
            a, b = float(row["t0"]), float(row["t1"])
            last = max(float(l["t1"]) for l in marks["lines"]
                       if a <= float(l["t0"]) < b)
            if not a < last < b:
                raise ValueError("missing ward exit tail")
            action_samples[4] = [last+(b-last)*f for f in (.05,.3,.6,.9)]
        except (KeyError, TypeError, ValueError):
            report["status"] = "deferred"
            report["ok"] = False
            report["detail"] = "Nicol 7 requires ordered ward door and exit action marks"
            return report'''
edit("drama_auto_review.py", [(phase_anchor,phase_anchor+"\n"+phase_code,1),
    ('if not contact_sheet(mp4, times, sheet):',
     'if not contact_sheet(mp4, times, sheet, width=1536 if epid == "ep07" and si in (1, 4) else 960):',1)])

# Authored open-hand wave should not acquire the default phone prop.
fn="def _prop_for(cid, gesture):\n"
if 'if gesture == "wave_r":' not in producer:
    edit("drama_auto_produce.py", [(fn,fn+'    if gesture == "wave_r":\n        return None\n',1)])
PY
# Keep the exact authored two-leg panic split using the current engine's native hard-cut path.
python3 - <<'PY'
from pathlib import Path

pair_guard = "def _nicol_panic_pair(ep, si, sc):\n    if not (ep.get(\"id\") == \"ep06\" and ep.get(\"story_revision\") in (\"rescue-crossover-v1-nicol-panic-split-voice-five\", \"rescue-crossover-v1-nicol-panic-staged-exit-voice-four-lobby-hit-nicol-inner\")\n            and si in (6, 7) and sc.get(\"kind\") == \"silent\" and sc.get(\"set\") == \"rs_lorong\"\n            and sc.get(\"arc_blackout\") is True and not (sc.get(\"card\") or \"\").strip()):\n        return False\n    cast, direction = ({\"bayu\", \"suzuki\"}, \"left\") if si == 6 else ({\"nicol\", \"iqbal\"}, \"right\")\n    steps = sc.get(\"steps\") or []\n    return (set(sc.get(\"cast\") or []) == cast and len(steps) == 2\n            and all(x.get(\"do\") == \"run\" and x.get(\"direction\") == direction for x in steps)\n            and {x.get(\"who\") for x in steps} == cast)\n"
def patch(source, old, new, count=1):
    if source.count(old) != count:
        raise SystemExit("Pinned engine changed; recheck Nicol panic staging.")
    return source.replace(old, new)

p = Path("drama_satpam.py")
s = p.read_text()
s = patch(s, "def auto_fix(ep, names=None, places=None):", pair_guard + "\n\ndef auto_fix(ep, names=None, places=None):")
walk = '            walkers = {x.get("who") for x in _steps(sc) if x.get("do") == "walk"}\n'
s = patch(s, walk, walk + '            if _nicol_panic_pair(ep, si, sc):\n                walkers.update(x["who"] for x in sc["steps"])\n', 2)
compile(s, str(p), "exec")
p.write_text(s)

p = Path("drama_auto_produce.py")
s = p.read_text()
anchor = '        # Continuous same-lorong cut: no generated'
s = patch(s, anchor, '        panic_hard_cut = panic_hard_cut or __import__("drama_satpam")._nicol_panic_pair(ep, si, sc)\n' + anchor)
compile(s, str(p), "exec")
p.write_text(s)

# Preserve the authored first travel leg for this one two-leg chase.
# The final compiled exit and continuity checks still run unchanged.
p = Path("drama_run_gate.py")
s = p.read_text()
old = '        if exit_run:\n            for st in runs:\n'
new = '''        if exit_run:
            from drama_satpam import _nicol_panic_pair
            preserve_two_legs = (si == 6 and _nicol_panic_pair(ep, si, sc)
                                 and all(set(st.get("with", [])) == set(sc["cast"]) - {st["who"]} for st in runs))
            for st in ([] if preserve_two_legs else runs):
'''
s = patch(s, old, new)
compile(s, str(p), "exec")
p.write_text(s)

PY

# Zero-Gemini visual preflight: keep the pinned engine's story and QA gates.
cp nicol_tools/drama_visual_preflight.py tools/drama_visual_preflight.py
python3 - <<'PY_PREFLIGHT'
from pathlib import Path
def patch(path,old,new):
    p=Path(path);s=p.read_text(encoding="utf-8")
    if s.count(old)!=1:raise SystemExit("Pinned preflight patch mismatch: "+path)
    s=s.replace(old,new)
    compile(s,path,"exec")
    p.write_text(s,encoding="utf-8")
anchor='    disabled = {k.strip() for k in disabled if isinstance(k, str)}'
patch("drama_keys.py",anchor,anchor+'''
    if os.getenv("DRAMA_GEMINI_USE_RESERVE","").strip().lower()!="true":
        disabled.update(_preferred(os.getenv("DRAMA_GEMINI_RESERVED_KEYS","GEMINI_API_KEY_13,GEMINI_API_KEY_14").split(",")))
''')
anchor='def voices_stage(epid, ep, roster, cfg, budget):'
patch("drama_auto_produce.py",anchor,'''def visual_before_voice(epid, ep, roster, cfg):
    import copy
    from tools import drama_visual_preflight as PV
    try:
        result=PV.run(copy.deepcopy(ep),roster,cfg,OUT/f"{epid}_visual_preflight")
    except Exception as exc:
        raise SatpamHold(epid,[f"PREFLIGHT VISUAL (0 Gemini): {type(exc).__name__}: {exc}"]) from exc
    log(f"  visual preflight {epid}: {result['sampled_frames']} frames, 0 Gemini requests")
    return result

'''+anchor)
anchor='    log(f"repair {epid} -> {output_id}")\n    missing, low, used = voices_stage'
patch("drama_auto_produce.py",anchor,'    log(f"repair {epid} -> {output_id}")\n    visual_before_voice(epid,ep,roster,cfg)\n    missing, low, used = voices_stage')
anchor='        missing, low, used = voices_stage(epid, ep, roster, cfg, budget)\n        ep["voice_missing"]'
patch("drama_auto_produce.py",anchor,'''        try:
            visual_before_voice(epid,ep,roster,cfg)
        except SatpamHold as exc:
            ep["status"]="held"
            ep["held_reasons"]=exc.reasons[:12]
            jsave(path,ep)
            summary.append(dict(episode=epid,status="held",reasons=exc.reasons[:12],tts_requests=0))
            log(f"{epid}: held before Gemini: {exc.reasons[:6]}")
            break
        missing, low, used = voices_stage(epid, ep, roster, cfg, budget)
        ep["voice_missing"]''')
anchor='def check_scenes(module_scenes: list, ep: dict | None = None) -> list[str]:'
patch("drama_run_gate.py",anchor,'def _opening_stop(sc, scene):\n    """Validate a genuine short parallel opening run that stops before speech."""\n    intro = sc.get("intro") or []\n    if not sc.get("run_continuation") or not intro or _script_runs(sc):\n        return None\n    step = intro[0]\n    if not isinstance(step, dict) or step.get("do") != "run":\n        return None\n    # Only an explicit two-person opening continuation; never exempt a normal chase.\n    try:\n        pair = [step["who"], *step.get("with", [])]\n        dist, dur = float(step["distance"]), float(step["dur"])\n        if (len(pair) != 2 or len(set(pair)) != 2 or set(pair) != set(sc.get("cast") or [])\n                or not set(pair) <= {line.get("who") for line in sc.get("lines") or []}\n                or step.get("pursuit") or step.get("direction") not in ("left", "right")\n                or not 350 <= dist <= 800 or not 1 <= dur <= 3\n                or any(not isinstance(st, dict) or st.get("do") != "wait" for st in intro[1:])):\n            return False\n        beats = scene.get("beats") or []\n        speech = next((k for k, b in enumerate(beats) if b and b[0] == "say"), len(beats))\n        running = [(k, b) for k, b in enumerate(beats) if b and b[0] == "run"]\n        if speech == len(beats) or len(running) != 2 or {b[1] for _, b in running} != set(pair):\n            return False\n        starts = {c: float(scene["actors"][c]["x"]) for c in pair}\n        delta = dist * (-1 if step["direction"] == "left" else 1)\n        if abs(starts[pair[0]] - starts[pair[1]]) < 330:\n            return False\n        if not all(k < speech and 150 <= starts[b[1]] <= 1770 and 150 <= b[2] <= 1770\n                   and abs(b[2]-starts[b[1]]-delta) <= 1 and abs(b[3]-dur) <= .05 for k,b in running):\n            return False\n        return any(b and b[0] == "wait" and b[1] >= dur for b in beats[running[-1][0]+1:speech])\n    except (KeyError, TypeError, ValueError, IndexError):\n        return False\n\n\n'+anchor)
anchor='        if aligned and _script_runs(ep_scenes[i]) and not runs:'
patch("drama_run_gate.py",anchor,'        if s.get("source_scene", i if aligned else None) == 0 and ep_scenes:\n            opening = _opening_stop(ep_scenes[0], s)\n            if opening is not None:\n                if not opening:\n                    issues.append(f"scene {i} ({s.get(\'bg\')}): pembuka lari belum utuh, searah, terlihat atau berhenti sebelum dialog")\n                continue\n'+anchor)
PY_PREFLIGHT

cp nicol_tools/drama_auto_short.py drama_auto_short.py
python3 nicol_tools/short_policy_patch.py drama_auto_publish.py

# world: engine copy only where this series has none yet (sync_shared then refreshes the shared parts)
mkdir -p drama_auto/world drama_auto/episodes drama_auto/meta drama_assets/v3/audio
for f in "$E"/drama_auto/world/*.json; do [ -e "drama_auto/world/$(basename "$f")" ] || cp "$f" drama_auto/world/; done
[ -f drama_auto/published.json ] || echo '{"videos": []}' > drama_auto/published.json
echo "engine overlay: bayu-projek@$(git -C "$E" rev-parse --short HEAD) -> Kisah Nicol"


# Fixed world master: do not unpin or replace the Nicol engine.
cp nicol_tools/drama_master_world.py drama_master_world.py
cp nicol_tools/drama_master_locations.json drama_master_locations.json
python3 nicol_tools/drama_master_patch.py .

# New master locations/artwork only. Existing pinned engine and release gates are unchanged.
cp nicol_tools/drama_rescue_sequence.py drama_rescue_sequence.py
cp nicol_tools/drama_master_door.py drama_master_door.py
cp nicol_tools/drama_sets_rs_stock.py drama_sets_rs_stock.py
cp nicol_tools/drama_master_props.py drama_master_props.py
python3 nicol_tools/patch_rescue_sequence.py .
python3 nicol_tools/patch_master_door.py .
python3 nicol_tools/patch_hospital_stock.py .
python3 nicol_tools/patch_hall_props.py .
cp nicol_tools/drama_sets_kenari_master.py drama_sets_kenari_master.py
python3 nicol_tools/patch_kenari_master.py .
cp nicol_tools/human_outro.py human_outro.py

# Exact master east/reunion and scoped Ara waist-height refinement (tested).
python3 nicol_tools/patch_n8_master.py .

# Exact tested master finale: local staging, torch sprite/beam, continuity only.
cp nicol_tools/drama_finale_torch.py drama_finale_torch.py
python3 nicol_tools/patch_finale_master.py .
python3 nicol_tools/patch_finale_torch.py .

# Canonical west V9 visual-only plate: three ordinary lockers, window, props, real exits.
cp nicol_tools/drama_side_hall.py drama_side_hall.py
python3 nicol_tools/patch_west_lockers.py .

# Canonical side-hall key animation: keep every legacy Nicol spirit unchanged outside key_run.
python3 - <<'PY_SIDEHALL_ART'
from pathlib import Path
p=Path('drama_rescue_art.py')
s=p.read_text(encoding='utf-8')
old='def spirit(frame,variant,sx,sy,scale,t,alpha,*,authored_size=None):'
if s.count(old)!=1 or 'def key_ring(' in s:
    raise SystemExit('Pinned rescue art changed; recheck side-hall compatibility')
s=s.replace(old,old.replace('def spirit','def _nicol_legacy_spirit'),1)
s += '\n\n' + '''def key_ring(draw, x, y, scale=1.0):
    """Readable metal ring and two teeth on a small keychain, anchored to its holder."""
    s=max(.2,float(scale)); ink=(50,38,25); brass=(235,192,82); gleam=(249,238,181)
    def pt(dx,dy): return (round(x+dx*s),round(y+dy*s))
    draw.ellipse([pt(-12,-10),pt(12,14)], outline=ink, width=max(1,round(5*s)))
    draw.ellipse([pt(-9,-7),pt(9,11)], outline=gleam, width=max(1,round(3*s)))
    draw.line([pt(-5,11),pt(-14,45),pt(-5,45),pt(-5,38)], fill=brass, width=max(2,round(6*s)))
    draw.line([pt(7,12),pt(19,38),pt(12,43),pt(10,36)], fill=gleam, width=max(2,round(6*s)))

def spirit(frame,variant,sx,sy,scale,t,alpha,*,authored_size=None,key_run=False,carry_keys=False,key_anchor_out=None,ground_y=None,key_direction=1,run_distance=None,taunt=False,startled=False,inline_key=True):
    # Preserve existing Nicol sprites unless this is the canonical stolen-key run.
    if not key_run:
        return _nicol_legacy_spirit(frame,variant,sx,sy,scale,t,alpha,authored_size=authored_size)
    if variant not in VARIANTS:
        return False
    # Temporary sprite render for proper alpha over RGB or RGBA frames.
    k=max(.2,float(scale))
    im=Image.new("RGBA",(340,460)); d=ImageDraw.Draw(im)
    ink=(23,21,33); ash=(174,183,185); silver=(227,228,211)
    bob=math.sin(t*12)
    def ellipse(*a,**kw): d.ellipse(*a,**kw)
    def poly(*a,**kw): d.polygon(*a,**kw)
    if variant in ("pocong","pocong_merah"):
        if variant=="pocong_merah":
            silver,ash=(187,51,57),(139,41,66)  # dyed fabric; no blood, stains or wounds
        ellipse((100,105,244,418),fill=silver,outline=ink,width=7)
        poly([(143,103),(127,42),(170,55),(191,30),(204,105)],fill=ash,outline=ink,width=6)
        ellipse((123,119,219,205),fill=ink,outline=(150,155,151),width=5)
        for x in (150,190):
            ellipse((x,151,x+12,161),fill=(207,222,208))
        for y in (222,290,360):
            poly([(107,y),(232,y+13),(239,y+29),(103,y+20)],fill=ash,outline=ink,width=3)
        bob=abs(bob)*-30
    elif variant=="tuyul":
        if key_run:
            # Each full stride comes from actual world travel, not wall-clock time.
            # One foot is always planted; reverse only when explicitly facing during the tease.
            phase=(float(run_distance)/105.0*math.tau if run_distance is not None else t*15)
            if taunt or startled:phase=0.
            for sign,hip in ((-1,153),(1,183)):
                leg_phase=phase+(math.pi if sign<0 else 0.)
                swing=math.sin(leg_phase)
                lift=0. if taunt or startled else 30*max(0.,swing)
                step_x=(sign*19 if taunt or startled else 41*math.cos(leg_phase))
                knee=(int(hip+step_x*.62+(12 if lift else 0)),315-int(lift*.38))
                foot=(int(hip+step_x),358-int(lift))
                d.line([(hip,278),knee,foot],fill=ink,width=25)
                d.line([(hip,278),knee,foot],fill=(143,150,137) if sign<0 else (172,177,161),width=16)
                d.ellipse((foot[0]-10,foot[1]-8,foot[0]+19,foot[1]+8),fill=(169,174,158),outline=ink,width=4)
            swing=0. if taunt or startled else math.sin(phase)*24
            d.line([(109,221),(92,245),(int(82-swing),230)],fill=ink,width=22)
            d.line([(109,221),(92,245),(int(82-swing),230)],fill=(177,183,169),width=13)
            key_y=167 if taunt else 186 if startled else 221
            elbow_y=188 if taunt else 203 if startled else 239
            d.line([(222,215),(242,elbow_y),(258,key_y)],fill=ink,width=25)
            d.line([(222,215),(242,elbow_y),(258,key_y)],fill=(177,183,169),width=15)
            ellipse((246,key_y-12,270,key_y+12),fill=(177,183,169),outline=ink,width=4)
            if carry_keys and inline_key:
                key_ring(d,263,key_y+10,.80)
        ellipse((102,198,235,290 if key_run else 338),fill=(174,180,162) if key_run else (114,131,94),outline=ink,width=7)
        ellipse((79,74,261,234),fill=(186,193,181) if key_run else (167,178,127),outline=ink,width=8)
        for x in (112,197):
            ellipse((x,145,x+30,177),fill=(225,229,214) if key_run else (208,225,172),outline=ink,width=5)
            ellipse((x+11,150,x+24,171),fill=(100,19,24) if key_run else ink)
        if key_run and startled:
            # Wide eyes, brows raised, startled open mouth. Feet remain planted.
            for x in (112,197):
                ellipse((x-3,141,x+33,182),fill=(232,235,219),outline=ink,width=4)
                ellipse((x+17,151,x+29,172),fill=(100,19,24))
                d.line([(x-1,132),(x+30,127)],fill=ink,width=5)
            ellipse((149,184,193,219),fill=ink,outline=ink,width=4)
        elif key_run and taunt:
            # Raised eyebrows and grin make the stolen-key joke visible without dialogue.
            d.line([(111,143),(139,137)],fill=ink,width=5)
            d.line([(198,137),(227,143)],fill=ink,width=5)
            d.arc((132,184,214,219),5,174,fill=ink,width=7)
        elif key_run:
            d.line([(112,141),(142,149)],fill=ink,width=5)
            d.line([(197,149),(227,141)],fill=ink,width=5)
            d.arc((139,199,205,223),190,345,fill=ink,width=5)
        else:
            d.arc((130,174,212,211),9,168,fill=ink,width=5)
        poly([(106,277 if key_run else 294),(233,277 if key_run else 297),(217,293 if key_run else 347),(123,293 if key_run else 347)],fill=(65,72,76),outline=ink,width=5)
        bob=bob*4 if key_run else bob*7+24
    elif variant=="kuntilanak":
        poly([(172,78),(102,109),(102,244),(86,394),(118,429),(250,416),(225,336),
              (235,137),(197,88)],fill=(224,229,234),outline=ink,width=8)
        d.line((126,394,146,271,145,206),fill=(156,167,191),width=6)
        d.line((206,390,189,296,196,191),fill=(168,177,201),width=6)
        poly([(101,239),(78,197),(98,136),(107,71),(145,54),(191,57),(223,87),
              (237,187),(223,239),(199,206),(199,135),(178,115),(162,84),
              (142,107),(127,141),(126,219)],fill=(22,20,30),outline=ink,width=6)
        ellipse((132,89,191,153),fill=(192,198,208),outline=ink,width=4)
        d.line((148,124,157,121,163,125),fill=ink,width=4)
        d.line((173,124,181,124),fill=ink,width=4)
        bob=bob*6
    else:
        poly([(165,82),(103,115),(89,210),(102,262),(114,380),(72,425),(257,425),(224,362),
              (243,213),(230,110)],fill=(132,44,60),outline=ink,width=8)
        poly([(165,157),(135,270),(149,330),(109,402),(223,388),(189,334),(194,256)],
             fill=(156,57,70),outline=(101,36,52),width=3)
        ellipse((112,63,223,176),fill=(32,24,38),outline=ink,width=6)
        ellipse((128,87,203,157),fill=(191,166,178),outline=ink,width=4)
        poly([(128,89),(187,76),(211,100),(193,163),(189,124),(169,114),(139,141)],
             fill=ink,outline=ink,width=4)
        d.line((143,127,154,126),fill=(226,198,168),width=4)
        d.line((187,130,197,131),fill=(226,198,168),width=4)
        bob=bob*8
    if authored_size is not None:
        top, bottom = ((74,367) if key_run else _TUYUL_BOUNDS) if variant == "tuyul" else _ADULT_BOUNDS[variant]
        world_height = 190.0 if variant == "tuyul" else _ADULT_WORLD_HEIGHT
        authored = max(.2, float(authored_size))
        # scale entered as authored * camera * .9; preserve depth without miniature adults.
        camera = float(scale) / (.9 * authored)
        depth = min(1.12, max(.82, authored))
        adult_k = camera * depth * world_height / (bottom - top)
        planted = sy + (bottom - 460 * .47) * k
        # A wide shot that already showed the head should not lose it merely from resizing.
        # An intentionally cropped/occluded original keeps the framing.
        if planted - (bottom - top - bob) * k >= 8:
            adult_k = min(adult_k, (planted - 8) / (bottom - top - bob))
        sy -= (bottom - 460 * .47) * (adult_k - k)
        k = adult_k
    if key_run and key_direction<0:
        im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im=im.resize((max(1,round(340*k)),max(1,round(460*k))),Image.Resampling.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda a: round(a*max(0,min(1,alpha)))))
    left, top = round(sx-im.width/2),round(sy-im.height*.47+bob*k)
    if key_run and ground_y is not None:
        # The actual opaque foot pixels determine the floor contact, including outline.
        bounds = im.getchannel("A").getbbox()
        if bounds:
            top = round(ground_y - bounds[3])
    if key_run and key_anchor_out is not None:
        key_anchor_out.update(x=left+(340-263 if key_direction<0 else 263)*k,y=top+(177 if taunt else 196 if startled else 231)*k,scale=k*.8)
    frame.paste(im,(left,top),im)
    return True''' + '\n'
compile(s,str(p),'exec')
p.write_text(s,encoding='utf-8')
PY_SIDEHALL_ART
# V4 locked junction route; scoped source only, no publishing or external calls.
python3 nicol_tools/patch_fork_v4.py .

# Nicol7: grounded child, aligned torch and original sob/knock cues.
python3 nicol_tools/patch_ara_ward.py .

# Recorded character-voice SFX, only on explicitly authored apparition cues.
cp nicol_tools/drama_ghost_voice.py drama_ghost_voice.py
python3 - <<'PY_GHOSTVOICE'
from pathlib import Path
def edit(file,old,new):
    p=Path(file);s=p.read_text()
    if new in s:return
    if s.count(old)!=1:raise RuntimeError("Ghost voice anchor mismatch: "+file)
    s=s.replace(old,new,1);compile(s,str(p),"exec");p.write_text(s)
edit("drama_auto_stage.py","\nSFX_OK = {",'\nSFX_OK = {"kunti_voice_laugh","sundel_voice_laugh",')
edit("drama_satpam.py",'"ghost": {"scream_f", "ghost", "laugh_f", "ghost_reveal"}','"ghost": {"kunti_voice_laugh","sundel_voice_laugh","scream_f", "ghost", "laugh_f", "ghost_reveal"}')
edit("drama_yt.py","def make_sfx(name):",'def make_sfx(name):\n    if name in ("kunti_voice_laugh","sundel_voice_laugh"):\n        from drama_ghost_voice import render\n        return render(name,SR).copy()')
PY_GHOSTVOICE

# Exact audio-judgment cache, compatible only with the pinned producer source.
python3 nicol_tools/patch_producer_judge_cache.py .
