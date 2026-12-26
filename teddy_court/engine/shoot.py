"""shoot.py - the camera department. Every shot is a class that inherits from Shot:
      class bear(Shot):                          # the name is the shot name in timeline.py
          def build(s): ...                      # puts up set, puppets, lamps once (s.cam exists already)
          def act(s,t): ...                      # moves everything to where it is at time t (seconds since the start of the shot)
          grade=dict(exposure=0.,bloom=.12)      # development, see DEV
   It is animated "on twos": act is called 12 times per second, the film runs with 24 pictures. Poses that do not change are photographed once.
   python shoot.py SHOT quick [t t t ...]   all poses of the shot (or only these) in seconds, without the renderer: right camera, right lamps and shadows, no fur, no glass, no bounced light.
                                            -> build/shots/SHOT_quick.jpg (every second pose, with the time); and post.py quick strip SHOT out.jpg shows it with writing and labels
   python shoot.py SHOT sheet [t t t ...]   moments of the shot on one picture (build/shots/SHOT_sheet.jpg)
   python shoot.py SHOT lo                  the whole shot, 234x416 (animatic); then look at it with post.py lo strip
   python shoot.py SHOT hi [part/parts]     the film, 1080x1920. Uses the lo pictures to find out which part of the picture moves: only that part is photographed again
   Shots live in the modules scenes_*.py."""
import os,sys,json,hashlib,glob,importlib,time,functools,zlib,contextlib
from felt import *; import develop as D, timeline
FPS=12; OUT=CACHE+'/shots'; START,END=timeline.starts(); DUR={n:d for n,d,_ in timeline.TL}; CUE={n:dict(c) for n,_,c in timeline.TL}; LINES=json.load(open(ROOT+'/audio/voice/lines.json'))
DEV=dict(exposure=0.,bloom=.10,look='AgX - Medium High Contrast',warm=0.,sat=1.,only=None)
# ---------------------------------------------------------------- time
EASE=dict(lin=lambda x:x,io=lambda x:x*x*(3-2*x),out=lambda x:1-(1-x)**3,**{'in':lambda x:x**3,'hold':lambda x:0.*x,'over':lambda x:1+2.2*(x-1)**3+1.2*(x-1)**2,'snap':lambda x:min(1.,x*3)*(2-min(1.,x*3))})
def k(t,*P,ease='io'):
    """key frames: k(t,(0.,a),(.5,b),(1.2,c,'out')) -> value at t. a value may be a number or a tuple. The third entry is the way INTO that key: lin io in out over(shoots over) snap hold(jumps)"""
    if t<=P[0][0]: return P[0][1]
    for p,q in zip(P[:-1],P[1:]):
        if t<q[0]:
            x=EASE[q[2] if len(q)>2 else ease]((t-p[0])/max(1e-6,q[0]-p[0])); a,b=p[1],q[1]; return tuple(u+(v-u)*x for u,v in zip(a,b)) if isinstance(a,(tuple,list)) else a+(b-a)*x
    return P[-1][1]
def on(v,n=6.): return round(v*n)/n
def pose_mix(A,B,x):
    """between two poses (dicts of joint angles)"""
    z=(0,0,0); return {j:tuple(a+(b-a)*x for a,b in zip(A.get(j,z),B.get(j,z))) for j in set(A)|set(B)}
def poses(t,*P,ease='io'):
    """key frames of whole poses: poses(t,(0.,A),(.4,B),(1.,C,'over')). a joint that is missing in a pose keeps the value of the pose before"""
    full=[dict(P[0][1])]; 
    for p in P[1:]: full.append({**full[-1],**p[1]})
    J=set().union(*full); z=(0,0,0); return {j:k(t,*[(p[0],tuple(f.get(j,z)),*p[2:]) for p,f in zip(P,full)],ease=ease) for j in J}
