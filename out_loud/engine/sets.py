"""sets.py - interiors and hand props shared by several scenes. Everything is built once; returned objects have attributes to animate."""
from film import *
from street import *
class R_: pass
LETTER='영희 씨\n천천히 읽어요\n나는 이제\n바쁠 일이 없으니'
HAND='nanum-pen-script-400'      # the husband's handwriting
NAMEF='nanum-pen-script-400'     # how the name is written on the envelope, the stamp and wherever it is assembled
NAMESEED=71
# ------------------------------------------------------------------ paper things
def inktext(q,txt,font,size,t=1.,color='#1b1a2a',R=900,seed=0,x=0.,z=0.,**k):
    """write on a sheet: size in units, centre (x,z) relative to the middle of the sheet. t may be a list with one value per character (without newlines)"""
    b=q.b; W,H=int((b[2]-b[0])*R),int((b[3]-b[1])*R); key=(txt,font,size,tuple(np.round(t,3)) if hasattr(t,'__len__') else round(float(t),3),x,z,seed)
    if getattr(q,'_txt',None)!=key: q._txt=key; q.ink=mask_tex(glyph.text((W,H),txt,font,size*R,t,seed=seed,x=W/2+x*R,y=H/2-z*R,**k)); q.inkcolor=lin(color)
    return q
def envelope(p,w=.62,h=.38,name=True,d=0.,ppu=700,color='#efe0bd',flap=False):
    """envelope with the three handwritten syllables 김영희. e.set(t): t readable 0..1 (or 3 values)"""
    n=p.node(d=d); n.face=n.sheet(rrect(-w/2,-h/2,w,h,.006),color,d=0,th=.012,ppu=ppu,gcon=.2); n.sheet(rrect(-w/2,-h/2,w,.004,0),'#cdb98d',d=.002,th=0,ppu=ppu)
    if flap: n.sheet(poly([(-w/2,h/2),(w/2,h/2),(0,h*.02)]),mix(color,'#ffffff',.25),d=.012,th=.006,ppu=ppu)
    n.set=lambda t=0.: inktext(n.face,'김영희',NAMEF,h*.46,t,seed=NAMESEED,R=1100,track=.08) if name else None
    n.set(0.); n.w,n.h=w,h; return n
def stampmark(p,x=0,z=0,s=.16,t=0.,d=.004,seed=NAMESEED):
    """red seal print 김영희 on paper: same scattered shapes as on the envelope"""
    n=p.node(x=x,z=z,d=d); q=n.sheet(rrect(-s*.5,-s*.5,s,s,.012),'#c2321f',d=0,th=0,wob=.002,ppu=1200,flags=0,bevel=0); q.ink=mask_tex(1-0*np.zeros((4,4),np.float32)) if False else None; n.q=q
    ring=n.sheet(cut(ell(0,0,s*.80,s*.44),ell(0,0,s*.74,s*.385)),'#c2321f',d=0,th=0,wob=.002,ppu=1200,flags=0,bevel=0); q.visible=False; f=n.sheet(rrect(-s*.72,-s*.34,s*1.44,s*.68,.0),'#efe0bd',d=.0005,th=0,wob=0,ppu=400,flags=0,bevel=0); f.visible=False
    k=n.sheet(rrect(-s*.70,-s*.32,s*1.40,s*.64,0),'#efe0bd',d=.001,th=0,wob=0,ppu=400,flags=0,bevel=0,gcon=.2); n.txt=k; n.set=lambda t=0.: inktext(k,'김영희',NAMEF,s*.50,t,color='#c2321f',seed=seed,R=2200,track=.02); n.set(t); return n
def sealstick(p,s=1.):
    """the wooden name seal, held upright"""
    n=p.node(sx=s,sz=s); n.sheet(rrect(-.055,0,.11,.30,.03),'#a4673c',d=0,th=.09,bevel=1.5,round=.03,ppu=700); n.sheet(rrect(-.058,-.012,.116,.05,.008),'#7c2f22',d=.012,th=.09,ppu=700); n.sheet(ell(-.02,.2,.008,.05),'#d79a66',d=.012,th=0,ppu=700,flags=0); return n
def capsule(x=0.,z=.215,L=.205,w=.088,a=35.,line=.011):
    """the sign of the pharmacy bag: a capsule like the one she takes. returns (red half, outline). No cross: a red cross on white is a protected emblem"""
    R=lambda g:move(g,x,z,a); b=rrect(-L/2,-w/2,L,w,w/2-1e-4); red=clip(b.buffer(-line*.5),box(0,-1,1,1)); return R(red),R(union(cut(b.buffer(line*.5),b.buffer(-line*.5)),rrect(-line/2,-w/2,line,w,0)))
