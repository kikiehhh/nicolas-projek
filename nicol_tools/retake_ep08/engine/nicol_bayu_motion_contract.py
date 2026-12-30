"""Exact motion functions extracted verbatim from Bayu23 approved engine commit 0352e3a; no audio, no publishing."""

import math, os
import drama_rig as R
PPU=6.4
FPS=24
# Corridor-only adapter deliberately has no cabins.
_CABIN_SETS=set()

def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)

def ease_io_cubic(u):
    u = max(0.0, min(1.0, u))
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2

def ease_io_back(u, c=1.25):
    """Anticipation (small wind-up) + overshoot/settle (follow-through)."""
    u = max(0.0, min(1.0, u))
    c2 = c * 1.525
    if u < 0.5:
        return ((2 * u) ** 2 * ((c2 + 1) * 2 * u - c2)) / 2
    return ((2 * u - 2) ** 2 * ((c2 + 1) * (u * 2 - 2) + c2) + 2) / 2

def ease_out_back(u, c=1.6):
    u = max(0.0, min(1.0, u))
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2

def noise1(t, seed=0.0):
    """Cheap smooth noise in [-1, 1] (sum of incommensurate sines)."""
    return (math.sin(t * 1.31 + seed) * 0.5 + math.sin(t * 2.17 + seed * 1.7) * 0.3
            + math.sin(t * 3.73 + seed * 2.3) * 0.2)

class Track:
    """Keyframes: value holds until the next key."""

    def __init__(self, v0):
        self.keys = [(-1e9, v0)]

    def set(self, t, v):
        self.keys.append((t, v))
        self.keys.sort(key=lambda kv: kv[0])

    def index(self, t):
        j = 0
        for i, (tk, _) in enumerate(self.keys):
            if tk <= t:
                j = i
            else:
                break
        return j

    def at(self, t):
        return self.keys[self.index(t)][1]

    def last_change(self, t):
        j = self.index(t)
        return self.keys[j][0], (self.keys[j - 1][1] if j > 0 else self.keys[0][1]), self.keys[j][1]

def walk_profile(u, dur):
    """Normalised distance along a walk with eased start/stop (trapezoid speed)."""
    a = min(0.38, 0.32 / max(dur, 0.1))
    u = max(0.0, min(1.0, u))
    vmax = 1 / (1 - a)
    if u < a:
        return vmax * u * u / (2 * a)
    if u < 1 - a:
        return vmax * (u - a / 2)
    return 1 - vmax * (1 - u) ** 2 / (2 * a)

RUN_STRIDE_SCALE = 1.35

STRIDE = 40.0

EPMETA = {}

def actor_x(S, cid, t):
    A = S["actors"][cid]
    x = A["x0"]
    for (t0, t1, x0, x1) in S["walks"][cid]:
        if t >= t1:
            x = x1
        elif t >= t0:
            u = (t - t0) / (t1 - t0)
            return x0 + (x1 - x0) * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))
    return x

def walking(S, cid, t):
    for (t0, t1, x0, x1) in S["walks"][cid]:
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            d = abs(x1 - x0) * (u if (cid, t0) in S.get("runs", {}) else walk_profile(u, t1 - t0))
            if S.get("side_hall"):
                # Steps reflect actual distance over the scrolling floor, not just screen motion.
                d=abs(actor_x(S,cid,t)-x0+side_hall_offset(S,t)-side_hall_offset(S,t0))
            elif ((S.get("horror_v8_visuals") and (S.get("world") or {}).get("location")=="west_chase")
                  or S.get("hospital_follow_group") is True):
                import drama_master_world as MW
                w=S["world"]
                d=abs(actor_x(S,cid,t)-x0+MW.camera_offset(w,S,t,actor_x)-MW.camera_offset(w,S,t0,actor_x))
            return True, d, (1 if x1 > x0 else -1), t - t0, t1 - t
    return False, 0.0, 0, 0.0, 0.0

