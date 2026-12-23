"""street.py - the market lane. street(S, night=True, snow=0) -> dict of signs and places."""
from kit import *
def shop(S,x,w,h,wall,roof,seed=0,door=(.1,.36,1.12),win=(.55,.36,.45,.62),glow=.5,snow=0.,rows=3,plank=False,winbars=(3,2)):
    """facade at depth 0; door=(x,w,h), win=(x,w,z,h) as fractions of the width / units"""
    n=S.node(x=x); holes=[]; 
    if door: holes.append(rrect(w*door[0],-.02,w*door[1],door[2],.01))
    if win: holes.append(rrect(w*win[0],win[2],w*win[1],win[3],.01))
    if plank: planks(n,0,0,w,h,wall,k=int(w/.2),seed=seed,holes=holes)
    else: n.sheet(cut(rrect(0,0,w,h,.008),*holes),wall,d=0,th=.05,ppu=200,warp=.04)
    n.sheet(rrect(-.02,-.02,w+.04,.17,.008),mix(wall,'#201a1c',.5),d=.03,th=.03,ppu=160)
    if door: lit(n,w*door[0],0,w*door[1],door[2],glow,name=f'd{seed}'); n.sheet(lattice(w*door[0]+.02,.30,w*door[1]-.04,door[2]-.34,3,5,.02,.045),WOOD,d=.035,ppu=240); n.sheet(rrect(w*door[0]-.02,0,w*door[1]+.04,.27,.006),WOOD,d=.03); n.sheet(cut(rrect(w*door[0]-.07,0,w*door[1]+.14,door[2]+.07,.01),rrect(w*door[0]-.01,-.1,w*door[1]+.02,door[2]+.1,.01)),WOODD,d=.055,th=.05)
    if win: lit(n,w*win[0],win[2],w*win[1],win[3],glow*.9,name=f'w{seed}'); n.sheet(lattice(w*win[0],win[2],w*win[1],win[3],*winbars),WOOD,d=.04,ppu=240); n.sheet(rrect(w*win[0]-.07,win[2]-.09,w*win[1]+.14,.05,.01),WOODD,d=.07,th=.07)
    tiles(n,-.14,w+.14,h-.02,rows,color=roof,d=.44,seed=seed,snow=snow); n.sheet(rrect(-.05,h-.10,w+.10,.09,.01),WOODD,d=.30,th=.25); n.w,n.h=w,h
    if glow>0: n.light(Light(w*.5,.55,.34,.42*glow,'#ff9d3c',r=.45,range=2.6))
    return n
def bottle(n,x,z,c,s=1.,d=.0,tall=1.): n.sheet(union(rrect(x-.045*s,z,.09*s,.13*s*tall,.015),rrect(x-.02*s,z+.12*s*tall,.04*s,.05*s,.006)),c,d=d,trans=.4,ppu=300); n.sheet(rrect(x-.045*s,z+.04*s,.09*s,.045*s,.0),'#f4ead2',d=d+.008,th=.003,ppu=300,wob=.002)
def pot(n,x,z,d,c='#b5653f',leaf='#4d6b45',fl=None,s=1.,seed=0):
    rng=np.random.default_rng(seed); m=n.node(x=x,z=z,d=d,sx=s,sz=s); m.sheet(union(*[stroke([(0,.14),(rng.uniform(-.05,.05),.22),(a*.13,.27+rng.uniform(0,.1))],[.012,.034,.008]) for a in np.linspace(-1,1,7)]),leaf,d=-.01)
    if fl: m.sheet(union(*[flower(a*.12,.30+rng.uniform(0,.09),.036,rng.uniform(0,3)) for a in np.linspace(-1,1,5)]),fl,d=.012)
    m.sheet(poly([(-.10,.16),(.10,.16),(.075,0),(-.075,0)]),c,d=.02,th=.03); m.sheet(rrect(-.112,.14,.224,.04,.01),c,d=.035,th=.03); return m
def crate(n,x,z,d,w=.42,h=.22,fruit=PERSIMMON,seed=0):
    m=n.node(x=x,z=z,d=d); rng=np.random.default_rng(seed)
    for r in range(2):
        g=union(*[ell(-w/2+.055+i*(w-.11)/4+rng.uniform(-.01,.01),h+.02+.045*r,.052) for i in range(5-r)]); m.sheet(g,fruit,d=.02-.02*r,th=.03,bevel=1.5,round=.025)
    for i in range(3): m.sheet(rrect(-w/2,i*h/3+.006,w,h/3-.012,.006),'#9a6f45',d=.05,th=.02)
    for a in (-1,1): m.sheet(rrect(a*(w/2-.03)-.02,0,.04,h+.01,.004),'#7d5633',d=.066,th=.02)
    return m
