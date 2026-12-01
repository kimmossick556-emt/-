# Ice Squirrel / Wind Spirit - Art Bible

Internal id: `ice_squirrel`. This document is the written art direction for the
3D rebuild. The numeric source of truth is `blueprint.py` in this folder; when
this text and the blueprint disagree on a number, the blueprint wins, and when
the blueprint and the design images disagree on a look, the design images win.

Conventions used everywhere: meters, Z up, the creature faces -Y, its left side
is +X, feet on Z = 0. "Viewer-left / viewer-right" always refers to a picture,
"left / right" alone always refers to the creature. H = total height to the ear
sickle tips = 0.28 m.

The three design images are private and are not in the repository. They are
referred to as REF3 (concept illustration, highest authority for look), REF1
(design sheet) and REF2 (3D model sheet).

---

## 1. Overall read

A palm-sized, chubby, low and round spirit animal: a white kitten-faced squirrel
whose tail is a cloud of wind. Three masses read at thumbnail size, in this
order:

1. **The tail** - an enormous cumulus of fluffy white locks with periwinkle
   undersides, taller than the head, wider than the body and longer than the
   whole animal in front of it. Its trademark is several big flat spiral curls
   (like wave crests or snail shells) on its sides and back.
2. **The head** - a wide, soft, slightly flattened ball with big pointed cheek
   fluff. With fluff it is clearly wider than the body and about as tall as the
   body. Two large feathered "wing" ears and a dark blue crest sit on top.
3. **The body** - a small plush egg hidden behind a big white chest ruff, on
   four very short stubby legs with tiny paws.

Mood: calm, slightly proud and sleepy, cute but elegant. The face is
kitten-like (large almond eyes with a heavy dark upper lash, tiny nose, tiny
"w" mouth). Translucent wind ribbons with bright rims flow around the tail and
body, and three glowing swirl runes (one on each ear, one on the tail) mark it
as a spirit.

Colour: about 55-60 % white, 25 % pale blue / lavender shade, 15 % periwinkle
and deeper blue. No warm colours except a barely visible cheek blush. Bright,
clean, painterly anime look; nothing dark, nothing grey, nothing glossy except
eyes, nose and paw pads.

Silhouette test (REF1 silhouette row): from the front the outline is a rounded
blob about as wide as tall with ear flames on top and the tail dome behind;
from the side it is a rounded rectangle about 1.2 H long whose rear two thirds
are tail; from the back you see only tail (one centred curl and two lower
lobes) with the ear fans peeking over the top.

---

## 2. Reference reliability

The sheets are AI-drawn, so the views contradict each other. Rules used:

| Question | Authority |
| --- | --- |
| Look, colour, face, fur style, tail flow | REF3, then the two hero panels |
| Front proportions (bind pose) | REF2 front view (strict front, paws down) |
| Head size relative to body | average of REF1 and REF2 (REF1 is more chibi) |
| Side proportions | REF1 left view and REF2 right view (compact sit) |
| Hidden sides (back, top, bottom) | REF2 back / top / bottom |
| Eye construction | REF1 eye detail + eye texture, REF2 eye front / side |

Known inconsistencies and how they were resolved are listed in section 17.

---

## 3. Measurements

### 3.1 Pixel measurements (source pixels)

Scale per panel = ground line to ear-sickle tip.

| Panel | H in px | Notes |
| --- | --- | --- |
| REF2 front | 197 | strict front, bind pose |
| REF1 front | 152 | slight 3/4, tail visible on viewer-right |
| REF2 left | 186 | stretched standing pose (length outlier) |
| REF2 right | 178 | compact sit |
| REF1 left | 152 | compact sit |
| REF3 concept | about 920 | 3/4 view, used for small features only |

| Feature | REF1 px (ratio of H) | REF2 px (ratio of H) | Blueprint (H) |
| --- | --- | --- | --- |
| Chin height above ground | 43-64 (0.28-0.42) | 67-75 (0.36-0.38) | 0.348 |
| Skull height, chin to skull top | 60-62 (0.40) | 70 (0.365) | 0.375 |
| Face width at cheeks, no fluff | 78 (0.51) | 78 (0.40) | 0.457 |
| Cheek fluff span | 96 (0.63) | 92 (0.47) | 0.586 |
| Head depth, nose to occiput | 55 (0.36) | 55 (0.30) | 0.386 |
| Eye spacing, centre to centre | 34 (0.224) | 39 (0.198) | 0.207 |
| Eye width | 20 (0.13) | 22 (0.112) | 0.121 |
| Eye centre height above ground | 64 (0.42) | 96 (0.487) | 0.468 |
| Ear span, outer feather tips | - | 146 (0.74) | 0.771 |
| Chest ruff width | - | 68 (0.345) | 0.379 |
| Foreleg thickness | - | 23 (0.117) | 0.121 |
| Visible foreleg below the ruff | - | 28-30 (0.15) | 0.143 |
| Tail top, lock tips (side views) | 157 (1.03) | 192 (1.03) | 1.043 |
| Tail dome behind the crest (front views) | 140 (0.92) | 190 (0.965) | 0.971 |
| Length nose to tail tips | 166 (1.09) | 217 (1.22), left view 285 (1.53) | 1.193 |
| Upper tail curl, whole spiral lobe | 55 (0.36) | 63 (0.34) | 0.371 |
| Haunch swirl diameter | 30 (0.20) | 28 (0.15) | 0.171 |

