"""assemble.py - joins the rendered shots, burns in the captions, adds the sound.
python assemble.py QUALITY OUT.mp4 [crf|SIZE_MB] ; quality: small half final. Missing shots are filled with a card so that the timing always stays right."""
import os,sys,subprocess; import timeline,captions
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); CACHE=os.environ.get('HANJI_CACHE',ROOT+'/build'); FPS=24
SIZE=dict(final=(1920,1080),half=(960,540),small=(640,360))
def frames(d): return round(d*FPS)
def main(q,out,rate='16',wav=None,start=None,end=None):
    W,H=SIZE[q]; lst=[]; miss=[]; wrong=[]; total=0
    for n,d,_ in timeline.TL:
        p=f'{CACHE}/shots/{n}_{q}.mkv'
        if not os.path.exists(p):
            p=f'{CACHE}/shots/blank_{n}_{q}.mkv'; miss.append(n); subprocess.run(['ffmpeg','-y','-loglevel','error','-f','lavfi','-i',f'color=c=0x2a3560:s={W}x{H}:r={FPS}','-frames:v',str(frames(d)),'-c:v','libx264','-preset','veryfast','-crf','10','-pix_fmt','yuv444p',p],check=True)
        else:   # an older render may have another length: cut it or hold its last picture, so that picture and sound stay together
            k=int(subprocess.run(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip().strip(',') or 0)
            if k!=frames(d): wrong.append(f'{n} {k}->{frames(d)}'); r=f'{CACHE}/shots/fit_{n}_{q}.mkv'; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-vf','tpad=stop_mode=clone:stop=-1','-frames:v',str(frames(d)),'-c:v','libx264','-preset','veryfast','-crf','8','-pix_fmt','yuv444p',r],check=True); p=r
        lst.append(p); total+=frames(d)
    if miss: print('missing shots:',' '.join(miss))
    if wrong: print('WRONG LENGTH (render again):',', '.join(wrong))
    open(CACHE+'/list.txt','w').write(''.join(f"file '{p}'\n" for p in lst)); captions.ass(CACHE+'/captions.ass'); wav=wav or CACHE+'/mix.wav'
    vf=f"ass={CACHE}/captions.ass:fontsdir={HERE}/fonts,scale=in_color_matrix=bt601:in_range=tv:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p"   # exact arithmetic: the quick default makes everything about 1.5 levels darker and faintly green
    col=['-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv']; inp=['-f','concat','-safe','0','-i',CACHE+'/list.txt']; enc=['-c:v','libx264','-preset','slow' if q=='final' else 'veryfast','-profile:v','high','-g','48','-bf','3']+col
    if rate.endswith('MB'):   # two passes to a given size
        secs=total/FPS; br=int((float(rate[:-2])*8e6/secs-256e3)); 
        for k in (1,2):
            c=['ffmpeg','-y','-loglevel','error']+inp+(['-i',wav] if k==2 else [])+['-vf',vf]+enc+['-b:v',str(br),'-maxrate',str(br*3),'-bufsize',str(br*5),'-pass',str(k),'-passlogfile',CACHE+'/pass']+(['-an','-f','null','/dev/null'] if k==1 else ['-c:a','aac','-b:a','256k','-ar','48000','-shortest','-movflags','+faststart','-map_metadata','-1',out]); subprocess.run(c,check=True)
    else: subprocess.run(['ffmpeg','-y','-loglevel','error']+inp+['-i',wav,'-vf',vf]+enc+['-crf',rate,'-c:a','aac','-b:a','320k' if q=='final' else '192k','-ar','48000','-movflags','+faststart','-map_metadata','-1',out],check=True)
    print(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate','-show_entries','format=duration,size,bit_rate','-of','compact',out],capture_output=True,text=True).stdout); return miss
if __name__=='__main__': main(*sys.argv[1:])
