"""scene 1 - the noisy man"""
from film import *; from street import *
MAN='man'
def lane(c,moon=(1.75,2.95,.27),fill=1.,**k):
    S=c.S; night(S,fill=fill); sky(S,moon=moon); ground(S,'#6a5a58'); R=street(S,**k); return S,R
def branch(S,x0=4.3,z0=4.0,s=1.,d=2.3):
    b=S.node(x=x0,z=z0,d=d,sx=s,sz=s); b.sheet(stroke([(0,0),(-.8,-.45),(-1.6,-.4),(-2.4,-.75)],[.11,.08,.06,.02]),'#26233a',ppu=160); b.sheet(stroke([(-1.0,-.42),(-1.3,-.75),(-1.7,-.95)],[.05,.035,.012]),'#26233a',d=-.01,ppu=160); return b,[persimmon(b,x,z,.06,r=.1) for x,z in ((-1.0,-.66),(-1.75,-.58),(-2.2,-.9),(-1.62,-1.12))]
def pair(S,hx,wx,d=1.35):
    m=Husband(S,x=hx,d=d); m.hatz(1); w=Wife(S,x=wx,d=d+.12); w.slip=slip(w,w.armR['hand']); w.bend(w.armR,22,95,-20); w.bend(w.armL,-16,70,0); w.armL['up'].d=-.03; return m,w
def light_up(R,name,times,t,on=1.,off=.0,ts=0):
    """lamps of a sign come on one after another with a little flicker"""
    s=R['signs'][name]; L=s.L if hasattr(s,'L') else [s]
    for i,g in enumerate(L):
        u=t-times[min(i,len(times)-1)]; k=off if u<0 else on*(1.45-.45*clamp(u/.25) if u>.05 else .6); g.set(k,ts[i] if hasattr(ts,'__len__') else ts)
        if hasattr(g,'hang'): g.hang.rot=0 if u<0 else 5*math.sin(u*8)*math.exp(-u*2.2)
@shot('s1a',5.4,cues=[('h1',1.75)],exp=1.12)
def s1a(c):
    S,R=lane(c); m,w=pair(S,-1.42,-2.55); branch(S); t0=c.at('h1'); T=syl('h1',t0); sh=Shout(S,'행복약국',T,(-1.2,1.52),[(-.72,1.16,.40,-7),(-.22,1.02,.42,5),(.30,1.12,.40,-4),(.80,1.0,.44,8)],d=2.0)
    for n,s in R['signs'].items(): s.set(0,0)
    pole(S,-3.6,1.9,color='#2a2f52'); wire(S,(-7,4.3),(-3.6,4.05)); wire(S,(-3.6,4.05),(6,4.3),.5)
    def up(t):
        p=twos(t); u=out(clamp(p/.95),1.6); hx=-2.35+.95*u; wx=-3.55+1.0*out(clamp((p-.05)/.95),1.6); m.root.x=hx; w.root.x=wx; stand(m); stand(w)
        if p<.95: walk(m,p,hx+2.35); walk(w,p,wx+3.55,step=.26)
        k=over(ramp(p,t0-.25,t0+.05,lambda x:x)) if p>t0-.25 else 0; punch=sum(math.exp(-abs(p-x)*9) for x in T); m.bend(m.armR,8+128*k+4*punch,-6-8*k); m.neck.rot=5*k-3*punch; m.hip.rot+=-1.5*k; act(m,p,turn=.25+.35*k,mouth_=mouth('h1',p-t0),seed=1); m.hat.rot=2*punch
        act(w,p,turn=.45,look=(.8,.5) if p<t0 else (.6,.2),eyes='open',seed=2,brow=-.2 if p>t0+.6 else 0); breathe(w,p)
        light_up(R,'행복약국',T,p); sh.set(p); 
        for i,n in enumerate(('두부','미용실','쌀','국밥')): R['signs'][n].set(.55*ramp(p,T[3]+.1+.12*i,T[3]+.5+.12*i),0)
        z=smoother(t/5.4); look(S,-.35+.25*z,1.50,10.6-.55*z,-.35+.25*z,1.62,.6,fov=33.5,ap=.045,focus=9.2)
    return up