REF3 cross-check at about 0.30 mm per pixel: creature-left eye 112 x 80 px
(0.034 x 0.024 m), nose 24 x 14 px (0.007 x 0.004 m), tail rune 110 x 130 px
(0.033 x 0.040 m), ear rune 60 x 75 px (0.018 x 0.022 m), upper tail curl lobe
about 300 px (0.09 m), haunch swirl about 170 px (0.05 m).

### 3.2 Proportion table (meters, bind pose)

| Item | Value |
| --- | --- |
| Total height, ear sickle tips | 0.280 |
| Tallest regular ear feather | 0.258 |
| Crest tip | 0.246 |
| Tail dome top / tail lock tips | 0.272 / 0.292 |
| Tallest wind ribbon tip | 0.304 |
| Length nose to tail core / tail tips | 0.311 / 0.334 |
| Width: tail core / with ribbons | 0.168 / 0.250 |
| Skull: width x height x depth | 0.128 x 0.105 x 0.108 |
| Chin height / skull top height | 0.0975 / 0.2025 |
| Cheek fluff span | 0.164 |
| Ear span | 0.216 |
| Ear main feather length / sickle length | 0.082 / 0.109 |
| Crest height above the skull | 0.043 |
| Eye: spacing, width, height, centre height | 0.058, 0.034, 0.025, 0.131 |
| Iris: width x height | 0.0225 x 0.0245 |
| Nose: width x height, centre height | 0.0075 x 0.0048, 0.1175 |
| Mouth width, height above ground | 0.015, 0.109 |
| Neck | none; the head sits directly on the chest |
| Torso: trunk width / hip width / length | 0.104 / 0.132 / 0.128 |
| Belly clearance | 0.010 |
| Chest ruff: width, height, protrusion | 0.106, 0.058, 0.017 |
| Foreleg: length, visible part, thickness | 0.050, 0.040, 0.034 |
| Forepaw: width x length x height | 0.028 x 0.033 x 0.019 |
| Hind paw: width x length x height | 0.029 x 0.039 x 0.019 |
| Haunch ball diameter / haunch swirl diameter | 0.070 / 0.048 |
| Tail root height | 0.050 |
| Tail length behind the rump | 0.155 |
| Tail upper lobe width / lower lobe width | 0.140 / 0.168 |
| Tail curls: upper, lower, back diameter | 0.104, 0.104, 0.097 |
| Wind ribbon: max width, thickness | 0.028, 0.0015 |
| Runes: ear / tail (height) | 0.021 / 0.040 |

Key ratios: head height : body height (ground to chin) = 1.08 : 1. Head width
with fluff : trunk width = 1.58 : 1. Tail volume is larger than head and body
together. Visible leg below the ruff = 14 % of H.

---

## 4. Head

- Shape: a wide soft "mochi" - a squashed ball, 0.128 wide, 0.105 tall, about
  0.092 deep before the muzzle. The widest point is LOW, at cheek level just
  under the eyes (puffy cheeks), not at the temples. The top of the skull is a
  gentle dome mostly hidden by crest and ears.
- The face plane is flat-ish and broad. In profile the forehead slopes straight
  down into a very short muzzle that protrudes only about 0.010-0.012 beyond the
  cheeks; the nose is the foremost point. The chin is short and tucked into the
  ruff. There is no visible neck.
- Build: skull ellipsoid + two cheek ellipsoids + small muzzle ellipsoid,
  smooth-blended (see `BODY_VOLUMES`). The surface must be clean and plush; all
  spiky silhouette comes from locks, never from noise on the base mesh.

## 5. Face

### 5.1 Eyes (the most important likeness feature)

Placement: eye centres 0.058 apart, at 0.131 above ground, i.e. slightly BELOW
the vertical middle of the head (47 % of H). They sit on the front of the face
where it starts to curve to the side, each eye plane turned about 20 degrees
outward. Outer corners are higher than inner corners (tilt about 18 degrees),
which gives the slightly proud cat look. The gap between the eyes is about 0.7
eye widths; the nose sits below the line connecting the inner corners.

