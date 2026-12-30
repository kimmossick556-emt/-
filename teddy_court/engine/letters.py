"""letters.py - the words in the picture. The writing wears the same mask as the voices: heavy court letters for the voices of the trial, round handwriting for the child, plain letters for her parents.
A line appears in the pieces in which it is spoken ('|'), so that no punch line is given away.   python letters.py out.png -> sheet of all lines;   python letters.py srt out.srt"""
import os,sys,json,re,functools; import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import timeline
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); F=HERE+'/fonts/'; W,H=1080,1920; L=json.load(open(ROOT+'/audio/voice/lines.json')); S,END=timeline.starts(); D={n:d for n,d,_ in timeline.TL}
# style: font, size, thickening, colour, letter space
STY=dict(judge=('noto-serif-kr-900',86,0,(255,244,222),7),court=('noto-serif-kr-900',74,0,(255,244,222),1),girl=('hi-melody-400',104,3,(255,236,176),-2),old=('gowun-dodum-400',80,2,(250,248,242),0))
# text of every line: '|' next piece appears with word k ('|k:'), '/' new row
CAP=dict(
 j1='피고인 곰돌이.|2:/일어나세요.',b1='…이게,|1: 일어난 건데요.',p1='죄명.|1: 엄마 아빠를,|3:/싸우게 한 죄!',b5='…변호사는요?',j2='정숙.',p2='증거물, 일 호.|2:/뒤집어 벗은…|4: 양말.',p4='왜,|1: 안 말렸습니까?',b2='…입이,|1: 꿰매져 있어서요.',
 p5='증인.|1: 그때,|2:/뭘 하고 있었습니까?',r1='…귀를,|1: 막고 있었습니다.',p6='본인 귀를요?',r2='…아니요.|1:/…재판장님 귀를요.',r3='…그래도,|1: 다 들렸습니다.|3:/제 귀는…|5: 헝겊이라서요.',r4='두 분 다…|3:/똑같은 말을,|5: 하셨습니다.',j3='…그만.',r5='“애만 아니었으면,|2:/벌써 헤어졌어.”',
 p9='그럼 범인은…|2: 그 애입니다!|4:/그 애는,|6: 손 드세요!',b3='접니다!|1: …제가, 했습니다!',p7='피고인.|1: 지금…|2:/누굴 감싸는 겁니까.',g1='…저요.',
 g2='판결.|1:/피고인 곰돌이는…|3: 무죄.',g4='벌로…|1: 제가,|2:/집을 나가겠습니다.',g5='…이의,|1: 있습니까?',f1='…이의|2: 있습니다.',g11='…누구십니까?',f2='…변호사입니다.',g6='…증거,|1: 있습니까?',f3='양말은…|1: 제가,|2:/뒤집어 벗었습니다.',m1='…말은,|1: 둘이 같이,|3:/뒤집어 벗었고요.',
 g7='…그럼,|1: 둘이 같이.|3:/뒤집으세요.',m2='…네가 있어서,',f4='…아직,|1: 같이 있는 거야.',g9='…그럼,|1: 저는요?',f6='무죄.',g8='…탕.',g10='피고인 아빠.|2:/일어나세요.',f7='…이게,|1: 일어난 건데요.',m5='죄명.|1: 또…|2:/뒤집어 벗은 양말.')
WHO=dict(j='판사',p='검사 공룡',b='곰돌이',r='증인 토끼',g='아이',f='아빠',m='엄마'); WHO2=dict(f6='엄마·아빠')
HOLD=.42      # a line stays a little longer than it sounds
LEAVE=dict(m5=-.16,g4=.02)      # line: other hold (the toy hammer has the picture to itself; the two hands have it)
AWAY=dict(foot=((3.29,3.97),),whom=((2.20,2.88),))      # shot: moments without writing, although the sentence goes on (she compares the two socks; the light climbs the tower)
def there(shot,u):
    """0: nothing is written at this moment, 1: everything"""
    e=1.
    for p,q in AWAY.get(shot,()): e=min(e,0. if p<=u<q else (p-u)/.12 if p-.12<u<p else (u-q)/.10 if q<=u<q+.10 else 1.)
    return e
Y=dict(tower=.795,bag=.795,order2=.795,me=.815,leave=.775)      # shot: other height of the letters (fraction of the picture), where something important is in the way: the sock, the plate
def style(i): return dict(j='judge',p='court',b='court',r='court',g='girl',f='old',m='old')[i[0]]
def parse(i):
    """-> [(char, row, time inside the line)] and the number of rows"""
    o=[]; row=0; t=0.
    for k,q in enumerate(CAP[i].split('|')):
        if k: n,q=q.split(':',1); t=L[i]['words'][int(n)][1]-.05
        for c in q:
            if c=='/': row+=1; continue
            o.append((c,row,t))
    return o,row+1
