"""labels.py - everything written is sewn: name labels, title, the last label. The letters are embroidered stitch by stitch.
   embroider(rows, font, h, ...)     letters of thread lying in the x-z plane, facing -Y
   nametag(text)                     cotton tape with a name, hanging on a thread
   title()                           the title of the film as a patch
   care_label(rows)                  the woven label in the last picture
   python labels.py                  photographs all of them with a transparent ground -> build/labels/*.png"""
import sys,json
from felt import *; from court import strands,dashes,grid
from PIL import Image,ImageDraw,ImageFont
FD=HERE+'/fonts/'; SERIF=FD+'noto-serif-kr-900.ttf'; HAND=FD+'hi-melody-400.ttf'; PLAIN=FD+'gowun-dodum-400.ttf'
def silk(color,vary=.30,rough=.42):
    """embroidery thread: a little shiny, no two threads the same"""
    k_=('silk',lin(color),vary,rough)
    import felt
    if k_ not in felt._M:
        m=bpy.data.materials.new('silk'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; h=n.new('ShaderNodeHairInfo'); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; l.new(h.outputs['Random'],q.inputs[0]); q.inputs[1].default_value=vary; q.inputs[2].default_value=1-vary*.5; v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; v.inputs[0].default_value=lin(color); l.new(q.outputs[0],v.inputs['Scale']); l.new(v.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.35; b.inputs['Sheen Weight'].default_value=.25; felt._M[k_]=m
    return felt._M[k_]
def raster(rows,font,h,px=14.,lead=1.18,space=0.,bold=0.):
    """text -> mask with px pixels per millimetre; h: height of a syllable in mm. returns mask, centre"""
    f=ImageFont.truetype(font,int(h*px*1.12)); W=[sum(f.getlength(c)+space*px for c in r)-space*px for r in rows]; w=int(max(W)+4*px*2); H=int(len(rows)*h*lead*px+h*px*.5); im=Image.new('L',(w,H),0); d=ImageDraw.Draw(im)
    for i,r in enumerate(rows):
        x=(w-W[i])/2
        for c in r: d.text((x,i*h*lead*px),c,font=f,fill=255,stroke_width=int(bold*px),stroke_fill=255); x+=f.getlength(c)+space*px
    a=np.asarray(im)>127; ys,xs=np.where(a); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]; return np.pad(a,int(px))
def stitches(mask,px,pitch=.40,angle=58.,longest=6.5,r=.24,lift=.34,seed=0):
    """satin stitch: parallel threads from edge to edge. returns curves in mm (n,6,3): x right, y up, z out of the cloth"""
    q=rng('stitch',seed,mask.shape); h,w=mask.shape; a=math.radians(angle); D=np.array([math.cos(a),math.sin(a)]); N_=np.array([-D[1],D[0]]); c=np.array([w/2,h/2]); R=math.hypot(w,h)/2; O=[]; step=pitch*px; n=int(2*R/step); s=np.arange(-R,R,1.)
    for i in range(n):
        o=-R+(i+.5)*step; P=c+N_*o+D*s[:,None]; X=np.clip(P[:,0].round().astype(int),0,w-1); Y=np.clip(P[:,1].round().astype(int),0,h-1); ok=mask[Y,X]&(P[:,0]>=0)&(P[:,0]<w)&(P[:,1]>=0)&(P[:,1]<h); e=np.flatnonzero(np.diff(np.concatenate([[0],ok.view(np.int8),[0]])))
        for u,v in zip(e[::2],e[1::2]):
            L=(v-u)/px
            if L<.35: continue
            m=max(1,int(math.ceil(L/longest))); cut=np.linspace(0,L,m+1); 
            if m>1: cut[1:-1]+=q.uniform(-.28,.28,m-1)*longest+(i%3-1)*longest*.22; cut=np.clip(np.sort(cut),0,L)
            for g,k_ in zip(cut[:-1],cut[1:]):
                if k_-g<.3: continue
                g_=g-q.uniform(.02,.16)-.08; k2=k_+q.uniform(.02,.16)+.08; t=np.linspace(0,1,6); d=g_+(k2-g_)*t; z=lift*np.minimum(1,2.6*np.minimum(t,1-t)*2)**.7*min(1.,(k2-g_)/2.)+r*.55; z[0]=z[-1]=-r; wob=np.sin(t*np.pi)*q.normal(0,.035); Q=(c+N_*(o+wob[:,None]*px)+D*(u-R+0*0+0)*0+D*((s[0]+u)+d*px)[:,None]); O.append(np.stack([(Q[:,0]-w/2)/px,(h/2-Q[:,1])/px,z+q.normal(0,.03)],1))
    return np.array(O)
def embroider(rows,font=SERIF,h=30.,color='#f3e6c8',parent=None,pitch=.40,r=.24,angle=58.,lift=.34,space=0.,bold=0.,lead=1.18,seed=0,scale=1.,ground=None):
    """letters of thread in the x-z plane, facing -Y, centred at the parent. h: height of a syllable in mm, ground: function (x,z) -> y of the cloth below. returns (object, width, height in metres)"""
    px=14. if h<60 else 7.; M=raster(rows,font,h,px,lead,space,bold); S=stitches(M,px,pitch,angle,r=r,lift=lift,seed=seed)*.001*scale; C=np.stack([S[...,0],-S[...,2],S[...,1]],-1); C[...,1]+=ground(C[...,0],C[...,2]) if ground else 0.; rad=np.array([.75,1,1,1,1,.75])*r*.001*scale; o=strands('letters',C,rad,silk(color),parent); return o,M.shape[1]/px*.001*scale,M.shape[0]/px*.001*scale,M,px
def waves_(wave=.0016,seed=1): q=rng('tape',seed); a,b,c,d=q.uniform(0,6.28,4); return lambda X,Z:wave*(np.sin(X*42+a)+.6*np.sin(X*23+Z*60+b)+.5*np.sin(Z*75+c))
def tape(w,h,color='#e4d6b6',parent=None,wave=.0016,seed=1,hem='#8a6a4a',kind='cloth',scale=22.,thick=.0011):
    """a piece of cotton tape, w x h metres, edges folded and sewn, facing -Y"""
    n,m=int(w/.0025)+2,int(h/.0025)+2; x=np.linspace(-w/2,w/2,n); z=np.linspace(-h/2,h/2,m); X,Z=np.meshgrid(x,z,indexing='ij'); f=waves_(wave,seed); d=rng('tape',seed).uniform(0,6.28,4)[3]; Y=f(X,Z); e=.0016; X2=X+e*np.sin(Z*160+d)*(np.abs(X)>w/2-.004)*.35
    o=mesh('tape',np.stack([X2,Y,Z],-1).reshape(-1,3),grid(n,m),mat(kind,color,scale=scale,bump=.5,tone=.18),parent); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=thick; s.offset=1.
    k_=.0055; P=[(-w/2+k_,-h/2+k_),(w/2-k_,-h/2+k_),(w/2-k_,h/2-k_),(-w/2+k_,h/2-k_),(-w/2+k_,-h/2+k_)]; T=[]
    for (x0,z0),(x1,z1) in zip(P[:-1],P[1:]): t=np.linspace(0,1,60); xx=x0+(x1-x0)*t; zz=z0+(z1-z0)*t; T.append(dashes(np.stack([xx,f(xx,zz)-.0004,zz],1),np.tile([0,-1.,0],(60,1)),.0062,.0039,.0006,seed=len(T)+seed))
    strands('hem',np.concatenate(T),.00034,silk(hem),parent); return o,f
def nametag(text,color='#1d1712',tape_='#e6d9ba',parent=None,h=27.,font=SERIF):
    """the name of somebody in court. returns the joint; hangs on two threads"""
    j=joint(parent,name='tag'); L=joint(j,(0,-.0002,0),name='l'); o,w,hh,_,_=embroider([text],font,h,color,L,space=1.2,seed=len(text),ground=waves_()); W,H=w+.030,hh+.024; tape(W,H,tape_,j)
    for s in(-1,1): P=[(s*(W/2-.012),-.001,H/2-.007),(s*(W/2-.014),-.0035,H/2+.002),(s*W*.30,-.002,H/2+.050),(0,0,H/2+.115)]; thread('string',bez(P,40),.0006,mat('wool','#efe6d0',scale=30.),j)
    thread('string',[(0,0,H/2+.113),(0,0,H/2+.9)],.0007,mat('wool','#efe6d0',scale=30.),j); ball('knot',.0021,mat('wool','#efe6d0',scale=30.),j,(0,0,H/2+.114),seg=14); j['w'],j['h']=W,H; return j
def hung(j,W,H):
    """the two threads on which a label hangs"""
    for s_ in(-1,1): P=[(s_*(W/2-.012),-.001,H/2-.007),(s_*(W/2-.014),-.0035,H/2+.002),(s_*W*.30,-.002,H/2+.050),(0,0,H/2+.115)]; thread('string',bez(P,40),.0006,mat('wool','#efe6d0',scale=30.),j)
    thread('string',[(0,0,H/2+.113),(0,0,H/2+.9)],.0007,mat('wool','#efe6d0',scale=30.),j); ball('knot',.0021,mat('wool','#efe6d0',scale=30.),j,(0,0,H/2+.114),seg=14); j['w'],j['h']=W,H; return j
def episode(n,title,font=SERIF,h=27.,color='#f6ead0',tape_='#a5302a',first=None):
    """the mark of an episode: number and title in light thread on a red ribbon (all the other labels are light), a sewn line between them"""
    j=joint(None,name='tag'); L=joint(j,(0,-.0002,0),name='l'); f=waves_(); k=1.2 if font==HAND else 1.; b=.45 if font==HAND else 0.; size=lambda t:(lambda M:(M.shape[1]/14e3,M.shape[0]/14e3))(raster([t],font,h*k,14.,1.18,1.2,b)); first=first or f'{n}화'; (w1,h1),(w2,h2)=size(first),size(title); gap=.021; W,H=w1+gap+w2+.032,max(h1,h2)+.024; tape(W,H,tape_,j,hem='#e9cfa0')
    for t,x in ((first,-W/2+.016+w1/2),(title,W/2-.016-w2/2)): embroider([t],font,h*k,color,L,space=1.2,seed=n,bold=b,ground=lambda X,Z,x=x:f(X+x,Z))[0].location.x=x
    zz=np.linspace(-H/2+.014,H/2-.014,60); xx=np.full(60,-W/2+.016+w1+gap/2); strands('line',dashes(np.stack([xx,f(xx,zz)-.0004,zz],1),np.tile([0,-1.,0],(60,1)),.0074,.0046,.0006,seed=5),.00045,silk('#e9cfa0'),j); hung(j,W,H); j['top']=.24; return j
def seat(name=None,color='#1d1712',tape_='#e6d9ba',h=27.,word='변호사',line=.066):
    """the name label of the empty chair: `lawyer`, and behind it nothing but a sewn line. Later a child writes a name on the line. word, line: other forms that have not been filled in yet"""
    j=joint(None,name='tag'); L=joint(j,(0,-.0002,0),name='l'); f=waves_(); size=lambda t,font,h,sp,bold=0.:(lambda M:(M.shape[1]/14e3,M.shape[0]/14e3))(raster([t],font,h,14.,1.18,sp,bold)); w,hh=size(word,SERIF,h,1.2); gap,wn=.013,line; W,H=w+gap+wn+.030,hh+.024; xc=-W/2+.015+w/2; xn=xc+w/2+gap+wn/2; tape(W,H,tape_,j)
    embroider([word],SERIF,h,color,L,space=1.2,seed=3,ground=lambda X,Z:f(X+xc,Z))[0].location.x=xc      # the cloth has waves: the letters lie on it where they stand, not where they were made
    t=np.linspace(0,1,60); xx=xn-wn/2+wn*t; zz=np.full(60,-hh/2-.001); strands('line',dashes(np.stack([xx,f(xx,zz)-.0004,zz],1),np.tile([0,-1.,0],(60,1)),.0074,.0046,.0006,seed=5),.00045,silk(color),j)
    if name: q=embroider([name],HAND,h*1.16,'#b3312a',L,pitch=.36,space=.6,seed=9,bold=.25,ground=lambda X,Z:f(X+xn,Z+.0015))[0]; q.location.x=xn; q.location.z=.0015
    for s_ in(-1,1): P=[(s_*(W/2-.012),-.001,H/2-.007),(s_*(W/2-.014),-.0035,H/2+.002),(s_*W*.30,-.002,H/2+.050),(0,0,H/2+.115)]; thread('string',bez(P,40),.0006,mat('wool','#efe6d0',scale=30.),j)
    thread('string',[(0,0,H/2+.113),(0,0,H/2+.9)],.0007,mat('wool','#efe6d0',scale=30.),j); ball('knot',.0021,mat('wool','#efe6d0',scale=30.),j,(0,0,H/2+.114),seg=14); j['w'],j['h']=W,H; return j
def title(rows=('피고인','곰돌이'),parent=None,h=100.,color='#f5e8cc',back='#17120f'):
    """the title: big satin letters on a patch of dark felt that follows them"""
    j=joint(parent,name='title'); L=joint(j,(0,-.004,0),name='l'); o,w,hh,M,px=embroider(list(rows),SERIF,h,color,L,pitch=.95,r=.60,angle=62.,lift=1.15,space=5.,lead=1.10,bold=.6)
    # patch: the letters, 6.5 mm wider, rounded
    q=.5; m=cv2.resize(np.pad(M,int(14*px)).astype(np.uint8)*255,None,fx=1/(px*q),fy=1/(px*q),interpolation=cv2.INTER_AREA); d=cv2.GaussianBlur(cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(13/q)|1,)*2)),(0,0),2.2/q); inside=d>110; hz=np.minimum(cv2.distanceTransform(inside.astype(np.uint8),cv2.DIST_L2,5)*q,3.); hz=3*np.sqrt(np.clip(1-(1-hz/3)**2,0,1)); H_,W_=d.shape; I=-np.ones(d.shape,int); I[inside]=np.arange(inside.sum()); Y,X=np.where(inside); V=np.stack([(X-W_/2)*q*.001,-(hz[inside]*.001)+.0035,(H_/2-Y)*q*.001],1); a=I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]; F=np.stack([x.ravel() for x in a],1); F=F[(F>=0).all(1)]; p=mesh('patch',V,F[:,::-1],mat('wool',back,scale=9.),j); fluff(p,60000,.0042,.00016,mix(back,'#4a3a2e',.25),3,spread=.8,curl=1.); j['w'],j['h']=W_*q*.001,H_*q*.001; return j