# ---------------------------------------------------------------- voices drive mouths
@functools.lru_cache(None)
def _env(i):
    import soundfile as sf; x,sr=sf.read(f'{ROOT}/audio/voice/{i}.wav',dtype='float32'); h=int(sr/48); n=len(x)//h; e=np.sqrt((x[:n*h].reshape(n,h)**2).mean(1)); e=np.convolve(e,[.25,.5,.25],'same'); return np.clip(e/np.percentile(e,92),0,1.15)
def loud(i,u):
    """loudness 0..1 of line i, u seconds after its start"""
    e=_env(i); q=int(u*48); return float(e[q]) if 0<=q<len(e) else 0.
VOW={0:(1.,.1),1:(.7,.5),2:(1.,.1),3:(.7,.5),4:(.72,-.1),5:(.6,.5),6:(.72,0.),7:(.6,.5),8:(.55,-.8),9:(.9,-.2),10:(.7,.1),11:(.5,-.4),12:(.5,-.8),13:(.36,-1.),14:(.7,-.4),15:(.6,-.1),16:(.36,-.4),17:(.36,-1.),18:(.26,.5),19:(.26,.6),20:(.28,.9)}
@functools.lru_cache(None)
def _syl(i):
    """[(start, end, open, wide, lips closed at the start, lips closed at the end)] of every syllable of line i"""
    import letters,re; txt=[ord(c)-0xAC00 for c in re.sub('[^가-힣]','',letters.plain('f6' if i=='m3' else i))]; W=LINES[i]['words']; cnt=[max(1,len(re.sub('[^가-힣]','',w[0])) or 1) for w in W]; tot=sum(cnt); o=[]; p=0
    for w,c in zip(W,cnt):
        q=round(sum(cnt[:W.index(w)+1])/tot*len(txt)); S=txt[p:q]; p=q; n=max(1,len(S)); 
        for j,x in enumerate(S): a=w[1]+(w[2]-w[1])*j/n; b=w[1]+(w[2]-w[1])*(j+1)/n; op,wi=VOW[x%588//28]; o.append((a,b,op,wi,x//588 in(6,7,8,17),x%28 in(16,17,18,26)))
    return o
def lips(i,u):
    """mouth of the speaker of line i at u seconds after its start: (open 0..1, wide -1 round .. 1 broad)"""
    for a,b,op,wi,c0,c1 in _syl(i):
        if a-.03<=u<b:
            x=(u-a)/(b-a); 
            if (c0 and x<.30) or (c1 and x>.72): return 0.,wi*.4
            return op*(.55+.45*min(1.,loud(i,u)*1.2)),wi
    return 0.,0.
def saying(shot,i): 
    """start of line i inside the shot"""
    return CUE[shot][i]
def word(shot,i,n): 
    """start of word n of line i inside the shot"""
    return CUE[shot][i]+LINES[i]['words'][n][1]
# ---------------------------------------------------------------- a shot
class Shot:
    grade={}; half=4; fast=3; bounces=3; tree=True      # tree=False: the renderer picks the lamps evenly. Calmer where it takes a hidden lamp for the most important one
    cut={}      # for the cutting room, see post.py: zoom=(z0,z1,cx,cy) shake=[(t,pixels,seconds)] dust=.5 label=dict(...) fade=(in,out) vignette=.3
    def __init__(s): s.name=type(s).__name__; s.T=DUR[s.name]; s.M=timeline.MARK.get(s.name,{}); s.cue=CUE[s.name]; s.note={}
    def build(s): ...
    def act(s,t): ...
    def at(s,p):
        """where a point of the stage is in the picture: (x, y from the top) in 0..1"""
        from bpy_extras.object_utils import world_to_camera_view as f; q=f(bpy.context.scene,bpy.context.scene.camera,Vector(p)); return round(q.x,4),round(1-q.y,4)
    def mark(s,**kw):
        """remember points or numbers for the cutting room (post.py), e.g. s.mark(lamp=s.at((0,0,1)))"""
        s.note.update(kw)
class Sets:
    """several sets in one shot: S=Sets(); build one; S.keep('gap'); build the other; S.keep('court'); then S.use('gap') shows only this one, lamps included. Everything built before the first keep belongs to the first set; the camera stays"""
    def __init__(s): s.o={}; s.w={}; s.old={o for o in bpy.data.objects if o.type=='CAMERA'}; s.now=None
    def keep(s,name): new=[o for o in bpy.data.objects if o not in s.old]; s.old|=set(new); s.o[name]=[[o,o.hide_render] for o in new]; b=bpy.context.scene.world.node_tree.nodes['Background'].inputs; s.w[name]=(tuple(b[0].default_value),b[1].default_value); s._off(name); s.now=None
    def _off(s,name):
        for q in s.o[name]: q[1]=q[0].hide_render; q[0].hide_render=True
    def use(s,name):
        if s.now==name: return
        if s.now: s._off(s.now)
        for o,h in s.o[name]: o.hide_render=h
        b=bpy.context.scene.world.node_tree.nodes['Background'].inputs; b[0].default_value,b[1].default_value=s.w[name]; s.now=name
def ready():
    """let clothes, ears and all that follows the pose come to rest (the models do that before every picture)"""
    for h in list(bpy.app.handlers.render_pre): h(bpy.context.scene,None)
    bpy.context.view_layer.update()
def sign():
    """fingerprint of the whole stage: places, points, threads, lamps, camera, values of the materials"""
    ready(); h=hashlib.sha1(); done=set(); r=lambda v:repr(round(v,4)).encode()
    def points(d,n,get):
        if d.name in done: return
        done.add(d.name); a=np.empty(n*3,np.float32); get(a); h.update(zlib.crc32(np.round(a*2e4).astype(np.int32)).to_bytes(4,'little'))
    for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
        if o.hide_render: h.update(b'-'); continue
        h.update(np.round(np.array(o.matrix_world,np.float32).ravel(),5).tobytes()); h.update(b'01'[o.visible_camera:o.visible_camera+1])
        if o.type=='LIGHT': L=o.data; h.update(repr((round(L.energy,3),tuple(round(c,3) for c in L.color),round(getattr(L,'spot_size',0),4),round(getattr(L,'shadow_soft_size',0),4))).encode())
        elif o.type=='CAMERA': d=o.data; h.update(repr((round(d.angle,4),d.dof.use_dof,round(d.dof.aperture_fstop,3),round(d.dof.focus_distance,4))).encode())
        elif o.type=='MESH': points(o.data,len(o.data.vertices),lambda a:o.data.vertices.foreach_get('co',a))
        elif o.type=='CURVES': points(o.data,len(o.data.points),lambda a:o.data.position_data.foreach_get('vector',a))
    for m in sorted(bpy.data.materials,key=lambda m:m.name):
        if m.get('alive') is not None: h.update(repr(m['alive']).encode())
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type=='VALUE': h.update(r(n.outputs[0].default_value))
            elif n.type in('EMISSION','MIX_SHADER','MATH','MIX'): [h.update(r(i.default_value)) for i in n.inputs if i.type=='VALUE' and not i.is_linked]
    w=bpy.context.scene.world.node_tree.nodes['Background']; h.update(repr((round(w.inputs[1].default_value,3),)).encode()); return h.hexdigest()[:14]
def alive(o,v=1):
    """only needed for materials with something unusual that changes: alive(material, value). Moved points, lamps, places are noticed without it"""
    (o if isinstance(o,bpy.types.Material) else o.data)['alive']=v; return o
def develop_(p,g):
    a,b=D.load(p[0]),D.load(p[1]); x=D.clean(a,b); return tone(x,g)
def tone(x,g):
    g={**DEV,**g}
    if g['bloom']:
        h,w=x.shape[:2]; q=max(1,w//270); lo=cv2.resize(np.minimum(x,40.),(w//q,h//q),interpolation=cv2.INTER_AREA); hi=np.maximum(lo-.8,0); b=.5*cv2.GaussianBlur(hi,(0,0),3.)+.3*cv2.GaussianBlur(hi,(0,0),10.)+.2*cv2.GaussianBlur(hi,(0,0),30.); x=x+g['bloom']*cv2.resize(b,(w,h),interpolation=cv2.INTER_LINEAR)
    if g['warm']: x=x*np.array([1+g['warm'],1,1-g['warm']],np.float32)
    y=D.film(x.astype(np.float32),look=g['look'],exposure=g['exposure'])
    if g['sat']!=1 or g['only']:
        l=y@np.array([.2126,.7152,.0722],np.float32); q=np.float32(g['sat'])
        if g['only']:      # one colour stays, everything else loses its own: only=(hue in degrees, half width, what the others keep 0..1)
            h_=cv2.cvtColor(np.clip(y,0,1).astype(np.float32),cv2.COLOR_RGB2HSV); c,w_,rest=g['only']; d_=np.abs((h_[...,0]-c+180)%360-180); m=np.clip((w_*1.45-d_)/(w_*.45),0,1)*np.clip((h_[...,1]-.32)/.2,0,1); q=(q*(rest+(1-rest)*cv2.GaussianBlur(m.astype(np.float32),(0,0),max(.6,y.shape[1]/700))))[...,None]
        y=np.clip(l[...,None]+(y-l[...,None])*q,0,1)
    return (y[...,::-1]*255+.5).astype(np.uint8)
def find(name):
    for f in sorted(glob.glob(HERE+'/scenes_*.py')):
        src=open(f).read()
        if f'class {name}(' in src: return getattr(importlib.import_module(os.path.basename(f)[:-3]),name)
    raise SystemExit('no shot '+name)
def setup(name,w,h,half,threads):
    C=find(name); s=C(); half=half or s.half; scene(w,h,half,bounces=s.bounces,threads=threads); raw_setup(half); bpy.context.scene.cycles.use_light_tree=s.tree; s.cam=Cam(); t0=time.time(); s.build(); print(f'{name}: stage up in {time.time()-t0:.1f} s',flush=True); return s
def photo(tmp,seed=7,box=None,key=None):
    """two independent halves of a picture (files). key: this lamp gets an exposure of its own, all other light a second one (each with half the samples); each half is then a pair of files that belong added together (see `choose`)"""
    from look import slot
    with slot():
        if key is None or key not in lamps(): return raw(tmp,seed,box)
        c=bpy.context.scene.cycles; n=c.samples; rest=[o for o in lamps() if o is not key]; out=[]; border(box)
        try:
            for h in (0,1):
                ready(); c.samples=max(1,n//2)
                with only([key],glow=False): a=shot(f'{tmp}_{h}.exr',seed*2+h)
                c.samples=n-n//2
                with only(rest): b=shot(f'{tmp}_{h}r.exr',seed*2+h+500)
                out.append((a,b))
        finally: c.samples=n
        return out
# The renderer draws by lot which lamp a ray asks. Where one strong torch meets many weak lamps this lottery makes most of the grain: black and white pepper on a lit face. Photographed apart and added, the same number of rays is two to three times calmer
def border(box=None):
    r=bpy.context.scene.render; r.use_border=r.use_crop_to_border=box is not None
    if box is not None: r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=box
def shot(p,seed): s=bpy.context.scene; s.cycles.seed=seed; s.render.filepath=p; bpy.ops.render.render(write_still=True); return p
def lamps(): return [o for o in bpy.context.scene.objects if o.type=='LIGHT' and not o.hide_render and o.data.energy>0]
@contextlib.contextmanager
def only(L,glow=True):
    """only the lamps L shine. glow=False: the world and all that glows by itself stay dark. Clothes and ears, which move a little before every exposure, stand still"""
    off=[o for o in lamps() if o not in L]; E=[] if glow else [n for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type=='EMISSION' and not n.mute]; w=bpy.context.scene.world.node_tree.nodes['Background'].inputs[1]; v=w.default_value; P=bpy.app.handlers.render_pre; H=list(P)
    for o in off: o.hide_render=True
    for n in E: n.mute=True
    if not glow: w.default_value=0.
    for h in H: P.remove(h)
    try: yield
    finally:
        for o in off: o.hide_render=False
        for n in E: n.mute=False
        w.default_value=v
        for h in H: P.append(h)
def choose(tmp,least=1.25):
    """does it pay to photograph a lamp apart? Measured on small pictures of the present pose: the difference between two exposures with all lamps against the same with one lamp alone plus the rest, at the same price. Returns the lamp or None"""
    sc=bpy.context.scene; c=sc.cycles; n=c.samples; pc=sc.render.resolution_percentage; L=lamps(); border(None); t0=time.time()
    if len(L)<2: return None
    def pair(k,L_,glow,m=2):
        c.samples=k
        with only(L_,glow): return [D.load(shot(f'{tmp}_c{i}.exr',900+i))['rgb'] for i in range(m)]
    try:
        sc.render.resolution_percentage=25; A=pair(n,L,True); w=1/(2*np.sqrt(np.maximum(cv2.GaussianBlur((A[0]+A[1])/2,(0,0),2.),0))+.05); v=lambda P:float(np.minimum(((P[0]-P[1])*w)**2/2,9).mean()); all_=v(A)
        big=sorted(L,key=lambda o:-float((pair(1,[o],False,1)[0]*w).mean()))[:2]; T=[(v(pair(max(1,n//2),[o],False))+v(pair(n-n//2,[q for q in L if q is not o],True)),o) for o in big]; best,o=min(T,key=lambda q:q[0])
    finally: c.samples=n; sc.render.resolution_percentage=pc
    pays=all_>least*best; print(f'   {len(L)} lamps, grain {all_:.4f} together, {best:.4f} with {o.name} apart: '+('apart' if pays else 'together')+f' ({time.time()-t0:.0f} s)',flush=True); return o if pays else None
def save(p,im,q=96): t=p[:-4]+f'.{os.getpid()}.jpg'; cv2.imwrite(t,im,[cv2.IMWRITE_JPEG_QUALITY,q]); os.replace(t,p)
def sheet(name,ts=None,w=360,h=640,half=3,cols=6,out=None):
    s=setup(name,w,h,half,2); ts=ts or [s.T*(i+.5)/6 for i in range(6)]; P=[]; tmp=f'{CACHE}/sh{os.getpid()}'; t0=time.time()
    for t in ts:
        t=round(t*FPS)/FPS; s.act(t); im=develop_(photo(tmp),s.grade).copy(); cv2.putText(im,f'{name} {t:.2f}',(6,18),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1,cv2.LINE_AA)
        for y in (.80,): cv2.line(im,(0,int(h*y)),(8,int(h*y)),(255,255,255),1)
        P.append(im)
    while len(P)%cols and len(P)>cols: P.append(P[-1]*0)
    c=min(cols,len(P)); out=out or f'{OUT}/{name}_sheet.jpg'; save(out,np.vstack([np.hstack(P[i:i+c]) for i in range(0,len(P),c)]),92); [os.remove(q) for q in glob.glob(tmp+'_*.exr')]; print(f'{out}: {(time.time()-t0)/len(ts):.1f} s per picture',flush=True)
def quick(name,ts=None,w=270,h=480,every=2,cols=10):
    import quick as K_; s=setup(name,w,h,1,1); d=f'{OUT}/quick/{name}'; os.makedirs(d,exist_ok=True); n=int(math.ceil(s.T*FPS-1e-6)); K=[];N=[]; seen={}; t0=time.time(); P=[]; pick=[int(round(t*FPS)) for t in ts] if ts else range(n)
    if not ts: [os.remove(f) for f in glob.glob(d+'/*')]
    for i in pick:
        s.note={}; s.act(i/FPS); q=sign(); K.append(q); N.append(dict(s.note))
        if q not in seen: seen[q]=tone(K_.picture(w,h),s.grade); ts or save(f'{d}/{q}.jpg',seen[q],92)
        if ts or i%every==0: im=cv2.resize(seen[q],(w,h) if ts else (w*2//3,h*2//3),interpolation=cv2.INTER_AREA).copy(); cv2.putText(im,f'{i/FPS:.2f}',(5,15),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,255,255),1,cv2.LINE_AA); y=int(im.shape[0]*.72); cv2.line(im,(0,y),(6,y),(0,255,255),1); P.append(im)
    if not ts: json.dump(dict(keys=K,note=N,T=s.T,cut=s.cut),open(f'{OUT}/quick/{name}.json','w'))
    c=min(cols if not ts else 6,len(P))
    while len(P)%c: P.append(P[-1]*0)
    out=f'{OUT}/{name}_quick.jpg'; save(out,np.vstack([np.hstack(P[i:i+c]) for i in range(0,len(P),c)]),92); print(f'{out}: {len(K)} poses, {len(seen)} different, {(time.time()-t0)/max(1,len(seen)):.2f} s each',flush=True)
def lo(name,w=234,h=416):
    """the animatic: every pose, small. Writes build/shots/lo/SHOT.json = {keys: one per 1/12 s, note: points for the cutting room}"""
    s=setup(name,w,h,s_fast(name),2); d=f'{OUT}/lo/{name}'; os.makedirs(d,exist_ok=True); n=int(math.ceil(s.T*FPS-1e-6)); K=[];N=[]; seen={}; tmp=f'{CACHE}/lo{os.getpid()}'; t0=time.time(); [os.remove(f) for f in glob.glob(d+'/*')]
    for i in range(n):
        s.note={}; s.act(i/FPS); q=sign(); K.append(q); N.append(dict(s.note))
        if q not in seen: seen[q]=i; save(f'{d}/{q}.jpg',develop_(photo(tmp),s.grade),95)
    json.dump(dict(keys=K,note=N,T=s.T,cut=s.cut),open(f'{OUT}/lo/{name}.json','w')); [os.remove(q) for q in glob.glob(tmp+'_*.exr')]; print(f'{name}: {n} steps, {len(seen)} pictures, {time.time()-t0:.0f} s',flush=True)
def s_fast(name): return find(name).fast
def moving(a,b,hard=4.,soft=1.6):
    """box (x0,x1,y0,y1 from the bottom left, 0..1) of everything that differs between two small pictures, or None. Their grain is not taken for movement: what counts is a clear difference, or a faint one that has the same sign over a whole patch (light, shadow)"""
    h,w=a.shape[:2]; s=a.astype(np.float32)-b.astype(np.float32); d=((cv2.GaussianBlur(np.abs(s).max(2),(0,0),1.6)>hard)|(np.abs(cv2.GaussianBlur(s,(0,0),3.2)).max(2)>soft)).astype(np.uint8)
    _,I,S,_=cv2.connectedComponentsWithStats(d,connectivity=8); ys,xs=np.where((I>0)&(S[I,4]>=7))
    if not len(ys): return None
    m=8; x0,x1,y0,y1=max(0,xs.min()-m),min(w,xs.max()+1+m),max(0,ys.min()-m),min(h,ys.max()+1+m); return float(x0/w),float(x1/w),float(1-y1/h),float(1-y0/h)
def cut_at(b,W,H):
    """where the renderer really cuts a box out of the picture (it drops the fractions, from the left and from the bottom): x, y of the upper left corner, width, height. Rounding here would lay the piece one pixel beside its place"""
    f=np.float32; x0,x1,y0,y1=[int(f(v)*f(n)) for v,n in zip(b,(W,W,H,H))]; return x0,H-y1,x1-x0,y1-y0
def stow(p,x):
    """keep the calm linear picture (half floats, about 2 MB), so that brightness and mood can still be changed without taking the photograph again"""
    import OpenEXR; t=f'{p}.{os.getpid()}'
    with OpenEXR.File(dict(compression=OpenEXR.DWAB_COMPRESSION,type=OpenEXR.scanlineimage),dict(RGB=np.ascontiguousarray(np.clip(x,0,6e4).astype(np.float16)))) as f: f.write(t)
    os.replace(t,p)
def unstow(p):
    import OpenEXR
    with OpenEXR.File(p) as f: return np.maximum(f.channels()['RGB'].pixels.astype(np.float32),0)
def regrade(name):
    """develop the photographs of a shot once more with the present grade of the shot"""
    g=find(name).grade; F=sorted(glob.glob(f'{OUT}/hi/{name}/*.exr')); t0=time.time(); [save(f[:-4]+'.jpg',tone(unstow(f),g),97) for f in F]; print(f'{name}: {len(F)} pictures developed again, {time.time()-t0:.0f} s',flush=True)
def recut(name):
    """the present cutting data of the shot (labels, zoom, shake ...) into the lists of pictures that exist already"""
    for q in ('quick','lo'):
        p=f'{OUT}/{q}/{name}.json'
        if os.path.exists(p): J=json.load(open(p)); J['cut']=find(name).cut; json.dump(J,open(p,'w')); print(q,name,J['cut'])
def tree(L,Q,base,deep=3):
    """in which order the poses are photographed and onto which finished picture each one is pasted: [(pose, finished pose, box)]. Always the cheapest next one; a paste on a paste on a paste is the limit"""
    m={}; area=lambda x:0. if x is None else (x[1]-x[0])*(x[3]-x[2])
    def box(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in m: x=moving(L[k[0]],L[k[1]]); m[k]=(x,area(x) if area(x)<=.80 else 1.)
        return m[k]
    D={base:0}; left=[q for q in Q if q!=base]; out=[(base,None,None)]; near={q:(box(base,q)[1],base) for q in left}
    while left:
        q=min(left,key=lambda q:near[q][0]); a,p=near[q]; full=a>=1; D[q]=0 if full else D[p]+(a>0); out.append((q,None if full else p,box(p,q)[0])); left.remove(q)
        if D[q]<deep:
            for r in left:
                c=box(q,r)[1]+.004*D[q]
                if c<near[r][0]: near[r]=(c,q)
    return out
def hi(name,part='0/1',W=1080,H=1920):
    """the film: of every pose only the part is photographed that differs from the most similar finished picture. The poses are taken in the order of time, exactly as in the animatic, so that clothes and arms that remember
    what they did before come to the same place; at the end the pieces are pasted together. An interrupted shot goes on where it stopped. part i/n: several processes for one shot, the last one pastes"""
    J=json.load(open(f'{OUT}/lo/{name}.json')); I,N=map(int,part.split('/')); s=setup(name,W,H,None,0 if N==1 else max(1,4//N)); d=f'{OUT}/hi/{name}'; os.makedirs(d,exist_ok=True); K=J['keys']; L={q:cv2.imread(f'{OUT}/lo/{name}/{q}.jpg') for q in set(K)}; when={}; [when.setdefault(q,i) for i,q in enumerate(K)]; tmp=f'{CACHE}/hi{os.getpid()}'
    Q=list(when); area=lambda a,b:(lambda x:0 if x is None else (x[1]-x[0])*(x[3]-x[2]))(moving(L[a],L[b])); base=min([Q[0],Q[len(Q)//2],Q[-1]],key=lambda c:sum(area(c,q) for q in Q)); plan=tree(L,Q,base,3); f=f'{d}/plan.json'; old=json.load(open(f)) if os.path.exists(f) else {}
    if old.get('poses')==Q: plan=[(q,p,b) for q,p,b in old['plan']]      # a shot that was interrupted goes on with the plan it was begun with
    else: json.dump(dict(poses=Q,plan=plan),open(f,'w'))
    how={q:(p,b) for q,p,b in plan}; t0=time.time(); done=0; parts=0.; odd=[]
    apart={}
    def key():
        q=tuple(sorted(o.name for o in lamps()))
        if q not in apart: apart[q]=(choose(tmp) or 0) if len(apart)<5 else next((o for o in apart.values() if o and o.name in q),0)
        return apart[q] or None
    ok=lambda q:os.path.exists(f'{d}/{q}.jpg') or os.path.exists(f'{d}/{q}.npy')
    for i,want in enumerate(K):
        s.act(i/FPS); new=when[want]==i
        if sign()!=want: odd.append(i)
        if not new: continue
        p,b=how[want]; same=p is not None and b is None      # same: looks like its neighbour
        if Q.index(want)%N!=I or ok(want) or same:
            if same and not ok(want): np.save(f'{d}/{want}.npy',np.zeros((0,0,3),np.float16))
            ready(); ready(); continue      # what the two exposures would have done to the clothes
        x=photo(tmp,box=b if p is not None else None,key=key()); np.save(f'{tmp}.npy',np.clip(D.clean(D.load(x[0]),D.load(x[1])),0,6e4).astype(np.float16)); os.replace(f'{tmp}.npy',f'{d}/{want}.npy'); done+=1; parts+=1 if p is None else (b[1]-b[0])*(b[3]-b[2])
        if done%10==0: print(f'{name} {part}: {done} pictures, {(time.time()-t0)/done:.1f} s each',flush=True)
    [os.remove(q) for q in glob.glob(tmp+'*')]
    if all(ok(q) for q in Q):
        for q,p,b in plan:
            f=f'{d}/{q}'
            if os.path.exists(f+'.jpg') and os.path.exists(f+'.exr'): continue
            y=np.load(f+'.npy').astype(np.float32)
            if p is None: x=y
            else:
                x=unstow(f'{d}/{p}.exr')
                if y.size:
                    hh,ww=y.shape[:2]; X,Y,*wh=cut_at(b,W,H); assert wh==[ww,hh],(name,q,b,wh,ww,hh); m=np.ones((hh,ww),np.float32); e=26; r=np.minimum(1,(np.arange(e)+.5)/e)
                    if X>0: m[:,:e]*=r
                    if X+ww<W: m[:,-e:]*=r[::-1]
                    if Y>0: m[:e]*=r[:,None]
                    if Y+hh<H: m[-e:]*=r[::-1,None]
                    x[Y:Y+hh,X:X+ww]+=(y-x[Y:Y+hh,X:X+ww])*m[...,None]
            stow(f+'.exr',x); save(f+'.jpg',tone(x,s.grade),97)
        [os.remove(q) for q in glob.glob(d+'/*.npy')]
    print(f'{name} {part}: ready, {done} new pictures of {len(Q)} = {parts:.1f} whole ones, {time.time()-t0:.0f} s, {len([q for q in Q if os.path.exists(f"{d}/{q}.jpg")])} finished'+(f', NOT AS IN THE ANIMATIC: poses {odd}' if odd else ''),flush=True)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); n,m=sys.argv[1:3]
    if m=='quick': quick(n,[float(x) for x in sys.argv[3:]] or None)
    elif m=='sheet': sheet(n,[float(x) for x in sys.argv[3:]] or None)
    elif m=='lo': lo(n)
    elif m=='hi': hi(n,*(sys.argv[3:4]))
    elif m=='regrade': regrade(n)
    elif m=='recut': [recut(q) for q in ([x for x,_,_ in timeline.TL] if n=='all' else [n])]
