"""Scoped catch-up build for a single already-published Nicol Eps. 2 source."""
import argparse
import os
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
import drama_auto_short
import drama_series

ROOT = Path(__file__).resolve().parents[1]
BASE = None
TAKES = ROOT / "drama_assets/v3/audio/ep02"
START = 77.32
END = 136.65
FULL = 'b63908d4c8b56bca90c42df184c62ee1b9dfd9295a1bd662fe56a3ec2a721992'
MARKS = 'caacd533138953f52b19e404996c7e0ac64ad71c96aaf5408aa305b32c1dd033'
SCORE = 'b01e5cc01c48aad773b2e358abd17f2a5ef40008a801d39570a86a4c36c0c387'
SOURCE_ID = 'qmVzL9wm_QE'
CHANNEL = 'UCsYXONkxl1DxkmvkLUdhmnA'
TITLE = 'Katanya Nggak Mau Ngobrol? | Kisah Nicol Eps. 2 #Shorts'
FS = 48000

def require(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def digest(p,algorithm='sha256'):
    with p.open('rb') as f:
        return hashlib.file_digest(f,algorithm).hexdigest()

def data(p):
    return json.loads((BASE/p).read_text())

def run(*args):
    ret=subprocess.run(list(map(str,args)),capture_output=True)
    if ret.returncode:
        raise RuntimeError(ret.stderr.decode(errors='replace')[-1600:])
    return ret.stdout

def pcm(media,sr,channels=1):
    return np.frombuffer(run('ffmpeg','-nostdin','-v','error','-i',media,'-map','0:a:0','-f','s16le','-ac',channels,'-ar',sr,'-'),dtype='<i2').astype(np.float64)/32768

def audio_match(media,takes,search,threshold,origin):
    sr=8000
    mix=pcm(media,sr)
    bp=signal.butter(3,[160,3250],fs=sr,btype='bandpass',output='sos')
    ref=signal.sosfiltfilt(bp,mix)
    out=[]
    for row in takes:
        x_sr,x=wavfile.read(TAKES/row['file'])
        require(x.ndim==1 and x.dtype==np.int16,'Not the expected clean mono pre-master')
        x=signal.sosfiltfilt(bp,signal.resample_poly(x/32768,sr,x_sr))
        center=round((row[origin])*sr)
        low=max(0,center-round(search*sr))
        high=min(len(ref),center+len(x)+round(search*sr))
        target=ref[low:high]
        energy=np.r_[0.,np.cumsum(target**2)]
        c=signal.fftconvolve(target,x[::-1],mode='valid')
        c/=np.sqrt(np.maximum(1e-10,(energy[len(x):]-energy[:-len(x)])*np.dot(x,x)))
        p=int(np.argmax(c))
        loc=(low+p)/sr
        require(c[p]>=threshold,f"Line {row['line']} {row['speaker']} did not match at the expected time: {c[p]:.3f}")
        out.append((round(loc,5),round(float(c[p]),4)))
    return out

def quality(media, visual_reference):
    probe=json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',media))
    dur=float(probe['format']['duration'])
    require(57<=dur<=63.2,'Duration fail')
    require([(s['codec_name'],s.get('width'),s.get('height')) for s in probe['streams'] if s['codec_type']=='video']==[('h264',1080,1920)],'Video codec or shape fail')
    require([(s['codec_name'],s.get('channels')) for s in probe['streams'] if s['codec_type']=='audio']==[('aac',2)],'Audio codec/channels fail')
    run('ffmpeg','-nostdin','-v','error','-xerror','-i',media,'-f','null','-')
    def image_hash(p):
        return run('ffmpeg','-nostdin','-v','error','-i',p,'-map','0:v:0','-c','copy','-f','hash','-')
    require(image_hash(media)==image_hash(visual_reference),'Rendered image, motion or captions changed during remix')
    result=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(media),'-map','0:a:0','-af','silencedetect=noise=-45dB:d=3','-f','null','-'],capture_output=True,check=True)
    require(b'silence_duration:' not in result.stderr,'Silence >=3 sec')
    return dur,image_hash(media).decode().strip()

