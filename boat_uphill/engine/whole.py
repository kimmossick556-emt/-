"""whole.py OUT.mp4 [crf] [parts] [which]  - the finished film: made in several parts at once, joined without new compression, the sound put under it as one piece.
which: only these parts are made anew (0,2,3; - for none), the others are taken as they are in build/parts.
Every picture must be there (STRICT); nothing is replaced by a neighbour."""
import os,sys,subprocess
os.environ['STRICT']='1'
import film as F
if __name__=='__main__':
    if len(sys.argv)==6 and sys.argv[1]=='part': sys.exit(F.make(sys.argv[2],1.,int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),audio=False))
    out=sys.argv[1]; crf=int(sys.argv[2]) if len(sys.argv)>2 else 15; k=int(sys.argv[3]) if len(sys.argv)>3 else 4; n=round(F.TL.TOTAL*F.FPS)
    cuts=sorted({round(s[1]*F.FPS) for s in F.TL.SHOTS}|{0}); at=[0]+[min((c for c in cuts if c),key=lambda c:abs(c-n*i/k)) for i in range(1,k)]+[n]; at=sorted(set(at)); d=F.BUILD+'/parts'; os.makedirs(d,exist_ok=True)      # the parts meet at cuts
    P=[f'{d}/{i}.mp4' for i in range(len(at)-1)]; new={int(q) for q in sys.argv[4].split(',') if q.isdigit()} if len(sys.argv)>4 else set(range(len(P))); print('parts',at,'made anew',sorted(new),flush=True); J=[subprocess.Popen([sys.executable,__file__,'part',p,str(crf),str(a),str(b-1)]) for i,(p,a,b) in enumerate(zip(P,at,at[1:])) if i in new]; R=[j.wait() for j in J]
    if any(R): sys.exit(f'a part failed: {R}')
    open(d+'/list.txt','w').write(''.join(f"file '{p}'\n" for p in P)); w=F.BUILD+'/whole.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',d+'/list.txt','-i',F.ROOT+'/audio/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-t',f'{n/F.FPS:.5f}','-map_metadata','-1','-movflags','+faststart',w],check=True)
    import pack; pack.clean(w,out)
