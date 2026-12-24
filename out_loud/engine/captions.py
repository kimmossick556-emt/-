"""captions.py - what is spoken, written at the bottom of the picture (spoken words are always readable). Makes the ASS file that is burned in and an SRT with every word."""
import os,json,re; import timeline
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); CACHE=os.environ.get('HANJI_CACHE',ROOT+'/build')
S,END=timeline.starts(); L=json.load(open(ROOT+'/audio/voice/lines.json')); D={n:d for n,d,_ in timeline.TL}
# '|' = new caption. Shouted words stand in the picture as orange letters and the last line of the letter is folded together syllable by syllable, so they get no caption (only the SRT has them).
CAP=dict(w4='영희… 씨.',n1='당신은 참 시끄러운 사람이었어요.',n2='창피해서, 난 늘 두 걸음 뒤에서 걸었고요.',w1='쉿! 조용히 좀 해요.',h3='뭐라고?',n3='귀가 어두워서, 뭐든 소리쳐 읽었지요.',h6='어이쿠.',n4='실은 나…|글자를 몰랐어요.',n5='은행 가는 날이면,|멀쩡한 손에 붕대를 감았지요.',c1='어머, 손 다치셨네요.|제가 써 드릴게요.',c2='어머, 또 다치셨네요.',n6='당신한테도|끝까지 말 못 했어요.',n6a='당신한테도…',n6b='끝까지 말 못 했어요.',n7='당신 가고 나니까…|세상이 참 조용합디다.',n8='봉투에 적힌 석 자가|내 도장하고 똑같이 생겼습디다.',c3='제가 읽어 드릴까요?',n9='당신 편지를|남의 목소리로 듣기는 싫어서.',t1='자, 기역!',n10='낫 놓고 기역 자도 모른다더니…|평생 쥐고 산 게 기역이었네.',n11='미음은 우리 집 창문.|이응은 보름달.',n12='그리고 히읗…|모자 쓴 당신.',n13='내 이름 끝에|당신이 서 있었네요.',w3='약…|국.|…맞네.',n14='당신 편지 한 장 읽는 데|꼬박 일 년이 걸렸네요.',l1='은행 갈 때마다|다친 손이 바뀝디다.',l2='안다고는 말 못 하고…|나도 멀쩡한 귀로 귀먹은 척했소.',o1='고맙습니다.',w7='뭐라고요?|내가 귀가 어두워서!',n15='여보.|이제 나도 시끄럽지요?')
FULL=dict(l3='많이… 시끄러웠지요?',h1='행! 복! 약! 국!',h2='여탕!',h7='두부! 쌀! 국밥!',h4='식후 삼십 분!',h5='머리 조심!',h1x='행! 복! 약!',g1='기역!',w2='김…|영…|희.',w4='영희… 씨.|천천히… 읽어요.|나는 이제…|바쁠 일이 없으니.',w5='행! 복! 약! 국!',w6='일 번, 기차역!|이 번, 시장!|삼 번, 은행!',w8='시끄러운 당신.',w9='이 영상은 생성형 AI 기반으로 만들어졌습니다')
HIS=('h','l')
SHIFT=dict(n5=330,w4=200)      # moved to the right: under her hands nothing may hide the bandage, and the first word of the letter stays clear of the envelope
ON={('w4','나는 이제…'):.58,('w3','국.'):-.20,('w2','영…'):-.21}      # seconds: parts that begin later or earlier in the recording than the alignment says
INK=('n13',)      # written on light paper: dark ink instead of light letters
def cues(full=False):
    """[(start, end, text, who)]"""
    o=[]
    for n,d,q in timeline.TL:
        for c in q:
            id_=c[0]; txt=(FULL.get(id_) if full else None) or CAP.get(id_)
            if len(c)>2 or not txt: continue
            t0=S[n]+c[1]; C=L[id_]['chars']; k=0; P=txt.split('|'); st=[]
            for p in P: st.append(t0+C[min(k,len(C)-1)][1]+ON.get((id_,p),0.)); k+=len(re.sub(r'[^가-힣]','',p)) if id_!='w9' else 99
            end=t0+L[id_]['dur']+.25; last=t0+C[min(k,len(C))-1][2]+.35 if id_ in('w4','w3') and not full else end
            if id_=='w4' and not full: last=min(S[n]+d-.05,t0+C[2][2]+.5)
            for i,p in enumerate(P): o.append([st[i]-.06,(st[i+1]-.08) if i+1<len(P) else min(END,max(last,st[i]+.9)),p,id_])
    o+=[[S[n]+t-.06,S[n]+t+L[i]['dur']+.25,f'({CAP[i]})',i] for n,i,t in timeline.MEMORY]      # a remembered voice stands in brackets
    o.sort(key=lambda e:e[0])
    for a,b in zip(o[:-1],o[1:]):
        if a[1]>b[0]-.04 and not full: a[1]=b[0]-.04
    return o
def tm(t,srt=False): t=max(0,t); h,m=int(t//3600),int(t%3600//60); s=t%60; return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s%1)*1000))%1000:03d}' if srt else f'{h}:{m:02d}:{s:05.2f}'
def ass(path,size=96):      # large enough for a phone
    H=f'''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: her,Gowun Batang,{size},&H00F0FAFF,&H00F0FAFF,&H00201812,&H00000000,-1,0,0,0,100,100,1,0,1,2.6,0,2,80,80,46,1
Style: his,Gowun Batang,{size},&H0064B8FF,&H0064B8FF,&H00201812,&H00000000,-1,0,0,0,100,100,1,0,1,2.6,0,2,80,80,46,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    E=[]
    for a,b,t,i in cues():
        s='his' if i[0] in HIS else 'her'; m=80+2*SHIFT[i] if i in SHIFT else 0; glow,ink=('&HD2ECFA&\\3a&H50&','\\1c&H142236&\\3c&HD2ECFA&\\bord1.4') if i in INK else ('&H1A120C&\\3a&H30&','')
        E.append(f'Dialogue: 0,{tm(a)},{tm(b)},{s},,{m},0,0,,{{\\fad(110,140)\\bord14\\blur11\\3c{glow}\\1a&HFF&}}{t}'); E.append(f'Dialogue: 1,{tm(a)},{tm(b)},{s},,{m},0,0,,{{\\fad(110,140)\\blur0.6{ink}}}{t}')
    open(path,'w').write(H+'\n'.join(E)+'\n'); return path
def srt(path):
    """where two people talk at the same time both lines share one caption: players do not agree on what to do with captions that overlap"""
    C=[]
    for a,b,t,i in cues(True):
        if C and a<C[-1][1]-.05: p=C[-1]; C[-1]=[p[0],max(p[1],b),(p[2] if p[2].startswith('- ') else '- '+p[2])+'\n- '+t]
        else:
            if C and C[-1][1]>a-.02: C[-1][1]=a-.02
            C.append([a,b,t])
    open(path,'w').write('\n'.join(f'{k+1}\n{tm(a,True)} --> {tm(b,True)}\n{t}\n' for k,(a,b,t) in enumerate(C))); return path
if __name__=='__main__':
    ass(CACHE+'/captions.ass'); srt(CACHE+'/captions.srt')
    for a,b,t,i in cues(): print(f'{a:7.2f} {b:7.2f} {b-a:4.1f}s {len(t)/(b-a):4.1f} c/s {i:4s}{t}')
