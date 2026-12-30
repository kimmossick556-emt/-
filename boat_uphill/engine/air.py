"""air.py - mist, light shafts and the sea of clouds: hands the scene to air.cpp (own renderer) and lays the air over a picture."""
import os,ctypes,numpy as np,math
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.path.dirname(HERE)+'/build'; os.makedirs(BUILD,exist_ok=True)
F=[('eye',3),('fwd',3),('right',3),('up',3),('tx',1),('ty',1),('sun',3),('sunc',3),('zen',3),('hor',3),('gnd',3),('t',1),('kind',1),('z0',1),('soft',1),('dens',1),('far_',1),('big',1),('bigs',1),('mid',1),('mids',1),('fine',1),('fines',1),('drift',3),('g',1),('back',1),('mult',1),
   ('wake',1),('wx',1),('wy',1),('wdir',1),('wlen',1),('wwid',1),('oar',4),('haze',1),('hz',1),('steps',1),('lsteps',1),('boat',6),('shift',2),('grain',1),('near',1),('vee',1),('veet',1),('veel',1),('veew',1),('calm',1),('calm2',1)]
class A_(ctypes.Structure): _fields_=[(n,ctypes.c_float*k if k>1 else ctypes.c_float) for n,k in F]
class S_(ctypes.Structure): _fields_=[('d',ctypes.POINTER(ctypes.c_float)),('n',ctypes.c_int),('o',ctypes.c_float*3),('r',ctypes.c_float*3),('u',ctypes.c_float*3),('f',ctypes.c_float*3),('half',ctypes.c_float),('bias',ctypes.c_float)]
_L=None
def lib():
    global _L
    if _L is None:
        so,src=BUILD+'/libair.so',HERE+'/air.cpp'
        if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src): os.system(f'g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC {src} -o {so}.{os.getpid()} && mv {so}.{os.getpid()} {so}')
        _L=ctypes.CDLL(so); _L.air_init()
    return _L
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def sun_dir(az,el): a,e=math.radians(az),math.radians(el); return (math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e))
def camera(eye,to,fov,W,H,roll=0.):
    f=unit(np.subtract(to,eye)); up0=np.array([0,0,1.]) if abs(f[2])<.999 else np.array([0,1.,0]); r=unit(np.cross(f,up0)); u=np.cross(r,f)
    if roll: a=math.radians(roll); r,u=r*math.cos(a)+u*math.sin(a),u*math.cos(a)-r*math.sin(a)
    tx=math.tan(math.radians(fov)/2); return dict(eye=tuple(eye),fwd=tuple(f),right=tuple(r),up=tuple(u),tx=tx,ty=tx*H/W)
MIST=dict(kind=0,t=0,z0=1.,soft=2.,dens=.02,far_=400.,big=1.,bigs=60.,mid=.8,mids=14.,fine=0.,fines=2.,drift=(.3,.05,0),g=.72,back=.25,mult=.5,wake=0,wx=0,wy=0,wdir=0,wlen=8.,wwid=.8,oar=(0,0,0,0),haze=0.,hz=30.,steps=72,lsteps=0,boat=(0,0,0,1,1,0),shift=(0,0),grain=0.,near=0.,vee=0.,veet=.75,veel=26.,veew=.9,calm=0.,calm2=0.)
CLOUD={**MIST,**dict(kind=1,z0=0.,soft=.55,dens=1.6,far_=5000.,big=9.,bigs=520.,mid=1.5,mids=17.,fine=.9,fines=2.6,g=.62,back=.35,mult=.62,steps=220,lsteps=6,calm=9.,calm2=220.)}
def march(W,H,cam,p,depth=None,shadow=None):
    """-> light of the air (H,W,3), what it lets through (H,W), mean depth of the air"""
    a=A_(); d={**p,**cam}
    for n,k in F:
        v=d[n]; setattr(a,n,(ctypes.c_float*k)(*v) if k>1 else float(v))
    f=lambda x:x.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); L=np.zeros((H,W,3),np.float32); T=np.zeros((H,W),np.float32); Z=np.zeros((H,W),np.float32); D=None if depth is None else np.ascontiguousarray(depth,np.float32); s=None
    if shadow is not None: m=np.ascontiguousarray(shadow['d'],np.float32); s=S_(f(m),m.shape[0],*[(ctypes.c_float*3)(*shadow[k]) for k in 'oruf'],shadow['half'],shadow.get('bias',.05))
    lib().air(ctypes.byref(a),ctypes.byref(s) if s else None,f(D) if D is not None else None,W,H,0,H,f(L),f(T),f(Z)); lib().calm_air(f(L),f(T),f(D) if D is not None else None,W,H,ctypes.c_float(.28)); return L,T,Z