def medicine(p,ppu=560,w=.50,h=.64,blank=False):
    """pharmacy paper bag. The printed side can not be read by her, only the digits. n.set(t)"""
    n=p.node(); g=poly([(-w/2,-h/2),(w/2,-h/2),(w/2+.008,h/2-.05),(w/2-.02,h/2),(-w/2+.02,h/2),(-w/2-.008,h/2-.05)]); q=n.face=n.sheet(g,'#fbf8f0',d=0,th=.03,ppu=ppu,bevel=1.1); n.sheet(rrect(-w/2+.01,h/2-.075,w-.02,.012,.004),'#ddd6c8',d=.004,th=0,flags=0,ppu=ppu)
    def set_(t=0.):
        if getattr(n,'_t',None)==t or blank: return
        n._t=t; R=1000; b=q.b; W,H=int((b[2]-b[0])*R),int((b[3]-b[1])*R); m=np.zeros((H,W),np.float32); Z=lambda z:H/2-z*R
        for txt,f,sz,z,sd in (('식후 30분','jua-400',.125,-.01,5),('행복약국','jua-400',.075,-.235,3)): m=np.maximum(m,glyph.text((W,H),txt,f,sz*R,t,seed=sd,y=Z(z)))
        q.ink=mask_tex(m); q.inkcolor=lin('#2b4a7c')
    n.set=set_
    if not blank: red,line=capsule(); n.sheet(red,'#c8402f',d=.006,th=.003,ppu=ppu,wob=.001); n.sheet(line,'#2b4a7c',d=.007,th=.002,ppu=ppu,wob=.001); set_(0.)
    return n
def notebook(p,w=.30,h=.05,color='#5d7fb0',ppu=300): n=p.node(); n.sheet(rrect(-w/2,0,w,h,.008),color,d=0,th=.2,ppu=ppu); n.sheet(rrect(-w/2+.006,h*.25,w-.03,h*.5,0),'#f5efe0',d=.004,th=0,flags=0,ppu=ppu); return n
def scarf_hung(p,ppu=420,s=1.):
    """his orange scarf on a wooden peg: laid over it once, the short tail lies across the long one, ribs and long fringes. (A little more yellow than the scarf on his neck, because the lamp light in this room is red)"""
    n=p.node(sx=s,sz=s); base=mix(PERSIMMON,'#ffb23e',.08); dk='#b04a16'; K=n.node(z=.056,d=.075); K.sheet(ell(0,0,.036),'#5a3522',d=0,th=.09,ppu=ppu,bevel=1.5,round=.02); K.sheet(ell(-.004,.004,.024),'#9a6a44',d=.006,th=.004,ppu=ppu,bevel=1.4)
    def tail(P,x0,x1,z0,z1,d,col,ribs):
        q=n.sheet(blob(P),col,d=d,th=.03,ppu=ppu,bevel=1.4,round=.022); inked(q,ppu,lambda line,dot:[line(r,.0055,taper=False) for r in ribs],dk); m=7
        f=union(*[stroke([(x0+(x1-x0)*(i+.5)/m,z0+(z1-z0)*(i+.5)/m+.012),(x0+(x1-x0)*(i+.5)/m+.006*math.sin(i*2.1),z0+(z1-z0)*(i+.5)/m-.045),(x0+(x1-x0)*(i+.5)/m+.010*math.sin(i*1.7+1),z0+(z1-z0)*(i+.5)/m-.085)],[.014,.012,.008]) for i in range(m)]); n.sheet(f,mix(col,dk,.35),d=d-.006,th=.01,ppu=ppu,bevel=1.2)
    tail([(-.060,.045),(.055,.040),(.075,-.20),(.088,-.62,1),(-.058,-.645,1),(-.060,-.25)],-.058,.088,-.645,-.62,.0,mix(base,dk,.20),[[(x-.012,.0),(x,-.3),(x+.004,-.62)] for x in (-.030,.012,.054)]+[[(-.055,-.592),(.015,-.582),(.085,-.568)],[(-.055,-.572),(.015,-.562),(.085,-.548)]])
    tail([(-.050,.046),(.076,.044),(.070,-.10),(.022,-.27),(-.018,-.440,1),(-.152,-.405,1),(-.112,-.22),(-.062,-.09)],-.152,-.018,-.405,-.440,.040,base,[[(-.018,.0),(-.030,-.11),(-.082,-.26),(-.114,-.40)],[(.018,.0),(.010,-.10),(-.040,-.26),(-.076,-.41)],[(.052,.0),(.044,-.10),(-.004,-.26),(-.042,-.42)],[(-.140,-.362),(-.075,-.374),(-.006,-.392)],[(-.134,-.342),(-.070,-.354),(.000,-.372)]])
    q=n.sheet(blob([(-.080,-.010),(-.076,.045),(-.030,.082),(.034,.082),(.078,.045),(.082,-.008),(.030,-.030),(-.034,-.030)]),mix(base,'#ffd9a0',.12),d=.056,th=.03,ppu=ppu,bevel=1.5,round=.03); inked(q,ppu,lambda line,dot:[line([(-.050,.030),(-.040,-.018)],.0055),line([(.050,.030),(.042,-.018)],.0055),line([(0,-.004),(.004,-.026)],.005)],dk); return n
