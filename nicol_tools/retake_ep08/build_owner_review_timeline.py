from pathlib import Path
import json,sys,copy,math,wave
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'engine'));import nicol8_opening_timeline as TL
old=json.loads((P/'previous.timeline.json').read_text());req=json.loads((P/'nicol8-owner-retake-voice-requests.json').read_text())
newdir=P/'voice-owner-new'
def make_line(i,at,preflight=False):
 r=req[i];f=newdir/r['file']
 if f.exists():d=TL.wav_duration(f)
 elif preflight:d=max(1.2,len(r['text'].split())*.31)
 else:raise RuntimeError(f'Missing verified actual line {f}')
 return dict(cid=r['character'],text=r['text'],start=at,end=at+d,file=str(f) if f.exists() else None,internal=False)
def shift(b,delta):
 b=copy.deepcopy(b);b['start']+=delta;b['end']+=delta
 for l in b['lines']: l['start']+=delta;l['end']+=delta
 for k in ('ghost_laugh_at','ghost_reveal_at'):
  if k in b:b[k]+=delta
 return b
def build(preflight=False):
 a=shift(old[0],3.3);a['start']=0.;a['lead']=5.;a['positions']=[TL.START,TL.APPROACH];a['action']='Five seconds actual side walking before any speech.'
 b=shift(old[1],a['end']-old[1]['start']);old_run_start=b['end']-b['tail'];b['positions']=[TL.APPROACH,TL.COVER];b['tail']=33.;b['end']=old_run_start+b['tail']
 # Two brief lines in the middle of a long real run; don't stop or cut camera.
 b['lines'] += [make_line(0,old_run_start+7,preflight),make_line(1,old_run_start+13,preflight)]
 assert b['lines'][-1]['end']<b['end']-3.
 c=copy.deepcopy(old[2]);c['start']=b['end'];c['end']=c['start']+43.;c['positions']=[TL.COVER,TL.LOCKER_END]
 c['lines']=[make_line(2,c['start'],preflight),make_line(3,c['start']+7.1,preflight)]
 for old_idx,offset in [(3,12.45),(4,21.55)]:
  l=copy.deepcopy(old[2]['lines'][old_idx]);d=l['end']-l['start'];l['start']=c['start']+offset;l['end']=l['start']+d;c['lines'].append(l)
 # No talking when everybody is inside. Last line ends just before fully concealed.
 assert c['lines'][-1]['end']<c['start']+24.0
 for x,y in zip(c['lines'],c['lines'][1:]):assert x['end']<=y['start']
 c['action']='Five adjoining adult lockers; #3 Iqbal/Ara, Nicol #2 locked, #1 locked, #5 open; walking short actual spacing; silent while ghost crosses and leaves; actual eye apertures.'
 d=shift(old[3],c['end']-old[3]['start']);d['positions']=[TL.LOCKER_END,TL.LOCKER_END]
 e=shift(old[4],d['end']-old[4]['start']);e['positions']=[TL.LOCKER_END,TL.CLEAR]
 tail=[shift(x,e['end']-old[4]['end']) for x in old[5:]]
 return [a,b,c,d,e]+tail
if __name__=='__main__':
 t=build('--preflight' in sys.argv);out=P/('owner-preflight.timeline.json' if '--preflight' in sys.argv else 'owner-actual.timeline.json');out.write_text(json.dumps(t,indent=2,ensure_ascii=False));print([(b['id'],round(b['start'],2),round(b['end'],2),len(b['lines'])) for b in t]);print('total',sum(len(b['lines']) for b in t))