Outline: an almond / cat shape, 0.034 wide and 0.025 tall when relaxed. The
upper edge is a long shallow arc that is almost straight over the inner two
thirds and slopes down toward the nose; the lower edge is a deeper round arc.
The inner corner is a low sharp point, the outer corner is blunt.

Upper lash: one solid dark navy band (not individual lashes).
- Thin at the inner corner (about 2 mm), swelling to its thickest (about
  4.5 mm) at 70 % of the way to the outer corner.
- It continues past the outer corner as an upswept wing about 6-7 mm long,
  rising about 35 degrees and tapering to a point; the wing tip fades from navy
  to a muted blue-violet.
- From the base of the wing a second, thin stroke (about 1.5 mm) turns down and
  runs along the outer edge of the eye for about 60 % of the eye height,
  enclosing a narrow pale lavender-grey sliver of sclera between the iris and
  that stroke. This "bracket" on the outer side is characteristic.
- The lash band flattens the top of the iris: about 14 % of the iris height is
  hidden under it in the default expression. This is what makes the look calm
  and slightly sleepy instead of round and doll-like.

Lower lid: no lash. Only a hair-thin short blue-violet line under the iris,
fading at both ends. No eyebrow shapes; the forehead tufts act as brows.

Iris: large, fills most of the opening, a slightly vertical oval (0.0225 x
0.0245) sitting low so that its bottom touches the lower lid. Sclera is visible
only as the sliver on the outer side (about 18 % of the eye width) and a hint
at the inner corner.
- Vertical gradient: deep azure under the lash, medium blue in the upper half,
  sky blue in the middle, very pale icy cyan-white at the bottom.
- The gradient is not smooth: it is built from gem-like facets, irregular
  angular patches, with the brightest patch as a crescent across the lower
  third (a cut-crystal / ice look).
- A thin darker blue rim outlines the iris.

Pupil: a vertical oval (0.0085 x 0.0125) of medium blue, only a little darker
than the iris around it, with a thin darker outline. It is NOT black. Slightly
above the iris centre.

Highlights: one large pure white oval (about 6 x 5 mm) on the upper
viewer-left of the pupil, overlapping the pupil edge; one small pale dot on the
lower viewer-right of the iris. Both eyes have the highlight on the same
picture side (not mirrored).

Side view: the eye stays a flat painted shape on the curved face, with no
bulging eyeball and no deep socket. From the side it foreshortens to about 70 %
width and the wing points back and up toward the ear root. Model the eye as a
shallow shell inset about 1 mm into the face with the lash band as slightly
raised geometry or as texture; keep the lash band crisp at every LOD.

### 5.2 Nose and mouth

- Nose: tiny (0.0075 wide, 0.0048 tall) rounded inverted triangle - wide soft
  top edge, rounded corners, soft point down. Indigo-mauve, slightly glossy,
  with a small pale highlight on its upper viewer-left. It protrudes about
  2.5 mm.
- Mouth: a short philtrum line (5 mm) down from the nose point, then two
  shallow strokes curving outward and slightly up - a small cat "w", 0.015
  wide. Thin soft indigo line, no lips, no teeth, closed by default.
- The muzzle around them is pure white and puffy; faint whisker-pad creases may
  be painted, no whiskers.

### 5.3 Cheek blush

A barely visible pink-lavender oval under each eye (16 x 8 mm). It must stay
subtle: on the white fur it reads as warmth, not as a pink spot.

## 6. Cheek fluff

Four pointed white tufts per side grow from the cheek and jaw line: one large
main tuft pointing outward and slightly down and back, one above it pointing
outward and up, one below pointing down and out, and a small jaw tuft that
blends into the ruff. Tips are sharp, bases are fat. Together they extend the
head to a span of 0.164 and give the lower face a jagged, cat-like outline.
Colour: white fronts, lavender shade underneath and between tufts.

## 7. Forehead markings and crest

- Blaze: a periwinkle flame painted on the forehead. It starts as a sharp point
  between the brows (about 3 cm above the nose), widens upward to about 4 cm at
  the hairline and continues into the crest locks. Its edges are jagged
  zig-zags; it is darker at the top (crest blue) and lighter toward the point.
- Two white "brow" tufts flank the blaze and sweep up and outward toward the
  ear roots, so that the top of the face reads as a white M with a blue centre.
  A faint secondary blue streak may run along the outer side of each brow tuft
  toward the ear root.