def since_walk_end(S, cid, t):
    best = None
    for (t0, t1, x0, x1) in S["walks"][cid]:
        if t >= t1:
            best = t - t1
    return best

FAST = {"shock", "fist_up", "point_r", "point_l"}

HEAD_G = {"think_r", "facepalm_r", "sip", "scratch_r", "eat_pop"}

SHOULDER = {0: (12.0, -64.5), 1: (-12.0, -64.5)}

def _arc_lerp(p0, p1, u_ang, u_rad, side):
    sx, sy = SHOULDER[side]
    a0, r0 = math.atan2(p0[1] - sy, p0[0] - sx), math.hypot(p0[0] - sx, p0[1] - sy)
    a1, r1 = math.atan2(p1[1] - sy, p1[0] - sx), math.hypot(p1[0] - sx, p1[1] - sy)
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    if abs(da) > math.radians(120):
        # a big swing (e.g. hand from the hip up to the head): go round the OUTER side of the
        # shoulder instead of sweeping the arm across the face/chest
        alt = da - math.copysign(2 * math.pi, da)
        out_dir = 1.0 if side == 0 else -1.0
        if out_dir * math.cos(a0 + alt / 2) > out_dir * math.cos(a0 + da / 2):
            da = alt
    a = a0 + da * u_ang
    r = r0 + (r1 - r0) * u_rad
    return sx + r * math.cos(a), sy + r * math.sin(a)

def gesture_pose(track, t, j=None):
    """Hands for the gesture track at time t, tweened along arcs from wherever the
    hands actually were when the change happened (no snaps on quick changes)."""
    if j is None:
        j = track.index(t)
    tk, name = track.keys[j]
    target = R.GESTURES.get(name, R.GESTURES["idle"])
    if j == 0:
        return target, name
    start, _ = gesture_pose(track, tk - 1e-4, j - 1)
    prev_name = track.keys[j - 1][1]
    to_head = name in HEAD_G or prev_name in HEAD_G
    dur = 0.3 if name in FAST else (0.5 if to_head else 0.46)
    u = (t - tk) / dur
    if u >= 1:
        return target, name
    # no overshoot when the hand travels to/from the face (it would poke into the head)
    if to_head and "scratch_r" not in (name, prev_name):
        # hand to/from the face (chin, mouth, eyes): travel in front of the chest on a soft
        # curve that dips slightly outward/below, so the elbow stays low the whole way and the
        # forearm never sweeps across the face; eased in/out without overshoot
        e = ease_io_cubic(u)
        out = []
        for i in range(2):
            (x0, y0), (x1, y1) = start[i], target[i]
            sg = 1.0 if i == 0 else -1.0
            cx, cy = (x0 + x1) / 2 + sg * 4.0, (y0 + y1) / 2 + 3.0
            out.append(((1 - e) ** 2 * x0 + 2 * (1 - e) * e * cx + e * e * x1,
                        (1 - e) ** 2 * y0 + 2 * (1 - e) * e * cy + e * e * y1))
        return tuple(out), name
    ua, ur = (ease_io_cubic(u) if to_head else ease_io_back(u, 1.15)), ease_io_cubic(u)
    out = tuple(_arc_lerp(start[i], target[i], ua, ur, i) for i in range(2))
    return out, name

def corridor_depth(S, cid, t):
    """Progress into the same flat-painted hallway; no depth change in other scenes."""
    if not (S.get("rail_camera") or {}).get("walk_into_depth"):
        return 0.0
    for t0, t1, x0, x1 in S["walks"].get(cid, []):
        if t >= t0:
            return walk_profile(min(1.0, (t - t0) / (t1 - t0)), t1 - t0)
    return 0.0

def actor_scale(S, cid, t):
    a = S["actors"][cid]
    base = 1.0 if a.get("view") else float(a.get("scale") or 1.0)
    return base * (1.0 - 0.24 * corridor_depth(S, cid, t))

