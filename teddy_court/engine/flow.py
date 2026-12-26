"""flow.py - folds that go on from the photograph before.
girl_body lets the clothes of every pose fall anew from the pose in which the shot was built: two poses that hardly differ may come to rest in quite different folds, and the ends of the scarf jump from photograph to photograph.
With @flow a shot remembers how the clothes lay a twelfth of a second ago and lets them move on from there for about as long, as cloth does. A pose that is held keeps its folds to the last thread.
The steps must be played in order from 0 (shoot.lo, shoot.hi and mend.py do that; proof.py with ORDER=1); a step that is asked for out of order falls from the home pose as before.
    @flow            all girls of the shot
    @flow(cuts=(2.45,))   and they start anew from home at these moments (cuts inside a shot)"""
import functools, math, os, numpy as np
REST,EACH=14,6      # moments of 1/300 s: at the end of a step, and for every little piece of the way there
def _girls(s): return [v for v in vars(s).values() if hasattr(v,'drape') and hasattr(v,'_numbers')]
def _on(G,b):
    """the clothes lie as in b = (pose, points, name, things); let them follow to the present pose. returns how they lie then"""
    q=G.state(); n=G._numbers(q); q0,X,f0,T0=b; on=list(X); Ma,Mb=G.frames(q0),G.frames(q)
    if np.array_equal(n,G._numbers(q0)):
        for k,x in X.items(): G.g[k]['C'].x=x.copy()
        G._draw(os.path.basename(f0)); G.last=n; return b
    f=G._file('flow',n,f0,[REST,EACH]); T1=np.array(G._things(Mb))
    if not G._load(f,on):
        for k,x in X.items(): G.g[k]['C'].x=x.copy(); G.g[k]['C'].v=np.zeros_like(x)
        d={j:Mb['root']@np.linalg.inv(Ma['root'])@Ma[j]-Mb[j] for j in Mb if j}; far=max(np.linalg.norm(v[:3,3]) for v in d.values()); go=np.linalg.norm(Mb['root'][:3,3]-Ma['root'][:3,3]); path=int(max(3,math.ceil(np.abs(q['slide']-q0['slide']).max()*12),min(24,math.ceil(far/.020+go/.05))))
        calm=lambda *n_:all(np.abs(Ma[j]-Mb[j]).max()<1e-6 for j in n_); still=[]
        if T0.shape==T1.shape and np.abs(T0-T1).max(initial=0)<1e-6 and calm('hips','spine','thighL','thighR','shinL','shinR','footL','footR'): still.append('trousers'); still+=['top'] if calm('chest','armL','armR','foreL','foreR','handL','handR') and np.array_equal(q0['slide'],q['slide']) else []
        G._go(q0,q,path,EACH,REST,still=still); G._save(f,on)
    G._draw(os.path.basename(f)); G.last=n; return q,{k:G.g[k]['C'].x.copy() for k in on},f,T1
def _lay(G,B,i,new):
    """the clothes of girl G for step i; B: step -> how they lay"""
    if G.base is None: G.last=None; G.drape()
    if B.get('of') is not G.home: B.clear(); B['of']=G.home      # she was settled anew
    b=None if new else B.get(i-1)
    if b is None: G.last=None; G.drape(); q=G.state(); q0,X,f0,_=G.base; n=G._numbers(q); B[i]=(q,{k:G.g[k]['C'].x.copy() for k in X},f0 if np.array_equal(n,G._numbers(q0)) else G._file('drape',n,f0,[90]),np.array(G._things(G.frames(q)))); return
    G.busy=True
    try: B[i]=_on(G,b)
    finally: G.busy=False
def flow(cls=None,cuts=()):
    if cls is None: return functools.partial(flow,cuts=cuts)
    old=cls.act
    def act(s,t):
        i=int(round(t*12)); L=s.__dict__.setdefault('_flow',{}); GG=_girls(s); C=[math.ceil(c*12-.1) for c in cuts]
        for G in GG: G.busy=True      # nothing falls while the pose is only half finished
        try: r=old(s,t)
        finally:
            for G in GG: G.busy=False
        for G in GG:
            if G.away is None: _lay(G,L.setdefault(id(G),{}),i,i==0 or i in C)
        return r
    act.__doc__=old.__doc__; cls.act=act; return cls
