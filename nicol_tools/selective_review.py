#!/usr/bin/env python3
"""Offline review entrypoint for the shared scene renderer. No production/dispatch."""
from __future__ import annotations
import argparse, json, math, os, re, subprocess, sys
from pathlib import Path

PIN = "69c3de35b2d7cdec82041a10e61d756e109471f0"
SERIES = "Kisah Nicol"


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def plan(workspace, cache_root, output_dir, episode, workers, environ=None):
    """Require an explicit scratch overlay and an output location outside it."""
    w, c, o = [Path(p).resolve() for p in (workspace, cache_root, output_dir)]
    _require(bool(re.fullmatch(r"ep[0-9]{2,3}", episode)), "bad episode id")
    _require(1 <= workers <= 32, "workers must be 1..32")
    _require(not any((_inside(c,w),_inside(w,c),_inside(o,w),_inside(w,o),
                      _inside(c,o),_inside(o,c))), "cache/output/workspace must not overlap")
    cfg=json.loads((w/'drama_auto/config.json').read_text(encoding='utf-8'))
    _require(cfg.get('series')==SERIES, "not a Nicol overlay")
    _require(cfg.get('enabled') is False and cfg.get('upload_enabled') is False,
             "use disabled, review-only overlay; never a live workspace")
    _require((w/'nicol_tools/overlay_engine.sh').is_file(), "missing Nicol overlay source")
    _require((w/'drama_scene_cache.py').is_file(), "shared selective renderer not installed; review branch needed")
    _require('DRAMA_SCENE_CACHE_DIR' in (w/'drama_yt.py').read_text(encoding='utf-8'), "renderer integration missing")
    script=w/'drama_auto/episodes'/f'{episode}.json'
    n=len(json.loads(script.read_text(encoding='utf-8'))['scenes'])
    _require(n>0, "invalid source scene count")
    module=w/'drama_auto_build'/f'auto_{episode}.py'
    _require(module.is_file() and _inside(module.resolve(),w), "compiled episode missing")
    _require(not o.exists(), "review output must be new")
    # Explicitly avoid production credentials and all inherited render policy
    # flags. The locked renderer reads previously approved WAV+sidecars.
    allow={'PATH','HOME','USER','LANG','LC_ALL','LC_CTYPE','TZ','TMPDIR','SYSTEMROOT',
           'WINDIR','LD_LIBRARY_PATH','FONTCONFIG_PATH','XDG_CACHE_HOME'}
    env={k:v for k,v in (os.environ if environ is None else environ).items() if k in allow}
    env.update(DRAMA_SCENE_CACHE_DIR=str(c/'nicol'), DRAMA_VOICE_LOCKED='1',
               DRAMA_AMBIENT_EPID=episode)
    argv=[sys.executable,'drama_yt.py','--episode',f'drama_auto_build.auto_{episode}',
          '--strict','--workers',str(workers),'--out',str(o/'body.mp4'),
          '--marks',str(o/'marks.json'),'--satpam',str(o/'satpam_geo.json')]
    return w,c/'nicol',o,n,argv,env


def media_check(output, n, execute=subprocess.run):
    """Validate assembled video and fresh source-scene/line marks; never confer acceptance."""
    p=Path(output)
    geo=json.loads((p/'satpam_geo.json').read_text())
    mark=json.loads((p/'marks.json').read_text())
    _require(geo.get('ok') is True and not geo.get('problems'), "strict geometry/SFX did not pass")
    rows=mark['scenes']
    _require(len(rows)==n and sorted(x['si'] for x in rows)==list(range(n)), "missing source-scene marks")
    last=0.0
    for row in rows:
        a,b=float(row['t0']),float(row['t1'])
        _require(math.isfinite(a) and math.isfinite(b) and last<=a+.002 and a<b,
                 "unordered or empty compiled marks")
        last=b
    for row in mark.get('lines',[]):
        a,b=float(row['t0']),float(row['t1'])
        _require(0<=a<b<=float(mark['total'])+.03, "invalid spoken-line marks")
    mp4=p/'body.mp4'
    result=execute(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp4)],
                   check=True,capture_output=True,text=True)
    info=json.loads(result.stdout)
    streams=info['streams']
    _require([x['codec_type'] for x in streams].count('video')==1 and
             [x['codec_type'] for x in streams].count('audio')==1, "body must have one video and one audio track")
    duration=float(info['format']['duration'])
    _require(math.isfinite(duration) and abs(duration-float(mark['total']))<=.30 and last<=duration+.20,
             "assembled duration does not match fresh timeline")
    execute(['ffmpeg','-v','error','-xerror','-i',str(mp4),'-map','0:v:0','-map','0:a:0','-f','null','-'],
            check=True,capture_output=True)
    return dict(status='candidate_only', fresh_geometry_pass=True, fresh_scene_marks=n,
                full_stream_decode=True, duration_s=duration,
                production_qa_required=True, publication_allowed=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','cache-root','output-dir','episode'):
        ap.add_argument('--'+name,required=True)
    ap.add_argument('--workers',type=int,default=4)
    a=ap.parse_args()
    w,c,o,n,argv,env=plan(a.workspace,a.cache_root,a.output_dir,a.episode,a.workers)
    c.mkdir(parents=True,exist_ok=True,mode=0o700)
    o.mkdir(parents=True,mode=0o700)
    subprocess.run(argv,cwd=w,env=env,check=True)
    receipt=media_check(o,n)
    (o/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__': main()
