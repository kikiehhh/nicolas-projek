"""One-time owner-authorized publication, exact SHA-gated private Drive sources."""
from pathlib import Path
import sys, os, json, urllib.parse, urllib.request, hashlib, re, time
sys.path.insert(0,str(Path('_engine').resolve()))
import drama_publish as yt
CHANNEL='UCsYXONkxl1DxkmvkLUdhmnA'
DRIVE='https://www.googleapis.com/drive/v3'
FULL=('Nicol-8-Review-Tempo-Senter.mp4','29987c051c75eb0b2198e696dced1d7ec050b0becfb5aa12b50bc904624def60')
SHORT=('Nicol-8-Short-Suster-Dokter.mp4','bf4cf836945f30267256cbc26f7cc95b744cc82949f2a668ef8fe81e8f569a70')
def drive_token():
    d={k:os.environ.get('LOKI_GDRIVE_'+name,'').strip() for k,name in [('client_id','CLIENT_ID'),('client_secret','CLIENT_SECRET'),('refresh_token','REFRESH_TOKEN')]}
    if not all(d.values()):raise SystemExit('Drive credentials not available in this production repository; no upload.')
    d['grant_type']='refresh_token'
    try:
        with urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token',data=urllib.parse.urlencode(d).encode()),timeout=30) as r: return json.load(r)['access_token']
    except Exception as e:raise SystemExit('Drive token unavailable: '+type(e).__name__+'; no upload.')
def download(tok,asset):
    name,digest=asset; query=urllib.parse.urlencode({'q':"trashed = false and name = '"+name+"'",'fields':'nextPageToken,files(id,name,sha256Checksum,size)','pageSize':100})
    def get(url):
        return urllib.request.urlopen(urllib.request.Request(url,headers={'Authorization':'Bearer '+tok}),timeout=240)
    try:
        with get(DRIVE+'/files?'+query) as r: candidates=json.load(r)['files']
        hits=[f for f in candidates if f.get('sha256Checksum')==digest]
        if len(hits)!=1:raise SystemExit('Exact approved private source not uniquely visible: '+name)
        p=Path(name)
        with get(DRIVE+'/files/'+hits[0]['id']+'?alt=media') as r, p.open('wb') as f:
            while True:
                chunk=r.read(1024*1024)
                if not chunk:break
                f.write(chunk)
        if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()!=digest:raise SystemExit('SHA256 mismatch: '+name)
        print('Exact source verified:',name,p.stat().st_size,flush=True)
        return p
    except urllib.error.HTTPError as e:raise SystemExit('Private Drive read denied: HTTP '+str(e.code)+'; no upload.')
def items(tok,pid):
    page='';out=[]
    while True:
        q=urllib.parse.urlencode(dict(part='snippet,contentDetails',maxResults=50,playlistId=pid,**({'pageToken':page} if page else {})))
        st,payload,_=yt.http('GET','https://www.googleapis.com/youtube/v3/playlistItems?'+q,tok)
        if st!=200:raise SystemExit('Cannot verify no duplicate: playlist HTTP '+str(st))
        out.extend(payload.get('items',[]));page=payload.get('nextPageToken','')
        if not page:return out
def slot(title):
    s=title.lower()
    return 8 if ('nicol' in s and re.search(r'\b(?:eps\.?\s*|episode\s*)0?8\b',s)) else None
def verified(tok,vid):
    st,payload,_=yt.http('GET','https://www.googleapis.com/youtube/v3/videos?'+urllib.parse.urlencode({'part':'snippet,status,contentDetails','id':vid}),tok)
    if st!=200 or len(payload.get('items',[]))!=1:raise SystemExit('Upload accepted but readback unavailable: '+vid)
    v=payload['items'][0]
    if v['snippet']['channelId']!=CHANNEL:raise SystemExit('Unexpected channel in readback')
    print('PUBLISH_RECEIPT '+json.dumps({'video_id':vid,'title':v['snippet']['title'],'privacy':v['status']['privacyStatus'],'uploadStatus':v['status'].get('uploadStatus'),'duration':v['contentDetails'].get('duration')}),flush=True)
    return v
def playlist_add(tok,name,vid):
    pid=yt.find_or_create_playlist(tok,name,'Serial Kisah Nicol, Pararel Story','public')
    if not pid:print('Playlist unavailable:',name);return
    st,_,_=yt.http('POST','https://www.googleapis.com/youtube/v3/playlistItems?part=snippet',tok,body={'snippet':{'playlistId':pid,'resourceId':{'kind':'youtube#video','videoId':vid}}})
    print('Playlist add:',name,st,flush=True)
def main():
    tok=yt.access_token(); ch=yt.channel_guard(tok,CHANNEL)
    ledger=json.loads(Path('drama_auto/published.json').read_text())
    if any(e.get('episode_id') in ('ep08','short_ep08') for e in ledger['videos']+ledger.get('scheduled',[])):raise SystemExit('Episode already in ledger; reconcile, never reupload.')
    playlist=ch['contentDetails']['relatedPlaylists']['uploads']; rows=items(tok,playlist)
    existing=[r['snippet']['title'] for r in rows if slot(r['snippet'].get('title',''))]
    if existing:raise SystemExit('Existing Nicol episode 8 or Short in channel. Reconcile first; no upload.')
    d=drive_token(); f=download(d,FULL); s=download(d,SHORT)
    tags=['Kisah Nicol','Pararel Story','kartun horor','animasi indonesia','komedi indonesia','rumah sakit angker']
    meta={'title':'Salah Pintu, Malah Dikejar Dokter! | Kisah Nicol Eps. 8','description':'Nicol, Iqbal, dan Ara mencari jalan menuju Bayu dan Suzuki. Karena salah pintu, mereka berhadapan dengan Suster dan Dokter yang siap mengejar. Akankah mereka menemukan jalan keluar dan melanjutkan misi mencari Udin?\n\nKisah Nicol, serial animasi horor komedi orisinal Pararel Story. Suara karakter dibuat dengan AI text-to-speech.\n\n#KisahNicol #PararelStory #AnimasiIndonesia #HororKomedi','tags':tags}
    vid=yt.upload(tok,f,meta,'public')
    print('FULL_UPLOAD_ACCEPTED '+vid,flush=True);v=verified(tok,vid)
    playlist_add(tok,'Kisah Nicol',vid)
    if v['status']['privacyStatus']!='public':raise SystemExit('Full uploaded but visibility is not public; hold Short until reconciled: '+vid)
    meta={'title':'Suster Ngadu ke Dokter! | Kisah Nicol Eps. 8 #Shorts','description':'Nicol dan Iqbal bikin Suster kesal, eh Dokter datang bawa suntikan!\n\nTonton episode lengkap: https://youtu.be/'+vid+'\n\n#KisahNicol #PararelStory #Shorts #HororKomedi','tags':tags+['Shorts']}
    vid2=yt.upload(tok,s,meta,'public')
    print('SHORT_UPLOAD_ACCEPTED '+vid2,flush=True);v2=verified(tok,vid2)
    playlist_add(tok,'Kisah Nicol Shorts',vid2)
    if v2['status']['privacyStatus']!='public':raise SystemExit('Short uploaded but visibility is not public: '+vid2)
    print('OWNER_APPROVED_FULL_AND_SHORT_PUBLIC '+vid+' '+vid2)
if __name__=='__main__':main()
