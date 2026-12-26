"""mend.py - takes single photographs of a finished shot again, or only a piece of them, and puts them in the place of the old ones. For small corrections of the scene that leave everything else as it was.
   python mend.py SHOT GROUP [GROUP ...]      GROUP = steps[:x0,y0,x1,y1]     steps: 12 per second from 0, e.g. 5 or 34-36 or 52,53,83; the piece in pixels of 1080x1920; the last group that names a step counts
   python mend.py SHOT 4=3                    step 4 shows the photograph of step 3
   Steps that showed the same photograph keep sharing one. The list as it was before stays as build/shots/lo/SHOT.before.json, the old photographs stay where they are."""
import sys; A=sys.argv[1:]; sys.argv=['shoot.py']
from shoot import *
def steps(t): return [i for q in t.split(',') for i in range(int(q.split('-')[0]),int(q.split('-')[-1])+1)]
def paste(y,x,b,W,H,e=22):
    """the piece x, photographed with the border b, into the picture y; soft at the edges that lie inside the picture"""
    hh,ww=x.shape[:2]; X,Y,*wh=cut_at(b,W,H); assert wh==[ww,hh],(b,wh,ww,hh); m=np.zeros((hh,ww),np.float32); m[(e if Y>0 else 0):hh-(e if Y+hh<H else 0),(e if X>0 else 0):ww-(e if X+ww<W else 0)]=1; m=cv2.GaussianBlur(m,(0,0),e/3.)[...,None]; y[Y:Y+hh,X:X+ww]+=(x-y[Y:Y+hh,X:X+ww])*m; return y
def mend(name,G,W=1080,H=1920):
    f=f'{OUT}/lo/{name}.json'; J=json.load(open(f)); K=J['keys']; b0=f'{OUT}/lo/{name}.before.json'; d=f'{OUT}/hi/{name}'; todo={}; new={}
    if not os.path.exists(b0): json.dump(J,open(b0,'w'))
    for g in G:
        if '=' in g: a,b=map(int,g.split('=')); K[a]=K[b]; print(f'{name}: step {a} shows the photograph of step {b}'); continue
        t,_,b=g.partition(':'); [todo.__setitem__(i,[int(v) for v in b.split(',')] if b else None) for i in steps(t)]
    if todo:
        s=setup(name,W,H,None,0); tmp=f'{CACHE}/me{os.getpid()}'; t0=time.time(); n_=0
        for i in range(max(todo)+1):
            s.act(i/FPS); q=K[i]; box=todo.get(i); sg=sign()
            if i not in todo or (q,sg,str(box)) in new: 
                if i in todo: K[i]=new[q,sg,str(box)]
                ready(); ready(); continue
            b=None if box is None else (box[0]/W,box[2]/W,1-box[3]/H,1-box[1]/H); x=photo(tmp,box=b); x=D.clean(D.load(x[0]),D.load(x[1]),**D.FIRST)
            if b: x=paste(unstow(f'{d}/{q}.exr'),x,b,W,H)
            n='m'+hashlib.sha1(f'{name} {i} {box} {sg}'.encode()).hexdigest()[:13]; stow(f'{d}/{n}.exr',x); im=tone(x.astype(np.float32),s.grade); save(f'{d}/{n}.jpg',im,97); save(f'{OUT}/lo/{name}/{n}.jpg',cv2.resize(im,(234,416),interpolation=cv2.INTER_AREA),95); new[q,sg,str(box)]=n; K[i]=n; n_+=1; print(f'{name} step {i}: {q} -> {n}  {time.time()-t0:.0f} s',flush=True)
        [os.remove(q) for q in glob.glob(tmp+'*')]; print(f'{name}: {n_} photographs replaced')
    json.dump(J,open(f,'w'))
if __name__=='__main__': mend(A[0],A[1:])
