"""One-episode voice-stage only; no publication, no writeback, no arbitrary inputs."""
import json, os, sys, shutil, hashlib
from pathlib import Path
from collections import defaultdict
import wave

root=Path(__file__).resolve().parents[1]
engine=root/'_engine'
sys.path.insert(0,str(engine))
out=root/'nicol9-voice-review'
cache=root/'_voice_cache'
os.environ['DRAMA_TTS_CACHE']=str(cache)
os.environ['DRAMA_KEY_COOLDOWN']=str(root/'_quota_state.json')
os.environ['DRAMA_TTS_EDGE_FALLBACK']='0'
import drama_v3_tts as G
import drama_keys as K
import drama_voice_identity as VI
import drama_audio_qa as QA

rows=json.loads((root/'nicol_tools/ep09_voice_requests.json').read_text(encoding='utf-8'))
assert len(rows)==3 and len({r['text'] for r in rows})==3
for r in rows: r['file']=G.line_path(r['character'],r['text']).name
groups=defaultdict(list)
for r in rows:
    assert r['model']==VI.MODEL
    VI.check(r['character'],r['voice'],r['style'])
    assert G.line_path(r['character'],r['text']).name==r['file']
    groups[r['character']].append(r)
print('Validated 3 locked voice requests.',flush=True)
if '--preflight' in sys.argv: sys.exit(0)
keys=K.gemini_key_names(('GEMINI_API_KEY_7','GEMINI_API_KEY_8','GEMINI_API_KEY_10','GEMINI_API_KEY_11'))
if not keys: raise SystemExit('No configured Gemini credentials')
out.mkdir(exist_ok=True)
receipt=[]
for cid, rs in groups.items():
    r=rs[0]
    print(f'Processing {cid}: {len(rs)} lines',flush=True)
    takes=G.gen_lines(cid,r['voice'],r['style'],[(x['text'],x['direction']) for x in rs],keyvars=tuple(keys),max_per_req=5,identity_lock=True)
    score={t:(status,v) for t,status,v in takes}
    for x in rs:
        p=G.line_path(cid,x['text'])
        exp=VI.identity(cid,x['voice'],x['style'],x['text'],G.delivery_class(x['direction']))
        st,v=score.get(x['text'],('missing',None))
        if p.is_file() and VI.matches(p,exp):
            # independently verify text and delivery before export, including cached results
            wav=G._read(p)
            hyp=G.asr(wav)
            ok,s,reason=G.verify_line(wav,x['text'],hyp=hyp)
            probs,_,_=QA.line_audio_problems(x['text'],wav,G.SR_G,s)
            if ok and s>=QA.ASR_MIN and not probs and G.delivery_ok(x['direction'],wav):
                shutil.copyfile(p,out/p.name)
                shutil.copyfile(VI.proof_path(p),out/VI.proof_path(p).name)
                receipt.append({'file':p.name,'character':cid,'text_sha256':hashlib.sha256(x['text'].encode()).hexdigest(),'asr_score':round(s,3),'sha256':VI.sha256(p),'status':'verified'})
                continue
        receipt.append({'file':x['file'],'character':cid,'status':'held'})
    (out/'receipt.json').write_text(json.dumps({'expected':3,'verified':sum(x['status']=='verified' for x in receipt),'lines':receipt},indent=2),encoding='utf-8')
    print(f'Verified so far: {sum(x["status"]=="verified" for x in receipt)}/3',flush=True)
print('Voice stage completed; final producer/visual QA still required.',flush=True)
sys.exit(0 if len(receipt)==3 and all(x['status']=='verified' for x in receipt) else 2)
