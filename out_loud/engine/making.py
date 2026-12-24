"""making.py OUT.jpg [half|final] - one sheet that shows how a picture of the film comes about: code, cut paper, the stage from the side, the finished picture"""
import sys,os,re,numpy as np; from PIL import Image,ImageDraw,ImageFont
import film,s1; from film import *; import grade as G
W,H=960,540; T=4.46; FT=lambda n,s:ImageFont.truetype(f'{HERE}/fonts/{n}.ttf',s)
def views(q='half'):
    sh,c,up=film.prepare('s1a'); S=c.S; f=int(T*FPS); w,h,a,b=film.Q[q]; o={}
    def shoot(**g): im=S.render(w,h,a,b,frame=f,var=.001,threads=int(os.environ.get('HANJI_THREADS',0))); k=dict(sh['grade']); k.update(g); return G.grade(im,seed=f,**k)
    up(f/FPS); o['film']=shoot()
    keep={k:getattr(S,k) for k in ('amb','ambk','top','topk','ao','fogk','bg','bgk')}; cam=dict(S.cam); L=[l for nd,_ in S.walk() for l in nd.lights]; P=[l.power for l in L]; Q=[q_ for nd,_ in S.walk() for q_ in nd.sheets]; E=[q_.glow for q_ in Q]
    # only the cut paper: no lamp, no shadow, no lens
    for l in L: l.power=0.
    for q_ in Q: q_.glow=0.
    S.amb=S.top='#ffffff'; S.ambk=.80; S.topk=.12; S.ao=0.; S.fogk=0.; S.cam['ap']=0.; o['cut']=shoot(exp=1.,warm=0.,sat=1.,vig=0.)
    # the stage from the side, lamps on, no lens
    for l,p in zip(L,P): l.power=p
    for q_,e in zip(Q,E): q_.glow=e
    for k,v in keep.items(): setattr(S,k,v)
    S.cam.update(cam); look(S,*SIDE[:3],*SIDE[3:6],fov=SIDE[6],ap=0.); S.ambk=keep['ambk']*2.2; o['side']=shoot(vig=0.); film.lib.hanji_forget(); return o
SIDE=(-7.4,3.3,7.2,.35,1.10,-.35,31.)
MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
def codepanel(w,h):
    """the first lines of this very shot, as they stand in s1.py; the line that makes the shouted word is lit up"""
    im=Image.new('RGB',(w,h),'#141a33'); d=ImageDraw.Draw(im); L=open(f'{HERE}/s1.py').read().split('\n'); a=next(i for i,l in enumerate(L) if l.startswith("@shot('s1a'")); L=[l for l in L[a:a+60] if l.strip()]; fs=17; f1=ImageFont.truetype(MONO,fs); f2=FT('do-hyeon-400',fs+2); lh=23; y=20; cw=d.textlength('0',f1)
    for l in L:
        if y>h-84: break
        hot='Shout(' in l; x=24.
        if hot: d.rectangle((0,y-3,w,y+lh-3),fill='#2a2f55')
        if hot: l=l.strip(); l=l[l.index('sh=Shout('):]
        com='#' in l and l.strip().startswith(('#','"""')) or l.strip().startswith('On '); k=l.find('# ')
        for j,ch in enumerate(l[:140]):
            if x>w: break
            col='#ff9a5c' if hot else '#6f7aa8' if com or (k>=0 and j>=k) else '#c9d2f2' if not ch.isdigit() else '#f3cf83'
            han=ord(ch)>0x3000; d.text((x,y-(1 if han else 0)),ch,font=f2 if han else f1,fill='#ffffff' if hot and han else col); x+=cw*(1.75 if han else 1.)
        y+=lh
    return im
def sheet(o,path):
    P,GAP,M,TOP=(912,513),24,36,104; w,h=2*P[0]+GAP+2*M,TOP+2*P[1]+GAP+M; im=Image.new('RGB',(w,h),'#0c1024'); d=ImageDraw.Draw(im); f=FT('jua-400',46); g=FT('jua-400',31)
    d.text((M,30),'시끄러운 당신, 한 장면이 만들어지는 과정',font=f,fill='#fff1dc'); t='이렇게 그린 그림이 모두 5,798장입니다'; d.text((w-M-d.textlength(t,g),43),t,font=g,fill='#ff9a5c')
    A=dict(code=codepanel(*P)); 
    for k,v in o.items(): A[k]=Image.fromarray((np.clip(v,0,1)*255+.5).astype(np.uint8)).resize(P,Image.LANCZOS)
    for i,(k,t) in enumerate((('code','생성형 AI가 장면을 코드로 씁니다'),('cut','코드가 색종이를 오려 인형과 골목을 만듭니다'),('side','무대에 세우고 등불을 켭니다 (옆에서 본 모습)'),('film','렌즈로 찍으면 영화의 한 장면이 됩니다'))):
        x,y=M+(i%2)*(P[0]+GAP),TOP+(i//2)*(P[1]+GAP); q=A[k].convert('RGB'); bar=Image.new('RGB',(P[0],62),'#0c1024'); q.paste(Image.blend(q.crop((0,P[1]-62,P[0],P[1])),bar,.80),(0,P[1]-62)); m=Image.new('L',(P[0]*2,P[1]*2),0); ImageDraw.Draw(m).rounded_rectangle((0,0,P[0]*2-1,P[1]*2-1),36,fill=255); im.paste(q,(x,y),m.resize(P,Image.LANCZOS))
        cy=y+P[1]-31; d.ellipse((x+18,cy-20,x+58,cy+20),fill='#f2632a'); n=str(i+1); d.text((x+38,cy+1),n,font=g,fill='#ffffff',anchor='mm'); d.text((x+74,cy+1),t,font=g,fill='#fff6ea',anchor='lm')
    im.save(path,quality=92,subsampling=0) if path.endswith('.jpg') else im.save(path)
if __name__=='__main__': sheet(views(sys.argv[2] if len(sys.argv)>2 else 'half'),sys.argv[1])
