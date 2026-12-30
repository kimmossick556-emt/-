"""check.py - the last look at a finished file by numbers.   python check.py film.mp4 [sheet.jpg]
Size and tags of the file, length, loudness, stuck or black pictures, brightness of every shot, the sentence of the contest at the end. With sheet.jpg: one picture of every shot, in order."""
import sys,json,subprocess,re,numpy as np,cv2,timeline as TL
bad=[]
def say(ok,t): print(('  ok  ' if ok else ' FAULT ')+t); ok or bad.append(t)
def main(p,sheet=None):
    J=json.loads(subprocess.run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',p],capture_output=True,text=True,check=True).stdout); v=[s for s in J['streams'] if s['codec_type']=='video'][0]; A=[s for s in J['streams'] if s['codec_type']=='audio']; d=float(J['format']['duration']); mb=int(J['format']['size'])/2**20
    say((v['width'],v['height'])==(1920,1080),f"{v['width']}x{v['height']} {v['codec_name']} {v['pix_fmt']} {v.get('color_space')}"); say(v['avg_frame_rate']=='24/1','24 pictures a second'); say(15<=d<=60,f'length {d:.2f} s (allowed 15 to 60)'); say(abs(d-TL.TOTAL)<.12,f'length as planned ({TL.TOTAL} s)'); say(mb<2048,f'{mb:.1f} MB (allowed 2048)'); say(len(A)==1 and A[0]['channels']==2,f"sound: {len(A)} track, {A[0]['codec_name'] if A else '-'} {A[0].get('sample_rate') if A else ''}")
    tags={**J['format'].get('tags',{}),**{f"{s['codec_type']}.{k}":x for s in J['streams'] for k,x in s.get('tags',{}).items()}}; odd={k:x for k,x in tags.items() if k.split('.')[-1].lower() not in ('major_brand','minor_version','compatible_brands','language','handler_name','vendor_id')}; say(not odd,f'no names or programs written in the file {odd or ""}')
    e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-map','0:a','-af','ebur128=peak=true:framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]); tp=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',e)[-1]); say(-15.5<=I<=-13,f'loudness {I} LUFS'); say(tp<=-.9,f'highest peak {tp} dBFS')
    w,h=480,270; q=subprocess.Popen(['ffmpeg','-loglevel','error','-i',p,'-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE); P=[]
    while len(b:=q.stdout.read(w*h*3))==w*h*3: P.append(np.frombuffer(b,np.uint8).reshape(h,w,3))
    n=len(P); say(n==round(TL.TOTAL*TL.FPS),f'{n} pictures'); M=np.array([x.mean() for x in P]); D=np.array([0.]+[np.abs(P[i].astype(np.int16)-P[i-1]).mean() for i in range(1,n)]); C=[]; print('\nshots (name, seconds, mean brightness, brightest tenth, mean change from picture to picture, longest stop)')
    for name,a,b,kind,world in TL.SHOTS:
        i,j=round(a*24),min(n,round(b*24)); X=P[i:j]
        if not X: say(False,name+': nothing there'); continue
        k=r=0
        for x in range(i+1,j): k=k+1 if D[x]<.02 else 0; r=max(r,k)
        m=float(np.mean([x.mean() for x in X])); t=float(np.mean([np.percentile(x.max(2),90) for x in X])); print(f'  {name:3s} {a:5.1f}-{b:4.1f} {kind:6s} {m:6.1f} {t:5.0f} {D[i+1:j].mean():6.2f} {r/24:5.2f} s'); (kind!='end' and r>8) and say(False,f'{name} stands still for {r/24:.2f} s')
        for u in ((.12,.55,.93) if kind!='end' else (.5,)): c=X[min(len(X)-1,int(len(X)*u))].copy(); cv2.putText(c,f'{name} {a+(b-a)*u:.1f}',(8,20),0,.55,(0,0,0),3); cv2.putText(c,f'{name} {a+(b-a)*u:.1f}',(8,20),0,.55,(255,255,255),1); C.append(c)
        big=[x for x in range(i+18 if name!=TL.SHOTS[0][0] else i+1,j) if D[x]>max(8.,6*np.median(D[i+1:j]))]; big and kind!='canvas' and say(False,f'{name}: sudden jump at {[round(x/24,2) for x in big[:6]]}')
    k=0; runs=[]
    for i in range(n+1):
        if i<n and M[i]<1.2: k+=1
        else: k>14 and runs.append((round((i-k)/24,2),round(k/24,2))); k=0
    say(not runs,f'no black longer than 0.6 s {runs or ""}'); L=np.stack([x[236:250,130:350].max(2) for x in P[-90:]]); on=(L>120).mean((1,2)); s=int((on>.02).sum()); say(s>=60,f'the sentence of the contest stands at least {s/24:.2f} s at the end')
    if sheet:
        while len(C)%6: C.append(C[0]*0)
        cv2.imwrite(sheet,np.vstack([np.hstack(C[i:i+6]) for i in range(0,len(C),6)]),[1,88])
    print('\n'+('everything is fine' if not bad else f'{len(bad)} faults: '+'; '.join(bad)))
if __name__=='__main__': main(*sys.argv[1:3])