- Crest: a cluster of darker blue leaf-shaped locks between the ears: one tall
  centre lock (tip at 0.246), two side locks, and three shorter locks behind
  them leaning back. They are the darkest blue on the head and visually connect
  the two ears, but they must stay lower than the ears and clearly separate
  from them - there is a visible notch between crest and each ear.

## 8. Ears

Two big distinct ears, each shaped like a small spread bird wing or a fan of
leaves, about 0.08 long and reaching out to a span of 0.216. They sit on the
upper side corners of the skull and lean outward about 20 degrees and slightly
back.

Each ear is a fan of large, flat, pointed feather locks (lens cross-section,
soft central ridge), overlapping like roof tiles. Order from the forehead
outward:

1. Front blade - pale, almost white, next to the brow tuft, nearly vertical.
2. Main blade - the tallest regular feather, dark periwinkle on its front face.
   It carries the ear rune at mid-height.
3. Fan feathers 1 to 4 - each one a little shorter and leaning further outward
   than the previous, from about 30 degrees to nearly horizontal; the lowest
   sweeps outward and back. Fronts are light blue to white with white tips.
4. Sickle - one long, thin, strongly curved crescent that starts behind the
   main blade, rises above everything and hooks inward toward the centre line.
   The two sickle tips are the highest points of the head (0.280).
5. Two broader back feathers form a second layer behind the fan so the ear has
   volume from the side and back; they show the dark ear-back blue.
6. Inner-ear tuft - at the front of the ear root a cluster of three short white
   fluffy tufts (like a small white flower) hides the root and overlaps the
   upper cheek.

Colour: fronts go from white (leading blade, tips) through light blue to the
dark periwinkle main blade; backs are the darker ear-back blue; every feather
has a jagged white tip and zig-zag colour bands. In the concept the deepest
blue of the whole head is in the gaps between ear feathers.

## 9. Chest ruff

A big fluffy white bib that starts directly under the chin, hides the neck and
the upper chest, and hangs down to about the middle of the forelegs. It is
almost as wide as the lower face (0.106) and bulges about 1.7 cm in front of
the chest. Build it from eight chunky overlapping tufts in two tiers (five on
top, three below), each fat at the root with a pointed tip, tips pointing down
and slightly outward so the lower edge is a soft zig-zag. Pure white on top,
lavender shade between tufts and a darker cool shade right under the chin.

## 10. Torso

A short plush egg leaning slightly forward: chest ellipsoid high and forward,
round belly low and back, two round haunch balls at the sides of the rear. The
trunk is narrower than the head (0.104), the hips a little wider (0.132). The
surface is smooth plush; fur is suggested by the ruff, by a shoulder tuft and
elbow tuft per side, by two haunch tufts per side pointing back, and by painted
zig-zag shade patches. No hanging petals or ragged fringes anywhere.

Haunch swirl: on the outer face of each thigh sits a flat spiral curl about
0.048 across, like a smaller sibling of the tail curls (REF3 lower centre, both
hero panels, the body part panels). Seen from the creature's left it winds
inward counter-clockwise. It is a lock lying on the haunch, white with a light
blue groove.

## 11. Legs and paws

- Legs are short, thick and stubby. Forelegs are straight fluffy columns
  0.034 thick; only about 4 cm show below the ruff. Hind legs are folded and
  hidden inside the haunch balls; only the feet show.
- Forepaws: tiny white mittens (0.028 wide) with three soft toe bumps. Only the
  toe tips are tinted pale blue.
- Hind feet: slightly larger and flatter, pointing forward from under the
  haunches. The whole foot is periwinkle "sock" blue up to the ankle, where
  white leg fur overlaps it with a zig-zag edge. Three toes separated by darker
  blue lines.
- Paw pads (underside): on white sole fur, one large three-lobed main pad and
  four oval toe beans in periwinkle blue, slightly glossy with small pale
  highlights and a slightly darker rim.
- Claws: tiny icy-blue translucent points (about 3 mm), three visible per paw.
  They appear only in the claw detail panel; make them LOD0-only geometry or
  paint them.
- Blue never climbs the legs: no boots, no blue above the ankle.

## 12. Tail (signature feature)

Overall: one enormous fluffy mass attached at the rump, rising straight up
behind the back and head and billowing backward. Core extents: 0.168 wide,
about 0.20 deep, 0.272 tall; with lock tips 0.292 tall. From the front it forms
a dome behind the head that is almost as high as the ear tips and wider than
the head. It rests on the ground behind the creature.

Structure, from big to small:

1. Core volumes (fused plush surface): a thick stem from the rump, an upper
   lobe centred about 0.20 high, a wider lower lobe resting on the ground, two
   horizontal "drums" that carry the side curls, and a rounded bump on the back
   face for the back curl.
2. Five big flat spiral curls, each about 0.10 across: upper left, upper right,
   lower left, lower right, and one centred on the back face.
