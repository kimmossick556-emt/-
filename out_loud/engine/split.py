"""split.py - cuts a few takes into parts that start at different moments of the film: a line with a long silence in the middle. Writes the parts next to the takes and adds them to lines.json (run it again after voices.py)"""
import json,os
import soundfile as sf,numpy as np
VO=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'audio/voice/')
PARTS=dict(n6a=('n6',0.,1.20,'당신한테도,'),n6b=('n6',1.20,3.40,'끝까지 말 못 했어요.'))      # new clip: (take, from, to, text)
if __name__=='__main__':
    L=json.load(open(VO+'lines.json'))
    for n,(src,a,b,txt) in PARTS.items():
        x,sr=sf.read(VO+src+'.wav'); y=x[int(a*sr):int(b*sr)].copy(); k=int(.012*sr); w=np.linspace(0,1,k)
        if y.ndim==2: w=w[:,None]
        y[:k]*=w; y[-k:]*=w[::-1]; sf.write(VO+n+'.wav',y,sr,subtype='PCM_16'); L[n]=dict(L[src],text=txt,dur=round(len(y)/sr,3),chars=[[c,round(max(0.,s-a),3),round(min(b,e)-a,3)] for c,s,e in L[src]['chars'] if a-.05<=s<b]); print(n,L[n]['dur'],L[n]['chars'])
    json.dump(L,open(VO+'lines.json','w'),ensure_ascii=False,indent=0)
