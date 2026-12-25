"""making.py - one sheet that shows how a picture of the drama comes about: code, sewing pattern of wire, light, the finished picture.
   python making.py views SHOT t       puts the stage up and takes the wire picture and the light test  -> build/making/{wire,light}.png
   python making.py sheet OUT.jpg SHOT t       builds the sheet; the last panel is the frame of the film (post.py still, quality hi)"""
import os,sys,re,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=ROOT+'/build/making'; os.makedirs(OUT,exist_ok=True); FT=lambda n,s:ImageFont.truetype(f'{HERE}/fonts/{n}.ttf',s); MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'; PW,PH=560,996
def wire(s,W,H):
    """every edge of every sewn piece, seen through the camera of the shot: what lies in front is bright, what is hidden only shimmers through"""
    import bpy,ctypes,quick; q=quick.Quick(); q.now=set(); quick._l=quick._l or quick._lib(); k=2; w,h=W*k,H*k; dg=bpy.context.evaluated_depsgraph_get(); cam=bpy.context.scene.camera; M=np.array(cam.matrix_world); eye=M[:3,3]; r,u,d=(M[:3,0],M[:3,1],-M[:3,2]); r,u,d=[v/np.linalg.norm(v) for v in (r,u,d)]; fo=w/2/np.tan(cam.data.angle_x/2) if cam.data.sensor_fit=='HORIZONTAL' else h/2/np.tan(cam.data.angle_y/2)
    P=quick.f32([[*(r*fo+d*w/2),-(r*fo+d*w/2)@eye],[*(-u*fo+d*h/2),-(-u*fo+d*h/2)@eye],[*d,-d@eye]]); Z=np.zeros((h,w),np.float32); I=np.full((h,w),-1,np.int32); parts=[]; n=0
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.hide_render or not o.visible_camera or not len(o.data.polygons) or o.name.startswith('beam') or quick._tint((list(o.data.materials) or [None])[0])[2]!=0: continue
        m=q._mesh(o,dg); A=np.array(o.matrix_world); X=quick.f32(m['X']@A[:3,:3].T+A[:3,3]); T=m['Tq']; quick._l.raster(quick._p(X),len(X),quick._p(T),len(T),quick._p(P),1,w,h,ctypes.c_float(.02),quick._p(Z),quick._p(I),n); n+=len(T); e=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); parts.append((X,np.unique(e,axis=0)))
    near=cv2.erode(Z,np.ones((5,5),np.uint8)); im=np.zeros((h,w),np.float32); ref=float(np.percentile(1/Z[Z>0],22)) if (Z>0).any() else 1.
    for X,e in parts:
        x=np.c_[X,np.ones(len(X))]@P.T; z=x[:,2]; ok=z>.03; p=x[:,:2]/np.maximum(z,.03)[:,None]; e=e[ok[e].all(1)]
        if not len(e): continue
        L=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1); c=p[e].mean(1); i=(c[:,0]>=0)&(c[:,0]<w)&(c[:,1]>=0)&(c[:,1]<h)&(L>1.5)&(L<w*.6); e,c,L=e[i],c[i].astype(int),L[i]
        if not len(e): continue
        zz=z[e].mean(1); vis=1/zz>near[c[:,1],c[:,0]]*.985; g=np.clip((ref/zz)**2.2,.05,1.); dense=np.clip(L/9.,.30,1.)      # tight weave is drawn finer, otherwise it becomes a white patch
        for on,f in ((~vis,.05),(vis,1.)):
            E,G=e[on],g[on]*dense[on]*f; b=np.clip((G*8).astype(int),0,7)
            for j in range(8):
                m=b==j
                if m.any() and (j or f==1.): layer=np.zeros_like(im); cv2.polylines(layer,list((p[E[m]]*8).astype(np.int32)),False,(j+.7)/8,1,cv2.LINE_AA,3); im=np.maximum(im,layer)
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); g=np.clip(im*1.75,0,1)[...,None]; return (np.float32([32,20,13])[None,None]*(1-g)+np.float32([190,238,255])[None,None]*g).astype(np.uint8)
def views(name,t):
    import shoot,quick
    s=shoot.setup(name,PW,PH,1,2); s.act(round(t*12)/12); shoot.ready(); cv2.imwrite(OUT+'/light.png',shoot.tone(quick.picture(PW,PH),s.grade)); cv2.imwrite(OUT+'/wire.png',wire(s,PW,PH)); print('views ready')