def sickle(p,ppu=420,s=1.,blade='#c9ced6'):
    """the sickle: blade and handle make the letter ㄱ (handle hangs down on the right)"""
    n=p.node(sx=s,sz=s); n.blade=n.sheet(blob([(.02,.02,1),(.05,.075,1),(-.10,.10),(-.27,.055),(-.40,-.07,1),(-.27,.0),(-.12,.03)]),blade,d=.012,th=.014,ppu=ppu,bevel=1.2,gcon=.08); n.handle=n.sheet(rrect(-.012,-.52,.062,.56,.02),'#8a5a34',d=0,th=.05,ppu=ppu,bevel=1.4,round=.02); n.sheet(rrect(-.018,-.02,.074,.07,.01),'#5b4a42',d=.02,th=.02,ppu=ppu); return n
def calendar(p,num,x=0,z=0,d=.03,w=.42,h=.50,ppu=420,red=False):
    """tear-off calendar with a big (always readable) number"""
    n=p.node(x=x,z=z,d=d); q=n.sheet(rrect(-w/2,-h/2,w,h,.004),'#f8f4ea',d=0,th=.02,ppu=ppu); n.sheet(rrect(-w/2-.01,h/2-.06,w+.02,.075,.006),'#7d3a2c',d=.012,th=.02,ppu=ppu); n.page=q
    def set_(num,off=0.): inktext(q,str(num),'black-han-sans-400',.27,1.,color='#b8332a' if red else '#22242e',z=-.02,R=700)
    n.set=set_; set_(num); return n
def lamp(p,power=1.6,color='#ffb765',ppu=420):
    """little electric stand lamp; n.set(level)"""
    n=p.node(); n.sheet(ell(0,.018,.13,.026),'#6a7f78',d=.0,th=.05,ppu=ppu); n.sheet(stroke([(0,.02),(.005,.22),(0,.40)],.022),'#8c7a4a',d=-.004,th=.02,ppu=ppu); n.shade=n.sheet(blob([(-.095,.60,1),(.095,.60,1),(.19,.36,1),(0,.345),(-.19,.36,1)]),'#f1d9a2',d=.02,th=.03,emi='#ffb45e',glow=.85,trans=.35,ppu=ppu,glowlo=.6); n.sheet(stroke([(-.192,.365),(0,.348),(.192,.365)],.014),'#b9804a',d=.026,th=.006,ppu=ppu)
    n.a=n.light(Light(0,.42,.20,power,color,r=.22,range=6)); n.b=n.light(Light(0,.28,.32,power*.55,color,r=.18,range=4)); p0=power
    def set_(k): n.shade.glow=.85*k; n.a.power=p0*k; n.b.power=p0*.55*k
    n.set=set_; return n
def table(p,w=1.5,h=.40,ppu=300,color='#8a4a2c'):
    n=p.node(); n.sheet(rrect(-w/2,h-.05,w,.055,.015),color,d=.0,th=.5,ppu=ppu,bevel=1.2); n.sheet(rrect(-w/2+.05,h-.12,w-.10,.075,.01),mix(color,'#1a0c08',.35),d=-.02,th=.3,ppu=ppu)
    for k in (-1,1): n.sheet(blob([(k*(w/2-.10),h-.08,1),(k*(w/2-.02),h-.10),(k*(w/2-.06),h*.45),(k*(w/2+.01),.03),(k*(w/2-.03),.0,1),(k*(w/2-.09),.0,1),(k*(w/2-.12),h*.4),(k*(w/2-.13),h-.1,1)]),mix(color,'#1a0c08',.2),d=-.01,th=.1,ppu=ppu)
    # the table top seen from slightly above
    t=n.node(z=h+.004,d=0,pitch=-90); t.sheet(None,color,rect=(-w/2,0,w/2,.55),ppu=ppu,name='tabletop',gcon=.25); n.h=h; return n
