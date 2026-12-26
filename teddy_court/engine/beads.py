"""beads.py - where the bear's two glass eyes lie in the picture (centre, radius in pixels of 1080x1920), how far out of focus they are, and where the lamp of the scene mirrors itself in them; needed by retouch.py.
   python beads.py SHOT LAST_POSE [LAMP]   writes the numbers into beads.json (LAMP: the name of the lamp that is mirrored, 'spot' if left out)"""
import sys,json
from shoot import *
from mathutils import Vector
W,H=1080,1920
def look(s,B,eyes='RL'):
    bpy.context.view_layer.update(); c=s.cam.o; M=np.array(c.matrix_world.inverted()); E=np.array(c.matrix_world)[:3,3]; f=(W/2)/math.tan(c.data.angle/2) if c.data.sensor_fit!='VERTICAL' else (H/2)/math.tan(c.data.angle/2); out={}
    px=lambda p:(lambda q:(W/2+f*q[0]/-q[2],H/2-f*q[1]/-q[2],-q[2]))(M[:3,:3]@np.asarray(p,float)+M[:3,3])
    d=c.data.dof; foc=d.focus_distance; lens=c.data.lens*1e-3
    for e in eyes:
        m=np.array(B.j['eye'+e].matrix_world); C=m[:3,3]; r=.0105*np.linalg.norm(m[:3,0]); x,y,z=px(C); R=f*r/z; coc=abs(z-foc)/z*(lens/d.aperture_fstop)/foc*f if d.use_dof else 0.; G={}
        for l in lamps():
            P=np.array(l.matrix_world)[:3,3]; n=(E-C)/np.linalg.norm(E-C)
            for _ in range(40): p=C+r*n; a=(P-p)/np.linalg.norm(P-p); b=(E-p)/np.linalg.norm(E-p); n=(a+b)/np.linalg.norm(a+b)
            p=C+r*n; vis=float(n@(E-p)/np.linalg.norm(E-p)); g=px(p); G[l.name]=(round(float(g[0]),1),round(float(g[1]),1),round(float(vis),2))
        out[e]=dict(x=round(float(x),1),y=round(float(y),1),r=round(float(R),1),blur=round(float(coc),1),z=round(float(z),4),lamps=G)
    return out
if __name__=='__main__':
    n,last=sys.argv[1],int(sys.argv[2]); lamp=sys.argv[3] if len(sys.argv)>3 else 'spot'; s=setup(n,108,192,None,1); o={}
    for i in range(last+1): s.act(i/FPS); o[str(i)]={e:dict({k:v[k] for k in ('x','y','r','blur')},spot=v['lamps'][lamp][:2]) for e,v in look(s,getattr(s,'B',None) or s.N.bear).items()}
    f='beads.json'; J=json.load(open(f)) if os.path.exists(f) else {}; J[n]=o; json.dump(J,open(f,'w'),separators=(',',':')); print(n,len(o))