def actor_y(S, cid, t):
    """Foot y; on the komplek stairs this plants on a tread (with a hop when stepping), never a slope-slide."""
    y0 = S["actors"][cid]["y"]
    if (S.get("rail_camera") or {}).get("walk_into_depth"):
        # Keep the depth walk on the painted floor (rs_lorong starts at y=820).
        depth = {"bayu": 104.0, "iqbal": 101.0, "nicol": 105.0, "suzuki": 106.0}[cid]
        return y0 - depth * corridor_depth(S, cid, t)
    try:
        import drama_sets_komplek as SK
        if S.get("bg") not in SK.STAIRS:
            return y0
        x = actor_x(S, cid, t)
        isw, _, _, _, _ = walking(S, cid, t)
        return SK.foot_y(S["bg"], x, y0, walking=isw)
    except Exception:
        return y0

def speaking_level(S, cid, t):
    for (t0, t1, c, env) in S["speaking"]:
        if c == cid and t0 <= t < t1:
            x = (t - t0) * FPS
            i = int(x)
            f = x - i
            a = float(env[min(i, len(env) - 1)])
            b = float(env[min(i + 1, len(env) - 1)])
            return a + (b - a) * f, True
    return 0.0, False

def talk_activity(S, cid, t, win=0.3):
    """0..1, eased ramp in/out of speaking (for blending talk gestures)."""
    best = 0.0
    for (t0, t1, c, env) in S["speaking"]:
        if c != cid:
            continue
        if t0 - win <= t <= t1 + win:
            a = ease((t - (t0 - win * 0.5)) / win) * ease(((t1 + win * 0.8) - t) / win)
            best = max(best, a)
    return best

def current_speaker(S, t):
    best = None
    for (t0, t1, c, env) in S["speaking"]:
        if t0 - 0.1 <= t <= t1 + 0.5 and c in S["actors"]:
            best = c
    return best

MOUTH_T = (0.08, 0.2, 0.36, 0.54, 0.76)

def mouth_level(v):
    return sum(1 for th in MOUTH_T if v >= th)

def _nod(dt, length=0.42):
    if dt < 0 or dt > length:
        return 0.0
    u = dt / length
    return math.sin(math.pi * u) * (1 - 0.35 * u)

def gaze_raw(S, cid, t):
    A = S["actors"][cid]
    x = actor_x(S, cid, t)
    look = A["look"].at(t)
    isw, _, dirn, _, _ = walking(S, cid, t)
    if isw:
        return float(dirn), float(dirn) * 0.7
    target = None
    if look == "box" and "box" in S["props"]:
        target = S["props"]["box"]["x"]
    elif look == "auto":
        spk = current_speaker(S, t)
        if spk and spk != cid:
            target = actor_x(S, spk, t)
        else:
            others = [actor_x(S, o, t) for o in S["actors"] if o != cid and -150 < actor_x(S, o, t) < 2070]
            if others:
                target = min(others, key=lambda ox: abs(ox - x))
    if isinstance(look, (int, float)):
        lk = float(look)
    elif target is not None:
        lk = max(-1.0, min(1.0, (target - x) / 260.0))
    else:
        lk = 0.0
    turn = A["turn"].at(t)
    tn = 0.45 * lk if turn == "auto" else float(turn)
    return lk, tn

def gaze(S, cid, t):
    """Eyes lead (short smoothing), head follows (longer smoothing)."""
    def avg(win, n, idx):
        tot = wsum = 0.0
        for i in range(n):
            u = i / (n - 1)
            w = 1 - abs(u - 0.5) * 1.6
            tot += gaze_raw(S, cid, t - win * u)[idx] * w
            wsum += w
        return tot / wsum
    return avg(0.14, 4, 0), avg(0.42, 7, 1), avg(0.7, 7, 1)

