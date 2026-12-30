"""shoot.py - takes the pictures of the film. Linear light is kept (half float), so colours can still be graded afterwards.
    shoot.py SHOT [first=] [last=] [step=] [half=] [part=i,n]     SHOT: a name of timeline.SHOTS, or the name of a world: small pictures for the screen in the room
    build/lin/<shot>/<film frame>.exr      build/clip/<world>/<film frame>.jpg (960x540, for the screen in the room)"""
from kit import *; import develop as D, timeline as TL, smear, OpenEXR
LIN=BUILD+'/lin'
def save(p,x):
    os.makedirs(os.path.dirname(p),exist_ok=True); q=f'{p}.{os.getpid()}.exr'; h=dict(compression=OpenEXR.PIZ_COMPRESSION,type=OpenEXR.scanlineimage)
    with OpenEXR.File(h,{'RGB':OpenEXR.Channel(np.ascontiguousarray(np.clip(x,0,6e4),np.float16))}) as f: f.write(q)
    os.replace(q,p)
def read(p):
    with OpenEXR.File(p) as f: return np.asarray(f.parts[0].channels['RGB'].pixels,np.float32)
def maker(name):
    import worlds,far,summit
    G={k:getattr(worlds,k) for k in ('sea','clouds')}; G.update({k:getattr(far,k) for k in ('far','above')}); G['ridge']=summit.ridge
    if name in ('paddy','pines'): import worlds_land; G[name]=getattr(worlds_land,name)
    return G[name]
def small(world,f,x,grade): p=f'{BUILD}/clip/{world}/{f:05d}.jpg'; os.makedirs(os.path.dirname(p),exist_ok=True); im=D.tone(x,**grade); q=p+f'.{os.getpid()}.jpg'; cv2.imwrite(q,cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA) if im.shape[1]!=960 else im,[1,95]); os.replace(q,p)
def clip(shot,world,F,half=None,scale=1.,threads=0,part=(0,1),out=None):
    """world pictures for the film frames F"""
    F=[f for i,f in enumerate(F) if i%part[1]==part[0]]; out=out or f'{LIN}/{shot}'; todo=[f for f in F if not os.path.exists(f'{out}/{f:05d}.exr' if scale==1 else f'{BUILD}/clip/{world}/{f:05d}.jpg')]
    if not todo: return
    w=maker(world)
    if hasattr(w,'span'): w.span=(min(todo)/FPS,max(todo)/FPS)
    w=w(scale,half,threads); print(shot,world,len(todo),'pictures',flush=True)
    for f in todo:
        t0=time.time(); x=w.look(f/FPS); small(world,f,x,w.grade)
        if scale==1: save(f'{out}/{f:05d}.exr',x)
        if scale==1 and shot in smear.SHUTTER and hasattr(w,'zz'): smear.keep(shot,f,w.zz)      # the distances, for the blur of what glides past
        print(shot,f,round(time.time()-t0,1),flush=True)
def room(n,F,half=None,threads=0,part=(0,1),every=1):
    """pictures of the screening room. Poses that come again are taken only once (room.py keeps its layers)"""
    import room as R,json; F=[f for i,f in enumerate(F) if (i//every)%part[1]==part[0]]; todo=[f for f in F if not os.path.exists(f'{LIN}/{n}/{f:05d}.exr')]
    if not todo: return
    X=getattr(R,n)(1.,half,threads); os.makedirs(f'{LIN}/{n}',exist_ok=True); json.dump(X.grade,open(f'{LIN}/{n}/grade.json','w')); print(n,len(todo),'pictures',flush=True)
    for f in todo: t0=time.time(); save(f'{LIN}/{n}/{f:05d}.exr',X.look(f/FPS)); print(n,f,round(time.time()-t0,1),flush=True)
if __name__=='__main__':
    a=sys.argv[1:]; n=a[0]; o=dict(q.split('=') for q in a[1:]); S={s[0]:s for s in TL.SHOTS}; part=tuple(int(q) for q in o.get('part','0,1').split(',')); th=int(o.get('threads',0)); half=int(o['half']) if 'half' in o else None
    if n in S and S[n][3]=='clip': F=TL.frames(n); F=range(int(o.get('first',F[0])),int(o.get('last',F[-1]))+1,int(o.get('step',1))); clip(n,S[n][4],F,half,1.,th,part)
    elif n in S: F=TL.frames(n); room(n,range(int(o.get('first',F[0])),int(o.get('last',F[-1]))+1,int(o.get('step',1))),half,th,part,int(o.get('every',1)))
    else: clip(n,n,range(int(o['first']),int(o['last'])+1,int(o.get('step',1))),half,.5,th,part)
