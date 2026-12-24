"""Scoped Nicol seven ward blocking: grounded Ara, natural sob and matched knocks."""
from pathlib import Path
import sys
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
def edit(file,old,new):
    p=base/file;s=p.read_text()
    if new in s:return
    if s.count(old)!=1:raise RuntimeError(f"Expected one anchor: {file}: {old[:80]}")
    s=s.replace(old,new,1);compile(s,str(p),"exec");p.write_text(s)
edit("drama_auto_stage.py",'SFX_OK = {','SFX_OK = {"ara_cry","ara_cry_distant","ara_cry_soft","quiet_single_knock",')
edit("drama_auto_stage.py",'\nFX_OK = {','\nFX_OK = {"ara_pull","ara_knock","ara_bed_down",')
edit("drama_auto_stage.py",'            if st["kind"]=="inspection_door" and str(p.get("label","")).startswith("master:"):','''            if st["kind"]=="ara_knock":
                beats.extend([("wait",dur*.5),("sfx","quiet_single_knock"),("wait",dur*.5)])
                i+=1
                continue
            if st["kind"]=="inspection_door" and str(p.get("label","")).startswith("master:"):''')
edit("drama_satpam.py",'SFX_EXEMPT = {','SFX_EXEMPT = {"ara_cry","ara_cry_distant","ara_cry_soft","quiet_single_knock",')
edit("drama_satpam.py",'{"cast": GHOSTS, "do": {"ghost"}, "next": True}','{"cast": GHOSTS | {"ara_hantu"}, "do": {"ghost"}, "next": True}')
# Scope custom poses to existing ward Ara and exact episode; never change other renders.
edit("drama_auto_produce.py",'        scn["source_scene"] = si','        if ep.get("id")=="ep07" and ep.get("story_revision") in ("rescue-crossover-v5-nicol7-ara-natural-dialogue","rescue-crossover-v6-nicol7-ward-door-clear","rescue-crossover-v7-nicol7-long-hall-ara-cry","rescue-crossover-v8-nicol7-ara-missing-doll","rescue-crossover-v9-nicol7-doll-doctor-chase","rescue-crossover-v10-nicol7-chase-continuity"):\n            scn["ara_ward_revision"]=True\n            if ep.get("story_revision") in ("rescue-crossover-v8-nicol7-ara-missing-doll","rescue-crossover-v9-nicol7-doll-doctor-chase","rescue-crossover-v10-nicol7-chase-continuity"): scn["ara_doll_missing"]=True\n            if sc.get("nicol_doctor_chase"): scn["nicol_doctor_chase"]=True\n            if si==2:\n                actors["nicol"]["x"]=200.; actors["iqbal"]["x"]=-130.\n                scn["beats"]=[("cam","wide"),("walk","nicol",810.,2.15,False),("walk","iqbal",480.,2.15,False),("wait",2.15)]+scn["beats"]\n            if si==4:\n                scn["beats"] += [("cam","wide"),("walk","iqbal",-850.,3.5,False),("walk","nicol",-520.,3.5,False),("walk","ara_hantu",-10.,3.5,False),("wait",3.5)]\n        scn["source_scene"] = si')
edit("drama_yt.py",'        if type(sc.get("source_scene")) is int:', '        if sc.get("ara_ward_revision"): S["ara_ward_revision"]=True\n        if sc.get("ara_doll_missing"): S["ara_doll_missing"]=True\n        if sc.get("nicol_doctor_chase"): S["nicol_doctor_chase"]=True\n        if type(sc.get("source_scene")) is int:')
edit("drama_yt.py",'def make_sfx(name):','''def make_sfx(name):
    if name=="quiet_single_knock":
        return make_sfx("quiet_knocks")[:round(SR*.23)]
    if name in ("ara_cry","ara_cry_distant","ara_cry_soft"):
        # CC0 recorded child sniffle: Craig Smith, R15-57-Child Crying.wav,
        # https://freesound.org/people/craigsmith/sounds/479836/ (edited and level-matched).
        import base64,zlib
        pcm=zlib.decompress(base64.b64decode((Path(__file__).resolve().parent/"nicol_tools"/"ara_cry_pcm.b64").read_text()))
        src=np.frombuffer(pcm,dtype="<i2").astype(np.float32)/32768.
        tt=np.arange(round(len(src)*SR/16000))*16000/SR
        audio=np.interp(tt,np.arange(len(src)),src).astype(np.float32)
        distant=name.endswith("distant")
        if distant:
            # Mild lowpass for sound through a closed ward door.
            audio=np.convolve(audio,np.ones(7,np.float32)/7,mode="same").astype(np.float32)
        audio=np.tanh(2.4*audio).astype(np.float32)  # soften loud peak, bring up real sniffles
        dry=audio*(.54 if distant else .74)
        out=dry.copy()
        for delay,g in ((.067,.20),(.131,.10)):
            n=round(delay*SR)
            out[n:]+=dry[:-n]*g
        if name=="ara_cry_soft":
            out=out[round(.9*SR):round(1.75*SR)].copy()*.45
            n=round(.06*SR);out[:n]*=np.linspace(0,1,n);out[-n:]*=np.linspace(1,0,n)
        return out.astype(np.float32)''')
# Floor-seated legs with a child-scale constrained ground anchor, independent of adult stool seating.
edit("drama_rig.py",'    if cid == "ara_hantu":\n        st = dict(st, hands=((6.,-20.),(-3.5,-19.)), prop="boneka_ara")','''    if cid == "ara_hantu":
        st = dict(st, hands=((6.,-20.),(-3.5,-19.)), prop=None if st.get("ara_doll_missing") else "boneka_ara")
        if st.get("ara_floor") and st.get("pose")=="sit":
            st["sit_facing"]=-1
            st["lean"]=-7.
            st["bob"]=0.
            fy += 15.0*ppu*CAST[cid]["height"]''')