# ------------------------------------------------------------------ the old couple's room
def room(S,night=True,snow=False,gap=0.,sickle_=True,scarf=False,hat=False,cal='27',lampk=1.,moon=True,spring=False,chest=True):
    """back wall at d=0. Window (the letter ㅁ) centre (-1.55,1.50), side .92. Sliding door x .95..2.25. Table at (0,1.35).
    r.door(gap) opens the right-hand panel by `gap` units; behind it is the lit corridor. r.lamp.set(k); r.table; r.scarf; r.hat"""
    r=R_(); r.S=S; W='#cdb48e'; win=rrect(-2.01,1.04,.92,.92,0); dr=rrect(.95,-.05,1.30,1.98,0); wall=S.node(); r.wall=wall
    wall.sheet(cut(rrect(-4.6,-.1,9.2,3.4,0),win,dr),W,d=0,th=.05,ppu=170,gcon=.24,gscale=.5,wob=0); wall.sheet(cut(rrect(-4.6,-.1,9.2,.32,0),dr),'#a9854f',d=.012,th=.01,ppu=150,wob=.002)
    for x in (-3.0,2.75): wall.sheet(rrect(x-.10,-.1,.20,3.4,.01),'#6b452c',d=.05,th=.10,ppu=160)
    wall.sheet(rrect(-4.6,2.52,9.2,.20,.01),'#6b452c',d=.06,th=.12,ppu=130); wall.sheet(rrect(-4.6,2.72,9.2,.7,0),'#b79d76',d=.02,ppu=110)
    # window: one plain square frame
    fr=cut(rrect(-2.13,.92,1.16,1.16,.02),rrect(-1.97,1.08,.84,.84,.006)); r.window=wall.sheet(fr,'#5b3823',d=.055,th=.08,ppu=360,bevel=1.2); wall.sheet(rrect(-2.20,.86,1.30,.07,.012),'#6f4a2e',d=.09,th=.14,ppu=300)
    if night: sky(S,moon=(-1.42*.98,1.72*.98,.15) if moon else None,stars=60,hills=(('#26397a',1.0,-4.2),('#1b2d63',.75,-3.2)),z0=-1,z1=6,glow=1.1)
    else: sky(S,stops=((0,'#dfeaf2'),(.4,'#b9d5ea'),(1,'#7fb0dc')),moon=None,stars=0,hills=(('#9db8c9',1.0,-4.2),('#7fa3a0',.75,-3.2)),glow=1.6)
    # door: two hanji panels; corridor behind
    r.back=S.sheet(rrect(.2,-.2,3.2,2.6,0),'#c79a62',d=-1.5,ppu=90,wob=0,emi='#ff9a3c',glow=0.,glowlo=1.); r.corr=S.light(Light(1.75,1.25,-.75,0.,'#ffb566',r=.10,range=5)); r.doors=[]
    for i,(x,d) in enumerate(((.95,-.035),(1.60,-.07))):
        n=S.node(x=x,d=d); n.sheet(None,'#efe0bd',rect=(.03,.02,.62,1.90),d=-.012,trans=.55,gcon=.3,name=f'pane{i}'); n.sheet(lattice(.055,.62,.54,1.22,4,7,.016,.045),'#6f4a2e',d=0,ppu=280,th=.03); n.sheet(cut(rrect(0,0,.65,1.92,.006),rrect(.055,.62,.54,1.22,0)),'#7a5234',d=.004,ppu=240,th=.03); n.sheet(rrect(.09,.10,.47,.40,.01),'#8a6040',d=.014,th=.012,ppu=240); n.sheet(ell(.60 if i==0 else .05,.98,.018,.035),'#2e1c10',d=.012,ppu=300); r.doors.append(n)
    wall.sheet(cut(rrect(.85,-.05,1.50,2.10,.01),rrect(.95,-.1,1.30,2.02,0)),'#5b3823',d=.05,th=.07,ppu=220)
    # light that falls through the gap on the floor (a soft strip; can be covered part by part)
    r.strip=S.node(z=.012,d=.10,pitch=-90); r.strips=[]
    def door(g,power=2.4,cover=0.):
        """g: width of the opening; cover 0..1: somebody stands in it"""
        r.doors[1].x=1.60+g; r.corr.power=power if g>0 else 0.; r.back.glow=.50 if g>0 else 0.
        r.corr.x=1.60+g/2; r.corr.d=-.62; r.corr.z=1.25
    r.door=door
    # floor: yellow oiled paper in big squares
    f=S.node(z=0,d=5.5,pitch=-90); q=f.sheet(None,'#c08a48',rect=(-6,0,6,7.2),name='floor',gscale=.35,gcon=.22,lm=30); q.ink=ink_tex(q.b,60,lambda line,dot:([line([(x,0),(x,7.2)],.022,taper=False,n=2) for x in np.arange(-6,6.1,1.35)],[line([(-6,z),(6,z)],.022,taper=False,n=2) for z in np.arange(1.0,7.2,1.35)])); q.inkcolor=lin('#8f6230'); r.floor=q
    if chest:   # chest with folded blankets
        c=S.node(x=-3.42,d=.45); c.sheet(rrect(-.62,0,1.24,.78,.015),'#7a4527',d=0,th=.4,ppu=240); [c.sheet(ell(x,.40,.05,.05),'#c9a24a',d=.012,th=.01,ppu=300) for x in (-.06,.06)]; c.sheet(cut(rrect(-.57,.05,1.14,.68,.01),rrect(-.545,.075,1.09,.63,.01)),'#4f2a17',d=.008,th=.005,ppu=240); c.sheet(rrect(-.004,.07,.008,.64,0),'#4f2a17',d=.008,th=0,ppu=240)
        for i,(col,h,w) in enumerate((('#5d8f8a',.17,1.12),('#d9a441',.15,1.06),('#b8434a',.16,1.10),('#7d6aa0',.13,.98))): c.sheet(rrect(-w/2,.79+sum((.17,.15,.16)[:i]),w,h,.06),col,d=.02+.01*i,th=.35,ppu=220,bevel=1.6,round=.04)
        for k,col in ((-.24,'#f0d7dc'),(.24,'#e9e2c8')): c.sheet(rrect(k-.20,1.40,.40,.17,.075),col,d=.07,th=.2,ppu=240,bevel=1.6,round=.04)
    r.cal=calendar(wall,cal,x=.45,z=1.72); 
    if sickle_: r.sickle=sickle(wall.node(x=-.50,z=1.92,d=.06,rot=0),s=.80); wall.sheet(ell(-.485,1.945,.014),'#3a2a20',d=.10,ppu=300)
    r.nail=wall.node(x=2.52,z=1.72,d=.10); r.scarf=scarf_hung(r.nail) if scarf else None
    r.table=table(S.node(x=.10,d=1.30)); r.lamp=lamp(r.table.node(x=-.58,z=r.table.h,d=-.20)); r.lamp.set(lampk); r.tablenode=r.table
    # light rig
    if night: S.amb='#5a5f9a'; S.ambk=.17; S.top='#7a80c0'; S.topk=.10; S.bg='#0b1236'; S.fogk=0; S.ao=.8; r.fill=S.light(Light(1.0,2.5,5.6,11.*lampk,'#ffc794',r=1.4)); r.moon=S.light(Light(-1.5,2.1,-1.6,5.,'#9db8ff',r=.35))
    else: S.amb='#cfe0f2'; S.ambk=.42; S.top='#ffffff'; S.topk=.35; S.fogk=0; S.ao=.75; r.fill=S.light(Light(-1.0,3.2,5.5,14,'#fff0da',r=1.6)); r.moon=S.light(Light(-1.9,2.4,-1.6,16,'#fff2d8',r=.4))
    return r
