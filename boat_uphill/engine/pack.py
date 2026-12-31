"""pack.py - from the finished film to the things that are handed in.
    pack.py srt                 submit/자막.srt from audio/lines.json (speech in two breaths = two subtitles)
    pack.py small FILM.mp4      submit/배가산으로_작은파일.mp4 (1920x1080, below 95 MB) without any tags of the programs that made it
    pack.py clean FILM.mp4 OUT  the same film without tags (no new compression)
    pack.py sound FILM.mp4 [k]  puts the present audio/mix.wav under a finished film (k kbit/s); its pictures stay as they are
    pack.py cover FRAME         submit/썸네일.jpg from the full size picture FRAME of the mountain top (shot C4), title climbing with the boat"""
import os,sys,json,subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); SUB=ROOT+'/submit'; BUILD=ROOT+'/build'
CLEAN=['-map_metadata','-1','-map_chapters','-1','-fflags','+bitexact','-flags:v','+bitexact','-flags:a','+bitexact','-metadata:s:v:0','encoder=','-metadata:s:a:0','encoder=','-metadata:s:v:0','handler_name=','-metadata:s:a:0','handler_name=','-movflags','+faststart']
def stamp(t): m=int(round(t*1000)); return f'{m//3600000:02d}:{m//60000%60:02d}:{m//1000%60:02d},{m%1000:03d}'
def srt():
    """the same words at the same times as in the picture; a line that grows in the picture is one subtitle here"""
    import film as F; R=[]
    for who,a,e,q,parts,grow in F.spans():
        if who=='voice': z=F.TL.PROOF; p=parts[1][1]; R+=[(a,p,parts[0][0].strip()),(p,z[1],q+'\n'+z[2])]
        elif parts: R+=[(a if j==0 else z,parts[j+1][1] if j+1<len(parts) else e,(''.join(x for x,_ in parts[:j+1]) if grow else w).strip()) for j,(w,z) in enumerate(parts)]      # no joke is read before it is said
        else: R.append((a,e,q))
    who,a,b,q,_=F.lines()[-1]; R.append((a,b+.6,q)); R=[(a,R[i+1][0] if i+1<len(R) and 0<R[i+1][0]-b<.06 else b,q) for i,(a,b,q) in enumerate(R)]; assert all(x[1]<=y[0]+1e-6 for x,y in zip(R,R[1:])) and all(b>a+.3 for a,b,_ in R)
    open(SUB+'/자막.srt','w',encoding='utf-8').write('\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}\n' for i,(a,b,s) in enumerate(R))); print(len(R),'subtitles')
def run(*c): subprocess.run(['ffmpeg','-y','-v','error',*map(str,c)],check=True)
def clean(src,out): run('-i',src,'-map','0:v:0','-map','0:a:0','-c','copy',*CLEAN,out); print(out,round(os.path.getsize(out)/1e6,1),'MB')
def small(src,mb=88.):
    import film as F; k=int((mb*8e6/F.TL.TOTAL-256e3)); t=BUILD+'/two'; out=SUB+'/배가산으로_작은파일.mp4'
    for i in (1,2): run('-i',src,'-c:v','libx264','-preset','slow','-b:v',k,'-maxrate',int(k*1.8),'-bufsize',k*3,'-pass',i,'-passlogfile',t,'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',*(['-an','-f','null','/dev/null'] if i==1 else ['-c:a','aac','-b:a','256k',BUILD+'/two.mp4']))
    clean(BUILD+'/two.mp4',out)
def sound(film,k=320):
    import film as F; t=BUILD+'/sound.mp4'; run('-i',film,'-i',F.ROOT+'/audio/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a',f'{k}k','-t',f'{round(F.TL.TOTAL*F.FPS)/F.FPS:.5f}',t); clean(t,film); os.remove(t)      # another sound under a finished film, its pictures stay as they are
def cover(f):
    import film as F,thumb,cv2; p=BUILD+'/cover.png'; cv2.imwrite(p,F.clip('C4',int(f))); thumb.make(p,SUB+'/썸네일.jpg',1); print('cover',os.path.getsize(SUB+'/썸네일.jpg')//1000,'kB')
if __name__=='__main__': a=sys.argv; os.makedirs(SUB,exist_ok=True); dict(srt=srt,small=small,clean=clean,sound=sound,cover=cover)[a[1]](*a[2:])
