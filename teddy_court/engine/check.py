"""check.py - the last look at a finished file by numbers.   python check.py film.mp4 [sheet.jpg]
size and tags of the file, loudness, length, missing pictures, still or black stretches, brightness of every shot, how long the sentence of the contest stands. With sheet.jpg: one picture of every shot, in order."""
import sys,json,subprocess,re; import numpy as np,cv2; import timeline
S,END=timeline.starts(); TL=timeline.TL; bad=[]
def probe(p): return json.loads(subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',p],capture_output=True,text=True,check=True).stdout)
def say(ok,t): print(('  ok  ' if ok else ' FAULT ')+t); ok or bad.append(t)
def main(p,sheet=None):
    J=probe(p); v=[s for s in J['streams'] if s['codec_type']=='video'][0]; a=[s for s in J['streams'] if s['codec_type']=='audio'][0]; d=float(J['format']['duration']); mb=int(J['format']['size'])/2**20
    say((v['width'],v['height']) in ((1080,1920),(720,1280),(540,960)),f"{v['width']}x{v['height']} {v['codec_name']} {v['pix_fmt']} {v['avg_frame_rate']} fps"); say(v['avg_frame_rate']=='24/1','24 pictures a second'); say(abs(d-END)<.15,f'{d:.2f} s (book: {END:.2f})'); say(d<=180,'not longer than 3 minutes'); say(mb<2000,f'{mb:.1f} MiB'); say(a['sample_rate']=='48000' and int(a['channels'])==2,f"sound {a['codec_name']} {a['sample_rate']} Hz {a['channels']} channels")
    tags={**J['format'].get('tags',{}),**{f"{s['codec_type']}.{k}":x for s in J['streams'] for k,x in s.get('tags',{}).items()}}; odd={k:x for k,x in tags.items() if k.split('.')[-1].lower() not in ('major_brand','minor_version','compatible_brands','language','handler_name','vendor_id')}; say(not odd,f'no names in the file ({odd or "nothing"})')
    e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-map','0:a','-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]); tp=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',e)[-1]); say(-16.5<I<-13,f'loudness {I} LUFS'); say(tp<=-.9,f'highest peak {tp} dB')
    w,h=270,480; q=subprocess.Popen(['ffmpeg','-loglevel','error','-i',p,'-vf',f'fps=12,scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE); P=[]
    while len(b:=q.stdout.read(w*h*3))==w*h*3: P.append(np.frombuffer(b,np.uint8).reshape(h,w,3))
    n=len(P); M=np.array([x.mean() for x in P]); say(abs(n/12-END)<.3,f'{n} pictures looked at'); hole=[i/12 for i,x in enumerate(P) if abs(x[40:120].reshape(-1,3).mean(0)-(40,42,46)).max()<2 and x[40:120].std()<4]; say(not hole,f'no missing pictures {hole[:3] or ""}')
    k=0; runs=[]
    for i in range(1,n+1):
        if i<n and M[i]<2.2: k+=1
        else: k>14 and runs.append((round((i-k)/12,2),round(k/12,2))); k=0
    say(not runs,f'no black longer than 1.2 s {runs or ""}'); print('\nbrightness of the shots (0-255: mean, brightest tenth)'); C=[]
    for name,dur,_ in TL:
        i,j=int(S[name]*12)+1,max(int(S[name]*12)+2,int((S[name]+dur)*12)-1); X=P[i:min(j,n)]
        if not X: say(False,name+': nothing there'); continue
        m=float(np.mean([x.mean() for x in X])); t=float(np.mean([np.percentile(x.max(2),90) for x in X])); print(f"  {name:8s} {S[name]:7.2f}  {m:5.1f} {t:5.0f} {'  dark' if m<18 and t<60 else ''}"); c=X[len(X)*3//5].copy(); cv2.putText(c,f'{name} {S[name]:.1f}',(6,18),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1,cv2.LINE_AA); C.append(c)
    if sheet:
        while len(C)%10: C.append(C[0]*0)
        cv2.imwrite(sheet,np.vstack([np.hstack(C[i:i+10]) for i in range(0,len(C),10)]),[1,88])
    t0=S['morning']+timeline.MARK['morning']['label']; t1=S['morning']+timeline.MARK['morning']['last']; say(t1-t0>=2.2,f'the sentence of the contest stands {t1-t0:.2f} s'); i=int((t0+.3)*12); L=np.stack([x[45:250] for x in P[i:int(t1*12)-1]]).astype(int); say(np.abs(L-L[0]).mean()<3,'and it stands still'); print('\nALL GOOD' if not bad else f'\n{len(bad)} FAULTS: '+'; '.join(bad))
if __name__=='__main__': main(*sys.argv[1:3])