3. About seventeen broad leaf-shaped locks layered over the core.
4. Wind ribbons crossing over it (section 13).

Lock character: broad (3.5-5 cm), flat-ish lens section (thickness about a
quarter of the width), soft ridge, pointed tips. They overlap like big petals
or wave crests. They are NOT round tubes and have no ribs or rims.

Flow rule: every tail lock leaves the root at the front, rises, arcs backward
over the lobes and ends at the back. The whole tail rolls backward like a
breaking wave.

The spiral curls:

| Curl | Where | Size | Turn direction |
| --- | --- | --- | --- |
| A, upper left (hero) | left face of the upper lobe, centre about (0.067, 0.149, 0.173) | 0.104 | clockwise seen from the left side |
| upper right | mirror partner, slightly further back, lower, smaller | 0.099 | same roll (counter-clockwise seen from the right) |
| B, lower left (hero) | left face of the lower lobe, directly below A, centre about (0.082, 0.147, 0.064) | 0.104 | clockwise seen from the left side |
| lower right | mirror partner, slightly forward, higher, smaller | 0.099 | same roll |
| D, back | centred on the back face at mid height, centre about (0.0, 0.215, 0.126) | 0.097 | clockwise seen from behind |

Each curl is the end of a broad plume lock: the lock comes up from the tail
root, sweeps over the top, comes down the back and rolls forward and inward for
about one and a half turns, getting narrower toward the centre. The spiral is
flat (it lies on the side of the tail like a snail shell or a lollipop), with
its centre lifted outward about 1 cm so it reads as a shallow cone. The outer
face is white; the groove between turns is light to mid blue.

In the hero camera (front-left 3/4) the picture reads: dark blue rune face at
the top left of the tail, curl A to the right of it at mid height, curl B below
A, and the haunch swirl at the lower centre next to the hind foot.

Other locks:
- Top arcs (five): white outer faces over the top of the upper lobe; the centre
  one ends in a flame-like tip flicking up and back (highest tail point).
- Flank arcs (two) and mid arcs (two): sweep up and back along the sides; their
  sickle tips stick out above and behind the silhouette.
- Ground sweeps (three) and one back lock: lie along the bottom; one pointed
  tail tip on the ground at the very back (visible in the bottom view).
- Front fan (four): shorter locks on the head-facing side fanning up and
  outward beside the ears; these show their dark inner faces.

Colour distribution: outer (up- and back-facing) faces are white with pale blue
zig-zag bands. Inner faces - everything that faces the head or faces down - are
mid to deep periwinkle. The front face of the upper lobe, just above and behind
the ears, is the largest dark blue area of the character and carries the tail
rune. Deep folds between locks go to the deepest blue. The tail must never read
as plain white: about a third of it is blue.

Asymmetry: the left side (hero side) has the larger, cleaner curls; the right
side partners are shifted about 5 mm and are slightly smaller so the two sides
do not look stamped.

## 13. Wind ribbons

Seven broad translucent tapering crescent blades that flow around the tail and
body, hugging the silhouette within about 2-4 cm. They are ribbons of wind, not
rings: each is an open arc or S-curve, pointed at both ends, widest in the
middle (up to 2.8 cm), paper thin, and slightly twisted along its length.

Placement:
1. Tall left crescent (hero): rises from behind the left shoulder between head
   and tail, passes outside the left ear and hooks inward above the tail front.
   Highest point of the whole asset (0.304).
2. Small sibling crescent just behind it, about two thirds as tall.
3. Left mid band: from the left shoulder horizontally back around the tail
   between the upper and lower curls, rising toward the back.
4. Right mid band: the same on the right side, slightly lower.
5. Low wrap: from the left haunch along the ground line around the back of the
   tail and up the right side.
6. Right front loop: around the right front of the chest and back along the
   right flank.
7. Tall right crescent: shorter partner of ribbon 1 on the right.

Look: very pale blue, about 50 % transparent, with darker blue painted patches
inside and a bright cyan-white line along both edges that glows slightly. Where
a ribbon crosses fur, the fur stays visible through it. Ribbon tips fade out.

## 14. Runes

One glyph, used three times. It is a wind swirl made of two strokes with
calligraphic thick-thin variation and pointed ends:
- an upper comma that starts as a thin flick at the top right, swells around a
  round bowl on the left and ends in a small barbed hook pointing to the right
  at the centre (it reads a little like a "G" or a "6" with a flag);
- a lower crescent that starts under the hook and sweeps down and to the left
  into a long thin tail.

Placement:
- One on the front face of each ear's main blade at mid height, 0.017 x 0.021,
  tilted with the feather. The glyph is not mirrored between the ears.
