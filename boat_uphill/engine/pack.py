"""pack.py - from the finished film to the things that are handed in.
    pack.py srt                 submit/자막.srt from audio/lines.json (speech in two breaths = two subtitles)
    pack.py small FILM.mp4      submit/배가산으로_미리보기.mp4 (1920x1080, below 95 MB) without any tags of the programs that made it
    pack.py clean FILM.mp4 OUT  the same film without tags (no new compression)
    pack.py cover FRAME         submit/썸네일.jpg from the full size picture FRAME of the mountain top (shot C4), title climbing with the boat"""
import os,sys,json,subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); SUB=ROOT+'/submit'; BUILD=ROOT+'/build'
CLEAN=['-map_metadata','-1','-map_chapters','-1','-fflags','+bitexact','-flags:v','+bitexact','-flags:a','+bitexact','-metadata:s:v:0','encoder=','-metadata:s:a:0','encoder=','-metadata:s:v:0','handler_name=','-metadata:s:a:0','handler_name=','-movflags','+faststart']
def stamp(t): m=int(round(t*1000)); return f'{m//3600000:02d}:{m//60000%60:02d}:{m//1000%60:02d},{m%1000:03d}'
def srt():
    import film as F; L=F.lines(); R=[]
    for i,(who,a,b,s,parts) in enumerate(L):
        nx=L[i+1][1] if i+1<len(L) else 1e9; e=min(max(b+.45,a+1.1),nx-.04,F.TL.TOTAL-.05)
        P=[(q,z) for q,z in parts] if parts else [(s,a)]
        for j,(q,z) in enumerate(P): R.append((z,P[j+1][1]-.02 if j+1<len(P) else e,q))
    open(SUB+'/자막.srt','w',encoding='utf-8').write('\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}\n' for i,(a,b,s) in enumerate(R))); print(len(R),'subtitles')
def run(*c): subprocess.run(['ffmpeg','-y','-v','error',*map(str,c)],check=True)
def clean(src,out): run('-i',src,'-map','0:v:0','-map','0:a:0','-c','copy',*CLEAN,out); print(out,round(os.path.getsize(out)/1e6,1),'MB')
def small(src,mb=88.):
    import film as F; k=int((mb*8e6/F.TL.TOTAL-256e3)); t=BUILD+'/two'; out=SUB+'/배가산으로_미리보기.mp4'
    for i in (1,2): run('-i',src,'-c:v','libx264','-preset','slow','-b:v',k,'-maxrate',int(k*1.8),'-bufsize',k*3,'-pass',i,'-passlogfile',t,'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',*(['-an','-f','null','/dev/null'] if i==1 else ['-c:a','aac','-b:a','256k',BUILD+'/two.mp4']))
    clean(BUILD+'/two.mp4',out)
def cover(f):
    import film as F,thumb,cv2; p=BUILD+'/cover.png'; cv2.imwrite(p,F.clip('C4',int(f))); thumb.make(p,SUB+'/썸네일.jpg',1); print('cover',os.path.getsize(SUB+'/썸네일.jpg')//1000,'kB')
if __name__=='__main__': a=sys.argv; os.makedirs(SUB,exist_ok=True); dict(srt=srt,small=small,clean=clean,cover=cover)[a[1]](*a[2:])