# Both hands adhere to same body; original torch remains in Iqbal's right hand.
edit("drama_yt.py",'        y = actor_y(S, cid, t)\n        if st.get("board"):', '''        y = actor_y(S, cid, t)
        if cid=="ara_hantu" and S.get("ara_doll_missing"): st["ara_doll_missing"]=True
        if S.get("ara_ward_revision") and S.get("bg")=="rs_bangsal":
            if cid=="ara_hantu" and st.get("pose")=="sit":
                # The hip rests on the fixed ward mattress at y=700. During
                # descent, lower hip continuously, extending legs before landing.
                k=PPU*R.CAST[cid]["height"]*actor_scale(S,cid,t)
                fdown=next((f for f in S["fx"] if f["kind"]=="ara_bed_down" and f["t0"]<=t<f["t1"]),None)
                if fdown:
                    u=max(0.,min(1.,(t-fdown["t0"])/(fdown["t1"]-fdown["t0"])))
                    ease_down=u*u*(3-2*u)
                    hip=700+(y-34*k-700)*ease_down
                    st["pose"]="sit" if u<.44 else "stand"
                    y=hip+(25 if st["pose"]=="sit" else 34)*k
                    st["lean"]=-5*math.sin(math.pi*u)
                else:
                    y=700+25*k; st["lean"]=-3.
                if st["pose"]=="sit":st["sit_facing"]=-1
                st["bob"]=0.;st["sway"]=0.
                if current_speaker(S,t) is None:st["expr"]="sad"
            f=next((f for f in S["fx"] if f["kind"]=="ara_pull" and f["t0"]<=t<f["t1"]),None)
            if f and cid in ("iqbal","nicol"):
                u=(t-f["t0"])/(f["t1"]-f["t0"])
                a=math.sin(math.pi*u)**.65
                x+=34*a if cid=="iqbal" else -38*a
                st["lean"]=5*a;st["bob"]=0.;st["sway"]=0.
        if st.get("board"):''')
edit("drama_yt.py",'        for _door in (f for f in S["fx"] if f["kind"]=="inspection_door"):', '''        if S.get("ara_ward_revision") and ident=="iqbal":
            f=next((f for f in S["fx"] if f["kind"] in ("ara_pull","ara_knock") and f["t0"]<=t<f["t1"]),None)
            if f:
                u=(t-f["t0"])/(f["t1"]-f["t0"]);a=math.sin(math.pi*u)**.65
                k=PPU*z*R.CAST[ident]["height"]*actor_scale(S,ident,t)
                if f["kind"]=="ara_pull":
                    target=(actor_x(S,"nicol",t)-38*a-cx)*z+W/2-100*z
                    rx=(target-sx)/k;ry=-39.
                else:
                    target=(2379-float(S["world"]["offset"])-cx)*z+W/2
                    rx=(target-sx)/k;ry=(616*z-cy*z+H/2-sy)/k
                idle=R.GESTURES["idle"][1]
                st["hands"]=(st["hands"][0],(idle[0]*(1-a)+rx*a,idle[1]*(1-a)+ry*a))
                st["arm_front"]=(True,True);st["arm_free"]=(False,False)
                st["hand_kind"]=("fist","fist");st["elbow_w"]=(1.,-1.)
        for _door in (f for f in S["fx"] if f["kind"]=="inspection_door"):''')
edit("drama_finale_torch.py",'    loc=w.get("location")','''    loc=w.get("location")
    if S.get("ara_ward_revision") and cid=="iqbal" and any(f["kind"]=="ara_knock" and f["t0"]<=t<f["t1"] for f in S["fx"]):
        return (2.12,.74)
    if loc=="ward" and S.get("ara_ward_revision") and cid=="iqbal":
        # The beam lands on the real floor-seated child and remains aligned to its visible torch.
        return (.25,.68)''')
# Fixed interior furniture + physical exit doorway. Existing wall, beds and IVs retained.
edit("drama_sets_rs.py",'    _tube(p, 500, 30, 240, True); _tube(p, 1400, 30, 240, not n)','''    if n:
        p.rect(4,266,140,791,(51,59,61),INK,5)
        p.rect(13,280,115,786,(26,33,35),INK,4)
        p.poly([(115,280),(140,301),(140,768),(115,786)],(79,89,90),INK,3)
        p.rect(122,525,137,538,(153,125,75),INK,2)
        p.rect(1216,526,1334,614,(29,34,37),INK,2)
        p.rect(1665,570,1890,750,(101,113,112),INK,4)
        p.line([(1680,750),(1680,887)],INK,5);p.line([(1873,750),(1873,887)],INK,5)
        p.rect(1710,595,1838,630,(84,95,100),INK,3)
        p.line([(1620,825),(1620,890),(1690,890)],INK,4)
    _tube(p, 500, 30, 240, not n); _tube(p, 1400, 30, 240, not n)''')

edit("drama_yt.py",'        tint = np.asarray((1.0, 0.95, 0.79) if torch else (0.80, 0.90, 1.0), np.float32)','''        if S.get("ara_ward_revision") and torch:
            m+=.22*np.exp(-((dx/190)**2+(dy/230)**2))
        tint = np.asarray((1.0, 0.95, 0.79) if torch else (0.80, 0.90, 1.0), np.float32)''')
edit("drama_sets_rs.py",'    p.line([(1220, 580), (1250, 580), (1262, 545), (1278, 605), (1290, 580), (1330, 580)], (90, 255, 140), 3)','    p.line([(1220, 580), (1250, 580), (1262, 545), (1278, 605), (1290, 580), (1330, 580)], (50, 60, 59), 2)')

# Ara reaches the adults' waist when standing (.73 rig height × .69 scale), rather than looking toy-sized.
edit("drama_auto_produce.py",'actor["scale"]=float(actor.get("scale") or 1.0)*.45','actor["scale"]=float(actor.get("scale") or 1.0)*.69')


# Ara is a persistent companion, not a ghost reveal effect. Draw into the base
# scene under the same blackout ambient/torch mask as the adults. Other ghosts
# retain their existing reveal-only behavior.
edit("drama_yt.py",'        if powerless and (ident in GHOST_IDS or ident.startswith(("hantu_", "pocong", "sundel", "tuyul", "kuntilanak"))):','''        if powerless and ident=="ara_hantu" and S.get("arc_blackout"):
            # 80% ghost opacity, physically present in the base frame so
            # ambient darkness cannot erase her. No self-emitting glow.
            layer=Image.new("RGBA",fr.size,(0,0,0,0))
            an=R.draw_character(layer,ident,round(PPU*z*actor_scale(S,ident,t),2),sx,sy,st)
            mask=layer.getchannel("A").point(lambda v:round(v*.8))
            fr.paste(layer.convert("RGB"),(0,0),mask)
            anchors[ident]=an;states[ident]=st
            continue
        if powerless and (ident in GHOST_IDS or ident.startswith(("hantu_", "pocong", "sundel", "tuyul", "kuntilanak"))):''')

