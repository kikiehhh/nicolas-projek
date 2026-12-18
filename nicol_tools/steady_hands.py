import re
from pathlib import Path

def apply(root=Path(".")):
    rig=root/"drama_yt.py"
    code=rig.read_text(encoding="utf-8")
    first="    # hands never freeze:"
    last='    if gname in ("wave_r", "phone_wave"):'
    assert code.count(first)==1 and code.count(last)==1, "Check current pinned hand implementation"
    s=code.index(first); e=code.index(last,s)
    code=code[:s]+'''    # No procedural hand drift in ordinary shots. Keep the authored gesture and walking swing.
    if gname in ("hold_box", "box_offer") and not isw:
        hb = max((_nod(t - tp + 0.06, 0.4) for tp in S["peaks"].get(cid, [])), default=0.0)
        hands = tuple((hx, hy - 1.6 * hb) for hx, hy in hands)
'''+code[e:]
    anchor="    return st, x\n"
    assert code.count(anchor)==1
    cue='''    # A visible apparition can make frightened hands shake, not fear or dialogue alone.
    if not isw and st["pose"] != "drive" and st.get("expr") in ("scared", "shock") and st["board"] == 0:
        ghost_visible = any(f.get("kind") in ("ghost", "ghost_glitch") and f["t0"] <= t < f["t1"]
                            for f in S.get("fx", ()))
        if ghost_visible:
            dx = .55 * math.sin(math.tau * 6.0 * t + seed)
            dy = .35 * math.sin(math.tau * 7.0 * t + seed)
            st["hands"] = tuple((hx + dx, hy + dy) for hx, hy in st["hands"])
'''
    code=code.replace(anchor,cue+anchor,1)
    compile(code,str(rig),"exec")
    rig.write_text(code,encoding="utf-8")

    act=root/"drama_acts.py"
    body=act.read_text(encoding="utf-8")
    old='        r = (7.0 + n(3.1, 1), -50.0 + 0.6 * math.sin(2 * math.pi * 5.0 * t))\n        l = (-3.5 + n(2.7, 2), -49.0 + 0.6 * math.sin(2 * math.pi * 4.3 * t + 1))'
    assert body.count(old)==1, "Check pinned phone hold animation"
    body=body.replace(old,'        # A held phone is still; explicit gestures can move it.\n        r, l = (7.0, -50.0), (-3.5, -49.0)',1)
    compile(body,str(act),"exec")
    act.write_text(body,encoding="utf-8")

    # Authored plain waves need an open hand, not Bayu's default recording phone.
    # Explicit phone_wave still uses its existing phone prop.
    producer = root / "drama_auto_produce.py"
    src = producer.read_text(encoding="utf-8")
    fn = "def _prop_for(cid, gesture):\n"
    assert src.count(fn) == 1, "Check pinned producer prop resolver"
    src = src.replace(fn, fn + '    if gesture == "wave_r":\n        return None\n', 1)
    compile(src, str(producer), "exec")
    producer.write_text(src, encoding="utf-8")

if __name__=="__main__":
    apply()
