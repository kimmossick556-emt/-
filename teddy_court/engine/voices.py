"""voices.py - all speech of the film. ElevenLabs voices; several takes of every role, cut into lines, measured, chosen by hand (PICK).
python voices.py takes      record what is missing
python voices.py table      what was understood and how each line sounds (duration, pitch, level)
python voices.py export     chosen lines -> audio/voice/*.wav (48 kHz) + lines.json; the child's shadow voice for every toy line"""
import sys,os,json,re,subprocess,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); from eleven import *
ROOT=os.path.dirname(HERE); OUT=ROOT+'/audio/voice'; os.makedirs(OUT,exist_ok=True); SR=48000
VOICE=dict(judge='w5lItzLdYvX99qFNZg2J',dino='sIyywe2M6JEImQgP1LTX',bear='CxErO97xpQgQXYmapDKX',rabbit='Ir7oQcBXWiq4oFGROCfj',dad='YUNJ9TWojN8nhLDaQrOC',mom='ZIwD1e61QW6AkOsupF2m',girl='gT64YmObGzsf52kf6Vpk',girl2='rktThUwWbbFcs6j3LkWs',girl3='DGDjWy2CQ8Ishu0meQte',duri='gT64YmObGzsf52kf6Vpk')
KID='MIl0Flub6Sc9KSkX2A42'      # the timbre of the child; the acting comes from a Korean voice (voice changer keeps the timing)
# role -> list of (id, direction, text)
R=dict(
 judge=[('j1','deep booming judge in a huge cathedral-like courtroom, slow, merciless','피고인 곰돌이. 일어나세요.'),('j2','cold, short, final','정숙.'),('j3','very low, shaken, stopping someone','…그만.')],
 dino=[('p1','vain prosecutor in a TV court drama, theatrical, proud','죄명. 엄마 아빠를, 싸우게 한 죄!'),('p2','savouring every word, a dramatic pause before the last word','증거물, 일 호. 뒤집어 벗은… 양말.'),('p3','factual, sharp, building the case','오늘 밤 아홉 시. 피고인 머리 위에서, 발견됐습니다.'),('p4','accusing, close to the face, pressing','왜, 말리지 않았습니까?'),
  ('p5','businesslike, sharp','증인. 그때, 뭘 하고 있었습니까?'),('p6','pouncing on it, quick','누구 귀를요?'),('p7','very quiet, suspicious, slow','피고인. 지금… 누굴 감싸는 겁니까?'),('p8','suddenly careful and polite, looking up at somebody powerful','그럼… 못 들으셨겠군요.'),('p9','triumphant, loud','그럼 범인은, 애입니다! 그 애가 누굽니까? 손 드세요!'),('p10','low, slowly losing confidence, trailing off','…그 애가… 누굽니까.')],
 bear=[('b1','exhausted office worker, polite, deadpan','…이게, 일어난 건데요.'),('b2','quiet, ashamed, honest','…입이, 꿰매져 있어서요.'),('b3','desperate, blurting it out to protect somebody, then out of breath','제가 했습니다! …제가, 범인입니다.'),('b4','exhausted, polite, deadpan','…이게, 웃는 건데요.')],
 rabbit=[('r1','timid young witness, trembling voice, almost whispering','…귀를, 막고 있었습니다.'),('r2','barely audible, frightened','…재판장님 귀를요.'),('r3','soft, honest, a little sad','…다 들렸습니다. 제 귀가, 얇아서요.'),('r4','hesitating','두 분이… 똑같은 말을 했습니다.'),('r5','repeating flatly, without understanding it, quiet','애만 아니었으면, 벌써 헤어졌어.')],
 dad=[('f1','from the dark, quiet, voice rough, holding back tears, firm','…이의 있습니다.'),('f2','on his knees, humble, gentle, playing along seriously','재판장님. 진범이… 자수하러 왔습니다.'),('f3','whispering in the dark, dry','…좁다.'),('f4','soft, certain','무죄.')],
 mom=[('m1','quiet, ashamed, sincere','…공범입니다.'),('m2','whispering, dry humour','…벌이잖아.'),('m3','soft, certain, close to tears','무죄.')],
 girl=[('g1','seven year old girl, very small voice, admitting it','…저요.'),('g2','seven year old girl trying to sound like a judge, serious, voice a little unsteady','판결하겠습니다. 피고인 곰돌이는… 무죄.'),('g3','small, sober, not crying','범인은… 저예요.'),('g4','serious, brave, holding it together','벌로… 제가 나가겠습니다.'),('g5','small, hoping that somebody answers','…이의, 있습니까?'),
  ('g6','sniffing, strict like a judge','…증거, 있습니까?'),('g7','solemn like a judge, stuffy nose, voice wobbling with relief','선고합니다. 두 사람을, 오늘 밤 여기서… 같이 자는 벌에 처한다.'),('g8','sleepy whisper, strict','…정숙.'),('g9','very small, honest, afraid of the answer','…그럼, 저는요?'),('g10','bright morning voice, playing judge for fun','재판장 곰돌이. 웃으세요.')])