# ------------------------------------------------------------------ the bank
def bank(S,day='5',num='12',rain=False,t=0.):
    """counter from x=.05 to the right at d=.95; the clerk stands behind it at (1.25, d=.50), customers left of it around x=-.95, d=1.25.
    b.signs: her unreadable signs (.set(1,t)); b.num queue number; b.slip a node lying on the counter top (z=1.02) near its left end"""
    b=R_(); wall=S.node(); wc='#a9bcae'; wall.sheet(cut(rrect(-5,-.1,10,3.7,0),rrect(-3.12,.86,1.34,1.36,0)),wc,d=0,ppu=130,gcon=.18,wob=0); wall.sheet(rrect(-5,-.1,10,.86,0),'#7d9488',d=.012,ppu=130,wob=0,th=.01); wall.sheet(rrect(-5,.74,10,.05,0),'#e6dcc0',d=.02,ppu=130,th=.01)
    # window to the street, weather outside
    sky(S,stops=((0,'#8fa3b5'),(1,'#7288a2')) if rain else ((0,'#e9f1ea'),(.5,'#bfdcec'),(1,'#8fc1e6')),moon=None,stars=0,hills=(('#6f8794' if rain else '#a9c6b4',1.35,-3.2),),glow=.8 if rain else 1.5)
    wall.sheet(cut(rrect(-3.22,.78,1.54,1.54,.02),rrect(-3.10,.90,.62,1.30,.0),rrect(-2.43,.90,.63,1.30,0)),'#efe7d2',d=.05,th=.07,ppu=240)
    b.rain=[]
    if rain:
        rg=np.random.default_rng(2)
        for i in range(26): q=S.sheet(rrect(-.005,-.09,.010,.18,.004),'#dfe8f2',d=-.5-rg.uniform(0,1),x=rg.uniform(-3.7,-1.2),z=rg.uniform(.6,2.6),rot=-8,ppu=200,th=0,flags=0,wob=0,grain=-1); q._z=q.z; q._v=rg.uniform(2.6,3.6); b.rain.append(q)
    def weather(tt):
        for q in b.rain: q.z=.5+((q._z-.5-tt*q._v)%2.2)
    b.weather=weather
    # hanging signs over the counter
    b.signs=[]
    for i,(txt,x) in enumerate((('예금',.95),('출금',2.35))):
        for k in (-.36,.36): S.sheet(rrect(x+k-.006,2.52,.012,1.2,0),'#5b6a64',d=.62,ppu=160,th=0)
        b.signs.append(Sign(S,txt,'do-hyeon-400',x,2.34,.64,1.06,.38,size=.29,seed=81+i,paper='#f4f1e6',color='#fff0cf',glow=.35,power=.12,ink='#1f4a86',frame='#31518a',fw=.026)); b.signs[-1].set(1,t)
    clock=wall.node(x=-.95,z=2.36,d=.04); clock.sheet(ell(0,0,.24),'#5a4632',d=0,th=.05,ppu=300); q=clock.sheet(ell(0,0,.205),'#fbf7ec',d=.02,th=.01,ppu=420); q.ink=mask_tex(np.zeros((8,8),np.float32)); m=np.zeros((int((q.b[3]-q.b[1])*900),int((q.b[2]-q.b[0])*900)),np.float32); H,W=m.shape
    for i,tx in enumerate(('12','3','6','9')): a=math.pi/2-i*math.pi/2; m=np.maximum(m,glyph.text((W,H),tx,'gowun-batang-700',.062*900,1,x=W/2+math.cos(a)*.15*900,y=H/2-math.sin(a)*.15*900))
    q.ink=mask_tex(m); clock.sheet(stroke([(0,0),(-.055,.075)],.014),'#241812',d=.034,th=.004,ppu=400); clock.sheet(stroke([(0,0),(.115,.055)],.010),'#241812',d=.038,th=.004,ppu=400); clock.sheet(ell(0,0,.014),'#b8332a',d=.042,th=.004,ppu=400)
    b.cal=calendar(wall,day,x=-.30,z=1.76,d=.03,w=.44,h=.52)
    nb=S.node(x=3.35,z=1.9,d=.55); nb.sheet(rrect(-.24,-.15,.48,.30,.02),'#26302c',d=0,th=.05,ppu=300); b.num=nb.sheet(None,'#141a17',rect=(-.20,-.11,.20,.11),d=.012,flags=0); b.num.ink=mask_tex(glyph.text((360,200),num,'black-han-sans-400',150,1)); b.num.inkcolor=lin('#ff5a3c')
    # counter
    c=b.counter=S.node(x=.05,d=.95); c.sheet(rrect(0,-.02,4.2,1.0,.01),'#8c6542',d=0,th=.10,ppu=200); [c.sheet(cut(rrect(.10+i*1.02,.12,.92,.72,.02),rrect(.135+i*1.02,.155,.85,.65,.015)),'#6f4d30',d=.012,th=.01,ppu=220) for i in range(4)]; c.sheet(rrect(-.07,.97,4.4,.065,.02),'#d9c7a0',d=.06,th=.14,ppu=260,bevel=1.2); top=S.node(x=.05,z=1.036,d=1.0,pitch=-90); top.sheet(None,'#d9c7a0',rect=(-.07,0,4.2,.50),gcon=.15,name='ctop')
    b.slip=S.node(x=.38,z=1.05,d=.86); pen=S.node(x=.80,z=1.036,d=.84); pen.sheet(rrect(-.05,0,.10,.05,.012),'#3a4b46',d=0,th=.08,ppu=360); b.pen=pen.sheet(stroke([(0,.05),(.05,.24)],.016),'#26302c',d=.004,ppu=360)
    p=S.node(x=2.55,z=1.036,d=.86); pot(p,0,0,0,c='#5a7f94',leaf='#5b8a5a',fl='#f0c14b',s=.95,seed=4)
    S.amb='#dfe6ea' if not rain else '#b9c6d6'; S.ambk=.36 if not rain else .33; S.top='#ffffff'; S.topk=.30; S.ao=.8; S.light(Light(-.6,3.6,4.6,17 if not rain else 13,'#fff1dc' if not rain else '#eef2fb',r=1.5)); b.win=S.light(Light(-3.4,2.6,-1.4,16 if not rain else 5,'#fff0cf' if not rain else '#c9d8ee',r=.5)); b.t=t; return b