- One on the dark blue front face of the upper tail lobe, left of centre, about
  0.24 high, 0.032 x 0.040. From the hero camera it sits above the left ear.

Look: near-white icy core with a soft sky-blue halo about one stroke-width
wide, emissive. It should glow gently, never bloom into a blob.

## 15. Colours and shading style

### 15.1 Palette (sRGB)

| Role | Hex | Use |
| --- | --- | --- |
| fur_white | #f8f9ff | lit white fur |
| fur_shade | #dbe3fb | cool lavender-white shade on white fur |
| light_blue | #bfd3fa | secondary fur, pale stripes |
| sky_blue | #9cc0f8 | sky accent, rim light on blue areas |
| mid_blue | #8ea6e6 | periwinkle markings: blaze, feather centres |
| deep_blue | #6f88cf | tail inner faces, deep folds |
| crest_blue | #6c88d8 | crest, ear backs |
| ear_back | #6583d4 | darkest face of the ear feathers |
| navy_shadow | #5262a6 | deepest occlusion accents, sparingly |
| toe_blue | #8aa5ea | hind feet |
| toe_blue_light | #a9b9ee | forepaw toe tips |
| toe_line | #5a66b4 | toe separation lines |
| pad_blue / pad_rim / pad_highlight | #7898e1 / #5f7fd0 / #bbccf9 | paw pads |
| claw | #a9c6f6 | claws |
| nose / nose_highlight | #6a6fa8 / #dae1f6 | nose |
| mouth_line | #6e74a6 | mouth and philtrum |
| lash_navy / lash_fade | #2b3158 / #5a6aae | upper lash band, wing tip and outer stroke |
| outline_navy | #5364a6 | lower lid line, painted creases |
| blush | #f6e9f6 | cheek blush |
| iris_top, iris_upper, iris_mid, iris_lower, iris_bottom | #3f74cf, #4a86de, #7bacf5, #add7fd, #e4f8fd | iris gradient, top to bottom |
| iris_rim | #2a60be | iris outline, pupil outline |
| pupil | #4f8fe6 | pupil |
| eye_highlight / eye_highlight_small | #ffffff / #dff3ff | highlights |
| sclera / sclera_shade | #eef1fc / #d3daf3 | sclera sliver |
| rune_core / rune_glow | #f0fcff / #9fd4ff | rune glyph and halo |
| ribbon / ribbon_stripe | #cfe2fe / #9eb9ec | ribbon body and darker patches |
| ribbon_rim / ribbon_rim_glow | #eaf7ff / #a8dcff | ribbon edge line |
| ground_shadow / ground_shadow_tint | #50535b / #5b6480 | contact shadow |

