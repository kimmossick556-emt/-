"""까막눈 글자: every syllable has a readable shape and an unreadable one; `t` 0..1 morphs between them (SDF morph).
Unreadable shapes are built from mirrored / turned pieces of real syllables, so they look like Hangul and say nothing."""
import numpy as np, cv2, functools, os, zlib
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter
HERE=os.path.dirname(os.path.abspath(__file__)); S=192; PAD=.22
POOL='가각간강거건검경고곡골관교국군궁권귀근글길꽃나날남내너널노논농누눈다단달담당대도독동두등라락란랑려력로록론료루류리림마만말망매면명모목몽무문물미민바박반발방백벌변별병보복본봄부북분불비빈사산살삼상새색생서석선설성소속손송수순술숲시식신실심아악안알암앙애야약양어억언얼업여역연열염영예오옥온올왕외요용우운울원월위유육은을음읍의이인일임입자작잔장재저전절점정제조족존종좌주죽준중지직진질집차착찬창처천철청체초촌총추축춘출충취치칠침타탁탄탑태토통퇴투파판팔패편평포표품풍피필하학한할함합항해행향허험혁현협형호혹혼홍화환활황회효후훈휴흉흑흥희'
@functools.lru_cache(64)
def font(name,size): return ImageFont.truetype(f'{HERE}/fonts/{name}.ttf',size)
@functools.lru_cache(4096)
def mask(name,ch):
    f=font(name,int(S*(1-2*PAD)*1.12)); im=Image.new('L',(S,S)); d=ImageDraw.Draw(im); adv=f.getlength(ch); a,ds=f.getmetrics()
    d.text(((S-adv)/2,S/2),ch,font=f,fill=255,anchor='lm'); return np.asarray(im,np.float32)/255
def sdf(m):
    b=m>.5
    if not b.any(): return np.full(m.shape,-S*.5,np.float32)
    return (distance_transform_edt(b)-distance_transform_edt(~b)).astype(np.float32)
@functools.lru_cache(4096)
def good(name,ch): return sdf(mask(name,ch))
@functools.lru_cache(8192)
def bad(name,ch,seed):
    """unreadable twin of `ch`"""
    rng=np.random.default_rng(zlib.crc32(f'{ch}{seed}'.encode())); m=mask(name,ch); ink=max(m.mean(),.03); best=None
    if ch in ' .,!?·~"\'()': return good(name,ch)
    for tr in range(5):
        out=np.zeros((S,S),np.float32); cx=int(S*rng.uniform(.42,.58)); cz=int(S*rng.uniform(.45,.60)); vert=rng.random()<.5
        def piece():
            p=mask(name,POOL[rng.integers(len(POOL))]); k=rng.integers(6)
            return [p[:,::-1],p[::-1],np.rot90(p),np.rot90(p,3),p[::-1,::-1],np.rot90(p)[:,::-1]][k]
        regs=[(slice(0,cz),slice(0,cx)),(slice(0,cz),slice(cx,S)),(slice(cz,S),slice(0,S))] if vert else [(slice(0,S),slice(0,cx)),(slice(0,cz),slice(cx,S)),(slice(cz,S),slice(cx,S))]
        for r in regs: out[r]=np.maximum(out[r],piece()[r])
        q=gaussian_filter(out,2.4); th=.42; q=(q>th).astype(np.float32)
        n=cv2.connectedComponentsWithStats(q.astype(np.uint8),connectivity=8); 
        for i in range(1,n[0]):
            if n[2][i,4]<S*S*.0022: q[n[1]==i]=0
        e=abs(q.mean()/ink-1)
        if best is None or e<best[0]: best=(e,q)
    q=best[1]; dx=gaussian_filter(rng.standard_normal((S,S)),16)*16*9; dy=gaussian_filter(rng.standard_normal((S,S)),16)*16*9; yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
    q=cv2.remap(q,(xx+dx*.35).astype(np.float32),(yy+dy*.35).astype(np.float32),cv2.INTER_LINEAR); return sdf(gaussian_filter(q,1.6))