def street(S,night=True,snow=0.,glow=.5,persims=True):
    g=glow if night else 0.; R={'signs':{}}; sg=R['signs']; k=dict(power=1.) if night else dict(power=0.,glow=0.)
    # pharmacy: four lanterns, one per syllable
    n=shop(S,-1.25,2.5,2.35,'#8f9c8a','#3b4d66',1,door=(.08,.30,1.16),win=(.47,.44,.44,.66),glow=g,snow=snow,winbars=(4,1)); R['pharm']=n
    for i,(x,c) in enumerate(((1.28,'#5c8a6e'),(1.43,'#b7613f'),(1.58,'#4f7396'),(1.75,'#a98a3c'),(1.92,'#7b4a63'),(2.08,'#5c8a6e'),(2.2,'#b7613f'))): bottle(n,x,.47,c,1.05,d=-.045,tall=1+.35*(i%3==1))
    n.sheet(rrect(1.16,.84,1.12,.03,0),WOOD,d=-.05); [bottle(n,1.24+i*.155,.87,c,.8,d=-.045) for i,c in enumerate(('#a98a3c','#7b4a63','#5c8a6e','#4f7396','#b7613f','#5c8a6e','#a98a3c'))]
    sg['행복약국']=Lanterns(n,'행복약국',1.25,1.72,d=.62,seed=3,cord=.40,**k); pot(n,.06,0,.34,fl='#d9576b',seed=1); pot(n,1.1,0,.30,leaf='#5b7a4a',seed=2,s=.9)
    # tofu
    n=shop(S,1.42,2.0,2.08,'#7a563a','#4a4258',2,door=(.08,.34,1.08),win=(.52,.40,.52,.52),glow=g,snow=snow,plank=True); R['tofu']=n; sg['두부']=Sign(n,'두부','yeon-sung-400',1.0,1.60,.56,.98,.42,size=.36,seed=21,**k)
    t=n.node(x=1.44,d=.5); t.sheet(rrect(-.48,.40,.96,.05,.01),'#a37a4d',d=.06,th=.16); [t.sheet(rrect(a-.025,0,.05,.42,.005),'#7d5633',d=.05) for a in (-.4,.4)]
    for i in range(4): t.sheet(rrect(-.42+i*.215,.45,.19,.125,.014),'#f5efdf',d=.07,th=.10,bevel=1.2,round=.02,trans=.2)
    # rice
    n=shop(S,3.60,1.7,2.28,'#a08762','#35475a',3,door=(.10,.42,1.12),win=None,glow=g,snow=snow); R['rice']=n; sg['쌀']=Sign(n,'쌀','black-han-sans-400',1.24,1.42,.52,.56,.56,size=.40,seed=33,round_=True,**k)
    for i,(a,b) in enumerate(((1.12,0),(1.44,0),(1.28,.25))): n.sheet(blob([(a-.17,b+.02),(a-.18,b+.15),(a-.11,b+.27),(a+.11,b+.27),(a+.18,b+.15),(a+.17,b+.02),(a,b)]),'#d8c7a0',d=.30+.02*i,th=.08,round=.03,bevel=1.4)
    # hair salon
    n=shop(S,-3.38,1.98,2.18,'#b57f86','#4d3c55',4,door=(.57,.33,1.10),win=(.08,.41,.46,.62),glow=g,snow=snow,winbars=(2,1)); R['salon']=n; sg['미용실']=Sign(n,'미용실','do-hyeon-400',.98,1.62,.56,1.22,.36,size=.30,seed=41,paper='#f6d9d2',**k); awning(n,.06,1.14,.92,.17,'#c65466','#f6ead8',7,d=.30)
    p=n.node(x=1.06,z=.62,d=.22); p.sheet(rrect(-.045,0,.09,.40,.02),'#f3ece0',d=0,th=.05); [p.sheet(clip(poly([(-.05,a),(.05,a+.07),(.05,a+.11),(-.05,a+.04)]),rrect(-.045,0,.09,.40,.02)),c,d=.012,th=.003) for a,c in ((0,'#b8443a'),(.1,'#3f5f94'),(.2,'#b8443a'),(.3,'#3f5f94'))]
    # soup
    n=shop(S,-5.42,1.94,2.05,'#6a4836','#3f4a4c',5,door=(.12,.44,1.1),win=(.66,.26,.55,.5),glow=g,snow=snow,plank=True,winbars=(2,2)); R['soup']=n; sg['국밥']=Sign(n,'국밥','song-myung-400',.97,1.58,.56,1.02,.40,size=.35,seed=51,color='#ff8c3a',**k)
    [n.sheet(rrect(.25+i*.29,.80,.27,.33,.01),'#8c2f2a',d=.13,th=.01,warp=.12) for i in range(3)]
    if persims and not snow: crate(n,1.62,0,.42,seed=3); crate(S,1.30,0,.62,seed=5)
    return R

def gate(S,x=0,d=.9,w=2.1,h=1.98,beam=1.74,tag='머리 조심',snow=0.,worn=True,power=1.):
    """a low wooden gate across the lane. The beam is just at the husband's forehead (he is 1.9 tall with his hat) and well above the wife (1.45)."""
    n=S.node(x=x,d=d); 
    for k in (-1,1): n.sheet(rrect(k*w/2-.09,-.02,.18,h+.05,.012),'#6a4630',d=0,th=.10,ppu=220); n.sheet(rrect(k*w/2-.13,-.02,.26,.13,.012),'#8c8478',d=.03,th=.10,ppu=160)
    b=n.sheet(rrect(-w/2-.22,beam,w+.44,.20,.02),'#7b5237',d=.06,th=.16,ppu=300); inked(b,300,lambda line,dot:[line([(-w/2-.2,beam+z),(-.2,beam+z+.012),(w/2+.2,beam+z-.004)],.005,taper=False) for z in (.045,.10,.155)],'#4d3020'); n.beam=b
    if worn: q=n.sheet(ell(-.10,beam+.075,.15,.055),'#b98a5e',d=.068,th=.0,ppu=300,flags=0,round=.03,gcon=.05); n.worn=q
    tiles(n,-w/2-.42,w/2+.42,h+.03,3,color='#3f4a5e',d=.40,seed=9,snow=snow); n.sheet(rrect(-w/2-.15,h-.05,w+.3,.10,.01),'#4a3022',d=.05,th=.2)
    n.sheet(union(rrect(.40,beam-.05,.01,.09,0),rrect(.80,beam-.05,.01,.09,0)),'#241812',d=.09,ppu=200); n.sign=Sign(n,tag,'song-myung-400',.605,beam-.17,.10,.62,.25,size=.155,seed=61,power=.7*power,glow=1.1 if power else 0.,fw=.022); return n
