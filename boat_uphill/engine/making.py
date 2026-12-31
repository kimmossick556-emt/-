"""making.py - one sheet that shows how a picture of the film comes about: code, wire, light, the finished picture; below: one boat, five worlds.
    making.py views            puts up the mountain top and takes the wire picture and the raw light -> build/making/{wire,light}.png
    making.py sheet OUT.jpg    builds the sheet from these, the code and pictures of the film"""
import sys,os,re,numpy as np,cv2
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); OUT=ROOT+'/build/making'; os.makedirs(OUT,exist_ok=True); PW,PH=1152,648; T=17.
def views():
    import summit,develop as D; from kit import bpy,Net,photo; import kit
    summit.ridge.span=(T,T); X=summit.ridge(PW/1920,1); s=bpy.context.scene; X.look(T); g={**X.grade}
    r=s.render; r.filepath=OUT+'/raw.exr'; s.cycles.samples=2; bpy.ops.render.render(write_still=True); p=D.load(r.filepath); R=X.rays(X.c.air(X.W,X.H)); S=(X.sky(R)*np.clip(.12+R[...,2:]*60,.12,1.)).astype(np.float32); a=np.clip(p['a'],0,1)[...,None]; cv2.imwrite(OUT+'/light.png',D.tone(p['rgb']+(1-a)*S*.55,**g))
    N=Net('wire'); w=N.node('Wireframe',{0:.9},use_pixel_size=True); c=N.node('ObjectInfo',out=1); e=N.node('Emission',{0:c,1:w}); N.t.links.new(e,N.out.inputs['Surface']); col=dict(ground=(.05,.07,.10),grass=(.55,.40,.12),rock=(.20,.24,.30))
    for o in s.objects:
        if o.type!='MESH': continue
        up=o; boat=False
        while up: boat|=up.name.startswith('boat') or up.name.startswith('man'); up=up.parent
        n=o.name.lower(); q=(.95,.80,.52) if boat else next((v for k,v in col.items() if k in n),(.26,.32,.42)); o.color=(*q,1.)
        f=len(o.data.polygons); want=900 if boat and 'strake' not in n and 'floor' not in n else 2600 if 'summit' in n else 260 if 'rock' in n or 'stone' in n or 'cairn' in n else None      # a tight net would be a white patch: fewer threads
        if want and want*1.3<f<120000 and o.data.users==1: m=o.modifiers.new('few','DECIMATE'); m.ratio=want/f
        if o.data.materials:
            for i in range(len(o.data.materials)): o.material_slots[i].material=N.m
        else: o.data.materials.append(N.m)
    for o in list(s.objects):
        if o.type=='LIGHT': o.hide_render=True
    s.cycles.samples=24; r.filepath=OUT+'/wire.exr'; bpy.ops.render.render(write_still=True); p=D.load(r.filepath); x=np.clip(p['rgb'],0,4); im=np.clip(x*1.9,0,1)**(1/2.2)*255; bg=np.array([16,13,11],np.float32); a=np.clip(x.max(-1,keepdims=True)*3,0,1); cv2.imwrite(OUT+'/wire.png',np.clip(im[...,::-1]*1.+bg*(1-a),0,255).astype(np.uint8)); print('views ready',[o.name for o in s.objects if o.type=='MESH'][:12])
MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
def code(w,h,file='summit.py',start='    def stone('):
    from PIL import Image,ImageDraw,ImageFont; import film as F
    im=Image.new('RGB',(w,h),'#101015'); d=ImageDraw.Draw(im); src=open(f'{HERE}/{file}').read().split('\n'); a=next(i for i,l in enumerate(src) if l.startswith(start)); fs=17; f1=ImageFont.truetype(MONO,fs); f2=F.font('Pretendard-Medium',fs+1); lh=25; cw=d.textlength('0',f1); n=int((w-52)/cw); y=26
    for l in src[a:]:
        ind=len(l)-len(l.lstrip()); body=l.strip(); rows=[]; k=n-min(ind,12)
        while body: m=k-2*any(ord(c)>0x3000 for c in body[:k]); rows.append(body[:m]); body=body[m:]
        for j,r in enumerate(rows):
            if y>h-96: return np.asarray(im)[...,::-1].copy()
            x=26+min(ind,12)*cw+(cw*2 if j else 0); doc=l.strip().startswith('"""')
            for ch in r: han=ord(ch)>0x3000; d.text((x,y),ch,font=f2 if han else f1,fill='#8d88b8' if doc else '#ff8f6b' if han else '#a894ff' if ch in '()[]{}' else '#ffd58a' if ch.isdigit() else '#e9e9f2'); x+=cw*(1.8 if han else 1)
            y+=lh
    return np.asarray(im)[...,::-1].copy()
def sheet(path):
    import film as F; from PIL import Image
    G,M,TOP=24,48,150; w=2*PW+G+2*M; sw=(2*PW+G-4*16)//5; sh=sw*9//16; h=TOP+2*PH+G+96+sh+M+44; im=np.full((h,w,3),(14,11,11),np.uint8); P=[code(PW,PH),cv2.imread(OUT+'/wire.png'),cv2.imread(OUT+'/light.png'),cv2.resize(F.clip('C4',round(T*24)),(PW,PH),interpolation=cv2.INTER_AREA)]
    F.square(im,M,62,30); F.text(im,(M+52,96),'「배가 산으로」 한 장면이 만들어지는 과정',('Pretendard-ExtraBold',62)); F.text(im,(w-M,94),'생성형 AI가 코드를 쓰고, 그 코드가 한 장씩 그려 냈습니다',('Pretendard-Medium',35),(190,190,200),anchor='rs')
    for i,(p,s) in enumerate(zip(P,('생성형 AI가 산과 배, 표지석까지 코드로 씁니다','코드가 바위와 풀, 배와 사공을 세웁니다','빛이 어디에 닿는지 계산합니다','안개를 채우고 색을 맞추면 한 장이 됩니다'))):
        x,y=M+i%2*(PW+G),TOP+i//2*(PH+G); p=p.copy(); p[PH-76:]=(p[PH-76:]*.22+np.array([16,12,12])*.78).astype(np.uint8); F.paste(im,p,x,y,20); F.text(im,(x+28,y+PH-26),str(i+1),('Pretendard-ExtraBold',38),(160,138,255)); F.text(im,(x+66,y+PH-27),s,('Pretendard-SemiBold',34))
    y=TOP+2*PH+G+66; F.text(im,(M,y),'배와 사공, 노 젓는 박자는 다섯 풍경에서 똑같습니다. 바뀌는 것은 배경뿐입니다.',('Pretendard-SemiBold',38)); y+=30
    for i,(n,f) in enumerate((('C1',24),('C2',216),('C3',312),('C4',408),('C5',696))): F.paste(im,cv2.resize(F.clip(n,f),(sw,sh),interpolation=cv2.INTER_AREA),M+i*(sw+16),y,14)
    cv2.imwrite(path,im,[1,93]); print(path,im.shape)
if __name__=='__main__': views() if sys.argv[1]=='views' else sheet(sys.argv[2])
