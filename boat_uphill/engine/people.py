"""people.py - the twelve in the screening room, carved from wood and painted. (first version: plain bodies, the interface is final)
    p=Person('client',parent,loc,rot); p.act(t,...)        a person looks toward -Y; loc = the place of the chair on the floor (middle of the seat)"""
from figure import *
KINDS=['client','perm','beanie','elder','director','friend','rider','guard','mop','granny','student','office']
SEAT=.45      # height of the folding chairs
class Person:
    def __init__(s,kind,parent=None,loc=(0,0,0),rot=(0,0,0),sitting=True):
        s.kind,s.sitting=kind,sitting; k={'director':.92,'friend':1.08,'granny':.90,'student':.94,'perm':.95}.get(kind,1.); s.k=k; s.f=Figure(kind,parent,loc,rot,k=k); s.build(); s.eyes=joint(s.f.head,(0,-.10,.115),name=kind+'eyes'); s.act(0.)
    def build(s):
        S=sdf; c=wood(paint=tuple(rng(s.kind).uniform(.05,.4,3)),key=s.kind); sk=wood(SKIN,tone=.2,key='sk'); f=s.f; f.put('chest',S.blend(S.ellipsoid((.200,.142,.235),(0,.004,.27)),S.ellipsoid((.175,.140,.17),(0,.0,.10)),S.capsule((-.150,.004,.425),(.150,.004,.425),.070),k=.09),c); f.put('hips',S.ellipsoid((.175,.145,.13),(0,.01,0)),c); f.put('neck',S.capsule((0,0,-.03),(0,0,.06),.048),sk); f.put('head',S.ellipsoid((.088,.102,.118),(0,-.012,.105)),sk,.007,.028)
        f.put('up',S.round_cone((0,0,0),(0,0,-.262),.070,.058),c); f.put('fore',S.round_cone((0,0,0),(0,0,-.235),.057,.042),c); f.put('hand',S.rounded_box((.040,.022,.05),.018,(0,0,-.045)),sk,.006,.022); f.put('thigh',S.round_cone((0,0,0),(0,0,-.37),.090,.070),c); f.put('shin',S.round_cone((0,0,0),(0,0,-.34),.066,.050),c); f.put('foot',S.ellipsoid((.047,.125,.045),(0,-.055,-.02)),c)
    def act(s,t=0.,sway=0.,look=(0.,0.),tilt=0.,nod=0.,lean=(0.,0.),cup=0.,**k):
        """sway -1..1: goes along with the oar, forward and back; look: head (round: + = to its own left, up: +) in degrees; tilt: head to the side; nod 0..1; lean: trunk (forward, to its left) in degrees; cup 0: hands rest on the knees, 1: right hand at the mouth"""
        f=s.f; h=(SEAT+.09)/s.k-f.hipz; f.trunk((0,.05,h),hips=(4+lean[0]*.4+5*sway,lean[1]*.4,0),chest=(4+lean[0]*.6+8*sway,lean[1]*.6,0),neck=(2,tilt*.4,look[0]*.35),head=(-4-look[1]+12*nod-6*sway,tilt*.6,look[0]*.65)); bpy.context.view_layer.update()
        for c,g in (('L',1),('R',-1)): f.leg(c,(g*.12,-.44,.075),pole=(g*.1,-.3,1),toe=8)
        I=f.chest.matrix_world.inverted()@f.root.matrix_world
        for c,g in (('L',1),('R',-1)): q=I@Vector((g*.12,-.30,h+f.hipz+.12)); f.arm(c,q if c=='L' or not cup else q.lerp(Vector((-.02,-.17,.53)),cup),pole=(g*.7,.3,-.7))
        return s