def ease(t): t=min(max(t,0),1); return t*t*(3-2*t)
def shape(name,ch,t,phase=0.,seed=0,crawl=.9):
    """SDF of a syllable at readability t; the unreadable form slowly changes with `phase` like AI-made text."""
    if ch==' ': return None
    if t>=1: return good(name,ch)
    i=int(np.floor(phase)); f=ease((phase-i)*1.6-.3); g=bad(name,ch,seed*31+i)*(1-f)+bad(name,ch,seed*31+i+1)*f
    k=ease(t); s=g*(1-k)+good(name,ch)*k
    a=(1-k)*crawl*3.2+np.sin(np.pi*k)*7
    if a>.05:
        yy,xx=np.mgrid[0:S,0:S].astype(np.float32); p=phase*2.1+seed*1.7
        s=cv2.remap(s.astype(np.float32),(xx+a*np.sin(yy/23+p)+a*.5*np.sin(yy/9-p*1.7)).astype(np.float32),(yy+a*np.cos(xx/21-p*1.3)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return s+np.sin(np.pi*k)*2.6
def layout(text,name,size,track=0.,vertical=False,line=1.3,x=0,y=0,align='c'):
    """-> [(ch,cx,cy,size)] centred at x,y (pixels). '\n' breaks lines (columns if vertical)."""
    out=[]; f=font(name,200); L=text.split('\n')
    for li,row in enumerate(L):
        if vertical:
            H=len(row)*size*(1+track)
            for i,c in enumerate(row): out.append((c,x+((len(L)-1)/2-li)*size*line,y-H/2+(i+.5)*size*(1+track),size))
        else:
            w=[f.getlength(c)/200*size+track*size for c in row]; W=sum(w); px=x-W/2 if align=='c' else x
            for c,a in zip(row,w): out.append((c,px+a/2,y+(li-(len(L)-1)/2 if align=='c' else li)*size*line,size)); px+=a
    return out
def draw(wh,items,t=1.,phase=0.,seed=0,crawl=.9,soft=1.,wob=0.):
    """ink coverage 0..1. t: float or list per item"""
    W,H=wh; can=np.full((H,W),-1e3,np.float32); 
    for i,(ch,cx,cy,sz) in enumerate(items):
        ti=t[i] if hasattr(t,'__len__') else t; name=items_font(items,i)
        s=shape(name,ch,ti,phase+(i*.37)%1,seed*97+i,crawl)
        if s is None: continue
        q=sz/(S*(1-2*PAD)); n=max(4,int(round(S*q))); r=cv2.resize(s,(n,n),interpolation=cv2.INTER_AREA if q<1 else cv2.INTER_CUBIC)*q
        x0=int(round(cx-n/2)); y0=int(round(cy-n/2)); X0,Y0=max(x0,0),max(y0,0); X1,Y1=min(x0+n,W),min(y0+n,H)
        if X1<=X0 or Y1<=Y0: continue
        can[Y0:Y1,X0:X1]=np.maximum(can[Y0:Y1,X0:X1],r[Y0-y0:Y1-y0,X0-x0:X1-x0])
    return np.clip(can/soft+.5,0,1)
class Items(list):
    fontname='jua-400'
def items_font(items,i): return items.fontname
def text(wh,s,name,size,t=1.,phase=0.,seed=0,crawl=.9,**k):
    it=Items(layout(s,name,size,x=wh[0]/2 if 'x' not in k else k.pop('x'),y=wh[1]/2 if 'y' not in k else k.pop('y'),**k)); it.fontname=name; return draw(wh,it,t,phase,seed,crawl)
if __name__=='__main__':
    rows=[]
    for s,f in (('양평약국','jua-400'),('두부 한 모','yeon-sung-400'),('정류장','do-hyeon-400'),('머리 조심','song-myung-400'),('임자 보시오','nanum-pen-script-400')):
        rows.append(np.hstack([text((640,190),s,f,118,t,phase=.2+2*t*0,seed=3) for t in (0,.3,.55,.8,1)]))
    im=np.vstack(rows); cv2.imwrite(f'/tmp/glyph_test.png',((1-im*.9)*245).astype(np.uint8))
