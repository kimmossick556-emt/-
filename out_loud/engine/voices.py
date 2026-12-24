"""All spoken lines. Each group is one request (short lines on their own come out unstable), several takes; the cut points come from the timestamps."""
import sys,os,json,subprocess,re,warnings; warnings.filterwarnings('ignore')
from eleven import *; import numpy as np, soundfile as sf
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=ROOT+'/audio/voice'; os.makedirs(OUT,exist_ok=True)
WIFE='4ZyQg1IsuTfM0CGpUQN0'; HUSB='PLfpgtLkFW07fDYbUiRJ'
# group: (voice, settings, [(id, tag, spoken text, clean text)])
G={
'narrA':(WIFE,dict(stability=.5,speed=.95),[('n1','[quietly, fond, a little amused]','당신은 참, 시끄러운 사람이었어요.'),('n2','[quietly, wry]','창피해서, 난 늘 두 걸음 뒤에서 걸었고요.'),('n3','[quietly, matter-of-fact]','귀가 어두워서, 뭐든 소리쳐 읽었지요.')]),
'narrB':(WIFE,dict(stability=.5,speed=.92),[('n4','[almost whispering, confessing a secret]','실은 나… 글자를, 몰랐어요.'),('n5','[quietly, plain]','은행 가는 날이면, 멀쩡한 손에 붕대를 감았지요.'),('n6','[quietly, regretful]','당신한테도, 끝까지 말 못 했어요.')]),
'narrC':(WIFE,dict(stability=.5,speed=.9),[('n7','[quietly, empty, tired]','당신 가고 나니까… 세상이 참, 조용합디다.'),('n8','[quietly, wondering]','봉투에 적힌 석 자가, 내 도장하고 똑같이 생겼습디다.'),('n9','[quietly, firm]','당신 편지를, 남의 목소리로 듣기는 싫어서.')]),
'narrD':(WIFE,dict(stability=.5,speed=.95),[('n10','[wry, smiling]','낫 놓고 기역 자도 모른다더니… 평생 쥐고 산 게, 기역이었네.'),('n11','[quietly, delighted]','미음은 우리 집 창문. 이응은 보름달.'),('n12','[tender]','그리고 히읗… 모자 쓴 당신.'),('n13','[tender, moved]','내 이름 끝에, 당신이 서 있었네요.'),('n14','[wry, tired, smiling]','당신 편지 한 장 읽는 데, 꼬박 일 년이 걸렸네요.')]),
'narrE':(WIFE,dict(stability=.5,speed=.92),[('n15','[tender, smiling]','여보. 이제 나도, 시끄럽지요?')]),
'readA':(WIFE,dict(stability=.5,speed=.85),[('w2','[sounding out letters slowly, quiet wonder]','김… 영… 희.'),('w3','[whispering to herself]','약… 국. …맞네.')]),
'readB':(WIFE,dict(stability=.5,speed=.82),[('w4','[reading aloud slowly like a beginner, halting]','영희… 씨. 천천히… 읽어요. 나는 이제… 바쁠 일이, 없으니. [chuckles softly]')]),
'scold':(WIFE,dict(stability=.4,speed=1.0),[('w1','[hushed, scolding]','쉿! 조용히 좀 해요.')]),
'shoutW':(WIFE,dict(stability=.35,speed=.95),[('w5','[shouting loudly, calling out]','행! 복! 약! 국!'),('w6','[shouting loudly, calling out]','일 번, 기차역! 이 번, 시장! 삼 번, 은행!'),('w7','[loud, playful, pretending to be hard of hearing]','뭐라고요? 내가, 귀가 어두워서!')]),
'cardW':(WIFE,dict(stability=.4,speed=.95),[('w8','[warm, proud, reading a title aloud]','시끄러운, 당신.'),('w9','[loudly reading a notice aloud, cheerful and proud]','이 영상은! 생성형 에이아이 기반으로, 만들어졌습니다!')]),
'shoutH':(HUSB,dict(stability=.35,speed=.95),[('h1','[shouting cheerfully, calling out like a market vendor]','행! 복! 약! 국!'),('h2','[shouting]','여탕!'),('h4','[shouting]','식후 삼십 분!'),('h5','[shouting]','머리 조심!'),('h6','[groans in pain, comic]','어이쿠.')]),
'whatH':(HUSB,dict(stability=.4,speed=1.0),[('h3','[loud, hard of hearing]','뭐라고?')]),
'clerk':('MFPZMOdyY0sKtTfqb1fx',dict(stability=.5,speed=1.05),[('c1','[kind, bright bank teller]','어머, 손 다치셨네요. 제가 써 드릴게요.'),('c2','[surprised, sympathetic]','어머, 또 다치셨네요.'),('c3','[kind, gentle]','제가 읽어 드릴까요?')]),
'teach':('UmVsCJauYwXB4cGF0OlH',dict(stability=.5,speed=.95),[('t1','[warm teacher in a classroom]','자, 기역!')]),
'gran1':('qNaZx6wRiQJf4VSKTneI',dict(stability=.5,speed=.95),[('g1','[old woman in a classroom, reading letters aloud, loud and earnest]','기역!'),('x1','','니은! 디귿! 리을!')]),
'gran2':('ZjAPD4f11zlnEnZpKDgo',dict(stability=.5,speed=.92),[('g2','[old woman in a classroom, reading letters aloud, loud and earnest]','기역!'),('x2','','니은! 디귿! 리을!')]),
'gran3':('aIyfYczcAioGTbdEA7R1',dict(stability=.5,speed=.95),[('g3','[old woman in a classroom, reading letters aloud, loud and earnest]','기역!'),('x3','','니은! 디귿! 리을!')]),
'gran4':('SrkN8J8D7m8bAtmS0uiq',dict(stability=.5,speed=.92),[('g4','[old woman in a classroom, reading letters aloud, loud and earnest]','기역!'),('x4','','니은! 디귿! 리을!')]),
'neigh':('qNaZx6wRiQJf4VSKTneI',dict(stability=.5,speed=.9),[('x5','[shy old woman, small voice]','아이고, 삼 번이구나.'),('o1','[shy, quiet, grateful]','저… 고맙습니다.')]),
'signH':(HUSB,dict(stability=.35,speed=1.0),[('h7','[old man shouting cheerfully, reading shop signs aloud]','두부!'),('h8','[shouting]','쌀!'),('h9','[shouting]','국밥!')]),
'lett3':(HUSB,dict(stability=.5,speed=.8),[('l3','[very softly, slowly, tender, smiling]','많이… 시끄러웠지요?')]),
'lettH':(HUSB,dict(stability=.5,speed=.9),[('l1','[softly, warm, amused]','은행 갈 때마다, 다친 손이 바뀝디다.'),('l2','[softly, tender, a little shy]','안다고는 말 못 하고… 나도, 멀쩡한 귀로 귀먹은 척했소.')]),
}
import parselmouth
from parselmouth.praat import call
def wav(p): 
    w=p[:-4]+'.wav'; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-ac','1','-ar','48000',w],check=True); return w