# Longer lateral travel with more camera movement, no actor cropping at the ward.
edit("drama_auto_stage.py",'if name in ("master_group_east","master_group_lobby_west","master_group_lobby_east","master_group_fork"):', 'if name in ("master_group_east","master_group_lobby_west","master_group_lobby_east","master_group_fork","master_group_east_stroll"):')
edit("drama_auto_stage.py",'loc,sign={"master_group_east":("east",1),','loc,sign={"master_group_east_stroll":("east",1),"master_group_east":("east",1),')
edit("drama_auto_stage.py",'d["group_shift"]=350*sign','d["group_shift"]=(200 if name=="master_group_east_stroll" else 350)*sign')

edit("drama_rig.py",'name="Rara", skin=(208,210,226), hair=(48,38,65), face="young",','name="Ara", skin=(200,212,222), hair=(40,34,57), face="young",')

edit("drama_rig.py",'head_wear="long", hair_clip=(189,165,200), blush=True, height=.73,','head_wear="long", hair_clip=(174,159,187), blush=False, height=.73,')

edit("drama_rig.py",'        if cid == "ara_hantu":\n            from drama_rescue_art import face_detail','        if cid == "ara_hantu":\n            if s==-1:\n                cv.ell(ex,ey+3.9,3.7,2.4,(140,145,168))\n                cv.arc(ex,ey+3.0,3.0,2.1,15,165,(112,119,146),.45)\n            from drama_rescue_art import face_detail')

edit("drama_rig.py",'    cv.poly(body, c)\n    if _belly(ch) >= 4 and not seated:','    cv.poly(body, c)\n    if cid=="ara_hantu":\n        # Weathered pajama cloth, no injury/gore: fixed smudges and worn seam\n        # stay attached to torso as she sits, descends or walks.\n        cv.ell(-5.6,-26.0,2.3,2.9,(104,102,132))\n        cv.ell(6.1,-11.7,1.5,2.3,(108,102,134))\n        cv.line([(-8.,-3.2),(-4.,-2.4),(-1.,-3.5),(2.,-2.5),(5.,-3.4)],(84,84,111),.55)\n    if _belly(ch) >= 4 and not seated:')

edit("drama_yt.py",'        if current_speaker(S,t)=="ara_hantu":return True','        if S.get("nicol_doctor_chase") and current_speaker(S,t) in ("hantu_dokter","suster_ngesot","iqbal","ara_hantu",None) and not any(a<=t<b for a,b,_,_ in S.get("walks",{}).get(cid,())):return True\n        if current_speaker(S,t)=="ara_hantu":return True')

# Exact staged five-character chase: the explicit master route is validated, not a blanket cast or run exemption.
edit("drama_auto_produce.py",'        cast = list(sc["cast"])[:4 if quartet or sc.get("arc_blackout") else MAX_ON_SCREEN]\n        xs = SLOTS[len(cast)]','        exact_chase=(ep.get("story_revision")in ("rescue-crossover-v9-nicol7-doll-doctor-chase","rescue-crossover-v10-nicol7-chase-continuity") and sc.get("nicol_doctor_chase") and set(sc["cast"])=={"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"} and sc.get("world",{}).get("location")=="east")\n        cast = list(sc["cast"]) if exact_chase else list(sc["cast"])[:4 if quartet or sc.get("arc_blackout") else MAX_ON_SCREEN]\n        xs = [180,510,840,1240,1640] if exact_chase else SLOTS[len(cast)]')
edit("drama_satpam.py",'            limit = 4 if rescue_quartet(sc) else MAX_ON_SCREEN','            exact_chase=(ep.get("story_revision")in ("rescue-crossover-v9-nicol7-doll-doctor-chase","rescue-crossover-v10-nicol7-chase-continuity") and sc.get("nicol_doctor_chase") and set(cast)=={"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"} and sc.get("world",{}).get("location")=="east")\n            limit = 5 if exact_chase else (4 if rescue_quartet(sc) else MAX_ON_SCREEN)')
edit("drama_run_gate.py",'        if not runs:\n            continue\n        start =','        if not runs:\n            continue\n        # The explicit scrolling east hospital chase travels along a single\n        # world strip. Prove real displacement plus next-shot continuity,\n        # rather than requiring artificial exits into another room.\n        if aligned and ep.get("story_revision")in ("rescue-crossover-v9-nicol7-doll-doctor-chase","rescue-crossover-v10-nicol7-chase-continuity") and ep_scenes[i].get("nicol_doctor_chase"):\n            w=s.get("world") or {}\n            nxt=acted[i+1] if i+1<len(acted) else None\n            nw=(nxt or {}).get("world") or {}\n            actors=s.get("actors") or {}; na=(nxt or {}).get("actors") or {}\n            expect={"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"} if i==5 else {"nicol","iqbal","ara_hantu"}\n            ends={b[1]:float(b[2]) for b in runs}\n            valid=(set(ends)==expect and w.get("location")==nw.get("location")=="east" and w.get("map")==nw.get("map")=="hospital" and float(w.get("end_offset",0))>=float(w.get("offset",0)))\n            for c,x in ends.items():\n                delta=x-float(actors[c]["x"])\n                valid=valid and (delta>=250 and delta+float(w["end_offset"])-float(w["offset"])>=(750 if i==5 else 550) if ep.get("story_revision")=="rescue-crossover-v10-nicol7-chase-continuity" else delta>=350) and (6<=next(b[3] for b in runs if b[1]==c)<=8 if ep.get("story_revision")=="rescue-crossover-v10-nicol7-chase-continuity" and i==5 else (5<=next(b[3] for b in runs if b[1]==c)<=8 if ep.get("story_revision")=="rescue-crossover-v10-nicol7-chase-continuity" else 1<=next(b[3] for b in runs if b[1]==c)<=3))\n                if c in na:valid=valid and abs(x+float(w["end_offset"])-float(na[c]["x"])-float(nw["offset"]))<=2\n            if not valid:issues.append(f"scene {i}: master chase lacks real rightward movement or continuous world coordinates")\n            continue\n        start =')

