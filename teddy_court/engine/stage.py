"""stage.py - what all shots of the trial share: the court with the white beam, the toy saucer, the empty block, the bear on his place.
    from stage import *
    N=Night(grow=1)            the court in her head (tower 2.4 m); Night(grow=0): the real little tent
    N.C                        the set of court.py (hide, show, slit, light ...)
    N.beam(at=(0,.015,.17),r=.205,hand=None,k=1.)   the judge's torch: a round beam of radius r at the point `at` (default the chest of the bear), from the hand of the judge (or any point), strength k
    N.bear                     the accused on his saucer, facing the tower"""
from shoot import *; from court import court,lathe; import court as _court; from toys import *
WHITE='#fff4e6'; FUR=dict(color='#bb8a5e',light='#ecdcc0')      # the bear: a slightly greyer brown than in the workshop
STAND=dict(legL=(82,0,0),legR=(82,0,0),armL=(0,-6,0),armR=(0,6,0),lidL=(-38,14,0),lidR=(-38,-14,0)); STANDZ=.085
SIT=dict(legL=(0,0,0),legR=(0,0,0),armL=(-22,-14,0),armR=(-22,14,0),foreL=(-62,30,0),foreR=(-62,-30,0),head=(8,0,-4),lidL=(-38,14,0),lidR=(-38,-14,0))
SAUCER=.0165      # height of the ground of the saucer: whatever stands on it stands this high
def saucer(parent=None,loc=(0,0,0)):
    """a small old enamel toy saucer, cream with a dark green rim, one chip"""
    j=joint(parent,loc,name='saucer'); cream=plastic('#e6dcc2',.28,.4,'saucer'); rim=plastic('#2f4a3e',.3,.3,'saucerrim')
    P=[(.0005,.0),(.0005,.072),(.004,.080),(.010,.100),(.0195,.138),(.0235,.1515),(.0255,.1535),(.0262,.1520),(.0240,.1490),(.0165,.1180),(.0145,.098),(.0140,.078),(.0135,.0005)]
    n=72; a=np.arange(n)*2*np.pi/n; V=[(r*math.cos(t),r*math.sin(t),z) for z,r in P for t in a]; F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(P)-1) for k in range(n)]; o=mesh('saucer',V,F,cream,j)
    t=np.linspace(0,2*np.pi,97)[:-1]; tube('rim',np.stack([.1522*np.cos(t),.1522*np.sin(t),np.full(96,.0252)],1),.0023,rim,j,seg=10,closed=True); tube('ring',np.stack([.0885*np.cos(t),.0885*np.sin(t),np.full(96,.0143)],1),.0007,rim,j,seg=6,closed=True); return j
def stool(parent=None,loc=(.285,-.015,0),rot=11):
    """the empty wooden block: the place of the lawyer. Nobody says so"""
    j=joint(parent,loc,(0,0,rot),'stool'); s=.052; solid('stool',sdf.rounded_box((s,s,.044),.006,(0,0,.044)),mat('wood','#a98a63',scale=3.,tone=.45),.0035,j); return j
class Night:
    def __init__(s,grow=1,bear_=True,fluff=1.,tower=True,place=True):
        """grow: height of the tower, 0 real .. 1 imagined; bear_: put the accused on his saucer"""
        s.C=C=court(fluff=fluff); s.g=grow; C.grow(grow); C.light(noir=1.); C.hide('torch',solid=True)
        if grow>.5: C.hide('roof','rack')      # nobody may see yet that this is a tent
        for k_,c in dict(spot=WHITE,spill='#f3f1ee',fill='#b9c6e8',foot='#c9cfe0',torch='#f6f3ee',torch2='#e9ecf4').items(): C.L[k_][0].data.color=lin(c)      # nothing in her court is warm
        s.saucer=saucer(); s.stool=stool() if place else None
        for m in(C.beam.data.materials[0],): m.node_tree.nodes['e'].inputs[0].default_value=(*lin('#fff2e0'),1)
        s.bear=None
        if bear_: s.bear=bear(rot=(0,0,180),**FUR); s.bear.pose(**STAND); s.bear.root.location=(0,0,STANDZ+SAUCER)
        s.beam()
    @property
    def hand(s):
        """where the judge holds the torch (outstretched, in front of the tower)"""
        return (.17,.47,.80+1.6*s.g+.46)
    def beam(s,at=(0,.015,.17),r=.205,hand=None,k=1.,air=1.,haze=1.):
        C=s.C; C._aimed=(tuple(hand or s.hand),tuple(at),r); C._t=None; C.air=(air,haze); C._spot(*C._aimed); C.w['noir']=k; C._update(); return s
    def front(s,hand=(.24,.92,1.62),rim=1.,side=1,back=True):
        """for cameras on the tower's side that look at the face of the accused (toward -Y, the closed slit of the tent behind him): the tower is taken away, the torch comes down a little so that it lights his face"""
        s.C.hide('tower','table','back','rack',solid=True); s.beam(hand=hand); s.rim(rim,side); return s
    def rim(s,k=1.,side=1):
        """a thin cold light from behind for whoever stands at the origin and is seen from the front (camera toward -Y)"""
        if not hasattr(s,'_rim'): s._rim=lamp('AREA',(side*.55,-.62,.62),(0,0,.22),1.,'#9fb6ff',.22)
        s._rim.data.energy=13.*k; s._rim.hide_render=k<=0; return s
