import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'nicol_tools'))
from selective_review import media_check, plan

class NicolReview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.w=self.root/'overlay'
        (self.w/'drama_auto/episodes').mkdir(parents=True)
        (self.w/'nicol_tools').mkdir()
        (self.w/'drama_auto_build').mkdir()
        self.write_cfg()
        (self.w/'drama_auto/episodes/ep08.json').write_text('{"scenes":[{},{}]}')
        (self.w/'nicol_tools/overlay_engine.sh').touch()
        (self.w/'drama_scene_cache.py').touch()
        (self.w/'drama_yt.py').write_text('DRAMA_SCENE_CACHE_DIR')
        (self.w/'drama_auto_build/auto_ep08.py').touch()
        self.out=self.root/'review'
        self.cache=self.root/'cache'
    def write_cfg(self, series='Kisah Nicol', enabled=False, upload=False):
        (self.w/'drama_auto/config.json').write_text(json.dumps(dict(series=series,enabled=enabled,upload_enabled=upload)))
    def get_plan(self, **kwargs):
        return plan(self.w,self.cache,self.out,'ep08',4,**kwargs)
    def test_only_nicol_cache_and_locked_renderer(self):
        w,c,o,n,argv,env=self.get_plan(environ={'GH_TOKEN':'x','GEMINI_API_KEY':'x','YT_CLIENT_SECRET':'x',
            'DRAMA_ALLOW_EDGE':'1','DRAMA_AMBIENT_COMMIT':'1','PATH':'x','DRAMA_SCENE_CACHE_DIR':'bayu'})
        self.assertEqual(c,self.cache/'nicol'); self.assertEqual(n,2)
        self.assertEqual(env,dict(PATH='x',DRAMA_SCENE_CACHE_DIR=str(c),DRAMA_VOICE_LOCKED='1',DRAMA_AMBIENT_EPID='ep08'))
        self.assertIn('--strict',argv); self.assertIn('--satpam',argv); self.assertIn('--marks',argv)
        self.assertNotIn('--commit-ambient',argv)
    def test_live_config_rejected(self):
        for series,enabled,upload in [('Bayu Vlog',False,False),('Kisah Nicol',True,False),('Kisah Nicol',False,True)]:
            self.write_cfg(series,enabled,upload)
            with self.assertRaises(ValueError):self.get_plan()
    def test_same_output_or_cache_inside_rejected(self):
        self.out.mkdir()
        with self.assertRaises(ValueError):self.get_plan()
        with self.assertRaises(ValueError):plan(self.w,self.w/'cache',self.root/'new','ep08',4)
    def test_missing_common_renderer_rejected(self):
        (self.w/'drama_scene_cache.py').unlink()
        with self.assertRaises(ValueError):self.get_plan()
    def marks(self, **updates):
        self.out.mkdir(exist_ok=True)
        (self.out/'satpam_geo.json').write_text('{"ok":true,"problems":[]}')
        m=dict(total=2,scenes=[dict(si=0,t0=0,t1=1),dict(si=1,t0=1,t1=2)],lines=[])
        m.update(updates)
        (self.out/'marks.json').write_text(json.dumps(m))
    def test_incomplete_or_overlapping_marks_rejected(self):
        for scenes in [[dict(si=0,t0=0,t1=1)], [dict(si=0,t0=0,t1=1),dict(si=1,t0=.5,t1=2)]]:
            self.marks(scenes=scenes)
            with self.assertRaises(ValueError):media_check(self.out,2)
    def test_geometry_hold_rejected(self):
        self.marks()
        (self.out/'satpam_geo.json').write_text('{"ok":false,"problems":["overlap"]}')
        with self.assertRaises(ValueError):media_check(self.out,2)
    @unittest.skipUnless(os.environ.get('SCENE_CACHE_MODULE'),"Set SCENE_CACHE_MODULE to verified common engine directory")
    def test_actual_cache_segment_and_final_join(self):
        self.marks()
        sys.path.insert(0,os.environ['SCENE_CACHE_MODULE'])
        import drama_scene_cache as C
        # Use tiny synthetic pixels, not published/user media; execute real x264/concat and final AV decode.
        epc={'scenes':[dict(kind='scene',t0=0,t1=1,visual=10),dict(kind='scene',t0=1,t1=2,visual=200)],'meta':{}}
        w=h=32;fps=8
        called=[]
        def render(i):
            called.append(i)
            return bytes([epc['scenes'][i//fps]['visual']]*(w*h*3))
        vis=self.out/'visual.mp4'
        args=(0,16,w,h,fps,render,None,self.w,self.cache/'nicol',('Kisah Nicol','fixture'))
        C.render_visual(epc,vis,*args)
        self.assertEqual(called,list(range(16)))
        epc['scenes'][1]['visual']=150;called.clear()
        C.render_visual(epc,vis,*args)
        self.assertEqual(called,list(range(8,16)))
        # Asset/config change invalidates both clips.
        called.clear()
        (self.w/'drama_yt.py').write_text('DRAMA_SCENE_CACHE_DIR changed')
        C.render_visual(epc,vis,*args)
        self.assertEqual(called,list(range(16)))
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(vis),'-f','lavfi','-i','anullsrc=r=48000:cl=mono',
                        '-t','2','-c:v','copy','-c:a','aac',str(self.out/'body.mp4')],check=True)
        result=media_check(self.out,2)
        self.assertTrue(result['full_stream_decode'])
        self.assertFalse(result['publication_allowed'])
        self.assertTrue(result['production_qa_required'])

@unittest.skipUnless(os.environ.get('SCENE_CACHE_MODULE') and os.environ.get('NICOL_PINNED_RENDERER'),
                     "Set SCENE_CACHE_MODULE and NICOL_PINNED_RENDERER for exact port fixture")
class NicolPort(unittest.TestCase):
    def test_port_preserves_nonvisual_overlay(self):
        from install_selective_review import install, digest, render_text
        with tempfile.TemporaryDirectory() as td:
            w=Path(td); (w/'drama_auto').mkdir(); (w/'nicol_tools').mkdir()
            (w/'nicol_tools/overlay_engine.sh').touch()
            (w/'drama_auto/config.json').write_text('{"series":"Kisah Nicol","enabled":false,"upload_enabled":false}')
            # Exact pinned render() section, with a representative overlay patch
            # outside the function. Test transfer doesn't change any other code.
            src=Path(os.environ['NICOL_PINNED_RENDERER']).read_text()
            old=render_text(src)
            src=src+'\ndef nicol_overlay_voice():\n    return "existing Nicol patch"\n'
            (w/'drama_yt.py').write_text(src)
            ce=Path(os.environ['SCENE_CACHE_MODULE'])
            hashes=dict(renderer_sha256=digest((ce/'drama_yt.py').read_bytes()),
                        cache_sha256=digest((ce/'drama_scene_cache.py').read_bytes()))
            with self.assertRaises(ValueError):install(w,ce,renderer_sha256='0'*64,cache_sha256=hashes['cache_sha256'])
            self.assertFalse((w/'drama_scene_cache.py').exists())
            receipt=install(w,ce,**hashes)
            installed=(w/'drama_yt.py').read_text(); new=render_text(installed)
            self.assertEqual(installed.replace(new,old,1),src)
            self.assertTrue('DRAMA_SCENE_CACHE_DIR' in new)
            self.assertEqual(receipt['changed_function'],'render')
            with self.assertRaises(ValueError):install(w,ce,**hashes)

if __name__=='__main__':unittest.main()
