"""deck.py - the view from above: the clouds are laid over the finished picture of the boat, and here and there they came through its planks. This takes the inside of the boat once more, without clouds.
    deck.py [first last]  -> build/deck/<film frame>.npz (light inside the rim, how much of each pixel belongs to it, place in the picture); retouch.deck lays it into the picture"""
from kit import *; import boat,far,timeline as TL; OUT=BUILD+'/deck'
def rim(B,cam,W,H):
    """the outer edge of the rim of the boat in the picture"""
    u=np.linspace(0,1,64); x,wb,wt,zb,zt=boat.hull()(u); X=x+.10*np.clip((u-.9)/.1,0,1)-.12*np.clip((.1-u)/.1,0,1); P=[np.stack([X,g*(wt+.040),zt+.02],1) for g in (1,-1)]; P=np.concatenate([P[0],P[1][::-1]]); M=np.array(B.b.matrix_world); P=P@M[:3,:3].T+M[:3,3]; d=P-np.array(cam['eye']); z=d@np.array(cam['fwd']); return np.stack([(d@np.array(cam['right'])/z/cam['tx']*.5+.5)*W,(.5-d@np.array(cam['up'])/z/cam['ty']*.5)*H],1)
def keep(X,f):
    t=f/FPS; X.B.stroke(t); X.act(t); bpy.context.view_layer.update(); P=rim(X.B,X.c.air(X.W,X.H),X.W,X.H); x0,x1,y0,y1=int(P[:,0].min())-14,int(P[:,0].max())+15,int(P[:,1].min())-14,int(P[:,1].max())+15; e=.01; p=photo(seed=1+f,box=((x0+e)/X.W,(x1+e)/X.W,1-(y1-e)/X.H,1-(y0-e)/X.H)); h,w=p['a'].shape
    m=np.zeros((h*4,w*4),np.uint8); cv2.fillPoly(m,[np.int32(np.round((P-[x0,y0])*4*16-8))],255,cv2.LINE_AA,4); m=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255*(p['a']>.98); os.makedirs(OUT,exist_ok=True); np.savez(f'{OUT}/{f:05d}.npz',rgb=p['rgb'].astype(np.float16),m=(m*255+.5).astype(np.uint8),box=np.array([x0,x0+w,y0,y0+h]))
if __name__=='__main__':
    a=[int(q) for q in sys.argv[1:]]; F=TL.frames('C7'); F=[f for f in range(a[0] if a else F[0],(a[1] if a else F[-1])+1) if not os.path.exists(f'{OUT}/{f:05d}.npz')]
    if F:
        X=far.above(1.)
        for f in F: t0=time.time(); keep(X,f); print('deck',f,round(time.time()-t0,1),flush=True)