def blink_level(S, cid, t):
    for bt in S["blinks"].get(cid, []):
        dt = t - bt
        if 0 <= dt < 0.16:
            return 1 if dt < 0.04 or dt >= 0.11 else 2
    # blink on big head turns
    a = gaze_raw(S, cid, t - 0.04)[1]
    b = gaze_raw(S, cid, t - 0.12)[1]
    if abs(a - b) > 0.35:
        return 1
    return 0

def actor_state(S, cid, t):
    A = S["actors"][cid]
    ch = R.CAST[cid]
    seed = (sum(map(ord, cid)) % 17) * 0.7
    st = {}
    if cid=="udin" and A.get("missing_left_shoe") is True:
        st["missing_left_shoe"] = True
    pose = A["pose"].at(t)
    isw, dist, dirn, w_in, w_left = walking(S, cid, t)
    hands, gname = gesture_pose(A["gesture"], t)
    st["hand_kind"] = R.HAND_KIND.get(gname, ("fist", "fist"))
    st["expr"] = A["expr"].at(t)
    if st["expr"] in ("normal", "talk", "happy", "smug") and any(k[0] == cid and k[1] <= t < t1 for k, t1 in (S.get("runs") or {}).items()):
        st["expr"] = "strain"   # t861u safety net: nobody smiles while running
    st["prop"] = A["prop"].at(t)
    st["box"] = A["box"].at(t)
    v, talking = speaking_level(S, cid, t)
    st["mouth"] = mouth_level(v) if talking else 0
    st["blink"] = 0 if st["expr"] == "happy" else blink_level(S, cid, t)
    if not talking and any(f["kind"] == "zzz" and ((f.get("p") or {}).get("who") or f.get("target")) == cid
                           and f["t0"] <= t < f["t1"] for f in S["fx"]):
        st["expr"], st["blink"], st["mouth"] = "normal", 2, 0   # asleep: eyes shut while the Z's float

    # --- idle life: breathing, weight shift, head drift
    br = math.sin(2 * math.pi * (t / 3.4) + seed)
    # Keep the resting pose still. Keep scripted gestures and deliberate nods.
    st["bob"] = st["sway"] = st["lean"] = 0.0
    tilt = head_dy = 0.0
    act = talk_activity(S, cid, t)
    nod = 0.0
    for i, tp in enumerate(S["peaks"].get(cid, [])):
        n = _nod(t - tp)
        if n:
            nod = max(nod, n)
            tilt += (2.2 if i % 2 else -2.2) * n
    # listeners nod a little on the speaker's stresses
    spk = current_speaker(S, t)
    if spk and spk != cid and not isw:
        for i, tp in enumerate(S["peaks"].get(spk, [])):
            if i % 3 == 1:
                nod = max(nod, 0.45 * _nod(t - tp - 0.12, 0.5))
    head_dy += 1.25 * nod
    st["bob"] += 0.3 * nod

    # --- auto talk gesture (open-palm beats) when the character has no gesture
    talk_pose = R.GESTURES["talk_r"] if (sum(map(ord, cid)) % 2 == 0) else R.GESTURES["talk_l"]
    if gname == "idle" and act > 0 and not isw:
        u = ease(act)
        hands = tuple((hands[i][0] + (talk_pose[i][0] - hands[i][0]) * u,
                       hands[i][1] + (talk_pose[i][1] - hands[i][1]) * u) for i in range(2))
        if u > 0.5:
            st["hand_kind"] = ("open", "fist") if talk_pose is R.GESTURES["talk_r"] else ("fist", "open")
    beat_ok = gname in ("idle", "explain", "cup_explain", "both_out", "akimbo", "shrug", "cup_shrug", "think_r")
    if beat_ok:
        hb = 0.0
        for tp in S["peaks"].get(cid, []):
            hb = max(hb, _nod(t - tp + 0.06, 0.36))  # hands lead the stress slightly
        amp = 3.2 if gname in ("idle", "explain", "cup_explain", "both_out") else 1.4
        (rx, ry), (lx, ly) = hands
        hands = ((rx + 0.6 * hb, ry - amp * hb), (lx - 0.3 * hb, ly - amp * 0.45 * hb))
    # No procedural hand drift in ordinary shots. Keep the authored gesture and walking swing.
    if gname in ("hold_box", "box_offer") and not isw:
        hb = max((_nod(t - tp + 0.06, 0.4) for tp in S["peaks"].get(cid, [])), default=0.0)
        hands = tuple((hx, hy - 1.6 * hb) for hx, hy in hands)
    if gname in ("wave_r", "phone_wave"):
        w = 4.0 * math.sin(2 * math.pi * 2.2 * t)
        (rx, ry), (lx, ly) = hands
        hands = ((rx + w, ry), (lx, ly)) if gname == "wave_r" else ((rx, ry), (lx - w, ly - abs(w) * 0.3))
    st["hands"] = hands
    if A.get("view") == "back":
        st["rear_rest_arms"] = (gname == "idle" and act <= 0
                                and all(math.dist(hand, idle) <= 1.5 for hand, idle in zip(hands, R.GESTURES["idle"])))
    # elbow side: low-pass the IK preference over a 0.3 s window of the gesture track so
    # elbows glide smoothly instead of flipping when a tween crosses the decision boundary
    ews = []
    for side in (0, 1):
        sxs, sys_ = SHOULDER[side]
        acc = 0.0
        smp = (-0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15)   # centred window: no lag behind the hand
        for dt in smp:
            hp, _ = gesture_pose(A["gesture"], max(S["t0"], t - dt))
            acc += R.elbow_pref(sxs, sys_, hp[side][0], hp[side][1], 15.5, 14.5, 1 if side == 0 else -1)
        ews.append(acc / len(smp))
    st["elbow_w"] = tuple(ews)
    # layering: during a hand-to-face gesture (and its whole tween in/out) the right arm is
    # drawn in front of the head/hijab; the switch happens while the hand is still at its
    # rest pose, so the hand never floats over the face with the arm hidden behind the head
    gtr = A["gesture"]
    jg = gtr.index(t)
    tkg, gcur = gtr.keys[jg]
    gprev = gtr.keys[jg - 1][1] if jg > 0 else gcur
    fr = gcur in HEAD_G or (gprev in HEAD_G and t - tkg < 0.5)
    st["arm_front"] = (fr, False)
    FREE = {"idle": (True, True), "talk_r": (False, True), "talk_l": (True, False), "phone_low": (False, True),
            "cup_low": (False, True), "akimbo": (False, False), "hold_box": (False, False), "box_offer": (False, False)}
    st["arm_free"] = FREE.get(gname, (False, True))

    # --- expression "takes": shock pops up with anticipation, angry leans in
    te, prev_e, cur_e = A["expr"].last_change(t)
    dt = t - te
    hs = 1.0
    if cur_e != prev_e and 0 <= dt < 0.5:
        if cur_e == "shock":
            if dt < 0.07:
                st["bob"] += 1.2 * math.sin(math.pi * dt / 0.07)      # anticipation dip
            else:
                u = (dt - 0.07) / 0.43
                st["bob"] -= 3.0 * math.sin(math.pi * u) * (1 - 0.3 * u)  # hop
                hs = 1 + 0.07 * math.sin(math.pi * min(1, u * 1.4))
                head_dy -= 1.0 * math.sin(math.pi * u)
        elif cur_e == "angry":
            u = dt / 0.5
            st["lean"] += 3.0 * math.sin(math.pi * u) * (1 if gaze_raw(S, cid, t)[0] < 0 else -1)
            hs = 1 + 0.04 * math.sin(math.pi * u)
        elif cur_e in ("happy", "smug"):
            u = dt / 0.5
            head_dy -= 0.8 * math.sin(math.pi * u)
        elif cur_e in ("sad", "worried"):
            u = min(1, dt / 0.5)
            head_dy += 1.0 * ease(u)
    elif cur_e in ("sad", "worried"):
        head_dy += 1.0
    st["head_scale"] = hs

    # --- gaze: eyes lead, head follows; ponytail follows through
    lk, tn, tn_slow = gaze(S, cid, t)
    st["look"], st["turn"] = lk, tn
    st["tail"] = 10.0 * (tn_slow - tn) + 1.5 * math.sin(2 * math.pi * t / 6.3 + seed)
    tilt += 2.5 * (tn - tn_slow)  # head dips into the turn

    x = actor_x(S, cid, t)
    if isw:
        st["pose"] = "walk"
        running = any(actor == cid and start <= t < end for (actor, start), end in S.get("runs", {}).items())
        st["running"] = running
        st["dirn"] = dirn
        st["phase"] = dist / (STRIDE * PPU * ch["height"] * (1.0 if A.get("view") else float(A.get("scale") or 1.0)))
        if running:
            st["phase"] /= RUN_STRIDE_SCALE
            # V9 review: these three camera-tracked sprints need a clearly
            # readable alternating knee/ankle silhouette, not a stilted leg lift.
            # Leave the physical world path, midpoint camera, and all props intact.
            if (S.get("horror_v8_visuals") and S.get("source_scene") in (21, 25, 34)
                    and (EPMETA.get("epid") or os.environ.get("DRAMA_AMBIENT_EPID")) == "ep25"
                    and ch.get("lower") == "pants"):
                st["articulated_run"] = True
                st["phase"] = max(st["phase"], w_in * 1.55)
                if S.get("source_scene") == 25:
                    st["access_sprint"] = True
                    st["phase"] = w_in * 1.35 + (.24 if cid == "suzuki" else .0)
        elif (S.get("rail_camera") or {}).get("walk_into_depth"):
            # Real footfalls follow the forward/depth component, not just the short lateral path.
            st["phase"] = (5.0 * corridor_depth(S, cid, t) +
                           {"bayu": 0.00, "iqbal": .18, "nicol": .36, "suzuki": .09}[cid])
            st["depth_walk_strength"] = ease(min(w_in, w_left) / .30)
        st["sway"] = 0.0
        st["tail"] += -dirn * 6.0
        # ease the walk energy in/out
        en = ease(min(w_in, w_left) / 0.25)
        # Classic corridor pose is visual-only: never alter gestures, props, running or rear views.
        if (S.get("rail_camera") and not S["rail_camera"].get("walk_into_depth") and S.get("bg") == "rs_lorong" and not running
                and gname == "idle" and not A.get("view") and not st.get("prop") and not st.get("box")):
            st["classic_walk_screen_right"] = en
        st["bob"] *= 1.0
        tilt += -dirn * 1.5 * en
    else:
        st["pose"] = pose
        if A.get("sit_facing"):
            st["sit_facing"] = A["sit_facing"]
            if pose == "sit" and gname == "idle" and act <= 0.15:
                face = 1 if A["sit_facing"] >= 0 else -1
                hands = ((face * 14.5, -32.0), (face * 7.5, -31.2))
                st["hands"] = hands
        if A.get("view"):
            st["view"] = A["view"]
            st["scale"] = A.get("scale", 1.0)
            # default: face the road (back of the head). Turn toward whoever is speaking.
            spk = current_speaker(S, t)
            if spk == cid:
                # t758u: the speaker turns his real face toward the others (same face as the standing rig)
                others = [actor_x(S, o, t) for o in S["actors"] if o != cid]
                dirn_ = 1.0 if (not others or sum(others) / len(others) > actor_x(S, cid, t)) else -1.0
                st["turn"] = dirn_ * (0.5 + 0.1 * math.sin(2 * math.pi * t / 1.3 + seed))
            elif not (spk and spk != cid):
                st["look"] = 0.15 * math.sin(2 * math.pi * t / 5.5 + seed)
                st["turn"] = 0.12 * math.sin(2 * math.pi * t / 6.0 + seed + 0.4)
            else:
                st["turn"] = max(-0.75, min(0.75, st["turn"]))
            if any(f["kind"] == "shake" and f["t0"] <= t < f["t1"] for f in S.get("fx", [])) and pose != "drive":
                st["grab"] = True
        if S.get("bg") == "angkot_dalam":   # the angkot is moving: road bumps shake everybody a little
            st["bob"] += 0.55 * abs(math.sin(2 * math.pi * 1.7 * t + 0.4)) + 0.35 * noise1(t * 3.1, 11)
        if pose == "drive":   # BT-40: really driving - wheel turns, body leans into the turns, head bops
            steer = 24.0 * math.sin(2 * math.pi * t / 2.7 + seed) + 12.0 * noise1(t * 0.9, seed + 2)
            st["steer"] = steer
            st["lean"] += -0.09 * steer
            tilt += -0.06 * steer + 2.0 * math.sin(2 * math.pi * 2.1 * t)
            st["drive_free_r"] = gname not in ("idle", "talk_r", "talk_l")
        ds = FXX.drift_state(S, t)
        if ds["env"] > 0.02:
            st["lean"] = st.get("lean", 0.0) + ds["lean"]
            tilt += 0.35 * ds["lean"]
            st["steer"] = st.get("steer", 0.0) + 40.0 * ds["curve"]
        ew = since_walk_end(S, cid, t)
        if ew is not None and ew < 0.4:
            st["bob"] += 1.3 * math.sin(math.pi * ew / 0.4) * (1 - ew / 0.4)  # settle weight
    if S.get("flashlight_only") and cid in ("bayu", "iqbal") and not isw:
        # Short uneven breaths and a held recoil, not a full-body shake or smile.
        elapsed = max(0.0, t - S["t0"])
        breath = math.sin(math.tau * 1.65 * elapsed + seed) + .24 * math.sin(math.tau * 2.8 * elapsed)
        st["bob"] += .54 * breath
        st["lean"] += -.75 if cid == "bayu" else .55
        tilt += .85 * breath
        if st["expr"] not in ("scared", "shock"):
            st["expr"] = "scared"
    st["tilt"] = tilt
    st["head_dy"] = head_dy
    _actk = A["act"].at(t) if "act" in A else None
    if _actk and not isw:   # BT-49: the script says this character is DOING something -> real activity motion
        import drama_acts as _ACT
        _t0a = A["act"].last_change(t)[0]
        _ax, _ay = actor_x(S, cid, t), actor_y(S, cid, t)
        try:
            import drama_zones as _Z
            _side = int(A.get("act_side") or _Z.face_water(S.get("bg"), _ax, _ay))
        except Exception:
            _side = int(A.get("act_side") or (1 if _ax < 1200 else -1))
        _ACT.apply(st, _actk, max(0.0, t - max(_t0a, S["t0"])), t, seed, cid,
                   side=_side, talking=bool(talking), bg=S.get("bg"))
        if st.get("rod") and "land" not in st["rod"]:
            try:
                import drama_zones as _Z
                _sc = 1.0 if A.get("view") else float(A.get("scale") or 1.0)
                st["rod"]["land"] = _Z.landing_local(S.get("bg"), _ax, _ay, _side, _sc)
            except Exception:
                pass
        if st.get("pose") == "drive" and pose != "drive":
            st["pose"] = pose
    if S.get("bg") in _CABIN_SETS:
        import drama_cabins as _CB
        st["bob"] = st.get("bob", 0.0) + _CB.bump(t)
    st["board"] = 0.0
    st["board_door"] = None
    st["board_bg"] = S.get("bg")
    for f in S.get("fx") or []:
        if f["kind"] == "angkot_door" and f["t0"] <= t < f["t1"]:
            riders = f.get("p", {}).get("riders") or ([f["target"]] if f.get("target") else [])
            if cid not in riders:
                continue
            u = (t - f["t0"]) / max(0.01, f["t1"] - f["t0"])
            door = f.get("p", {}).get("door") or "geser"
            if door == "both":
                # this rider's own door (supir if they walked to pintu_supir, else geser)
                door = "supir" if actor_x(S, cid, t) > 1400 else "geser"
            st["board_door"] = door
            if u < 0.29:
                st["board"] = 0.0
            elif u < 0.61:
                st["board"] = (u - 0.29) / 0.32
            else:
                st["board"] = 1.0
    # A visible apparition can make frightened hands shake, not fear or dialogue alone.
    if not isw and st["pose"] != "drive" and st.get("expr") in ("scared", "shock") and st["board"] == 0:
        ghost_visible = any(f.get("kind") in ("ghost", "ghost_glitch") and f["t0"] <= t < f["t1"]
                            for f in S.get("fx", ()))
        if ghost_visible:
            dx = .55 * math.sin(math.tau * 6.0 * t + seed)
            dy = .35 * math.sin(math.tau * 7.0 * t + seed)
            st["hands"] = tuple((hx + dx, hy + dy) for hx, hy in st["hands"])
    if cid=="suzuki" and (S.get("side_hall") or {}).get("tired_search") and not isw:
        first_line=next((b for a,b,c,_ in S.get("speaking",[]) if c=="suzuki"),S["t0"]+1.5)
        if t<first_line+.20:
            # Explicit tired posture after the long chase: hunched, controlled
            # breathing, hands on thighs, not another idle/teleported character.
            breath=math.sin((t-S["t0"])*math.tau*1.8)
            st.update(lean=10.+1.5*breath,tilt=7.+1.2*breath,head_dy=3.+.5*breath,
                      bob=1.35*breath,hands=((12.,-36.),(-12.,-36.)),
                      arm_free=(False,False),arm_front=(True,True),hand_kind=("open","open"))
            if not talking:st.update(expr="strain",mouth=2)
        else:
            st["look"]=.65*math.sin((t-first_line)*2.1)
            st["turn"]=.45*math.sin((t-first_line)*1.6)
    from drama_rescue_sequence import actor_pose as rescue_actor_pose
    rescue_actor_pose(S,cid,t,st)
    from drama_rescue_sequence import opening_hand
    opening_hand(S,cid,t,st,x,actor_y(S,cid,t),PPU*R.CAST[cid]["height"]*actor_scale(S,cid,t))
    return st, x