def floor(S,color='#8b8f86',near=5.5,far=-1.,line=None,step=.8):
    f=S.node(z=0,d=near,pitch=-90); q=f.sheet(None,color,rect=(-7,0,7,near-far),name='floor2',gscale=.4,gcon=.16,lm=26)
    if line: q.ink=ink_tex(q.b,60,lambda ln,dot:([ln([(x,0),(x,near-far)],.018,taper=False,n=2) for x in np.arange(-7,7.1,step)],[ln([(-7,z),(7,z)],.018,taper=False,n=2) for z in np.arange(0,near-far,step)])); q.inkcolor=lin(line)
    return q
# ------------------------------------------------------------------ the bath house: two doors that look exactly the same
def bath(S,t=0.,night=True):
    """left door centre x=-1.0 (여탕), right door centre x=1.0 (남탕); walls at d=0. b.set(t) readability; b.cur[0/1] curtain nodes (panels swing: node.panels[i].rot)"""
    b=R_(); w=S.node(); holes=[rrect(x-.46,-.05,.92,1.86,.01) for x in (-1.0,1.0)]; q=w.sheet(cut(rrect(-3.0,-.05,6.0,3.05,.01),*holes),'#b9cdd6',d=0,th=.06,ppu=190,gcon=.12); q.ink=ink_tex(q.b,120,lambda line,dot:([line([(x,-.1),(x,3.1)],.010,taper=False,n=2) for x in np.arange(-3,3.01,.20)],[line([(-3.1,z),(3.1,z)],.010,taper=False,n=2) for z in np.arange(0,3.1,.20)])); q.inkcolor=lin('#8fa9b8'); w.sheet(cut(rrect(-3.04,-.05,6.08,.24,.01),*holes),'#5f7c8e',d=.03,ppu=150)
    for s,x in ((0,-1.0),(1,1.0)): lit(w,x-.46,0,.92,1.81,.62,d=-.55,name=f'bd{s}'); w.sheet(cut(rrect(x-.54,-.05,1.08,1.97,.012),rrect(x-.455,-.1,.91,1.93,.006)),'#5a3a26',d=.05,th=.07,ppu=240); w.light(Light(x,1.1,-.30,1.5,'#ffb566',r=.35,range=3,facing=(0,-.1,1)))
    b.cur=[]; b.txt=[]
    for x,txt in ((-1.0,'여탕'),(1.0,'남탕')):
        n=S.node(x=x,z=1.86,d=.13); n.sheet(rrect(-.55,-.02,1.10,.045,.02),'#7a5636',d=.0,th=.04,ppu=240); n.panels=[]
        for i,ch in enumerate(txt): p=n.node(x=(-.235 if i==0 else .235),z=0,d=.012+.004*i); g=blob([(-.232,.0,1),(.232,.0,1),(.236,-.40),(.225,-.80,1),(.08,-.815),(-.08,-.795),(-.225,-.80,1),(-.236,-.40)]); c=p.sheet(g,'#2f4f8f',d=0,th=.012,ppu=420,gcon=.22,warp=.1); p.ch=ch; p.sh=c; n.panels.append(p)
        b.cur.append(n)
    def set_(t):
        for n in b.cur:
            for i,p in enumerate(n.panels): inktext(p.sh,p.ch,'black-han-sans-400',.30,t,color='#f3ecd8',seed=91+i,z=-.02,R=620)
    b.set=set_; set_(t)
    # the hot-spring mark is a picture: everybody can read it
    g=S.node(x=0,z=2.42,d=.20); g.sheet(ell(0,0,.40),'#7a2f2a',d=0,th=.08,ppu=300); b.mark=g.sheet(ell(0,0,.345),'#f7e6c4',d=.03,emi='#ffc07a',glow=1.0,ppu=400,th=.01); m=g.sheet(union(cut(ell(0,-.10,.20,.115),ell(0,-.055,.205,.095)),*[stroke([(x,-.06),(x+.035,.0),(x-.035,.08),(x,.15 if x else .19)],.034) for x in (-.095,0,.095)]),'#c8362b',d=.044,th=.004,ppu=500,wob=.001); b.g=g; g.light(Light(0,0,.35,1.3,'#ffab62',r=.3,range=4))
    tiles(S,-3.25,3.25,2.95,3,color='#3f5670',d=.40,seed=14); ch=S.node(x=2.25,z=3.1,d=-.7); ch.sheet(rrect(-.24,-.3,.48,2.4,.01),'#9a5a48',d=0,th=.2,ppu=130)
    S.ground=ground(S,'#5d5560')
    if night: sky(S,moon=(-2.3,3.35,.22)); b.lights=globals()['night'](S)
    return b