The design sheet's own palette legend names five colours: white (base fur),
light sky blue (secondary fur), sky blue (accent), deep sky blue (shadow) and
azure (eyes, accent). The swatches sampled there (#f2f4fe, #c2dbfd, #87aff5,
#6e8bca, #3363b4) agree with the roles above.

### 15.2 Shading style

- Painterly cel look: two or three flat tones per area, separated by jagged
  zig-zag (saw-tooth) boundaries that imitate fur clumps. No smooth airbrush
  gradients on fur except very soft ambient shading.
- Shade colour on white fur is a cool lavender-blue, never grey. Shade sits
  under the chin, between ruff tufts, under the belly, between the legs, at
  lock roots and on downward-facing sides.
- Blue areas get the opposite treatment: lighter sky-blue zig-zag streaks and a
  thin pale rim along lock edges.
- Lock tips are white, even on blue locks.
- The concept has thin blue-violet line art. Do not add outlines in 3D; instead
  paint a narrow darker crease where locks overlap or meet the body.
- Materials: fur fully rough and non-metallic. Eyes, nose and paw pads slightly
  glossy (roughness about 0.35). Metallic is zero everywhere.
- Wind and rune material: alpha-blended, ribbon body alpha about 0.5, rim alpha
  about 0.95, slight emission on rims and runes.
- Ground: a soft cool-tinted contact shadow, wider under the tail.

## 16. Expressions, poses, LODs

### 16.1 Six expressions (REF1 expression panels)

| Expression | Upper lid / lash | Lower lid | Iris and pupil | Mouth | Other |
| --- | --- | --- | --- | --- | --- |
| Default | covers the top 14 % of the iris; lash nearly straight, sloping to the nose | relaxed | normal | small closed "w" | faint blush |
| Joy | fully closed into a thick upward arc (n-shape) with the wing still visible at the outer end | pushed up | hidden | "w" with corners raised, slightly wider | blush stronger, cheeks puff up, ears perk outward |
| Angry | lowered to cover about 45 % of the iris; lash line rotated about 22 degrees so the inner end drops steeply toward the nose | raised slightly, straight | iris slightly smaller, highlight smaller | small downturned pout | brow tufts press down and inward, ears tilt back |
| Surprised | raised so the whole iris and sclera above it show; lash arc becomes round | lowered | eye 12 % larger, iris 14 % smaller, both highlights larger | small open "o" showing a pink-lavender interior | ears and crest lift |
| Sleepy | droops to cover about 55 % of the iris, inner end slightly higher than the outer end; the creature-left eye closes more (about 78 %) | relaxed | pupil slightly larger, highlight dimmer | short flat line | head tilts, ears droop |
| Pain | half closed with the inner ends raised (worried slant, about 16 degrees); the creature-right eye squeezes more (about 70 %) | pushed up strongly | iris slightly smaller | small wavy frown | blush cooler, brow tufts pinch upward at the centre |

Blendshape targets should therefore cover: upper lid close (per eye), lower lid
raise (per eye), lash tilt in and out, eye widen, iris scale, mouth smile,
frown, open-o, flat, and brow tuft down / up.

### 16.2 Poses

- Bind pose: paws-down compact sit, all four paws on the ground, as in the
  REF2 front view. This is the blueprint pose.
- Hero idle (REF3 and both hero panels): body rocked back on the haunches about
  14 degrees, forepaws lifted and dangling limply in front of the lower chest
  (toes pointing down), head level, chin about 1 cm higher than in bind pose.
- Sitting (REF1 pose panel): like bind pose, haunches fully down, forelegs
  straight between the hind paws, tail lobes spread a little wider, ears up.
- Sleeping (REF1 pose panel): curled loaf lying on the belly, chin resting on
  the forepaws at ground level, eyes closed as gentle downward arcs with the
  lash wing visible, ears folded back about 35 degrees, tail wrapped forward
  along the left flank like a blanket with the upper curl still the highest
  point (about 0.20), ribbons calmer and closer to the body.

### 16.3 LODs

| LOD | Triangles | What changes |
| --- | --- | --- |
| LOD0 | 50 000 | everything; 8-vertex lock rings; claws; eye shell geometry |
| LOD1 | 24 000 | same parts, about 60 % of the lock segments, 6-vertex rings; claws become paint |
| LOD2 | 9 000 | 4-vertex lock rings, about a third of the segments; inner-ear tufts, brow tufts and small body tufts merge into the base mesh; four ribbons remain; eyes become texture on the head mesh |
| LOD3 | 3 000 | faceted blob that keeps the silhouette: head with cheek points, two ear masses (main blade plus two fan feathers each), crest centre, body, legs, tail core with the five curl locks and two tip locks; no ribbons, no ruff geometry |

All LODs share the same texture atlas and UV layout. Never drop the face
painting, the ear / crest / tail masses or the big tail curls: at LOD3 the
creature must still read as "round white kitten head with blue ear flames in
front of a big swirled tail" (REF1 LOD row).

## 17. Ambiguities between views and decisions

1. Head size: REF1 draws a more chibi head (cheek span 0.63 H) than REF2
   (0.47 H). Decision: 0.586 H with fluff, 0.457 H skull, close to REF3.
2. Body pose: REF3 and the hero panels show forepaws lifted; the REF2 front and
   side views show four paws on the ground; the REF2 left view shows a
   stretched standing body. Decision: bind pose is the compact paws-down sit;
   the lifted-paw pose is an idle animation pose; the stretched left view is
   ignored for length.
3. Tail length: 1.09 H (REF1 left), 1.22 H (REF2 right), 1.53 H (REF2 left).
   Decision: 1.19 H nose to tail tips.
4. Tail height: side views put the tail top 3 % above the ear tips; front views
   put the dome 4-8 % below them. Decision: dome at 0.97 H, lock tips to
   1.04 H.
5. Curl count and placement differ in every view. Decision: five curls (two per
   side stacked, one on the back) which reproduces the hero view, both side
   views and the back view; plus one swirl on each haunch.
6. REF1 "right" view is really a rear 3/4 view and the REF1 top and bottom
   views are squeezed sideways. They were used only for colour and layout.
7. Ear construction varies between a 4-feather and a 7-feather fan. Decision:
   six fan feathers plus one sickle plus two back feathers per ear, and three
   inner-ear tufts (REF3 near ear).
8. The rune glyph is drawn slightly differently each time and is garbled in the
   small panels. Decision: one glyph from the REF3 tail rune, used three times.
9. Hind feet are fully blue in REF3 and the hero panels but mostly white with
   blue toes in some small panels. Decision: blue sock up to the ankle on hind
   feet, blue toe tips only on forepaws.
10. Claws appear only in the claw detail panel. Decision: 3 mm claws at LOD0.
11. Ribbon count varies from about five to nine. Decision: seven.
12. The texture-map panels of REF2 are abstract and carry no usable layout;
    only their message is used: painted base colour, rough fur, glossier eyes
    and pads, no metal.

## 18. Mistakes of the previous attempt (do not repeat)

1. Small head on a tall thin upright body with long legs (meerkat). The body
   must be low and round, the head as tall as the body and wider than it.
2. Narrow face with round doll eyes. The face must be wide; eyes almond-shaped
   with a heavy flat upper lash and wing.
3. One continuous upright crown of straight spikes. There must be two separate
   feather-fan ears with a lower crest between them and visible notches.
4. Ragged hanging petals all over the body. The body is smooth plush with one
   big chest ruff and a few soft tufts.
5. Saturated blue boots on thin legs. Legs are thick, short and white; only the
   hind feet and the forepaw toe tips are blue.
6. Tail made of round ribbed hoses with harsh white rims. The tail is a fluffy
   cloud of broad flat pointed locks with big flat spiral curls.
7. Thin grey hoops orbiting in large circles. Ribbons are broad translucent
   tapering crescents hugging the silhouette.
8. Custom shader with glowing white outlines and no painted texture. Use a
   painted atlas and standard PBR materials; no outlines.
9. 253 000 triangles in 50 meshes with 10 materials and a single animation.
   Budget is 50 000 triangles, two materials, eight animations.
10. Plain white tail and ears. About a third of the tail and half of each ear
    must be blue; inner and under faces are dark.
11. Black pupils or grey shading. Pupils are blue; shade is lavender-blue.

## 19. LIKENESS CHECKPOINTS

Ordered by importance. Each is a statement to check against a render.

1. The tail is the biggest mass: wider than the body, about as tall as the ear
   tips, and it makes up more than half of the side-view length.
2. At least two large flat spiral curls (each about a third of the creature's
   height across) are clearly readable on the tail from the front-left 3/4
   view, one above the other.
3. From the front, the head including cheek fluff is wider than the torso and
   about as tall as the body below it; the creature looks chubby and low, not
   upright.
4. The eyes are large almond / cat shapes with a thick dark navy upper lash
   band that flattens the top of the iris and ends in an upswept outer wing.
5. Each eye's outer corner is higher than its inner corner, giving a calm,
   slightly proud look; the eyes are not round.
6. The irises are bright blue with a dark-to-light top-to-bottom gradient, a
   blue (not black) vertical oval pupil and one big white highlight on the
   upper viewer-left of each.
7. There are two separate ears, each a fan of large pointed feather-shaped
   locks, with a visible gap to the darker blue crest between them.
8. Each ear has one long thin sickle feather curving inward above the fan, and
   these two tips are the highest points of the head.
9. A big fluffy white chest ruff of chunky pointed tufts starts right under the
   chin and hides the neck.
10. Legs are short and stubby: the visible foreleg below the ruff is no longer
    than about 15 % of the total height.
11. The face is white and wide with a tiny indigo nose and a tiny "w" mouth
    placed close under the eye line; the muzzle barely protrudes.
12. Pointed white cheek tufts stick out sideways on both sides of the face.
13. A periwinkle flame-shaped blaze runs from between the brows up into the
    crest, flanked by white brow tufts.
14. Tail locks are broad, flat-ish and pointed, layered like petals or wave
    crests; none of them looks like a round tube.
15. Tail locks have white outer faces and blue inner / under faces; the
    head-facing front of the upper tail lobe is dark blue.
16. A glowing white-cyan swirl rune sits on the dark front face of the upper
    tail lobe and one on the main blade of each ear.
17. Wind ribbons are broad, translucent, tapering crescents with bright edges
    that hug the tail and body; none forms a full ring.
18. One tall ribbon crescent rises between head and tail on the creature's left
    and hooks inward above the tail.
19. Hind feet are periwinkle blue with a zig-zag white fur edge above them;
    forepaws are white with pale blue toe tips; there is no blue above the
    ankles.
20. A small flat spiral swirl sits on the outer face of each haunch.
21. The body surface is smooth plush; there are no ragged hanging fringes.
22. Shading on white fur is cool lavender-blue with jagged zig-zag edges; there
    are no grey areas and no black anywhere.
23. Paw pads are periwinkle blue: one three-lobed main pad and four toe beans
    on a white sole.
24. From behind, the view is almost entirely tail: one centred spiral curl at
    mid height, two rounded lower lobes, and the ear fans visible over the top.
25. The overall colour balance is bright white with periwinkle accents (white
    clearly dominant) and the model has no outlines.
