"""voices.py - all speech of the film: ElevenLabs voices (model eleven_v3), 3-8 takes of every line, one line per call so that no word wanders into the next line; chosen by measurement (PICK).
python voices.py              the chosen takes, cut, cleaned -> audio/voice/NN_who.wav (48 kHz) + audio/lines.json (exact start and end in film seconds)"""
import sys,os,json; import numpy as np,soundfile as sf; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); from eleven import *; import timeline as TL
from scipy.signal import butter,sosfilt,sosfiltfilt,firwin2,oaconvolve
OUT=ROOT+'/audio/voice'; os.makedirs(OUT,exist_ok=True); SR=48000
VOICE=dict(client='Hc7qM4QKH7n9dkwIFGT2',director='5TDyOtad19MynWoLlAAX',friend='2yNXOIO2Ytr6o8D3ZsRC',perm='l8LvKdZAWSv8LAgdmF9j',elder='UUeYkdN1qaI7Ihjcb3zW',rider='Lg25ckkY3fUgahqDoAud',voice='uTGI3cl5519fe5l09SmZ')
# one entry per line of timeline.LINES: words with direction, speed, seed of the chosen take | from, to in the take | pauses [from,to,what is left] | tempo | start in the film | parts for the subtitles (time in the take)
PICK=[
 ('[warm, polite, trailing off] 좋은데요…',1.,1,(0.,.86),[],1.,1.10),
 ('[sincerely searching for the right word, natural] 바다가 좀… 너무 바다 같아서요.',1.18,2,(.17,3.27),[(1.36,1.86,.24)],1.13,2.95),
 ('[calm, dry, businesslike] 네. 배는 그대로 두고, 바다만.',1.08,3,(.09,2.12),[],1.09,5.90),
 ('[delighted, chatty, quick] 초록 좋다. 살짝만 더… 높은 느낌으로 안 될까요?',1.2,1,(.02,3.76),[],1.17,8.50),
 ('[old man, dreamy, natural] 왜, 그… 공기 좋은 데 있잖아요.',1.2,4,(.17,3.12),[],1.03,12.80),
 ('[friendly, curious] 더 올라가도 될 것 같은데요?',1.05,2,(.15,1.68),[],1.,18.45),
 ('[whispers, worried] 감독님, 배가… 산으로 가는데요.',1.,1,(.05,3.36),[(.70,1.24,.44),(1.80,2.34,.50)],1.11,21.64),
 ('[very quiet, to herself, surprised] …좋은데?',1.,3,(.27,1.16),[],1.,25.18),
 ('[surprised, hushed] 네? … 네?',1.,1,(2.19,2.66),[],1.,26.12),
 ('[quiet, firm, slight smile] 더 가 보자.',1.,3,(.09,.86),[],1.,26.80),
 ('[careful, apologetic, natural] 근데… 처음 게 나은 것 같기도 하고요.',1.18,2,(.04,3.12),[(.98,1.50,.26)],1.08,43.08),
 ('[flat, calm] 네. … 네. … 네.',1.,1,(2.21,2.80),[],1.,47.25),
 ('[small voice, honest] …아, 산이 낫네요.',1.,1,(.09,1.80),[],1.05,49.50),
 ('[flat, calm] 네. … 네. … 네.',1.,1,(3.05,3.50),[],1.,51.27),
 ('[close, quiet, warm, natural] 배가 산으로 가도… 정상입니다.',.95,1,(.05,2.62),[(1.16,1.88,.33)],.94,52.47),      # the word for summit (and for all right) falls on the dip of the oar at 54.0
 ('[old man, close to the microphone, dry, warm, sure] 뉴테이크.',1.,2,(.15,.96),[],1.,56.65)]
# words that are read only when they are said: pieces of the line, and where (seconds after its start) the quiet before the piece lies
PARTS={1:[('바다가 좀…',None),(' 너무 바다 같아서요.',(.70,1.45))],3:[('초록 좋다.',None),('살짝만 더… 높은 느낌으로 안 될까요?',(.55,1.25))],6:[('감독님,',None),(' 배가…',(.55,1.15)),(' 산으로 가는데요.',1.93)],10:[('근데…',None),(' 처음 게 나은 것 같기도 하고요.',(.45,1.30))],14:[('배가 산으로 가도,',None),(' 정상입니다.',(1.0,1.65))]}
HUSH={6:(1.50,1.97,.35)}      # line: from, to in the finished line, gain: the breath between the words must not sound like one more syllable
def pcm(p): return np.frombuffer(open(p,'rb').read(),np.int16).astype(np.float32)/32768
def take(i): t,sp,s=PICK[i][:3]; return pcm(tts(t,VOICE[TL.LINES[i][0]],seed=s,speed=sp,fmt='pcm_48000'))
def level(x,h=240): m=len(x)//h; return np.sqrt((x[:m*h].reshape(m,h)**2).mean(1)+1e-14)
def dehiss(x,over=2.,floor=.08):
    """steady hiss away: plain spectral subtraction, the noise is learned from the quietest frames that are not digital zero"""
    n,h=2048,512; w=np.sqrt(np.hanning(n+1)[:-1]); p=np.pad(x,(n,n)); I=range(0,len(p)-n,h); F=np.array([np.fft.rfft(p[i:i+n]*w) for i in I]); M=np.abs(F); e=M.sum(1); ok=e>1e-3*np.percentile(e,95); q=M[ok&(e<=np.percentile(e[ok],10))]
    if len(q)<2: return x
    N=np.convolve(q.mean(0),np.ones(9)/9,'same'); G=np.clip(1-over*N/np.maximum(M,1e-9),floor,1); k=np.array([.25,.5,.25]); G=np.apply_along_axis(lambda c:np.convolve(c,k,'same'),0,G); G=np.apply_along_axis(lambda c:np.convolve(c,k,'same'),1,G); y=np.zeros(len(p)); z=np.zeros(len(p))
    for j,i in enumerate(I): y[i:i+n]+=np.fft.irfft(F[j]*G[j])*w; z[i:i+n]+=w*w
    return (y/np.maximum(z,1e-3))[n:-n].astype(np.float32)
