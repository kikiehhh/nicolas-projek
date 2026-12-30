"""Actual timing, spatial direction, motion and source continuity regression."""
from pathlib import Path
import sys,json,math,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'engine'))
import nicol8_opening_renderer as R
import nicol8_opening_timeline as TL
import drama_rig as Rig
T=json.loads((P/'owner-final.timeline.json').read_text());D={b['id']:b for b in T}
assert len(T)==18 and sum(len(b['lines']) for b in T)==54
assert D['knocks']['lines'][0]['start']==5.
assert TL.progress(D['knocks'],1)[1] and TL.progress(D['knocks'],4.75)[1]
assert TL.progress(D['knocks'],1)[0][0]+400<TL.progress(D['knocks'],4.75)[0][0]
assert R.chase_ghost_x(TL.APPROACH)-TL.APPROACH[0]>=900
# compare actual horizontal path speed against the original planted 38%-duty stride.
for ident in ('sundel_reveal','wrong_door','morgue_chase'):
 b=D[ident];span=b['tail'] if ident=='sundel_reveal' else b['move_window'][1]-b['move_window'][0]
 speed=abs(b['positions'][1][0]-b['positions'][0][0])/span
 for cid in ('nicol','iqbal'):
  stance=8.4*5.35*Rig.CAST[cid]['height']/(.38/1.35)
  assert abs(speed-stance)/stance<.08,(ident,cid,speed,stance)
 for i in range(8):
  pose=R.BM.reference_pose('nicol',-1 if ident!='wrong_door' else 1,.1+i*.08,speed*(.1+i*.08),span,25)
  assert pose['running'] and pose['access_sprint'] and pose['articulated_run']
# No gaps beyond seam; same proportional size with adult eye aperture.
assert len(TL.LOCKERS)==5 and all(b-a-R.LW<=6 for a,b in zip(TL.LOCKERS,TL.LOCKERS[1:]))
c=D['cover'];assert all(R.locker_open('cover',x,1)==0 and R.locker_open('cover',x,0)==0 for x in (7.,8.,12.,13.))
assert R.locker_depth('cover',24.5,0)>=.999 and R.locker_open('cover',24.5,4)<.01
assert R.chase_ghost_x(TL.COVER)-150*(c['lines'][-1]['end']-c['start'])-R.LOCKER_OFF>1920+280
assert R.chase_ghost_x(TL.COVER)-150*(c['end']-c['start'])-R.LOCKER_OFF<-280
assert D['locker_whisper']['start']==c['end']
assert not any('matikan senternya' in l['text'].lower() for b in T for l in b['lines'])
assert D['wrong_door']['lines'] and all(l['cid']!='ara_hantu' for l in D['wrong_door']['lines'])
assert D['locked']['positions'][0][0] > D['locked']['positions'][1][0]
assert D['locked']['lines'][0]['cid']=='nicol' and D['locked']['lines'][1]['cid']=='iqbal'
assert D['locked']['lines'][-1]['cid']=='ara_hantu'
assert D['morgue_chase']['positions'][0][0]-D['morgue_chase']['positions'][1][0]>3500
s=D['soft_objects'];assert s['hit']==[False,False,True,True,True]
assert all(s['lines'][i]['start']>=s['start']+s['throws'][j]+.75-1e-5 for i,j in enumerate((0,1,4)))
assert D['pinset']['start']>s['start']+s['throws'][-1]+.75
assert D['nurse_leaves']['ghost_to']>D['nurse_leaves']['ghost_from']
assert D['return_door']['positions'][1][0]>D['return_door']['positions'][0][0]+4000
assert all(l['cid']=='hantu_dokter' for l in D['doctor_cutaway']['lines']) and D['doctor_cutaway']['location']=='doctor_hall'
assert D['handoff']['lines'][0]['start']>=D['handoff']['start']+5.
assert all(b['start']<=l['start']<l['end']<=b['end'] for b in T for l in b['lines'])
for bank in ('voice-owner-new','voice-morgue-new'):
 m=json.loads((P/bank/'receipt.json').read_text());assert m['verified']==m['expected']
 for line in m['lines']:assert hashlib.sha256((P/bank/line['file']).read_bytes()).hexdigest()==line['sha256']
print('Owner retake movement, physical locker spacing, silent ghost pass, entry/exit, impact timing, doctor cutaway, 54 lines and all 10 new receipts passed.')
