"""eleven.py - calls to ElevenLabs: speech and sound effects, nothing else. The key is added by the network layer, never by this code.
Everything is kept on disk by its content (audio/takes), so nothing is ever made or paid for twice. audio/takes/ledger.jsonl: what was made and what it cost."""
import time,json,base64,urllib.request,urllib.error,os,hashlib,shutil,threading,concurrent.futures as cf
API='https://api.elevenlabs.io/v1/'; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V=ROOT+'/audio/takes'; os.makedirs(V,exist_ok=True); LEDGER=V+'/ledger.jsonl'
SLOT=threading.Semaphore(3); FMT=dict(mp3='mp3_44100_192',pcm='pcm_48000')      # never more than 3 calls at once
def _req(p,data,timeout=170):
    r=urllib.request.Request(API+p,data=data,headers={'Content-Type':'application/json'})
    for k in range(7):
        try:
            with SLOT,urllib.request.urlopen(r,timeout=timeout) as f: return f.read(),dict(f.headers)
        except urllib.error.HTTPError as e:
            b=e.read().decode(errors='replace')[:400]
            if e.code==429 and k<6: time.sleep(1.5+k); continue      # over the parallel limit: wait for a free slot
            raise RuntimeError(f'{p.split("?")[0]} {e.code} {b}')
def _key(*a): return hashlib.sha1(json.dumps(a,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
def _book(**k):
    with open(LEDGER,'a') as f: f.write(json.dumps(k,ensure_ascii=False)+'\n')
def _cost(h): return next((v for a,v in h.items() if a.lower()=='character-cost'),None)
def tts(text,voice,out=None,model='eleven_v3',stability=.5,similarity=.75,style=0.,speed=1.,seed=None,fmt='mp3_44100_192',**k):
    """speech with the times of its characters -> path of the sound file (the times lie beside it as .json)"""
    body=dict(text=text,model_id=model,language_code='ko',voice_settings=dict(stability=stability,similarity_boost=similarity,style=style,speed=speed,use_speaker_boost=True),**k)
    if seed is not None: body['seed']=seed
    c=f'{V}/tts_{_key(voice,body,fmt)}'; e='.mp3' if fmt[:3]=='mp3' else '.pcm'
    if not os.path.exists(c+'.json'):
        b,h=_req(f'text-to-speech/{voice}/with-timestamps?output_format={fmt}',json.dumps(body).encode()); d=json.loads(b); open(c+e,'wb').write(base64.b64decode(d['audio_base64'])); json.dump(dict(al=d.get('alignment'),text=text,voice=voice,body=body,fmt=fmt),open(c+'.json','w'),ensure_ascii=False); _book(kind='speech',voice=voice,model=model,cost=_cost(h),chars=len(text),text=text[:80])
    if out: shutil.copy(c+e,f'{V}/{out}{e}'); shutil.copy(c+'.json',f'{V}/{out}.json')
    return c+e
def sfx(text,out=None,seconds=None,influence=.4,loop=False,n=1,fmt='mp3_44100_192'):
    """a noise from a description. n: number of the attempt (the same words give another noise)"""
    body=dict(text=text,prompt_influence=influence,model_id='eleven_text_to_sound_v2')
    if seconds: body['duration_seconds']=seconds
    if loop: body['loop']=True
    e='.mp3' if fmt[:3]=='mp3' else '.pcm'; c=f'{V}/sfx_{_key(body,fmt,n)}{e}'
    if not os.path.exists(c): b,h=_req(f'sound-generation?output_format={fmt}',json.dumps(body).encode()); open(c,'wb').write(b); _book(kind='sound',cost=_cost(h),chars=len(text),text=text[:80])
    if out: shutil.copy(c,out)
    return c
def each(jobs,n=3):
    with cf.ThreadPoolExecutor(n) as ex: return list(ex.map(lambda j:j(),jobs))
def spent():
    """what was made and what it cost"""
    L=[json.loads(l) for l in open(LEDGER)] if os.path.exists(LEDGER) else []; o={}
    for l in L: q=o.setdefault(l['kind'],[0,0,0]); q[0]+=1; q[1]+=l['chars']; q[2]+=float(l['cost'] or 0)
    return o
if __name__=='__main__': print(spent())