@functools.lru_cache(4096)
def glyph(font,size,thick,c):
    f=ImageFont.truetype(F+font+'.ttf',size); m=thick+6; w=int(f.getlength(c))+2*m; im=Image.new('L',(w,int(size*1.5)+2*m),0); ImageDraw.Draw(im).text((m,m),c,font=f,fill=255,stroke_width=thick,stroke_fill=255); return np.asarray(im,np.float32)/255,f.getlength(c),m,f.getmetrics()[0]
def cues():
    """[(start, end, id, shot)]"""
    o=[[S[n]+a-.04,S[n]+a+L[i]['dur']+LEAVE.get(i,HOLD),i,n] for n,_,c in timeline.TL for i,a in c if i!='m3']; o.sort()
    for c in o:      # the writing leaves with the picture in which it was spoken
        e=S[c[3]]+D[c[3]]
        if c[0]+.04+L[c[2]]['dur']<=e+.05: c[1]=min(c[1],e)
    for a,b in zip(o[:-1],o[1:]): a[1]=min(a[1],b[0]-.05)
    return o
MIX=dict(p7=(2.45,3.35),j3=(.16,.17))      # here the mask falls: letter after letter turns into her handwriting (seconds inside the line)
# ---- the shot `turn`: the sentence that hurt stands there once more, as the rabbit said it (one hears it again, very softly). Its threads come loose, it is the wrong side of a seam: and piece by piece it is turned over together with the sock
# What has not been turned yet when the first piece turns folds up as well, to a seam: an empty sewn line, as on the label of the lawyer, until the word comes that belongs there
TURNED=('m2','f4'); FROM=.38; LOOSE=(1.30,2.45); ROWS=[[('“애만 아니었으면,','네가 있어서,',2.46)],[('벌써','아직,',4.54),(' 헤어졌어.”',' 같이 있는 거야.',5.38)]]; DULL=(236,226,206); GOLD=(255,221,138); YT=.7604
LOW=(2.45,.030); LAST=(6.50,1.08); STAY=.88      # until the first cut it stands a little lower, so that one sees the sock in the bag that they take; when the sock is whole it grows a little; and it stays while she looks down at it, until she speaks
TINT=dict(m1=('말은',GOLD))      # line: one word in the colour of what is turned right side out
@functools.lru_cache(64)
def strip_(text,st,loose):
    """a piece of a row as a mask; the middle of the letters lies in the middle of the strip. loose (0..1): how far the threads hang out of the letters"""
    font,size,thick,_,sp=STY[st]; f=ImageFont.truetype(F+font+'.ttf',size); mid=lambda im:(lambda q:(q.min()+q.max())/2)(np.where(np.asarray(im).max(1)>90)[0]); w=int(sum(f.getlength(c)+sp for c in text))+24; h=300
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); d.text((12,60),'가',font=f,fill=255,stroke_width=thick,stroke_fill=255); y=60+h/2-mid(im); im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); x=12.
    for c in text: d.text((x,y),c,font=f,fill=255,stroke_width=thick,stroke_fill=255); x+=f.getlength(c)+sp
    m=np.asarray(im,np.float32)/255
    if loose:      # fine gaps as between stitches, and ends of thread that were never sewn in, short ones, to all sides (long ones that hung down looked like something that drips)
        r=np.random.default_rng(len(text)*7+3); yy,xx=np.mgrid[0:h,0:w]; m=m*(1-.20*loose*(np.sin((xx+yy*.55)*2*np.pi/7.)>.72)); T=np.zeros((h,w),np.float32); x=12.
        for c in text:
            a=f.getlength(c)+sp; q=m[:,int(x):int(x+a)]
            if '가'<=c<='힣':
                for _ in range(int(r.integers(2,4))):
                    ys,xs=np.where(q>.6); k=int(r.integers(len(ys))); a_=np.radians(r.uniform(-36,36)+(180 if r.random()<.35 else 0)); d_=np.array([np.sin(a_),np.cos(a_)]); k=int(np.argmax(xs*d_[0]+ys*d_[1]-6*(np.abs((xs-xs[k])*d_[1]-(ys-ys[k])*d_[0])>=4)*99)); L=r.uniform(12,27); p,g=r.uniform(0,6.3),r.uniform(3.,6.5); t=np.linspace(0,1,40); v=g*(np.sin(p+t*r.uniform(3,6.))-np.sin(p)); P=(np.array([x+xs[k],float(ys[k])])+(t*L-3)[:,None]*d_+v[:,None]*np.array([d_[1],-d_[0]]))[:max(2,int(40*loose))]; cv2.polylines(T,[np.round(P*16).astype(np.int32)],False,.92,3,cv2.LINE_AA,4)
            x+=a
        m=np.maximum(m,T)
    return m
