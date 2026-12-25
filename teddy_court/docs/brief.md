# 「피고인 곰돌이」 – workshop brief

A vertical short drama (1080×1920, about 150 s) that looks like a stop-motion film with handmade toys and felt dolls.
Every shape, fibre, thread and lamp is made by our own Python code; Blender's Cycles (as a Python module, CPU) is only the camera and the light.
No downloaded models, textures or pictures, no image/video generator, no other AI service, no brand, logo or known character.

## The story in short (final version)

Night. A monumental courtroom. A gigantic judge in silhouette holds one hard white beam on a tiny teddy bear: "피고인 곰돌이. 일어나세요." – "…이게, 일어난 건데요." He is accused of having made Mom and Dad quarrel. The prosecutor is a vain dinosaur with an adult's necktie and arms that are too short. Exhibit 1: one mustard sock, taken off inside out. The bear asks: "…변호사는요?" (and my lawyer?) – "정숙."
The witness, a rabbit with long cloth ears, was "holding ears shut". Not his own: the judge's. But his ears are only cloth, so everything was heard: "애만 아니었으면, 벌써 헤어졌어." (If it weren't for the kid we'd have split up long ago.) The prosecutor: then the culprit is that kid! Raise your hand! The bear jumps up: it was me! The prosecutor, very quietly: "피고인. 지금… 누굴 감싸는 겁니까." (Whom are you protecting?) The light leaves the bear and climbs the tower: the judge is a girl of seven in her father's black coat with her mother's red scarf as a wig. "…저요." (Me.)
She lets go of the torch; it rolls and shows the truth: a tent of blankets, a pile of quilts, a folding table, toys that are only toys. She has spoken every voice herself.
She acquits the bear, stands on the empty saucer herself and sentences herself to leave home. "…이의, 있습니까?" (Any objection?) Five seconds of nothing. Then, from the dark slit of the tent, the first voice that is not hers: "…이의 있습니다."
Her father crawls in: "…변호사입니다." Evidence? His big foot rises behind him: the other mustard sock. "양말은 제가 뒤집어 벗었습니다." Mother: "말은, 둘이 같이, 뒤집어 벗었고요." (The words we turned inside out together.) The girl: "그럼, 둘이 같이. 뒤집으세요." Four hands turn the sock right side out, and the sentence with it: "네가 있어서," – "아직, 같이 있는 거야." – "그럼, 저는요?" – both: "무죄." – "…탕."
Morning, same camera as the first shot: the bear sits in the judge's place, the father lies in the circle of sun with a sock on his head. "피고인 아빠. 일어나세요." – "…이게, 일어난 건데요."

**Notes for the maker of the rooms (`rooms.py`)** – they go before what your task says, because the story has been finished in the meantime:
- **Your task has changed. All three rooms exist already**, written by the director in the meantime: `engine/gap.py` (gap, quarrel(t), apart, camera, beside), `engine/living.py` (the crime-scene photograph) and the picture from outside is made with the court's own tent (`stage.Tent().outside()`). Do not write `rooms.py`. Your work now: be the set dresser of `gap.py` and `living.py`. Look at real pictures of both (540x960, half=6; test files of the director: `/tmp/claude-0/s/359595995481/scratchpad/court/t/gap2.py`, `liv.py`), judge them like an art director and make the materials and details richer without changing composition, functions, places, or the acting: wallpaper (seams of the paper, a slightly darker patch, a light switch in the shade), skirting board, door leaf (panel, a child's height marks scratched in, handle), dust on the floor, the sofa's fabric and seams, threads, a coin or a crumb under the sofa in the photograph, better chalk. Few, true things. Building may take at most 5 s each. Finish within about 40 minutes.
- `gap()`: the bright strip between door and door post is the heart of the film. Two huge shadows quarrel on the wall. The mother's shadow holds a sock in her raised hand. `quarrel(t)`, t in seconds: 0 … 1.75 quarrel; at 1.75 she throws the sock down: from there on it is no shadow any more but a real mustard sock (use `sock('hat')` and `sock_mat()` of `props.py` if they exist, otherwise a stand-in) that tumbles down through the strip and lands at 2.35 on the head of the teddy bear (`bear()` of `toys.py`, sitting on the floor in the strip of light, seen from the front, at the bottom of the picture but above the lowest fifth). `quarrel(None)` or `apart()`: the second state: both shadows stand back to back, far apart, motionless, the bear with the sock on his head between them. No girl in this picture: the camera itself stands where she hides, in the dark room. Leave the two edges of the picture black.
- a second, close camera in the same dark room, next to the gap: the back of a child's head with the rabbit hanging on it like a cap, two small hands pressing his ears; you only prepare light and camera for it (a dark ellipsoid as stand-in); one narrow warm rim from the gap, everything else dark and bluish.
- `living()`: the bear sits on the floor with the inside-out mustard sock on his head and looks into the flash. This picture will also be the poster of the film: composition for 9:16, bear in the middle, big.
- `outside()`: the light inside the tent is cold (a torch on the floor), not warm; two pairs of feet stand in front of it with their backs to us: hers in slippers, his: one bare, one in a mustard sock, far apart. The picture of the six feet is not needed any more. `morning(k)` is not needed.

## Look

