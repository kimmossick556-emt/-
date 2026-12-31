"""shirt.py - the collar of the client in shot R1 (film frames 72-143). In the figure the thin collar band was torn by the chisel marks, so splinters and notches stood in front of the neck.
How the repair was made: the band was mended in the space of the chest (the old wood as far as it is whole, above it the same slope with flat cuts up to one smooth rim that goes down behind the corners of the wings; the far corner of his left wing, a thin thorn in front of the jacket, was rounded off); our own small light calculator worked out the old and the mended figure with the lamps, the paint and the lens of the photograph; the difference went into the photograph in linear light, with a soft contact shadow on the neck, and was toned like the film.
shirt.npz keeps only what changes in the toned picture: one small window for each of the 36 poses (the figure moves twelve times a second)."""
import os,functools,numpy as np
FIRST,LAST=72,143
@functools.lru_cache(1)
def windows():
    """for every pose: the place (x0,x1,y0,y1) and the change of the colours there (height, width, BGR)"""
    with np.load(os.path.dirname(os.path.abspath(__file__))+'/shirt.npz') as q: B=[tuple(int(v) for v in b) for b in q['box']]; g,b,r=q['change'].astype(np.int16)
    c=np.stack([b+g,g,r+g],-1); n=np.cumsum([0]+[(x1-x0)*(y1-y0) for x0,x1,y0,y1 in B]); return [(b,c[i:j].reshape(b[3]-b[2],b[1]-b[0],3)) for b,i,j in zip(B,n,n[1:])]
def shirt(im,f):
    """im: the toned picture of R1 (uint8 BGR), f: film frame -> a new picture with one clean collar edge; outside the window every pixel stays as it is"""
    im=im.copy()
    if FIRST<=f<=LAST: (x0,x1,y0,y1),c=windows()[(f-FIRST)//2]; im[y0:y1,x0:x1]=np.clip(im[y0:y1,x0:x1]+c,0,255)
    return im