def mix_audio(takes, score_path):
    dialogue = np.zeros(round(FS*(END-START)))
    for line in takes:
        source_rate, x = wavfile.read(TAKES/line['file'])
        x = signal.resample_poly(x.astype(np.float64)/32768,FS,source_rate)
        p=np.count_nonzero(np.abs(x)>0.015)
        require(p>0,'Dialogue is silent')
        rms=np.sqrt(np.mean(x[np.abs(x)>.015]**2))
        x*=np.clip(.112/max(rms,.01),.65,1.5)
        k=round(FS*line['clip_start'])
        require(k>=0 and k+len(x)<=len(dialogue),'Line exceeds clip range')
        fade=round(.008*FS)
        x[:fade]*=np.linspace(0,1,fade)
        x[-fade:]*=np.linspace(1,0,fade)
        dialogue[k:k+len(x)] += x
    out=np.stack([dialogue,dialogue],axis=-1)
    require(digest(score_path)==SCORE,'Only reviewed score is allowed')
    approved=pcm(score_path,FS,2).reshape(-1,2)
    # A restrained cue only over the change from the pickup to the ride.
    cues=[(31.15,34.35,-32.,6.0)]
    for a,b,db,offset in cues:
        ia,ib,j0=(round(x*FS) for x in (a,b,offset))
        cue=approved[j0:j0+ib-ia].copy()
        require(len(cue)==ib-ia,'Approved cue is too short')
        cue*=10**(db/20)/np.sqrt(np.mean(cue**2))
        f=round(.5*FS)
        cue[:f]*=np.linspace(0,1,f)[:,None]
        cue[-f:]*=np.linspace(1,0,f)[:,None]
        out[ia:ib]+=cue
    # Quiet, filtered generated ambience to avoid hard dead-air cuts, not any legacy recording.
    rng=np.random.default_rng(17702)
    room=signal.sosfilt(signal.butter(3,110,fs=FS,output='sos'),rng.normal(0,1,len(out)))
    room*=.0036/np.sqrt(np.mean(room**2))
    room*=np.clip(np.minimum(np.arange(len(room)),np.arange(len(room))[::-1])/(FS*.2),0,1)
    out+=room[:,None]
    require(np.max(np.abs(out))<.95,'Audio clipping risk')
    mixed=BASE/'rebuilt-mix.wav'
    wavfile.write(mixed,FS,np.round(out*32767).astype('<i2'))
    return mixed,cues

