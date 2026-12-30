"""solo.py - only the boat, without any world: 48 pictures (one stroke) with transparency. For the outline "this stays", and for the end card.
    build/solo/<00..47>.png  (BGRA, not premultiplied, 1920x1080)"""
from worlds import *
class solo(World):
    kind='none'; sun=(47,24); suncol='#ffe3c2'; sunk=3.4; half=8; grade=dict(exposure=.15,bloom=0.,sat=1.1)
    def sky(s,D): z=np.clip(D[...,2:],-1,1); d=np.array(s.dir); c=np.clip((D*d).sum(-1),0,1)[...,None]; return np.array([.30,.33,.40])*(.55+.45*z)+c**6*np.array([.7,.5,.3])
def one(w,i):
    w.B.stroke(i/FPS); p=photo(seed=300+i); a=np.clip(p['a'],0,1); x=p['rgb']/np.maximum(a,.02)[...,None]; return np.dstack([D.tone(x.astype(np.float32),**w.grade),(a*255+.5).astype(np.uint8)])
if __name__=='__main__':
    o=BUILD+'/solo'; os.makedirs(o,exist_ok=True); w=solo(1.,6,clear=True)
    for i in range(48):
        f=f'{o}/{i:02d}.png'
        if not os.path.exists(f): cv2.imwrite(f,one(w,i))