# ------------------------------------------------------------------ the corridor behind the sliding door
def corridor(S,gap=.075):
    """the dark side of the door: the lit hanji panels are on the left (x -2.1..-.1), the opening at x=-.1..-.1+gap; he stands right of it (x about .55)"""
    k=R_(); S.sheet(cut(rrect(-5,-.1,10,3.4,0),rrect(-2.02,-.2,1.96+gap,2.16,0)),'#7b5a44',d=0,th=.05,ppu=170,gcon=.2,wob=0); S.sheet(cut(rrect(-5,-.1,10,.36,0),rrect(-2.10,-.2,2.12+gap,2.2,0)),'#4f3626',d=.012,ppu=150,wob=0)
    S.sheet(None,'#ffdca0',rect=(-2.6,-.1,.6,2.2),d=-.9,emi='#ffa24a',glow=.62,flags=0,name='inroom'); k.panels=[]
    for i,x in enumerate((-2.02,-1.06)):
        n=S.node(x=x,d=-.03-.03*(1-i)); n.sheet(None,'#f3dfb4',rect=(.05,.50,.91,1.88),d=-.012,emi='#ffa24a',glow=.55,trans=.25,gcon=.35,name=f'cp{i}'); n.sheet(lattice(.07,.52,.82,1.34,5,8,.018,.06),'#4d301d',d=0,ppu=280,th=.03); n.sheet(cut(rrect(0,0,.96,1.95,.006),rrect(.07,.52,.82,1.34,0)),'#5a3a25',d=.004,ppu=240,th=.03); n.sheet(rrect(.12,.08,.72,.34,.01),'#6b4730',d=.014,th=.012,ppu=240); k.panels.append(n)
    S.sheet(cut(rrect(-2.16,-.05,2.24+gap,2.16,.01),rrect(-2.02,-.1,1.96+gap,2.06,0)),'#3f281a',d=.05,th=.07,ppu=220); floor(S,'#6f4a30',line='#4b2f1d',step=.42)
    S.sheet(rrect(-5,2.5,10,.22,0),'#4f3323',d=.08,th=.12,ppu=130); k.slit=S.light(Light(-.10+gap/2,1.35,-.35,3.2,'#ffc27c',r=.10,range=6)); k.fill=S.light(Light(-1.0,1.3,.9,1.5,'#ffb566',r=.6,range=6)); S.amb='#4a5fae'; S.ambk=.30; S.top='#6a86d8'; S.topk=.16; S.bg='#0b1236'; S.ao=.8; k.moon=S.light(Light(3.8,3.2,4.5,13,'#8fb0ff',r=1.1)); return k