edit("drama_yt.py",'                theta=math.pi-.62','                theta=math.pi+.10 if S.get("nicol_doctor_chase") else math.pi-.62')
edit("drama_yt.py",'        if sundel_reveal:spread=.66','        if S.get("nicol_doctor_chase") and math.cos(theta)<0: spread=.72\n        if sundel_reveal:spread=.66')
edit("drama_yt.py",'                        st["senter_angle_deg"]=180+math.degrees(.62)','                        st["senter_angle_deg"]=180-math.degrees(.10) if S.get("nicol_doctor_chase") else 180+math.degrees(.62)')

edit("drama_finale_torch.py",'    moves=S.get("walks",{}).get(cid,[])','    moves=S.get("walks",{}).get(cid,[])\n    if S.get("nicol_doctor_chase") and cid=="iqbal" and loc=="east":\n        moving=next(((a,b) for a,b,_,_ in moves if a<=t<b),None)\n        if moving:\n            a,b=moving\n            return (pi+.10,.72) if a+.25*(b-a)<=t<a+.65*(b-a) else (.09,.55)\n        return (pi+.10,.72) if current_speaker(S,t)!="nicol" else (.09,.55)')

edit("drama_auto_stage.py",'            d["dur"] = clamp(st.get("dur"), 1, 3, 1.8)','''            _members={who,*st.get("with",[])}
            _chase=(st.get("nicol_chase") is True and (CUR_MASTER[0] or {}).get("map")=="hospital" and (CUR_MASTER[0] or {}).get("location")=="east" and _members in ({"nicol","iqbal","ara_hantu"},{"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"}))
            d["nicol_chase"]=_chase
            d["dur"] = clamp(st.get("dur"), 1, 8 if _chase else 3, 1.8)''')
edit("drama_auto_stage.py",'abs(current[a] - current[b]) >= MIN_GAP','abs(current[a] - current[b]) >= (280 if st.get("nicol_chase") else MIN_GAP)')
edit("drama_yt.py",'        lit_mask = np.clip((illumination.max(axis=2, keepdims=True) - ambient) * 3.2, 0, 1)','''        lit_mask = np.clip((illumination.max(axis=2, keepdims=True) - ambient) * 3.2, 0, 1)
        if S.get("nicol_doctor_chase"): lit_mask=np.maximum(lit_mask,.82)''')
edit("drama_finale_torch.py",'return (pi+.10,.72) if a+.25*(b-a)<=t<a+.65*(b-a) else (.09,.55)','return (pi+.08,.84) if a+.12*(b-a)<=t<a+.82*(b-a) else (.09,.55)')
edit("drama_finale_torch.py",'return (pi+.10,.72) if current_speaker(S,t)!="nicol" else (.09,.55)','return (pi+.08,.84) if current_speaker(S,t)!="nicol" else (.09,.55)')

edit("drama_auto_stage.py",'            d["nicol_chase"]=_chase','            d["nicol_chase"]=_chase\n            if _chase: d["distance"]=clamp(st.get("distance"),250,1920,350)')
edit("drama_auto_stage.py",'if abs(shift) >= 350 and all(abs(current[a] - current[b])','if abs(shift) >= (250 if st.get("nicol_chase") else 350) and all(abs(current[a] - current[b])')

# In the second chase the ghost pair stays on actual floor coordinates as camera pans.
edit("drama_yt.py",'    return x\n\n\ndef walking(S, cid, t):','''    if S.get("nicol_doctor_chase") and S.get("source_scene")==6 and cid in ("hantu_dokter","suster_ngesot") and not S["walks"][cid]:
        from drama_master_world import camera_offset
        w=S["world"]
        x-=camera_offset(w,S,t,actor_x)-float(w["offset"])
    return x


def walking(S, cid, t):''')
# Gait/steps use physical distance including camera pan, not just screen-space displacement.
edit("drama_yt.py",'            d = abs(x1 - x0) * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))','''            physical=abs(x1-x0)
            if S.get("nicol_doctor_chase") and (cid,t0) in S.get("runs",{}):
                w=S["world"];physical+=abs(float(w.get("end_offset",w["offset"]))-float(w["offset"]))
            d = physical * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))''')
edit("drama_yt.py",'                    ph = abs(x1 - x0) * (u if op == "run" else walk_profile(u, dur)) / stride','''                    physical=abs(x1-x0)
                    if S.get("nicol_doctor_chase") and op=="run":
                        w=S["world"];physical+=abs(float(w.get("end_offset",w["offset"]))-float(w["offset"]))
                    ph = physical * (u if op == "run" else walk_profile(u, dur)) / stride''')

edit("drama_auto_produce.py",'        scenes.append(scn)\n        for tr in travel:', '''        scenes.append(scn)
        if ep.get("id")=="ep07" and ep.get("story_revision")=="rescue-crossover-v10-nicol7-chase-continuity" and si in (1,4):
            scenes.append(dict(kind="card",style="door_transition",bg=sc["set"],dur=.86,text="",sfx="nicol_door_transition",arc_blackout=True,hard_cut=True))
        for tr in travel:''')
edit("drama_yt.py",'            if sc.get("sfx"):\n                sfx.append((t + 0.1, sc["sfx"]))\n            sfx.append((t + 0.05, "whoosh"))', '''            if S["style"]=="door_transition":
                sfx.append((t+.02,sc["sfx"]))
            else:
                if sc.get("sfx"):
                    sfx.append((t+.1,sc["sfx"]))
                sfx.append((t+.05,"whoosh"))''')
edit("drama_yt.py",'    if S.get("arc_blackout") and S["kind"] in ("title","card","end"):', '''    if S.get("style")=="door_transition" and S["kind"]=="card":
        return Image.new("RGB",(W,H),(0,0,0)).tobytes()
    if S.get("arc_blackout") and S["kind"] in ("title","card","end"):''')
edit("drama_yt.py",'def make_sfx(name):', '''def make_sfx(name):
    if name=="nicol_door_transition":
        # Audible hinge from the existing CC0 real door recording; short cut, no whoosh.
        raw=make_sfx("hall_door_open_recorded")
        x=raw[round(1.79*SR):round(2.59*SR)].copy()
        n=round(.035*SR)
        x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
        return x''')