def care_label(rows=('이 영상은','생성형 AI 기반으로','만들어졌습니다'),parent=None,h=11.5,color='#2a241f',ribbon='#f1ead9'):
    """the woven label that is sewn into the sock: the sentence that the contest demands"""
    j=joint(parent,name='care'); L=joint(j,(0,-.0002,0),name='l'); o,w,hh,_,_=embroider(list(rows),PLAIN,h,color,L,pitch=.27,r=.165,angle=64.,lift=.16,space=.35,bold=.30,lead=1.34,ground=waves_(.0007)); W,H=w+.020,hh+.022; tape(W,H,ribbon,j,wave=.0007,hem='#b9ab90',scale=40.,thick=.0008); j['w'],j['h']=W,H; return j
def picture(build,name,W=1100,half=24,margin=1.06,power=1.):
    """photograph something flat with transparent ground (middle.json: where the middle of the label lies in the photograph; above it a piece of its thread may belong to it)"""
    import develop as D; from look import slot
    scene(W,W,half,threads=2); raw_setup(half); s=bpy.context.scene; j=build(); w,h=j['w']*margin,j['h']*margin; top=j.get('top',0.); H=int(W*(h+top)/w); s.render.resolution_y=H; s.render.film_transparent=True; world('#8f9099',.35); lamp('AREA',(-.9,-1.1,1.3),(0,0,0),55*power,'#fff4e4',.35); lamp('AREA',(.9,-.8,-.2),(0,0,0),6*power,'#c9d6ff',.8); c=Cam(); c.look((0,-2.6,top/2),(0,0,top/2),2*math.degrees(math.atan(w/2/2.6)),None)
    with slot(): p=raw(f'{CACHE}/lab{os.getpid()}')
    a,b=D.load(p[0]),D.load(p[1]); import OpenEXR; al=[]
    for q in p:
        with OpenEXR.File(q,separate_channels=True) as f: ch={k_:np.array(v.pixels,np.float32) for P_ in f.parts for k_,v in P_.channels.items()}; al.append(next(v for k_,v in ch.items() if k_.endswith('Combined.A')))
        os.remove(q)
    al=np.clip((al[0]+al[1])/2,0,1); x=D.film(D.clean(a,b,k=.35)/np.maximum(al,.02)[...,None].clip(0,1)); os.makedirs(CACHE+'/labels',exist_ok=True); out=np.concatenate([x[...,::-1],al[...,None]],-1); cv2.imwrite(f'{CACHE}/labels/{name}.png',(np.clip(out,0,1)*255+.5).astype(np.uint8)); f=f'{CACHE}/labels/middle.json'; A=json.load(open(f)) if os.path.exists(f) else {}; A[name]=[W/2,(top+h/2)*W/w]; json.dump(A,open(f,'w')); print(name,out.shape,flush=True)
def tag_with_string(text):
    j=nametag(text); j['top']=.0; return j
ALL=dict(charge=lambda:seat(word='죄명',line=.098),ev2=lambda:nametag('증거물 2호'),bear=lambda:nametag('피고인 곰돌이'),dino=lambda:nametag('검사 공룡'),rabbit=lambda:nametag('증인 토끼'),dad=lambda:nametag('피고인 아빠'),mom=lambda:nametag('검사 엄마'),seat=seat,seat2=lambda:seat('아빠'),title=title,care=care_label,e1=lambda:episode(1,'증거'),e2=lambda:episode(2,'증인'),e3=lambda:episode(3,'판결',HAND),e4=lambda:episode(4,'이의',HAND),e5=lambda:episode(5,'예고',HAND,first='다음 화'))      # e1..e4: the episodes; when the masks have fallen they are written by a child. e5: the morning is the preview of the next episode
if __name__=='__main__':
    for n in (sys.argv[1:] or ALL): picture(ALL[n],n,**(dict(W=900,half=16) if n[0]=='e' else {}))
