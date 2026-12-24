"""timeline.py - the order of the shots, their length and where each voice clip starts (seconds inside the shot).
A cue is (clip, start) or (clip, start, 'cont') when the clip began in an earlier shot and only the lip sync goes on."""
TL=[
# 1. the noisy man
('s1a',5.6,[('h1',1.75)]),
('s1b',3.7,[('n1',.45)]),
('s1c',2.8,[('h2',.85)]),
('s1d',4.2,[('n2',.40),('h7',.15)]),
('s1e',3.9,[('w1',.35),('h3',2.60)]),
('s1f',5.0,[('n3',.20),('h4',3.10)]),
('s1g',4.7,[('h5',.50),('h6',2.15)]),
# 2. the secret
('s2a',6.0,[('n4',.90)]),
('s2b',5.4,[('n5',.60)]),
('s2c',4.0,[('c1',.60)]),
('s2d',2.9,[('c2',.40)]),
('s2e',5.9,[('n6a',.50),('n6b',3.20)]),
# 3. the quiet world
('s3a',9.4,[('h1x',1.20)]),
('s3b',6.0,[('n7',.60)]),
('s3c',5.0,[]),
('s3d',5.7,[('n8',1.10)]),
('s3e',2.9,[('c3',.50)]),
('s3f',5.2,[('n9',-.45)]),
# 4. my name
('s4a',3.9,[('t1',.90),('g1',2.45),('g2',2.52),('g3',2.47),('g4',2.60)]),
('s4b',6.1,[('n10',.40)]),
('s4c',5.0,[('n11',.30)]),
('s4d',4.5,[('n12',.30)]),
('s4e',9.8,[('w2',1.40),('n13',5.60)]),
('s4f',5.0,[('w3',1.20)]),
('s4g',5.7,[('n14',.60)]),
# 5. the letter
('s5a',4.9,[('w4',2.30)]),
('s5b',7.5,[('w4',-2.60,'cont')]),
('s5c',4.3,[('l1',.30)]),
('s5d',8.1,[('l2',1.00)]),
('s5e',3.9,[('w1',.35),('h3',2.60)]),
('s5f',6.6,[('h1',3.60)]),
('s5g',3.2,[('h2',1.40)]),
('s5h',3.9,[('h4',1.40)]),
('s5i',6.1,[('h5',.50),('h6',2.15)]),
('s5j',8.9,[('l3',.80)]),
# 6. out loud
('s6a',7.0,[]),
('s6b',5.4,[]),
('s6c',8.8,[('w5',4.20)]),
('s6d',6.2,[('w6',.50)]),
('s6e',5.9,[('o1',.40),('w7',2.00)]),
('s6f',7.4,[('n15',3.10)]),
('s6g',3.0,[]),
('s6h',5.0,[('w8',.50)]),
('s6i',7.0,[('w9',.50)]),
]
BY={n:(d,c) for n,d,c in TL}
MEMORY=[('s6a','h6',4.07)]      # not spoken in the shot: she only hears it in her mind when her palm lies on the place his forehead has polished (sound only)
def starts():
    t=0.; o={}
    for n,d,_ in TL: o[n]=t; t+=round(d*24)/24      # whole frames, exactly as the pictures are joined, so that sound and picture never drift apart
    return o,t
if __name__=='__main__':
    o,t=starts(); print(f'{t:.1f} s = {int(t//60)}:{t%60:04.1f}', {k:round(v,1) for k,v in o.items() if k.endswith('a')})
