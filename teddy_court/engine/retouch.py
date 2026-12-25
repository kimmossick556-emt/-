"""retouch.py - small flaws are painted out of finished photographs (only darker or lighter, nothing is invented). Every spot is applied once; the list is written into the folder of the shot.
   python retouch.py [SHOT ...]"""
import os,sys,json,numpy as np,cv2
from shoot import OUT,find,tone,stow,unstow,save
#   shot: [(first pose, last pose, x0, y0, x1, y1 in pixels of 1080x1920, factor for the light, softness of the edge)]
SPOTS=dict(
    stop=[(11,20,379,785,429,941,.03,3.)],      # inside the wig of the faceless judge: an ear and a hair-slide caught the light
)
def paint(name):
    f=next(p for p in (f'{OUT}/{q}/{name}.json' for q in ('lo','quick')) if os.path.exists(p)); K=json.load(open(f))['keys']; d=f'{OUT}/hi/{name}'; log=d+'/retouched.json'; done=json.load(open(log)) if os.path.exists(log) else []; g=find(name).grade; todo={}
    for a,b,*spot in SPOTS.get(name,[]):
        for q in dict.fromkeys(K[a:b+1]):
            if [q,spot] not in done: todo.setdefault(q,[]).append(spot)
    for q,L in todo.items():
        x=unstow(f'{d}/{q}.exr')
        for spot in L:
            x0,y0,x1,y1,k,e=spot; m=np.zeros(x.shape[:2],np.float32); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),e)[...,None]; x=x*(1+(k-1)*m); done.append([q,spot])
        stow(f'{d}/{q}.exr',x); save(f'{d}/{q}.jpg',tone(x.astype(np.float32),g),97)
    json.dump(done,open(log,'w')); print(name,len(todo),'pictures retouched')
if __name__=='__main__': [paint(n) for n in (sys.argv[1:] or SPOTS)]
