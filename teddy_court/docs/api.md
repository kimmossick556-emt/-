# Functions of the workshop

Collected from the source by `python reference.py`. Metres, degrees, z up, figures look toward −Y, their left hand is on +X.

## shoot.py

shoot.py - the camera department. Every shot is a class that inherits from Shot: class bear(Shot):                          # the name is the shot name in timeline.py def build(s): ...                      # puts up set, puppets, lamps once (s.cam exists already) def act(s,t): ...                      # moves everything to where it is at time t (seconds since the start of the shot) grade=dict(exposure=0.,bloom=.12)      # development, see DEV It is animated "on twos": act is called 12 times per second, the film runs with 24 pictures. Poses that do not change are photographed once. python shoot.py SHOT quick [t t t ...]   all poses of the shot (or only these) in seconds, without the renderer: right camera, right lamps and shadows, no fur, no glass, no bounced light. -> build/shots/SHOT_quick.jpg (every second pose, with the time); and post.py quick strip SHOT out.jpg shows it with writing and labels python shoot.py SHOT sheet [t t t ...]   moments of the shot on one picture (build/shots/SHOT_sheet.jpg) python shoot.py SHOT lo                  the whole shot, 234x416 (animatic); then look at it with post.py lo strip python shoot.py SHOT hi [part/parts]     the film, 1080x1920. Uses the lo pictures to find out which part of the picture moves: only that part is photographed again Shots live in the modules scenes_*.py.

- `k(t, *P, ease='io')` – key frames: k(t,(0.,a),(.5,b),(1.2,c,'out')) -> value at t. a value may be a number or a tuple. The third entry is the way INTO that key: lin io in out over(shoots over) snap hold(jumps)
- `pose_mix(A, B, x)` – between two poses (dicts of joint angles)
- `poses(t, *P, ease='io')` – key frames of whole poses: poses(t,(0.,A),(.4,B),(1.,C,'over')). a joint that is missing in a pose keeps the value of the pose before
- `loud(i, u)` – loudness 0..1 of line i, u seconds after its start
- `lips(i, u)` – mouth of the speaker of line i at u seconds after its start: (open 0..1, wide -1 round .. 1 broad)
- `saying(hot, i)` – start of line i inside the shot
- `word(hot, i, n)` – start of word n of line i inside the shot
- class `Shot` – 
  - `.at(p)` – where a point of the stage is in the picture: (x, y from the top) in 0..1
  - `.mark(**kw)` – remember points or numbers for the cutting room (post.py), e.g. s.mark(lamp=s.at((0,0,1)))
- `alive(o, v=1)` – tell the camera that the vertices of this object (or this material, with a changing value) are moved by act()

## stage.py

stage.py - what all shots of the trial share: the court with the white beam, the toy saucer, the empty block, the bear on his place, the judge on the tower. from stage import * N=Night(grow=1)            the court in her head (tower 2.4 m); Night(grow=0): the real little tent N=Night(grow=1,small=.55)  the same for wide pictures: bear, saucer and block are only .55 as big, so the tower looks four times as high N.C                        the set of court.py (hide, show, slit, light ...) N.beam(...)                the judge's torch: a round beam; N.front(): for cameras that look at the face of the accused; N.rim(...) N.bear                     the accused on his saucer, facing the tower J=judge(N,'lean')          the girl as a judge on top of the tower

- `saucer(parent=None, loc=(0, 0, 0))` – a small old enamel toy saucer, cream with a dark green rim
- `stool(parent=None, loc=(0.285, -0.015, 0), rot=11)` – the empty wooden block: the place of the lawyer. Nobody says so
- class `Night` – 
  - `.hand()` – where the judge holds the torch (outstretched, in front of the tower)
  - `.beam(at=None, r=None, hand=None, k=1.0, air=1.0, haze=1.0)` – the judge's torch: a round beam of radius r at the point `at` (default: around the chest of the bear) from the hand of the judge (or any point); k strength of the light, air: how much one sees the beam, haze: the blue cloud behind the judge
  - `.hold(G, **k)` – the beam starts in the torch that the judge G holds
  - `.front(hand=(0.24, 0.92, 1.62), rim=1.0, side=1)` – for cameras on the tower's side that look at the face of the accused (toward -Y, the closed slit of the tent behind him): the tower is taken away, the torch comes down a little so that it lights his face
  - `.behind(h=0.75, k=1.0)` – light behind the judge, so that head and shoulders stand black before it. h: height of her shoulders above the quilts
  - `.rim(k=1.0, side=1)` – a thin cold light from behind for whoever stands at the origin and is seen from the front (camera toward -Y)