def norm(s): return re.sub(r'\[[^\]]*\]|[^가-힣0-9]','',s)
def env(x,sr,hop=.005):
    n=int(hop*sr); m=len(x)//n; return np.sqrt((x[:m*n].reshape(m,n)**2).mean(1)),hop
def cut(group,take):
    """-> {id:(samples, sr, char times)}. Lines are separated at the real silences (the alignment runs late on the first word after a style tag)."""
    v,st,L=G[group]; text='\n\n'.join(f'{t} {s}' for _,t,s in L); p=tts(text,v,f'{group}_{take}',seed=100+take,**st); d=json.load(open(p[:-4]+'.json')); al=d['al']; ch=al['characters']; a=al['character_start_times_seconds']; b=al['character_end_times_seconds']; x,sr=sf.read(wav(p)); full=''.join(ch); pos=0; res={}; sp=[]
    for id_,tag,s in L:
        k=full.index(s,pos); pos=k+len(s); I=[j for j in range(k,pos) if re.match(r'[가-힣0-9]',full[j])]
        if '[' in s: I=[j for j in I if full.rfind('[',k,j)<=full.rfind(']',k,j)]
        sp.append((id_,s,I))
    e,h=env(x,sr); e=np.convolve(e,np.ones(5)/5,'same'); th=max(.006,.035*np.percentile(e,97)); quiet=e<th
    def silence(t0,t1):
        """longest quiet stretch between two times"""
        i0,i1=max(0,int(t0/h)),min(len(e),int(t1/h)+1); best=(0,None); k=i0
        while k<i1:
            if quiet[k]:
                j=k
                while j<i1 and quiet[j]: j+=1
                if j-k>best[0]: best=(j-k,(k*h,j*h))
                k=j
            else: k+=1
        return best[1]
    edges=[(0.,0.)]
    for (_,_,I),(_,_,J) in zip(sp[:-1],sp[1:]): q=silence(a[I[-1]]+.05,a[J[0]]+.12) or (b[I[-1]],a[J[0]]); edges.append(q)
    edges.append((len(x)/sr,len(x)/sr))
    for i,(id_,s,I) in enumerate(sp):
        lo=max(edges[i][0]+.02,edges[i][1]-.10) if i else 0.; hi=min(edges[i+1][0]+.30,edges[i+1][1]-.02) if i+1<len(sp) else len(x)/sr; lo=min(lo,hi-.05)
        k0=int(lo/h); on=next((k for k in range(k0,min(len(e),int(hi/h))) if e[k]>th),k0)*h; T=[a[j] for j in I]; m=1
        while m<len(T) and T[m]-T[m-1]<.05: m+=1   # squeezed first word: spread it from the real onset to the next trusted time
        if m<len(T) and on<T[m]: T[:m]=[on+(T[m]-on)*q/m for q in range(m)]
        else: T[0]=min(T[0],on) if m<len(T) else on
        if m>=len(T) and len(T)>1:   # nothing trustworthy at all: even syllables over the voiced part
            off=max((k for k in range(k0,min(len(e),int(hi/h))) if e[k]>th),default=k0)*h; T=[on+(off-on)*q/len(T) for q in range(len(T))]
        E=T[1:]+[max(T[-1]+.12,b[I[-1]])]; res[id_]=(x[int(lo*sr):int(hi*sr)].copy(),sr,[(full[j],t-lo,min(u,t+.6)-lo) for j,t,u in zip(I,T,E)],s)
    return res,p
