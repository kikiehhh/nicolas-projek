"""Nicol 8 exclusive opening, exact authored beats and dialogue timing.
No TTS or publication here. Renderer consumes real validated voice files.
The shared Bayu tail is assembled separately and remains byte-for-byte decoded-identical
outside the targeted headset repair.
"""
from __future__ import annotations
from pathlib import Path
import hashlib, json, math, wave
from dataclasses import dataclass
ROOT=Path(__file__).resolve().parent.parent
PLAN=json.loads((ROOT/'Nicol8-production-continuity.json').read_text())
IDS=('nicol','iqbal','ara_hantu')
# positions in absolute canonical east world pixels, not camera-relative.
# Corresponds to old Nicol7 end offset3650 + (1470,1140,810).
START=(3940,3610,3280)
APPROACH=(4540,4210,3880)
COVER=(-720,-1050,-1380)
LOCKERS=(-1650,-1350,-1050,-750,-450)
LOCKER_END=(-450,-1050,-1120)
CLEAR=(-250,-580,-910)
WRONG=(3290,2960,2630)
TRUE=(5270,4940,4610)
SLOT={
 'knocks': ('east',START,APPROACH,5.0,0.45),
 'sundel_reveal':('east',APPROACH,COVER,1.0,33.0),
 'cover':('east',COVER,LOCKER_END,0.0,3.8),
 'locker_whisper':('east',LOCKER_END,LOCKER_END,0.3,0.45),
 'clear':('east',LOCKER_END,CLEAR,4.8,0.35),
 'wrong_door':('east',CLEAR,WRONG,11.6,0.8),
 'locked':('annex',(750,1000,510),(460,710,220),1.6,1.0),
 'suster':('annex',(460,710,220),(410,670,160),.8,0.5),
 'dead_end':('annex',(410,670,160),(410,670,160),0.35,0.6),
 'soft_objects':('annex',(410,670,160),(410,670,160),0.2,1.5),
 'pinset':('annex',(410,670,160),(410,670,160),0.55,0.6),
 'nurse_leaves':('annex',(410,670,160),(410,670,160),0.2,2.4),
 'door_attempt':('annex',(410,670,160),(460,710,200),0.65,1.8),
 'doctor_arrives':('annex',(460,710,200),(460,710,200),0.65,0.75),
 'real_door':('east',WRONG,TRUE,6.5,0.95),
 'handoff':('east',TRUE,TRUE,0.4,0.8),
}
def smooth(t): 
    t=max(0.,min(1.,t));return t*t*(3-2*t)
def lerp(a,b,q): return tuple(x+(y-x)*q for x,y in zip(a,b))
def camera(xs): return max(-3840,min(3680,round(sum(xs)/len(xs)-960)))
def key(cid,text):
    import drama_v3_tts as G
    return G.line_path(cid,text).name
def wav_duration(p):
    with wave.open(str(p)) as w:
        assert w.getnchannels()==1 and w.getsampwidth()==2 and w.getframerate()==24000
        return w.getnframes()/w.getframerate()
def load_takes(dirs):
    import drama_voice_identity as VI
    result={}
    for beat in PLAN['beats']:
        for cid,text in beat['lines']:
            cid="nicol" if cid=="nicol_inner" else cid
            for d in dirs:
                p=Path(d)/key(cid,text)
                profile=VI.approved_profile(cid)
                if p.is_file() and any(VI.matches(p,VI.identity(cid,profile['voice'],profile['voice_style'],text,k)) for k in ('normal','whisper')):
                    result[(cid,text)]=p;break
    return result
