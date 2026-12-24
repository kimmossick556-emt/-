"""scene 6, its two decisive moments: she turns round, sees the bandage and shouts (s6c); the bus is gone and she speaks to the empty place (s6f)"""
from s6 import *
from s1 import finger
from s2 import Ribbon,world
class Cry:
    """her shout. A letter bursts out of her mouth, strikes its lantern and goes on, growing, until it lands on the snow of the roof, big as a shop sign.
    lamps: (x,z) of the four lanterns, spots: (x,z,size,rot) on the roof"""
    H=.13; R=.54
    def __init__(s,S,text,times,mouth,lamps,spots,d0=1.86,d1=1.05,ds=1.15,ppu=300,font='jua-400'):
        s.T,s.m,s.lamps,s.sp,s.d0,s.d1,s.ds=times,mouth,lamps,spots,d0,d1,ds; s.L=[]
        for i,ch in enumerate(text):
            sz=spots[i][2]; g=affinity.scale(letter(ch,font),sz,sz,origin=(0,0)); n=S.node(); n.sheet(solid(g.buffer(sz*.055,quad_segs=8),sz*.036),'#fff1dc',d=0,ppu=ppu,wob=0,th=.03,round=.02,emi='#fff1dc',glow=.14,glowlo=1.,flags=0); n.sheet(g,PERSIMMON,d=.045,ppu=ppu,wob=0,th=.045,round=.03,bevel=1.3,emi=PERSIMMON,glow=.16,glowlo=1.,flags=0); n.visible=False; s.L.append(n)
    def hit(s,i): return s.T[i]+s.H
    def set(s,t):
        for i,n in enumerate(s.L):
            u=t-s.T[i]; n.visible=u>=0
            if u<0: continue
            x,z,sz,rot=s.sp[i]; lx,lz=s.lamps[i]; k0,k1=.15/sz,.44/sz
            if u<s.H: a=out(u/s.H,1.3); n.x,n.z,n.d=s.m[0]+(lx-s.m[0])*a,s.m[1]+(lz-s.m[1])*a+.06*math.sin(math.pi*a),s.d0+(s.d1-s.d0)*a; k=k0+(k1-k0)*a; n.rot=-35*(1-a)
            else:      # the first letter waits a little for the camera, which is still on its way back: no letter ever leaves the picture
                b=clamp((u-s.H)/s.R)**(1. if i else 2.4); e=out(b,2.2); n.x,n.z,n.d=lx+(x-lx)*e,lz+(z-lz)*over(b,(2.6,2.6,2.2)[i-1] if i else 1.4),s.d1+(s.ds-s.d1)*e; k=k1+(1-k1)*over(b,2.2 if i else 1.4); n.rot=rot*e
            v=max(0.,u-s.H-s.R); hop=sum(math.exp(-(t-q)*6)*math.sin((t-q)*16) for q in s.T[i+1:] if t>=q)
            n.sx=n.sz=k*(1+.05*hop); n.z+=.05*hop+.014*math.sin(v*2.1+i)*min(1,v); n.rot+=1.5*math.sin(v*2.6+i*1.4)*min(1,v)+2.5*hop