# V11: explicit two connected fifteen-second corridor runs and non-graphic detachable ghost sleeve.
# Only the exact approved Nicol7 scenes carry nicol_v11_phase. The east map is extended
# between ward and pipe, preserving all earlier doors/props; later references migrate by 2400.
import json
p=base/"drama_master_locations.json"
m=json.loads(p.read_text()); east=m["maps"]["hospital"]["locations"]["east"]
if east["width"]==5600:
    east["width"]=8000
    for door in east["doors"]:
        if door["x"]>=2200:door["x"]+=2400
    p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
elif east["width"]!=8000:raise ValueError("east master width changed unexpectedly")
edit("drama_master_props.py",'("stretcher", 1120), ("pipe", 2305),\n        ("wheelchair", 3240), ("bench", 3960), ("damp", 4750)', '("stretcher", 1120), ("damp", 2390), ("bench", 2850), ("wheelchair", 3460), ("stretcher", 3920), ("pipe", 4705),\n        ("wheelchair", 5640), ("bench", 6360), ("damp", 7150)')
# Add two unique alcove doors visually to the added section without registering unconnected passage.
edit("drama_master_world.py",'        d.text((1135,234),"LORONG SERVIS",font=ImageFont.load_default(size=21),fill="#263b31",anchor="mm")','''        d.text((1135,234),"LORONG SERVIS",font=ImageFont.load_default(size=21),fill="#263b31",anchor="mm")
        if W==8000:
            for xx,label in ((2530,"LORONG SERVIS A"),(3650,"LORONG SERVIS B")):
                d.rectangle((xx,216,xx+220,254),fill="#aeb9b0",outline="#293d36",width=3)
                d.text((xx+110,235),label,font=ImageFont.load_default(size=16),fill="#263b31",anchor="mm")''')
edit("drama_auto_stage.py",'\nFX_OK = {"ara_pull","ara_knock","ara_bed_down",','\nFX_OK = {"nicol_arm_pull","nicol_arm_throw","ara_pull","ara_knock","ara_bed_down",')
edit("drama_auto_stage.py",'{"nicol","iqbal","ara_hantu"},{"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"}','{"nicol","iqbal","ara_hantu"},{"nicol","iqbal","ara_hantu","hantu_dokter"},{"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"}')
edit("drama_auto_stage.py",'8 if _chase else 3','15 if _chase else 3')
edit("drama_auto_produce.py",'beats += ST.steps_to_beats(extra, pos, rest_of, _prop_for, occ, max_total=10.0)','beats += ST.steps_to_beats(extra, pos, rest_of, _prop_for, occ, max_total=16.0 if sc.get("nicol_v11_phase") in ("pull_chase","throw_escape") else 10.0)')
edit("drama_auto_produce.py",'            if sc.get("nicol_doctor_chase"): scn["nicol_doctor_chase"]=True','            if sc.get("nicol_doctor_chase"): scn["nicol_doctor_chase"]=True\n            if sc.get("nicol_v11_phase"): scn["nicol_v11_phase"]=sc["nicol_v11_phase"]')
edit("drama_yt.py",'        if sc.get("nicol_doctor_chase"): S["nicol_doctor_chase"]=True','        if sc.get("nicol_doctor_chase"): S["nicol_doctor_chase"]=True\n        if sc.get("nicol_v11_phase"): S["nicol_v11_phase"]=sc["nicol_v11_phase"]')
edit("drama_yt.py",'S.get("source_scene")==6 and cid in ("hantu_dokter","suster_ngesot")','(S.get("source_scene")==6 or S.get("nicol_v11_phase")=="throw_escape") and cid in ("hantu_dokter","suster_ngesot")')
edit("drama_yt.py",'target=(2379-float(S["world"]["offset"])-cx)*z+W/2','target=((4779 if float(S["world"]["offset"])>3000 else 2379)-float(S["world"]["offset"])-cx)*z+W/2')
# Preserve the old proven run gate; added phases require each intended actor, >=1450 world pixels and 15s.
edit("drama_run_gate.py",'            expect={"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"} if i==5 else {"nicol","iqbal","ara_hantu"}','''            phase=ep_scenes[i].get("nicol_v11_phase")
            if phase in ("pull_chase","throw_escape"):
                expect={"nicol","iqbal","ara_hantu"} | ({"hantu_dokter"} if phase=="pull_chase" else set())
                moving={b[1]:b for b in runs}
                valid=(set(moving)==expect and w.get("location")==nw.get("location")=="east" and w.get("map")==nw.get("map")=="hospital")
                for c,b in moving.items():
                    delta=float(b[2])-float(actors[c]["x"])
                    valid=valid and delta>=250 and delta+float(w["end_offset"])-float(w["offset"])>=1450 and 14.9<=float(b[3])<=15.1
                    if c in na:valid=valid and abs(float(b[2])+float(w["end_offset"])-float(na[c]["x"])-float(nw["offset"]))<=2
                if not valid:issues.append(f"scene {i}: V11 chase missing physical 15-second corridor travel or exact continuity")
                continue
            expect={"nicol","iqbal","ara_hantu","hantu_dokter","suster_ngesot"} if i==5 else {"nicol","iqbal","ara_hantu"}''')
# Natural panting pose; no separate synthetic sound: the actor's approved voice delivers breath.
edit("drama_yt.py",'        y = actor_y(S, cid, t)\n        if cid=="ara_hantu"','''        y = actor_y(S, cid, t)
        if S.get("nicol_v11_phase")=="pant" and cid in ("nicol","iqbal","ara_hantu") and t<S["t0"]+5:
            u=max(0.,1-(t-S["t0"])/5)
            st["lean"]=-8*u; st["bob"]=(.8+.75*math.sin((t-S["t0"])*10))*u
            if current_speaker(S,t) is None:st["mouth"]=2
        if cid=="ara_hantu"''')
# Detachable arm state is specific to the two scenes, with normal rig anchors.
edit("drama_rig.py",'    if st.get("view") == "back":\n        return draw_character_rear','''    if st.get("nicol_pull_hands"):
        st=dict(st,hands=st["nicol_pull_hands"],arm_free=(False,False),arm_front=(True,True),hand_kind=("fist","fist"))
    if st.get("view") == "back":
        return draw_character_rear''')