- `hold_hammer(G, side='R')` – the toy hammer in her fist; handle across the palm, the head sticks out on the side of the thumb
- `hold_torch(G, side='L', down=True, power=None)` – the torch in her fist (without peg and cord). down True: it shines out on the side of the little finger (arm stretched out, light falls down); False: on the side of the thumb (under her own chin)
- `judge(N, pose='lean', head=None, torch_=True, hammer_=True, up=0.0, **k)` – the girl on top of the tower (or on the real heap), behind the table, the torch in her stretched left hand, the hammer in the right one. Afterwards: G.reach(...), N.hold(G) lets the beam start in the torch

## court.py

court.py - the court. One set: under one light a noir courtroom, under another a child's blanket tent. Metres, z up; origin = centre of the plate of light, the tent opens at y=-0.80, the back wall hangs at y=+1.45, walls x=+-1.0, ridge z=1.65, the tower of quilts fills x=-0.42..0.42, y=0.70..1.35, z=0..0.80; the table on it is 0.22 high. C=court(); C.noir(1); C.slit(.05,.02); C.hide('front')           # see class Court for everything that can be done with it Cloth, puffs and wrinkles are simulated once (about a minute) and kept in build/court/; afterwards the set is built in a few seconds.

- class `Court` – The set with its lamps. Parts (for hide/show): floor room front left right back roof rack chairs tower table crate gallery torch. Joints: .root, .pile (goes up and down with grow), .seat (where the judge sits, on the quilts), .desk (middle of the table top), .crate, .torch Places for actors: .places (name -> x,y,z,turn in degrees). Lights: noir climb stripes tent night morning; each has a strength and they add up.
  - `.hide(*names, solid=False)` – make parts invisible for the camera; they still stop and reflect light. solid=True takes them away completely
  - `.show(*names)` – bring parts back (without names: everything)
  - `.slit(floor=0.0, top=0.0)` – open the two blankets at the front: width of the gap in metres at the floor and at the top (0..1.2)
  - `.grow(k)` – how the accused sees it: 0 = the real heap of quilts (0.80 high), 1 = a tower (2.40 high): two more heaps rise through the floor, tent and chairs stretch with it
  - `.open_crate(on=True)` – the witness box with its open side up (the witness stands in it) or down (stands on it)
  - `.noir(k=1.0, spot_to=None, spot_size=None, spot_from=None, beam=None, haze=None)` – hard warm plate of light on the accused, cold rim behind the judge, black around. k: strength; spot_to: point that is lit (default the origin); spot_size: radius of the plate in metres (0.19); spot_from: the lamp (default high in the front of the tent); beam, haze: how strongly the light is seen in the air (1 = normal, 0 = clear air)
  - `.climb(t, face=None)` – 0..1: the plate of light leaves the accused, crosses the floor, climbs the tower quilt by quilt and stops on the judge's face. face: the point where it ends (default the seat, 0.33 above the quilts)
  - `.stripes(on=1.0)` – hard diagonal bars of shadow and light over the tower, as if a lamp shone through the clothes rack. on: strength 0..1
  - `.tent(k=1.0)` – the lamp opens: warm soft light, everything can be read. k: strength
  - `.night(k=1.0)` – the torch alone lights the tent. k: strength
  - `.morning(k=1.0)` – white sun through the opening and the blankets, bluish shade; the prints are fresh. k: strength
  - `.light(**k)` – set several lights at once and all others to 0, e.g. light(noir=.3,tent=.7)
- `court(parent=None, loc=(0, 0, 0), fluff=1.0)` – build the court. fluff: share of the fibres on the quilts (1 = all)

## toys.py

toys.py - the plush cast. Every toy is a set of rigid stuffed parts on joints, like a stop-motion puppet.

- class `Puppet` – named joints + named parts. pose(head=(x,y,z), ...) sets angles in degrees
- `bear(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fur=1.0, color='#c98d58', light='#f0d9b0', smile=False)` – the accused: an old teddy bear with a sewn-up mouth

## dino.py

dino.py - the prosecutor: an old-fashioned corduroy tyrannosaurus with an adult's necktie.

- class `Dino` – the puppet of dino(): a Puppet plus gaze(), drape() ...
  - `.shift(**k)` – like Puppet.shift, in metres; the pupils glide over the eyeball: shift(pupilL=(.005,0,-.002)) looks to +x and down
  - `.place(loc=None, rot=None)` – moves the whole toy and lets the tie follow
  - `.gaze(x=0.0, z=0.0)` – both pupils, in metres on the eyeball: x>0 to his left (+x), z>0 up; useful: x -.007...007, z -.005...005
  - `.look(p, amount=1.0)` – both pupils toward a point of the world, as far as they can turn
  - `.face(lids=0.35, low=0.0, frown=0.5, lift=0.0, liftL=None, liftR=None, tilt=0.0)` – lids 0 wide open ... .5 half ... 1 closed; low 0..1 the lower lids come up; frown -1 (worried) .. 1 (angry); lift -1..1 brows up, liftL/liftR for one of them; tilt: slant of the lid edges in degrees, inner corner down
  - `.point(side, p, amount=1.0, curl=1.0)` – aims the arm 'L' or 'R' straight at a point of the world. amount 0 rest ... 1 stretched; curl folds the second claw away, so that one finger points
  - `.hull(arms=True)` – points of all stuffed parts in the space of the root
  - `.fall(t, to=1, loc=(0, 0, 0), turn=0.0)` – tips over stiffly to his left (to=1) or right (to=-1): t=0 stands at loc, t=1 lies on his side. He rolls over the edge of the foot without sliding. turn: heading in degrees
  - `.drape()` – lets the tie fall: from the knot over the belly down to the floor, where the rest of it lies. Called by pose() and shift(); call it yourself after moving the root by hand
