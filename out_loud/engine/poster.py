"""poster.py - the thumbnail: he shouts the title of the film, she would rather sink into the ground"""
from film import *; from street import *; from sets import *; from s1 import HB,WF,hand,finger,face,block,waist
from s5r import across
@shot('thumb',exp=1.12,sat=1.16,vig=.18)
def thumb(c):
    S=c.S; a=across(S,tree=False,poster=''); CD=6.2; a.H.x=.3; a.wall.z=-.10
    Ln=Lanterns(S,'행복약국',.26,2.085,d=.35,w=.30,h=.33,seed=3,cord=.40,gap=.13); Ln.set(1.05,0.)
    for i in range(4): S.light(Light(.26+(-.645+.43*i),1.85,1.2,.36,'#ffb867',r=.35,range=4.5))
    m=HB(S,x=-.735,d=2.10,ppu=1000); w=WF(S,x=.695,d=2.45,ppu=1000); finger(w,w.armL,L=.075)
    face_light(S,-.35,1.55,4.0,2.5,r=.5,range=3.8); face_light(S,.80,1.45,4.2,1.4,r=.5,range=2.4,color='#ffd9a8'); face_light(S,-1.9,1.9,3.1,1.0,r=.4,range=2.4,color='#ffb870')
    T=[('시',-.225,1.595,.315,-9),('끄',.085,1.655,.325,5),('러',.395,1.640,.325,-5),('운',.725,1.668,.330,8),('당',-.160,1.215,.410,-7),('신',.230,1.240,.400,7)]
    for i,(ch,x,z,s,r) in enumerate(T): n=block(S,ch,s,ppu=1000,glow=.30); n.x,n.z,n.d,n.rot=x,z,2.62+.02*i,r
    E_=int(__import__('os').environ.get('ELB','0'))
    def up(t):
        hand(m,m.armR,*[(.285,1.225,218),(.315,1.275,232)][E_],.12,1.14,elbow=-1); m.bend(m.armL,-14,10); waist(m,5,.55); m.neck.rot=4; act(m,1.,turn=.42,eyes='shut',mouth_='a',seed=1); m.hat.rot=-6
        w.root.z=.13; w.neck.z=.77; w.neck.rot=-6; w.hip.rot=-3; hand(w,w.armL,-.045,.700,177,.125,1.12); w.bend(w.armR,16,40); w.armR['up'].d=-.03
        face(w,1.,lid=.95,look=(-1.7,.7),turn=-.34,brow=-1.1,mouth_='u',puff=.25,seed=5,blink=False)
        look(S,.0,1.41,CD,.0,1.395,2.1,fov=30.5,ap=.012,focus=3.9)
    return up
