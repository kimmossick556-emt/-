"""figure.py - people carved from wood: a jointed puppet in real human size. Trunk and limbs are carved pieces, the joints are found by the hands and feet (inverse kinematics).
    f=Figure(); f.trunk(...); f.arm('L',(x,y,z)) puts the left hand there (space of the chest), f.leg('L',(x,y,z)) puts the left foot there (space of the root)
A figure looks toward -Y, its left hand is on +X, the ground is z=0 of the root."""
from kit import *
SKIN='#b98a63'      # bare lindenwood, slightly oiled
def span(o,p,q,pole):
    """lays a limb from p to q (its own -Z runs along it), its front (-Y) turned to the side of `pole`"""
    p,q=Vector(p),Vector(q); z=(p-q).normalized(); y=-Vector(pole); y=(y-z*y.dot(z)); y=y.normalized() if y.length>1e-6 else Vector((0,1,0)); x=y.cross(z); m=Matrix((x,y,z)).transposed(); o.location=p; o.rotation_mode='QUATERNION'; o.rotation_quaternion=m.to_quaternion(); return o
def two(p,q,a,b,pole):
    """where the elbow (knee) lies between p and q for limb lengths a and b, bent toward pole. returns elbow and the reachable end"""
    p,q,pole=Vector(p),Vector(q),Vector(pole); d=q-p; L=max(1e-4,min(d.length,(a+b)*.9995)); u=d.normalized(); q=p+u*L; x=(a*a-b*b+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); v=pole-u*pole.dot(u); v=v.normalized() if v.length>1e-6 else Vector((0,0,1)); return p+u*x+v*h,q
class Figure:
    H=1.66
    def __init__(s,name='f',parent=None,loc=(0,0,0),rot=(0,0,0),k=1.,legs=(.38,.37),arms=(.265,.245),hip=.80,wide=1.,hips=.085):
        """k: size of the whole figure; legs: thigh, shin; arms: upper, fore; hip: height of the hip joints when standing"""
        s.name=name; s.root=joint(parent,loc,rot,name); s.root.scale=(k,)*3; s.L,s.A=legs,arms; s.hipz=hip; s.w=wide; s.hx=hips
        s.hips=joint(s.root,(0,0,hip),name=name+'hips'); s.chest=joint(s.hips,(0,0,.06),name=name+'chest'); s.neck=joint(s.chest,(0,0,.475),name=name+'neck'); s.head=joint(s.neck,(0,0,.055),name=name+'head'); s.sh={c:Vector((g*.185*wide,0,.42)) for c,g in (('L',1),('R',-1))}
        s.p={}
        for c in 'LR':
            for n in ('up','fore','hand'): s.p[n+c]=joint(s.chest,name=name+n+c)
            for n in ('thigh','shin','foot'): s.p[n+c]=joint(s.root,name=name+n+c)
    def trunk(s,at=(0,0,0),hips=(0,0,0),chest=(0,0,0),neck=(0,0,0),head=(0,0,0)):
        """at: where the hips are, away from their place when standing; the rest are turns in degrees (forward/back, sideways, round)"""
        s.hips.location=(at[0],at[1],s.hipz+at[2]); turn(s.hips,*hips); turn(s.chest,*chest); turn(s.neck,*neck); turn(s.head,*head); return s
    def arm(s,c,to,pole=None,hand=None):
        """hand to a point in the space of the chest. hand: direction of the fingers there"""
        g=1 if c=='L' else -1; S=s.sh[c]; pole=pole or (g*.55,.45,-.7); e,q=two(S,to,*s.A,pole); span(s.p['up'+c],S,e,(0,-1,0) if abs((S-e).normalized().y)<.9 else (0,0,1)); span(s.p['fore'+c],e,q,Vector(pole)*-1); d=Vector(hand) if hand else (q-e).normalized(); span(s.p['hand'+c],q,q+d,(0,0,1) if abs(d.normalized().z)<.9 else (0,-1,0)); return q
    def leg(s,c,to,pole=(0,-1,.1),toe=0.):
        """foot (ankle) to a point in the space of the root; toe: turned outward in degrees"""
        g=1 if c=='L' else -1; h=s.hips.matrix_basis@Vector((g*s.hx,0,0)); e,q=two(h,to,*s.L,pole); span(s.p['thigh'+c],h,e,pole); span(s.p['shin'+c],e,q,pole); f=s.p['foot'+c]; f.location=q; f.rotation_mode='XYZ'; f.rotation_euler=(0,0,math.radians(g*toe)); return q
    def put(s,where,node,material,cell=.0095,cut=.060,k=.96,**kw):
        """a carved piece on a joint: 'hips' 'chest' 'neck' 'head' or a limb 'upL' 'foreL' 'handL' 'thighL' 'shinL' 'footL' (without L/R: both sides)"""
        if where in('up','fore','hand','thigh','shin','foot'): return [solid(f'{s.name}{where}{c}',node if c=='L' else sdf.MirrorX(node),material,cell,cut,k,s.p[where+c],**kw) for c in 'LR']
        return solid(f'{s.name}{where}',node,material,cell,cut,k,getattr(s,where) if hasattr(s,where) else s.p[where],**kw)
