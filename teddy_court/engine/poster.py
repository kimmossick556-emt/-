"""poster.py - the thumbnail: the accused in the light, the prosecutor over his shoulder, exhibit one on its thread, the sewn title above.
   python poster.py quick OUT.jpg | python poster.py film OUT.jpg [width height samples] | python poster.py wide OUT.jpg [samples] (1920 x 1080)"""
import sys,os; import shoot as SH
for n in ('thumb','wide'): SH.DUR[n]=1.; SH.CUE[n]={}
from stage import *; from scenes_d import saur
class thumb(Shot):
    grade=dict(exposure=.85,bloom=.18)
    def build(s):
        import props; s.N=N=Night(1); N.front(hand=(.10,.95,1.70)); N.C.hide('gallery','chairs','left','right','crate',solid=True); N.stool.scale=(0,0,0); N.beam(at=(0,.02,.20),r=.24,hand=(.10,.95,1.70),k=1.1,air=2.2); B=s.B=N.bear; B.pose(head=(-9,0,5),armL=(0,-10,0),armR=(0,10,0))
        s.D=D=saur(loc=(.205,-.17,.03),rot=(0,0,204),scale=1.14); D.pose(spine=(8,0,0),neck=(6,0,-4),head=(9,0,-12),jaw=(16,0,0)); D.face(lids=.18,frown=.95,tilt=9); D.look(tuple(B.j['head'].matrix_world.translation+Vector((0,.0,.06)))); D.point('L',(.02,-.04,.33),amount=1.); D.point('R',(.42,.25,.42),amount=.9,curl=0.)
        s.E=E=props.bag(loc=(-.205,-.03,.87),rot=(0,0,180),drop=.33); E.peg.root.scale=(0,0,0); E.pose(spin=(0,0,16),swing=(0,3,0))
        s.l=[lamp('SPOT',(.75,.70,.95),(.20,-.20,.42),34.,'#e6ecff',.08,30,.8),lamp('SPOT',(-.55,.95,.75),(-.215,-.02,.45),16.,WHITE,.04,26,.8),lamp('AREA',(.75,-.75,.75),(.2,-.2,.35),9.,'#a9bdff',.2),lamp('AREA',(-.8,-.55,.70),(-.1,0,.3),7.,'#a9bdff',.2)]; [setattr(o,'visible_camera',False) for o in s.l]
        s.cam.look((.02,1.30,.22),(.014,0,.312),25.6,5.,(0,.05,.3))
    def act(s,t): ...
def compose(im):
    """im: 1080 x 1920 BGR -> with the sewn title"""
    import post; x=post.label(im[...,::-1].copy(),dict(name='title',t0=-9.,t1=99.,x=.5,y=.165,w=.80,rot=-1.5),0.); return post.finish(x,3,.30,1.2)[...,::-1]
class wide(thumb):
    """the same three in a wide picture, for places that want one: they stand on the right, the title has the left half"""
    def build(s): super().build(); s.cam.look((.02,1.30,.22),(.234,0,.241),45.8,5.,(0,.05,.3))
def compose_wide(im):
    import post; h,w=im.shape[:2]; g=post.sprite('title'); k=.42*w/g.shape[1]; M=np.float32([[k,0,.235*w-k*g.shape[1]/2],[0,k,.50*h-k*g.shape[0]/2]]); z=cv2.warpAffine(g,M,(w,h),flags=cv2.INTER_AREA,borderValue=(0,0,0,0)); sh=cv2.GaussianBlur(cv2.warpAffine(z[...,3],np.float32([[1,0,10],[0,1,20]]),(w,h)),(0,0),15); x=im[...,::-1].astype(np.float32)/255; x*=(1-.55*sh)[...,None]; x=x*(1-z[...,3:])+z[...,:3]*z[...,3:]
    yy,xx=np.mgrid[0:h,0:w]; v=np.clip(((xx/w-.5)/.66)**2+((yy/h-.5)/.70)**2,0,2.)*.18; n=cv2.GaussianBlur(np.random.default_rng(3).standard_normal((h,w)).astype(np.float32),(0,0),.75)*1.5/255; return (np.clip(x*(1-v)[...,None]+n[...,None],0,1)*255+.5).astype(np.uint8)[...,::-1]
if __name__=='__main__' and sys.argv[1]=='wide':
    out=sys.argv[2]; half=int(sys.argv[3]) if len(sys.argv)>3 else 14; w,h=(1920,1080) if half>1 else (960,540); scene(w,h,half,bounces=3,threads=0); raw_setup(half); s=wide(); s.cam=Cam(); s.build(); SH.ready(); p=SH.photo(f'{CACHE}/poster_wide'); x=SH.D.clean(SH.D.load(p[0]),SH.D.load(p[1])); np.save(f'{CACHE}/poster_wide.npy',x.astype(np.float16)); cv2.imwrite(out,compose_wide(cv2.resize(SH.tone(x,s.grade),(1920,1080),interpolation=cv2.INTER_CUBIC)),[1,95]); print(out)
elif __name__=='__main__':
    m,out=sys.argv[1:3]; W,H,half=[int(x) for x in sys.argv[3:6]] if len(sys.argv)>5 else (1080,1920,14); w,h=(540,960) if m=='quick' else (W,H); scene(w,h,1 if m=='quick' else half,bounces=3,threads=0); raw_setup(1 if m=='quick' else half); s=thumb(); s.cam=Cam(); s.build(); SH.ready()
    if m=='quick': import quick; im=SH.tone(quick.picture(w,h),s.grade)
    else: p=SH.photo(f'{CACHE}/poster'); x=SH.D.clean(SH.D.load(p[0]),SH.D.load(p[1])); np.save(f'{CACHE}/poster.npy',x.astype(np.float16)); im=SH.tone(x,s.grade)      # kept, so that the brightness can be changed later
    cv2.imwrite(out,compose(cv2.resize(im,(1080,1920),interpolation=cv2.INTER_CUBIC)),[1,95]); print(out)
