"""quick.py - the stage in a fraction of a second: a small rasteriser of our own (quick.cpp) with the real camera, the real lamps and their shadows, but without bounced light, depth of field, glass and soft fur.
   For acting, timing, framing. Light and mood are judged with real pictures (shoot.py SHOT sheet)."""
import ctypes
from felt import *; import felt
_so=CACHE+'/libquick.so'; _src=HERE+'/quick.cpp'
def _lib():
    if not os.path.exists(_so) or os.path.getmtime(_so)<os.path.getmtime(_src): os.makedirs(CACHE,exist_ok=True); os.system(f'g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC {_src} -o {_so}.{os.getpid()} && mv {_so}.{os.getpid()} {_so}')
    return ctypes.CDLL(_so)
_l=None; f32=lambda a:np.ascontiguousarray(a,np.float32); _p=lambda a:a.ctypes.data_as(ctypes.c_void_p); F=ctypes.c_float
def _tint(m,memo={}):
    """material -> (colour, glow, kind, translucence). kind: 0 solid, 1 clear (glass, plastic bag), 2 only light in the air"""
    if m is None: return (.5,.5,.5),(0,0,0),0,0.
    if m.name in memo and m.get('alive') is None: return memo[m.name]
    n=m.node_tree.nodes if m.node_tree else []; ty={x.type for x in n}; col=None; glow_=(0,0,0); kind=0; tr=0.
    for k,v in list(felt._M.items()):
        if v==m: col=next((tuple(c) for c in (k if isinstance(k,tuple) else ()) if isinstance(c,tuple) and len(c)==3 and all(isinstance(a,(float,np.floating)) for a in c)),None); break
    for x in n:
        if x.type=='BSDF_PRINCIPLED':
            if col is None and not x.inputs['Base Color'].is_linked: col=tuple(x.inputs['Base Color'].default_value)[:3]
            if x.inputs['Transmission Weight'].default_value>.5 and not x.inputs['Transmission Weight'].is_linked: kind=1
        elif x.type=='BSDF_TRANSLUCENT': tr=.35
        elif x.type=='EMISSION' and 'BSDF_PRINCIPLED' not in ty:
            s=x.inputs[1].default_value if not x.inputs[1].is_linked else next((q.outputs[0].default_value for q in n if q.type=='VALUE'),1.)*.5; glow_=tuple(c*s for c in tuple(x.inputs[0].default_value)[:3]); kind=2 if 'BSDF_TRANSPARENT' in ty else 0; col=col or (0,0,0)
        elif x.type in('BSDF_GLASS','BSDF_REFRACTION'): kind=1
    if col is None or max(col)<=0 and 'BSDF_PRINCIPLED' in ty:      # materials with their own nodes: the first plain colour that is multiplied or mixed
        for x in n:
            v=tuple(x.outputs[0].default_value)[:3] if x.type=='RGB' else next((tuple(i.default_value)[:3] for i in x.inputs if i.type in('VECTOR','RGBA') and not i.is_linked and hasattr(i.default_value,'__len__') and max(tuple(i.default_value)[:3])>0),None) if x.type in('VECT_MATH','MIX') else None
            if v and max(v)>0: col=tuple(float(c)*.8 for c in v); break
    if kind==0 and 'BSDF_TRANSPARENT' in ty and 'BSDF_PRINCIPLED' in ty: kind=1 if any(x.type=='MIX_SHADER' and not x.inputs[0].is_linked and x.inputs[0].default_value>.3 for x in n) else 0
    memo[m.name]=(col or (.45,.42,.40)),glow_,kind,tr; return memo[m.name]
