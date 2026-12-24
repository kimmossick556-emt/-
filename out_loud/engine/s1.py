"""scene 1 - the noisy man"""
from film import *; from street import *; from sets import *
def lane(c,moon=(1.75,2.95,.27),fill=1.,**k):
    S=c.S; night(S,fill=fill); sky(S,moon=moon); ground(S,'#6a5a58'); R=street(S,**k); return S,R
def branch(S,x0=4.3,z0=4.0,s=1.,d=2.3):
    b=S.node(x=x0,z=z0,d=d,sx=s,sz=s); b.sheet(stroke([(0,0),(-.8,-.45),(-1.6,-.4),(-2.4,-.75)],[.11,.08,.06,.02]),'#26233a',ppu=160); b.sheet(stroke([(-1.0,-.42),(-1.3,-.75),(-1.7,-.95)],[.05,.035,.012]),'#26233a',d=-.01,ppu=160); return b,[persimmon(b,x,z,.06,r=.1) for x,z in ((-1.0,-.66),(-1.75,-.58),(-2.2,-.9),(-1.62,-1.12))]
def pair(S,hx,wx,d=1.35):
    m=Husband(S,x=hx,d=d); m.hatz(1); w=WF(S,x=wx,d=d+.12); w.slip=slip(w,w.armR['hand'],word=PHARM); w.bend(w.armR,22,95,-20); w.bend(w.armL,-16,70,0); w.armL['up'].d=-.03; return m,w
def light_up(R,name,times,t,on=1.,off=.0,ts=0):
    """lamps of a sign come on one after another with a little flicker"""
    s=R['signs'][name]; L=s.L if hasattr(s,'L') else [s]
    for i,g in enumerate(L):
        u=t-times[min(i,len(times)-1)]; k=off if u<0 else on*(1.45-.45*clamp(u/.25) if u>.05 else .6); g.set(k,ts[i] if hasattr(ts,'__len__') else ts)
        if hasattr(g,'hang'): g.hang.rot=0 if u<0 else 5*math.sin(u*8)*math.exp(-u*2.2)
@shot('s1a',exp=1.12)
def s1a(c):
    """the first picture. Every shouted syllable (stronger each time) hits the lane: its lantern lights, hops and swings, she ducks, leaves jump on the roof, the letters that are out already hop.
    On 국 a dark window over her head lights up and a neighbour looks out; the letter 국 jumps up out of the picture - and comes down on her hair in s1b"""
    c.spp=(16,64)      # blurred edges: fewer samples leave boiling sand
    S,R=lane(c); m,w=pair(S,-1.42,-2.55); branch(S); t0=c.at('h1'); T=syl('h1',t0); AM=(.70,.85,1.05,1.50)
    LP=[(-.66,1.02,.56,-7),(-.05,.92,.60,5),(.59,1.04,.63,-4),(1.33,.93,.70,8)]; sh=Shout(S,'행복약국',T,(-1.2,1.52),LP,d=2.0,hold=.80); sh.holds[3]=99.; JUMP=T[3]+.86
    for n,s in R['signs'].items(): s.set(0,0)
    next(k for k in R['salon'].kids if abs(k.x-1.06)<1e-6).z+=.15      # the barber's pole hangs clear above her hand with the note
    pole(S,-3.6,1.9,color='#2a2f52'); wire(S,(-7,4.3),(-3.6,4.05)); wire(S,(-3.6,4.05),(6,4.3),.5)
    # the neighbours' attic behind the hair salon: dark until 국
    at=S.node(x=-3.32,d=-1.25); hole=rrect(-.31,2.80,.62,.48,.01); at.sheet(cut(rrect(-.95,1.6,1.9,1.80,.01),hole),'#5b567f',d=0,th=.05,ppu=150); pane=lit(at,-.33,2.78,.66,.52,0.,paper='#2b2f55',name='attic'); at.sheet(cut(hole.buffer(.055),hole),WOODD,d=.04,th=.05,ppu=240); at.sheet(rrect(-.42,2.71,.84,.05,.01),WOODD,d=.08,th=.08,ppu=200); tiles(at,-1.08,1.08,3.40,3,color='#2b3563',d=.42,seed=21)
    who=at.node(d=-.05); who.sheet(union(ell(0,0,.092,.106),blob([(.070,.030),(.100,.004),(.124,-.022),(.098,-.036),(.070,-.075)]),ell(-.088,.070,.050,.046),rrect(-.045,-.16,.080,.12,.01),blob([(-.215,-.42,1),(-.195,-.22),(-.10,-.150),(.0,-.128),(.08,-.150),(.165,-.22),(.185,-.42,1)])),'#1d1430',d=0,ppu=420,th=.02); who.visible=False; glow=at.light(Light(0,3.0,.55,0.,'#ffb566',r=.2,range=2.4)); WIN=T[3]+.12
    # dry leaves on the pharmacy roof; three of them are shaken off by the last shout
    LV=[]; rl=np.random.default_rng(8); leaf_=blob([(-.055,.0,1),(-.02,.030),(.03,.024),(.060,.0,1),(.03,-.024),(-.02,-.028)])
    for i,x in enumerate((-1.22,-1.07,-.98,-.21,.52,.64,1.10,1.21)): q=S.sheet(leaf_,('#a9592a','#96702f','#7f3b2a')[i%3],d=.56+.012*i,ppu=420,th=.006,wob=0,flags=CAST|PUPPET); LV.append((q,x,2.375+(.0,.075,.012,.05)[i%4],rl.uniform(-22,22),rl.uniform(.7,1.2),i in(0,3,7)))
    face_light(S,-1.95,1.45,3.6,.75,r=.45,range=2.8)
    # her steps stop (.75), then his (.917), then nothing is heard until he shouts. In this silence he looks back at her (1.08-1.42; s5f tells why)
    HX=lambda t:.95*out(clamp(t/.95),1.6); WX=lambda t:.85*out(clamp(t/.76),1.6); steps_of(c,HX,.34,0,.88,'step_shoe',.9,-.35); c.snd('step_shoe',.917,.8,-.3,'his last step, after hers'); steps_of(c,WX,.26,0,.72,'step_rubber',.6,-.6); c.snd('step_rubber',.75,.6,-.55,'her last step')
    c.snd('lamp_on',WIN,.5,-.55,'a window over her head lights up: a neighbour'); c.snd('step_rubber',T[3]+.20,.45,-.5,'she lands after her little jump'); c.snd('whoosh',JUMP,.35,.3,'the letter 국 leaps up out of the picture')
    # she looks at the note in her hand, then up at the lanterns: the strokes try to become letters, and slip apart again. So nobody takes the scattered signs for a mistake of the picture
    TRY=lambda p,i:.44*smooth((p-1.00-.05*i)/.28)*(1-smooth((p-1.40-.045*i)/.20))
    HIT=lambda p,i:(.36+.07*i)*smooth((p-T[i]-.01)/.09)*(1-smooth((p-T[i]-.16)/.20))      # when his voice strikes a lantern, its strokes start towards their places, and drop back: she hears the word and still cannot read it
    c.snd('flutter',.98,.30,.1,'the written strokes stir, dry paper, small'); [c.snd('fold',1.44+.045*i,.45,-.15+.12*i,'and slip apart again, tiny') for i in range(4)]
    hop=lambda u,L=.20: math.sin(math.pi*clamp(u/L)) if u>0 else 0.
    def up(t):
        p=twos(t); hx=-2.35+HX(p); wx=-3.40+WX(p); m.root.x=hx; w.root.x=wx; stand(m); stand(w); bk=ramp(p,1.02,1.17)-ramp(p,1.415,1.50)
        if p<.90: walk(m,p,hx+2.35)
        if p<.74: walk(w,p,wx+3.40,step=.26)
        k=over(ramp(p,t0-.25,t0+.05,lambda x:x)) if p>t0-.25 else 0; punch=sum(a*math.exp(-abs(p-x)*9) for x,a in zip(T,AM)); m.bend(m.armR,8+128*k+4*punch,-6-8*k); m.neck.rot=5*k-3*punch+3*bk; m.hip.rot+=-1.5*k; m.hip.sz=1+.014*punch; act(m,p,turn=.25+.35*k-1.40*bk,mouth_=mouth('h1',p-t0),seed=1); m.hat.rot=2*punch
        # she: ducks at every syllable, eyes squeezed, then looks whether the neighbours have heard it; at last one has
        fl=sum(a*math.exp(-(p-x)*5.5)*(p>=x) for x,a in zip(T,AM)); held=.35*ramp(p,T[1],T[1]+.2)+.35*ramp(p,T[3],T[3]+.2)+.35*ramp(p,5.0,5.2); du=min(1.35,fl+held*.6)
        sq=any(x<=p<x+d for x,d in zip(T,(.21,.21,.25,.30))); tu,lx,lz,li,br=kf(p,(.84,(.50,1.25,-1.15,.80,.25)),(.96,(.50,1.25,.95,1.12,.75)),(1.42,(.50,1.25,.95,1.12,.75)),(1.60,(.48,1.1,.85,1.,.15)),(T[0]-.02,(.48,1.1,.85,1.,.15)),(T[0]+.04,(.20,0.,0.,1.,.4)),(T[0]+.24,(.20,0.,0.,1.,.6)),(T[0]+.36,(-.55,-1.7,.5,1.15,.8)),(T[0]+.62,(-.55,-1.7,.5,1.1,.8)),(T[0]+.76,(.40,1.3,.4,1.,.3)),(T[1],(.40,1.3,.4,1.,.3)),(T[1]+.21,(.10,0.,.2,1.1,.7)),(T[1]+.30,(-.30,-1.8,.6,1.1,.8)),(T[2]-.10,(-.30,-1.8,.6,1.1,.8)),(T[2],(.20,0.,-.5,1.,.7)),(T[2]+.24,(.20,.2,-1.4,.7,.8)),(T[3]-.05,(.20,.3,-1.5,.6,.8)),(T[3]+.30,(-.10,-.6,1.2,1.2,1.)),(T[3]+.42,(-.50,-1.2,2.4,1.25,1.)),(5.02,(-.50,-1.2,2.4,1.25,1.)),(5.16,(.10,.3,-1.4,.55,.9)),(5.6,(.06,.2,-1.2,.6,.8)))
        face(w,p,lid=li,look=(lx,lz),turn=tu,brow=br,eyes='squeeze' if sq else None,mouth_='shut' if p<T[3] or sq and p<T[3]+.2 else 'u' if p<4.98 else 'sad',seed=2,blink=p<T[0]); breathe(w,p)
        w.neck.z=.80-.052*du; w.neck.rot=5.5*fl*(1 if p<T[3] else .8)+3.5*ramp(p,T[3]+.30,T[3]+.44)*(1-ramp(p,5.02,5.16)); w.hip.sz=(1-.035*du)*w.hip.sz; w.hip.rot+=2.0*fl; w.root.z=.075*hop(p-T[3]+.001,.24); w.hf.rot=1.8*sum(a*spring(p-x,3.,5) for x,a in zip(T,AM)); w.feat.z=.012*ramp(p,T[3]+.30,T[3]+.44)*(1-ramp(p,5.02,5.16))
        for a in (w.armL,w.armR): a['up'].z=.74+.030*du
        # the lane: lanterns, letters, leaves, window
        light_up(R,'행복약국',T,p,ts=[max(TRY(p,i),HIT(p,i)) for i in range(4)]); sh.set(p)
        for j,g in enumerate(R['signs']['행복약국'].L):
            sw=hz=0.
            for i,(x,a) in enumerate(zip(T,AM)): q=a*(1. if i==j else .55 if i==3 else .22); u=p-x-.04*abs(i-j); sw+=13*q*spring(u,1.55,2.0); hz+=.075*q*hop(u+.001,.21)
            if not hasattr(g,'x0_'): g.x0_=g.hang.x
            r_=math.radians(sw); g.hang.rot=sw; g.hang.x=g.x0_+.63*math.sin(r_); g.hang.z=.63*(1-math.cos(r_))+hz
        for j,(n,x,z,rot,i) in enumerate(sh.L[:3]):
            if n.visible and p<T[3]+.5: v=sum(AM[i]*hop(p-T[i]-.04*(i-j),.21) for i in range(j+1,4)); n.z+=.055*v; n.rot+=5*v*(-1)**j
        n=sh.L[3][0]; an=ramp(p,JUMP-.16,JUMP-.04)*(p<JUMP); n.sz*=1-.16*an; n.sx*=1+.10*an; n.z-=.05*an
        if p>=JUMP: u=p-JUMP+.04; n.x=LP[3][0]-.42*u; n.z=LP[3][1]+6.2*u-2.6*u*u; n.rot=8+38*u; n.sz=n.sz*(1+.10*math.exp(-u*5))
        for i,(q,x,z,r0,k_,off) in enumerate(LV):
            h=sum(a*hop(p-tx-.03*(i%4),.17+.10*a)*(.045+.075*a*(i%3!=1)) for tx,a in zip(T,AM)); q.x=x; q.z=z+k_*h; q.rot=r0+sum(55*a*k_*(-1)**i*out((p-tx)/.3)*(p>tx) for tx,a in zip(T,AM)); q.yaw=q.pitch=0; v=p-T[3]-.26-.05*(i%4)
            if off and v>0: q.x=x+.15*math.sin(v*3.6+i)-.15*math.sin(i); q.z=z-.62*v-.10*abs(math.sin(v*3.6+i)); q.d=.72+.012*i; q.rot+=50*math.sin(v*3.6+i); q.yaw=45*math.sin(v*5+i)
        u=p-WIN; on=0. if u<0 else (1.25 if u<.08 else .15 if u<.16 else 1.); pane.glow=.62*on; glow.power=.55*on; pane.color=lin('#f0c27a' if on else '#2b2f55'); hd=ramp(p,WIN+.20,WIN+.55); who.visible=hd>0; who.x=.0+.05*hd; who.z=2.62+.45*hd; who.rot=-9*ramp(p,WIN+.55,WIN+.75)
        for i,n in enumerate(('두부','미용실','쌀','국밥')): R['signs'][n].set(.55*ramp(p,T[3]+.1+.12*i,T[3]+.5+.12*i),0)
        z=smoother(t/c.dur); x=-.39-.08*z; look(S,x,1.50,10.6-.35*z,x,1.62,.6,fov=33.5,ap=.045,focus=9.2)
    return up