R['girl2']=R['girl3']=R['duri']=R['girl']
# second session: the lines of the final script that were new or rewritten (the first session stays, its takes are still used)
R.update(
 dino2=[('p4','accusing, close to the face, pressing','왜, 안 말렸습니까?'),('p6','pouncing on it, suspicious','본인 귀를요?'),('p9','triumphant, loud, solving the case','그럼 범인은… 그 애입니다! 그 애는, 손 드세요!'),('p7','very quiet, slow, suspicious, trailing off at the end','피고인. 지금… 누굴 감싸는 겁니까.')],
 bear2=[('b5','timid, polite, looking around','…변호사는요?'),('b3','desperate, blurting it out to protect somebody, then out of breath','접니다! …제가, 했습니다!')],
 rabbit2=[('r1','timid young witness, trembling voice, almost whispering','…귀를, 막고 있었습니다.'),('r2','frightened, a long pause in the middle, the end barely audible','…아니요. …재판장님, 귀를요.'),('r3','soft, honest, a little sad','…그래도, 다 들렸습니다. 제 귀는… 헝겊이라서요.'),('r4','hesitating, soft','두 분 다… 똑같은 말을, 하셨습니다.')],
 dad2=[('f2','a tired father on his knees, gentle, playing along with complete seriousness','…변호사입니다.'),('f3','ashamed, dry, honest','양말은… 제가, 뒤집어 벗었습니다.'),('f4','very quiet, warm, finding the words, close to tears','…아직, 같이 있는 거야.'),('f6','soft, certain','무죄.'),('f7','just woken up, face in the pillow, exhausted, polite, deadpan','…이게, 일어난 건데요.')],
 mom2=[('m1','quiet, ashamed, a little dry humour','…말은, 둘이 같이, 뒤집어 벗었고요.'),('m2','very quiet, tender, searching for the words','…네가 있어서,'),('m3','soft, certain, close to tears','무죄.'),('m5','amused, playing a strict prosecutor in the morning','죄명. 또… 뒤집어 벗은 양말.')],
 duri2=[('g1','seven year old girl, very small voice, admitting it','…저요.'),('g2','seven year old girl trying to sound like a judge, serious, voice a little unsteady','판결. 피고인 곰돌이는… 무죄.'),('g4','serious, brave, holding it together','벌로… 제가, 집을 나가겠습니다.'),('g5','small, hoping that somebody answers','…이의, 있습니까?'),('g11','sniffing, surprised, strict','…누구십니까?'),('g6','strict like a judge, stuffy nose','…증거, 있습니까?'),
  ('g7','thinking, then deciding, strict little judge','…그럼, 둘이 같이. 뒤집으세요.'),('g9','very small, honest, afraid of the answer','…그럼, 저는요?'),('g8','relieved whisper, imitating a judge hammer','…탕.'),('g10','bright morning voice, playing judge for fun','피고인 아빠. 일어나세요.')])
