"""Apply narrow Short scheduling/recut policy to a checked-out engine."""
from pathlib import Path
def apply(path):
    p=Path(path);s=p.read_text()
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1:raise SystemExit("Unexpected Short policy source: "+a[:70])
        s=s.replace(a,b,1)
    marker='def publish_short(cfg, pub, want, ev, today, w) -> int:'
    helper='''def _prepare_short_from_today(cfg,pub,w,today,want,assets):
    """Create a Short only AFTER the full has a verified current public ledger row.
    Zero TTS, no older source, no wrong-version replacement. If evidence is missing hold.
    """
    from drama_auto_produce import make_episode_short
    rows=[v for v in pub.get("videos",[]) if re.fullmatch(r"ep[0-9]+",str(v.get("episode_id","")))
          and str(v.get("published_wita","")).startswith(today) and v.get("video_id") and v.get("url")]
    if len(rows)!=1:return None
    source=rows[0]["episode_id"];sid="short_"+source
    if want.startswith("short_") and want!=sid:return None
    if any(v.get("episode_id")==sid for v in pub.get("videos",[])):return None
    if has_publish_hold(A/"meta",source) or bayu_followup_release_hold(cfg,pub,sid):return None
    full=w/f"{source}.mp4";marks=w/f"{source}_marks.json";script=A/"episodes"/f"{source}.json"
    if full.name not in assets or marks.name not in assets or not script.is_file():return None
    parent=Score.read_meta(A/"meta"/f"{source}.json")
    if not production_meta_current(parent):return None
    gh("release","download",QUEUE_TAG,"-p",full.name,"-p",marks.name,"-D",str(w),"--clobber")
    if not production_meta_current(parent,full):return None
    proof={k:parent[k] for k in ("voice_identity_policy","voice_contract_sha256","voice_takes_sha256","voice_identity_lines") if k in parent}
    sp=make_episode_short(source,source,json.loads(script.read_text()),EN.public_eps_number(source,cfg=cfg,pub=pub),
                          cfg,full,marks,True,proof)
    if not sp:return None
    gh("release","upload",QUEUE_TAG,str(sp),"--clobber")
    return sid


'''
    edit(marker,helper+marker)
    edit('    if _slot_gated(ev) and not explicit:\n        now = datetime.now(WITA)', '    if _slot_gated(ev):\n        now = datetime.now(WITA)')
    edit('    if _slot_gated(ev) and not (want == "short" or want.startswith("short_")):\n        pub_day', '    if cfg.get("short_same_day") or (_slot_gated(ev) and not (want == "short" or want.startswith("short_"))):\n        pub_day')
    anchor='    if not cands:\n        print("No Short ready (or its source episode is not published yet).")\n        return 0'
    edit(anchor,'''    if not cands:
        sid=_prepare_short_from_today(cfg,pub,w,today,want,assets)
        if sid:cands=[sid]
        else:
            print("No Short from today's verified full with a complete climax; holding.")
            return 0''')
    edit("if ((meta.get('window') or {}).get('layout') != 'safe-rows-v1'", "if ((meta.get('window') or {}).get('selection') != 'complete-climax-reaction-v2'\n            or (meta.get('window') or {}).get('layout') != 'safe-rows-v1'")
    # there are two fixed-duration assertions within the Short path only.
    old='56.9 <= media_seconds(short_video) <= 63.2'
    if s.count(old)!=2:raise SystemExit("Expected exactly two Short duration checks")
    s=s.replace(old,'7.9 <= media_seconds(short_video) <= 59.2')
    s=s.replace('hasil potongan belum mendekati satu menit','potongan klimaks tidak sesuai durasi aman')
    compile(s,str(p),"exec");p.write_text(s)
if __name__=="__main__":
    import sys
    apply(sys.argv[1])