# =====================================================================================================================
# BLOCKING OF s1c..s1g FOR THE REPLAY (s5r.py). x right, d toward the audience, times in seconds inside the shot.
# Everything named here can be imported: from s1 import BATH,TALK,ROOM1,GATE,meal,pill,gatelane,HB,WF,...
# ---------------------------------------------------------------------------------------------------------------------
# s1c bath house: bath(S,t=0). left door x=-1.0 = 여탕, right door x=+1.0 = 남탕. HB stands between the doors, W in front of the wrong (right) door.
BATH=dict(hb=(0.,.42),w0=(1.16,.40),w1=(-.86,.86),hand_on_curtain=.60,shout=.85,heads_turn=1.34,hides_face=1.50,shuffle=(1.66,2.8))   # passers-by: man x=-1.85, kid x=-1.42, woman x=1.72, all d about 2; her armL (screen left) is on the left half of the right curtain
# s1e two-shot on the lane: W left, HB right.
TALK=dict(w=(-.52,1.60),hb=(.60,1.25),shift=-5.0,steps_up=(0.,.36),finger=.36,he_turns=.62,bend=(1.95,2.45),ear=2.42,puff=(3.12,3.45),gives_up=3.5)   # background: S,R,_=lane_walk(c,shift=-5.0) (soup shop behind her, salon behind him)
# s1f the room: room(S,cal='21'), table where it always is (x=.10, d=1.30, top z=.40). W sits left, HB right, dinner untouched on the table.
ROOM1=dict(cal='21',w=(-.84,1.00),hb=(1.04,1.00),lamp=(-.02,-.40),shout=3.10,pill_at_lips=2.95,pill_stops=3.13,pill_down=(4.45,4.85))   # both sit(); lamp = r.lamp.parent.x,.d on the table; dinner = meal(r.table); her pill = pill(hand) in armR (the hand towards him), the glass of water = glass_in(hand) in armL from the start (meal().glass is hidden); bag held under his brim, hat up (hatz 0); from 2.2 on the bag is still and the brim leans over to her: he looks at her, not at the bag
# s1g the low gate: stands across the lane, turned 50 degrees (right post near us). Beam lowered to his forehead.
GATE=dict(x=.62,d=1.30,yaw=50.,h=1.78,beam=1.54,hb0=(-1.35,1.30),hb_bump=(.30,1.30),w=(-1.05,1.42),shout=.50,looks_back=.80,bump=1.75,oikku=2.15,crouched=2.45,w_turns=(1.95,2.25))
# =====================================================================================================================
# ---------------------------------------------------------------- acting helpers
def spring(u,f=3.,k=6.): return 0. if u<=0 else math.exp(-u*k)*math.sin(u*f*2*math.pi)          # a wobble that starts at 0 and dies away
def waist(p,rot,zp=.6,x=0.,z=0.): r=math.radians(rot); p.hip.rot=rot; p.hip.x=x+math.sin(r)*zp; p.hip.z=z+zp*(1-math.cos(r))   # bow from the waist
def sink(p,y):
    """knees bend: the coat comes down over the legs, the feet stay where they are"""
    p.root.z=-y
    for l in p.legs: l.z=l._z+y
def aim(arm,ang): arm['hand'].rot=ang-arm['up'].rot-arm['lo'].rot                                 # direction of the hand on the picture: 0 down, 90 right, 180 up
def finger(p,arm,L=.07,w=None):
    """raised index finger for pointing or shushing (continues the hand)"""
    w=w or (.034 if p.H<1.6 else .040); n=arm['hand'].node(d=.004); p.S(n,stroke([(-.004,-.045),(.0,-.05-L*.6),(.002,-.05-L)],[w*1.1,w,w*.86]),mix(p.skin,SKIN2,.35)); return n
def steps_of(c,dist,step,a,b,name,gain=.5,pan=0.,note=''):
    """a foot lands whenever the distance walked passes (k+1/2) steps"""
    k0=None
    for i in range(int(a*24),int(b*24)+1):
        k=math.floor(dist(i/24)/step-.5)
        if k0 is not None and k!=k0: c.snd(name,i/24,gain,pan,note)
        k0=k
def hand(p,arm,x,z,ang,d=None,s=1.,elbow=None):
    """key pose of an arm: wrist at (x,z) from the feet, hand pointing to `ang` (0 down, 90 right, 180 up, 270 left), d = depth in front of the body, s = size of the hand. Use with kf(): hand(w,w.armR,*kf(t,(0,A),(1,B)))"""
    p.reach(arm,x,z,0,elbow); aim(arm,ang); arm['hand'].sx=arm['hand'].sz=s
    if d is not None: arm['up'].d=d
def turnto(p,arm,A,B,k,way=0,ea=None,eb=None):
    """arm on its way from the key pose A to B (both as for hand()): it turns at shoulder and elbow, so that no pose in between folds up. way: the forearm turns to larger angles (1), to smaller ones (-1) or the short way (0); ea, eb: side of the elbow in A and B"""
    q=[]
    for P,e in ((A,ea),(B,eb)): hand(p,arm,*P,elbow=e); u=arm['up'].rot; q.append((u,u+arm['lo'].rot,P[2]))
    sh=lambda a,b:(b-a+180)%360-180; go=lambda a,b:(b-a)%360 if way>0 else -((a-b)%360) if way<0 else sh(a,b); a,b=q
    u,f,h=a[0]+sh(a[0],b[0])*k,a[1]+go(a[1],b[1])*k,a[2]+go(a[2],b[2])*k; p.bend(arm,u,f-u,h-f); arm['up'].d=A[3]+(B[3]-A[3])*k; arm['hand'].sx=arm['hand'].sz=A[4]+(B[4]-A[4])*k
class HB(Husband):
    """the husband of scene 1: brim down. The ears are cut off where the brim covers them, so that no tip looks out above it"""
    def build(s): s.ears=None; super().build(); e=union(ell(-.232,.2,.04,.055),ell(.232,.2,.04,.055)); s.ears=(s.head.sheets[0],s.S(s.head,clip(e,box(-1,-1,1,.226)),SKIN2,d=-.004)); s.hatz(1)
    def hatz(s,down=0.,tilt=0.):
        super().hatz(down,tilt)
        if s.ears: s.ears[0].visible=down<=.5; s.ears[1].visible=down>.5
        return s
class WF(Wife):
    """the wife with more faces: eyes='lid' with s.lid 0 shut .. .5 tired .. 1 open .. 1.2 wide and pupils that really wander, eyes='squeeze', s.puff 0..1 blown cheeks"""
    def build(s,**k): s.puff=0.; s.lid=1.; super().build(**k)
    def draw_face(s):
        e=s.eyes; own=e in('lid','squeeze'); lid=s.lid
        if own: s.eyes='shut' if e=='squeeze' or lid<.14 else 'open'
        super().draw_face(); shut=s.eyes=='shut'; s.eyes=e; F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); X=lambda x:x*sq+t*.105
        if own:
            if e=='squeeze': del F.sheets[6]; del F.sheets[4]
            elif not shut: del F.sheets[8:11]; del F.sheets[4:7]
            for k in (-1,1):
                ex,ez=X(k*.092),.232
                if e=='squeeze': s.S(F,stroke([(ex+k*.032,ez+.020),(ex-k*.024,ez-.001),(ex+k*.032,ez-.020)],[.007,.013,.007],tension=.15),INKC,d=.004,th=.002,wob=0)
                elif not shut:
                    r=.021+.0035*max(0,lid-1)/.2; px,pz=ex+lx*.012,ez+lz*.011; zl=ez+.031+(.0085 if lz>0 else .005)*lz-(1-min(lid,1.2))*.042; a,b=(ex-.036+lx*.003,zl-.019),(ex+.036+lx*.003,zl-.022); L=[a,(ex-.004+lx*.004,zl),b]
                    s.S(F,clip(ell(px,pz,r*.86,r),poly([(p[0],p[1]) for p in curve(L,10,.5,False)]+[(b[0],ez-.1),(a[0],ez-.1)])),INKC,d=.004,th=.002,wob=0,gcon=.02)
                    if pz+.008<zl-.008: s.S(F,ell(px-.006,pz+.008,.0062),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.10,flags=0)
                    s.S(F,stroke(L,[.006,.012,.006]),INKC,d=.006,th=.002,wob=0)
        if s.puff>.02:
            q=s.puff
            for k in (-1,1): s.S(F,ell(X(k*.165),.108,.082+.052*q,.080+.030*q),s.skin,d=-.009,th=.006,wob=0,bevel=.8,round=.02); s.S(F,ell(X(k*(.165+.030*q)),.126-.006*q,(.058+.022*q)*sq,.044+.020*q),mix(BLUSH,'#e0503c',.25*q),d=.003,th=.003,wob=0,bevel=.4,round=.02,trans=.2)