- Like a photograph of a real miniature stage: wool, felt, cloth, thread, wood, cardboard. Slightly worn, loved, imperfect: visible seams, uneven stitches, a mended spot. Nothing glossy except bead eyes and tears. Nothing looks like plastic CGI.
- Simple, strong, readable silhouettes. The film is watched on a phone.
- Faces are simple: bead eyes, small thread brows, tiny mouths. Emotion comes from the tilt of the head, lids, brows and stillness. Never creepy, never cute for its own sake.
- Light of the court: one hard white beam from above, cold weak rim from behind, almost black around it. Light of the tent at night: the cold torch on the floor; warm light comes in only when the parents open it. Morning: white sun, bluish shade.
- **Reserved colours** (use them nowhere else): mustard `#d9a11e` = father's socks; red `#b3262e` = mother's scarf; sky blue `#7fc4ea` = the backpack.
- Other colours: bear caramel with cream muzzle; dinosaur bottle-green corduroy with cream belly and a navy tie; rabbit pale grey cotton, inner ears dusty pink; girl: black yarn hair, cream pyjamas with a small grey-green pattern; father: black hair, thin round wire glasses, white T-shirt, grey sweatpants; mother: dark brown hair tied low, oatmeal cardigan, dark green trousers, felt slippers.

## Units, axes, sizes

Metres, z up, a figure looks toward **−Y**, its own left hand is on **+X**. Real toy sizes: bear 0.42 standing (0.33 sitting), dinosaur 0.45, rabbit 0.40 plus ears of 0.28, girl 1.12 standing (head about 0.29 high), father 1.66, mother 1.56 (heads about 0.31 high: doll proportions, big heads, small hands and feet).

The court (all in one coordinate system):
- origin (0,0,0) = centre of the circle of light on the floor (radius 0.19) where the accused stands, facing −Y or the tower.
- the opening of the tent is at y = −0.80 (a slit between two hanging blanket edges around x = 0), the back wall at y = +1.45, side walls at x = ±1.0, ridge about z = 1.65.
- the tower stands at y = 0.70…1.35, x = −0.42…0.42; the top of the blanket pile is z = 0.80, on its front part stands a low folding table (top at z = 1.02); the judge sits behind it on the pile.
- the witness stand is a small wooden toy box, 0.18 high, at (0.52, 0.22). The prosecutor moves around (−0.45, 0.15). The gallery is at both sides, x = ±0.75, y = −0.45…0.
- the torch hangs on a clothes-peg from a bar at about (0.10, −0.15, 1.48) and points at the origin.

## Tools (read them first, they are short)

`/home/user/-/teddy_court/engine/felt.py` – scene, materials (`mat('wool'|'cloth'|'knit'|'card'|'wood', colour, scale=…, trans=…)`, `plastic`, `glass`, `glow`, `fibre`), shapes (`solid(name, sdf_node, material, cell, parent)` with `petforge.sdf` shapes: ellipsoid, round_cone, capsule, spline_tube, rounded_box, torus, blend(k=…), subtract, intersect; `ball`, `tube`, `thread` = twisted yarn, `bez`, `mesh`, `join`), `fluff` = short fibres on a surface, `joint`, `turn`, `lamp`, `Cam`.
`/home/user/-/teddy_court/engine/toys.py` – `Puppet` (joints and parts; `pose(head=(x,y,z))` in degrees, `shift(joint=(dx,dy,dz))` in metres, `show(bool)`), `bead`, `seam`, `cross`, and `bear()` as the model for style, detail and code.
`/home/user/-/teddy_court/engine/look.py` – test pictures: `stage('court'|'tent'|'day'|'neutral', size=height)`, `view(eye, to, fov, blur, focus, name)`, `around(h)`, `snap(png, views)`.

Run: `cd /home/user/-/teddy_court/engine && timeout 100 /tmp/claude-0/s/359595995481/scratchpad/film/venv/bin/python yourtest.py 2>&1 | grep -v -i "cuew\|hipew\|Saved"`

## House rules

1. Write only your own module file(s) in `/home/user/-/teddy_court/engine/` (names given in your task) and put tests and pictures in `/tmp/claude-0/s/359595995481/scratchpad/court/<your name>/`. Do not edit felt.py, toys.py, look.py, develop.py or anybody else's files; if something is missing there, write the helper in your own module and mention it in your report. No git commands. No network.
2. The machine has 4 cores and is shared by eight people. `snap` waits for a free slot by itself (two pictures at a time). Keep test pictures at 360×640 and half=4 (one or two larger ones, 540×960 half=6, for the final look). At most 6 views per call. Never start a second render while one is running, never leave a process behind.
3. A puppet is built once per scene and then only moved: everything that has to act must be a joint or a function that changes transforms, visibility or a few vertices. Building must take < 6 s, a toy may have up to 70,000 fibres and a person up to 90,000; fibres are 3–14 mm long with a radius of 0.12–0.35 mm. Use exact seeds, no global randomness.
4. Look at every test picture with the Read tool, criticise it like an art director (silhouette, charm, material, seams, intersections, floating or missing parts, wrong scale), and improve. Do not stop at the first version that works. Compare with the bear: `/tmp/claude-0/s/359595995481/scratchpad/court/test/stand.png` and `…/test/bear2.png`. The new parts must look as if they came from the same workshop.
5. Test every pose and every state that your task lists, in the light in which it will be filmed.
6. Code: compact, readable, English comments, a docstring per public function that explains the parameters. No names of AI models in files.