- `dino(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fur=1.0)` – the prosecutor

## rabbit.py

rabbit.py - the witness: an old rabbit sewn from thin washed-out cotton, with very long ears that let the light through.

- class `Rabbit` – the witness as a puppet. Set the pose first; the last call of every frame is hang() (or lift, cap, limp), because the ears are heavy cloth and have to fall anew
  - `.obstacles(own=True, free=())` – everything an ear can lie on, as seen from the head: his own body and the list s.world (shapes of petforge.sdf in world space, or pairs (shape, object) in the space of that object)
  - `.fall(c, d0=None, pull=(0, 0, -1), stiff=1.0, pins=(), face=None, coll=None, its=45, start=None, gap=0.0032, lie=0.7, rub=2.5, step=0.7)` – statics of one ear as a heavy strip on obstacles; sets its joints. d0: direction in which it leaves the head, pull: weight (head space), pins: [(distance from the root, point, strength)], face: where the pink side wants to look: function(link positions 0..1) -> vectors
  - `.hang(perk=0.0, sway=(0, 0), turn=28.0, sides='LR', stiff=1.0, apart=0.027, stretch=1.0, pins=(), free=(), pinch=None, lay=None)` – the ears fall by their own weight over head, shoulders and knees. perk 0..1: raised by the muscles that a cloth rabbit does not have (1 = they stand up), sway (x, y): pushed to his left / backwards, in parts of their weight, turn: the pink side looks inward by so many degrees at the top and outward at the tip, apart: distance they keep from his middle (0 = they may cross), stretch: 1.1 = ten percent longer than sewn, lay: for ears on a floor, dict(L=(a,b),R=(a,b)): laid out flat in the direction a (degrees around z, 0 = his left) and curving to b at the tip
  - `.reach(c, P, palm=(0, 0, -1), elbow=(0.7, 0.25, -1.0), k=1.0)` – bring a paw to the point P (space of the hips) by bending shoulder and elbow. palm: where the inside of the paw looks, elbow: where the elbow points (x = outward), k: 0..1 mix with the present pose
  - `.at(j, p, to='hips')` – a point p of the joint j seen from the joint `to` ('world' = world)
  - `.sit(edge=False, lean=4.0, arms=True)` – sitting: the root is the point on the seat. edge: on the rim of a box (rim 3 cm in front of the root, y = -.03), lower legs and feet hanging; lean: body forward in degrees; arms: paws in the lap
  - `.stand(lean=0.0)` – standing on the point of the root, arms hanging
  - `.lift(k=1.0, c='L', hold=0.125, to=(0.086, -0.06, 0.247), turn=0.0, **q)` – he takes one ear in his paw and lifts it into the light. k 0..1: from the hanging ear to the raised paw, hold: where he grips it (metres from the root), to: raised place of the paw (space of the hips, x = outward), turn: as in hang(), for the lifted ear
  - `.gaze(side=0.0, up=0.0, lids=None, brow=None)` – eyes only: the beads slide in their hollows. side, up: -1..1 (side + = his left, up + = up; 1 = 3.4 mm). The lids follow unless lids (0 closed .. 1 wide, .72 = calm) is given; brow -1 (stern) .. 1 (anxious)
  - `.lid(c, open_=0.72)` – one lid ('L' or 'R'): 0 = closed, .72 = calm, 1 = wide open
  - `.blink(k=1.0)` – close both lids by the share k (0..1) of what they are open now; call it after gaze()
  - `.look(up=0.0, side=0.0, tilt=0.0, eyes=None, **k)` – turn neck and head: up, side, tilt in degrees (up + = up, side + = to his left, tilt + = toward his left shoulder); eyes=(side, up) sets the beads too (see gaze)
  - `.tremble(i, k=1.0)` – shiver on top of the present pose. i: number of the film pose (any integer gives another small shake, always the same one), k: strength (1 = clearly afraid, .3 = hardly to be seen). Call it before hang()
  - `.state()` – remember the whole pose (all joints, mouth); mix(a, b, t) goes from one to the other
  - `.mix(a, b, t)` – pose between two states a and b (t 0..1); ears included, so hang() is not needed for small ways
  - `.bow(k=1.0)` – on the witness box, ashamed: sitting on the edge, bent forward, head deep down, so that both ears hang freely in front of knees and box. k 1 = lowest, 0 = sitting up; from here his eyes and then his head can climb
  - `.limp(how='sit', edge=False)` – only a toy: nobody plays him. how: 'sit' (sunk together where he sits; edge as in sit()), 'side' (lying on his left side, face to the camera), 'back' (lying on his back, head away from the camera). Ends with hang()
  - `.cap(centre, radii=(0.15, 0.142, 0.16), yaw=0.0, up=17.0, ear_at=(0.15, 0.0, -0.02), gap=0.0035, face_up=4.0, swing=0.0, stretch=1.18, press=1.0)` – he hangs on the back of a child's head like a cap: face backwards, body dangling, his ears pulled round her head over both of hers. centre, radii: her head with the hair (an ellipsoid; she looks toward -Y) in the space of his parent, so that he follows if he is a child of her head joint; yaw: her turn around z in degrees; up: how high on the back of the head he sits, in degrees; ear_at: her left ear seen from the centre; gap: air above the hair; swing: body to his left in degrees; stretch: how much the pulled ears give; press: 1 = the ends lie tight on her head (her hands press them), 0 = they hang free
  - `.mouth(k=0.0, wide=0.0)` – speak: k 0..1 opens the little mouth under the Y (up to 7 mm), wide -1..1 makes it narrow (o, u) or broad (i, e)
