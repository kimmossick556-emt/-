# 시끄러운 당신: how the pictures are made (read this first)
Everything on screen is cut paper, drawn by code: flat sheets with real thickness, lit by lamps, seen through a lens. No image files, no image models.
Run: `OMP_NUM_THREADS=2 $GO stills SHOT 0.5,1.5,2.5 half OUT.png` (contact sheet, times in seconds), `$GO render half SHOT` (movie), `$GO list`.

## Space (stage.py)
x right, z up, d toward the audience (bigger d = nearer the camera). Angles in degrees, counter-clockwise as the audience sees them. 1 unit ≈ 1 m of toy world: the wife is 1.45 tall, the husband 1.9 (with hat), young people 1.75.
- `Stage()` = root Node. `look(S,x,z,d,tx,tz,td,fov=30,ap=.04,focus=None)` sets the camera at (x,z,d) aimed at (tx,tz,td). `ap` = lens blur (0 = all sharp), `focus` = distance (default: the aim point).
- `Node.node(x,z,d,rot,yaw,pitch,sx,sz)` joint; children move with it; attributes may change every frame; `.visible`.
- `Node.sheet(shape,color,d=0,...)` one paper sheet. shape = shapely polygon made with helpers: `rrect(x,z,w,h,r) ell(cx,cz,rx,rz,rot) blob([(x,z),(x,z,1)=sharp corner,...]) stroke([(x,z)...],width or [w0,w1..]) poly cloud union cut(a,*holes) clip move handcut`. Options: `ppu` texture pixels per unit (300 normal; 600-1200 when it fills the screen, 100 for big far things), `th` paper thickness, `bevel`/`round` soft edge, `wob` scissor wobble, `emi=color,glow=` self light (lit windows, lamps), `trans` light shining through, `gcon` hanji fibre contrast, `flags`, `rect=(x0,z0,x1,z1)` with shape None for a plain rectangle.
- `inked(sheet,ppu,lambda line,dot: [line([(x,z)..],width), dot(x,z,r)], color)` draws ink lines on a sheet.
- Lights: `node.light(Light(x,z,d,power,color,r=softness,facing=None or (dx,dz,dd),range=0))`. S.amb/S.ambk ambient, S.top/S.topk light from above, S.fog.. see kit.night(). Physically: brightness = power/distance².
- d gaps make shadows: parts of one object 0.01-0.06 apart, objects 0.3+ apart. Never put two overlapping sheets at the same d.
## Set pieces (kit.py, street.py)
`Sign(parent,text,font,x,z,d,w,h,size=,seed=,color=,power=)`, `.set(level 0..1 lamp, t 0..1 readability)`; `Lanterns` one per syllable; `tiles` roof; `lattice` window/door bars; `lit` glowing paper behind bars; `sky`, `ground`, `pole`, `wire`, `persimmon`, `Snow(S,n,box).set(t)`, `night(S)` lamps+moon light rig, `face_light(S,x,z,d,power)`. `street(S)` the market lane: returns signs dict (행복약국 두부 쌀 미용실 국밥). `gate(S)` low beam. Fonts in fonts/: jua do-hyeon yeon-sung song-myung black-han-sans (signs), nanum-pen-script east-sea-dokdo nanum-brush-script (handwriting), gaegu gamja-flower (her handwriting), gowun-batang (print); name them like 'jua-400'.
`glyph.text((W,H),text,font,size_px,t,seed=)` -> ink mask for any sheet: `sheet.ink=mask_tex(mask); sheet.inkcolor=lin('#1b1210')`. t may be a list with one value per character (spaces count).
## People (cast.py)
`Husband(S,x,d,ppu=320) Wife Neighbour Clerk Teacher`. Joints: root (x,z,d), hip, neck, head, armL/armR = dict(up,lo,hand); `p.bend(p.armR,shoulder,elbow,wrist)` degrees: armR (screen right) positive = lifts outward/up (90 horizontal, 150 up), negative = across the body; armL is mirrored (negative = outward). `p.back()` seen from behind. `p.behind()` wife's hands behind her back. Husband: `hatz(1)` brim hides his eyes, `hatz(0)` eyes visible, `hatoff()`, `held_hat(hand)`. Wife `scarfn.visible=True` = she wears the orange scarf. `slip(p,hand)`, `bandage(p,arm)`. For a close-up build the puppet with ppu=900.
Hands: `p.front(arm)` brings an arm in front of the body; `p.reach(arm,x,z,h=0,elbow=None)` puts the wrist at (x,z) measured from the puppet's feet (much easier than bend). `p.sit()` sits on the floor. `Man Man2 Woman Kid` are passers-by. Wife(…) can be recoloured by subclassing build(vest=,vest2=,hair=,hair2=) like Neighbour does.
## Interiors and props (sets.py: `from sets import *` gives you everything incl. film, street, cast, kit)
`room(S,night,gap,scarf,cal,lampk,moon)` the couple's room (window ㅁ at (-1.55,1.50), sickle ㄱ on the wall, sliding door x .95..2.25 with `r.door(gap)`, table `r.table` top z .40 at x .10 d 1.30, lamp `r.lamp.set(k)`, calendar `r.cal.set('5')`, nail with scarf at (2.52,1.72)). `corridor(S,gap)` the dark side of that door. `bank(S,day,num,rain,t)`, `bath(S,t)` + `b.set(t)`, `gate(S)`, `morning(S)`, `dusk(S)`, `night(S)` light rigs, `floor(S)`, `snowground(S)`.
`envelope(p)` + `.set(t)`, `stampmark`, `sealstick`, `medicine(p,blank=)`, `notebook`, `scarf_hung`, `sickle`, `calendar`, `lamp`, `table`, `inktext(sheet,text,font,size,t,...)` writes on any sheet, `Chalk(parent,strokes,rect,w)` + `.set(u)` white line that draws itself, `ringpts` circle for it.
## Time and acting (film.py, timeline.py)
Length of every shot and start time of every voice clip live in timeline.py (do not change them there; ask in your report if you need a change).
```python
from sets import *
@shot('s2c',exp=1.1)                             # grade options: exp, warm, sat, contrast, vig
def s2c(c):
    S=c.S; ...build once...
    c.snd('pen',1.9,gain=.6)                      # a sound that belongs to something visible: name, time in the shot, gain, pan -1..1, note
    def up(t):                                    # called for every frame, t = seconds from the start of the shot, c.dur = length
        p=twos(t)                                 # puppets move on twos: use p for puppets/props, t for the camera
        act(w,p,eyes='open',mouth_=mouth('c1',p-c.at('c1')),look=(1,0),turn=.6,brow=0,seed=3)  # face: eyes open/shut/smile/sad/wide; mouth_ shut/smile/sad or lip sync; turn -1..1
        look(S,...)
    return up
```
Helpers: `c.at(id)` start, `c.end(id)`, `c.syl(id)` start time of every syllable, `kf(t,(0,a),(1,b),...)` keyframes, `ramp(t,a,b)`, `smooth smoother out over inn`, `walk(p,t,distance)` + `stand(p)`, `breathe`, `rnd(...)`, `Shout(S,text,times,mouth_xz,[(x,z,size,rot)..],d=)` + `.set(t)` orange shouted letters. `c.grade=dict(exp=..)` and `c.fade=0..1` may be changed inside up(t). A cut inside a shot = switch camera/visibility at a time. Narration (n1..n15) and letters read aloud by the husband (l1..l3) are voice-over: no lip sync.
Sound names already planned: step_shoe step_rubber step_snow pop(one shouted letter) fold(a letter becomes readable) lamp_on lamp_off wind bump cloth paper stamp door_slide chalk pen chime rain bus_come bus_doors bus_go tap gulp whoosh drop. Invent others if needed and describe them in `note`.
Speed: `export OMP_NUM_THREADS=2 FILM_MODS=<your module>`; `$GO stills SHOT times small|half OUT.png` (small 640x360, half 960x540; at most ~9 frames per call). Other people render on the same 4 cores.
## Rules of the film
1. Written letters look as the person whose eyes we share sees them. Before she learns: strokes scattered (t=0), always the same shape for the same sign (keep font, size and seed identical). Digits and pictures are always readable.
2. Shouted words are orange paper letters (same paper as the scarf); always readable. No captions in the picture: they are added later at the bottom, so keep the lowest 12% of the frame free of anything important.
3. The husband's eyes are hidden by the brim until scene 5.
4. Handmade: puppets turn, tilt, bend and hop like paper on wires; soft anticipation before moves, small overshoot after; nothing slides without a reason. A held pose still breathes. Camera: slow push or slow slide, never fast.
5. Light tells the story: warm lamp light on faces, blue night around. Faces must always be readable: add `face_light` if they are dark. No pure black areas.
6. Composition like a picture book: one clear idea per shot, big shapes, foreground / middle / background layers.