@functools.lru_cache(8)
def seam(w,h=300):
    """a sewn line, w pixels long, as a mask of the height of strip_"""
    T=np.zeros((h,w),np.float32); r=np.random.default_rng(w); x=16.
    while x<w-34: a,b=r.uniform(-1.6,1.6,2); cv2.line(T,(int(x*16),int((h/2+34+a)*16)),(int((x+23)*16),int((h/2+34+b)*16)),1.,7,cv2.LINE_AA,4); x+=38
    return T
SLOW=(0.,.05,.15,.28,.41,.53,.66,.80,.93,1.02); QUICK=(.55,.66,.82,.97,1.02)      # how far (in half turns) a piece has turned, picture after picture (12 per second): the first one goes with the cuff of the sock, slowly; the others only have to open out of the sewn line
def flipped(m,h):
    """a strip of writing on its way over its long axis, the lower edge first, h half turns: 0 this side ... 1 the other side; what comes nearer becomes larger"""
    m=np.pad(m,((0,0),(70,70))); y,x=m.shape; c,s=np.cos(np.pi*h),np.sin(np.pi*h); q=1. if c>0 else -1.; Q=[]
    for a,b in ((0,0),(x,0),(x,y),(0,y)): v=(b-y/2)*q; z=1/(1-v*s/640.); Q.append((x/2+(a-x/2)*z,y/2+v*c*z))
    return cv2.warpPerspective(m,cv2.getPerspectiveTransform(np.float32([(0,0),(x,0),(x,y),(0,y)]),np.float32(Q)),(x,y),flags=cv2.INTER_LINEAR)
def turned(u):
    """the two rows of the shot `turn` at u seconds after its beginning -> [(mask, colour, x, y)] in pixels"""
    out=[]; i=int(u*12+1e-6); lead=104; at=lambda t:int(round(t*12)); n0=i-at(ROWS[0][0][2]); loose=round(6*np.clip((i/12-LOOSE[0])/(LOOSE[1]-LOOSE[0]),0,1))/6
    for r,row in enumerate(ROWS):
        P=[]
        for old,new,t0 in row:
            n=i-at(t0); way=QUICK if r else SLOW; m0,m1=strip_(old,'court',loose),strip_(new,'old',0.); h=0. if n<0 else way[n] if n<len(way) else 1.
            if r and n<0: h=0. if n0<0 else SLOW[min(n0,5)]      # what has not been turned yet folds up as well, when the first piece turns
            side=h>.5 and not(r and n<0); e=0. if n<0 else min(1.,(n+1)/(2 if r else len(way))); e=e*e*(3-2*e); c=abs(np.cos(np.pi*h)); m=m1 if side else m0
            if r and n<0 and h>.5: m=seam(m0.shape[1]); c=1.      # and is a sewn line until its word comes
            elif 0.<h!=1.: m=flipped(m,h)
            P.append((m,(np.array(GOLD if side else DULL,np.float32)/255*(.50+.50*c)*(1.12 if side and n<len(way)+2 else 1.)).clip(0,1),m0.shape[1]*(1-e)+m1.shape[1]*e))
        x=(W-sum(p[2]-20 for p in P))/2
        for m,col,w in P: out.append((m,col,x+(w-m.shape[1])/2,H*YT+(r-.5)*lead-m.shape[0]/2)); x+=w-20
    if i/12<LOW[0]-.01: out=[(m,c,x,y+LOW[1]*H) for m,c,x,y in out]
    if i/12>=LAST[0]-.01: z=LAST[1]; out=[(cv2.resize(m,None,fx=z,fy=z,interpolation=cv2.INTER_LINEAR),c,W/2+(x-W/2)*z,H*YT+(y-H*YT)*z) for m,c,x,y in out]
    return out