edit("drama_rig.py",'    for a in arm_draws:\n        if not a[9]:','    for idx,a in enumerate(arm_draws):\n        if st.get("nicol_missing_arm") and idx==0:continue\n        if not a[9]:')
edit("drama_rig.py",'    for a in arm_draws:\n        if a[9]:','    for idx,a in enumerate(arm_draws):\n        if st.get("nicol_missing_arm") and idx==0:continue\n        if a[9]:')
edit("drama_rig.py",'    for i, (sx, sy, ex, ey, hx, hy, kind, _l1, _l2, _fr) in enumerate(arm_draws):\n        if prop','''    for i, (sx, sy, ex, ey, hx, hy, kind, _l1, _l2, _fr) in enumerate(arm_draws):
        if st.get("nicol_missing_arm") and i==0:continue
        if st.get("nicol_hold_arm") and i==1:
            nicol_loose_arm(frame,*S(hx,hy),kk,-.40)
        if prop''')
edit("drama_rig.py",'    return {"head": S(nx, ny - 14 + head_dy), "hand_r": S(*arm_draws[0][4:6]), "mouth": S(nx, ny - 6 + head_dy)}','''    return {"head": S(nx, ny - 14 + head_dy), "hand_r": S(*arm_draws[0][4:6]), "hand_l": S(*arm_draws[1][4:6]), "mouth": S(nx, ny - 6 + head_dy)}

def nicol_loose_arm(frame,x,y,k,angle):
    # Ghost's detachable sleeve, stylized sealed cloth and hand, no open wound.
    a=math.cos(angle);b=math.sin(angle)
    def pt(d):return (x+a*d*k,y+b*d*k)
    start,elbow,wrist=pt(-13),pt(1),pt(15)
    up=arm_seg_sprite("suster_ngesot",round(k,2),"upper",14.0)
    fore=arm_seg_sprite("suster_ngesot",round(k,2),"fore",14.0)
    hand=hand_sprite("suster_ngesot",round(k,2),"open")
    for im,piv,at,angle2 in [(up[0],up[1],start,seg_angle(*start,*elbow)),(fore[0],fore[1],elbow,seg_angle(*elbow,*wrist)),(hand[0],hand[1],wrist,seg_angle(*elbow,*wrist))]:
        _paste_rot(frame,im,piv,angle2,at)''')
# Draw a staged reach, detach, carry and ballistic throw in the actual compositor.
edit("drama_yt.py",'        if powerless and ident=="ara_hantu" and S.get("arc_blackout"):', '''        phase=S.get("nicol_v11_phase")
        pull=next((f for f in S["fx"] if f["kind"]=="nicol_arm_pull"),None)
        throw=next((f for f in S["fx"] if f["kind"]=="nicol_arm_throw"),None)
        if phase=="pull_chase" and pull and ident in ("hantu_dokter","suster_ngesot"):
            detach=pull["t0"]+.68*(pull["t1"]-pull["t0"])
            if pull["t0"]<=t<detach:
                u=(t-pull["t0"])/(detach-pull["t0"]);a=min(1,u*2.4)
                k=PPU*z*R.CAST[ident]["height"]*actor_scale(S,ident,t)
                sx+=(-105 if ident=="hantu_dokter" else 47)*z*a
                if ident=="hantu_dokter":st["pose"]="sit";st["sit_facing"]=0;sy+=42*z*a
                midpoint=( (actor_x(S,"hantu_dokter",t)+actor_x(S,"suster_ngesot",t))*.5-40-cx)*z+W/2
                # Reach sleeve wrist toward shared contact point; hands use the existing IK.
                target=((midpoint-sx+(20*z if ident=="suster_ngesot" else 0))/k,(815*z-cy*z+H/2-sy)/k-(35 if ident=="suster_ngesot" else 9))
                st["nicol_pull_hands"]=(st["hands"][0],target) if ident=="hantu_dokter" else (target,st["hands"][1])
            if t>=detach:
                if ident=="suster_ngesot":st["nicol_missing_arm"]=True
                else:
                    st["nicol_hold_arm"]=True;st["hands"]=(st["hands"][0],(-9.,-44.));st["arm_free"]=(True,False)
        if phase=="throw_escape" and ident=="hantu_dokter":
            release=(throw["t0"]+.50) if throw else S["t0"]+.50
            st["hands"]=(st["hands"][0],(13.,-45.));st["arm_free"]=(True,False);st["arm_front"]=(False,True)
            st["nicol_hold_arm"]=t<release
        if powerless and ident=="ara_hantu" and S.get("arc_blackout"):''')
edit("drama_yt.py",'            R.draw_character(ghost_layer, ident, round(PPU * z * scale, 2), sx, sy, st)\n            continue','''            gan=R.draw_character(ghost_layer, ident, round(PPU * z * scale, 2), sx, sy, st)
            if S.get("nicol_v11_phase")=="throw_escape" and ident=="hantu_dokter" and throw:
                release=throw["t0"]+.50
                if t>=release:
                    u=min(1.,(t-release)/1.20)
                    # During flight the hand starts at actual doctor wrist; afterwards
                    # landing stays fixed on world floor as camera follows the trio.
                    hx,hy=gan["hand_l"]
                    endx=(float(S["actors"][ident]["x0"])+235-(float(__import__("drama_master_world").camera_offset(S["world"],S,t,actor_x))-float(S["world"]["offset"]))-cx)*z+W/2
                    endy=(915-cy)*z+H/2
                    px=hx+(endx-hx)*u;py=hy+(endy-hy)*u-math.sin(math.pi*u)*110*z
                    R.nicol_loose_arm(ghost_layer,px,py,round(PPU*z*.95,2),-.40+u*math.tau*1.15)
            continue''')
# Dialogue and throw happen WHILE running, not after 15 seconds.
edit("drama_auto_produce.py",'beats += ST.steps_to_beats(clean_prior, pos, rest_of, _prop_for, occ, max_total=10.0)','beats += ST.steps_to_beats(clean_prior, pos, rest_of, _prop_for, occ, max_total=16.0 if sc.get("nicol_v11_phase") in ("pull_chase","throw_escape") else 10.0)')
edit("drama_auto_produce.py",'            if sc.get("nicol_v11_phase"): scn["nicol_v11_phase"]=sc["nicol_v11_phase"]','''            if sc.get("nicol_v11_phase"):
                scn["nicol_v11_phase"]=sc["nicol_v11_phase"]
                phase=sc["nicol_v11_phase"]
                if phase in ("pull_chase","throw_escape"):
                    bs=scn["beats"]
                    last=max(j for j,b in enumerate(bs) if b[0]=="run")
                    if bs[last+1]!=("wait",15):raise ValueError("V11 run needs exact 15s wait")
                    bs.pop(last+1)
                    if phase=="throw_escape":
                        # Doctor advances 450 px in seven seconds while the camera moves 560;
                        # relative screen position moves left; he stops after seven seconds.
                        bs.insert(last+1,("run","hantu_dokter",float(actors["hantu_dokter"]["x"])-110,7.,False))
                    bs.append(("wait_run",))''')
