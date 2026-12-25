"""ElevenLabs calls (speech with timestamps, sound effects, transcription). The key is added by the network layer, never by this code."""
import time,json,base64,urllib.request,urllib.error,os,hashlib,uuid,concurrent.futures as cf
API='https://api.elevenlabs.io/v1/'; V=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'audio','takes'); os.makedirs(V,exist_ok=True); LEDGER=V+'/ledger.jsonl'
def _req(p,data,ct,timeout=170):
    r=urllib.request.Request(API+p,data=data,headers={'Content-Type':ct} if ct else {})
    for k in range(7):
        try:
            with urllib.request.urlopen(r,timeout=timeout) as f: return f.read(),dict(f.headers)
        except urllib.error.HTTPError as e:
            b=e.read().decode()[:400]
            if e.code==429 and 'concurrent' in b and k<6: time.sleep(1.5+k); continue   # over the plan's parallel limit: wait for a free slot
            raise RuntimeError(f'{p} {e.code} {b}')
def tts(text,voice,out,model='eleven_v3',stability=.5,similarity=.75,style=0.,speed=1.,seed=None,**k):
    """speech with character times; cached on disk by content so nothing is paid for twice"""
    body=dict(text=text,model_id=model,language_code='ko',voice_settings=dict(stability=stability,similarity_boost=similarity,style=style,speed=speed,use_speaker_boost=True),**k)
    if seed is not None: body['seed']=seed
    key=hashlib.sha1(json.dumps([voice,body],sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]; c=f'{V}/cache_{key}'
    if not os.path.exists(c+'.json'):
        b,h=_req(f'text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128',json.dumps(body).encode(),'application/json'); d=json.loads(b); open(c+'.mp3','wb').write(base64.b64decode(d['audio_base64'])); json.dump(dict(al=d.get('alignment'),text=text,voice=voice,body=body),open(c+'.json','w'),ensure_ascii=False)
        cost=next((v for a,v in h.items() if a.lower()=='character-cost'),None); open(LEDGER,'a').write(json.dumps(dict(k=key,cost=cost,text=text[:60]),ensure_ascii=False)+'\n')
    os.system(f'cp {c}.mp3 {V}/{out}.mp3; cp {c}.json {V}/{out}.json'); return f'{V}/{out}.mp3'
def sfx(text,out,seconds=None,influence=.4,loop=False):
    body=dict(text=text,prompt_influence=influence,model_id='eleven_text_to_sound_v2'); 
    if seconds: body['duration_seconds']=seconds
    if loop: body['loop']=True
    key=hashlib.sha1(json.dumps(body,sort_keys=True).encode()).hexdigest()[:16]; c=f'{V}/sfx_{key}.mp3'
    if not os.path.exists(c):
        b,h=_req('sound-generation?output_format=mp3_44100_128',json.dumps(body).encode(),'application/json'); open(c,'wb').write(b); cost=next((v for a,v in h.items() if a.lower()=='character-cost'),None); open(LEDGER,'a').write(json.dumps(dict(k=key,cost=cost,sfx=text[:60]))+'\n')
    os.system(f'cp {c} {out}'); return out
def stt(path,model='scribe_v2'):
    b=uuid.uuid4().hex; f=lambda n,v:f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode(); data=f('model_id',model)+f('language_code','kor')+f('tag_audio_events','false')+f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()+open(path,'rb').read()+f'\r\n--{b}--\r\n'.encode()
    return json.loads(_req('speech-to-text',data,f'multipart/form-data; boundary={b}')[0])
def each(jobs,n=3):
    with cf.ThreadPoolExecutor(n) as ex: return list(ex.map(lambda j:j(),jobs))
def change(src,voice,out,stability=.5,similarity=.8,seed=7,model='eleven_multilingual_sts_v2'):
    """voice changer: the acting and timing of the file src with the timbre of another voice; cached by content"""
    b=open(src,'rb').read(); key=hashlib.sha1(b+json.dumps([voice,stability,similarity,seed,model]).encode()).hexdigest()[:16]; c=f'{V}/sts_{key}.mp3'
    if not os.path.exists(c):
        n=uuid.uuid4().hex; f=lambda k,v:f'--{n}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode(); d=f('model_id',model)+f('voice_settings',json.dumps(dict(stability=stability,similarity_boost=similarity,style=0.,use_speaker_boost=True)))+f('seed',seed)+f'--{n}\r\nContent-Disposition: form-data; name="audio"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()+b+f'\r\n--{n}--\r\n'.encode()
        a,h=_req(f'speech-to-speech/{voice}?output_format=mp3_44100_128',d,f'multipart/form-data; boundary={n}'); open(c,'wb').write(a); open(LEDGER,'a').write(json.dumps(dict(k=key,cost=next((v for x,v in h.items() if x.lower()=='character-cost'),None),text='voice change '+os.path.basename(src)),ensure_ascii=False)+'\n')
    os.system(f'cp {c} {out}'); return out