def face(p,t,lid=1.,look=(0,0),turn=0.,brow=0.,mouth_='shut',puff=0.,eyes=None,seed=0,blink=True):
    """acting for WF: like film.act, with lids"""
    if eyes is None and blink and lid>.3 and blinks(t,seed): lid=0.
    lid=round(max(0.,lid),2); puff=round(puff,2)
    if (p.lid,p.puff)!=(lid,puff): p.lid,p.puff=lid,puff; p._st=None
    act(p,t,eyes=eyes or 'lid',mouth_=mouth_,look=look,turn=turn,brow=brow,blink=False)
class Bits:
    """scraps of paper that fly up from a point at time t0 and fall. set(t) is a pure function of t"""
    def __init__(s,parent,shapes,colors,n,at,t0,v=1.6,up=1.2,g=4.2,spread=(20,160),size=(.8,1.2),d=0.,life=.9,floor=None,seed=0,ppu=420,emi=0.,**k):
        r=np.random.default_rng(seed); s.P=[]; s.t0,s.at,s.g,s.life,s.floor=t0,at,g,life,floor
        for i in range(n):
            q=parent.sheet(shapes[i%len(shapes)],colors[i%len(colors)],d=d+.004*i,ppu=ppu,wob=0,th=k.get('th',.006),emi=colors[i%len(colors)] if emi else None,glow=emi,glowlo=1.,flags=k.get('flags',CAST|PUPPET)); a=math.radians(spread[0]+(spread[1]-spread[0])*(i+r.uniform(.2,.8))/n); w=v*r.uniform(.65,1.15); s.P.append((q,w*math.cos(a),w*math.sin(a)*up,r.uniform(*size),r.uniform(0,360),r.uniform(-500,500),r.uniform(.75,1.1)*life)); q.visible=False
    def set(s,t):
        u=t-s.t0
        for q,vx,vz,k,r0,w,L in s.P:
            q.visible=0<=u<L
            if not q.visible: continue
            f=(1-math.exp(-2.6*u))/2.6; z=s.at[1]+vz*f-.5*s.g*u*u
            if s.floor is not None: z=max(z,s.floor)
            q.x=s.at[0]+vx*f; q.z=z; q.rot=r0+w*f; q.yaw=50*math.sin(u*9+r0); q.sx=q.sz=k*over(min(1,u/.10),1.2)*(1-smooth((u/L-.72)/.28))+1e-3
def block(parent,ch,size,ppu=360,font='jua-400',d=0.,rim='#fff1dc',glow=.22):
    """one shouted letter as an object: the same paper as film.Shout"""
    g=affinity.scale(letter(ch,font),size,size,origin=(0,0)); n=parent.node(d=d); n.sheet(solid(g.buffer(size*.070,quad_segs=8).buffer(-size*.015),size*.036),rim,d=0,ppu=ppu,wob=0,th=.02,round=.016,emi=rim,glow=glow*.55,glowlo=1.); n.sheet(g,PERSIMMON,d=.03,ppu=ppu,wob=0,th=.03,round=.02,bevel=1.3,emi=PERSIMMON,glow=glow,glowlo=1.); n.g=g
    for q in n.sheets: q.flags|=PUPPET
    return n

def defocus(S,node,cam_d,focus,ap,skip=()):
    """paint the blur of the lens into sheets that are far out of focus: soft edges instead of noisy lens samples. cam_d = d of the camera, focus = distance that is sharp.
    Call it once after building (and keep the real aperture small)"""
    for nd,M in node.walk():
        if nd in skip: continue
        for q in nd.sheets:
            t=cam_d-(M[2,3]+q.d*(1 if abs(M[2,2])>.5 else 0)); r=ap*abs(t-focus)/focus*.5
            if q.alpha is None or not hasattr(q,'g') or r<.006 or getattr(q,'_soft',0): continue
            k=float(np.linalg.norm(M[:3,0])); ppu=5/(3*r/k); a,b=raster(q.g,ppu); q.alpha=mask_tex(gaussian_filter(np.pad(a,0),1.67)); q.b=b; q.th=0; q._soft=1; q.ink=None; q.gcon*=.35; q.gbump*=.3
def defocus_sign(g,r,t=0.):
    """the writing of a sign, out of focus by r units"""
    b=g.face.b; W,H=int((b[2]-b[0])*g.R),int((b[3]-b[1])*g.R); m=glyph.text((W,H),g.txt,g.font,g.size*g.R,t,seed=g.seed,crawl=.9,vertical=g.vertical,track=g.track); g.face.ink=mask_tex(cv2.GaussianBlur(m,(0,0),r*g.R)); g._k='soft'
# ================================================================ s1b
@shot('s1b',exp=1.10)
def s1b(c):
    """close-up. W x=-1.35, d=2.6; HB out of focus behind her under the lanterns, very pleased with himself.
    letter lands .35, she looks up .85-1.45, slow blink 1.5-1.95, looks at him 2.0, sigh 2.2-2.75, shakes her head 2.82, letter slides off 2.95"""
    S,R=lane(c); X=-1.35; HIT=.35; SH=2.82
    for n,s in R['signs'].items(): s.set(1. if n=='행복약국' else .55,0)
    m=HB(S,x=X+1.15,d=1.30); m.bend(m.armR,136,-14); act(m,0,turn=.5,eyes='shut',mouth_='smile'); defocus(S,S,6.8,4.2,.115)
    for n in ('행복약국','미용실'): [defocus_sign(g,.036) for g in (R['signs'][n].L if n=='행복약국' else [R['signs'][n]])]
    w=WF(S,x=X,d=2.6,ppu=900); w.behind(); L=block(w.head,'국',.52,ppu=800,d=.010); L2=block(w.root,'국',.52,ppu=800,d=.30)
    face_light(S,X+.95,1.62,3.7,1.35,r=.4); lb=w.head.light(Light(0,.74,.30,.05,'#ff7a35',r=.15,range=1.2)); face_light(S,X+1.5,1.75,2.2,.9,r=.3,range=1.7)
    dust=[Bits(w.root,[flower(0,0,.022,0,5),ell(0,0,.016,.010),ell(0,0,.012)],['#fff1dc',HAIR,PERSIMMON],5,(k*.16,1.40),HIT,v=1.9,up=1.,spread=(20,62) if k>0 else (118,160),d=-.03,life=.6,g=5.,ppu=700,seed=k+3) for k in (-1,1)]
    c.snd('drop_letter',HIT,.9,.0,'one big paper letter lands on soft curls: a dull, soft paper thud'); c.snd('sigh',2.30,.5,0,'W: tiny sigh through the nose'); c.snd('paper',2.92,.5,-.1,'the paper letter slides off her hair')
    def up(t):
        p=twos(t); u=p-HIT; off=SH+.10; hit=0 if u<0 else math.exp(-u*7)*math.cos(u*21); q=.27*hit+(.075*(1-smooth((p-off)/.2)) if u>=0 else 0)-.085*spring(p-off-.04,2.7,4.2)          # q: how flat the perm is
        sigh=ramp(p,2.18,2.42)-ramp(p,2.45,2.78)*1.5+ramp(p,3.0,3.5)*.5; dip=0 if u<0 else -.045*hit-.012*(1-smooth((p-SH)/.3)); sk=kf(p,(SH-.12,0.),(SH+.02,.40),(SH+.18,-.66),(SH+.36,.34),(SH+.54,-.08),(SH+.66,0.))
        w.hf.sz=1-q; w.hf.sx=1+.50*q; w.hf.z=.03*max(0,q-.08)
        for g in (w.hairb,w.head.sheets[1]): g.sz=1-.85*q; g.sx=1+.45*q
        w.neck.z=.80+dip+.006*sigh; w.neck.rot=(-3.2*smooth(u/.12)*(u>0)*(1-smooth((p-SH)/.2)))+5*sk; w.hip.sz=1+.016*sigh+.002*math.sin(p*1.8)-.02*max(0,hit); w.hip.sx=1-.004*sigh
        for a in (w.armL,w.armR): a['up'].z=.74+.018*sigh
        lid=kf(p,(HIT-.04,1.),(HIT,.0),(.60,.0),(.72,1.15),(1.42,1.12),(1.62,.0),(1.80,.0),(2.02,.62),(2.40,.55),(2.52,0.),(SH+.42,.0),(3.38,.62),(3.7,.60)); lx=kf(p,(.74,0.),(.88,.2),(1.6,.2),(1.95,1.7),(2.4,1.7),(3.28,.0)); lz=kf(p,(.74,0.),(.88,2.1),(1.5,2.1),(1.9,.2),(2.4,.3),(3.3,-.1))
        face(w,p,lid=lid,look=(lx,lz),turn=.10+.26*ramp(p,1.95,2.15)-.26*ramp(p,2.9,3.2)+sk,brow=kf(p,(.6,0),(.8,.9),(1.5,.7),(2.0,-.3),(2.8,-.5),(3.4,-.2)),blink=False)
        # the letter: falls, sits in the curls, slides off over her shoulder
        s=p-off; fly=s>=0; L.visible=not fly; L2.visible=fly
        if u<0: v=clamp((p+.02)/(HIT+.02)); L.x,L.z,L.rot=-.03*(1-v),2.05-(2.05-.80)*inn(v,1.7),-26*(1-v)
        else: L.x,L.z,L.rot=.02*sk,.822-.62*q,5+5*spring(u,3.2,6)+9*sk
        if fly: v=s; L2.x=-.02-.80*out(v/.6,1.4); L2.z=1.50+.12*math.sin(math.pi*clamp(v/.24))-4.2*max(0,v-.08)**2*1.5; L2.rot=8+190*v; L2.yaw=25*math.sin(v*8)
        lb.power=.05*(not fly); [b.set(p) for b in dust]
        # he is pleased with himself: the arm comes down, both hands on the hips, rocks on his heels
        k=1-ramp(p,.75,1.35); h=ramp(p,1.25,1.75,lambda x:over(x,1.2)); m.bend(m.armR,8+128*k+26*h,-6-8*k-86*h); m.bend(m.armL,-7-27*h,6+86*h); m.neck.rot=2.5*math.sin(p*2.6)-3*k; m.hip.rot=1.6*math.sin(p*2.6)*h; m.hip.sz=1+.008*math.sin(p*3.1)
        z=smoother(t/c.dur); look(S,X+.34-.05*z,1.20,6.8-.24*z,X+.34-.05*z,1.235,2.6,fov=29.5,ap=.016,focus=None)
    return up