- `rabbit(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fuzz=1.0)` – the witness. fuzz: amount of the short fluff (1 = as filmed)
- `cap(R, head_centre, **k)` – hang the rabbit R on the back of a child's head like a cap; see Rabbit.cap for the options

## props.py

props.py - the gallery and the prop box: duck, robot, octopus, whale; hammer, sock, evidence bag, torch, clothes-peg, backpack, books, blocks. Everything looks toward -Y, stands on z=0 and is measured in metres.

- `sock_mat(ide='in', uv=False, stitch=0.0045)` – mustard knitting. side: 'in' = the inside (ripples), as on the inside-out sock; 'out' = the smooth side with V stitches (for the sock on the foot). uv False: the pattern is projected in object space and fits any solid(); True: for meshes with coordinates in tiles of 16 stitches x 20 rows. stitch: width of one stitch in metres
- `sock(kind='flat', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fuzz=1.0)` – father's mustard sock, knitted and turned inside out. kind 'flat': lying on its side on the floor (z=0), cuff toward +Y, toe toward +X, about 0.20 x 0.18; 'hat': pulled halfway onto the top of the head of bear(), between the ears; the toe flops to the bear's left hand side (+X). Use parent=B.j['head'], then S.tuck(B) presses the fur under it (S.tuck(B,False) lets it rise again); 'bag': standing upright as in the evidence bag, sole at z=0.014
- `peg(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, color='#b08a5e', open_=0.0, seed=0)` – a wooden clothes-peg, 0.072 long. The origin is the round notch of the jaws (put it on the middle of a bar with a diameter of up to 0.008), the jaws point down (-Z) and end at z=-0.016, the legs point up. It opens along Y. .open(0..1) presses the legs together
- `bag(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, drop=0.3, with_peg=True, figure=1)` – exhibit 1: a clear zip bag 0.20 x 0.28 with the inside-out sock, a paper tag with the hand-drawn figure 1, on a white thread that hangs from a clothes-peg. The origin is the bar in the notch of the peg; the bag's upper edge is drop + 0.016 below it. The bag shows its front to -Y. joints: swing (+x: the bag swings to the back, +Y; +y: to its right, -X), spin (z: turns thread and bag), hang (x,y: the bag nods at the end of its thread, use it with a delay), tag (x,y,z: the paper tag)
- `duck(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, string=True)` – a wooden pull-along duck, 0.22 high, 0.27 long, old paint in off-white and dull green. joints: neck (at the body), head (at the top of the neck), beak (x>0 opens it), tip (the whole duck, use .tip), wheelFL FR BL BR. look(turn,up,tilt); .tip(angle): the stiff duck tips over on its wheels, >0 to its left (+X), it rolls on its corners and never sinks into the floor; .faint(t,side): the whole faint for t=0..1 (sways, falls, knocks, lies still); .roll(d): drives d metres forward on slightly crooked wheels
- `octopus(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fur=1.0)` – an octopus sewn from plum-coloured felt, 0.21 high, arms spread to about 0.36, slightly offended. joints: head (on the ring of arms), arm1..arm8 (at the body) and tip1..tip8 (half way); arm1 is front left of the picture's middle (its own right), then they go round over its left hand side; x<0 lifts an arm, z swings it sideways. lidL lidR (x<0 opens, x>0 shuts), browL browR, eyeL eyeR, mouth. look(turn,up,tilt); .arms(f): f(k)->((x,y,z) of arm, (x,y,z) of tip) for k=1..8, added to the limp pose; .hand(k,h): lifts arm k, h=0..1, as if it asked for the floor
- `robot(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0)` – a robot that a child has made from two small cardboard boxes, foil, bottle caps and buttons, 0.24 high plus an antenna of wire (0.31). joints: body (at the legs), head (at the neck), armL armR (at the shoulders, x<0 swings forward and up), claw L R (hands), antenna. look(turn,up,tilt)
- `whale(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fur=1.0)` – a small whale knitted from dark grey-blue wool with a cream belly, 0.23 long, tail fin at 0.17, a little fountain of white yarn on its head. joints: body (the whole whale; use look() or lean(), which keep the belly on the floor), tail (x>0 lowers, x<0 lifts the fin), finL finR, spout, eyeL eyeR lidL lidR. look(turn,up,tilt): turns and tilts the whole body; .lean(x,y,z): the same as angles in degrees
- `hammer(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0)` – a squeaky toy hammer, 0.26 long: two cream accordion heads of soft matt rubber on a dull green handle, mended with cloth tape. The origin is the middle of the grip; the handle points up (+Z), the heads look to -Y (side -1, the striking one) and +Y (side +1). To strike forward turn the root about x: +90 lays it down with side -1 on the table. .squash(side,v): v=0..1 presses that accordion together (the face plate comes nearer to the handle, the folds bulge); .reach(side): present distance of the face from the axis of the handle (0.068 at rest, about 0.034 squashed); .face(side): the middle of the face in the world. HEAD height above the origin: 0.168
- `torch(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, on=True, power=None, angle=26.0, color='#ffe0b4')` – an ordinary household torch, dark grey and worn, 0.165 long, hanging lens down by its cord from a wooden clothes-peg. The origin is the bar in the notch of the peg; the lens is 0.215 below. joints: swing (x>0 swings the lens toward +Y, y>0 toward -X), roll (z, turns the torch round its own axis). .on(True|False): glowing lens; .aim(point): lets the torch point at a point of the world (overwrites swing); .lens(): (position, direction) of the light in the world; power: if given (watts), a SPOT lamp of that angle hangs in the lens as .lamp and goes on and off with it
- `backpack(kind='standing', parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, chest=(0.13, 0.1), coat=0.022, shoulder=0.085)` – a small child's backpack of thick sky-blue cloth with a zip, a front pocket with a felt cloud, two straps and a toothbrush that sticks out at the top; 0.21 wide, 0.26 high (0.31 with the brush), 0.12 deep. kind 'standing': on the floor (z=0), pocket toward -Y, the straps lie loosely behind and beside it. kind 'worn': the origin is the place between the shoulder blades on the outside of the coat of a child that looks to -Y; the pack hangs behind it (+Y, pocket toward +Y) and the straps .p['strapL'], .p['strapR'] go over the shoulders, down the chest and under the arms back to the pack. chest: half width and half depth of the chest, coat: thickness of the coat over it, shoulder: height of the top of the shoulders above the origin. joints: pack (x,y,z: the pack swings on its straps), brush (x,y)
- `book(look=0, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, size=(0.15, 0.19, 0.017), open_=False)` – a picture book without letters, lying on its back on the floor (z=0): cover up, top toward +Y, spine toward -X. look 0..4: moon, house, boat, tree, fish in five quiet colours; size: width, height, thickness; open_: lies open with a picture on every page. Put rot=(90,0,0) to stand it up
- `block(look=0, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, size=0.045)` – a wooden building block, a cube of 0.045 with chipped paint and a simple shape on every side (no letters). look: 0.. gives different colours and shapes; stands on z=0