edit("drama_yt.py",'            elif op == "wait":\n                t += b[1]','''            elif op == "wait_run":
                t=max(t,max(S["runs"].values(),default=t))
            elif op == "wait":
                t += b[1]''')
edit("drama_yt.py",'                return True, d, (1 if x1 > x0 else -1), t - t0, t1 - t','                return True, d, (1 if x1 > x0 else -1), t - t0, t1 - t') if False else None
edit("drama_yt.py",'            d = physical * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))\n            return True, d, (1 if x1 > x0 else -1), t - t0, t1 - t','''            if S.get("nicol_v11_phase")=="throw_escape" and cid=="hantu_dokter":
                physical=450.
            d = physical * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))
            return True, d, (1 if x1 > x0 or (S.get("nicol_v11_phase")=="throw_escape" and cid=="hantu_dokter") else -1), t - t0, t1 - t''')
edit("drama_yt.py",'                    ph = physical * (u if op == "run" else walk_profile(u, dur)) / stride','''                    if S.get("nicol_v11_phase")=="throw_escape" and cid=="hantu_dokter":physical=450.
                    ph = physical * (u if op == "run" else walk_profile(u, dur)) / stride''')
edit("drama_yt.py",'                S["fx"].append(dict(kind=kindfx, target=target, t0=t, t1=t + dur, p=params))','''                S["fx"].append(dict(kind=kindfx, target=target, t0=t, t1=t + dur, p=params))
                if kindfx=="nicol_arm_pull":sfx.append((t+.68*dur,"nicol_arm_crack"))''')
edit("drama_yt.py",'def make_sfx(name):','''def make_sfx(name):
    if name=="nicol_arm_crack":
        # Reuse the sharp latch transient from the user's existing recorded hinge asset.
        raw=make_sfx("hall_door_open_recorded")
        x=raw[round(.40*SR):round(.56*SR)].copy()
        n=max(1,round(.008*SR));x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
        return x''')
edit("drama_run_gate.py",'                expect={"nicol","iqbal","ara_hantu"} | ({"hantu_dokter"} if phase=="pull_chase" else set())','                expect={"nicol","iqbal","ara_hantu","hantu_dokter"}')
edit("drama_run_gate.py",'                    valid=valid and delta>=250 and delta+float(w["end_offset"])-float(w["offset"])>=1450 and 14.9<=float(b[3])<=15.1','''                    physical=delta+float(w["end_offset"])-float(w["offset"])
                    valid=valid and ((6.9<=float(b[3])<=7.1 and 449<=delta+(float(w["end_offset"])-float(w["offset"]))*7/15<=451) if (phase=="throw_escape" and c=="hantu_dokter") else (14.9<=float(b[3])<=15.1 and delta>=250 and physical>=1450))''')
edit("drama_satpam.py",'            limit = 5 if exact_chase else (4 if rescue_quartet(sc) else MAX_ON_SCREEN)','            limit = 5 if exact_chase else (4 if rescue_quartet(sc) or (ep.get("id")=="ep07" and sc.get("nicol_v11_phase")=="throw_escape" and set(cast)=={"nicol","iqbal","ara_hantu","hantu_dokter"}) else MAX_ON_SCREEN)')
# Flight uses fixed world ballistic endpoint as the camera pans.
edit("drama_yt.py",'                    hx,hy=gan["hand_l"]\n                    endx=', '                    hx,hy=gan["hand_l"]\n                    hx-=min(7.,max(0.,t-release))*64.2857*z\n                    endx=')
# The doctor stops for a shoe-lace gag; the trio's parallel runs remain 15 seconds.
edit("drama_auto_produce.py",'                    bs.append(("wait_run",))','''                    if phase=="throw_escape":
                        j=next(j for j,b in enumerate(bs) if b[0]=="say" and b[1]=="hantu_dokter" and b[2].startswith("Tungguuu!"))
                        bs.insert(j,("wait_actor_run","hantu_dokter"))
                    bs.append(("wait_run",))''')
edit("drama_yt.py",'            elif op == "wait_run":','''            elif op == "wait_actor_run":
                t=max(t,max((x[1] for x in S["walks"].get(b[1],[])),default=t))
            elif op == "wait_run":''')
edit("drama_yt.py",'    if S.get("nicol_doctor_chase") and (S.get("source_scene")==6 or S.get("nicol_v11_phase")=="throw_escape") and cid in ("hantu_dokter","suster_ngesot") and not S["walks"][cid]:','''    if S.get("nicol_v11_phase")=="throw_escape" and cid=="hantu_dokter" and S["walks"][cid]:
        end=S["walks"][cid][-1][1]
        if t>=end:
            from drama_master_world import camera_offset
            w=S["world"];x-=camera_offset(w,S,t,actor_x)-camera_offset(w,S,end,actor_x)
    if S.get("nicol_doctor_chase") and (S.get("source_scene")==6 or S.get("nicol_v11_phase")=="throw_escape") and cid in ("hantu_dokter","suster_ngesot") and not S["walks"][cid]:''')
edit("drama_yt.py",'            st["nicol_hold_arm"]=t<release','''            st["nicol_hold_arm"]=t<release
            end=next((b for a,b,_,_ in S["walks"].get(ident,[])),None)
            if end and t>=end:
                u=min(1.,(t-end)/.35)
                # Crouch low, both hands reach the shoelace; no other cast stops.
                st["pose"]="sit";st["sit_facing"]=1;st["lean"]=-43*u
                st["hands"]=((20.,-9.+1.2*math.sin((t-end)*8)),(23.,-10.));st["arm_free"]=(False,False);st["arm_front"]=(True,True)
                st["nicol_shoe_tie"]=True''')