# ================================================================ s1c
@shot('s1c',exp=1.08)
def s1c(c):
    """bath house, frontal like a picture book. Constants: BATH. W hesitates between two identical doors, her hand is already on the wrong curtain; he calls and points, everybody freezes and looks; she hides her face and shuffles to the other door"""
    S=c.S; b=bath(S,0.); B=BATH; T=c.syl('h2'); HT=B['heads_turn']; HF=B['hides_face']; TR=B['shuffle'][0]; W0,W1=B['w0'],B['w1']
    m=HB(S,x=B['hb'][0],d=B['hb'][1],ppu=440); finger(m,m.armL); w=WF(S,x=W0[0],d=W0[1],ppu=440)
    P=[(Man(S,x=-2.24,d=1.92,ppu=420),.30,1,1),(Kid(S,x=-1.78,d=2.12,ppu=420,scale=.74),.27,1,2),(Woman(S,x=2.06,d=1.95,ppu=420),.26,-1,3)]
    for q,_,_,_ in P: q._x=q.root.x
    sh=Shout(S,'여탕',T,(-.10,1.45),[(-1.36,2.30,.66,-7),(-.72,2.34,.66,6)],d=1.05,hold=1.1)
    face_light(S,.2,1.9,3.2,1.9,r=.5,range=3.4); face_light(S,1.3,1.6,2.0,1.2,r=.4,range=2.0)
    for x in T: c.snd('pop',x,1.,-.3)
    c.snd('cloth',B['hand_on_curtain'],.35,.4,'her hand touches the door curtain'); c.snd('gasp',HT,.4,0,'three people stop walking at once: one last footstep, then silence'); c.snd('cloth',HF,.5,.4,'her hands clap over her face')
    sx=lambda t:kf(t,(TR,W0[0]),(c.dur,W1[0]),f=lambda x:x*(.55+.45*x)); steps_of(c,lambda t:W0[0]-sx(t),.15,TR,c.dur,'step_rubber',.6,.2)
    REST=(.152,.448,-54,-.03,1.); CURT=(-.455,.985,196,.02,1.12); HIDER=(.085,.930,196,.135,1.5); HIDEL=(-.085,.945,164,.145,1.5); RESTL=(-.152,.448,54,-.03,1.)
    def up(t):
        p=twos(t); st=min(p,HT)
        # passers-by walk through the picture and stop in the middle of a step, then only their heads move
        x=sx(p); hd=out((p-HT)/.17,2)
        for i,(q,v,s_,k) in enumerate(P):
            q.root.x=q._x+s_*v*st; walk(q,p,v*st,step=.24,sway=2.6); tw=max(-1.,min(1.,(x-q.root.x)*.9)); act(q,p,turn=(1-hd)*.35*s_+hd*tw*(.92+.0*i),look=(hd*tw,.1*hd),mouth_='u' if hd>.4 and p<HT+1.15+.12*i else ('smile' if i!=2 else 'shut'),brow=hd*.8,seed=k+4,blink=p<HT or p>2.2); q.neck.rot=-3*hd*tw; q.root.z=.018*spring(p-HT,2.5,9)
        # he sees where she is going, breathes in, calls and points to the other door
        no=ramp(p,.52,.62); k=over(ramp(p,T[0]-.20,T[0]+.05,lambda x:x),1.4) if p>T[0]-.20 else 0; an=ramp(p,.60,.70)-ramp(p,.74,.86); pu=sum(math.exp(-abs(p-x)*9) for x in T); cl=ramp(p,1.75,2.15)
        m.bend(m.armL,-7+4*an-(88-22*cl)*k-5*pu,6-6*k); turnto(m,m.armR,(.262,.64,0,-.012 if p<1.72 else .05,1.),(.355,1.235,202,.11,1.12),smoother((p-T[0]+.18)/.21) if p<1.72 else 1-smoother((p-1.72)/.33),way=-1,eb=-1)      # beside the mouth, elbow down: the arm never crosses his face
        fo=max(-1.,min(1.,x*.95)); act(m,p,turn=(-.35+.95*no)*(1-cl)+fo*cl,eyes='shut',mouth_=mouth('h2',p-c.at('h2'),'shut' if p<1.8 else 'smile'),seed=1); m.hip.sz=1+.012*an+.004*math.sin(p*2); m.neck.rot=2.5*pu-4*no*(1-k)*(p<.9)+3*math.sin(clamp((p-2.0)/.5)*math.pi)*(p>2.0); m.hip.rot=2.2*k*(1-cl); m.hip.z=.02*an+.03*spring(p-T[0]+.02,2.2,7)
        # she: left curtain? right curtain? this one. Then the shout
        w.root.x=x; w.root.d=W0[1]+(W1[1]-W0[1])*smooth((p-TR)/.30); j=p-T[0]; fr=smooth((p-HF+.06)/.14); mv=smooth((p-TR)/.2)
        if p<TR: stand(w)
        else: walk(w,p,W0[0]-x,step=.15,sway=4.5,lift=.045,legs=17)
        w.hip.rot+=5*mv+1.2*ramp(p,.38,.52)*(p<HF); w.root.z=.055*math.sin(math.pi*clamp((j-.02)/.20))*(j>.02)
        turnto(w,w.armR,REST,HIDER,ramp(p,HF-.06,HF+.09),way=-1)
        if p<.60: turnto(w,w.armL,RESTL,CURT,ramp(p,.40,.60),way=-1)
        else: hand(w,w.armL,*kf(p,(HF-.04,CURT),(HF+.09,HIDEL)))
        tu=kf(p,(.0,-.78),(.24,-.78),(.40,.66),(T[0]+.05,.66),(T[0]+.20,-.55),(HT+.04,-.55),(HT+.14,.5),(HF,.0),(HF+.1,-.12)); w.neck.z=.80-.045*fr; w.neck.rot=kf(p,(.24,4),(.40,-4),(.9,-4),(1.05,3),(HF,0),(HF+.12,3))+2*math.sin(p*17)*mv
        face(w,p,lid=1. if j<0 else 1.2,eyes='squeeze' if p>HF-.02 else None,look=kf(p,(0,(-1.2,1.0)),(.18,(-1.2,1.0)),(.30,(1.2,1.0)),(T[0]+.04,(1.2,1.0)),(T[0]+.14,(-1.4,.4)),(HT+.02,(-1.4,.2)),(HT+.1,(1.6,-.3)),(HF,(0,-1))),turn=tu,brow=.5 if j<0 else .9,mouth_='shut' if j<0 else 'u' if p<HF else 'sad',seed=6,blink=False)
        for i,pn in enumerate(b.cur[1].panels): pn.rot=-(5.*ramp(p,.52,.70)*(p<HF-.02)+7*math.exp(-max(0,p-HF)*2.6)*math.cos((p-HF)*8.5)*(p>=HF-.02))*(.2 if i else 1.)
        sh.set(p); z=smoother(t/c.dur); look(S,0,2.60,9.60-.30*z,0,1.335,0,fov=33.5,ap=.03,focus=9.1)
    return up

# ================================================================ s1d
def lane_walk(c,shift=0.,**k):
    """the lane with the shops in the order pharmacy, tofu, rice, soup, salon, so that three signs pass one after another. returns S,R,{word: x of its sign}"""
    S,R=lane(c,**k); sg=R['signs']
    for n,x in (('pharm',-2.72),('tofu',-.10),('rice',2.02),('soup',3.84),('salon',5.90)): R[n].x=x+shift
    sg['쌀'].n.x,sg['쌀'].n.z=.60,1.60; sg['국밥'].n.x=.72; return S,R,{'두부':shift-.10+1.0,'쌀':shift+2.02+.60,'국밥':shift+3.84+.72}
@shot('s1d',exp=1.14)
def s1d(c):
    """they walk to the right (1.5 u/s, slower at the end), the camera travels along. HB in front reads out every sign: 두부 .18, 쌀 1.19, 국밥 2.19; W two steps (1.13) behind, eyes on the ground, the slip in the hand in which s1e shows it again;
    a woman and a boy in front of the rice shop stare; W hides behind her free hand and presses the slip to her chest (2.85); the boy points like him (3.3); HB rubs his belly and looks back whether she is still there (3.3)"""
    S,R,SX=lane_walk(c,moon=(2.9,2.95,.27)); T=c.syl('h7'); V=1.5; X0=-.34; GAP=1.13; SEE=2.74
    hx=lambda t:X0+V*(t if t<2.9 else 2.9+(1-math.exp(-(t-2.9)*.62))/.62)
    m=HB(S,x=X0,d=1.32,ppu=430); finger(m,m.armR); w=WF(S,x=X0-GAP,d=1.62,ppu=430); w.slip=slip(w,w.armL['hand'],w=.15,h=.19,word=PHARM,flip=True)
    for n,s in R['signs'].items(): s.set(1. if n=='행복약국' else .62,0)
    Q=[(Woman(S,x=3.46,d=.62,ppu=380),.0),(Kid(S,x=2.98,d=.74,ppu=380,scale=.72),.1)]
    for x in (-1.0,.55,2.1,3.65,5.2): S.light(Light(x,1.9,3.7,1.75,'#ffcf9a',r=.45,range=3.1))
    sh=[Shout(S,word,T[a:b],(hx(T[a])+.12,1.34),[(SX[word]+dx,z,.40,r) for dx,z,r in sp],d=1.0,hold=.50) for word,a,b,sp in (('두부',0,2,[(-.20,2.02,-6),(.20,2.05,5)]),('쌀',2,3,[(.02,2.10,-5)]),('국밥',3,5,[(-.20,2.02,-5),(.21,2.05,6)]))]
    tw,_=branch(S,7.25,2.95,1.,4.0)      # against the dark eaves the twig has to be lighter, and every fruit gets its stalk
    for q in tw.sheets[:2]: q.color=lin('#8d7470')
    for x,z,zt in ((-1.0,-.66,-.42),(-1.75,-.58,-.44),(-2.2,-.9,-.66),(-1.62,-1.12,-.92)): tw.sheet(stroke([(x,z+.07),(x+.01,zt)],[.020,.026]),'#b89a86',d=.02,ppu=160,emi='#a87a60',glow=.10)
    for x in T: c.snd('pop',x,.7,.35)
    steps_of(c,lambda t:hx(t)-X0,.5,0,c.dur,'step_shoe',.7,.1); steps_of(c,lambda t:hx(t)-X0,.375,0,c.dur,'step_rubber',.45,-.3); c.snd('paper',SEE+.12,.3,-.3,'the slip rustles when she hides')
    ang=lambda x,s_:math.degrees(math.atan2(SX[s_]-x-.235,-(1.52-1.20)))
    PTR=(('두부',T[0],T[1]+.42),('쌀',T[2],T[2]+.55),('국밥',T[3],T[4]+.40)); HIDE=(.236,1.00,187,.15,1.14)
    def up(t):
        p=twos(t); x=hx(p); D=x-X0; m.root.x=x; w.root.x=x-GAP; ph=walk(m,p,D,step=.5,sway=2.6,lift=.06,legs=24); walk(w,p,D+.1,step=.375,sway=3.6,lift=.05,legs=22)
        # his arm swings from sign to sign
        rest=14+20*math.sin(ph); a=rest; b=-10
        for k,(n,t0,t1) in enumerate(PTR):
            if p>t0-.22: g=over(clamp((p-t0+.22)/.24),1.6)-smooth((p-t1)/.30); A=max(92,min(150,ang(x,n))); a=rest+(A-rest)*g; b=-10*(1-g)-4*g; break_=k
        pu=sum(math.exp(-abs(p-q)*9) for q in T); m.bend(m.armR,a+4*pu,b); bk=ramp(p,3.18,3.42); be=ramp(p,2.86,3.10)*(1-ramp(p,3.9,4.2)); m.armL['up'].d=.075 if be>.05 else -.04
        if be>.02: hand(m,m.armL,*kf(be,(0,(-.30,.66,-6,.075,1.)),(1,(-.02+.035*math.cos(p*15),.80+.03*math.sin(p*15),62,.075,1.))))
        else: m.bend(m.armL,-9+16*math.sin(ph+math.pi),8)
        act(m,p,turn=.35+.3*min(1,pu)-1.45*bk,eyes='shut',mouth_=mouth('h7',p-c.at('h7'),'smile' if p>2.85 else 'shut'),seed=1); m.neck.rot=-3*pu+3.5*bk; m.hat.rot=1.5*pu; m.hip.rot+=-2.2
        # she: eyes on the ground, starts at every shout, looks round, sees that people are staring
        fl=sum(math.exp(-(p-q)*7)*(p>=q) for q in (T[0],T[2],T[3])); hi=out((p-SEE-.08)/.16,2)
        w.hip.sz=1-.035*min(1,fl); w.neck.z=.80-.030*min(1,fl)-.03*hi-.012; w.neck.rot=-4+4*hi; w.hip.rot+=-2.5
        lk=kf(p,(1.42,(0,-1.7)),(1.52,(-1.6,.2)),(1.82,(-1.6,.2)),(1.95,(0,-1.7)),(2.40,(0,-1.7)),(2.52,(1.6,.7)),(SEE+.10,(1.6,.7)),(SEE+.24,(.6,-1.8)),(3.5,(.6,-1.8)),(3.62,(1.5,.6)),(3.86,(1.5,.6)),(3.98,(.5,-1.8))); tu=kf(p,(1.46,.22),(1.62,-.62),(1.84,-.62),(2.02,.22),(2.44,.22),(2.58,.62),(SEE+.10,.62),(SEE+.28,-.10),(4.2,-.10)); li=kf(p,(1.42,.55),(1.50,1.),(1.84,1.),(1.95,.55),(2.40,.55),(2.50,1.2),(SEE+.08,1.2),(SEE+.2,.5),(3.5,.5),(3.6,.9),(3.86,.9),(3.96,.4))
        face(w,p,lid=li if fl<.72 else 0.,look=lk,turn=tu,brow=.4+.5*(li>1.1),mouth_='u' if 2.50<p<SEE+.2 else ('sad' if hi>.5 else 'shut'),blink=False)
        sw=math.sin(ph*1.33); turnto(w,w.armR,(.292+.035*sw,.50+.006*sw,20+13*sw,.05,1.),HIDE,over(clamp((p-SEE-.02)/.18),1.2),ea=1,eb=-1);      # the elbow stays outside, her face stays free
        hand(w,w.armL,*kf(p,(SEE+.02,(-.300+.008*sw,.585-.012*abs(sw),174+3*sw,.085)),(SEE+.22,(-.246,.622,180,.085))))
        for i,(q,e) in enumerate(Q):
            on=smooth((p-T[2]-.10-e)/.18); hw=w.root.x if p>2.45+e else x; tw=max(-1,min(1,(hw-q.root.x)*.75)); act(q,p,turn=-.15*(1-on)+tw*on,look=(tw*1.4*on,.3*on*(i==1)),mouth_='smile' if i and p>1.5 else ('u' if on>.5 and p>2.4 else 'shut'),brow=.7*on,seed=8+i); breathe(q,p+i)
        kp=over(clamp((p-3.22)/.2),1.6); Q[1][0].bend(Q[1][0].armR,6+116*kp,-5-6*kp); Q[1][0].root.z=.06*abs(math.sin((p-3.22)*8.4))*(p>3.22)
        [s.set(p) for s in sh]
        cx=hx(t-.06 if t>.06 else 0)-.30+.10*smoother(t/c.dur); look(S,cx,1.36,10.0,cx,1.10,.9,fov=28.2,ap=.05,focus=8.6)
    return up