EPMETA={"epid":"ep25"}

# Adapter uses existing Bayu actor_state directly. No custom run cycle.
def reference_pose(cid,direction,elapsed,distance,duration=5.,reference_scene=25):
    assert direction in (-1,1) and elapsed>=0 and duration>0
    # Actor state uses exact run length/pace; the two reference roles preserve
    # the approved phase offset rather than syncing everyone's feet.
    role={"nicol":"bayu","iqbal":"suzuki"}.get(cid,cid)
    duration=max(duration,elapsed+.04)
    speed=max(.001,distance/max(elapsed,.04))
    x1=direction*speed*duration
    A={"pose":Track("stand"),"gesture":Track("idle"),"expr":Track("scared"),"prop":Track(None),
       "box":Track(None),"look":Track(float(direction)),"turn":Track(float(direction)*.70),"x0":0.,"y":934.}
    S={"t0":0.,"actors":{role:A},"walks":{role:[(0.,duration,0.,x1)]},"runs":{(role,0.):duration},
       "speaking":[],"peaks":{},"blinks":{},"fx":[],"props":{},"bg":"rs_lorong",
       "horror_v8_visuals":True,"source_scene":reference_scene,"world":{"location":"east"}}
    st,_=actor_state(S,role,elapsed)
    assert st["running"] and st["dirn"]==direction
    return st