## girl_body.py

girl_body.py - the girl of seven: felt body, cream pyjamas, her father's coat, her mother's scarf. The clothes are really sewn: flat panels, seams, hems, buttons. Whenever a joint has moved, a small cloth solver of our own (girl_body.cpp) lets them fall and fold again on the body, on the floor and on everything that was given to around().

- class `Girl` – see girl()
  - `.frames(q, home=False)` – world matrix of every joint for the pose q (home: without the place of the root)
  - `.shapes(M, gap=0.003, head=False, t=1.0, who=None)` – the body and everything around it as a table of simple shapes for the solver. t: 0..1 how far the things around have arrived, who: the garment that asks
  - `.around(*things)` – everything the clothes must not go through, in world metres (at: joint name, object or None = the world): ('floor',z)  ('box',(x0,y0,z0),(x1,y1,z1),round)  ('table',(x0,y0,z0),(x1,y1,z1),round) = a board on which sleeves and scarf come to lie  ('ball',at,centre,radii)  ('rod',at,a,b,radius)  ('slab',at,centre,half sizes,round)
  - `.pair(**k)` – like pose(), for both sides at once: pair(arm=(x,y,z)) sets armL to (x,y,z) and armR to its mirror image (x,-y,-z)
  - `.sleeve(side, v)` – 0: the hand is hidden deep in the hanging sleeve of the coat .. 1: the sleeve is pushed back, the hand sticks out
  - `.hand(side, kind)` – kind: flat (raised as in school), relaxed, hold (round a stick), press (flat against the head), or None
  - `.reach(side, to, elbow=(0.5, 0.6, -1.0), fingers=None, palm=None, at=None)` – bends the arm so that the wrist comes to the point `to` (or as near as the arm is long). at: None = points and directions are given in the axes of the world, or the name of a joint, e.g. 'root', 'neck'. elbow: where the elbow points, fingers, palm: where the fingers point and the palm looks; x of the three directions is always outwards (away from the middle of her body). Without fingers and palm the hand follows the forearm
  - `.tread(side, to, knee=(0.15, -1, 0.2), toes=None, sole=None, at=None)` – the same for a leg: the ankle comes to the point `to` (.048 above the ground when she stands), knee: where the knee points, toes, sole: where the toes point and the sole looks
  - `.take(name)` – sets all joints to one of the tested poses (call settle() afterwards, or drape() if it is a small change): stand, together (feet side by side), sit (cross-legged; the seat is .395 above the root), judge (sit, both hands on a table .615 above the root), gavel (the same, right hand up with the hammer), lean (judge, bent far over the table), school (right hand up as in school, standing), ears (both hands on the ears, shoulders up), hug (arms round a toy that sits at (0,-.165,-.10) from the joint chest), walk (a step, left foot in front), lie (on her back; turn the root by rot=(-90,0,0) and put it .075 above the floor)
  - `.straps(color='#7fc4ea', wide=0.028, half=0.07, over=0.128, top=0.085, low=-0.08)` – two padded straps of a backpack, sewn on to the outermost garment so that they follow every fold; call it once, before settle(). half, over: distance of the straps from the middle at the backpack and on the shoulder, top, low: height of their ends on the back, measured from the joint pack. returns the two straps
  - `.wear(coat=None, scarf=None)` – take coat or scarf off (False) or put them on (True). afterwards call settle()
  - `.show(on=True)` – hide the whole girl (False) or bring back exactly what was visible before (True)
  - `.settle(steps=220, path=18, **pose)` – dress her again in the present pose (or in pose(...)): the clothes start from the sewing pattern, everything in around() comes from below. Slow (2-4 s) the first time, then kept on disk. Every later pose starts from this state, so call it once per shot, in the main pose of the shot
  - `.drape(path=6, steps=90, force=False)` – let the clothes follow the present pose. Runs by itself before every render if something has moved; about 1 s