def code(name,w,h):
    """the first lines of this very shot, as they stand in scenes_*.py"""
    import glob
    im=Image.new('RGB',(w,h),'#141a2b'); d=ImageDraw.Draw(im); src=next(open(f).read() for f in sorted(glob.glob(HERE+'/scenes_*.py')) if f'class {name}(' in open(f).read()).split('\n'); a=next(i for i,l in enumerate(src) if l.startswith(f'class {name}(')); b=next((i for i in range(a+1,len(src)) if src[i] and not src[i][0].isspace()),len(src)); fs=15; f1=ImageFont.truetype(MONO,fs); f2=FT('gowun-dodum-400',fs+1); lh=22; cw=d.textlength('0',f1); n=int((w-40)/cw); y=26
    for l in src[a:b]:
        ind=len(l)-len(l.lstrip()); body=l.strip(); rows=[]; k=n-min(ind,8)
        while body: rows.append(body[:k]); body=body[k:]
        for j,r in enumerate(rows):
            if y>h-92: return im
            x=20+min(ind,8)*cw+(cw*2 if j else 0); doc=l.strip().startswith('"""')
            for ch in r:
                han=ord(ch)>0x3000; col='#8fa0c8' if doc else '#ff9d7a' if ch in '()[]' else '#f3cf83' if ch.isdigit() else '#dbe4ff'; d.text((x,y),ch,font=f2 if han else f1,fill=col); x+=cw*(1.8 if han else 1)
            y+=lh
    return im
def sheet(path,name,t):
    import subprocess,timeline
    S,_=timeline.starts(); f=OUT+'/film.png'; subprocess.run([sys.executable,HERE+'/post.py','hi','still',str(S[name]+t),f],check=True); P=dict(code=code(name,PW,PH),wire=Image.open(OUT+'/wire.png'),light=Image.open(OUT+'/light.png'),film=Image.open(f)); GAP,M,TOP=20,36,118; w,h=4*PW+3*GAP+2*M,TOP+PH+M; im=Image.new('RGB',(w,h),'#0d1120'); d=ImageDraw.Draw(im); a=FT('noto-serif-kr-900',50); g=FT('gowun-dodum-400',30)
    d.text((M,28),'피고인 곰돌이, 한 장면이 만들어지는 과정',font=a,fill='#fff1dc'); tx='1초에 열두 번 자세를 바꿔 가며 찍은 코드 인형극'; d.text((w-M-d.textlength(tx,g),48),tx,font=g,fill='#f2b441')
    for i,(k,tx) in enumerate((('code','생성형 AI가 장면을 코드로 씁니다'),('wire','코드가 인형과 세트를 꿰맵니다'),('light','조명과 카메라를 맞춥니다'),('film','찍으면 드라마의 한 장면이 됩니다'))):
        x,y=M+i*(PW+GAP),TOP; q=P[k].convert('RGB').resize((PW,PH),Image.LANCZOS); q.paste(Image.blend(q.crop((0,PH-70,PW,PH)),Image.new('RGB',(PW,70),'#0d1120'),.84),(0,PH-70)); m=Image.new('L',(PW*2,PH*2),0); ImageDraw.Draw(m).rounded_rectangle((0,0,PW*2-1,PH*2-1),36,fill=255); im.paste(q,(x,y),m.resize((PW,PH),Image.LANCZOS)); cy=y+PH-35; d.ellipse((x+16,cy-21,x+58,cy+21),fill='#c8382b'); d.text((x+37,cy),str(i+1),font=g,fill='#ffffff',anchor='mm'); d.text((x+74,cy),tx,font=g,fill='#fff6ea',anchor='lm')
    im.save(path,quality=92,subsampling=0); print(path,im.size)
if __name__=='__main__':
    if sys.argv[1]=='views': views(sys.argv[2],float(sys.argv[3]))
    else: sheet(sys.argv[2],sys.argv[3],float(sys.argv[4]))