# ================================================================ s1e
def ear(p,side=-1,k=1.35):
    """a big listening ear on one side of his head"""
    n=p.head.node(x=side*.232,z=.17,d=.006); p.S(n,ell(side*.012,0,.052*k,.066*k,side*-12),SKIN2,d=0,bevel=1.4); p.S(n,ell(side*.010,-.002,.028*k,.040*k,side*-12),mix(SKIN2,'#9c5a3c',.45),d=.006,th=0,wob=0,flags=0); return n
@shot('s1e',exp=1.10)
def s1e(c):
    """two-shot, medium close. Constants: TALK. She steps up, finger on her lips; he bends down and cups the ear that is turned to her (armL, screen left)"""
    K=TALK; S,R,_=lane_walk(c,shift=K['shift']); TW=c.syl('w1'); T3=c.syl('h3'); B0,B1=K['bend']; E=K['ear']; PF=K['puff'][0]; GU=K['gives_up']; CD=5.4
    for n,s in R['signs'].items(): s.set(.8,0)
    defocus(S,S,CD,3.8,.085); [defocus_sign(R['signs'][n],.018) for n in ('국밥','미용실','쌀')]
    m=HB(S,x=K['hb'][0],d=K['hb'][1],ppu=900); er=ear(m,-1); fm=finger(m,m.armR); w=WF(S,x=K['w'][0],d=K['w'][1],ppu=900); fi=Hush(w,w.armR,side=-1); slip(w,w.armL['hand'],w=.15,h=.19,word=PHARM,flip=True)      # the slip of s1d is still in her other hand
    face_light(S,.10,1.55,3.3,2.5,r=.5,range=3.6); face_light(S,1.5,1.9,2.3,1.0,r=.4,range=2.4,color='#ffb870')
    st=lambda t:.46*(1-out(t/.36,1.7)); steps_of(c,lambda t:.46-st(t),.20,0,.5,'step_rubber',.7,-.3); c.snd('cloth',B0+.1,.5,.3,'his coat creaks when he bows'); c.snd('puff',PF,.5,-.3,'W: blows up her cheeks'); c.snd('sigh',GU,.7,-.3,'W: lets the air out, gives up')
    HUSH=(.104,.738,182,.125,1.12); SAY=(.120,.664,180,.125,1.12); WAIT=(.112,.734,180,.125,1.12);      # the finger is on the lips; while she speaks it wags just below them; then on the lips again until she gives up
    DOWN=(.300,.420,-4,.03,1.); EAR=(-.345,1.330,186,.150,1.22); SIDEL=(-.268,.64,0,-.012,1.)
    def up(t):
        p=twos(t)
        # she
        x=st(p); w.root.x=K['w'][0]-x; stand(w)
        if p<.36: walk(w,p,.46-x,step=.20,sway=5,legs=18)
        tip=ramp(p,.30,.42)*(1-ramp(p,1.75,2.0)); near=ramp(p,2.05,2.45); hit=(p>=T3[0])*math.exp(-max(0,p-T3[0])*2.2)*(1-ramp(p,3.05,3.2)); pf=over(ramp(p,PF,PF+.26,lambda x:x),1.5)*(1-ramp(p,GU,GU+.16)); de=ramp(p,GU+.02,GU+.30)
        w.root.z=.030*tip*(1 if p<1.0 else .7+.3*abs(math.sin((p-.93)*9))); w.hip.rot+=-4.5*tip+3.5*near*(1-de)+2.5*hit; w.hip.sz=1+.022*pf-.024*de+.003*math.sin(p*2.4); w.neck.z=.80+.012*pf-.022*de; w.neck.rot=-3*tip+4*near*(1-de)+3*hit+5*de; w.hf.x+=0
        wag=11*math.sin((p-.98)*16)*ramp(p,.95,1.05)*(1-ramp(p,1.72,1.9)); hx,hz,ha,hd,hs=kf(p,(.10,DOWN),(.36,HUSH),(.80,HUSH),(.98,SAY),(1.82,SAY),(2.08,WAIT),(GU+.04,WAIT),(GU+.30,DOWN)); hand(w,w.armR,hx,hz,ha+wag,hd,hs); fi.set(.20<p<GU+.14); hand(w,w.armL,-.300-.004*math.sin(p*2.4),.575+.012*hit-.03*de,176+7*hit-6*de,.085)
        eyes='squeeze' if T3[0]+.04<p<3.06 else ('smile' if False else None); lid=kf(p,(.0,1.),(.36,1.08),(2.0,1.),(2.4,1.2),(PF,1.),(PF+.2,.72),(GU,.72),(GU+.14,0.),(GU+.24,.0),(GU+.32,.5)); lk=kf(p,(.0,(1.2,1.2)),(.66,(1.2,1.3)),(.74,(-1.7,.1)),(.90,(-1.7,.1)),(.98,(1.2,1.4)),(1.95,(1.2,1.4)),(2.4,(1.6,.5)),(GU,(1.6,.4)),(GU+.24,(0,-.4)),(3.9,(-.1,-.5)))
        face(w,p,lid=lid,look=lk,turn=kf(p,(0,.55),(.66,.55),(.76,.30),(.88,.30),(.98,.58),(2.45,.62),(GU,.55),(GU+.26,-.05)),brow=kf(p,(0,-.2),(.36,-1.0),(1.9,-.9),(2.4,.5),(PF,-.6),(PF+.2,-1.1),(GU,-1.1),(GU+.2,.35)),mouth_=mouth('w1',p-c.at('w1')) if p<2 else 'shut' if p<GU else ('u' if p<GU+.16 else 'sad'),puff=pf,eyes=eyes,seed=5)
        for q in (w.hairb,w.head.sheets[1]): q.rot=2.2*hit
        w.hf.rot=2.6*hit+1.5*spring(p-T3[0],3.,3.5)
        # he: draws breath for the next sign, arm and chest rise; her 쉿 stops him: he freezes, turns to her, the arm sinks; then he bows and cups his ear
        up_=1-ramp(p,.60,1.0); an=ramp(p,B0-.14,B0)-ramp(p,B0,B0+.14); b=over(ramp(p,B0,B1),1.1); cu=ramp(p,E-.20,E); py=[math.exp(-abs(p-q)*8) for q in T3]; pu=sum(py); SS=TW[0]; br_=ramp(p,-.10,SS-.02)*(1-ramp(p,.66,.98)); st_=spring(p-SS+.04,2.6,5.5)*(p<1.4)
        stand(m); m.armR['up'].d=-.012; m.bend(m.armR,kf(p,(-.12,78.),(SS-.04,151.),(.66,149.),(.84,62.),(1.0,7.),(1.12,10.),(1.24,8.))-9*st_,kf(p,(-.12,16.),(SS-.04,-13.),(.66,-11.),(.84,26.),(1.0,2.),(1.12,-9.),(1.24,-6.))+7*st_,kf(p,(.66,0.),(.84,-14.),(1.04,4.),(1.2,0.))); waist(m,-1.5*up_-1.4*br_-2*an+23*b+1.6*pu,.55); sink(m,-.02*an+.135*b-.012*br_); m.hip.sz=1+.010*an+.020*br_-.012*max(0,st_)+.003*math.sin(p*2)
        hand(m,m.armL,*kf(p,(E-.24,SIDEL),(E,EAR),f=lambda u:over(u,1.1)),elbow=1); m.neck.rot=1.5*up_-2*an+7*b+2.5*pu+1.5*math.sin((p-3.1)*5)*(p>3.1); er.sx=er.sz=max(.01,.62+.38*over(cu,2.4)); er.visible=p>E-.12
        act(m,p,turn=kf(p,(.42,.42),(.66,-.50),(B0,-.45),(B1,-.30)),eyes='shut',mouth_='smile' if p<.08 else 'u' if p<TW[0]-.01 else ('shut' if p<c.at('h3') else mouth('h3',p-c.at('h3'),'smile')),seed=1); m.hat.rot=-2.5*pu
        z=smoother(t/c.dur); look(S,.05,1.24-.05*z,CD-.22*z,.05,1.175-.045*z,1.40,fov=34.5,ap=.012,focus=3.8)
    return up

# ================================================================ s1f
def bowl(p,x,d,w=.26,h=.115,c='#f3eee2',rim='#4f73a3',fill='rice',ppu=620,seed=0):
    """a bowl on a table top; heaped rice, soup or a little dish"""
    n=p.node(x=x,d=d); n.sheet(rrect(-w*.19,-.004,w*.38,.022,.004),mix(c,'#30241c',.18),d=.0,th=.06,ppu=ppu); n.sheet(blob([(-w/2,h,1),(w/2,h,1),(w*.42,h*.42),(w*.20,.014,1),(-w*.20,.014,1),(-w*.42,h*.42)]),c,d=.03,th=.07,ppu=ppu,bevel=1.3,round=.02); n.sheet(rrect(-w/2,h-.015,w,.015,.005),rim,d=.034,th=.004,ppu=ppu,flags=0)
    if fill=='rice': n.sheet(clip(cloud(0,h+.004,w*.41,.072,10,.34,seed=seed),box(-1,h-.03,1,1)),'#fffdf5',d=.012,th=.05,ppu=ppu,bevel=1.5,round=.018)
    elif fill: n.sheet(clip(cloud(0,h-.004,w*.40,.034,9,.5,seed=seed),box(-1,h-.03,1,1)),fill,d=.012,th=.04,ppu=ppu,bevel=1.4,round=.012)
    return n