- `soft(toy)` – what a toy of the workshop (bear) looks like to the clothes: things for around()
- `girl(head=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), coat=True, scarf=True)` – the girl. head: function(parent) that builds the head at the neck joint (without it: a plain stand-in)

## heads_a.py

heads_a.py - the girl, design A: a needle-felted head with a home-cut bob of black yarn. The skin is one piece of felt: its rings begin inside the mouth, form the lips and run on to the back of the head. So a mouth is never a sticker, it is an opening in the wool, and the peach fuzz stays rooted in the skin when face(...) moves it.

- class `Girl` – see girl_head()
  - `.on(x, z, h=0.0)` – points on the face at x,z, h above the skin
  - `.beside(a, z, h=0.0)` – a point h above the skin at the angle a (0 = front, 90 = her left side) and the height z
  - `.scalp(P)` – 0 = skin, 1 = under the hair
  - `.tone(P, blush=0.5)` – colour of the wool at the points P: warm skin, uneven, with blush worked into cheeks, nose and chin
  - `.sway(dx=0.0, dy=0.0)` – the hanging hair swings or lags behind: dx, dy = how far the tips move (metres, useful up to .025) along the axes of the head
  - `.hair(wild=0.0, flat=None)` – wild 0..1: combed .. hair on end, as in the morning; flat True: cowlick and loose wisps are gone, for the scarf
- `girl_head(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), fuzz=1.0)` – the head of the girl

## parents_body.py

parents_body.py - the bodies of father and mother: felt dolls in real cloth, and feet() for pictures in which only feet are seen. F=father(head); F.root.location=(0,.2,0); F.crawl(0.,look=(0,-.9,1.)); F.foot_up(1.)      M=mother(head); M.kneel(raise_='R')      S=feet('child'); S.wiggle(.3) The clothes are sewn from flat pattern pieces and fall by gravity: a small model of threads and weight (numba) lays them on the body again for every pose, so the folds at elbows, knees and waist are true folds. All that belongs to a cloth (fuzz, yarn, seams, buttons) rides on it. This happens by itself before every picture; P.settle() does it at once.

