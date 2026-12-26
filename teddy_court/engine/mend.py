"""mend.py - takes single photographs of a finished shot again, or only a piece of them, and puts them in the place of the old ones. For small corrections of the scene that leave everything outside the piece as it was.
   python mend.py SHOT STEP[-STEP][,STEP...] [x0 y0 x1 y1]      steps: 12 per second from 0; the piece in pixels of 1080x1920. Steps that show the same photograph are replaced together
   The old list of photographs stays as build/shots/lo/SHOT.before.json, the old photographs stay where they are."""
import sys; A=sys.argv[1:]; sys.argv=['shoot.py']
from shoot import *
def steps(t): return sorted({i for q in t.split(',') for i in range(int(q.split('-')[0]),int(q.split('-')[-1])+1)})
def mend(name,S,box=None,W=1080,H=1920,e=22):
    f=f'{OUT}/lo/{name}.json'; J=json.load(open(f)); K=J['keys']; b0=f'{OUT}/lo/{name}.before.json'
    if not os.path.exists(b0): json.dump(J,open(b0,'w'))
    s=setup(name,W,H,None,0); tmp=f'{CACHE}/me{os.getpid()}'; d=f'{OUT}/hi/{name}'; new={}; t0=time.time(); b=None if box is None else (box[0]/W,box[2]/W,1-box[3]/H,1-box[1]/H)
    first={}; [first.setdefault(K[i],i) for i in S]      # one photograph for every pose, at the first step that is asked for
    for i in range(max(S)+1):
        s.act(i/FPS); q=K[i]
        if first.get(q)!=i: ready(); ready(); continue
        x=photo(tmp,box=b); x=D.clean(D.load(x[0]),D.load(x[1]),**D.FIRST)
        if box is not None:
            x0,y0,x1,y1=box; y=unstow(f'{d}/{q}.exr'); hh,ww=x.shape[:2]; m=np.zeros((hh,ww),np.float32); m[(e if y0>0 else 0):hh-(e if y1<H else 0),(e if x0>0 else 0):ww-(e if x1<W else 0)]=1; m=cv2.GaussianBlur(m,(0,0),e/3.)[...,None]; Y0=H-round(b[2]*H)-hh; X0=round(b[0]*W); y[Y0:Y0+hh,X0:X0+ww]+=(x-y[Y0:Y0+hh,X0:X0+ww])*m; x=y
        n='m'+hashlib.sha1(f'{name} {i} {box} {sign()}'.encode()).hexdigest()[:13]; stow(f'{d}/{n}.exr',x); im=tone(x.astype(np.float32),s.grade); save(f'{d}/{n}.jpg',im,97); save(f'{OUT}/lo/{name}/{n}.jpg',cv2.resize(im,(234,416),interpolation=cv2.INTER_AREA),95); new[q]=n; print(f'{name} {i}: {q} -> {n}',flush=True)
    J=json.load(open(f)); J['keys']=[new.get(q,q) for q in J['keys']]; json.dump(J,open(f,'w')); [os.remove(q) for q in glob.glob(tmp+'*')]; print(f'{name}: {len(new)} photographs replaced, {time.time()-t0:.0f} s')
if __name__=='__main__': mend(A[0],steps(A[1]),[int(v) for v in A[2:6]] if len(A)>=6 else None)