# ------------------------------------------------------------------ the white line (bandage -> chalk -> letters found in the world)
class Chalk:
    """a hand-drawn chalk line, visible in any light. strokes: [[(x,z),...],...] in the units of `parent`; rect=(x0,z0,x1,z1) must contain them. c.set(u): u 0..1 how much has been drawn"""
    def __init__(s,parent,strokes,rect,w=.035,d=0.,R=420,color='#fffdf4',glow=.55,smooth_=True,seed=0):
        s.rect,s.w,s.R=rect,w,R; s.P=[np.array(curve(p,14,.5,False)) if (smooth_ and len(p)>2) else np.linspace(p[0],p[-1],24) if len(p)==2 else np.concatenate([np.linspace(a,b,16) for a,b in zip(p[:-1],p[1:])]) for p in strokes]
        s.len=[np.concatenate([[0],np.cumsum(np.hypot(*np.diff(q,axis=0).T))]) for q in s.P]; s.tot=sum(l[-1] for l in s.len); W,H=int((rect[2]-rect[0])*R),int((rect[3]-rect[1])*R); n=np.random.default_rng(seed).standard_normal((H,W)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),1.1); s.noise=n/n.std(); s.wh=(W,H)
        s.q=parent.sheet(None,color,rect=rect,d=d,th=0,flags=NOAO|NOFOG|NOSHADOW,emi=color,glow=glow,glowlo=1.,gcon=.05,name='chalk'); s.u=None; s.set(1.)
    def set(s,u):
        u=round(min(max(u,0),1),4); s.q.visible=u>0
        if u==s.u or u<=0: return s
        s.u=u; W,H=s.wh; im=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(im); left=u*s.tot; k=s.R*2; T=lambda p:((p[0]-s.rect[0])*k,(s.rect[3]-p[1])*k); r=s.w*k/2
        for q,l in zip(s.P,s.len):
            if left<=0: break
            m=int(np.searchsorted(l,left)); pts=[T(p) for p in q[:max(2,min(m+1,len(q)))]]; d.line(pts,fill=255,width=int(2*r)); [d.ellipse([x-r,y-r,x+r,y+r],fill=255) for x,y in pts]; left-=l[-1]
        a=cv2.resize(np.asarray(im),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255; soft=cv2.GaussianBlur(a,(0,0),max(1.,s.w*s.R*.16)); a=np.clip((soft-.32+.10*s.noise)*3.2,0,1)*np.clip(.90+.16*s.noise,0,1); s.q.alpha=mask_tex(a); return s
def ringpts(cx,cz,r,rz=None,a0=100,n=26): return [(cx+r*math.cos(math.radians(a0+k*360/(n-1)*1.02)),cz+(rz or r)*math.sin(math.radians(a0+k*360/(n-1)*1.02))) for k in range(n)]
# ------------------------------------------------------------------ other times of day for the lane
def morning(S,sun=1.,snow=True):
    """bright winter morning after snow: the first daylight of the film"""
    sky(S,stops=((0,'#fbe6cc'),(.22,'#e9eef2'),(.55,'#b7d6ee'),(1,'#82b4e2')),moon=None,stars=0,hills=(('#c9d7e4',1.9,-4.2),('#aebfd2',1.45,-3.2)),glow=1.35)
    S.amb='#c4d8f2'; S.ambk=.40; S.top='#e6f0ff'; S.topk=.34; S.bg='#cfe0ee'; S.fog='#dfe9f2'; S.fogk=.012; S.fog0=9; S.ao=.72
    a=S.light(Light(-5.5,5.2,6.2,58*sun,'#ffdfae',r=.8)); b=S.light(Light(4.5,3.0,7.5,16,'#dfeaff',r=2.)); return a,b
def dusk(S,k=1.):
    """evening just after sunset: violet sky, first lamps"""
    sky(S,stops=((0,'#f2a56c'),(.16,'#d9828a'),(.42,'#6a5aa6'),(1,'#25306f')),moon=None,stars=18,hills=(('#4a4788',1.9,-4.2),('#35346b',1.5,-3.2)),glow=1.0)
    S.amb='#7a74b8'; S.ambk=.30; S.top='#a48cc8'; S.topk=.22; S.bg='#2a2f6a'; S.fog='#6d5c92'; S.fogk=.02; S.fog0=8; S.ao=.76
    a=S.light(Light(-4.8,3.4,6.0,24*k,'#ffb184',r=1.2)); b=S.light(Light(2.,2.4,7.2,9*k,'#ffcda0',r=1.6)); return a,b
def snowground(S,color='#eef2f8'):
    g=ground(S,color); g.sheets[-1].gcon=.10; return g
