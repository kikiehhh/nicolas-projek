import copy, json, os, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'nicol_tools'))
from ghost_reveal_review import candidates, validate

def source(id='ep09'):
    return dict(id=id,scenes=[
        dict(cast=['nicol','ara_hantu'],steps=[
            dict(do='ghost',variant='sundel_bolong_merah',reveal_mode='sudden'),
            dict(do='fx',kind='ghost_shadow')]),
        dict(cast=['nicol','ara_hantu'],lines=[
            dict(who='nicol',before=[dict(do='ghost',variant='sundel_bolong_merah',reveal_mode='continuous')])],
            steps=[dict(do='run',pursuit='pocong_merah')]),
        dict(cast=['nicol','hantu_dokter'],steps=[dict(do='ghost',variant='tuyul',reveal_mode='gentle')])])

def good_plan(e):
    classify={'scenes/0/cast/ara_hantu':'non_startling',
        'scenes/0/steps/0':'sudden','scenes/0/steps/1':'shadow_only',
        'scenes/1/cast/ara_hantu':'continuous','scenes/1/lines/0/before/0':'continuous',
        'scenes/1/steps/0':'continuous','scenes/2/cast/hantu_dokter':'sudden','scenes/2/steps/0':'non_startling'}
    entries=[]
    for c in candidates(e):
        x=classify[c['path']]
        row=dict(path=c['path'],classification=x,reason='checked reveal continuity')
        if x=='sudden':
            row.update(mode='torch' if 'steps' in c['path'] else 'rgb',sting='auto_if_gap',
                       localized_effect=True,natural_visibility=True)
        entries.append(row)
    return dict(version='future-reveal-review-v1',episode=e['id'],entries=entries)

class GhostReview(unittest.TestCase):
    def test_future_valid_explicit_ghost_and_actor(self):
        e=source();self.assertEqual(validate(e,good_plan(e)),[])
        self.assertEqual(len(list(candidates(e))),8)
    def test_current_ep08_not_retrofitted(self):
        e=source('ep08');errors=validate(e,good_plan(e))
        self.assertTrue(any('outside' in x for x in errors))
    def test_omitted_reveal_fails(self):
        e=source();p=good_plan(e);p['entries'].pop()
        self.assertTrue(any('missing explicit' in x for x in validate(e,p)))
    def test_repeated_sting_and_effect_rejected(self):
        e=source();p=good_plan(e)
        x=next(x for x in p['entries'] if x['classification']=='continuous')
        x.update(mode='torch',sting='authored')
        self.assertTrue(any('no repeat' in x for x in validate(e,p)))
    def test_dangerous_strobe_and_visibility_fails(self):
        e=source();p=good_plan(e);x=next(x for x in p['entries'] if x['classification']=='sudden')
        x.update(mode='high-frequency-strobe',localized_effect=False,natural_visibility=False,sting=False)
        errors=validate(e,p)
        for needle in ('bounded','fullscreen','occlusion','sting'):
            self.assertTrue(any(needle in x for x in errors))
    def test_gradual_nonstartling_allowed(self):
        e=source();p=good_plan(e);e['scenes'][2]['steps'][0]['reveal_mode']='gradual'
        self.assertEqual(validate(e,p),[])
    @unittest.skipUnless(os.environ.get('FUTURE_GHOST_ENGINE'),"Set FUTURE_GHOST_ENGINE to exact common review directory")
    def test_common_engine_cutoff(self):
        sys.path.insert(0,os.environ['FUTURE_GHOST_ENGINE'])
        import drama_ghost_reveal_policy as R
        self.assertFalse(R.enabled('ep08','Kisah Nicol',9))
        self.assertTrue(R.enabled('ep09','Kisah Nicol',9))
        self.assertFalse(R.enabled('ep09','Kisah Nicol'))
    def test_real_step_contradicts_plan(self):
        e=source();p=good_plan(e);e['scenes'][0]['steps'][0]['reveal_mode']='continuous'
        self.assertTrue(any('actual ghost step' in x for x in validate(e,p)))
    def test_source_unchanged_and_duplicate_candidate_rejected(self):
        e=source();p=good_plan(e);copy_before=copy.deepcopy(e)
        p['entries'].append(p['entries'][0].copy())
        self.assertTrue(any('duplicate' in x for x in validate(e,p)))
        self.assertEqual(e,copy_before)
if __name__=='__main__':unittest.main()
