"""thumb.py - the cover picture 1920x1080: the boat on the mountain top, the title climbs with it.
    thumb.py PICTURE OUT.jpg [variant]"""
import sys,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
import film as F
W,H=1920,1080
def word(im,s,x0,y0,size,rise=0.,font='Pretendard-ExtraBold',col=(22,24,28),red=None,track=-6,a=1.):
    """letters whose feet climb: every letter stands a step higher than the one before"""
    f=ImageFont.truetype(F.FD+font+'.otf',size); x=x0; n=0
    for i,c in enumerate(s):
        w=f.getlength(c)
        if c==' ': x+=w*.72; continue
        m=Image.new('L',(W,H)); ImageDraw.Draw(m).text((x,y0-rise*(x-x0)),c,255,font=f,anchor='ls'); q=(np.asarray(m,np.float32)/255*a)[...,None]; k=np.array((red if red and c==red[0] else (c,col))[1][::-1],np.float32); im[:]=im*(1-q)+k*q; x+=w+track
    return x
def make(p,out,v=1):
    im=cv2.imread(p).astype(np.float32); 
    if im.shape[1]!=W: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
    if v==1: word(im,'배가 산으로',118,452,268,.128,red=('산',(196,42,28)))
    if v==2: word(im,'배가 산으로',118,360,268,0.,red=None)
    if v==3: word(im,'배가 산으로',118,452,268,.128,col=(255,255,255))
    cv2.imwrite(out,np.clip(im,0,255).astype(np.uint8),[1,95])
if __name__=='__main__': make(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 1)