- class `Person` – a Puppet that wears cloth. floor: height of the ground (world z) that cloth cannot pass, None = no ground. steps: how long the cloth falls for each picture
  - `.fk(bind=None)` – matrices of all joints seen from the root. bind: dict of angles instead of the present pose
  - `.way(bind)` – a function t -> matrices of the joints on the way from the pose 'bind' (t=0) to the present one (t=1), and the largest angle on that way in degrees
  - `.settle(force=False)` – let skin, clothes and all that rides on them follow the present pose (done by itself before every picture)
  - `.aim(k, R)` – turn joint k so that its axes stand as the matrix R (seen from the root)
  - `.reach(side, to, bow=None, kind=None, yaw=0.0, flat=None)` – put the wrist of arm 'L' or 'R' on the point to (it stays there when you call this again after moving the body). bow: where the elbow points (default: back, a little out), kind: kind of hand, flat: palm on the ground (default for the kind 'floor', then to=(x,y) is enough), yaw: turn of the fingers, + = inward
  - `.step(side, to, bow=None, yaw=0.0, pitch=0.0)` – put the ankle of leg 'L' or 'R' on the point to; (x,y) = the foot stands on the ground. bow: where the knee points, yaw: toes outward, pitch: heel up
  - `.knee(side, x, y, foot=80.0, out=0.0, lift=0.0)` – kneel: the knee of leg 'L' or 'R' goes to (x,y) under or before the hip, the shin lies behind it on the ground. foot: how far the foot is stretched, out: shin turned outward, lift: height of the knee above the ground
  - `.look(to, amount=1.0, roll=0.0, most=(62, 50, 86))` – turn the head toward a point (seen from the root). amount: 0..1, roll: head tilted (+ = toward its left shoulder), most: how far the neck lets it go up, down and sideways from where the body faces. Upright and on all fours the head stays upright, on the back it rolls on the pillow
  - `.rest_pose()` – all joints back to standing, toes too
  - `.crawl(d=0.0, stride=0.24, look=None, trunk=(77, 3, 0), low=0.0, wide=0.0, sway=1.0)` – on all fours, facing -Y; the root is the point on the ground under the belly. d: distance crawled so far (metres): hands and knees step in turn and stay where they are on the ground while you move the root by d along its -Y axis. look: point to look at, trunk: bend of hips, spine and chest, low: hips lower by this much, wide: hands and knees further apart
  - `.kneel(sit=0.0, lean=4.0, raise_=None, up=1.0, look=None, turn_=0.0)` – on the knees, facing -Y; the root is on the ground under the hips. sit: 0 = upright on the knees, 1 = sitting on the heels, lean: trunk bent forward, raise_: 'L' or 'R' = this hand is raised as in school, up: how far (0..1), turn_: trunk twisted
  - `.school(side='R', up=1.0, bend=16.0)` – raise a hand as in school: arm beside the ear, flat hand, palm forward. up: 0 = hanging, 1 = high; bend: elbow
  - `.lie(head=10.0, arms=14.0, apart=6.0, turn_=(8.0, 8.0), hands='relaxed')` – on the back, feet toward -Y, face up; the root is on the ground under the hips. head: how far it is raised as by a pillow, arms: distance of the arms from the body, apart: legs, turn_: toes outward (left, right)
  - `.feet_pose(lying=None, roll=(12.0, 12.0), spread=0.0, nod=(0.0, 0.0))` – for feet(): lying on the back or standing. roll: how far the feet (left, right) fall outward, spread: legs apart (degrees), nod: + = toes away from the shin
  - `.wiggle(t, amount=16.0, side='LR', seed=0)` – toes play. t: time in seconds, amount: degrees; the big toe leads, the others follow; in the sock the whole tip nods
  - `.foot_up(t, side='L', turn_=48.0, high=1.0, nod=0.0)` – call it after crawl(): the foot rises slowly behind him. t: 0 = on the ground, 1 = up. turn_: 0 = heel first, sole and toes toward a camera behind him, 48 = half profile (sole, darned spot and loose ends to be seen), 75 = profile like a periscope; high: .6 ... 1.4, nod: the tip of the sock nods (degrees)
  - `.slippers(on=True, side='LR')` – mother only: slippers on or off; without them her bare feet stand .0105 lower (see P.sole)
  - `.hand(side, kind)` – side 'L' or 'R'; kind: flat (stretched, as in school), relaxed, floor (palm on the ground), hold (closed round something thin)