R['duri3']=[('t1','seven year old girl playing a judge hammer, loud excited whisper','탕!'),('w1','seven year old girl playing a whole murmuring crowd all by herself, whispering quickly','웅성웅성, 웅성웅성웅성, 웅성웅성.'),('t2','seven year old girl playing a judge hammer, loud excited whisper','탕! 탕!')]; VOICE['duri3']=VOICE['duri']
for a in ('dino2','bear2','rabbit2','dad2','mom2','duri2'): VOICE[a]=VOICE[a[:-1]]
THROAT=1.16      # the child: a light Korean voice speaks slowly and is played back this much faster: smaller throat, higher pitch, normal tempo, native consonants
SPEED=dict(girl=.86,girl2=.86,girl3=.86,duri=.8,duri2=.8,duri3=.8)
SEEDS=dict(judge=(1,2,3),dino=(1,2,3),bear=(1,2,3),rabbit=(1,2,3),dad=(1,2,3),mom=(1,2,3),girl=(1,2,3),girl2=(1,2,3),girl3=(1,2),duri=(1,2,3,4),dino2=(1,2,3),bear2=(1,2,3),rabbit2=(1,2,3),dad2=(1,2,3),mom2=(1,2,3),duri2=(1,2,3,4),duri3=(1,2,3))
def script(role): return '\n\n'.join(f'[{d}] {t}' for _,d,t in R[role])
def take(role,seed): return tts(script(role),VOICE[role],f'{role}_{seed}',seed=seed,stability=.5,speed=SPEED.get(role,1.))
def pcm(p,sr=SR): return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy()
def heard(p):
    """transcription with word times, cached beside the take"""
    c=p[:-4]+'.stt.json'; m=json.load(open(p[:-4]+'.json')).get('text',''); 
    if not os.path.exists(c) or os.path.getmtime(c)<os.path.getmtime(p): json.dump(stt(p),open(c,'w'),ensure_ascii=False)
    return json.load(open(c))
K=lambda t:re.sub(r'[^가-힣0-9]','',t)
def level(x,sr,hop=.005):
    n=int(sr*hop); m=len(x)//n; return np.sqrt((x[:m*n].reshape(m,n)**2).mean(1)+1e-12)
def cut(role,seed):
    """-> {id:(samples, understood text)}: lines are separated at the longest silence between the last word of one line and the first word of the next"""
    p=take(role,seed); x=pcm(p); W=[w for w in heard(p)['words'] if w['type']=='word' and K(w['text'])]; L=[(i,t) for i,_,t in R[role]]; want=[len(K(t)) for _,t in L]
    # best split of the heard words into the lines: smallest total spelling distance (dynamic programming)
    from functools import lru_cache
    H=[K(w['text']) for w in W]
    def dist(a,b):
        d=list(range(len(b)+1))
        for i,ca in enumerate(a,1):
            q=d[0]; d[0]=i
            for j,cb in enumerate(b,1): q,d[j]=d[j],min(d[j]+1,d[j-1]+1,q+(ca!=cb))
        return d[-1]
    @lru_cache(None)
    def go(l,k):
        if l==len(L): return (0,()) if k==len(H) else (1e9,())
        best=(1e9,())
        for e in range(k,min(len(H),k+14)+1):
            c,r=go(l+1,e); c+=dist(''.join(H[k:e]),K(L[l][1]))+(0 if e>k else 5)
            if c<best[0]: best=(c,(e,)+r)
        return best
    E=go(0,0)[1]; e=level(x,SR); h=.005; th=max(.004,.03*np.percentile(e,97)); quiet=e<th; B=[]; k=0
    for q in E: B.append((W[k]['start'],W[q-1]['end'],' '.join(w['text'] for w in W[k:q])) if q>k else None); k=q
    def gap(t0,t1):
        i0,i1=max(0,int(t0/h)),min(len(e),int(t1/h)+1); best=(0,(t0+t1)/2,(t0+t1)/2); a=i0
        while a<i1:
            if quiet[a]:
                b=a
                while b<i1 and quiet[b]: b+=1
                if b-a>best[0]: best=(b-a,a*h,b*h)
                a=b
            else: a+=1
        return best[1:]
    out={}; ed=[(0.,0.)]
    for a,b in zip(B[:-1],B[1:]): ed.append(gap(a[1]-.25,b[0]+.25) if a and b else ((a or b or (0,0))[1],)*2)
    ed.append((len(x)/SR,)*2)
    for n,(id_,t) in enumerate(L): lo=max(ed[n][0],ed[n][1]-.12) if n else 0; hi=min(ed[n+1][1],ed[n+1][0]+.35); out[id_]=(x[int(lo*SR):int(hi*SR)],B[n][2] if B[n] else '')
    return out
