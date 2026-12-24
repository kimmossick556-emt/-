"""cast.py - the paper puppets."""
from stage import *; import glyph
PHARM='행복\n약국'      # what stands on her slip
SKIN='#efc39c'; SKIN2='#e3ab82'; BLUSH='#e58f7c'; INKC='#241a17'; HAIR='#ece6dc'; HAIR2='#cbc3b9'; PLUM='#8e2f4e'; PERSIMMON='#e8642a'; CREAM='#f3e6cf'
def ink_tex(b,ppu,draw,ss=2):
    """line art on a sheet: draw(line, dot) in local units"""
    x0,z0,x1,z1=b; w,h=max(4,int((x1-x0)*ppu)),max(4,int((z1-z0)*ppu)); im=Image.new('L',(w*ss,h*ss),0); d=ImageDraw.Draw(im); k=ppu*ss; P=lambda p:((p[0]-x0)*k,(z1-p[1])*k)
    def line(pts,wd=.008,n=12,taper=True):
        L=curve(pts,n,.5,False) if len(pts)>2 else np.linspace(pts[0],pts[1],n)
        for i in range(len(L)-1):
            t=i/(len(L)-1); q=wd*(math.sin(math.pi*min(max(t,.08),.92))**.6 if taper else 1); a,b_=P(L[i]),P(L[i+1]); d.line([a,b_],fill=255,width=max(1,int(q*k))); r=q*k/2; d.ellipse([a[0]-r,a[1]-r,a[0]+r,a[1]+r],fill=255)
    def dot(x,z,r,rz=None): c=P((x,z)); d.ellipse([c[0]-r*k,c[1]-(rz or r)*k,c[0]+r*k,c[1]+(rz or r)*k],fill=255)
    draw(line,dot); return mask_tex(cv2.resize(np.asarray(im),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255)
def inked(sh,ppu,draw,color=INKC,alpha=1.,ss=2): sh.ink=ink_tex(sh.b,ppu,draw,ss); sh.inkcolor=lin(color); return sh
def flower(x,z,r,rot=0,n=5): return union(*[ell(x+math.cos(rot+i*2*math.pi/n)*r*.62,z+math.sin(rot+i*2*math.pi/n)*r*.62,r*.5) for i in range(n)])
def flowers(node,area,d,colors,r=.035,gap=.13,seed=0,ppu=300,center='#f6d77a',flags=CAST|PUPPET):
    """small cut-out blossoms scattered inside `area`"""
    rng=np.random.default_rng(seed); x0,z0,x1,z1=area.bounds; P=[]
    for i in range(400):
        x,z=rng.uniform(x0,x1),rng.uniform(z0,z1)
        if area.buffer(-r*.7).contains(Point(x,z)) and all(math.hypot(x-a,z-b)>gap for a,b in P): P.append((x,z))
    for k,c in enumerate(colors):
        g=[flower(x,z,r*rng.uniform(.8,1.15),rng.uniform(0,6)) for i,(x,z) in enumerate(P) if i%len(colors)==k]
        if g: node.sheet(clip(union(*g),area),c,d=d,th=.004,ppu=ppu,wob=0,bevel=.5,flags=flags)
    if center and P: node.sheet(clip(union(*[ell(x,z,r*.24) for x,z in P]),area),center,d=d+.003,th=.003,ppu=ppu,wob=0,flags=0).lm=190   # the dots are smaller than a cell of the light map: without this one of them can turn black

class Puppet:
    """shared rig: root > hip > (body, arms, neck > head > face); legs hang from root."""
    def __init__(s,parent,x=0,d=0,ppu=320,scale=1.):
        s.root=parent.node(x=x,d=d,sx=scale,sz=scale); s.ppu=ppu; s.hip=s.root.node(); s.t=0; s.eyes='open'; s.mouth='shut'; s.look=(0.,0.); s.turn=0.; s.brow=0.; s.build(); s.face()
        for lg in s.legs: lg._z=lg.z
    def S(s,n,g,c,d=0.,**k):
        k.setdefault('ppu',s.ppu); q=n.sheet(g,c,d=d,**k); q.flags|=PUPPET; return q
    def arm(s,x,z,color,L1,L2,w,d,hand=SKIN,cuff=None):
        up=s.hip.node(x=x,z=z,d=d); s.S(up,stroke([(0,.02),(0,-L1*.5),(0,-L1)],[w*1.05,w,w*.92]),color,d=0); lo=up.node(z=-L1,d=.012); s.S(lo,clip(stroke([(0,.01),(0,-L2*.5),(0,-L2)],[w*.92,w*.9,w*.86]),box(-1,-L2-.006,1,1)),color,d=0); hd=lo.node(z=-L2,d=-.006); s.S(hd,s.hand_shape(w),hand,d=0)
        if cuff: s.S(lo,rrect(-w*.47,-L2-.012,w*.94,.05,.012),cuff,d=.006)
        return dict(up=up,lo=lo,hand=hd,x=x,z=z,L1=L1,L2=L2,d0=d)
    def hand_shape(s,w): return union(ell(0,-w*.42,w*.46,w*.56),stroke([(w*.28,-w*.12),(w*.56,-w*.38),(w*.55,-w*.62)],[w*.3,w*.3,w*.22]))
    def bend(s,arm,a,b=0,h=0): arm['up'].rot,arm['lo'].rot,arm['hand'].rot=a,b,h
    def front(s,arm,on=True,d=.075): arm['up'].d=d if on else arm['d0']; return s
    def reach(s,arm,x,z,h=0,elbow=None):
        """put the wrist at (x,z), measured from the puppet's feet (hip space). elbow: +1/-1 which way it bends (default: outward). h: hand angle relative to the forearm"""
        dx,dz=x-arm['x'],z-arm['z']; a,b=arm['L1'],arm['L2']; r=min(max(math.hypot(dx,dz),abs(a-b)+.02),a+b-.004); p=math.atan2(dx,-dz); e=(1 if arm is s.armR else -1) if elbow is None else elbow
        g=math.acos(max(-1,min(1,(a*a+r*r-b*b)/(2*a*r)))); u=p+e*g; ex,ez=a*math.sin(u),-a*math.cos(u); tx,tz=r*math.sin(p),-r*math.cos(p); w=math.atan2(tx-ex,-(tz-ez)); s.bend(arm,math.degrees(u),math.degrees(w-u),h); return s
    def sit(s,on=True):
        """on the floor with folded legs"""
        if not hasattr(s,'lap'):
            w,c,z=s.LAP; s.lap=s.root.node(z=z,d=.05); q=s.S(s.lap,blob([(-w,.03),(-w*.98,.12),(-w*.6,.20),(0,.17),(w*.6,.20),(w*.98,.12),(w,.03),(w*.5,-.005),(0,.012),(-w*.5,-.005)]),c,d=0,bevel=1.3,round=.02); inked(q,s.ppu,lambda line,dot:[line([(-w*.75,.06),(-w*.2,.10),(w*.35,.05)],.008),line([(w*.75,.06),(w*.35,.09),(w*.1,.12)],.008)],'#1b2140' if s.LAP[1]=='#313a5e' else '#2c2825'); s.lapf=None
        s.lap.visible=on; s.root.z=-s.LAP[2] if on else 0.
        for l in s.legs: l.visible=not on
        return s
    def face(s,eyes=None,mouth=None,look=None,turn=None,brow=None):
        """rebuild the features for this pose (cheap: textures are cached)"""
        if eyes is not None: s.eyes=eyes
        if mouth is not None: s.mouth=mouth
        if look is not None: s.look=look
        if turn is not None: s.turn=turn
        if brow is not None: s.brow=brow
        s.feat.sheets.clear(); s.draw_face(); return s

class Wife(Puppet):
    """small, round, white perm, plum vest, hands usually behind her back"""
    H=1.5; LAP=(.40,'#313a5e',.17); INKSS=2      # INKSS: how finely the wrinkles are drawn (more for a close-up)
    def build(s,vest=PLUM,vest2='#742440',hair=HAIR,hair2=HAIR2,scarf=False):
        h=s.hip; s.skin=SKIN; s.vestc,s.vestc2=vest,vest2; s.legs=[]
        for k in (-1,1):
            lg=s.root.node(x=k*.105,z=.30,d=-.02); s.S(lg,blob([(-.10,.06),(-.115,-.08),(-.075,-.2),(.075,-.2),(.115,-.08),(.10,.06)]),'#313a5e',d=0); flowers(lg,ell(0,-.07,.095,.11),.012,['#b8a7d6','#d98aa0'],r=.022,gap=.07,seed=5+k,ppu=s.ppu,center=None)
            s.S(lg,blob([(-.075,-.2),(-.085,-.27),(.02,-.3),(.105,-.28),(.09,-.22),(.05,-.2)]) if k>0 else blob([(.075,-.2),(.085,-.27),(-.02,-.3),(-.105,-.28),(-.09,-.22),(-.05,-.2)]),'#f5f1e8',d=.012); s.legs.append(lg)
        s.armL=s.arm(-.235,.74,'#d9a3ae',.2,.17,.115,-.012,cuff='#f1dfe2'); s.armR=s.arm(.235,.74,'#d9a3ae',.2,.17,.115,-.012,cuff='#f1dfe2')
        body=blob([(-.30,.28),(-.315,.46),(-.25,.68),(-.13,.82),(.13,.82),(.25,.68),(.315,.46),(.30,.28),(.15,.235),(0,.225),(-.15,.235)]); s.S(h,body,'#e7bcc4',d=0); s.body=body
        half=lambda k:clip(body.buffer(.006),blob([(k*.035,.86,1),(k*.36,.86,1),(k*.36,.2,1),(k*.02,.2,1),(k*.02,.5)])); s.vest=[]
        for k in (-1,1):
            v=s.S(h,half(k),vest,d=.018); s.vest.append(v)
            inked(v,s.ppu,lambda line,dot,k=k:[line([(k*.03,z),(k*.17,z-.02),(k*.33,z+.0)],.006,taper=False) for z in (.34,.44,.54,.64,.74)],vest2)
        flowers(h,union(half(-1),half(1)).buffer(-.02),.026,['#f2b8bf','#f0d9a6','#e98fa0'],r=.032,gap=.14,seed=11,ppu=s.ppu)
        s.S(h,union(blob([(-.11,.83),(-.02,.72),(-.0,.79),(-.02,.86)]),blob([(.11,.83),(.02,.72),(.0,.79),(.02,.86)])),'#f7e9ea',d=.03)
        s.neck=h.node(z=.80,d=.035); s.head=s.neck.node(z=.0)
        s.hairb=s.S(s.head,cloud(0,.30,.375,.335,13,.25,seed=2),hair2,d=-.02); s.S(s.head,cloud(0,.33,.345,.31,12,.25,seed=5,rot=.3),mix(hair2,hair,.5),d=.0)
        s.facep=s.S(s.head,blob([(-.262,.27),(-.255,.13),(-.16,.02),(0,-.015),(.16,.02),(.255,.13),(.262,.27),(.2,.42),(0,.47),(-.2,.42)]),s.skin,d=.022); s.feat=s.head.node(d=.036)
        s.hf=s.head.node(d=.05); f=cut(cloud(0,.45,.335,.215,12,.31,seed=9),blob([(-.235,.16),(-.215,.33),(-.1,.385),(.04,.36),(.13,.39),(.215,.33),(.235,.16),(0,-.2)])); c=s.S(s.hf,f,hair,d=0)
        def curls(line,dot):
            rng=np.random.default_rng(3)
            for i in range(13):
                a=rng.uniform(.1,3.04); r=rng.uniform(.5,1.05); x,z=math.cos(a)*.30*r,.45+math.sin(a)*.19*r; q=rng.uniform(.028,.042); p=rng.uniform(0,6); line([(x+math.cos(p+t)*q*(1-t/7),z+math.sin(p+t)*q*(1-t/7)) for t in np.linspace(0,4.4,9)],.0065)
        inked(c,s.ppu,curls,hair2); s.scarfn=h.node(z=.815,d=.045); s.scarfn.visible=scarf
        s.S(s.scarfn,blob([(-.2,.02),(-.17,.075),(0,.05),(.17,.075),(.2,.02),(.12,-.055),(0,-.075),(-.12,-.055)]),PERSIMMON,d=0); tail=s.S(s.scarfn,blob([(.04,-.03,1),(.14,-.03,1),(.17,-.2),(.155,-.34,1),(.055,-.34,1),(.06,-.2)]),PERSIMMON,d=-.006); inked(tail,s.ppu,lambda line,dot:[line([(x,-.34),(x,-.3)],.006,taper=False) for x in (.07,.09,.11,.13)],'#a93f16')
        s.backhair=s.S(s.head,cloud(0,.33,.335,.30,12,.24,seed=21),hair,d=.056); s.backhair.visible=False; inked(s.backhair,s.ppu,lambda line,dot:[line([(math.cos(a+t)*.035*(1-t/7)+x,z+math.sin(a+t)*.035*(1-t/7)) for t in np.linspace(0,4.4,9)],.0065) for a,x,z in ((0,-.18,.42),(1,.02,.5),(2,.2,.4),(3,-.08,.3),(4,.12,.26),(5,-.22,.2),(.5,.0,.14),(1.5,.24,.18),(2.5,-.1,.55),(3.5,.13,.56))],hair2)
        s.behind()
    def behind(s): s.bend(s.armL,-16,70,0); s.bend(s.armR,16,-70,0); s.armL['up'].d=s.armR['up'].d=-.03
    def back(s,on=True):
        """seen from behind: whole vest, hands clasped on the back"""
        if not hasattr(s,'backv'):
            n=s.backv=s.hip.node(); v=s.S(n,s.body.buffer(.008),s.vestc,d=.036); inked(v,s.ppu,lambda line,dot:[line([(-.33,z),(0,z-.025),(.33,z)],.006,taper=False) for z in (.34,.44,.54,.64,.74)],s.vestc2); flowers(n,s.body.buffer(-.03),.044,['#f2b8bf','#f0d9a6','#e98fa0'],r=.032,gap=.14,seed=29,ppu=s.ppu)
            for k in (-1,1): s.S(n,stroke([(k*.27,.66),(k*.30,.50),(k*.13,.42)],[.11,.115,.10]),'#d9a3ae',d=.056); s.S(n,ell(k*.055,.405,.06,.048,k*12),s.skin,d=.066+.008*k)
        n=s.backv; n.visible=on; s.backhair.visible=on; s.feat.visible=s.hf.visible=s.facep.visible=not on; s.armL['up'].visible=s.armR['up'].visible=not on; return s
    def draw_face(s):
        F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.22*abs(t); X=lambda x:x*sq+t*.105; s.hf.x=t*.022; s.head.sx=1.
        for k in (-1,1): s.S(F,ell(X(k*.165),.135,.058*sq,.044),BLUSH,d=.0,th=.003,wob=0,bevel=.3,trans=.2)
        def lines(line,dot):
            for k in (-1,1):
                if t*k<.75: line([(X(k*.082),.115),(X(k*.115),.085),(X(k*.118),.055)],.0055)   # cheek fold
                if s.eyes in('open','sad','wide'): line([(X(k*.06),.198),(X(k*.095),.19),(X(k*.125),.2)],.0045)
                for j in (0,1): line([(X(k*.158),.232-j*.017),(X(k*.186),.238-j*.03)],.005,n=4)
            line([(X(-.075),.355),(X(0),.364),(X(.075),.355)],.0045); line([(X(-.055),.332),(X(0),.34),(X(.055),.332)],.004)
        base=s.S(F,ell(0,.2,.25,.21),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lines,'#b87f5c',ss=s.INKSS)
        for k in (-1,1):
            ex,ez=X(k*.092),.232; br=s.brow
            s.S(F,stroke([(X(k*.052),.292+br*.03),(X(k*.095),.308+br*.012),(X(k*.137),.29-br*.012)],[.012,.019,.010]),'#a9a099',d=.004,th=.003,wob=0)
            if s.eyes=='shut': s.S(F,stroke([(ex-.034,ez+.002),(ex,ez-.015),(ex+.034,ez+.002)],[.007,.013,.007]),INKC,d=.004,th=.002,wob=0)
            elif s.eyes=='smile': s.S(F,stroke([(ex-.034,ez-.012),(ex,ez+.014),(ex+.034,ez-.012)],[.007,.014,.007]),INKC,d=.004,th=.002,wob=0)
            else:
                r=.0245 if s.eyes=='wide' else .021; s.S(F,ell(ex+lx*.012,ez+lz*.010,r*.86,r),INKC,d=.004,th=.002,wob=0,gcon=.02); s.S(F,ell(ex+lx*.012-.006,ez+lz*.010+.008,.0062),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.10,flags=0)
                s.S(F,stroke([(ex-.034,ez+.012),(ex-.004,ez+.031),(ex+.034,ez+(.008 if s.eyes!='sad' else .0))],[.006,.011,.006]),INKC,d=.006,th=.002,wob=0)
        s.S(F,blob([(X(-.022)+t*.012,.155),(X(-.03)+t*.02,.128),(X(0)+t*.03,.112),(X(.03)+t*.02,.128),(X(.022)+t*.012,.155),(X(0)+t*.012,.178)]),SKIN2,d=.006,th=.008,wob=0,bevel=1.2)
        m=s.mouth; mx=X(0)+t*.012
        if m=='shut': s.S(F,stroke([(mx-.036,.066),(mx,.060),(mx+.036,.066)],[.005,.010,.005]),'#9a4a40',d=.004,th=.002,wob=0)
        elif m=='smile': s.S(F,stroke([(mx-.055,.076),(mx,.048),(mx+.055,.076)],[.006,.012,.006]),'#9a4a40',d=.004,th=.002,wob=0)
        elif m=='sad': s.S(F,stroke([(mx-.036,.052),(mx,.064),(mx+.036,.052)],[.005,.010,.005]),'#9a4a40',d=.004,th=.002,wob=0)
        else:
            rx,rz={'a':(.040,.040),'e':(.046,.022),'o':(.026,.032),'i':(.040,.013),'u':(.020,.020)}.get(m,(.03,.03)); s.S(F,ell(mx,.06,rx,rz),'#7a2620',d=.004,th=.002,wob=0)
            if m in('a','e'): s.S(F,clip(ell(mx,.06-rz*.55,rx*.7,rz*.55),ell(mx,.06,rx*.92,rz*.92)),'#d86b62',d=.006,th=0,wob=0,flags=0)

class Husband(Puppet):
    """tall and thin; round face under a flat brim = the letter ㅎ"""
    H=2.1; LAP=(.40,'#4a4540',.36)
    def build(s):
        h=s.hip; s.skin='#e9b78e'; s.legs=[]
        for k in (-1,1):
            lg=s.root.node(x=k*.085,z=.62,d=-.02); s.S(lg,blob([(-.075,.08,1),(-.07,-.25),(-.058,-.545,1),(.058,-.545,1),(.07,-.25),(.075,.08,1)]),'#4a4540',d=0); s.S(lg,blob([(-.06,-.53),(-.075,-.6),(0,-.622),(.10,-.615),(.10,-.565),(.05,-.53)]) if k>0 else blob([(.06,-.53),(.075,-.6),(0,-.622),(-.10,-.615),(-.10,-.565),(-.05,-.53)]),'#2f2521',d=.012); s.legs.append(lg)
        coat='#b48c5e'; s.armL=s.arm(-.235,1.20,coat,.30,.27,.115,-.04,hand=s.skin,cuff='#8f6c45'); s.armR=s.arm(.235,1.20,coat,.30,.27,.115,-.04,hand=s.skin,cuff='#8f6c45')     # behind the coat, cuffs too
        body=blob([(-.255,.46,1),(-.262,.8),(-.235,1.1),(-.13,1.27),(.13,1.27),(.235,1.1),(.262,.8),(.255,.46,1),(0,.435)]); b=s.S(h,body,coat,d=0); s.body=body
        inked(b,s.ppu,lambda line,dot:(line([(.012,1.2),(.016,.85),(.012,.445)],.007,taper=False),[dot(.06,z,.014) for z in (.98,.82,.66)],line([(-.19,.74),(-.09,.74)],.008,taper=False),line([(.13,.74),(.21,.74)],.008,taper=False)),'#74532f')
        for k in (-1,1): s.S(h,blob([(k*.02,1.24,1),(k*.13,1.26,1),(k*.17,1.05,1),(k*.075,.93,1),(k*.015,1.05,1)]),'#c49b6c',d=.014)
        s.scarfn=h.node(z=1.255,d=.03); s.S(s.scarfn,blob([(-.165,.01),(-.15,.075),(0,.052),(.15,.075),(.165,.01),(.1,-.06),(0,-.078),(-.1,-.06)]),PERSIMMON,d=0); tl=s.S(s.scarfn,blob([(-.13,-.03,1),(-.03,-.03,1),(-.045,-.22),(-.05,-.38,1),(-.15,-.38,1),(-.16,-.2)]),PERSIMMON,d=-.008); inked(tl,s.ppu,lambda line,dot:[line([(x,-.38),(x,-.335)],.006,taper=False) for x in (-.135,-.115,-.095,-.075)],'#a93f16')
        s.neck=h.node(z=1.265,d=.04); s.head=s.neck.node(); s.S(s.head,union(ell(-.232,.2,.04,.055),ell(.232,.2,.04,.055)),SKIN2,d=-.004); s.sideh=s.S(s.head,union(ell(-.205,.29,.05,.08),ell(.205,.29,.05,.08)),'#d9d4cc',d=.004); s.facep=s.S(s.head,ell(0,.215,.225,.225),s.skin,d=.01); s.feat=s.head.node(d=.024)
        s.backhair=s.S(s.head,blob([(-.236,.40),(-.24,.2),(-.2,.075),(-.1,.035),(0,.06),(.1,.035),(.2,.075),(.24,.2),(.236,.40)]),'#d9d4cc',d=.03); s.backhair.visible=False; inked(s.backhair,s.ppu,lambda line,dot:[line([(x,.33),(x*1.05,.2),(x*.9,.08)],.005) for x in (-.17,-.1,-.03,.04,.11,.18)],'#bdb6ad')
        s.hat=s.head.node(z=.385,d=.045); s.S(s.hat,blob([(-.175,.0,1),(-.165,.12),(-.12,.185),(-.02,.165),(.02,.165),(.12,.185),(.165,.12),(.175,.0,1)]),'#4b4348',d=0); s.S(s.hat,rrect(-.176,.0,.352,.05,.005),'#2b2427',d=.008,th=.004); s.S(s.hat,blob([(-.36,.012),(-.2,-.028),(0,-.036),(.2,-.028),(.36,.012),(.2,.026),(0,.03),(-.2,.026)]),'#544b51',d=.02)
        s.S(s.hat,blob([(-.36,.012),(-.2,-.028),(0,-.036),(.2,-.028),(.36,.012),(.2,-.012),(0,-.02),(-.2,-.012)]),'#3d363a',d=.026,th=.004)
        s.bald=s.S(s.head,blob([(-.2,.30),(-.17,.40),(-.08,.452),(.02,.45),(.1,.44),(.17,.40),(.2,.30),(.1,.36),(0,.375),(-.1,.36)]),'#d9d4cc',d=.018); s.bald.visible=False; s.backtop=s.S(s.head,blob([(-.238,.36),(-.20,.43),(-.1,.462),(0,.47),(.1,.462),(.20,.43),(.238,.36),(0,.30)]),'#d9d4cc',d=.029); s.backtop.visible=False; s.low=[s.S(s.head,clip(ell(0,.215,.225,.225),box(-1,-1,1,.246)),s.skin,d=.01),s.S(s.head,union(ell(-.216,.165,.032,.07),ell(.216,.165,.032,.07)),'#d9d4cc',d=.004)]; s.islow=False; s.low[0].visible=s.low[1].visible=False; s.hatz(0); s.bend(s.armL,-7,6); s.bend(s.armR,7,-6)
    def hatz(s,down=0.,tilt=0.):
        """down=1: the brim hides his eyes. The brim and the round face make the letter ㅎ either way."""
        s.hat.z=.385-.150*down; s.hat.d=.045+.02*down; s.hat.rot=tilt; lo=down>.5
        if lo!=s.islow: s.islow=lo; s.low[0].visible=s.low[1].visible=lo; s.facep.visible=s.sideh.visible=not lo; s._st=None      # nothing of his head looks out above the lowered hat
        return s
    def hatoff(s,on=True):
        """no hat on his head (he is holding it)"""
        s.hat.visible=not on; s.bald.visible=on; s.backtop.visible=on and s.backhair.visible; return s
    def held_hat(s,hand):
        """a second hat, hanging from the given hand"""
        n=hand.node(z=-.1,d=.03); s.S(n,blob([(-.175,.0,1),(-.165,.12),(-.12,.185),(-.02,.165),(.02,.165),(.12,.185),(.165,.12),(.175,.0,1)]),'#4b4348',d=0); s.S(n,rrect(-.176,.0,.352,.05,.005),'#2b2427',d=.008,th=.004); s.S(n,blob([(-.36,.012),(-.2,-.028),(0,-.036),(.2,-.028),(.36,.012),(.2,.026),(0,.03),(-.2,.026)]),'#544b51',d=.02); return n
    def back(s,on=True):
        if not hasattr(s,'backv'):
            n=s.backv=s.hip.node(); c=s.S(n,s.body.buffer(.006),'#b48c5e',d=.034); inked(c,s.ppu,lambda line,dot:(line([(0,1.2),(0,.8),(0,.45)],.007,taper=False),line([(-.13,.86),(.13,.86)],.012,taper=False),dot(-.11,.86,.012),dot(.11,.86,.012)),'#74532f'); s.S(n,blob([(-.15,1.24),(0,1.21),(.15,1.24),(.12,1.3),(-.12,1.3)]),'#c49b6c',d=.044)
        s.backv.visible=on; s.backhair.visible=on; s.backtop.visible=on and not s.hat.visible; s.feat.visible=not on; s.scarfn.sheets[1].visible=not on; return s
    def draw_face(s):
        F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.2*abs(t); X=lambda x:x*sq+t*.088; s.hat.x=t*.012
        for k in (-1,1): s.S(F,clip(ell(X(k*.145),.13,.044*sq,.034),ell(0,.2,.207,.197)),BLUSH,d=0,th=.003,wob=0,bevel=.3)
        base=s.S(F,clip(ell(0,.2,.21,.2),box(-1,-1,1,.244)) if s.islow else ell(0,.2,.21,.2),s.skin,d=-.004,th=0,wob=0,bevel=0,flags=0); inked(base,s.ppu,lambda line,dot:[(line([(X(k*.07),.13),(X(k*.105),.10),(X(k*.108),.062)],.0055),[line([(X(k*.135),.225-j*.016),(X(k*.163),.232-j*.03)],.005,n=4) for j in (0,1)]) for k in (-1,1) if t*k<.75],'#b07a55')
        for k in (-1,1):
            ex,ez=X(k*.080),.222; br=s.brow; s.S(F,blob([(X(k*.032),.268+br*.02),(X(k*.075),.294+br*.012),(X(k*.128),.268-br*.012),(X(k*.118),.252-br*.012),(X(k*.075),.268+br*.012),(X(k*.036),.254+br*.02)]),'#e4dfd6',d=.006,th=.006,wob=0)
            if s.eyes=='shut': s.S(F,stroke([(ex-.03,ez),(ex,ez-.013),(ex+.03,ez)],[.006,.012,.006]),INKC,d=.004,th=.002,wob=0)
            elif s.eyes=='smile': s.S(F,stroke([(ex-.032,ez-.012),(ex,ez+.013),(ex+.032,ez-.012)],[.006,.013,.006]),INKC,d=.004,th=.002,wob=0)
            else: s.S(F,ell(ex+lx*.012,ez+lz*.01,.0175,.021),INKC,d=.004,th=.002,wob=0,gcon=.02); s.S(F,ell(ex+lx*.012-.005,ez+lz*.01+.007,.0056),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.1,flags=0)
        s.S(F,blob([(X(-.026)+t*.02,.165),(X(-.038)+t*.034,.13),(X(0)+t*.046,.112),(X(.038)+t*.034,.13),(X(.026)+t*.02,.165),(X(0)+t*.02,.20)]),SKIN2,d=.008,th=.01,wob=0,bevel=1.2); mx=X(0)+t*.016
        for k in (-1,1): s.S(F,blob([(mx+k*.004,.108),(mx+k*.05,.104),(mx+k*.088,.082),(mx+k*.045,.083),(mx+k*.004,.092)]),'#e4dfd6',d=.012,th=.006,wob=0)
        m=s.mouth
        if m=='shut': s.S(F,stroke([(mx-.03,.062),(mx,.057),(mx+.03,.062)],[.005,.009,.005]),'#8f4338',d=.004,th=.002,wob=0)
        elif m=='smile': s.S(F,stroke([(mx-.045,.07),(mx,.046),(mx+.045,.07)],[.006,.011,.006]),'#8f4338',d=.004,th=.002,wob=0)
        else:
            rx,rz={'a':(.046,.046),'e':(.05,.026),'o':(.030,.036),'i':(.044,.015),'u':(.024,.022)}.get(m,(.03,.03)); s.S(F,ell(mx,.052,rx,rz),'#6f211b',d=.004,th=.002,wob=0)
            if m in('a','e'): s.S(F,clip(ell(mx,.052-rz*.6,rx*.7,rz*.5),ell(mx,.052,rx*.92,rz*.92)),'#d2655b',d=.006,th=0,wob=0,flags=0)

class Neighbour(Wife):
    """the other grandmother: knitted cap, long green coat, round glasses"""
    def build(s):
        super().build(vest='#3f6f5c',vest2='#2c5143',hair='#b7b0a8',hair2='#948d86')
        cap=s.head.node(d=.066); s.S(cap,blob([(-.315,.36),(-.30,.53),(-.17,.67),(0,.71),(.17,.67),(.30,.53),(.315,.36),(0,.40)]),'#5d6f9c',d=0); band=s.S(cap,blob([(-.335,.30),(-.33,.385),(0,.43),(.33,.385),(.335,.30),(0,.345)]),'#7d90bd',d=.014,bevel=1.2); inked(band,s.ppu,lambda line,dot:[line([(x,.30+.045*(1-(x/.33)**2)),(x,.385+.045*(1-(x/.33)**2))],.006,taper=False) for x in np.linspace(-.3,.3,17)],'#5d6f9c'); s.S(cap,cloud(0,.735,.075,.07,9,.3,seed=6),'#dfe4f0',d=.01); s.cap=cap; s.backhair.color=lin('#8d8680'); s.backhair.inkcolor=lin('#544d49')
    def draw_face(s):
        super().draw_face(); t=s.turn; sq=1-.22*abs(t); X=lambda x:x*sq+t*.105
        for k in (-1,1): s.S(s.feat,cut(ell(X(k*.094),.228,.066*(1-.08*abs(t)),.060),ell(X(k*.094),.228,.056*(1-.08*abs(t)),.050)),'#6a4a3a',d=.012,th=.006,wob=0)
        s.S(s.feat,stroke([(X(-.03),.236),(X(0)+t*.02,.244),(X(.03),.236)],.010),'#6a4a3a',d=.012,th=.006,wob=0)

class Young(Puppet):
    """bank clerk / teacher: medium height, plain and friendly. style: 'clerk' or 'teacher'"""
    H=1.85; LAP=(.36,'#2b3350',.38)
    STY=dict(clerk=('#34508a','#f0c14b','#2c2220','#2b3350'),teacher=('#c98a4b','#f4ead6','#5a3a2a','#4b5668'),man=('#5b7a58','#d9c89a','#2a2321','#3a3a44'),man2=('#7d6a8c','#e8dcc4','#4a4643','#41404c'),woman=('#d9a441','#f7ecd2','#3a2620','#6b4a5e'),kid=('#c9503f','#f7e3b8','#241c1a','#36466e'))
    def build(s,style=None):
        s.style=style or s.style; cl=s.style=='clerk'; h=s.hip; s.skin='#f3cfae'; top,trim,hair,legc=s.STY[s.style]; bun=s.style in('teacher',); short=s.style in('man','man2','kid')
        s.legs=[]
        for k in (-1,1): lg=s.root.node(x=k*.085,z=.55,d=-.02); s.legs.append(lg); s.S(lg,blob([(-.075,.08,1),(-.07,-.25),(-.055,-.49,1),(.055,-.49,1),(.07,-.25),(.075,.08,1)]),legc,d=0); s.S(lg,rrect(-.07 if k>0 else -.09,-.545,.16,.075,.03),'#26201e',d=.012)
        s.armL=s.arm(-.215,1.10,top,.26,.24,.10,-.012,hand=s.skin,cuff=trim); s.armR=s.arm(.215,1.10,top,.26,.24,.10,-.012,hand=s.skin,cuff=trim)
        body=blob([(-.225,.46,1),(-.222,.8),(-.215,1.02),(-.12,1.17),(.12,1.17),(.215,1.02),(.222,.8),(.225,.46,1),(0,.44)]); b=s.S(h,body,top,d=0); inked(b,s.ppu,lambda line,dot:(line([(0,1.0),(0,.45)],.007,taper=False),[dot(.035,z,.012) for z in (.92,.78,.64)]),mix(top,'#000000',.45) if s.style!='teacher' else '#8a5a2c')
        s.S(h,blob([(-.09,1.17,1),(.09,1.17,1),(0,.98,1)]),'#f7f1e6',d=.012)
        if cl: s.S(h,union(blob([(-.10,1.15),(0,1.10),(.10,1.15),(.06,1.19),(-.06,1.19)]),blob([(-.015,1.11,1),(-.06,.98,1),(.0,1.0,1)]),blob([(.015,1.11,1),(.07,.97,1),(.01,1.0,1)])),trim,d=.024); s.S(h,rrect(.07,.90,.10,.045,.008),'#f7f1e6',d=.012,th=.004)
        s.neck=h.node(z=1.17,d=.03); s.head=s.neck.node(); s.S(s.head,rrect(-.05,-.05,.10,.12,.02),mix(s.skin,'#b87f5c',.3),d=-.012)
        s.hairb=s.S(s.head,blob([(-.265,.10),(-.275,.32),(-.16,.50),(0,.535),(.16,.50),(.275,.32),(.265,.10),(.2,.02),(-.2,.02)]) if cl or s.style=='woman' else union(blob([(-.245,.18),(-.25,.34),(-.15,.49),(0,.52),(.15,.49),(.25,.34),(.245,.18)]),ell(.0,.55,.12,.10) if bun else None),hair,d=-.006)
        s.facep=s.S(s.head,blob([(-.215,.27),(-.20,.13),(-.1,.03),(0,.005),(.1,.03),(.20,.13),(.215,.27),(.16,.42),(0,.46),(-.16,.42)]),s.skin,d=.01); s.feat=s.head.node(d=.024)
        s.hf=s.S(s.head,cut(blob([(-.245,.20),(-.25,.36),(-.14,.50),(0,.525),(.14,.50),(.25,.36),(.245,.20),(.2,.22),(0,.24),(-.2,.22)]),blob([(-.205,.12),(-.19,.31),(-.05,.375),(.10,.36),(.195,.29),(.205,.12),(0,-.1)])),hair,d=.036)
        s.backhair=s.S(s.head,blob([(-.262,.10),(-.27,.32),(-.16,.495),(0,.53),(.16,.495),(.27,.32),(.262,.10),(.2,.03),(-.2,.03)]),hair,d=.05); s.backhair.visible=False; s.bend(s.armL,-6,5); s.bend(s.armR,6,-5)
    def back(s,on=True): s.backhair.visible=on; s.feat.visible=not on; return s
    def draw_face(s):
        F=s.feat; t=s.turn; lx,lz=s.look; sq=1-.2*abs(t); X=lambda x:x*sq+t*.085; s.hf.x=t*.014; mx=X(0)+t*.014
        for k in (-1,1):
            s.S(F,ell(X(k*.135),.125,.040*sq,.030),'#f0a08c',d=0,th=.003,wob=0,bevel=.3); ex,ez=X(k*.080),.215
            s.S(F,stroke([(X(k*.045),.282+s.brow*.02),(X(k*.08),.294),(X(k*.118),.280)],[.008,.012,.007]),'#4a3630',d=.004,th=.002,wob=0)
            if s.eyes in('shut','smile'): z=1 if s.eyes=='smile' else -1; s.S(F,stroke([(ex-.030,ez-.010*z),(ex,ez+.012*z),(ex+.030,ez-.010*z)],[.006,.012,.006]),INKC,d=.004,th=.002,wob=0)
            else: s.S(F,ell(ex+lx*.012,ez+lz*.01,.018,.024),INKC,d=.004,th=.002,wob=0,gcon=.02); s.S(F,ell(ex+lx*.012-.005,ez+lz*.01+.009,.0062),'#fff8ec',d=.007,th=0,wob=0,emi='#ffffff',glow=.1,flags=0)
            if s.style=='teacher': s.S(F,cut(ell(ex,ez,.060,.055),ell(ex,ez,.052,.047)),'#3a2a26',d=.012,th=.005,wob=0)
        if s.style=='teacher': s.S(F,stroke([(X(-.028),.222),(mx,.230),(X(.028),.222)],.009),'#3a2a26',d=.012,th=.005,wob=0)
        s.S(F,ell(mx+t*.012,.145,.017,.020),'#e6ab88',d=.006,th=.006,wob=0,bevel=1.2); m=s.mouth
        if m in('shut','smile'): q=.012 if m=='shut' else .024; s.S(F,stroke([(mx-.036,.080+q*.4),(mx,.080-q*.5),(mx+.036,.080+q*.4)],[.005,.010,.005]),'#b0524a',d=.004,th=.002,wob=0)
        else:
            rx,rz={'a':(.034,.034),'e':(.040,.020),'o':(.022,.028),'i':(.036,.012),'u':(.018,.018)}.get(m,(.03,.03)); s.S(F,ell(mx,.078,rx,rz),'#7a2620',d=.004,th=.002,wob=0)
            if m in('a','e'): s.S(F,clip(ell(mx,.078-rz*.55,rx*.7,rz*.55),ell(mx,.078,rx*.92,rz*.92)),'#d86b62',d=.006,th=0,wob=0,flags=0)
class Clerk(Young): style='clerk'
class Teacher(Young): style='teacher'
class Man(Young): style='man'
class Man2(Young): style='man2'
class Woman(Young): style='woman'
class Kid(Young): style='kid'

class Hush:
    """a closed hand with the index finger up: finger on the side of the thumb, three folded fingers beside it. side=1: index and thumb on the right of the hand as it points up. set(True): this hand, set(False): the plain mitten"""
    def __init__(s,p,arm,side=1,L=.088):
        s.h=arm['hand']; s.old=list(s.h.sheets); k=side; c=mix(p.skin,SKIN2,.40); n=s.n=s.h.node(); q=-k      # seen with the hand pointing up, left and right are swapped
        # the finger stands on the very edge of the hand and nothing sticks out beside it on that side (no knuckle, no thumb): a finger with bumps on both sides would be the middle one
        m=lambda P:blob([(q*x,z) for x,z in (P if q>0 else P[::-1])])
        p.S(n,m([(-.036,.006),(-.056,-.030),(-.060,-.062),(-.044,-.084),(-.010,-.090),(.030,-.090),(.047,-.066),(.046,-.030),(.036,.006)]),p.skin,d=0,bevel=1.3,round=.018)
        p.S(n,stroke([(q*.031,-.030),(q*.033,-.085),(q*.035,-.100-L)],[.032,.034,.029]),c,d=.004,bevel=1.4,round=.014)
        for i,(x,z,w) in enumerate(((.000,-.080,.030),(-.025,-.074,.029),(-.046,-.063,.025))): p.S(n,stroke([(q*x,z),(q*x,z+.034)],[w,w*.96]),mix(p.skin,SKIN2,.20+.22*i),d=.007+.003*(2-i),bevel=1.5,round=.014)
        p.S(n,stroke([(q*.022,-.022),(q*.004,-.040),(q*-.026,-.044)],[.030,.029,.026]),mix(p.skin,SKIN2,.10),d=.018,bevel=1.5,round=.014); s.set(False)
    def set(s,on): s.n.visible=on; s.h.sheets=[] if on else list(s.old); return s
MEMO='#ffdf8e'      # her slip is yellow, so that nobody takes it for his letter
def slip(p,hand,w=.13,h=.17,color=None,lines=True,d=.03,word=None,t=0.,flip=False):
    """a small piece of paper held in a hand. word: written on it (t=0: as she sees it before she can read; flip: the hand points up), else the grey lines of a form"""
    n=hand.node(z=-.10,d=d); q=p.S(n,rrect(-w/2,-h/2,w,h,.004),color or (MEMO if word else '#fbf6ea'),d=0,th=.006,bevel=.3)
    if word: R=1100; W,H=int((q.b[2]-q.b[0])*R),int((q.b[3]-q.b[1])*R); g=glyph.text((W,H),word,'gamja-flower-400',.516*w*R,t,seed=0,x=W/2,y=H/2,line=1.02); q.ink=mask_tex(g[::-1,::-1].copy() if flip else g); q.inkcolor=lin('#25243a')
    elif lines: inked(q,p.ppu,lambda line,dot:[line([(-w*.34,z),(w*(.34 if i%2 else .2),z)],.008,taper=False) for i,z in enumerate((h*.28,h*.08,-h*.12,-h*.3))],'#7a746c')
    return n
def bandage(p,arm,w=.115):
    """white cloth round a hand"""
    n=arm['hand'].node(d=.012); g=ell(0,-w*.46,w*.60,w*.66); q=p.S(n,g,'#fbfaf5',d=0,th=.02,bevel=1.3); inked(q,p.ppu,lambda line,dot:[line([(-w*.6,-w*(.1+.26*i)),(0,-w*(.18+.26*i)),(w*.6,-w*(.02+.26*i))],.006) for i in range(4)],'#c9c4b8'); p.S(n,union(poly([(w*.1,-w*.1),(w*.55,w*.22),(w*.35,w*.32)]),poly([(w*.1,-w*.1),(w*.05,w*.40),(w*.25,w*.38)])),'#fbfaf5',d=.012,th=.006); n.visible=True; return n
