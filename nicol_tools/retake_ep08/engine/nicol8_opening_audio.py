"""Exact approved project bed, locked per-line WAVs, and source-matched SFX.
No new music and no TTS. Requires the final visual timeline with real voice files.
"""
import numpy as np
import math
import json, argparse, subprocess, wave, hashlib
from pathlib import Path
import nicol8_existing_sfx as Y
SR=44100
HERE=Path(__file__).resolve().parent
BED=HERE/'drama_assets/score/Lorong-Nada-Gesek.mp3'
DOOR=HERE/'drama_assets/sfx/hall_door_open.mp3'
def decode(path):
    b=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','2','-ar',str(SR),'-f','f32le','-'])
    return np.frombuffer(b,np.float32).reshape(-1,2).copy()
def git_sha(path):
    b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def rms(x):return float(np.sqrt(np.mean(x*x)+1e-9))
def fade(x,sec=.035):
    f=min(len(x)//2,round(sec*SR))
    if f:x[:f]*=np.linspace(0,1,f)[:,None];x[-f:]*=np.linspace(1,0,f)[:,None]
    return x
def bed_loop(n):
    assert git_sha(BED)=='46b52197886fb3d466eaaf45a6c1964ca2512933'
    v=decode(BED);out=np.zeros((n,2),np.float32);at=0;cross=round(1.1*SR)
    v*=.042/max(.0001,rms(v))
    while at<n:
        k=min(len(v),n-at)
        if at:
            c=min(cross,k);u=np.linspace(0,1,c)[:,None]
            out[at:at+c]=out[at:at+c]*(1-u)+v[:c]*u
            out[at+c:at+k]=v[c:k]
        else:out[:k]=v[:k]
        if at+k==n:break
        at+=max(1,k-cross)
    return fade(out,.28)
def add(mix,x,t,gain=1.):
    a=max(0,round(t*SR));k=min(len(x),len(mix)-a)
    if k>0:
        if x.ndim==1:x=np.repeat(x[:,None],2,axis=1)
        mix[a:a+k]+=x[:k]*gain
def run(timeline,out):
    assert len(timeline)==16 and sum(len(b['lines']) for b in timeline)==54
    n=round(math.ceil(timeline[-1]['end']*24)*SR/24)
    mix=bed_loop(n); speech=np.zeros_like(mix)
    count=0
    for b in timeline:
        for l in b['lines']:
            if not l.get('file'):raise ValueError('No placeholder voices allowed')
            v=decode(l['file']);vv=v[np.abs(v[:,0])>.02]
            scale=min(.112/max(.0001,rms(vv if len(vv) else v)),.76/max(.0001,float(np.max(abs(v)))))
            v=fade(v*scale)
            if l.get('internal'):v*=.90 # distinct inner thought, not heard by other characters
            add(speech,v,l['start']);count+=1
            a=max(0,int((l['start']-.08)*SR));z=min(n,int((l['end']+.08)*SR));mix[a:z]*=.67
    assert count==54 and git_sha(DOOR)=='eb308ae394c979dcda6c2cbda0c6c58872255abb'
    doors=decode(DOOR)
    by={b['id']:b for b in timeline}
    def fx(name,t,gain=1):add(mix,Y.make_sfx(name).astype(np.float32),t,gain)
    fx('quiet_knocks',.05,.65)
    fx('sundel_voice_laugh',by['sundel_reveal']['ghost_laugh_at'],.70)
    fx('ghost_reveal',by['sundel_reveal']['ghost_reveal_at'],.22)
    fx('ghost_reveal',by['suster']['start']+.65,.45)
    fx('ghost_reveal',by['doctor_arrives']['start']+.75,.45)
    for id in ('wrong_door','doctor_arrives'):
        add(mix,fade(doors.copy()),by[id]['end']-.66,.42)
    for id,window in [('sundel_reveal',by['sundel_reveal']['tail']),('real_door',by['real_door']['lead']),('clear',by['clear']['lead']),('wrong_door',by['wrong_door']['lead'])]:
        b=by[id];start=b['end']-window if id=='sundel_reveal' else b['start']
        for t in np.arange(start+.1,start+window,.35):fx('step',float(t),.38)
    # Existing authorized door recording, very short cues for locker door open/close.
    lock=by['cover']['start'];clear=by['clear']['start']
    for when in (lock+.12,lock+2.0,lock+17.4,lock+20.1,clear+.1,clear+2.):
        add(mix,fade(doors[:round(.32*SR)].copy()),when,.24)
    for a,z in ((.05,2.18),(lock+.10,lock+1.3),(lock+2.75,lock+4.95),(lock+8.,lock+9.2),(lock+12.75,lock+17.4)):
        for t in np.arange(a,z,.38):fx('step',float(t),.30)
    for t in (lock+5.36,lock+5.92,lock+9.61,lock+10.17):
        add(mix,fade(doors[:round(.12*SR)].copy()),t,.18)
    b=by['soft_objects']
    for i in range(5):
        t=b['start']+(i+.4)*(b['end']-b['start'])/5
        fx('whoosh',t,.38)
        if i in (0,2,4):fx('tuyul_dbuk',t+.17,.18)
    mix+=speech
    peak=float(np.max(abs(mix)))
    if peak>.93:mix*=.93/peak
    assert np.isfinite(mix).all() and np.max(abs(mix))>.1
    with wave.open(str(out),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((mix.clip(-1,1)*32767).astype('<i2').tobytes())
    print('Mixed',count,'actual lines;',round(n/SR,2),'sec; peak',round(float(np.max(abs(mix))),3))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('timeline');a.add_argument('output');p=a.parse_args();run(json.loads(Path(p.timeline).read_text()),Path(p.output))