@shot('s6c',exp=1.04,sat=1.16)
def s6c(c):
    """0-1.4 she comes from the left and stops two steps ahead of the other one, as he always did. 1.6 she looks back over her shoulder (his look of s5f) and sees what she knows from herself: a healthy hand in a bandage. A small smile, eyes shut, a deep breath; a cloud has taken the sun. 4.2 she shouts, and grows with every syllable. Every letter strikes its lantern and lands on the roof, the last one is the biggest: the note that has been missing since he left. Startled by her own voice she claps a hand to her mouth, then she beams"""
    S,R=lane6(c,ts=0.); st=Stop(S); st.hd=0.; T=c.syl('w5'); L=R['signs']['행복약국'].L; X1,NX=-1.30,-2.50; T0,T3=T[0],T[3]; END=T3+.33; BE=END+.76      # END: the shout is over, BE: she beams
    w=Wry(S,x=X1,d=1.38,ppu=560); w.scarfn.visible=True; fi=finger(w,w.armR); n=Nb(S,x=NX,d=1.22,ppu=560); bandage(n,n.armR); dots(w,n)
    lx=[-.675+.45*i for i in range(4)]; cry=Cry(S,'행복약국',T,(X1+.24,.90),[(x,1.74) for x in lx],[(-1.03,2.53,.62,-6),(-.42,2.57,.70,4),(.27,2.60,.80,-4),(1.13,2.65,1.04,5)])
    for g in L: g.glow0=1.9; g.power=1.15; g.halo=.38; g.aura=halo(g.hang,.62,d=-.02)
    br=snowbranch(S,1.98,3.10,3.4,s=.62); warm=S.light(Light(-.35,1.55,2.55,0.,'#ffb560',r=.25,range=3.4,facing=(-.8,-.5,-.75),wide=.1))
    pw=[Powder(S,lx[i],1.98,.80,cry.hit(i)+.02,seed=i) for i in range(4)]
    # each letter lands in the snow of the roof; the last one shakes the eaves: a curtain of snow trickles down
    LD=[cry.hit(i)+.46 for i in range(4)]; land=[Powder(S,cry.sp[i][0]+.16*k*cry.sp[i][2]*2,cry.sp[i][1]-.42*cry.sp[i][2],1.26,LD[i],n=6,w=.10,seed=20+5*i+k,up=.95,side=.7,floor=1.2,r=(.014,.036)) for i in range(4) for k in (-1,1)]; SL=T3+.52; eave=[Trickle(S,x_,2.12,.92,SL+dl,n=n_,w=.26,seed=60+i,floor=.3,dur=.42) for i,(x_,dl,n_) in enumerate(((1.18,.0,26),(.62,.09,20),(-.12,.20,16),(-.88,.31,14)))]
    fx=lambda t: -3.42+(X1+3.42)*(1-(1-clamp(t/1.40))**1.35); ST=steps(fx,.36,0,1.4); pr=Prints(S,ST,1.38)
    bt=Breath(S,[(1.62,X1+.20,.86,1.62,.9,1),(3.02,X1-.22,.86,1.62,.7,-1),(END+.06,X1+.26,.92,1.34,1.7,1),(BE+.06,X1+.26,.86,1.34,.9,1),(2.72,NX-.16,.84,1.45,.8,-1)])
    for t,x,k in ST: c.snd('step_snow',t,.7,clamp(x/3,-1,1),'her quick steps in the snow; the last one at 1.4')
    c.snd('cloth',1.70,.22,-.2,'she turns her head'); c.snd('cloth',2.46,.40,-.5,'the other one hides the bandaged hand'); c.snd('breath',3.38,.9,-.1,'she draws a deep breath')
    for i,t in enumerate(T): h=cry.hit(i); c.snd('pop',t,1.,-.2+.2*i,'orange letter'); c.snd('lamp_on',h,.7,-.2+.13*i); c.snd('fold',h+.05,.8,-.2+.13*i,'the lantern becomes readable'); c.snd('whoosh',h+.02,.22+.09*i,-.1+.15*i,'the letter climbs into the sky')
    c.snd('cloth',SL,.45,.2,'snow slides off the eaves'); [c.snd('step_snow',LD[i],.35+.2*i,-.2+.2*i,'the letter lands in the snow of the roof') for i in range(4)]; c.snd('puff',END+.12,.6,-.1,'she is out of breath')
    HIDE=(2.42,2.66); from scipy.interpolate import PchipInterpolator as PI
    K=[(0.,-.95,1.50,10.70,1.56),(1.15,-.98,1.48,10.40,1.55),(2.15,-1.88,1.18,6.95,1.06),(3.70,-1.86,1.18,6.62,1.06),(T0-.09,-1.84,1.18,6.50,1.07),(T0+.20,-1.42,1.28,7.55,1.40),(T0+.55,-.94,1.38,8.75,1.68),(T0+.98,-.82,1.41,9.05,1.74),(T[1]+.06,-.81,1.41,9.07,1.74),(T[1]+.55,-.66,1.42,9.40,1.78),(T[2]+.06,-.65,1.42,9.42,1.78),(T[2]+.55,-.48,1.43,9.75,1.81),(T3+.06,-.47,1.43,9.77,1.81),(T3+.62,-.35,1.44,10.30,1.85),(8.8,-.36,1.44,10.10,1.84)]; CAM=PI([k[0] for k in K],[k[1:] for k in K])
    def up(t):
        p=twos(t); x=fx(p); w.root.x=x; stand(w); stand(n)
        if p<1.4: walk(w,p,x-fx(0),step=.36)
        on=T0-.02<=p<END+.06; pu=sum(math.exp(-(p-a)*(6 if a<T3 else 3.2)) for a in T if p>=a); big=ramp(p,T3-.05,T3+.08)*(1-ramp(p,END,END+.25))
        back=ramp(p,1.62,1.86)*(1-ramp(p,3.12,3.38)); inh=ramp(p,3.34,3.86)*(1-ramp(p,T0-.24,T0-.06)); an=ramp(p,T0-.26,T0-.10)*(1-ramp(p,T0-.04,T0+.06)); k=over(ramp(p,T0-.08,T0+.20,lambda x:x),1.6) if p>T0-.08 else 0; hv=ramp(p,END+.05,END+.25); pant=math.sin((p-END)*9.5)*hv*(1-.35*ramp(p,END+.6,8.8))
        # she grows with every syllable: 행 careful, 복 chin up, 약 on tiptoe, 국 the whole body. Then her own voice startles her: the free hand flies to her mouth, and she beams
        lv=kf(p,(T0-.08,0.),(T0+.10,.30),(T[1]-.14,.20),(T[1]+.10,.58),(T[2]-.14,.46),(T[2]+.10,.86),(T3-.26,.66),(T3-.10,.52),(T3+.10,1.16),(T3+.22,1.05),(END,1.05),(END+.22,.42),(BE,.42),(BE+.18,.62)); gasp=ramp(p,END+.24,END+.38)*(1-ramp(p,BE,BE+.16)); tip=.095*clamp((lv-.50)/.60)*(p>T[2]-.2)*(p<END+.4)
        stretch(w.armR,1+(.48+.50*lv)*clamp(k)); w.behind(); fi.visible=k>.2 and p<BE+.18; gig=(1 if int(round(p*12))%2 else -1)*ramp(p,BE+.02,BE+.12)      # behind the hand she laughs
        if k>0: w.armR['up'].d=-.012; u_,l_=16+(90+44*lv)*k+3*pu,-70+(52+15*lv)*k; dn_=ramp(p,BE+.02,BE+.34); w.bend(w.armR,u_+(38-u_)*dn_,l_+(-104-l_)*dn_)
        w.hip.sz=1+.045*inh-.055*an+(.012+.080*lv)*clamp(k)+.018*pu-.040*math.sin(math.pi*clamp((p-END)/.24))+.012*gasp+.010*pant*(p>BE); w.hip.rot+=2.2*back-1.8*inh-3.0*an+(-2.2+7.4*lv)*clamp(k)+1.0*pu-3.0*gasp; w.root.z=tip+(.050*abs(math.sin(math.pi*clamp((p-T3)/.22))) if p>=T3 else 0.)+.030*math.sin(math.pi*clamp((p-END-.24)/.20))
        for l in w.legs: l.z=l._z-tip      # on tiptoe the feet stay on the ground
        nod=math.sin(math.pi*clamp((p-2.88)/.26)); w.neck.rot=3.5*back+2.*inh-3*an+(-1.+9.5*lv)*clamp(k)-1.5*pu-5.0*gasp+1.5*pant*(p>BE); w.neck.z=.80+.012*inh-.016*nod-.012*an-.018*gasp+.010*lv*clamp(k)+.007*gig; tail(w,p,1+.9*pu)
        if k>0 or p>END: stretch(w.armL,1+.22*clamp(lv)*(p<END+.2)); hand(w,w.armL,*kf(p,(T0-.06,(-.262,.400,-6,-.012,1.)),(T0+.12,(-.285,.395,-10,-.012,1.)),(T[1]-.10,(-.285,.395,-10,-.012,1.)),(T[1]+.10,(-.345,.410,-24,-.012,1.)),(T[2]-.10,(-.340,.405,-22,-.012,1.)),(T[2]+.10,(-.455,.470,-48,-.012,1.)),(T3-.14,(-.400,.430,-34,-.012,1.)),(T3+.10,(-.640,.665,-86,-.012,1.05)),(END,(-.630,.650,-82,-.012,1.05)),(END+.16,(-.420,.560,-30,.10,1.05)),(END+.32,(-.008,.798,157,.150,1.16)))); w.armL['up'].z=w.armR['up'].z=.74+.012*gig
        ey='shut' if 3.30<=p<3.92 else 'smile' if T3-.02<=p<END+.04 or p>=BE+.02 else 'warm' if 2.62<=p<3.30 else 'wide' if p>=T[2]-.02 else 'open'
        mo=mouth('w5',p-c.at('w5'),rest='e') if on else ('smile' if p>=BE+.02 else 'smile' if 2.72<=p<3.40 else 'i' if 3.40<=p<3.92 else 'o' if END<=p else 'shut'); w.jaw=.62
        act(w,p,turn=kf(p,(1.58,.42),(1.86,-.70),(3.10,-.70),(3.38,.10),(3.90,.10),(T0,.55),(END+.24,.55),(END+.40,.22),(BE,.22),(BE+.2,-.10)),look=kf(p,(1.56,(.8,.2)),(1.74,(-1,.05)),(2.02,(-1,.05)),(2.14,(-1,-1.)),(2.56,(-1,-1.)),(2.68,(-1,.1)),(3.12,(-1,.1)),(3.3,(.5,.1)),(T0-.1,(.9,1.)),(END+.40,(.9,1.)),(END+.50,(-1.,.1))),mouth_=mo,eyes=ey,brow=kf(p,(1.6,0.),(2.1,.2),(2.6,.7),(3.2,.4),(3.9,.3),(T0,.75),(T[2],1.),(END,1.),(END+.3,1.3),(BE,1.2),(BE+.2,.6)),seed=2,blink=p<1.5)
        if mo!='laugh': loud(w,1.12+.80*lv+.20*min(1,pu)*lv)
        if k<=0 and inh<=0 and an<=0: breathe(w,p)
        # the other grandmother: unseen, as she believes, she plucks at her bandage; then two eyes look at her
        hide=1-ramp(p,.98,1.26)*(1-ramp(p,*HIDE)); fr=hide<.5; n.armR['up'].d=.10 if fr else -.03; n.armL['up'].d=.08 if fr else -.03; tug=(math.sin(math.pi*clamp((p-1.42)/.2))+.8*math.sin(math.pi*clamp((p-1.76)/.2)))*fr
        if hide<1: n.reach(n.armR,.085+.24*hide,.605-.12*hide+.007*tug,h=8-9*tug); n.reach(n.armL,-.115-.21*hide+.012*tug,.545-.06*hide+.012*tug,h=22*(1-hide)-10*tug,elbow=-1)
        else: n.bend(n.armR,16,-70); n.bend(n.armL,-16,70)
        hs=[cry.hit(i) for i in range(4)]; j=sum(1 for a in hs if p>=a+.02); u=p-T0; jump=max(0,math.sin(math.pi*clamp(u/.24)))*.11 if u>0 else 0; n.root.z=jump+(.05*math.sin(math.pi*clamp((p-T3)/.2)) if p>T3 else 0); dx=clamp((x-NX)/1.2,-1,1)
        n.hip.rot=(4.5*math.exp(-u*3.2)*math.cos(u*6) if u>0 else 0)+1.6*ramp(p,HIDE[0],HIDE[1])*(1-ramp(p,T0-.05,T0+.1)); n.hip.sz=1-.022*ramp(p,HIDE[0],HIDE[1]+.1)*(1-ramp(p,T0-.05,T0+.05)); n.neck.rot=(3*math.exp(-u*4) if u>0 else 0)+(-1.5*j if j else 0)+(3.*ramp(p,1.36,1.52)*(1-ramp(p,1.94,2.06))+3.5*ramp(p,2.52,2.8))*(u<0)
        lk=kf(p,(T3+.57,(.65+.08*j,.9)),(T3+.65,(1.,.1))) if j or u>0 else kf(p,(0,(dx,.1)),(.92,(dx,.1)),(1.02,(-.5,1.)),(1.30,(-.5,1.)),(1.42,(.35,-1.)),(1.94,(.35,-1.)),(2.04,(1,.15)),(2.44,(1,.15)),(2.58,(-.2,-1.)),(3.30,(-.2,-1.)),(3.42,(.9,-.2)),(4.2,(.9,.0)))
        act(n,p,eyes='warm' if p>=T3+.80 else 'wide' if u>0 or 2.10<=p<2.46 else 'sad' if 1.36<=p<2.0 or 2.5<=p<3.36 else 'open',turn=(.35+.08*j-.05*ramp(p,T3+.57,T3+.65)) if u>0 else kf(p,(0,.30*dx),(.92,.30*dx),(1.05,-.15),(1.36,.05),(1.94,.05),(2.06,.42),(2.46,.42),(2.62,-.10),(3.3,-.10),(3.45,.35)),look=lk,mouth_='shut' if u<0 and not 2.10<=p<2.46 else ('u' if u<0 else ('o' if p<T3+.80 else 'smile')),brow=.8 if u>0 else kf(p,(0,.15),(1.0,.5),(1.4,.9),(2.05,.9),(2.5,1.),(4.1,.8)),seed=5,blink=not(-.3<u<.6) and not 1.9<p<2.7 and p<T3-.3); breathe(n,p) if hide>=1 and p<HIDE[0] else None
        for i,g in enumerate(L):
            v=p-hs[i]; g.set(0 if v<0 else (.7 if v<.05 else 1.35-.35*clamp((v-.05)/.3)),0 if v<.04 else clamp((v-.04)/.36)); g.hang.rot=9*spring(v,8,2.0)+(2.2*spring(p-T3,7,1.6) if p>T3 else 0); hsets(g.aura,0 if v<0 else .60*(1.5-.5*clamp(v/.35)+.03*math.sin(p*3+i))); q=g.snow; y=v-.02; q.visible=y<.20; q.z=g.h/2+.062+(1.5*y-7*y*y if y>0 else 0); q.rot=60*y if y>0 else 0; q.d=.075+(.05 if y>0 else 0)
        for q in pw+land+eave: q.set(p)
        hd=clamp((p-T3-.42)/.46)      # the name of the stop is the same word: it becomes readable with the last lantern
        if hd!=st.hd: st.hd=hd; st.header(hd)
        cry.set(p); pr.set(p); bt.set(p)
        dim=ramp(t,1.30,2.40)*(1-.62*ramp(t,T3+.02,T3+.80)); S.sun.power=1.45*(1-.62*dim); S.ambk=.50-.10*dim; S.skysheet.gain=1.55*(1-.20*dim); warm.power=sum(.34*ramp(p,a,a+.10)*(1+.5*math.exp(-max(0,p-a)*5)) for a in hs)
        X,Z,D,tz=(float(q) for q in CAM(t)); look(S,X,Z,D,X,tz,.9,fov=33.5,ap=.040,focus=D-1.35); br.visible=t<1.9; c.grade=dict(exp=1.04-.05*dim+.01*ramp(t,T3+.1,T3+.9))
    return up
