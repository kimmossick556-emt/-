## Notes of the director (read first)

- Import order in a scene module: `from stage import *` is enough (it brings `Shot k on poses lips loud saying word Sets lamp aim mat solid mesh joint world` and the builders). `from felt import *` alone would hide the module `shoot`.
- Several sets inside one shot (a cut inside a shot): `s.S=S=Sets()`, build one set, `S.keep('a')`, build the next, `S.keep('b')`, then in `act`: `S.use('a')`. Examples: `scenes_d.whom`, `scenes_d.bag`, `scenes_a.order`, `scenes_rabbit.words`.
- The girl: `G.head.face(mouth,open,mood,lids,brow,gaze,tear)` and `G.head.say(*lips('g5',u),mood=..,lids=..,gaze=..)`. It is `gaze`, not `look`. `G.settle()` once after the first pose of the shot (the clothes come to rest, result is cached); poses between two known poses: `G.tween(stateA,stateB,x)` with `stateA=G.state()`; make the pose with the raised arm the home if the scarf would slip.
- The judge as she really is (coat, scarf, torch under the chin, table): `child()` and `under(G)` in `scenes_d.py`; the shot `hand` ends in this picture, `open` begins with it.
- `quick` does not know light linking (a lamp that is linked to some objects lights everything there), no glass (the evidence bag looks milky), no light through cloth, no bounced light: real pictures are softer and a little darker in the shadows. Burnt-out white in `quick` is burnt out in reality too.
- If the camera stands inside the judge's beam, the beam looks like a grey pane: `N.beam(air=0.)`.
- Lamps you add yourself: `o=lamp(...); o.visible_camera=False`.
- Whole bodies of the parents seen from behind outside the tent: `father()`, `mother()` from `parents_body.py`, standing; not `feet()` (its trousers end below the knee).
- Labels, pushes, shakes, flashes belong to the class attribute `cut` (see the head of `post.py`); a label is a dict: `labels=[dict(name='bear',t0=.55,t1=2.75,x=.27,y=.17,w=.40)]`.
- Sound of every shot is finished. The exact seconds of words and noises are in `engine/timeline.py` (TL, MARK); listen with your eyes: `python -c "import shoot; print(shoot.LINES['g5'])"` prints the words of a line with start and end.
