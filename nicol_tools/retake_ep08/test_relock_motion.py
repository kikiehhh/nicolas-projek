import sys,math,subprocess,ast,hashlib,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'engine'))
import nicol8_opening_renderer as R
import nicol_bayu_motion_contract as M
from PIL import Image
P=Path(__file__).parent
b=R.TL.make_timeline(preflight=True);chase,cover,whisper,clear=b[1:5]
assert len(b)==16 and sum(len(x['lines']) for x in b)==54
# The actual source motion function must be byte-for-byte unchanged (AST source).
orig=(P/'engine'/'drama_yt_reference_source.py').read_text();adapt=(P/'engine'/'nicol_bayu_motion_contract.py').read_text()
def func(src,name):return next(ast.get_source_segment(src,x) for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name==name)
assert func(orig,'actor_state')==func(adapt,'actor_state')
assert func(orig,'walking')==func(adapt,'walking')
for cid in ('nicol','iqbal','ara_hantu'):
 for direction in (-1,1):
  for i in range(1,120):
   t=i/24
   st=M.reference_pose(cid,direction,t,306*t,5.)
   assert st['dirn']==direction and st['running']
   assert st['access_sprint'] and abs(st['phase']-(t*1.35+(.24 if cid=='iqbal' else 0.)))<1e-7
   assert st['look']*direction>.0 and st['arm_free']==(True,True)
# Five physical locker route and no wrong-side movement.
for t,idx in ((5.5,1),(10.1,0),(18.3,4)):
 assert R.TL.progress(cover,cover['start']+t)[0][0]==R.LOCKERS[idx]
assert all(R.locker_open('cover',t,i)==0 for i in (0,1,3) for t in (5.5,10.1,18.3,20.9,33.))
assert R.locker_open('cover',18.4,4)==1
assert all(R.locker_open('cover',21.,i)==0 for i in range(5))
assert all(R.locker_depth('cover',21.,i)==1 for i in range(3))
assert R.chase_ghost_x(R.TL.COVER)-185*34<R.LOCKER_OFF-280
assert R.chase_ghost_x(R.TL.COVER)-185*20.6>R.LOCKERS[4]
assert whisper['end']-whisper['start']>=10
# Time-ordered laugh, reveal and threat; no overlap with Iqbal.
assert chase['lines'][0]['end']<chase['ghost_laugh_at']<chase['ghost_reveal_at']
assert chase['ghost_laugh_at']+2.559796<chase['lines'][1]['start']
# Actual layer regression: a walking actor must be drawn in front of other
# closed locker doors; use known crossing sample where prior version clipped.
age=4.2;t=cover['start']+age
orig_draw=R.draw_actor;capture={}
def collect(im,cid,*args,**kwargs):
 q=orig_draw(im,cid,*args,**kwargs)
 if cid=='nicol':capture['layer']=np.asarray(im).copy();capture['anchor']=q['hand_r']
 return q
R.draw_actor=collect
try:
 real=R.frame(b,t);real.save(P/'Nicol8-zorder-regression.jpg')
 layer=capture['layer'];mask=layer[:,:,3]>250;mask[970:]=False
 # Closed #3 is behind Nicol; actual opaque actor body pixels must not be lost.
 assert mask.sum()>50000 and np.abs(np.asarray(real,dtype=float)[mask]-layer[:,:,:3].astype(float)[mask]*.21).mean()<2
 for age,index in ((5.5,1),(5.9,1),(9.8,0),(10.25,0),(17.9,4)):
  R.frame(b,cover['start']+age)
  op=R.locker_open('cover',age,index);panel=(R.LW-12)*math.cos(op*math.pi/2)+9
  handle=(R.LOCKERS[index]-R.LOCKER_OFF-R.LW/2+6+panel-20,R.TOP+325)
  assert math.dist(capture['anchor'],handle)<4, (age,capture['anchor'],handle)
finally:R.draw_actor=orig_draw
assert 'for layer in foreground:im.paste(layer,(0,0),layer)' in (P/'engine'/'nicol8_opening_renderer.py').read_text()
assert 'im=speaker_cut(im,b,t,l,beats)' not in (P/'engine'/'nicol8_opening_renderer.py').read_text()
# Actual 5-second 24fps run component, no sound or subtitles beyond current frame.
start=chase['end']-chase['tail']+2;out=P/'Nicol8-run-exact-reference-test.mp4'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','24','-i','-','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE)
for i in range(120):
 proc.stdin.write(R.frame(b,start+i/24).resize((960,540),Image.Resampling.LANCZOS).tobytes())
proc.stdin.close();assert proc.wait()==0
print('PASS direct exact actor_state and walking; 5-locker entry/exit/locked door/ghost audio timing and foreground regression checked, 120 actual 24fps motion frames rendered.')