def make_timeline(takes=None,preflight=False):
    if not preflight and takes is None:raise ValueError('Final timeline requires actual locked voice files')
    takes=takes or {};t=0.;result=[]
    for beat in PLAN['beats']:
        ident=beat['id'];location,p0,p1,lead,tail=SLOT[ident]
        start=t; t+=lead; lines=[]; effects={}
        for i,(cid,text) in enumerate(beat['lines']):
            cid="nicol" if cid=="nicol_inner" else cid
            if ident=='sundel_reveal' and i==1:
                # The existing recorded laugh is 2.559796s. Start after Iqbal's
                # line, reveal during the laugh, then speak only after it ends.
                effects['ghost_laugh_at']=t+.10
                effects['ghost_reveal_at']=effects['ghost_laugh_at']+.70
                t=effects['ghost_laugh_at']+2.559796+.18
            if ident=='cover':
                # Grip/tug #2, grip/tug #1, then real door #5.
                t=max(t,start+(0.,3.1,6.2,10.5,18.3,21.0)[i])
            if ident=='locker_whisper':t=max(t,start+(.3,2.5,4.8,7.0)[i])
            p=takes.get((cid,text))
            if p is None and not preflight:raise ValueError(f'Missing locked line {ident}/{i}')
            duration=wav_duration(p) if p else max(1.0,len(text.split())*.29)
            lines.append(dict(cid=cid,text=text,start=t,end=t+duration,file=str(p) if p else None,internal=(ident=='door_attempt' and i==1)))
            t+=duration+.22
        t+=tail
        if ident=='door_attempt':t=max(t,start+12.0)
        if ident=='cover':t=max(t,start+34.0)  # leave time for both locked attempts and full pursuit
        if ident=='locker_whisper':t=max(t,start+10.0)
        if ident=='soft_objects':t=max(t,start+5.8)
        end=t
        result.append(dict(id=ident,location=location,start=start,end=end,lead=lead,tail=tail,positions=[p0,p1],lines=lines,
                           action=beat['action'],**effects))
    assert sum(len(b['lines']) for b in result)==54
    assert result[0]['positions'][0]==START
    for i,b in enumerate(result):
        if b['location']=='east':
            assert all(-3840<=x<=5600 for row in b['positions'] for x in row)
            assert -3840<=camera(b['positions'][0])<=3680
        if i and result[i-1]['location']==b['location']:
            assert result[i-1]['positions'][1]==b['positions'][0],(i,b['id'])
    return result
def progress(b,t):
    """Move only in the authored walking-running window, never teleport between beats."""
    dur=b['end']-b['start']; local=t-b['start'];ident=b['id']
    if ident=='sundel_reveal':
        q=max(0.,min(1.,(local-(dur-b['tail']))/b['tail'])); moving=0<q<1
    elif ident=='cover':
        # Continuous five-door route: 2, 1, then 5. Iqbal/Ara share 3.
        def track(keys):
            for (ta,a),(tb,z) in zip(keys,keys[1:]):
                if local<=tb:
                    u=max(0.,min(1.,(local-ta)/(tb-ta)))
                    return a+(z-a)*(u if a!=z and ta>=2.5 else smooth(u))
            return keys[-1][1]
        x=track([(0,COVER[0]),(3.5,COVER[0]),(6.5,LOCKERS[1]),(10.0,LOCKERS[1]),(11.8,LOCKERS[0]),(15.2,LOCKERS[0]),(21.0,LOCKERS[4]),(24.0,LOCKERS[4])])
        iq=track([(0,COVER[1]),(.55,COVER[1]),(2.0,LOCKER_END[1])])
        ar=track([(0,COVER[2]),(.55,COVER[2]),(2.35,LOCKER_END[2])])
        return (x,iq,ar), local<21.0
    elif b.get('move_window') is not None:
        a,z=b['move_window'];q=max(0.,min(1.,(local-a)/max(.001,z-a)));moving=a<=local<z
    elif ident=='clear':
        # Opening doors and stepping out occupy the first two seconds.
        span=b['lead'];q=smooth((local-2.0)/max(.001,span-2.0));moving=0<q<1
    elif ident=='knocks':
        # Five real seconds of side-tracked walking precede any speech.
        q=max(0.,min(1.,local/5.0));moving=0<=local<5.0
    elif ident in ('wrong_door','real_door'):
        span=b['lead'];q=max(0.,min(1.,local/max(.001,span)));moving=0<q<1
    elif ident in ('door_attempt','locked','suster'):
        span=b['lead'];q=smooth(local/max(.001,span));moving=0<q<1
    else:q=0.;moving=False
    return lerp(*b['positions'],q),moving
if __name__=='__main__':
    b=make_timeline(preflight=True)
    assert len(b)==16 and len([x for s in b for x in s['lines']])==54
    print('Exclusive storyboard validated:',len(b),'beats, 54 lines, no discontinuity in room/corridor coordinates; provisional duration',round(b[-1]['end'],1))
    (ROOT/'Nicol8-Opening-Storyboard-Preflight.json').write_text(json.dumps(b,indent=2,ensure_ascii=False))