def layer(t,boil=0):
    """the writing at time t: (colour RGB float, alpha) of the whole picture, or None"""
    A=np.zeros((H,W),np.float32); C=np.zeros((H,W,3),np.float32); any_=False; u=t-S['turn']
    if FROM<=u<D['turn']+STAY:
        any_=True; e=min(np.clip((u-FROM)/.16,0,1),np.clip((D['turn']+STAY-u)/.18,0,1))
        for z,col,x,y in turned(u):
            h,w=z.shape; px,py=int(round(x)),int(round(y)); X0,Y0,X1,Y1=max(0,px),max(0,py),min(W,px+w),min(H,py+h); z=z[Y0-py:Y1-py,X0-px:X1-px]*e; al=A[Y0:Y1,X0:X1]; C[Y0:Y1,X0:X1]=np.where((z>al)[...,None],col,C[Y0:Y1,X0:X1]); A[Y0:Y1,X0:X1]=np.maximum(al,z)
    for a,b,i,shot in cues():
        if not a<=t<b or i in TURNED or there(shot,t-S[shot])<=0: continue
        any_=True; u=t-a; ch,rows=parse(i); st=style(i); fade=min(1,(b-t)/.10)*there(shot,t-S[shot]); lead=1.30*STY[st][1]; y0=H*Y.get(shot,.755)-rows*lead/2
        for r in range(rows):
            row=[(c,q) for c,rr,q in ch if rr==r]
            while row and row[0][0]==' ': row=row[1:]
            n=len(row); X=[]; x=0.; G=[]
            for k,(c,q) in enumerate(row):
                s=st
                if i in MIX:
                    idx=[j for j,(cc,rr,qq) in enumerate(ch) if qq>=(2.4 if i=='p7' else 0)]; pos=len([1 for cc,rr,qq in ch if rr<r])+k; m0,m1=MIX[i]
                    if i=='p7' and row[k][1]>2.3 and u>=m0+(m1-m0)*k/max(1,n-1): s='girl'
                    if i=='j3' and k>=2: s='girl'
                g,adv,m,asc=glyph(*STY[s][:3],c); G.append((g,m+asc,m,s,q)); X.append(x); x+=adv+STY[s][4]
            x0=(W-x)/2; base=y0+r*lead+glyph(*STY[st][:3],'가')[3]; txt=''.join(c for c,_ in row); w0=txt.find(TINT[i][0]) if i in TINT else -1
            for j,((g,ma,m,s,q),xx) in enumerate(zip(G,X)):
                e=np.clip((u-q)/.09,0,1)*fade
                if e<=0: continue
                dy=0. if s!='girl' else 2.2*np.sin(xx*.05+boil*2.1); px=int(round(x0+xx-m)); py=int(round(base-ma+dy)); h,w=g.shape; X0,Y0=max(0,px),max(0,py); X1,Y1=min(W,px+w),min(H,py+h)
                if X1<=X0 or Y1<=Y0: continue
                z=g[Y0-py:Y1-py,X0-px:X1-px]*e; col=np.array(TINT[i][1] if 0<=w0<=j<w0+len(TINT.get(i,('',))[0]) else STY[s][3],np.float32)/255; al=A[Y0:Y1,X0:X1]; C[Y0:Y1,X0:X1]=np.where((z>al)[...,None],col,C[Y0:Y1,X0:X1]); A[Y0:Y1,X0:X1]=np.maximum(al,z)
    return (C,A) if any_ else None
def burn(im,t,boil=0):
    """im: uint8 RGB picture 1080x1920 -> the same with the writing on it, on a soft shadow"""
    l=layer(t,boil)
    if l is None: return im
    C,A=l; ys=np.where(A.max(1)>0)[0]
    if not len(ys): return im
    a,b=max(0,ys[0]-70),min(H,ys[-1]+70); x=im[a:b].astype(np.float32)/255; m=A[a:b]; near=cv2.GaussianBlur(cv2.dilate(m,np.ones((7,7))),(0,0),3.); far=cv2.GaussianBlur(cv2.dilate(m,np.ones((23,23))),(0,0),20); x*=(1-.62*np.clip(far,0,1))[...,None]; x*=(1-.80*np.clip(near,0,1))[...,None]; x=x*(1-m[...,None])+C[a:b]*m[...,None]; o=im.copy(); o[a:b]=(np.clip(x,0,1)*255+.5).astype(np.uint8); return o
def plain(i): return re.sub(r'\s+',' ',re.sub(r'\|\d+:','',CAP[i]).replace('/',' ')).strip()
def srt(path):
    """the subtitles as a file: the lines, and the sentence that stands there once more in the shot `turn` until it is turned over"""
    o=sorted([tuple(c) for c in cues()]+[(S['turn']+FROM,S['turn']+ROWS[0][0][2],'r5','turn')])
    tm=lambda t:f'{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(round((t%1)*1000))%1000:03d}'
    open(path,'w').write('\n'.join(f'{k+1}\n{tm(max(0,a))} --> {tm(b)}\n{plain(i)}\n' for k,(a,b,i,_) in enumerate(o)))
if __name__=='__main__':
    if sys.argv[1]=='srt': srt(sys.argv[2]); sys.exit()
    P=[]
    for a,b,i,n in cues(): im=np.full((H,W,3),(70,60,54),np.uint8); im[:,W//2:]=(150,140,130); P.append(burn(im,min(b-.12,a+L[i]['dur']))[1290:1610]) 
    P.append(burn(np.full((H,W,3),60,np.uint8),S['whom']+.45+2.95)[1290:1610]); c=4
    while len(P)%c: P.append(P[-1]*0)
    cv2.imwrite(sys.argv[1],cv2.resize(np.vstack([np.hstack(P[k:k+c]) for k in range(0,len(P),c)]),None,fx=.45,fy=.45,interpolation=cv2.INTER_AREA)[...,::-1])
