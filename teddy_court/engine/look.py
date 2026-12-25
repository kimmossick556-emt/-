"""look.py - quick test pictures of puppets and sets.
    from look import *; stage('court'); B=bear(); B.pose(head=(10,0,0)); snap('/tmp/x.png',[view((.1,-1,.3),(0,0,.15),22)])
stage(kind): an empty studio with a floor and one of the lights of the film: court, tent, day, neutral"""
from felt import *; import develop as D, fcntl, contextlib
SLOTS=2      # how many pictures may be rendered at the same time on this machine
@contextlib.contextmanager
def slot():
    fs=[open(f'{CACHE}/slot{i}','w') for i in range(SLOTS)]
    while True:
        for f in fs:
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB); break
            except OSError: continue
        else: time.sleep(.2); continue
        break
    try: yield
    finally: [f.close() for f in fs]
def stage(kind='neutral',floor=True,size=1.,half=4,threads=2):
    """size: rough height of the subject in metres; lamps are moved and dimmed or boosted to fit it"""
    s=scene(360,640,half,threads=threads); raw_setup(half); k=size/.45; L=lambda kd,loc,to,p,*a,**q:lamp(kd,[x*k for x in loc],[x*k for x in to],p*k*k,*a,**q)
    if floor: mesh('floor',[(-6,-6,0),(6,-6,0),(6,6,0),(-6,6,0)],[(0,1,2,3)],mat('wood','#8a6a4c',scale=1.2))
    if kind=='court': L('SPOT',(.25,-.55,1.5),(0,0,.12),170,'#ffe0b4',.02*k,34,.3); L('AREA',(-.7,.8,.7),(0,0,.2),26,'#7f9bff',.5*k); L('AREA',(.0,-1.6,.5),(0,0,.2),5,'#ffcaa0',.6*k); world('#22305c',.6)
    elif kind=='tent': L('AREA',(.2,-.7,1.2),(0,0,.2),60,'#ffd2a0',.7*k); L('AREA',(-1.1,.1,.7),(0,0,.2),14,'#ffb98a',.8*k); L('AREA',(.8,.9,.9),(0,0,.2),20,'#ffdcb8',.6*k); world('#5a3a2a',.8)
    elif kind=='day': L('AREA',(-1.0,-.7,1.3),(0,0,.2),120,'#fff0d8',.35*k); L('AREA',(1.2,-.6,.8),(0,0,.2),16,'#cfe0ff',1.*k); world('#a9b8cc',.55)
    else: L('AREA',(-.8,-1.2,1.3),(0,0,.2),80,'#ffffff',.8*k); L('AREA',(1.1,-.7,.6),(0,0,.2),20,'#dfe8ff',1.*k); L('AREA',(0,1.2,1.2),(0,0,.25),35,'#ffffff',.7*k); world('#8a8a90',.5)
    global CAM; CAM=Cam(); return s
def view(eye,to,fov=22,blur=None,focus=None,name=''): return dict(eye=eye,to=to,fov=fov,blur=blur,focus=focus,name=name)
def around(h=.45,fov=22,z=.5,angles=(0,35,90,180),dist=None):
    """views from the front, side, back of something h metres tall. angle 0 = front, 90 = seen from its left hand side"""
    d=dist or h*1.35/(2*math.tan(math.radians(fov)/2)); return [view((d*math.sin(math.radians(a)),-d*math.cos(math.radians(a)),h*z+d*.10),(0,0,h*z),fov,name=str(a)) for a in angles]
def snap(out,views,size=(360,640),half=4,cols=4,exposure=0.,keep=False):
    """render the views one after the other into one sheet (png). returns seconds per picture"""
    s=bpy.context.scene; s.render.resolution_x,s.render.resolution_y=size; s.cycles.samples=half; s.cycles.adaptive_min_samples=max(2,half//2); P=[]; t0=time.time(); tmp=f'{CACHE}/snap{os.getpid()}'
    for i,v in enumerate(views):
        CAM.look(v['eye'],v['to'],v['fov'],v['blur'],v['focus'])
        with slot(): p=raw(tmp,i)
        a,b=D.load(p[0]),D.load(p[1]); im=(D.film(D.clean(a,b),exposure=exposure)[...,::-1]*255+.5).astype(np.uint8); im=im.copy()
        if v['name']: cv2.putText(im,v['name'],(8,22),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1,cv2.LINE_AA)
        P.append(im)
    for q in p: os.remove(q)
    while len(P)%cols and len(P)>cols: P.append(np.zeros_like(P[0]))
    c=min(cols,len(P)); cv2.imwrite(out,np.vstack([np.hstack(P[i:i+c]) for i in range(0,len(P),c)])); dt=(time.time()-t0)/len(views); print(f'snap {out}: {len(views)} views, {dt:.1f} s each',flush=True); return dt