PICK=dict(narrA=0,narrB=0,narrC=0,narrD=0,narrE=0,readA=0,readB=0,scold=1,shoutW=1,cardW=1,shoutH=1,whatH=0,lettH=1,clerk=0,teach=0,gran1=0,gran2=0,gran3=0,gran4=0,neigh=0,lett3=0,signH=0)
PICK1=dict(w2=0,w7=0)   # single lines taken from another take
def finish(x,sr,db=-20.):
    """trim, gentle high-pass, level to a common loudness, soft ends"""
    from scipy.signal import butter,sosfiltfilt
    x=sosfiltfilt(butter(2,75,'hp',fs=sr,output='sos'),x); e=np.convolve(np.abs(x),np.ones(480)/480,'same'); on=np.nonzero(e>.008)[0]; i0=max(0,on[0]-int(.03*sr)); i1=min(len(x),on[-1]+int(.12*sr)); x=x[i0:i1]; k=e[i0:i1]>.02; r=np.sqrt((x[k]**2).mean()); x=x*10**(db/20)/r; n=int(.012*sr); x[:n]*=np.linspace(0,1,n); m=int(.06*sr); x[-m:]*=np.linspace(1,0,m); return x,i0/sr
# syllable times measured in the spectrogram of the finished clips. The alignment of the voice service was up to 1 s late here (a drawn-out or whispered syllable, a pause it did not notice), and mouths, letters and lamps follow this table
FIXED=dict(h2=[(.027,.20),(.27,.79)],                                                                                     # 여탕
 h4=[(.03,.27),(.28,.58),(.61,.79),(.80,.97),(1.00,1.35)],                                                   # 식후 삼십 분
 w7=[(.03,.22),(.22,.38),(.39,.49),(.49,.95),(.95,1.17),(1.18,1.42),(1.65,1.80),(1.82,2.03),(2.03,2.16),(2.17,2.28),(2.28,2.46),(2.47,3.35)],      # 뭐라고요 내가 귀가 어두워서
 o1=[(.00,.03),(.03,.17),(.18,.33),(.34,.55),(.56,.70),(.71,.90)],                                                      # (저) 고맙습니다: the first word is swallowed
 l3=[(.03,.26),(.27,.95),(1.58,1.68),(1.69,1.77),(1.77,1.85),(1.85,2.09),(2.09,2.17),(2.17,2.29)],                      # 많이 시끄러웠지요
 n15=[(.05,.22),(.23,.70),(.89,.98),(.99,1.13),(1.14,1.30),(1.33,1.75),(1.98,2.10),(2.12,2.21),(2.22,2.41),(2.46,2.52),(2.53,2.79)])     # 여보 이제 나도 시끄럽지요
def corrected(info):
    for k,m in FIXED.items(): c=info[k]['chars']; assert len(c)==len(m),k; info[k]['chars']=[(q[0],a,b) for q,(a,b) in zip(c,m)]
    return info