def meal(tb):
    """dinner for two, not touched yet: rice, soup, side dishes, spoons, a glass of water next to her. tb = r.table (put it on z=tb.h). returns node with .steam(t,blow)"""
    n=tb.node(z=tb.h+.006); bowl(n,-.50,-.10,seed=1); bowl(n,.52,-.10,seed=2); bowl(n,-.235,-.17,w=.22,h=.085,c='#a9793f',rim='#c99b55',fill='#c8743a',seed=3); bowl(n,.27,-.17,w=.22,h=.085,c='#a9793f',rim='#c99b55',fill='#c8743a',seed=4)
    bowl(n,-.10,-.05,w=.17,h=.045,c='#dfe7e4',rim='#8fb0a6',fill='#c93f2c',seed=5); bowl(n,.10,-.05,w=.17,h=.045,c='#dfe7e4',rim='#8fb0a6',fill='#5d8a4a',seed=6)
    for x,k in ((-.345,1),(.37,1)): n.sheet(union(stroke([(x-.012,.012),(x+.10,.010)],[.012,.010]),ell(x-.03,.013,.028,.012)),'#d9a441',d=.0,th=.01,ppu=700)
    g=n.node(x=-.675,d=-.03); g.sheet(poly([(-.036,0),(.036,0),(.045,.125),(-.045,.125)]),'#d6e8ef',d=0,th=.03,trans=.6,ppu=700,gcon=.06); g.sheet(poly([(-.034,.004),(.034,.004),(.041,.088),(-.041,.088)]),'#9cc6da',d=.004,th=.002,trans=.6,ppu=700,gcon=.06,flags=0); n.glass=g
    H,W=220,110; tex=[]; yy,xx=np.mgrid[0:H,0:W]; v=1-yy/H; mid=W/2+W*.17*np.sin(v*5.2+.5)*(.4+v); m=np.exp(-((xx-mid)/(W*(.045+.05*v)))**2)*np.clip(v/.18,0,1)*np.clip((1-v)/.35,0,1)
    for k in range(8): tex.append(mask_tex(m*.62*math.sin(math.pi*(k+.5)/8)))
    S_=[]
    for j,(x,d) in enumerate(((-.50,-.08),(-.235,-.14),(.52,-.08),(.27,-.14))):
        for i in range(2): q=n.sheet(None,'#fff6e6',rect=(-.07,0,.07,.28),d=d,x=x,th=0,flags=NOAO,emi='#ffd9a0',glow=.10,glowlo=1.); q.alpha=tex[0]; S_.append((q,x,(i*.5+j*.23)%1,j*1.7+i*2.6))
    def steam(t,blow=0.):
        for q,x,ph,a in S_: u=(t*.42+ph)%1; q.alpha=tex[min(7,int(u*8))]; q.z=.13+.15*u; q.x=x+.02*math.sin(t*1.7+a)-blow*(.05+.20*u); q.rot=6*math.sin(t*1.3+a)+38*blow; q.sz=.65+.6*u; q.sx=(.9+.5*u)*(1 if a%2<1 else -1)
    n.steam=steam; steam(0.); return n
def pill(p,hand,s=1.):
    """a red and cream capsule at the tips of a hand"""
    n=hand.node(z=-.118,d=.012,sx=s,sz=s); a=rrect(-.046,-.021,.092,.042,.021); q=p.S(n,a,'#fff3d8',d=0,th=.012,bevel=1.4); q2=p.S(n,clip(a,box(-1,-1,.0,1)),'#d8372a',d=.003,th=.010,bevel=1.4); return n
def glass_in(p,hand,s=1.18):
    """a glass of water held by an arm that comes from the side: palm behind it, thumb in front. returns the node of the glass (keep it upright: n.rot=-angle of the hand)"""
    n=hand.node(z=-.088,d=.012); n.sx=n.sz=s; p.S(n,poly([(-.036,-.062),(.036,-.062),(.045,.063),(-.045,.063)]),'#d6e8ef',d=0,th=.02,trans=.6,ppu=900,gcon=.06); p.S(n,poly([(-.034,-.058),(.034,-.058),(.040,.030),(-.040,.030)]),'#8fc0d8',d=.004,th=.002,trans=.6,ppu=900,gcon=.06); p.S(n,ell(0,.030,.040,.006),'#e4f3f8',d=.006,th=0,wob=0,ppu=900); p.S(hand,stroke([(.030,-.022),(.030,-.055),(.018,-.090)],[.030,.030,.025]),mix(p.skin,SKIN2,.25),d=.030); return n
def grip(m,bn,arm,k,w=.25,h=.32,low=-.05):
    """his hand on the edge of the bag: k=-1 left, 1 right. The hand stays at the side of the bag whichever way the bag is turned"""
    a=math.radians(bn.rot); vx,vz=k,low*4; ux,uz=vx*math.cos(a)+vz*math.sin(a),-vx*math.sin(a)+vz*math.cos(a); t=min(w*bn.sx/max(abs(ux),1e-3),h*bn.sz/max(abs(uz),1e-3)); return bn.x+vx*t,bn.z+vz*t
@shot('s1f',exp=1.05)
def s1f(c):
    """the room at night, both at the low table in front of an untouched, steaming dinner. Constants: ROOM1. He holds the medicine bag under his brim: a bag with a hat. She is about to take the pill BEFORE eating; the shout stops it before her mouth.
    bag: on its side .24-.76, upright 1.0, near 1.1-1.5, far 1.6-2.05, then it stands still and the brim leans over to her (2.2-2.9: he looks at her, not at the bag; s5h)"""
    S=c.S; K=ROOM1; r=room(S,cal=K['cal'],lampk=1.); ln=r.lamp.parent; ln.x,ln.d=K['lamp']; T=c.syl('h4'); HIT=T[0]
    me=meal(r.table); me.glass.visible=False; w=WF(S,x=K['w'][0],d=K['w'][1],ppu=620); w.sit(); pl=pill(w,w.armR['hand'],1.28); gl=glass_in(w,w.armL['hand'])
    m=HB(S,x=K['hb'][0],d=K['hb'][1],ppu=620); m.sit(); m.hatz(0); bn=m.hip.node(d=.14); bag=medicine(bn,ppu=700); bag.set(0.); th=[m.S(m.hip.node(d=.185),stroke([(k*.050,-.012),(k*.012,.004),(-k*.040,.012)],[.046,.044,.034]),mix(m.skin,SKIN2,.3)) for k in (-1,1)]; thn=m.hip.kids[-2:]
    sh=Shout(S,'식후삼십분',T,(.88,1.02),[(-.157,1.612,.31,-6),(.108,1.632,.31,4),(-.168,1.262,.31,5),(.100,1.275,.31,-4),(.372,1.256,.32,5)],d=1.62,hold=.75); r.cal.x+=.10      # all five on the plain wall between sickle, calendar and lamp
    r.fill.power=5.2; r.lamp.a.color=r.lamp.b.color='#ffb868'; LP=(1.05,.62); face_light(S,-.36,1.30,2.35,1.05,r=.35,range=1.7); face_light(S,.60,1.22,2.45,1.25,r=.35,range=1.6,color='#ffc68c')
    A=(0.,1.31,-3.,1.,-2.,0.,0.); B=(0.,1.365,90.,1.,11.,.0,-.02); U=(0.,1.31,0.,1.,0.,0.,0.); N=(.0,1.300,0.,.90,-3.,-.105,0.); F=(.0,1.245,0.,1.20,4.,.020,0.); P=(.0,1.30,2.,1.05,6.,.010,-.035)
    REST=(.250,.668,289,.115,1.); SEE=(.215,.622,198,.125,1.); LOW=(.225,.590,202,.125,1.); LIPS=(.176,.770,236,.135,1.); STOP=(.182,.688,207,.135,1.)
    for x in T: c.snd('pop',x,1.,.2)
    c.snd('paper',.22,.6,.45,'he turns the bag on its side'); c.snd('paper',.78,.55,.45,'and back'); c.snd('paper',1.10,.4,.45,'brings it up to his nose'); c.snd('paper',1.56,.6,.45,"holds it at arm's length"); c.snd('paper',HIT+.03,.9,.45,'the bag rattles with the shout'); c.snd('tap',HIT+.06,.5,0,'the dishes hop on the table'); c.snd('tap',K['pill_down'][1]-.03,.4,-.35,'she puts the pill down on the table')
    def up(t):
        p=twos(t); pu=sum(math.exp(-(p-x)*8)*(p>=x) for x in T); fl=(-1)**int(round(p*12)); u=p-HIT
        # he reads with his nose, then at arm's length, then ... he looks at her
        bx,bz,br,bs,nr,nz,nx=kf(p,(.20,A),(.46,B),(.76,B),(1.00,U),(1.08,U),(1.28,N),(1.50,N),(1.80,F),(2.06,F),(2.32,P),(9,P),f=lambda q:over(q,1.15)); scan=.030*math.sin((p-1.28)*15)*(1.26<p<1.52); inh=ramp(p,2.84,3.02)*(1-ramp(p,3.06,3.14))
        bn.x=bx+scan; bn.z=bz+.018*inh+.010*pu*fl; bn.rot=br+4.2*pu*fl-2*inh; bn.sx=bn.sz=bs*(1+.05*pu); m.hip.sz=1+.022*inh+.003*math.sin(p*2.1)-.012*(nz<-.01); m.neck.rot=nr+2.5*inh-3*pu; m.neck.z=1.265+nz+.02*inh; m.neck.x=nx+scan*.8; m.hat.rot=2.*pu*fl; m.hat.d=.165; m.hat.z=.385+.035*spring(u,2.6,5)*(u>0)
        act(m,p,turn=-.3 if p<2.2 else -.9,eyes='shut',blink=False)
        for k,arm,n in ((-1,m.armL,thn[0]),(1,m.armR,thn[1])): gx,gz=grip(m,bn,arm,k); n.x,n.z=gx-k*.012,gz; hand(m,arm,gx+k*.052,gz-.062,180-k*36,.100,elbow=-k)
        # she
        w_=kf(p,(.10,REST),(.42,SEE),(1.95,SEE),(2.12,LOW),(K['pill_at_lips'],LIPS)) if p<HIT else kf(p,(HIT,LIPS),(HIT+.12,STOP),(K['pill_down'][0],STOP),(K['pill_down'][1],REST)); hand(w,w.armR,w_[0]+.004*fl*(0<u<.5),w_[1],*w_[2:])
        gz=.505+.05*ramp(p,2.0,2.7)-.03*ramp(p,4.4,4.8); hand(w,w.armL,-.135,gz+.02*math.exp(-max(0,u)*6)*(u>=0),84,.085); gl.rot=-84+7*spring(u,2.6,4)
        back=ramp(p,2.10,2.78)*(u<0); hit=0 if u<0 else math.exp(-u*3.2); rice=ramp(p,T[2],T[2]+.16)-ramp(p,T[4]+.02,T[4]+.16); dn=ramp(p,K['pill_down'][0]+.02,K['pill_down'][0]+.22)
        gl_=ramp(p,1.0,1.10)-ramp(p,1.50,1.60)          # a sidelong glance: what is he rustling with?
        nod=kf(p,(0.,-1.),(.30,-.55),(2.00,-.55),(2.14,-.9),(2.78,1.),(HIT-.01,1.))+.70*gl_ if u<0 else .25-1.15*rice-1.0*dn; w.feat.z=.021*nod; w.hf.z=.010*nod
        lk=(1.4,-2.7) if p<.22 else (2.6,.4) if 1.04<p<1.54 else (1.0,-2.6) if p<2.12 else (.2,.8) if u<.24 else (2.4,.6) if p<T[2]-.04 else (2.3,-2.7) if p<T[4] else (2.4,.5) if p<K['pill_down'][0] else (1.6,-2.8)
        lid=0. if abs(p-1.0)<.03 or abs(p-1.583)<.03 else .95 if 1.04<p<1.54 else kf(p,(0,.55),(2.2,.55),(2.46,.0),(HIT-.02,.0),(HIT,1.25),(T[2]-.06,1.2),(T[2]+.06,.72),(T[4]-.02,.72),(T[4]+.08,1.05),(4.45,1.0),(4.62,.6))
        face(w,p,lid=lid,look=lk,turn=.16*gl_+kf(p,(0,.42),(2.0,.42),(2.5,.30),(HIT,.30),(HIT+.10,.55),(T[2],.55),(T[2]+.16,.85),(T[4],.85),(T[4]+.14,.62),(4.5,.62),(4.7,.70)),mouth_='shut' if p<2.45 else 'o' if p<2.62 else 'a' if u<.40 else 'u' if u<.78 else 'shut' if p<K['pill_down'][0] else 'sad',brow=.35*gl_+kf(p,(0,.1),(2.3,.3),(HIT,.3),(HIT+.06,1.),(T[2],.9),(T[4]+.1,.6),(4.7,.2)),blink=False)
        w.neck.rot=-5*(1-back)*(u<0)+9*back+(-8*rice-6*dn+5*hit if u>=0 else 0); w.hip.rot=4.5*hit*(u>=0)-1.5*rice+1.0*back; w.hip.z=.030*math.sin(math.pi*clamp(u/.18)); breathe(w,p); w.hf.rot=3.0*hit*(u>=0)+1.6*spring(u,3.,3.5)
        for q in (w.hairb,w.head.sheets[1]): q.rot=2.4*hit*(u>=0)
        # the lamp shade, the dishes and the steam feel the shout
        js=sum(spring(p-x,3.1,6.5) for x in T); jz=sum(math.sin(math.pi*clamp((p-x)/.17))*(p>x) for x in T)
        for q in (r.lamp.shade,r.lamp.sheets[3]): q.rot=9*js; q.x=.40*math.sin(math.radians(q.rot)); q.z=.060*jz
        r.lamp.set(1.+.16*js); r.lamp.a.power*=LP[0]/1.6; r.lamp.b.power*=LP[1]/.88; me.z=r.table.h+.006+.010*jz; me.steam(p,min(.34,.45*sum(math.exp(-(p-x)*4)*(p>=x) for x in T))); sh.set(p)
        z=smoother(t/c.dur); look(S,.10,1.26,7.5-.30*z,.10,1.035,1.1,fov=27.9,ap=.02)
    return up