def trim(x,sr=SR,db=-20.,pre=.03,post=.14):
    """gentle high-pass, cut the silence, level the speech, soft ends"""
    from scipy.signal import butter,sosfiltfilt
    x=sosfiltfilt(butter(2,65,'hp',fs=sr,output='sos'),x); e=level(x,sr); th=max(.0015,.02*np.percentile(e,97)); on=np.nonzero(e>th)[0]; i0=max(0,int((on[0]*.005-pre)*sr)); i1=min(len(x),int((on[-1]*.005+post)*sr)); x=x[i0:i1]; e=level(x,sr); r=np.sqrt((e[e>.12*e.max()]**2).mean()); x=x*10**(db/20)/r; n,m=int(.012*sr),int(.06*sr); x[:n]*=np.linspace(0,1,n); x[-m:]*=np.linspace(1,0,m); return x
def dehiss(x,sr=SR,over=2.2,floor=.06):
    """take the steady hiss of a voice recording away (plain spectral subtraction; the noise is learned from the quietest frames)"""
    n,h=2048,512; w=np.sqrt(np.hanning(n+1)[:-1]); p=np.pad(x,(n,n)); I=range(0,len(p)-n,h); F=np.array([np.fft.rfft(p[i:i+n]*w) for i in I]); M=np.abs(F); e=M.sum(1); q=M[(e<=np.percentile(e[2:-3],16))&(e>1e-4)]
    if len(q)<3: return x
    N=q.mean(0); N=np.convolve(N,np.ones(9)/9,'same'); G=np.clip(1-over*N/np.maximum(M,1e-9),floor,1); k=np.array([.25,.5,.25]); G=np.apply_along_axis(lambda c:np.convolve(c,k,'same'),0,G); G=np.apply_along_axis(lambda c:np.convolve(c,k,'same'),1,G); y=np.zeros(len(p)); z=np.zeros(len(p))
    for j,i in enumerate(I): y[i:i+n]+=np.fft.irfft(F[j]*G[j])*w; z[i:i+n]+=w*w
    return (y/np.maximum(z,1e-3))[n:-n].astype(np.float32)
def table(roles):
    import parselmouth
    J=[(r,s) for r in roles for s in SEEDS[r]]; each([lambda a=a:heard(take(*a)) for a in J],3)
    for r in roles:
        C={s:cut(r,s) for s in SEEDS[r]}
        for id_,_,t in R[r]:
            print(id_,t)
            for s in SEEDS[r]:
                x,h=C[s][id_]
                if len(x)<4000: print(f'   {s}: ---- {h}'); continue
                x=trim(x); f=parselmouth.Sound(x.astype(np.float64),SR).to_pitch(None,55 if r in('judge','dino','bear','dad','rabbit') else 120,600).selected_array['frequency']; v=f[f>0]; e=level(x,SR); print(f"   {s}: {len(x)/SR:4.2f}s pitch {np.median(v) if len(v) else 0:3.0f} ({np.percentile(v,10) if len(v) else 0:3.0f}-{np.percentile(v,90) if len(v) else 0:3.0f}) voiced {len(v)/len(f)*100:2.0f}% {'' if K(h)==K(t).replace('일호','1호') or K(h)==K(t) else '≠ '}{h}")
