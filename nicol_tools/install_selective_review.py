#!/usr/bin/env python3
"""Forward-port only the tested render() function into a disposable Nicol overlay."""
import argparse, ast, hashlib, json, re
from pathlib import Path

BASELINE_RENDER_SHA256='10f07c7b0dbfc6fca8adede221d01c8abbec0e046aa5b0d8169a43db69e3758c'
PIN='69c3de35b2d7cdec82041a10e61d756e109471f0'

def digest(data):
    return hashlib.sha256(data).hexdigest()
def render_text(src):
    funcs=[x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name=='render']
    if len(funcs)!=1:raise ValueError("expected exactly one render()")
    return ast.get_source_segment(src,funcs[0])
def require(ok,why):
    if not ok:raise ValueError(why)
def install(workspace, common_engine, *, renderer_sha256, cache_sha256):
    w=Path(workspace).resolve(); ce=Path(common_engine).resolve()
    require(w!=ce and w not in ce.parents and ce not in w.parents,
            "engine and disposable overlay must be separate")
    cfg=json.loads((w/'drama_auto/config.json').read_text())
    require(cfg.get('series')=='Kisah Nicol' and cfg.get('enabled') is False and cfg.get('upload_enabled') is False,
            "use disabled Nicol review workspace")
    require((w/'nicol_tools/overlay_engine.sh').is_file(),"missing local overlay source")
    target=w/'drama_yt.py'; cache=w/'drama_scene_cache.py'
    require(not target.is_symlink() and not cache.exists(), "expected initial renderer and no existing cache module")
    source=target.read_text()
    old=render_text(source)
    require(digest(old.encode())==BASELINE_RENDER_SHA256,
            "Nicol render() differs from exact pinned engine: stop and review, do not force port")
    candidate=(ce/'drama_yt.py').read_bytes()
    module=(ce/'drama_scene_cache.py').read_bytes()
    require(re.fullmatch(r'[a-f0-9]{64}',renderer_sha256) and digest(candidate)==renderer_sha256,
            "reviewed renderer hash mismatch")
    require(re.fullmatch(r'[a-f0-9]{64}',cache_sha256) and digest(module)==cache_sha256,
            "reviewed cache module hash mismatch")
    new=render_text(candidate.decode())
    # Verify that the complete audio setup and mux suffix remain precisely the same.
    anchor='    vid = CACHE / "video.mp4"'
    mux='    dur = (f1 - f0) / FPS'
    require(old.split(anchor)[0]==new.split(anchor)[0] and old.split(mux)[1]==new.split(mux)[1]
            and 'DRAMA_SCENE_CACHE_DIR' in new and 'render_visual' in new,
            "candidate changes more than visual rendering or lacks cache hook")
    merged=source.replace(old,new,1)
    require(merged.replace(new,old,1)==source,"unexpected edit outside render()")
    compile(merged,str(target),'exec'); compile(module,str(cache),'exec')
    cache.write_bytes(module)
    try:
        target.write_text(merged)
    except BaseException:
        cache.unlink()
        raise
    return dict(base_pin=PIN, installed_renderer_sha256=digest(merged.encode()),
                shared_renderer_sha256=renderer_sha256, cache_sha256=cache_sha256,
                changed_function='render', production_mutation=False)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','common-engine','renderer-sha256','cache-sha256'):
        ap.add_argument('--'+name,required=True)
    a=ap.parse_args()
    print(json.dumps(install(a.workspace,a.common_engine,renderer_sha256=a.renderer_sha256,cache_sha256=a.cache_sha256),indent=2))
if __name__=='__main__':main()
