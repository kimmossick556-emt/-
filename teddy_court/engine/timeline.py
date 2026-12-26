"""timeline.py - the film in time. TL: (shot, length in seconds, [(line, start inside the shot), ...]). Lines are the clips in audio/voice, see voices.py.
MARK: moments inside a shot that picture and sound share (seconds from the start of the shot). ep: the ribbon of an episode appears above the picture; two pictures later its thread jerks (HIT)."""
import json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TL=[
 # 1. the accused
 ('tower',  3.60,[('j1',.72)]),
 ('bear',   2.75,[('b1',.38)]),
 ('dino',   3.60,[('p1',.62)]),
 ('lawyer', 2.00,[('b5',.22)]),
 ('order',  2.75,[('j2',1.02)]),
 ('bag',    3.75,[('p2',.50)]),
 ('photo',  1.65,[]),
 ('nose',   1.85,[('p4',.26)]),
 ('stitch', 3.70,[('b2',.70),('p5',3.27)]),      # the next witness is called while the picture still shows the sewn mouth
 # 2. the witness
 ('ears',   4.75,[('r1',1.95)]),
 ('whose',  1.30,[('p6',.24)]),
 ('climb',  3.80,[('r2',.45)]),
 ('gap',    3.40,[]),
 ('press',  2.60,[]),
 ('cloth',  4.74,[('r3',.32)]),
 ('both',   2.99,[('r4',.22)]),
 ('stop',   1.75,[('j3',.50)]),
 ('words',  5.45,[('r5',.32)]),
 ('case',   3.85,[('p9',.32)]),
 ('me',     2.65,[('b3',.22)]),
 ('whom',   4.35,[('p7',.45)]),
 ('hand',   3.70,[('g1',1.50)]),
 # 3. the verdict
 ('open',   5.00,[]),
 ('free',   5.25,[('g2',1.15)]),
 ('plate',  2.10,[]),
 ('leave',  4.85,[('g4',.38)]),
 ('any',    2.45,[('g5',.60)]),
 ('silence',5.80,[]),
 ('object', 3.70,[('f1',.50)]),
 # 4. the defence
 ('enter',  5.40,[('g11',2.15),('f2',3.55)]),
 ('proof',  2.15,[('g6',.45)]),
 ('foot',   6.00,[('f3',2.65)]),
 ('mother', 4.45,[('m1',.30)]),
 ('order2', 3.60,[('g7',.80)]),
 ('turn',   7.60,[('m2',2.55),('f4',4.55)]),
 ('andme',  2.90,[('g9',1.05)]),
 ('free2',  1.80,[('f6',.50),('m3',.48)]),
 ('tang',   3.70,[('g8',1.85)]),
 ('morning',12.85,[('g10',.90),('f7',3.55),('m5',5.60)]),
]
MARK=dict(tower=dict(tang=0.,tang2=.50,lean=.92,drop=2.25),lawyer=dict(tag=1.00),order=dict(murmur=0.,tang=.88,ep=2.18),bag=dict(faint=3.05,clack=3.41),photo=dict(flash=0.),gap=dict(throw=1.75,plop=2.35),words=dict(cut=2.45),me=dict(jump=.30),
 whom=dict(leave=1.30,mouth=3.15),hand=dict(hand=1.05),ears=dict(ep=0.),open=dict(ep=.66,drop=.45,land=1.05,tip=3.35),free=dict(lift=.55),plate=dict(step1=.75,step2=1.45),leave=dict(drag=.45,rest=1.05,cut=1.35),
 silence=dict(stand=.35,shake=1.08,shake2=1.58,tip=2.25,rabbit=3.15,stitch=4.10),object=dict(click=2.25),enter=dict(ep=0.,flap=.10,tag=3.82,write=4.12),foot=dict(rise=.35,top=1.75,girl=3.30),turn=dict(give=.35,free=1.05,start=2.55,girl=4.05,back=5.05,pop=6.50),
 tang=dict(click=2.75,black=3.25,ep=3.25),morning=dict(drop=2.20,squeak=9.15,label=9.95,last=12.25))
HIT=.17
def starts():
    S={}; t=0.
    for n,d,_ in TL: S[n]=t; t+=d
    return S,t
def lines():
    """-> [(id, absolute start, duration, words)]"""
    S,_=starts(); L=json.load(open(ROOT+'/audio/voice/lines.json')); return [(i,S[n]+o,L[i]['dur'],L[i]['words']) for n,_,c in TL for i,o in c]
if __name__=='__main__':
    S,T=starts(); L={i:(a,d) for i,a,d,_ in lines()}; print(f'{T:.2f} s'); e=0
    for n,d,c in TL:
        w=''
        for i,o in c:
            a,k=L[i]; w+=f'  {i} {a:.2f}-{a+k:.2f}'+(' OVERLAP' if a<e-.12 and i!='m3' else '')+(' LONGER THAN SHOT' if o+k>d+.12 else ''); e=a+k
        print(f'{int(S[n]//60)}:{S[n]%60:05.2f} {n:8s} {d:5.2f}{w}')