edit("drama_rig.py",'    if st.get("nicol_pull_hands"):', '''    if st.get("nicol_shoe_tie"):
        # Lower seated hip/body toward footwear while keeping feet on floor.
        st=dict(st);fy-=0.8*ppu
    if st.get("nicol_pull_hands"):''')
# Loose white shoelace loop close to the front shoe, disappears only when tied.
edit("drama_rig.py",'    return {"head": S(nx, ny - 14 + head_dy), "hand_r": S(*arm_draws[0][4:6]), "hand_l": S(*arm_draws[1][4:6]), "mouth": S(nx, ny - 6 + head_dy)}','''    if st.get("nicol_shoe_tie"):
        d=ImageDraw.Draw(frame)
        pts=[S(19.,0.),S(23.,-1.),S(27.,1.),S(24.,-4.),S(20.,0.)]
        d.line(pts,fill=(221,226,220),width=max(2,int(k*.45)),joint="curve")
        shoe=S(21.,0.);grip=min((S(a[4],a[5]) for a in arm_draws),key=lambda h:math.dist(h,shoe))
        d.line([shoe,(grip[0]+3*k,grip[1]+2*k),grip],fill=(221,226,220),width=max(2,int(k*.4)),joint="curve")
    return {"head": S(nx, ny - 14 + head_dy), "hand_r": S(*arm_draws[0][4:6]), "hand_l": S(*arm_draws[1][4:6]), "mouth": S(nx, ny - 6 + head_dy)}''')
edit("drama_finale_torch.py",'        if moving:\n            a,b=moving\n            return (pi+.08,.84) if a+.12*(b-a)<=t<a+.82*(b-a) else (.09,.55)','''        if moving:
            a,b=moving
            if S.get("nicol_v11_phase")=="throw_escape":
                return (pi+.08,.84) if t<a+12.7 else (.09,.55)
            return (pi+.08,.84) if a+.12*(b-a)<=t<a+.82*(b-a) else (.09,.55)''')
# Preserve Ara as the fourth non-speaking runner, only for the exact validated V11 east scene.
edit("drama_satpam.py",'        if "rescue_quartet" not in sc and len(set(cast) | set(speakers)) > MAX_ON_SCREEN:', '''        exact_v11_escape=(ep.get("id")=="ep07" and ep.get("story_revision")=="rescue-crossover-v10-nicol7-chase-continuity"
                          and sc.get("nicol_v11_phase")=="throw_escape" and sc.get("nicol_doctor_chase") is True
                          and set(cast)=={"nicol","iqbal","ara_hantu","hantu_dokter"} and set(speakers)<=set(cast)
                          and sc.get("world",{}).get("map")=="hospital" and sc.get("world",{}).get("location")=="east")
        if not exact_v11_escape and "rescue_quartet" not in sc and len(set(cast) | set(speakers)) > MAX_ON_SCREEN:''')
# Nicol6 final review: exact staged four-person fork run, not a general gate exemption.
edit("drama_auto_produce.py",'        scn["source_scene"] = si','''        if ep.get("id")=="ep06" and ep.get("story_revision")=="rescue-crossover-v2-nicol-all-right-two-door-fork" and si==4 and sc.get("nicol6_fork_run") is True:
            if not sc.get("fork_approach") or set(actors)!={"bayu","suzuki","iqbal","nicol"} or sc.get("world",{}).get("location")!="fork":
                raise ValueError("Invalid exact Nicol6 fork run")
            bs=scn["beats"];ix=[j for j,b in enumerate(bs) if b[0]=="walk"]
            if len(ix)!=4 or bs[ix[-1]+1][0]!="wait":raise ValueError("Missing staged four-person parallel approach")
            for j in ix:
                b=bs[j];bs[j]=("run",b[1],b[2],6.5,False)
            bs[ix[-1]+1]=("wait",6.5)
            scn["nicol6_fork_run"]=True
        scn["source_scene"] = si''')
edit("drama_yt.py",'        if sc.get("nicol_v11_phase"): S["nicol_v11_phase"]=sc["nicol_v11_phase"]','''        if sc.get("nicol_v11_phase"): S["nicol_v11_phase"]=sc["nicol_v11_phase"]
        if sc.get("nicol6_fork_run"): S["nicol6_fork_run"]=True''')
edit("drama_yt.py",'            if S.get("nicol_doctor_chase") and (cid,t0) in S.get("runs",{}):','            if (S.get("nicol_doctor_chase") or S.get("nicol6_fork_run")) and (cid,t0) in S.get("runs",{}):')
edit("drama_yt.py",'                    if S.get("nicol_doctor_chase") and op=="run":','                    if (S.get("nicol_doctor_chase") or S.get("nicol6_fork_run")) and op=="run":')
edit("drama_run_gate.py",'        if not runs:\n            continue\n        # The explicit scrolling east hospital chase','''        if not runs:
            continue
        if aligned and ep.get("id")=="ep06" and i==4 and ep_scenes[i].get("nicol6_fork_run") is True:
            w=s.get("world") or {};nxt=acted[i+1];nw=nxt.get("world") or {}
            a=s["actors"];na=nxt["actors"];expected={"bayu","suzuki","iqbal","nicol"}
            valid=set(b[1] for b in runs)==expected and w.get("location")==nw.get("location")=="fork"
            for b in runs:
                who=b[1];d=float(b[2])-float(a[who]["x"]);physical=d+float(w["end_offset"])-float(w["offset"])
                valid=valid and d>=350 and physical>=1900 and abs(float(b[3])-6.5)<.01 and abs(float(b[2])+float(w["end_offset"])-float(na[who]["x"])-float(nw["offset"]))<=2
            if not valid:issues.append("Nicol6 fork approach failed real 6.5-second run and world continuity")
            continue
        # The explicit scrolling east hospital chase''')

# Owner-review-only remains private even when a rerender caller defaults to queue_release=True.
edit("drama_auto_produce.py",'    if not offline and queue_release:\n        dest = OUT / f"{out_id}_thumb.png"','''    # A GitHub pre-release in this public repo is not a private review store.
    if str(cfg.get("owner_review_hold_episode") or "").strip() in {epid, out_id}:
        queue_release = False
        log(f"  {out_id}: owner review hold; skip public release assets, retain Actions artifact")
    if not offline and queue_release:
        dest = OUT / f"{out_id}_thumb.png"''')