# ================================================================ s1g
def star(r,n=5,k=.46,a0=90): return poly([(math.cos(math.radians(a0+i*180/n))*r*(1 if i%2==0 else k),math.sin(math.radians(a0+i*180/n))*r*(1 if i%2==0 else k)) for i in range(2*n)]).buffer(-r*.05).buffer(r*.10)
def stonewall(S,x0,x1,H,d,seed=5,colors=('#8a7f7c','#998b80','#77706f','#a19283'),base='#453d45',cap='#414f72',row=.20):
    """old wall of round field stones with a little tiled roof"""
    n=S.node(d=d); rng=np.random.default_rng(seed); n.sheet(rrect(x0,-.1,x1-x0,H+.1,.01),base,d=0,ppu=120,th=.06); st=[]; k=max(3,int(round(H/row))); rows=np.linspace(0,H-.02,k+1)
    for r in range(k):
        x=x0+.02+rng.uniform(0,.08); h=rows[r+1]-rows[r]
        while x<x1-.12:
            q=min(rng.uniform(.15,.34),x1-.02-x); ph=rng.uniform(0,.9); P=[]
            for i in range(7): b=ph+i*2*math.pi/7+rng.uniform(-.16,.16); cb,sb=math.cos(b),math.sin(b); w=1/max(abs(cb),abs(sb))**.62; P.append((x+q/2+cb*w*q*.45*rng.uniform(.92,1.04),rows[r]+h*.5+sb*w*h*.43*rng.uniform(.90,1.04)))
            st.append((blob(P,8,.42),int(rng.integers(0,len(colors))))); x+=q+.012
    for j,c in enumerate(colors): n.sheet(union(*[g for g,i in st if i==j]),c,d=.02+.003*j,ppu=200,th=.05,bevel=1.3,round=.022)
    tiles(n,x0-.02,x1+.03,H+.05,2,color=cap,d=.24,seed=31,r=.09,rise=.075); return n
def alleylamp(S,x,z,d,power=2.2,color='#ffbe78'):
    """a bulb under a tin shade on a bent iron arm; it comes over the wall"""
    n=S.node(x=x,z=z,d=d); n.sheet(stroke([(-.52,-1.2),(-.52,.10),(-.40,.24),(-.10,.24),(0,.12)],[.040,.036,.030,.026,.022]),'#2a2f45',d=-.05,ppu=220); n.sheet(blob([(-.15,.0,1),(-.10,.055),(-.035,.11,1),(.035,.11,1),(.10,.055),(.15,.0,1),(0,-.012)]),'#47566a',d=.03,th=.05,ppu=420,bevel=1.3); n.bulb=n.sheet(ell(0,-.022,.050,.046),'#fff0cf',d=.0,th=.03,emi='#ffdca2',glow=1.5,glowlo=.9,ppu=420)
    H=mask_tex(np.clip(1-np.hypot(*np.meshgrid(np.linspace(-1,1,192),np.linspace(-1,1,192))),0,1)**2.4); h=n.sheet(None,'#ffffff',rect=(-.62,-.66,.62,.58),d=.05,flags=NOFOG|UNLIT|ADD|SHARP,grain=-1); h.alpha=H; h.color=tuple(v*.34 for v in lin('#ffb266')); n.L=n.light(Light(0,-.09,.10,power,color,r=.10,range=4.5)); return n
def gatelane(c):
    """the narrow place of the lane with the low gate (GATE). left: stone wall, the wife's wall. behind the gate a lit house. returns S,g (g.sign = the tag, g.lamp = the alley lamp over her)"""
    S=c.S; G_=GATE; night(S,fill=.85); sky(S,moon=None,hills=(('#26397a',1.7,-4.2),('#1b2d63',1.3,-3.2))); ground(S,'#6a5a58')
    n=shop(S,-.35,3.7,2.02,'#7a563a','#35475a',12,door=(.335,.22,1.10),win=(.655,.25,.50,.56),glow=.55,plank=True,winbars=(3,2)); n.d=-.95
    h=S.node(x=-3.1,d=-1.6); h.sheet(rrect(0,-.1,2.3,2.0,.01),'#4b4a78',d=0,ppu=110,th=.05); tiles(h,-.26,2.56,1.88,3,color='#2b3563',d=.42,seed=21)
    stonewall(S,-5.2,-.10,1.52,.44); g=gate(S,x=G_['x'],d=G_['d'],h=G_['h'],beam=G_['beam']); g.yaw=G_['yaw']; g.sign.set(1.,0.); g.lamp=alleylamp(S,-2.03,2.00,.92); return S,g
