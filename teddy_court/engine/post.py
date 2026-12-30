"""post.py - the cutting room: photographs (12 poses per second) -> film (24 pictures per second) with camera pushes, light beam, dust, sewn labels, writing, grain and sound.
   python post.py lo|hi out.mp4 [from to]      seconds; shots without pictures become grey cards
   python post.py lo|hi still t out.png
   python post.py lo|hi strip SHOT out.jpg [pictures per second]      the shot as the audience sees it (writing, labels, pushes), picture after picture"""
import os,sys,json,subprocess,functools; import numpy as np, cv2
import timeline,letters
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); B=ROOT+'/build'; W,H=1080,1920; FPS=24; S,END=timeline.starts(); NAMES=[n for n,_,_ in timeline.TL]; D={n:d for n,d,_ in timeline.TL}; cv2.setNumThreads(1)
def shot_at(t):
    n=NAMES[0]
    for q in NAMES:
        if S[q]<=t+1e-6: n=q
    return n,t-S[n]
BEST=dict(quick=('quick',),lo=('lo','quick'),hi=('hi','lo','quick'))
# pose: the pose that is shown in its place. free: when her hands let go the bear stood in the air for four pictures; open: the scarf jumps between the two shots, so the last picture of `hand` stays until the torch falls and nobody looks at the scarf; leave: her hand hung empty for five pictures and then held the strap all at once, now it holds it from the first picture; foot: in the last picture he was in the air for a moment
KEEP=dict(free={22:21,23:22,24:23,25:23,26:25},open={i:('hand',-1) for i in range(5)},leave={0:5,1:5,2:6,3:6,4:5},foot={71:70})
@functools.lru_cache(256)
def info(q,n):
    J=known(q,n); K=KEEP.get(n)
    if J is None or not K or len(J['keys'])<=max(K): return J
    k,o=list(J['keys']),list(J['note'])
    for i,j in K.items():
        if type(j) is tuple: A=known(q,j[0]); J['keys'][i],J['note'][i]=(j[0]+'/'+A['keys'][j[1]],A['note'][j[1]]) if A else (k[i],o[i])
        else: J['keys'][i],J['note'][i]=k[j],o[j]
    return J
def known(q,n):
    """what is known about a shot in quality q (a shot that does not exist yet in this quality is shown in the next lower one)"""
    for d in BEST[q]:
        f=f'{B}/shots/{"lo" if d=="hi" else d}/{n}.json'
        if os.path.exists(f) and (d!='hi' or os.path.isdir(f'{B}/shots/hi/{n}')): J=json.load(open(f)); J['dir']=d; return J
    f=f'{B}/shots/quick/{n}.json'
    if q=='hi' and os.path.isdir(f'{B}/shots/hi/{n}') and os.path.exists(f): J=json.load(open(f)); J['dir']='hi'; return J
    return None
@functools.lru_cache(6)
def pic(q,n,key):
    im=None
    if '/' in key: n,key=key.split('/')      # a picture of another shot
    for d in BEST[q]:
        f=f'{B}/shots/{d}/{n}/{key}.jpg'; im=cv2.imread(f) if os.path.exists(f) else None
        if im is not None: break
    if im is None: im=np.full((480,270,3),40,np.uint8)
    if im.shape[0]!=H: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
    return im[...,::-1].copy()
