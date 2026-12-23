"""Scoped Nicol seven ward blocking: grounded Ara, natural sob and matched knocks."""
from pathlib import Path
import sys
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path(".")
def edit(file,old,new):
    p=base/file;s=p.read_text()
    if new in s:return
    if s.count(old)!=1:raise RuntimeError(f"Expected one anchor: {file}: {old[:80]}")
    s=s.replace(old,new,1);compile(s,str(p),"exec");p.write_text(s)
edit("drama_auto_stage.py",'SFX_OK = {','SFX_OK = {"ara_cry","ara_cry_distant","quiet_single_knock",')
edit("drama_auto_stage.py",'\nFX_OK = {','\nFX_OK = {"ara_pull","ara_knock",')
edit("drama_auto_stage.py",'            if st["kind"]=="inspection_door" and str(p.get("label","")).startswith("master:"):','''            if st["kind"]=="ara_knock":
                beats.extend([("wait",dur*.5),("sfx","quiet_single_knock"),("wait",dur*.5)])
                i+=1
                continue
            if st["kind"]=="inspection_door" and str(p.get("label","")).startswith("master:"):''')
edit("drama_satpam.py",'SFX_EXEMPT = {','SFX_EXEMPT = {"ara_cry","ara_cry_distant","quiet_single_knock",')
edit("drama_satpam.py",'{"cast": GHOSTS, "do": {"ghost"}, "next": True}','{"cast": GHOSTS | {"ara_hantu"}, "do": {"ghost"}, "next": True}')
# Scope custom poses to existing ward Ara and exact episode; never change other renders.
edit("drama_auto_produce.py",'        scn["source_scene"] = si','        if ep.get("id")=="ep07" and ep.get("story_revision") in ("rescue-crossover-v5-nicol7-ara-natural-dialogue","rescue-crossover-v6-nicol7-ward-door-clear"):\n            scn["ara_ward_revision"]=True\n            if si==2:\n                actors["nicol"]["x"]=200.; actors["iqbal"]["x"]=-130.\n                scn["beats"]=[("cam","wide"),("walk","nicol",810.,2.15,False),("walk","iqbal",480.,2.15,False),("wait",2.15)]+scn["beats"]\n            if si==4:\n                scn["beats"] += [("cam","wide"),("walk","iqbal",-850.,3.5,False),("walk","nicol",-520.,3.5,False),("walk","ara_hantu",-10.,3.5,False),("wait",3.5)]\n        scn["source_scene"] = si')
edit("drama_yt.py",'        if type(sc.get("source_scene")) is int:', '        if sc.get("ara_ward_revision"): S["ara_ward_revision"]=True\n        if type(sc.get("source_scene")) is int:')
edit("drama_yt.py",'def make_sfx(name):','''def make_sfx(name):
    if name=="quiet_single_knock":
        return make_sfx("quiet_knocks")[:round(SR*.23)]
    if name in ("ara_cry","ara_cry_distant"):
        # Original breathy voiced sob contour; different length/pitch per exhale,
        # quiet inhalations and room-tail, no speech or copied recordings.
        dur=2.65; audio=np.zeros(round(SR*dur),np.float32)
        rng=np.random.default_rng(427)
        for at,length,f0 in ((.08,.49,393),(.77,.63,459),(1.59,.68,410)):
            n=round(SR*length); tt=np.arange(n)/SR; q=tt/length
            hz=f0-94*q+31*np.sin(2*np.pi*5.8*tt)+12*np.sin(2*np.pi*10.7*tt)
            phase=2*np.pi*np.cumsum(hz)/SR
            voice=sum((.75 if h==1 else .32*np.exp(-((h*f0-1050)/750)**2)/h)*np.sin(h*phase) for h in range(1,7))
            env=np.sin(np.pi*q)**.72*(.70+.30*np.sin(2*np.pi*6.8*tt)**2)
            breath=rng.standard_normal(n)*.07
            sig=(voice+breath)*env*.23
            ix=round(at*SR);audio[ix:ix+n]+=sig.astype(np.float32)
            for delay,g in ((.058,.20),(.124,.12),(.211,.07)):
                k=ix+round(delay*SR);m=min(n,len(audio)-k)
                if m>0:audio[k:k+m]+=sig[:m]*g
        return (audio*(.43 if name.endswith("distant") else .90)).astype(np.float32)''')
# Floor-seated legs with a child-scale constrained ground anchor, independent of adult stool seating.
edit("drama_rig.py",'    if cid == "ara_hantu":\n        st = dict(st, hands=((6.,-20.),(-3.5,-19.)), prop="boneka_ara")','''    if cid == "ara_hantu":
        st = dict(st, hands=((6.,-20.),(-3.5,-19.)), prop="boneka_ara")
        if st.get("ara_floor") and st.get("pose")=="sit":
            st["sit_facing"]=-1
            st["lean"]=-7.
            st["bob"]=0.
            fy += 15.0*ppu*CAST[cid]["height"]''')
# Both hands adhere to same body; original torch remains in Iqbal's right hand.
edit("drama_yt.py",'        y = actor_y(S, cid, t)\n        if st.get("board"):', '''        y = actor_y(S, cid, t)
        if S.get("ara_ward_revision") and S.get("bg")=="rs_bangsal":
            if cid=="ara_hantu" and st.get("pose")=="sit":
                st["ara_floor"]=True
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