class Hanky(Ribbon):
    """the unwound bandage in a waving hand: every bit of the cloth is where the hand was a moment ago, a little further down the wind"""
    LEN=1.02; LAG=.30
    def fly(s,t,at,d,wind=.62):
        """at(t) -> (x,z) of the hand"""
        u=np.linspace(0,1,22); P=np.array([(at(t-s.LAG*a)[0]+wind*a,at(t-s.LAG*a)[1]-.10*a*a+(.02+.085*a)*a**.5*math.sin(9*a-13*t)*(a>0),d+.054*smooth(a/.14)+.05*a*math.sin(6*a-8*t+1)) for a in u]); q=P-P[0]; l=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); P=P[0]+q*min(1.,s.LEN/max(l,1e-6)); f=[.75*a*math.sin(7*a-9*t) for a in u]; return s.set(P,[(0,math.cos(v),math.sin(v)) for v in f])
@shot('s6f',exp=1.05,sat=1.14)
def s6f(c):
    """bus 3 pulls away like a curtain. In its last window the other grandmother, she laughs, and the hand she used to hide waves the bandage like a handkerchief. Behind the bus: the one who shouted. She waves; the hand sinks and comes to rest on his scarf. Nobody is left, it snows without a sound. Two steps ahead of her is the place where he always stood: nobody, only snow falling through it. She turns to it and says it aloud. Then she looks up: the first lantern sways, without any wind"""
    S,R=lane6(c,ts=1.,salon=-6.6); st=Stop(S,x=-3.02,t=1.); L=R['signs']['행복약국'].L; nopots(R); V=c.at('n15'); T=c.syl('n15'); E=T[-1]+.30; UP=E+.22; SW=UP+.36; WX=-1.18; PASS=1.32
    for g in L: g.snow.visible=False; g.glow0=1.7; g.power=.9; g.halo=.3; g.set(1,1); g.aura=halo(g.hang,.62,d=-.02)
    X=lambda t: -1.92-.42*t-.30*t*max(t,0)
    b=Bus(S,x=X(0),ppu=520); w=Wry(S,x=WX,d=1.62,ppu=700); w.scarfn.visible=True; n=Nb(S,x=X(0)+1.17,d=2.35,ppu=620); dots(w,n); rb=Hanky(S,n=40,w=.092,ppu=300); rb2=Hanky(S,n=40,w=.108,ppu=300,color='#7f8fbd',edge=False)      # rb2: a blue-grey rim behind the white cloth, so that it stands out from the white bus
    sn=Snow(S,52,(-3.4,1.9,0,3.0,.7,1.55),r=(.010,.021),speed=.26,seed=9); key=face_light(S,-.55,1.35,3.0,.0,r=.5,range=3.)
    bt=Breath(S,[(T[0]+.10,WX+.24,.93,1.86,.75,1),(T[2]+.25,WX+.24,.93,1.86,.9,1),(T[7]+.10,WX+.24,.93,1.86,.8,1),(UP+.55,WX+.22,.97,1.86,.8,1)])
    c.snd('bus_go',-.10,1.,-.25,'bus 3 pulls away to the left, gone after two seconds'); c.snd('flutter',.0,.22,-.2,'the bandage flutters'); c.snd('cloth',2.48,.35,-.1,'her hand sinks on the scarf'); c.snd('breath',V-.30,.55,-.05,'she draws breath to speak'); c.snd('cloth',SW,.40,.05,'the first lantern sways')
    for q in list(sn.P):       # no flake in front of the first lantern while she looks at it: the next shot is about its letter
        for a in np.arange(SW-.6,c.dur+.01,.1):
            sn.set(a); k=(6.1-.62)/(6.1-q[0].d)
            if abs((q[0].x+.66)*k-.66+.675)<.23 and abs((q[0].z-1.4)*k+1.4-1.72)<.29: q[0].flags=0; sn.P.remove(q); sn.n.sheets.remove(q[0]); break
    WAVE=lambda p: (-.485+.060*math.sin(p*10.5),1.07+.02*math.cos(p*10.5),172+24*math.sin(p*10.5+.5),.10,1.); HOLD=(.030,.690,64,.120,1.); q=w.armL['L1']+w.armL['L2']; DOWN=(w.armL['x']-.985*q*math.sin(math.radians(42)),w.armL['z']-.985*q*math.cos(math.radians(42)),-36,.10,1.)
    HX=lambda p: X(p)+1.17+.50+.085*math.sin(p*11.5); HZ=lambda p: .28+1.05+.05*math.sin(p*5.7+1)+.03*math.cos(p*11.5)
    def up(t):
        p=twos(t); x=X(t); b.n.x=x; b.set(X(0)-x,nod=-.8*(1-ramp(t,.5,1.3)),lift=.005*math.sin(t*38)); hsets(b.glow,.4); b.n.visible=n.root.visible=rb.visible=rb2.visible=x>-6.2
        # in the last window: she laughs and waves with the hand that is not hurt at all
        if x>-6.2:
            xp=X(p); n.root.x=x+1.17; n.root.z=.28+b.b.z+.012*abs(math.sin(p*11)); stand(n); a=n.armR; stretch(a,1.20); hand(n,a,HX(p)-xp-1.17,HZ(p)-.28,160-20*math.sin(p*11.5+.5),.225,1.05,elbow=1); hand(n,n.armL,-.20,.665,10,.05); n.jaw=.75+.25*math.sin(p*11); n.hip.rot=2.5; n.neck.rot=3+2*math.sin(p*5.7); act(n,p,turn=.30,look=(.7,.1),eyes='smile',mouth_='laugh',brow=.6,seed=5,blink=False); PX_,PZ_,_=world(a['hand'],0,-.055); ox,oz=PX_-HX(p)-x+xp,PZ_-HZ(p); at_=lambda q:(HX(q)+x-xp+ox,HZ(q)+oz); rb.fly(p,at_,2.566); rb2.fly(p,at_,2.560)      # the cloth starts in the middle of her palm, behind the hand that holds it
        # behind it the one who shouted
        w.root.visible=t>PASS; h=1-ramp(p,2.30,2.54); say=ramp(p,V-.34,V-.08); lift=ramp(p,UP,UP+.26); wd=spring(p-1.15,5,1.8); sm=ramp(p,T[2]-.1,T[2]+.25); w.behind(); stretch(w.armL,1+.16*h); hand(w,w.armL,*kf(p,(2.30,WAVE(p)),(2.56,DOWN),(2.86,HOLD)),elbow=1 if p<2.56 else -1)
        inh=ramp(p,V-.32,V-.10)*(1-ramp(p,V,V+.5)); ask=ramp(p,T[6]-.05,T[-1]); w.hip.sz=1+.012*inh+.004*math.sin(p*2.3); w.hip.rot=-1.6*(1-say)*ramp(p,0,.1)+1.8*say; w.neck.rot=2.5*(1-say)+(-3.5+4.5*ask)*say*(1-lift)+1.5*lift; w.neck.z=.80+.006*inh; tail(w,p,1.2+3.*max(0,wd))
        ey='smile' if p<2.34 else 'open' if p<V-.30 else 'smile' if E-.04<=p<UP-.02 else 'warm'
        act(w,p,turn=kf(p,(2.52,-.46),(V-.40,-.34),(V-.08,.56),(UP,.56),(UP+.26,.36)),look=kf(p,(2.36,(-1,.35)),(V-.52,(-.8,-.1)),(V-.40,(-.5,-.4)),(V-.26,(1,-.2)),(V-.06,(1,.50)),(UP,(1,.50)),(UP+.20,(.70,1.))),mouth_=mouth('n15',p-V,rest='smile') if p>=V-.02 and p<E else ('smile' if p<2.5 or p>=E else 'shut'),eyes=ey,brow=kf(p,(2.2,.4),(2.6,.1),(V-.1,.7),(E,.55),(UP+.26,.95)),seed=2,blink=not(V-.6<p<V+.9) and not p>UP-.4)
        for i,g in enumerate(L): g.hang.rot=(1.6-.2*i)*spring(p-.95-.07*i,5.2,1.5)+(6.5*spring(p-SW,5.2,1.25) if i==0 else 0); hsets(g.aura,.5+(.35*ramp(p,SW,SW+.35) if i==0 else 0))
        k=ramp(t,2.30,3.50,smoother); dim=ramp(t,1.0,2.3); S.sun.power=1.45*(1-.38*dim); S.ambk=.50-.05*dim; S.skysheet.gain=1.55*(1-.10*dim); key.power=.80*k; sn.set(t); bt.set(p)
        z=ramp(t,.55,3.35,smoother); u=ramp(t,UP+.05,UP+1.05,smoother); s=.010*max(0,t-3.35); look(S,-.94+.28*z,1.34+.10*u,8.30-(1.75+s*8)*z+.55*u,-.94+.28*z,1.12-.05*z+.17*u,1.2,fov=30,ap=.028,focus=6.7-1.75*z+.55*u); c.grade=dict(exp=1.04+.05*k,warm=.09*k)
    return up