def shorten(x,a,b,keep,xf=.02):
    """a pause a..b (seconds) becomes `keep` long; the joint lies in its quiet middle"""
    c=(b-a-keep)
    if c<=0: return x
    m=a+(b-a)*.5; i,j,n=int((m-c/2)*SR),int((m+c/2)*SR),int(xf*SR); w=np.linspace(0,np.pi/2,n); return np.concatenate([x[:i],x[i:i+n]*np.cos(w)+x[j-n:j]*np.sin(w),x[j:]]).astype(np.float32)
def quicker(x,k,lo,hi):
    """k times the tempo, same pitch: whole periods of the voice are left out (PSOLA)"""
    if abs(k-1)<.004: return x
    import parselmouth; from parselmouth.praat import call
    p=int(.05*SR); s=parselmouth.Sound(np.pad(x,p).astype(float),SR); m=call(s,'To Manipulation',.01,lo,hi); d=call(m,'Extract duration tier'); call(d,'Add point',.01,1/k); call([m,d],'Replace duration tier'); y=call(m,'Get resynthesis (overlap-add)').values[0]; q=int(p/k); return y[q:len(y)-q].astype(np.float32)
# mean spectrum of speech in third octaves (Byrne 1994), a little brighter: every voice is led half way to it, so all sit in the same film
TF=np.array([63,80,100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000.]); TS=np.array([38.6,43.5,54.4,57.7,56.8,60.2,60.3,59.,62.1,62.1,60.5,56.8,53.7,53.,52.,48.7,48.1,46.8,45.6,44.5,44.3,43.7,43.4,41.3,40.7])+np.interp(np.log2(TF),np.log2([63,1000,2000,3500,6000,16000]),[0,0,2,3,1,-1])
def tone(x,own,part=.6,top=8.):
    """one equaliser for all lines of a person (own: all of them together), so that she sounds like the same person everywhere"""
    n=4096; w=np.hanning(n); e=level(own); on=np.repeat(e>.12*np.percentile(e,97),240); y=own[:len(on)][on]; P=np.mean([np.abs(np.fft.rfft(y[i:i+n]*w))**2 for i in range(0,max(1,len(y)-n),n//2)],0) if len(y)>n+10 else np.abs(np.fft.rfft(y,n))**2; f=np.fft.rfftfreq(n,1/SR); L=np.array([10*np.log10(P[(f>=c/1.122)&(f<=c*1.122)].sum()+1e-12) for c in TF]); D=TS-L; D-=np.average(D,weights=((TF>200)&(TF<3000))); D=np.clip(D*part,-top,top); D=np.convolve(np.pad(D,2,'edge'),[.1,.2,.4,.2,.1],'valid'); D[TF<100]=np.minimum(D[TF<100],0); h=firwin2(2047,np.r_[0,TF,SR/2]/(SR/2),10**(np.r_[D[0],D,D[-1]]/20)); return oaconvolve(np.pad(x,(0,1023)),h)[1023:1023+len(x)].astype(np.float32)
def even(x,ratio=2.,at=8.,rel=130.):
    """loud syllables a little softer, soft ones a little louder; sharp s sounds held back"""
    def env(z,a,r):
        e=np.sqrt(np.convolve(z*z,np.ones(144)/144,'same')+1e-12)[::48]; o=np.empty(len(e)); q=e[0]; ka,kr=np.exp(-1/a),np.exp(-1/r)
        for i,v in enumerate(e): k=ka if v>q else kr; q=k*q+(1-k)*v; o[i]=q
        return np.interp(np.arange(len(z)),np.arange(len(o))*48,o)
    e=env(x,at,rel); r=np.sqrt((x[e>.2*e.max()]**2).mean()); g=(np.maximum(e,.10*r)/r)**(1/ratio-1); y=x*np.clip(g,.4,2.2); hi=sosfilt(butter(2,5200,'hp',fs=SR,output='sos'),y); eh=env(hi,1.,40.); lim=.20*r; return (y-hi*(1-np.minimum(1,(lim/np.maximum(eh,1e-9))**.7))).astype(np.float32)
def whisper(x,mix=.62):
    """the same mouth, but breath instead of the vocal cords (WORLD: spectrum kept, noise as the source), blended with the hushed original without its chest"""
    import pyworld as W; y=x.astype(np.float64); f,t=W.harvest(y,SR,f0_floor=60,f0_ceil=300); s=W.cheaptrick(y,f,t,SR); n=s.shape[1]; q=np.arange(n)/1.05; s=np.array([np.interp(q,np.arange(n),r) for r in s]); fr=np.arange(n)*SR/2/(n-1); s*=10**(np.interp(np.log2(np.maximum(fr,20)),np.log2([20,200,450,1200,3500,8000,20000]),[-40,-22,-7,0,3,0,-8])/10); a=np.ones_like(s)-1e-6; z=W.synthesize(np.zeros_like(f),np.ascontiguousarray(s),np.ascontiguousarray(a),SR)[:len(x)]; z=np.pad(z,(0,len(x)-len(z))); o=sosfiltfilt(butter(2,240,'hp',fs=SR,output='sos'),x); act=level(x)>.1*level(x).max(); r=lambda v:np.sqrt((v[:len(act)*240].reshape(-1,240)[act]**2).mean()); return (z/r(z)*mix+o/r(o)*(1-mix)).astype(np.float32)*r(x)
def top(x,db=-7.5):
    """single peaks (t, k, s) rounded off, a little ahead of time"""
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    c=10**(db/20); g=np.minimum(1,c/np.maximum(maximum_filter1d(np.abs(x),289),1e-9)); return (x*uniform_filter1d(-maximum_filter1d(-g,289),289)).astype(np.float32)
def ends(x,a=.008,b=.05): x=x.copy(); n,m=int(a*SR),int(b*SR); x[:n]*=np.sin(np.linspace(0,np.pi/2,n))**2; x[-m:]*=np.cos(np.linspace(0,np.pi/2,m))**2; return x
def loud(x,db=-20.): e=level(x); return x*10**(db/20)/np.sqrt((e[e>.14*np.percentile(e,98)]**2).mean())
RAW={}
def clean(i):
    """the words of line i, cut out of the take, without rumble and hiss, pauses and tempo as in the film"""
    if i in RAW: return RAW[i]
    who=TL.LINES[i][0]; t,sp,s,(a,b),P,k,_=PICK[i]; x=take(i); woman=who in('director','perm'); x=sosfiltfilt(butter(2,105 if woman else 72,'hp',fs=SR,output='sos'),x).astype(np.float32); x=dehiss(x)
    x=x[:int(b*SR)]
    for p in sorted(P,reverse=True): x=shorten(x,*p)
    x=x[int(a*SR):]; x=quicker(x,k,*((120,420) if woman else (65,330))); RAW[i]=loud(whisper(x) if i==6 else x); return RAW[i]
def make(i):
    """line i of the film, clean and dry, speech at -20 dB"""
    who=TL.LINES[i][0]; x=clean(i); own=x if i==6 else np.concatenate([clean(j) for j,l in enumerate(TL.LINES) if l[0]==who and j!=6]); x=tone(x,own,.45 if i==6 else .65); y=even(loud(x)) if i!=6 else loud(even(even(loud(x),3.,3.,70.),2.,3.,60.)); y=top(ends(loud(y)),-7.5 if i!=6 else -9.5)
    if i in HUSH: a,b,g=HUSH[i]; y*=np.interp(np.arange(len(y))/SR,[a,a+.03,b-.03,b],[1,g,g,1]).astype(np.float32)
    return y
def spoken(x,db=-30.): e=level(x); on=np.nonzero(e>np.percentile(e,97)*10**(db/20))[0]; return on[0]*.005,(on[-1]+1)*.005
def export():
    L=[]
    for i,(who,_,text,_) in enumerate(TL.LINES):
        x=make(i); a,b=spoken(x); t=PICK[i][6]; n=f'{i+1:02d}_{who}'; sf.write(f'{OUT}/{n}.wav',x,SR,subtype='PCM_24'); q=dict(who=who,text=text,start=round(t,3),end=round(t+b-a,3),file=f'voice/{n}.wav',at=round(t-a,4)); L.append(q)
        if i in PARTS:
            e=np.convolve(level(x),np.ones(5)/5,'same'); q['parts']=[]
            for w,z in PARTS[i]:
                if z is None or isinstance(z,float): q['parts'].append([w,round(t+(z or 0.),3)]); continue
                k0,k1=int((a+z[0])/.005),int((a+z[1])/.005); m=k0+int(np.argmin(e[k0:k1])); lo=max(e[m]*3,.10*np.percentile(e,97))
                while m<len(e)-1 and e[m]<lo: m+=1
                q['parts'].append([w,round(float(t+m*.005-a-.01),3)])      # where the voice rises again
        print(f'{n:12s} {q["start"]:6.2f} - {q["end"]:6.2f}  {b-a:4.2f} s  peak {20*np.log10(np.abs(x).max()):5.1f} dB',text,q.get('parts',''))
    json.dump(L,open(ROOT+'/audio/lines.json','w'),ensure_ascii=False,indent=1); return L
if __name__=='__main__': export()
