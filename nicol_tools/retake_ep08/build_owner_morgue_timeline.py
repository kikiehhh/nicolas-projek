from pathlib import Path
import json,sys,copy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'engine'));import nicol8_opening_timeline as TL
from build_owner_review_timeline import build as first
old=json.loads((P/'previous.timeline.json').read_text());O={b['id']:b for b in old}
req=json.loads((P/'nicol8-morgue-voice-requests.json').read_text())
voice=P/'voice-morgue-new'
def build(preflight=False):
 t=first(preflight)[:5]
 def existing(id,i):
  return copy.deepcopy(O[id]['lines'][i])
 def new(i):
  r=req[i];f=voice/r['file'];d=TL.wav_duration(f) if f.exists() else max(1.4,len(r['text'].split())*.35) if preflight else None
  if d is None:raise ValueError('Missing verified new take '+r['file'])
  return dict(cid=r['character'],text=r['text'],start=0.,end=d,file=str(f) if f.exists() else None,internal=False)
 def add(id,location,positions,lead,tail,lines,duration=None,times=None,**meta):
  a=t[-1]['end'];now=a+lead;out=[]
  for i,l in enumerate(lines):
   l=copy.deepcopy(l);d=l['end']-l['start']
   if times is not None:now=max(now,a+times[i])
   l['start']=now;l['end']=now+d;now=l['end']+.25;out.append(l)
  z=max(a+(duration or 0),now+tail)
  t.append(dict(id=id,location=location,start=a,end=z,lead=lead,tail=tail,positions=positions,lines=out,**meta))
 # A short loker exit regroup precedes the run, no false recognition of wrong door.
 add('wrong_door','east',[TL.CLEAR,TL.WRONG],0.2,.95,[new(0),existing('wrong_door',0),existing('wrong_door',1)],duration=25.,times=[2.,18.,21.],move_window=[0,22.2],door='wrong')
 # One continuous physical room. Right entry at x5500, dead end x220, table at x1050.
 near=(5100,4770,4440);look=(4650,4320,3990);end=(970,640,330);back=(5330,5000,4670)
 # Actually pause inside, then short walk left. Dialogue arises only inside.
 add('locked','annex',[near,look],1.3,.7,[new(1),new(2),existing('locked',1),new(3)],duration=13.,move_window=[2.,5.5],door_right=True,action='Enter, door closes, walk a little, only now realize wrong room.')
 add('suster','annex',[look,look],.8,.7,[existing('suster',0),existing('suster',1),existing('suster',2)],duration=10.,ghost=5480,action='Suster arrives from right and guards only exit.')
 add('morgue_chase','annex',[look,end],1.,.5,[existing('dead_end',1),existing('dead_end',0)],duration=24.,times=[5.,21.],move_window=[0.,23.],ghost_from=5480,ghost_to=2150,action='Flee left through continuous long morgue; Suster slow scoot trails.')
 add('dead_end','annex',[end,end],.35,.6,[existing('dead_end',2)],duration=4.,ghost_from=2150,ghost_to=1710)
 # Throws explicitly timed around audible reactions, each physical flight separate.
 # first misses, second misses, 3-5 hit; pain after first real impact.
 a=t[-1]['end'];l0=new(4);l1=new(5);pain=existing('soft_objects',0)
 d0=l0['end']-l0['start'];d1=l1['end']-l1['start'];dp=pain['end']-pain['start']
 throws=[1.,max(3.,1.85+d0+.5),0.,0.,0.]
 throws[2]=throws[1]+.85+d1+.5;throws[3]=throws[2]+1.6;throws[4]=throws[3]+1.6
 # He cries after three actual hits, no anticipatory pain.
 add('soft_objects','annex',[end,end],.0,.7,[l0,l1,pain],duration=throws[-1]+.85+dp+1.,times=[throws[0]+.85,throws[1]+.85,throws[4]+.85],throws=throws,hit=[False,False,True,True,True],ghost=1710)
 add('pinset','annex',[end,end],.55,.6,[existing('pinset',0),existing('pinset',1),existing('pinset',2)],duration=8.4,ghost=1710)
 add('nurse_leaves','annex',[end,end],.2,2.0,[existing('nurse_leaves',0),existing('nurse_leaves',1)],duration=11.,ghost_from=1710,ghost_to=3250)
 add('return_door','annex',[end,back],.3,.5,[existing('nurse_leaves',2),existing('locked',3),existing('locked',4)],duration=30.,times=[1.,24.5,27.],move_window=[0.,24.],carry_pinset=True)
 # Doctor appears alone in a separate corridor; no actor from Nicol group.
 add('doctor_cutaway','doctor_hall',[[2450],[680]],.6,.8,[existing('doctor_arrives',0)],duration=9.,move_window=[0.,8.3])
 add('door_attempt','annex',[back,back],.6,1.,[existing('door_attempt',0),existing('door_attempt',1),existing('door_attempt',2),existing('doctor_arrives',2)],duration=15.,carry_pinset=True,door_exit=True)
 # Back outside, reach true door and enter. Black cut precedes new-location travel.
 add('real_door','east',[TL.WRONG,TL.TRUE],0.2,1.,[existing('real_door',0),existing('real_door',1),existing('real_door',2)],duration=20.,times=[8.,12.,15.],move_window=[0.,12.4],door='blue')
 add('handoff','reunion',[[1400,1700,1850],[860,1190,1520]],5.,.7,[existing('handoff',0),existing('handoff',1),existing('handoff',2)],duration=14.,move_window=[0.,5.],action='New corridor after blue door black cut; walk first, then hear Suzuki.')
 for x,y in zip(t,t[1:]):assert abs(x['end']-y['start'])<1e-5
 return t
if __name__=='__main__':
 pre='--preflight' in sys.argv;t=build(pre);f=P/('morgue-preflight.timeline.json' if pre else 'owner-final.timeline.json');f.write_text(json.dumps(t,ensure_ascii=False,indent=2));print([(b['id'],round(b['start'],2),round(b['end'],2),len(b['lines'])) for b in t]);print('total',sum(len(b['lines']) for b in t))