- `feet(who='father', lying=True, slippers=False, parent=None, loc=(0, 0, 0), rot=(0, 0, 0))` – only the lower legs and feet, for the pictures in which nothing else is seen. who: 'father' (left foot in the mustard sock, right one bare), 'mother', 'child' (seven years old, bare, pyjama hems). lying: on the back, feet toward -Y, heels on the ground, soles to a camera at -Y; the root is on the ground under the heels, the legs go back to y=+0.3. Otherwise standing, facing -Y, the root between the ankles. slippers: mother's. Joints: shinL/R (lying: x -90, y = roll of the whole leg, + = toes toward +X, z = leg to the side), footL/R (x + = toes away from the shin, z + = toes toward +X, y = tilt), toesL/R (all toes together, or the tip of the sock), toe1L..toe5R (1 = big toe; x + = curled down). P.wiggle(...) moves the toes
- `father(head=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0))` – the father, 1.66 m standing, facing -Y, soles on z=0: white T-shirt, grey sweatpants, right foot bare, mustard sock inside out on the left foot. returns a Person (a Puppet). head: function head(parent) that builds the head at the neck joint; without it a plain stand-in is made. What it returns is kept in P.head. Joints (angles in degrees, all 0 = standing straight, limbs hang along -Z; limbs: x- = forward, x+ = backward, z = turn about their own length): hips (also moves the whole body: shift(hips=(dx,dy,dz))), spine, chest: x+ = bent forward, z+ = turned to his left; neck: x- = up, x+ = down, z+ = to his left armL/R: x -90 = forward, left y- and right y+ = to the side; foreL/R: x 0 ... -140 = elbow bends; handL/R: x- = fingers up, z = turn thighL/R: x- = forward; shinL/R: x 0 ... 150 = knee bends; footL/R: x+ = toes down; toesL/R: x- = toes up; toe1R ... toe5R (1 = big toe): x+ = curls Hands: hand(side,kind) with 'flat', 'relaxed', 'floor' (the wrist .040 above the ground), 'hold'. Ready acting: rest_pose, crawl, foot_up, kneel, school, lie, look, reach, step, knee, wiggle (see there). floor: world height of the ground for the cloth (None = none). The clothes fall into place by themselves before each picture; P.settle() does it at once
- `mother(head=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0))` – the mother, 1.56 m standing: hand-knitted oatmeal cardigan over a cream shirt, dark green trousers, open felt slippers (P.slippers(False) takes them off, her feet are bare). Joints, hands and acting as in father(); both feet have toes toe1L ... toe5R

## labels.py

labels.py - everything written is sewn: name labels, title, the last label. The letters are embroidered stitch by stitch. embroider(rows, font, h, ...)     letters of thread lying in the x-z plane, facing -Y nametag(text)                     cotton tape with a name, hanging on a thread title()                           the title of the film as a patch care_label(rows)                  the woven label in the last picture python labels.py                  photographs all of them with a transparent ground -> build/labels/*.png

- `nametag(text, color='#1d1712', tape_='#e6d9ba', parent=None, h=27.0)` – the name of somebody in court. returns the joint; hangs on two threads
- `title(rows=('피고인', '곰돌이'), parent=None, h=100.0, color='#f5e8cc', back='#17120f')` – the title: big satin letters on a patch of dark felt that follows them
- `care_label(rows=('이 영상은', '생성형 AI 기반으로', '만들어졌습니다'), parent=None, h=11.5, color='#2a241f', ribbon='#f1ead9')` – the woven label that is sewn into the sock: the sentence that the contest demands

## felt.py

felt.py - a workshop for plush toys and felt dolls. Everything is made by code: shapes, fibres, threads, cloth, lamps. Blender (as a Python module) is only the camera and the light: no model files, no pictures, no image generator. Metres, z up, a figure looks toward -Y (toward the camera), its left hand is on +X.

- `mat(kind, color, scale=None, bump=None, tone=None, mottle=None, rough=0.95, sheen=0.35, blush=None, blushc='#d8574a', trans=0.0, sss=0.0, key=None, color2=None, spec=0.12)` – kind: wool cloth knit card wood. scale = how many texture tiles per metre
- `ball(name, r, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=40, power=1.0)` – ellipsoid; power<1 makes it boxier
- `solid(name, node, material, cell=0.004, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), attrs=None)` – mesh of a signed distance shape (petforge.sdf). attrs: {name: function(points)->0..1}
- `tube(name, P, r, material, parent=None, seg=8, closed=False, cap=True, loc=(0, 0, 0), rot=(0, 0, 0), flat=None, up=None)` – round tube along points; r: one radius or one per point; flat: squash across the up direction
- `bez(P, n=24, tension=0.5, closed=False)` – smooth curve through points
- `thread(name, P, r, material, parent=None, ply=2, twist=5.5, seg=6, n=None, loc=(0, 0, 0), rot=(0, 0, 0))` – twisted yarn along a line: plies wound around each other. twist: length of one turn in radii*pi
- `fluff(o, n, L, r, color, seed=0, spread=0.5, curl=0.8, flow=None, keep=None, pts=4, vary=0.35, clump=0.0, lift=1.0, material=None)` – short fibres standing on the surface of an object. n: how many, L: length, r: radius at the root, flow: direction (vector) they are combed to, keep: function(points)->bool
- `lamp(kind, loc, to=(0, 0, 0), power=100.0, color='#ffffff', size=0.1, angle=30.0, blend=0.2, parent=None, sizey=None)` – kind: SPOT AREA POINT SUN
- class `Cam` – look(eye, target, width angle in degrees). blur: f-number of the lens, focus: a point or None for the target