def export():
    info={}
    for g,t in PICK.items():
        for id_ in [l[0] for l in G[g][2] if l[0][0]!='x' and g!='signH']:
            res,_=cut(g,PICK1.get(id_,t)); x,sr,c,s=res[id_]; x,off=finish(x,sr); sf.write(f'{OUT}/{id_}.wav',x.astype(np.float32),sr,subtype='PCM_16'); info[id_]=dict(text=re.sub(r'\s*\[[^\]]*\]','',s),dur=round(len(x)/sr,3),chars=[(a,round(max(0,b-off),3),round(e-off,3)) for a,b,e in c])
    # the three shop signs he reads while walking: one clip, syllables timed by the pauses
    p=tts('\n\n'.join(f'{t} {q}' for _,t,q in G['signH'][2]),G['signH'][0],'signH_0',seed=100,**G['signH'][1]); x,sr=sf.read(wav(p)); x,_=finish(x,sr); e,h=env(x,sr); e=np.convolve(e,np.ones(7)/7,'same'); on=e>.05*e.max(); seg=[]; k=0
    while k<len(on):
        if on[k]:
            j=k
            while j<len(on) and on[j]: j+=1
            if seg and k*h-seg[-1][1]<.10: seg[-1]=(seg[-1][0],j*h)
            else: seg.append((k*h,j*h))
            k=j
        else: k+=1
    seg=sorted(sorted(seg,key=lambda q:q[0]-q[1])[:3]); print('signs',seg); ch=[('두',seg[0][0]),('부',(seg[0][0]*.55+seg[0][1]*.45)),('쌀',seg[1][0]),('국',seg[2][0]),('밥',seg[2][0]*.55+seg[2][1]*.45)]; sf.write(f'{OUT}/h7.wav',x.astype(np.float32),sr,subtype='PCM_16'); info['h7']=dict(text='두부! 쌀! 국밥!',dur=round(len(x)/sr,3),chars=[(a,round(b,3),round(b+.25,3)) for a,b in ch])
    # her name, syllable by syllable: shorten the first long pause
    x,sr=sf.read(f'{OUT}/w2.wav'); i=info['w2']; c=i['chars']; cutlen=max(0,c[1][1]-1.9); m=c[1][1]-.35; a_,b_=int((m-cutlen)*sr),int(m*sr); f=int(.03*sr); y=np.concatenate([x[:a_],x[a_:a_+f]*np.linspace(1,0,f)+x[b_:b_+f]*np.linspace(0,1,f),x[b_+f:]]); sf.write(f'{OUT}/w2.wav',y.astype(np.float32),sr,subtype='PCM_16'); i['dur']=round(len(y)/sr,3); i['chars']=[c[0]]+[(q,round(a-cutlen,3),round(b-cutlen,3)) for q,a,b in c[1:]]
    # the call that breaks off: only three syllables
    x,sr=sf.read(f'{OUT}/h1.wav'); i=info['h1']; n=int((i['chars'][3][1]-.05)*sr); y=x[:n].copy(); f=int(.05*sr); y[-f:]*=np.linspace(1,0,f); sf.write(f'{OUT}/h1x.wav',y.astype(np.float32),sr,subtype='PCM_16'); info['h1x']=dict(text='행! 복! 약!',dur=round(n/sr,3),chars=i['chars'][:3])
    json.dump(corrected(info),open(OUT+'/lines.json','w'),ensure_ascii=False,indent=0); return info
def analyse(x,sr):
    s=parselmouth.Sound(x,sr); f=s.to_pitch(None,75,600).selected_array['frequency']; f=f[f>0]; r=20*np.log10(np.sqrt((x**2).mean())+1e-9); return dict(dur=round(len(x)/sr,2),f0=int(np.median(f)) if len(f) else 0,rms=round(r,1),peak=round(float(abs(x).max()),2))
if __name__=='__main__':
    if sys.argv[1:]==['export']:
        for k,v in export().items(): print(k,v['dur'],v['text'],' '.join(f'{a}{b:.2f}' for a,b,_ in v['chars'])[:150])
        sys.exit()
    takes=int(sys.argv[1]) if len(sys.argv)>1 else 3; names=sys.argv[2:] or list(G)
    jobs=[(g,t) for g in names for t in range(takes)]; R=each([lambda j=j:(j,cut(*j)) for j in jobs],2); T=each([lambda r=r:stt(r[1][1]) for r in R],3); rep=[]
    for ((g,t),(res,p)),tr in zip(R,T):
        want=norm(' '.join(s for _,_,s in G[g][2])); got=norm(tr['text']); import difflib; sc=difflib.SequenceMatcher(None,want,got).ratio(); print(f'{g}#{t} match {sc:.2f} | {tr["text"]}')
        for id_,(x,sr,c,s) in res.items(): print('    ',id_,analyse(x,sr))
        rep.append(dict(g=g,t=t,score=sc,text=tr['text']))
    json.dump(rep,open(V+'/report.json','w'),ensure_ascii=False,indent=1)