@shot('s1g',exp=1.10)
def s1g(c):
    """follows GATE exactly. He strides to the gate, points at the tag, calls the warning over his shoulder (.80-1.58), turns round too late: bump 1.75. Hat, dust, stars, the tag swings; oikku, he crouches 2.45.
    She stands still, claps both hands to her face, turns to the wall (1.95-2.25): only her back, shoulders shaking until the end. From 3.3 he looks at her (s5i tells why)"""
    K=GATE; S,g=gatelane(c); T=c.syl('h5'); T6=c.syl('h6'); BU=K['bump']; CR=K['crouched']; TA,TB=K['w_turns']; WX=-2.35; WS=1.66; m=HB(S,x=K['hb0'][0],d=K['hb0'][1],ppu=480); fi=finger(m,m.armR); w=WF(S,x=WX,d=K['w'][1],ppu=480)
    w.back(True); held=w.backv.sheets[-4:]; w.back(False)          # from behind her hands are in front of her face: no hands on the back
    for q in held: q.visible=False
    X=lambda t:kf(t,(0.,K['hb0'][0]),(BU,K['hb_bump'][0]),f=lambda u:u); XW=lambda t:kf(t,(0.,WX),(WS,K['w'][0]),f=lambda u:u)
    # the warning lands on the little roof of the wall and falls behind it when the beam is hit
    L=[(block(S,ch,.34,d=.30),x,z,r) for ch,x,z,r in zip('머리조심',(-1.89,-1.55,-1.215,-.875),(1.925,1.950,1.945,1.925),(-6,4,-3,5))]
    # the blow: a flash where the forehead meets the beam, it stays there and is gone after three drawings. While the hat is in the air his own hand covers his eyes (nobody may see them before s5d)
    boom=S.node(x=.500,z=1.63,d=1.62); flash=face_light(S,.42,1.62,2.05,0.,color='#ffd9a0',r=.30,range=2.4)
    for q in (boom,): [q.sheet(star(r,n_,k_),col,d=.02*i,ppu=520,th=.02,wob=0,emi=col,glow=gl_,glowlo=1.,flags=PUPPET) for i,(r,n_,k_,col,gl_) in enumerate(((.240,11,.63,'#fff1dc',.34),(.150,9,.58,'#ffb13d',.40)))]
    stars=Bits(S,[star(.080),star(.058),star(.070),star(.052)],['#ffcf5a','#ffe9a8','#ff9d5c','#ffcf5a'],5,(.50,1.66),BU,v=1.85,up=.95,g=3.2,spread=(24,160),size=(.95,1.15),d=2.02,life=.95,seed=6,ppu=520,emi=.28)
    rg=np.random.default_rng(12); chips=[]          # crumbs of old plaster and straw from the roof, one by one along the beam
    for j in range(15): sh_=[blob([(-.020,0),(0,.012),(.022,.003),(.004,-.013)]),ell(0,0,.012,.008),blob([(-.013,-.006),(.002,.012),(.015,-.004)]),stroke([(-.026,0),(0,.004),(.026,-.002)],.007)][j%4]; q=g.sheet(sh_,('#cbbb9a','#e4d8bc','#a89878')[j%3],d=.50+.012*(j%5),ppu=420,th=.006,wob=0,flags=CAST|PUPPET); q.visible=False; chips.append((q,-.98+1.96*(j+rg.uniform(.1,.9))/15,BU+rg.uniform(.0,.30),rg.uniform(.85,1.35),rg.uniform(-400,400),rg.uniform(1.5,2.6),rg.uniform(0,6)))
    yy,xx=np.mgrid[0:96,0:128]; soft=np.zeros((96,128),np.float32)          # soft clouds of dust in the lamplight
    for q_ in range(16): a_,b_=rg.uniform(0,2*math.pi),rg.uniform(0,1)**.6; r_=rg.uniform(9,17); soft+=rg.uniform(.5,1.)*np.exp(-((xx-63.5-34*b_*math.cos(a_))**2+(yy-47.5-21*b_*math.sin(a_))**2)/(2*r_*r_))
    soft=mask_tex((np.clip(soft/soft.max(),0,1)**1.25*np.clip(1.6*(1-np.hypot((xx-63.5)/63.,(yy-47.5)/47.)),0,1)).astype(np.float32)); puffs=[]
    for j,(x_,z_,k_) in enumerate(((-.74,1.72,1.5),(-.40,1.69,1.9),(-.02,1.71,2.1),(.36,1.69,1.9),(.74,1.72,1.6))): q=g.sheet(None,'#ffffff',rect=(-.20,-.15,.20,.15),d=.50+.01*j,flags=UNLIT|ADD|NOFOG,grain=-1); q.alpha=soft; puffs.append((q,x_,z_,k_,BU+.015*abs(j-2)))
    def puff(p):
        for q,x_,t0,k_,w_,g_,a_ in chips:
            v=p-t0; z_=1.75-.5*g_*v*v; q.visible=v>=0 and z_>.03
            if q.visible: q.x=x_+.03*math.sin(v*7+a_); q.z=z_; q.rot=w_*v; q.yaw=55*math.sin(v*9+a_); q.sx=q.sz=k_*min(1,v/.08+.3)
        for q,x_,z_,k_,t0 in puffs:
            v=(p-t0)/1.25; q.visible=0<=v<1
            if q.visible: q.x=x_+.05*math.sin(x_*9+v*3); q.z=z_-.62*v**1.25; q.sx=q.sz=k_*(.35+1.25*out(v,2)); f=.20*smooth(v/.06)*(1-v)**1.4; q.color=tuple(f*c_ for c_ in lin('#ffe2bd'))
    face_light(S,.35,1.65,3.2,1.5,r=.45,range=2.6); face_light(S,-1.2,1.6,3.0,.8,r=.45,range=2.2); low=face_light(S,.45,1.05,2.9,0.,r=.40,range=2.2)
    for x in T: c.snd('pop',x,.9,-.3)
    steps_of(c,lambda t:X(t)-K['hb0'][0],.45,0,BU-.01,'step_shoe',.9,.05); steps_of(c,lambda t:XW(t)-WX,.30,0,WS,'step_rubber',.6,-.4); c.snd('step_rubber',WS,.6,-.35,'she stops')
    c.snd('bump',BU,1.,.15,'his forehead against the beam'); c.snd('paper',BU+.14,.45,.2,'dust and scraps trickle from the roof'); c.snd('step_shoe',2.04,.7,.1,'he staggers back one step'); c.snd('cloth',2.24,.6,.1,'his coat folds up when he crouches'); c.snd('step_rubber',2.04,.5,-.35,'she turns to the wall'); c.snd('step_rubber',2.20,.5,-.35); c.snd('giggle',2.70,.35,-.3,'very faint, behind her hands: could be sobbing')
    SIP=(.262,.64,0,-.012,1.); BR=(.120,1.395,208,.155,1.16); FH=(.128,1.485,214,.155,1.16); KNEE=(-.250,.80,-10,.05,1.); FLAIL=(-.52,1.24,250,-.012,1.); SIDEL=(-.262,.64,0,-.012,1.)
    def up(t):
        p=twos(t); u=p-BU; k_=int(round(p*12)); alt=(-1)**k_; after=u>=0; x=X(p); shk=math.exp(-5*u)*alt if after else 0.
        # he: strides, points, looks back at her while he says it, turns round one moment too late
        if not after: walk(m,p,x-K['hb0'][0],step=.45,sway=2.4,lift=.06,legs=24); m.root.x=x; m.hip.rot-=2.5
        else: stand(m); m.root.x=kf(p,(BU,.30),(BU+.09,.37),(BU+.18,.34),(2.08,.24),(CR,.20)); m.hip.rot=0
        cr=over(ramp(p,2.16,CR),1.1) if p>2.16 else 0.; pu=sum(math.exp(-abs(p-q)*9) for q in T); back=ramp(p,.78,.93)-ramp(p,1.58,1.67); to=ramp(p,3.24,3.50)
        waist(m,kf(p,(BU-.01,m.hip.rot),(BU,9.),(BU+.09,14.),(BU+.18,9.),(2.08,1.),(2.16,-1.),(CR,-8.),(CR+.12,-6.5),(3.24,-6.5),(3.5,-4.)) if after else m.hip.rot,.62 if after else 0.); sink(m,.44*cr)
        if after: m.legs[0].z+=.055*math.sin(math.pi*clamp((p-1.90)/.20)); m.legs[0].rot=-16*math.sin(math.pi*clamp((p-1.90)/.20))
        p6=sum(math.exp(-abs(p-q)*10) for q in T6); m.neck.rot=-2.5*p6*(p>2.1)+kf(p,(BU,16.),(BU+.09,20.),(BU+.18,12.),(2.08,3.),(2.16,1.),(CR,-13.),(CR+.12,-10.),(3.24,-10.),(3.50,3.)) if after else 3.5*back-3*pu*(1-back); m.neck.z=1.265-(.05*math.exp(-u*7) if after else 0.); m.hip.sz=1+.004*math.sin(p*3)*(p>CR)
        # the hat
        v=u/.31; fly=.05<v<1; m.hatz(0 if fly else 1); y=4*v*(1-v) if fly else 0.
        if fly: m.hat.z=.235+.42*y; m.hat.rot=30*math.sin(math.pi*v)+8*v; m.hat.d=.16
        else: m.hat.rot=(8+4*spring(u-.31,2.4,4) if v>=1 else 0.)+(1.5*pu if not after else 0.); m.hat.z=.235-(.02*math.exp(-(v-1)*4) if v>=1 else 0.)
        m.bald.visible=fly
        act(m,p,turn=kf(p,(.78,.35),(.93,-1.1),(1.58,-1.1),(1.67,.75)) if not after else kf(p,(BU,.75),(2.2,.35),(3.24,.30),(3.50,-1.1)),eyes='shut',mouth_=mouth('h5',p-c.at('h5'),'shut' if p<1.58 else 'u') if not after else 'a' if p<2.0 else mouth('h6',p-c.at('h6'),'shut'),brow=-1. if fly else 0.,seed=1)
        if not after: m.armR['up'].d=.02; m.armL['up'].d=-.04; m.armR['hand'].sx=m.armR['hand'].sz=1.; m.bend(m.armR,kf(p,(0.,92.),(.34,107.),(1.58,104.),(1.67,112.))+4*pu,-6); s_=math.sin((x-K['hb0'][0])/.45*math.pi); m.bend(m.armL,-9-15*s_,8)
        else: hand(m,m.armR,*kf(p,(BU,(.66,1.30,120,.02,1.)),(BU+.083,(.000,1.392,214,.155,1.18)),(BU+.25,(.030,1.395,210,.155,1.18)),(2.08,BR),(2.25,FH)),elbow=1 if u<.04 else -1); hand(m,m.armL,*kf(p,(BU,FLAIL),(BU+.18,FLAIL),(2.16,SIDEL),(CR,KNEE)))
        fi.visible=not after
        # the gate: beam, tag, stars, dust, letters
        g.rot=1.15*shk; g.z=.010*shk; sw=17*spring(u,1.45,1.0); g.sign.n.rot=sw; g.sign.n.x=.605+.13*math.sin(math.radians(sw)); g.sign.n.z=K['beam']-.17+.13*(1-math.cos(math.radians(sw)))
        boom.visible=0<=u<.24; boom.sx=boom.sz=kf(p,(BU,1.25),(BU+.083,.95),(BU+.167,.42)); boom.rot=14*k_; stars.set(p); puff(p)
        for i,(n,lx,lz,lr) in enumerate(L):
            v_=p-T[i]; n.visible=v_>=0 and u<.60
            if not n.visible: continue
            a=out(v_/.17,3); n.x=x+.15+(lx-x-.15)*a; n.z=1.40+(lz-1.40)*a+.16*math.sin(math.pi*clamp(v_/.17)); n.sx=n.sz=max(.05,over(v_/.21,2.2)); n.rot=lr+(1-a)*40+2*math.sin(v_*9)*math.exp(-v_*4); n.pitch=0
            if u>=0: f=max(0.,u-.035*i); n.z+=.10*math.sin(math.pi*clamp(f/.17))-3.6*max(0,f-.10)**2; n.rot+=(60 if i%2 else -50)*f; n.pitch=-60*clamp(f/.4); n.visible=n.z>1.58      # wholly behind the wall: gone, a tipped letter must not poke through the stones
        # she
        w.root.x=XW(p); fl=math.exp(-(p-T[0])*7)*(p>=T[0]); q=ramp(p,TA,TB+.02,lambda z_:z_); ang=180*smooth(q); bk=ang>=90; w.back(bk); w.root.yaw=ang-180 if bk else ang
        for a in (w.armL,w.armR): a['up'].visible=True; a['up'].z=.74; a['hand'].sx=a['hand'].sz=1.06
        if p<WS: walk(w,p,XW(p)-WX,step=.30,sway=3.6,lift=.05,legs=20)
        else: stand(w)
        hop=math.sin(math.pi*clamp((u-.04)/.20)); w.root.z=.050*hop*(u>0)
        if not after:
            w.behind(); up_=ramp(p,.95,1.03)-ramp(p,1.30,1.40); w.neck.z=.80-.03*fl; w.neck.rot=-4+4*up_+2*fl; w.neck.d=.035; w.hip.sz=1-.03*fl
            face(w,p,lid=0. if fl>.6 else .55+.45*up_,look=(1.2*up_,-2.6+3.0*up_),turn=.22+.25*up_,brow=.2+.3*up_,mouth_='shut',blink=False)
        else:
            hd=ramp(p,BU+.06,BU+.17); 
            if not bk:
                if hd<.05: w.behind()
                else: hand(w,w.armR,*kf(hd,(0,(.170,.52,150,.10,1.)),(1,(.075,.775,202,.135,1.18)))); hand(w,w.armL,*kf(hd,(0,(-.170,.52,210,.095,1.)),(1,(-.060,.765,160,.130,1.18))))
                w.neck.d=.035; w.neck.z=.80; w.neck.rot=-3; w.hip.sz=1.; w.hip.rot=2.; face(w,p,lid=1.25,look=(1.6,.6),turn=.55*(1-q),brow=1.,mouth_='u',blink=False)
            else:
                # bursts follow the recording: 2.80-3.0, 3.34-3.56, 3.96-4.56; a breath before each
                A=.48+.66*sum(ramp(p,a-.06,a+.02)*(1-ramp(p,b-.12*(b-a)-.05,b+.10)) for a,b in ((2.78,3.04),(3.34,3.58),(3.94,4.62))); inh=sum(ramp(p,a-.26,a-.06)*(1-ramp(p,a,a+.12)) for a in (3.34,3.94)); set_=ramp(p,TB-.08,TB+.30)
                e=alt*A*set_; w.hip.sz=1-.012*set_+.014*inh+.008*e; w.neck.z=.80-.070*set_+.020*inh+.012*e; w.neck.d=-.075; w.neck.rot=-3.*set_+1.3*e; w.hip.rot=-1.2*set_+.5*e; w.backhair.sz=1+.012*e
                for a,sg in ((w.armL,-1),(w.armR,1)): a['up'].z=.752+.018*inh+.026*e; a['up'].d=-.03; w.bend(a,sg*(58-5*inh+4.5*e),sg*166)
        low.power=1.5*ramp(p,2.1,2.5); flash.power=1.25*math.exp(-u*7)*after; k=ramp(t,1.75,4.4,smoother); z=smoother(t/c.dur); look(S,-.08-.26*k,1.36-.10*k,8.35-.12*z-.75*k,-.08-.26*k,1.13-.06*k,1.3,fov=34,ap=.02)
    return up