def io(x): x=np.clip(x,0,1); return x*x*(3-2*x)
# ---------------- light beam and dust
_n=None
def noise():
    global _n
    if _n is None: r=np.random.default_rng(4); _n=[cv2.resize(cv2.GaussianBlur(r.random((h,w)).astype(np.float32),(0,0),1.),(W//4,H//4),interpolation=cv2.INTER_CUBIC) for h,w in ((24,14),(60,34))]
    return _n
def beam(b,t):
    """b=[x0,y0,w0,x1,y1,w1,strength] in picture widths/heights (0..1): a cone of light in slightly dusty air -> quarter size mask"""
    x0,y0,w0,x1,y1,w1,k=b; w,h=W//4,H//4; X,Y=np.meshgrid(np.arange(w)+.5,np.arange(h)+.5); p0=np.array([x0*w,y0*h]); p1=np.array([x1*w,y1*h]); d=p1-p0; L=np.hypot(*d)+1e-6; d=d/L; u=((X-p0[0])*d[0]+(Y-p0[1])*d[1])/L; v=np.abs((X-p0[0])*-d[1]+(Y-p0[1])*d[0]); r=(w0+(w1-w0)*np.clip(u,0,1.2))*w; m=np.clip((r-v)/(r*.35+1.5),0,1)*np.clip(u*L/3+1,0,1)*np.clip((1.02-u)/.06,0,1); m=m*(1-.62*np.clip(u,0,1)); a,c=noise(); s=int(t*9); q=.72+.35*np.roll(a,s,0)+.22*np.roll(c,-2*s,1); return (m*q*k).astype(np.float32)
_dust=None
def dust(im,t,amount,mask=None):
    """floating motes; they are only seen where there is light"""
    global _dust
    if _dust is None: r=np.random.default_rng(12); n=260; _dust=(r.random(n),r.random(n),r.uniform(-.012,.012,n),r.uniform(-.004,.016,n),r.uniform(1.0,3.4,n),r.uniform(0,6.28,n),r.uniform(.25,1.,n))
    x,y,vx,vy,s,p,a=_dust; X=((x+vx*t+.010*np.sin(.7*t+p))%1)*W; Y=((y+vy*t+.006*np.sin(.9*t+2*p))%1)*H; lum=cv2.GaussianBlur(cv2.resize(im,(W//8,H//8),interpolation=cv2.INTER_AREA).astype(np.float32).max(2)/255,(0,0),5)
    if mask is not None: lum=np.maximum(lum*.6,cv2.resize(mask,(W//8,H//8),interpolation=cv2.INTER_AREA)*2.)
    o=im.astype(np.float32)
    for i in range(len(x)):
        l=lum[min(H//8-1,int(Y[i]/8)),min(W//8-1,int(X[i]/8))]; q=amount*a[i]*l*(.55+.45*np.sin(1.3*t+3*p[i]))
        if q<.03: continue
        R=int(s[i]*3)+2; cx,cy=int(X[i]),int(Y[i]); x0,x1,y0,y1=max(0,cx-R),min(W,cx+R+1),max(0,cy-R),min(H,cy+R+1); gx=np.exp(-((np.arange(x0,x1)-X[i])**2)/(2*s[i]**2)); gy=np.exp(-((np.arange(y0,y1)-Y[i])**2)/(2*s[i]**2)); o[y0:y1,x0:x1]+=(gy[:,None]*gx[None]*q*150)[...,None]*np.array([1.,.95,.86],np.float32)
    return o
# ---------------- sewn labels: photographed once with the same camera (labels.py), here they fall in on a thread and swing
@functools.lru_cache(8)
def sprite(n): f=f'{B}/labels/{n}.png'; return cv2.imread(f,cv2.IMREAD_UNCHANGED)[...,[2,1,0,3]].astype(np.float32)/255 if os.path.exists(f) else None
def label(im,L,t):
    """L: name, t0, t1, x, y (0..1, middle of the label), w (0..1 of the width); fall: how high above its place it appears; off: the picture changes, the label is gone at once;
    into=(name, a, d, x0, x1): a seconds after it has appeared something is written on it, from x0 to x1 (0..1 of the label) in d seconds"""
    a,b=L['t0'],L['t1']; g=sprite(L['name'])
    if g is None or not a<=t<min(b,L.get('off',9e9)): return im
    t=np.floor(t*12+1e-6)/12; u=t-a
    if L.get('big'): return ribbon(im,L,g,t,u)
    if L.get('into') and u>=L['into'][1]: _,c,d,x0,x1=L['into']; g2=sprite(L['into'][0]); h_,w_=g.shape[:2]; e=int(w_*(x0+(x1-x0)*min(1,(np.floor((u-c)*12+1e-6)+1)/(d*12)))) if u<c+d else w_; g=np.concatenate([g2[:h_,:e],g[:,e:]],1) if g2.shape==g.shape else g2
    drop=np.exp(-u*7)*np.cos(u*13); up=io((t-(b-.25))/.25); y=(L['y']-L.get('fall',.25)*drop*(1 if L.get('drop',1) else 0)-.4*up*(1 if L.get('drop',1) else 0))*H; ang=L.get('rot',-2.)+7*np.exp(-u*2.2)*np.sin(u*8.5)
    w=L['w']*W; k=w/g.shape[1]; h2,w2=g.shape[0]/2,g.shape[1]/2; c,s=np.cos(np.radians(ang))*k,np.sin(np.radians(ang))*k; tx,ty=L['x']*W,y; M=np.array([[c,-s,tx-(c*w2-s*h2)],[s,c,ty-(s*w2+c*h2)]],np.float32); return hang(im,g,M)
def hang(im,g,M):
    """a label at its place, with its shadow on the picture"""
    z=cv2.warpAffine(g,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0)); al=z[...,3:]; sh=cv2.warpAffine(cv2.GaussianBlur(cv2.resize(z[...,3],(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),4),np.float32([[4,0,10],[0,4,22]]),(W,H)); x=im.astype(np.float32)/255; x*=(1-.55*sh)[...,None]; x=x*(1-al)+z[...,:3]*al; return np.clip(x*255+.5,0,255).astype(np.uint8)
@functools.lru_cache(1)
def middles(): f=f'{B}/labels/middle.json'; return json.load(open(f)) if os.path.exists(f) else {}
def ribbon(im,L,g,t,u):
    """the red ribbon of an episode, larger than all the names: it comes down from above the picture in two steps, its thread jerks (timeline.HIT), it swings on the long thread; go=(a,b,y): then it is pulled up to y and gives the picture free"""
    k=int(round(u*12)); y=L['y']+((-.62,-.17,.028,-.012,.004)[k] if 0<=k<5 else 0.)
    if 'go' in L: a,b,y1=L['go']; y+=(y1-L['y'])*io((t-a+1/12)/(b-a))
    y=(y-.5*io((t-(L['t1']-.25))/.25))*H; x=L['x']*W; m=middles().get(L['name'],(g.shape[1]/2,g.shape[0]/2)); q=L['w']*W/g.shape[1]; r=np.radians(L.get('rot',0.)); c,s=np.cos(r)*q,np.sin(r)*q; A=np.array([[c,-s,x-(c*m[0]-s*m[1])],[s,c,y-(s*m[0]+c*m[1])],[0,0,1]])
    r=np.radians(2.1*np.exp(-1.7*max(0.,u-.16))*np.sin(6.4*max(0.,u-.16))); c,s=np.cos(r),np.sin(r); px,py=x,-160.; B_=np.array([[c,-s,px-(c*px-s*py)],[s,c,py-(s*px+c*py)],[0,0,1]]); return hang(im,g,(B_@A)[:2].astype(np.float32))
_g=None
def finish(x,f,vig=.22,grain=2.1):
    """vignette, a little flicker between the poses, film grain"""
    global _g
    if _g is None: yy,xx=np.mgrid[0:H,0:W]; r=((xx/W-.5)/.62)**2+((yy/H-.47)/.66)**2; _g=np.clip(r,0,2.).astype(np.float32)
    r=np.random.default_rng(1000+f); fl=1+.007*float(np.random.default_rng(f//2).standard_normal()); x=x.astype(np.float32)*((1-vig*_g*.6)*fl)[...,None]; n=cv2.GaussianBlur(r.standard_normal((H,W)).astype(np.float32),(0,0),.75)*1.9; l=x[...,1]/255; x+=(n*grain*(.45+1.1*np.sqrt(np.clip(l,0,1))*(1-.55*l)))[...,None]; return (np.clip(x,0,255)+.5).astype(np.uint8)
def frame(q,f):
    t=f/FPS; n,u=shot_at(t); J=info(q,n)
    if J is None:
        im=np.full((H,W,3),(46,42,40),np.uint8); cv2.putText(im,f'{n} {u:.1f}',(60,900),cv2.FONT_HERSHEY_SIMPLEX,2.4,(210,210,210),4,cv2.LINE_AA); return letters.burn(im,t,f//4)
    i=min(len(J['keys'])-1,int(u*12+1e-6)); im=pic(q,n,J['keys'][i]); N=J['note'][i]; C=J.get('cut') or {}
    m=None
    if N.get('beam'): m=beam(N['beam'],t)
    if m is not None: M=cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; x=im.astype(np.float32)/255; im=((1-(1-x)*(1-np.clip(M*np.array([1.,.97,.90],np.float32),0,.96)))*255).astype(np.uint8)
    if C.get('dust'): im=np.clip(dust(im,t,C['dust'],m),0,255).astype(np.uint8)
    if C.get('dusk') and u>=C['dusk'][0]:      # only the lower part of a face is lit: (from when, dark down to y0, bright from y1, middle of the light, its radius, end of the light, tint)
        _,y0,y1,cy,r0,r1,tint=C['dusk']; Y,X=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot(X/W-.5,(Y/H-cy)*H/W); im=np.clip(im*(io((Y/H-y0)/(y1-y0))*(1-.75*io((r-r0)/(r1-r0))))[...,None]*np.float32(tint),0,255).astype(np.uint8)
    l_=C.get('lift') or []
    for l in l_ if not l_ or isinstance(l_[0],(list,tuple)) else [l_]:      # one or several times more light on the upper part of a dark picture: (from, to (it fades during the last .5 s), full down to y0, nothing from y1, how much[, fades during these seconds instead])
        a,b,y0,y1,k,*e=l
        if not a<=u<b: continue
        k*=io((b-u)/(e[0] if e else .5)); x=im.astype(np.float32)/255; m=(k*io((y1-np.arange(H,dtype=np.float32)/H)/(y1-y0)))[:,None,None]; im=((1-(1-x)**(1+m))*255+.5).clip(0,255).astype(np.uint8)      # the blacks stay black
    # the push of the camera and the shock of the hammer
    z0,z1,cx,cy=C.get('zoom',(1,1,.5,.5)); z=z0+(z1-z0)*(io(u/D[n]) if C.get('ease') else u/D[n]); dx=dy=0.
    if C.get('push'): a,b,z1,cx,cy=C['push']; z=1+(z1-1)*io((u-a)/(b-a))      # a push that begins in the middle of the shot: from, to, how close, centre
    if C.get('dolly'):      # a camera with several stations: [(second, how close, centre x, centre y), ...], soft between them
        Q=C['dolly']; j=max(0,min(len(Q)-2,sum(u>=q[0] for q in Q)-1)); a,b=Q[j],Q[j+1]; e=io((u-a[0])/(b[0]-a[0])); z,cx,cy=[a[i]+(b[i]-a[i])*e for i in (1,2,3)]
    for a,k,d in C.get('shake',()):
        if a<=u<a+d: e=(1-(u-a)/d)**2; r=np.random.default_rng(int(u*24)*7+3); dx+=k*e*float(r.uniform(-.6,.6)); dy+=k*e*(1 if int((u-a)*24)%2==0 else -1); z=max(z,1+2.2*k/W)
    if z!=1 or dx or dy: im=cv2.warpAffine(im,np.float32([[z,0,cx*W*(1-z)+dx],[0,z,cy*H*(1-z)+dy]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    for L in C.get('labels',()): im=label(im,L,u)
    for a,hold,d in C.get('flash',()):      # a flash gun: white for `hold` seconds, then the picture comes back in d seconds
        if a<=u<a+hold+d: e=1. if u<a+hold else (1-(u-a-hold)/d)**2; im=(255-(255-im.astype(np.float32))*(1-e)).astype(np.uint8)
    a,b=C.get('fade',(0,0)); e=1.
    if a and u<a: e*=io(u/a)
    if b and u>D[n]-b: e*=io((D[n]-u)/b)
    if e<1: im=(im*e).astype(np.uint8)
    if C.get('black') and u>=C['black']-1e-6: im=im*0      # the picture ends before the sound
    im=letters.burn(im,t,f//4)
    return finish(im,f,C.get('vignette',.22))
def strip(q,n,out,rate=4.,w=200):
    """contact sheet of one shot, with the time inside the shot"""
    J=info(q,n); T=np.arange(0,D[n]-.02,1/rate); P=[]
    for u in T:
        im=cv2.resize(frame(q,int(round((S[n]+u)*FPS))),(w,w*16//9),interpolation=cv2.INTER_AREA)[...,::-1].copy(); cv2.putText(im,f'{u:.2f}',(5,16),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,255,255),1,cv2.LINE_AA); P.append(im)
    c=min(len(P),9)
    while len(P)%c: P.append(P[0]*0)
    cv2.imwrite(out,np.vstack([np.hstack(P[i:i+c]) for i in range(0,len(P),c)]),[cv2.IMWRITE_JPEG_QUALITY,92]); print(out,len(T),'pictures')
def part(q,a,b,out):
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium' if q=='hi' else 'veryfast','-crf','17' if q=='hi' else '21','-threads','2','-g','48','-bf','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',out],stdin=subprocess.PIPE)
    for f in range(a,b): p.stdin.write(frame(q,f).tobytes())
    p.stdin.close(); assert p.wait()==0; return out
def film(q,out,t0=0.,t1=None,audio=None):
    from concurrent.futures import ProcessPoolExecutor
    a,b=int(round(t0*FPS)),int(round((t1 or END)*FPS)); n=max(1,min(4,(b-a)//24)); c=[a+(b-a)*i//n for i in range(n+1)]; T=[f'{out}.{i}.mp4' for i in range(n)]
    with ProcessPoolExecutor(n) as ex: [r.result() for r in [ex.submit(part,q,c[i],c[i+1],T[i]) for i in range(n)]]
    open(out+'.txt','w').write(''.join(f"file '{os.path.abspath(x)}'\n" for x in T)); audio=audio or B+'/sound/mix.wav'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',out+'.txt','-ss',f'{a/FPS}','-i',audio,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-t',f'{(b-a)/FPS}','-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact','-movflags','+faststart',out],check=True); [os.remove(x) for x in T+[out+'.txt']]; print(out,(b-a)/FPS,'s',os.path.getsize(out)>>20,'MB')
if __name__=='__main__':
    if sys.argv[2]=='still': cv2.imwrite(sys.argv[4],frame(sys.argv[1],int(float(sys.argv[3])*FPS))[...,::-1])
    elif sys.argv[2]=='strip': strip(sys.argv[1],sys.argv[3],sys.argv[4],*[float(x) for x in sys.argv[5:6]])
    else: film(sys.argv[1],sys.argv[2],*[float(x) for x in sys.argv[3:5]])