def build(source_dir):
    global BASE
    BASE=source_dir.resolve(strict=True)
    VIS, FINAL = BASE/'visual-reference.mp4', BASE/'short_ep02.mp4'
    f,mark=BASE/'ep02.mp4',BASE/'ep02_marks.json'
    require(digest(f)==FULL and digest(mark)==MARKS,'Original asset SHA mismatch')
    e,m,a=data(ROOT/'drama_auto/episodes/ep02.json'),data('ep02_marks.json'),data(TAKES/'asr_verified.json')
    cfg,p=data(ROOT/'drama_auto/config.json'),data(ROOT/'drama_auto/published.json')
    require(cfg.get('channel_id')==CHANNEL and cfg.get('privacy','public')=='public' and cfg.get('upload_enabled') is True,'Channel mismatch')
    require(any(x['episode_id']=='ep02' and x.get('video_id')==SOURCE_ID for x in p['videos']),'Full episode provenance mismatch')
    require(not any(x['episode_id']=='short_ep02' for x in p['videos']+p.get('scheduled',[])),'Short already in ledger')
    require(drama_series.info()['logo']=='KISAH NICOL','Wrong visual branding')
    rows=[(i,j,row) for i,s in enumerate(e['scenes']) for j,row in enumerate(s.get('lines') or [])]
    require(len(rows)==len(m['lines'])==42,'Timing and source script disagree')
    checked=[]
    for i,((sc,idx,row),markrow) in enumerate(zip(rows,m['lines'])):
        if not (START<=markrow['t0'] and markrow['t1']<=END):
            continue
        who=row['who']
        file='line_'+hashlib.sha1(f'g1|{who}|{row["text"]}'.encode()).hexdigest()[:16]+'.wav'
        verified=a.get(file,{})
        require(verified.get('cid')==who and verified.get('ok') is True and digest(TAKES/file,'sha1')[:16]==verified.get('sha'),'Dialogue archive hash mismatch')
        checked.append({'line':i,'scene':sc,'scene_line':idx,'speaker':who,'caption':row['text'],'file':file,
                        'archive_sha1_prefix':verified['sha'],'mark_start':markrow['t0'],'mark_end':markrow['t1']})
    require([x['line'] for x in checked]==list(range(10,22)),'Hook loses setup or payoff')
    require('nggak usah ngobrol' in checked[0]['caption'] and 'berubah pikiran' in checked[6]['caption'],'Hook evidence missing')
    for row,(loc,c) in zip(checked,audio_match(f,checked,.55,.70,'mark_start')):
        row['original_audio_start']=loc
        row['original_audio_corr']=c
        row['clip_start']=round(loc-START,5)
    (BASE/'dialogue-map.json').write_text(json.dumps(checked,indent=2,ensure_ascii=False)+'\n')
    print('Matched all 12 authentic original lines', min(x['original_audio_corr'] for x in checked), flush=True)
    e['short']['hook']='KATANYA NGGAK MAU NGOBROL?'
    original=drama_auto_short.pick_window
    drama_auto_short.pick_window=lambda e,m:(START,END)
    try:
        window=drama_auto_short.make_short(e,2,f,mark,VIS)
    finally:
        drama_auto_short.pick_window=original
    mixed,cues=mix_audio(checked,ROOT/'drama_assets/score/Lorong-Nada-Gesek.mp3')
    run('ffmpeg','-nostdin','-y','-v','error','-i',VIS,'-i',mixed,
        '-map','0:v:0','-map','1:a:0','-c:v','copy',
        '-af','loudnorm=I=-16:TP=-1.5:LRA=10,aresample=48000',
        '-c:a','aac','-b:a','160k','-t',str(END-START),'-movflags','+faststart',FINAL)
    dur,image_hash=quality(FINAL,VIS)
    for line,(loc,c) in zip(checked,audio_match(FINAL,checked,.04,.94,'clip_start')):
        require(abs(loc-line['clip_start'])<=.026,'Dialogue shifted during mastering')
        line['final_audio_start']=loc
        line['final_audio_corr']=c
    (BASE/'dialogue-map.json').write_text(json.dumps(checked,indent=2,ensure_ascii=False)+'\n')
    meta={'episode_id':'short_ep02','source_episode':'ep02','title':TITLE,'playlist':'Kisah Nicol Shorts',
          'description':'Allyss minta perjalanan tanpa ngobrol, sampai Nicol menyebut bilik foto baru. Kini siapa yang banyak tanya?\n\nEpisode lengkap: https://youtu.be/'+SOURCE_ID+'\n\n#KisahNicol #Shorts',
          'tags':['Kisah Nicol','Shorts','Pararel Story','Allyss','Nicol'],'kind':'short','window':window}
    from tools import drama_score_policy as score
    meta.update(score.stamp(FINAL))
    require(score.current(meta,FINAL),'Approved score proof did not match')
    path=BASE/'candidate-meta.json'
    path.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
    proof={'status':'private local candidate; never uploaded','source':'https://youtu.be/'+SOURCE_ID,'channel':CHANNEL,
           'full_sha256':FULL,'marks_sha256':MARKS,'approved_score_sha256':SCORE,'output_sha256':digest(FINAL),
           'video_stream_checksum':image_hash,'original_dialogue_count':len(checked),'original_total_marks':len(rows),
           'source_correlation_min':min(x['original_audio_corr'] for x in checked),'final_correlation_min':min(x['final_audio_corr'] for x in checked),
           'duration_s':dur,'approved_score_cues':cues,'verified':'full decode, correct dimensions, stereo AAC, visual stream unchanged, no silence >=3s at -45dB, exact dialogue sync',
           'audio_policy':'Rebuilt using verified archived dialogue, hash-matched approved score at transition, synthetic filtered room tone; never uses old mixed AAC for output.'}
    (BASE/'qa.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n')
    print(f"Visual/decode gates passed; all 12 original takes matched in sync, minimum correlation {proof['final_correlation_min']:.3f}.",flush=True)
    return FINAL, path


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source-dir',type=Path,required=True)
    ap.add_argument('--publish',action='store_true')
    args=ap.parse_args()
    require(Path.cwd()==ROOT,'Run from the intended Nicol checkout')
    final,meta=build(args.source_dir)
    import drama_publish
    tok=drama_publish.access_token()
    drama_publish.channel_guard(tok,CHANNEL)
    if not args.publish:
        print('Verified approved Pararel Story channel; dry run only, no upload.')
        return
    require(os.environ.get('GITHUB_ACTIONS')=='true','Publishing must use the controlled Actions job')
    result=drama_publish.main(['--video',str(final),'--meta',str(meta)])
    require(result==0,'Existing publisher did not approve this upload; do not force')
    ledger=data(ROOT/'drama_auto/published.json')
    row=next((r for r in ledger['videos'] if r.get('episode_id')=='short_ep02'),None)
    require(row and row.get('video_id'),'No new verified Short receipt')
    status,info,_=drama_publish.http('GET','https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id='+row['video_id'],tok)
    found=info.get('items',[]) if status==200 else []
    require(len(found)==1 and found[0]['snippet']['channelId']==CHANNEL
            and found[0]['status']['privacyStatus']=='public','YouTube did not confirm public visibility; do not submit again')
    print(f"Public readback confirmed for {row['url']}")


if __name__=='__main__':
    main()