class Quick:
    def __init__(s): s.memo={}; s.maps={}; s.view={}
    def _mesh(s,o,dg):
        me=o.data; k=me.name+('*'+o.name if o.modifiers else '')
        if k in s.now: return s.memo[k]
        s.now.add(k); old=s.memo.get(k); ev=o.evaluated_get(dg).data if o.modifiers else me; n=len(ev.vertices); V=np.empty(n*3,np.float32); ev.vertices.foreach_get('co',V); V=V.reshape(-1,3); live=False
        if old is not None and old['n']==n:
            if np.array_equal(old['V'],V): return old
            T,G=old['T'],old['G']; live=True
        else:
            ev.calc_loop_triangles(); m=len(ev.loop_triangles); T=np.empty(m*3,np.int32); ev.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); G=np.empty(m,np.int32); ev.loop_triangles.foreach_get('material_index',G); G=np.clip(G,0,max(0,len(me.materials)-1))
        d=dict(n=n,V=V,T=T,G=G,t=(old['t']+1 if old else 0)); X,Tq,Gq=V,T,G
        if len(T)>60000 and not live and np.ptp(V,axis=0).max()>.6:      # big calm things (quilts, tent, floor) in fewer triangles
            q=np.floor(V/.0065).astype(np.int64); q-=q.min(0); h=q@np.array([1,1<<20,1<<40]); _,i,inv=np.unique(h,return_index=True,return_inverse=True); inv=inv.ravel(); c=np.bincount(inv); X=np.stack([np.bincount(inv,V[:,a])/c for a in range(3)],1).astype(np.float32); Tq=inv[T]; ok=(Tq[:,0]!=Tq[:,1])&(Tq[:,1]!=Tq[:,2])&(Tq[:,0]!=Tq[:,2]); Tq,Gq=Tq[ok],G[ok]; _,u=np.unique(np.sort(Tq,1)@np.array([1,1<<21,1<<42]),return_index=True); Tq,Gq=Tq[u],Gq[u]
        f=np.cross(X[Tq[:,1]]-X[Tq[:,0]],X[Tq[:,2]]-X[Tq[:,0]]); N=np.stack([np.bincount(Tq.ravel(),np.repeat(f[:,a],3),len(X)) for a in range(3)],1); N/=np.linalg.norm(N,axis=1)[:,None]+1e-20
        d.update(X=X,Tq=Tq.astype(np.int32),Gq=Gq.astype(np.int32),N=N.astype(np.float32)); s.memo[k]=d; return d
    def _hair(s,o):
        c=o.data; k='~'+c.name
        if k in s.memo and (k in s.now or s.memo[k] is None): return s.memo[k]
        s.now.add(k)
        n=len(c.curves); 
        if not n: return None
        P=np.empty(len(c.points)*3,np.float32); c.position_data.foreach_get('vector',P); m=len(c.points)//n; 
        if m*n!=len(c.points): return None
        P=P.reshape(n,m,3)
        if n>5000 and np.median(np.linalg.norm(P[::50,-1]-P[::50,0],axis=1))<.022: s.memo[k]=None; return None      # nap and fur
        r=np.empty(len(c.points),np.float32); a=c.attributes.get('radius'); r=float(np.median((a.data.foreach_get('value',r),r)[1])) if a else .0005; j=max(1,n//14000); s.memo[k]=dict(P=P[::j],r=r*math.sqrt(j),c=P.reshape(-1,3).mean(0)); return s.memo[k]
    def picture(s,W=270,H=480,reading=.010,size=640):
        """linear picture (H,W,3)"""
        global _l
        _l=_l or _lib(); s.now=set(); [h(bpy.context.scene,None) for h in list(bpy.app.handlers.render_pre)]; sc=bpy.context.scene; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); A=lambda o:np.array(o.matrix_world,float); lay={0:[],1:[],2:[]}; block=[]; C=[]; Hs=[]; Ls=[]
        for o in sc.objects:
            if o.hide_render: continue
            if o.type=='MESH' and len(o.data.polygons):
                d=s._mesh(o,dg); M=A(o); X=f32(d['X']@M[:3,:3].T+M[:3,3]); K=np.linalg.inv(M[:3,:3]+1e-12*np.eye(3)); N=f32(d['N']@K); mats=[_tint(m) for m in (o.data.materials or [None])]; g0=len(C); C+=[(*c,*g,0,t) for c,g,_,t in mats]; kd=mats[0][2]; q=(X,N,d['Tq'],d['Gq']+g0,(o.name,d['t'],M.tobytes()),X.min(0),X.max(0))
                if o.visible_camera and not (kd==2 and not o.name.startswith('beam')): lay[kd].append(q)
                if kd==0 and o.visible_shadow and not (max(mats[0][1])>0): block.append(q)
            elif o.type=='CURVES':
                d=s._hair(o)
                if d and o.visible_camera: M=A(o); Hs.append((f32(d['P']@M[:3,:3].T+M[:3,3]),d['r'],len(C),d['c']@M[:3,:3].T+M[:3,3])); C.append((*_tint(o.data.materials[0] if o.data.materials else None)[0],0,0,0,0,.2))
            elif o.type=='LIGHT' and o.data.energy>0: Ls.append(o)
        cam=sc.camera; M=A(cam); eye=M[:3,3]; r,u,d=M[:3,0]/np.linalg.norm(M[:3,0]),M[:3,1]/np.linalg.norm(M[:3,1]),-M[:3,2]/np.linalg.norm(M[:3,2]); fo=max(W,H)/2/math.tan(cam.data.angle/2) if cam.data.sensor_fit in('AUTO',) else (W if cam.data.sensor_fit=='HORIZONTAL' else H)/2/math.tan((cam.data.angle_x if cam.data.sensor_fit=='HORIZONTAL' else cam.data.angle_y)/2)
        row=lambda a,b:[*a,b]; P=f32([row(r*fo+d*W/2,-(r*fo+d*W/2)@eye),row(-u*fo+d*H/2,-(-u*fo+d*H/2)@eye),row(d,-d@eye)]); R=f32(np.concatenate([r/fo,-u/fo,d-r*W/2/fo+u*H/2/fo])); L=[]; S=[]
        for o in Ls:
            q=o.data; m=A(o); p=m[:3,3]; a=-m[:3,2]/np.linalg.norm(m[:3,2]); t=dict(POINT=0,SPOT=1,AREA=2,SUN=3)[q.type]; e=np.array(q.color)*q.energy*(1/(4*np.pi) if t<2 else 1/np.pi if t==2 else 1.); co=math.cos(q.spot_size/2) if t==1 else 0; ci=math.cos(q.spot_size/2*(1-min(.98,q.spot_blend))) if t==1 else 0
            x=np.cross(a,[0,0,1.] if abs(a[2])<.95 else [0,1.,0]); x/=np.linalg.norm(x); y=np.cross(x,a); sh=-1; Q=np.zeros((3,4))
            if t!=0 or q.energy>5:
                if t==3: f_=size/5.; Q=np.array([row(x*f_,size/2-x@(np.zeros(3))*f_),row(y*f_,size/2),row(a,20.)])
                else: f_=size/2/math.tan(min(math.radians(70),q.spot_size/2*1.04) if t==1 else math.radians(66)); Q=np.array([row(x*f_+a*size/2,-(x*f_+a*size/2)@p),row(y*f_+a*size/2,-(y*f_+a*size/2)@p),row(a,-a@p)])
                key=(o.name,np.round(Q,4).tobytes(),tuple(b[4] for b in block)); old=s.maps.get(o.name)
                if old and old[0]==key: z=old[1]
                else:
                    z=np.zeros((size,size),np.float32); near=.012 if t==1 else .03
                    for b in block: _l.raster(_p(b[0]),len(b[0]),_p(b[2]),len(b[2]),_p(f32(Q)),int(t!=3),size,size,F(near),_p(z),None,0)
                    s.maps[o.name]=(key,z)
                sh=len(S); S.append(z)
            L.append([t,*p,*a,*e,co,ci,sh,.0035 if t!=3 else .006,0,0,*Q.ravel(),0,0,0,0])
        L=f32(L if L else np.zeros((0,32))); S=f32(np.stack(S)) if S else f32(np.zeros((1,1,1))); w=sc.world.node_tree.nodes['Background'] if sc.world and sc.world.node_tree else None; amb=f32(np.array(w.inputs[0].default_value[:3])*w.inputs[1].default_value*np.pi*.7+reading if w else np.full(3,reading)); C=f32(C if C else np.zeros((1,8))); out=np.zeros((H,W,3),np.float32); back=w and np.array(w.inputs[0].default_value[:3])*w.inputs[1].default_value; out[:]=back if back is not None else 0
        def layer(Q,hair):
            if not Q and not hair: return None
            Z=np.zeros((H,W),np.float32); I=np.full((H,W),-1,np.int32); V=[];N=[];T=[];G=[]; nv=nt=0
            for X,n_,t_,g_,_,_,_ in Q: _l.raster(_p(X),len(X),_p(t_),len(t_),_p(P),1,W,H,F(cam.data.clip_start),_p(Z),_p(I),nt); V.append(X);N.append(n_);T.append(t_+nv);G.append(g_); nv+=len(X); nt+=len(t_)
            hc=[];hg=[]; o_=nt
            for X,r_,g_,c_ in hair: _l.hairs(_p(X),X.shape[0],X.shape[1],F(r_),_p(P),1,W,H,F(cam.data.clip_start),_p(Z),_p(I),o_,_p(f32([fo]))); hg+=[(g_,len(hc))]*len(X); hc.append(c_); o_+=len(X)
            x=np.zeros((H,W,3),np.float32); V,N,T,G=(np.concatenate(V),np.concatenate(N),np.ascontiguousarray(np.concatenate(T),np.int32),np.ascontiguousarray(np.concatenate(G),np.int32)) if V else (np.zeros((1,3),np.float32),np.zeros((1,3),np.float32),np.zeros((1,3),np.int32),np.zeros(1,np.int32))
            _l.shade(_p(V),_p(N),_p(T),_p(G),_p(C),nt,_p(f32(hc if hc else np.zeros((1,3)))),_p(np.array(hg if hg else [(0,0)],np.int32)),_p(f32(eye)),_p(R),W,H,_p(Z),_p(I),len(L),_p(L),_p(S),size,_p(amb),_p(x)); return Z,I,x
        a=layer(lay[0],Hs); Z0=np.zeros((H,W),np.float32)
        if a: Z0,I,x=a; out[I>=0]=x[I>=0]
        a=layer(lay[1],[])
        if a: Z,I,x=a; m=(I>=0)&(Z>Z0); out[m]=out[m]*.82+x[m]*.3+.012
        a=layer(lay[2],[])
        if a: Z,I,x=a; m=(I>=0)&(Z>Z0); out[m]+=np.minimum(x[m],.03)*1.6
        return out
_Q=None
def picture(W=270,H=480,**k):
    """the present stage as a linear picture"""
    global _Q
    _Q=_Q or Quick(); return _Q.picture(W,H,**k)