def faster(x,k=THROAT):
    """play back k times faster (pitch, throat and tempo together)"""
    from scipy.signal import resample_poly; from fractions import Fraction; f=Fraction(1/k).limit_denominator(100); return resample_poly(x,f.numerator,f.denominator).astype(np.float32)
def shadow(x,name,voice='girl',k=THROAT):
    """the child inside a grown-up voice: same words, same breath, same timing (stretched, voice changer, played back faster)"""
    import soundfile as sf; p=f'{V}/{name}_src.wav'; q=p[:-4]+'0.wav'; sf.write(q,np.clip(x,-1,1),SR,subtype='PCM_16'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',q,'-af',f'rubberband=tempo={1/k:.5f}:pitchq=quality',p],check=True); return faster(pcm(change(p,VOICE[voice],f'{V}/{name}_sh.mp3')),k)
def kidtable(roles=('girl','girl2','girl3')):
    import parselmouth,soundfile as sf
    def go(r,s):
        C=cut(r,s); o=[]
        for id_,_,t in R[r]:
            x,h=C[id_]
            if len(x)<4000: continue
            y=trim(faster(x,1.22 if r[:4]=='duri' else THROAT)); q=f'{V}/{r}{s}_{id_}_kid.wav'; sf.write(q,y,SR,subtype='PCM_16'); c=q[:-4]+'.stt.json'
            if not os.path.exists(c): json.dump(stt(q),open(c,'w'),ensure_ascii=False)
            h=json.load(open(c))['text']; f=parselmouth.Sound(y.astype(np.float64),SR).to_pitch(None,120,700).selected_array['frequency']; v=f[f>0]; o.append((id_,r,s,len(y)/SR,np.median(v) if len(v) else 0,np.percentile(v,10) if len(v) else 0,np.percentile(v,90) if len(v) else 0,len(v)/len(f)*100,'' if K(h)==K(t) else '≠ ',h))
        return o
    A=sum(each([lambda a=a:go(*a) for a in [(r,s) for r in roles for s in SEEDS[r]]],3),[])
    for a in sorted(A,key=lambda a:(int(a[0][1:]),a[1],a[2])): print('%-4s %-5s %d %4.2fs pitch %3.0f (%3.0f-%3.0f) voiced %2.0f%% %s%s'%a)
# ---------------------------------------------------------------- the choice (line of the film -> role, take, line of that take)
PICK=dict(j1=('judge',1,'j1'),j2=('judge',1,'j2'),j3=('judge',2,'j3'),b1=('bear',1,'b1'),b2=('bear',2,'b2'),b3=('bear2',3,'b3'),b5=('bear2',1,'b5'),
 p1=('dino',1,'p1'),p2=('dino',2,'p2'),p4=('dino2',2,'p4'),p5=('dino',1,'p5'),p6=('dino2',3,'p6'),p7=('dino2',2,'p7'),p9=('dino2',3,'p9'),
 r1=('rabbit2',1,'r1'),r2=('rabbit2',1,'r2'),r3=('rabbit2',3,'r3'),r4=('rabbit2',2,'r4'),r5=('rabbit',1,'r5'),
 f1=('objection',),f2=('dad2',1,'f2'),f3=('dad2',2,'f3'),f4=('dad2',3,'f4'),f6=('dad2',3,'f6'),f7=('dad2',1,'f7'),m1=('mom2',2,'m1'),m2=('mom2',3,'m2'),m3=('mom2',3,'m3'),m5=('mom2',2,'m5'),
 g1=('duri2',4,'g1'),g2=('duri2',1,'g2'),g4=('duri2',2,'g4'),g5=('girl',2,'g5'),g6=('duri2',1,'g6'),g7=('duri2',3,'g7'),g8=('duri2',1,'g8'),g9=('duri2',4,'g9'),g10=('duri2',4,'g10'),g11=('duri2',2,'g11'),t1=('duri3',2,'t1'),w1=('duri3',1,'w1'),w2=('duri3',2,'w1'),w3=('duri3',3,'w1'))
TOYS=[k for k in PICK if k[0] in 'jpbr']      # everything she says for her toys
CHILD=1.22
def splice(x,cuts,xf=.018):
    """take the stretches [a,b] (seconds) out of x with equal-power crossfades"""
    n=int(xf*SR); o=x[:0]; k=0
    for a,b in cuts+[(len(x)/SR,None)]:
        s=x[k:int(a*SR)+(n if b else 0)].copy()
        if len(o): w=np.linspace(0,np.pi/2,n); o[-n:]=o[-n:]*np.cos(w)+s[:n]*np.sin(w); o=np.concatenate([o,s[n:]])
        else: o=s
        if b: k=int(b*SR)
    return o
def choice(k):
    q=PICK[k]
    if q[0]=='objection':       # the first words of the film that are not hers. Spelled apart so that both syllables are said clearly, then the little gap between them is closed
        x=trim(pcm(tts('[quiet, firm, voice rough from holding back tears, slowly] 이 의… 있습니다.',VOICE['dad'],'f1_e_2',seed=2,stability=.5,speed=.92))); return splice(x,[(.35,.52)])
    x=cut(q[0],q[1])[q[2]][0]
    if k=='r3': x=splice(trim(x),[(.64,.84),(2.20,2.78),(3.80,4.12)])       # pauses a little shorter
    if k=='r4': x=splice(trim(x),[(.86,1.22)])
    x=dehiss(x) if q[0][:3]=='mom' else x; return trim(faster(x,CHILD) if q[0][:4] in('duri','girl') else x)
AFTER=dict(r2=[(2.36,2.80)])      # taken out at the very end, of the voice and of its shadow alike: `재판장님 귀를요` in one breath, otherwise it sounds as if the judge were being called
def export(keys=None):
    import soundfile as sf
    M=json.load(open(OUT+'/lines.json')) if keys else {}
    def one(k):
        x=choice(k); sf.write(f'{OUT}/{k}.wav',x,SR,subtype='PCM_24'); r=dict(dur=len(x)/SR,take=list(PICK[k]))
        if k in TOYS: y=shadow(x,'pick_'+k,'duri',CHILD); y=y[:len(x)] if len(y)>=len(x) else np.pad(y,(0,len(x)-len(y))); sf.write(f'{OUT}/{k}_sh.wav',y,SR,subtype='PCM_24')
        c=f'{OUT}/{k}.stt.json'; q=stt(f'{OUT}/{k}.wav'); json.dump(q,open(c,'w'),ensure_ascii=False); r['words']=[(w['text'],round(w['start'],3),round(w['end'],3)) for w in q['words'] if w['type']=='word']
        if k in AFTER:
            for f in (k,k+'_sh'):
                if os.path.exists(f'{OUT}/{f}.wav'): sf.write(f'{OUT}/{f}.wav',splice(sf.read(f'{OUT}/{f}.wav',dtype='float32')[0],AFTER[k]),SR,subtype='PCM_24')
            shift=lambda t:round(t-sum(b-a for a,b in AFTER[k] if t>=b),3); r['words']=[(w,shift(a),shift(b)) for w,a,b in r['words']]; r['dur']=len(sf.read(f'{OUT}/{k}.wav')[0])/SR
        return k,r
    for k,r in each([lambda k=k:one(k) for k in (keys or PICK)],3): M[k]=r
    json.dump(M,open(OUT+'/lines.json','w'),ensure_ascii=False,indent=1)
    for k,r in M.items():
        if not keys or k in keys: print(f"{k:4s} {r['dur']:5.2f}  "+' '.join(f'{w}@{a:.2f}-{b:.2f}' for w,a,b in r['words']))
if __name__=='__main__':
    c=sys.argv[1]; A=sys.argv[2:] or list(R)
    if c=='takes': J=[(r,s) for r in A for s in SEEDS[r]]; print(each([lambda a=a:take(*a) for a in J],3))
    if c=='table': table(A)
    if c=='kid': kidtable(A if sys.argv[2:] else ('girl','girl2','girl3'))
    if c=='export': export(sys.argv[2:])
