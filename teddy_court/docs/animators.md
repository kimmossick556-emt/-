# For the animators

You bring the shots of 「피고인 곰돌이」 to life. The film goes to a competition whose jury (a well-known film director among them) looks for **narrative** and **directing**. The puppets are beautiful; what decides now is acting, timing, framing and light. Work like the lead animator of a great stop-motion studio.

Read first, in this order: `docs/script.md` (story, Korean), `docs/direction.md` (rules and every shot with exact times: the law), `engine/stage.py` (shared staging, short), `engine/scenes_a.py` (two finished model shots, `tower` and `bear`), `docs/api.md` (all functions of puppets, props, sets; search it, do not read every line), `engine/shoot.py` (first 25 lines: commands; helpers `k poses loud lips saying word alive`).

## How a shot is made

A shot is a class in your own module `engine/scenes_<letter>.py`, its name is the shot name:

```python
from stage import *
class bear(Shot):
    grade=dict(exposure=.35,bloom=.14)                       # development of the picture
    cut=dict(zoom=(1.,1.04,.5,.4),dust=.5,labels=[...])      # what the cutting room adds, see engine/post.py
    def build(s): ...                                        # once: set, puppets, lamps, camera (s.cam exists)
    def act(s,t): ...                                        # everything to where it is at t seconds after the start of the shot
```

`act` must be a pure function of t (any order of times must give the same picture): never add up, never use random numbers without a fixed seed. Times of words: `saying('bear','b1')`, `word('bear','b1',1)`; `s.M` holds the shared moments of the shot (`timeline.py`, MARK), `s.T` its length. Mouths: `lips(line,u)`, loudness for nods and jaws: `loud(line,u)`.

**The loop**
1. `python shoot.py SHOT quick` – every pose of the shot in seconds, without the renderer: right camera, right lamps and shadows, but no fur, no glass, no bounced light, no blur. It writes a contact sheet `build/shots/SHOT_quick.jpg` (every second pose with its time; the small tick at the left edge is y = .72, the top of the writing). Look at it with the Read tool. This is where you spend your time: silhouettes, poses, spacing, holds, eye lines, composition. `quick t t t` shows single moments larger.
2. `python post.py quick strip SHOT out.jpg 6` – the same with writing, labels, pushes, as the audience sees it (6 pictures per second).
3. Only when the acting is right: `python shoot.py SHOT sheet t [t]` – one or two real pictures (about a minute each, two can run at a time on the whole machine, the command waits by itself). Judge light, materials, depth of field, intersections. At most three rounds per shot.
4. Do not run `lo` or `hi`, that is done centrally.

Run everything like this, in the foreground, never two renders of yours at once, never leave a process behind:
`cd /home/user/-/teddy_court/engine && timeout 115 /tmp/claude-0/s/359595995481/scratchpad/film/venv/bin/python shoot.py SHOT quick 2>&1 | grep -v -i "cuew\|hipew\|Saved\|Fra:\|warning"`
If building takes long the first time (cloth of the girl or the parents), it is cached afterwards; if a command would need longer than two minutes, run it in the background and wait for it.

## What good acting looks like here

- **Pose to pose, on twos (12 poses per second).** Decide the 3–6 key poses of the shot first. Each must be readable as a black silhouette. Then the ways between them: anticipation 1–3 poses in the opposite direction, the move 2–4 poses with changing spacing (slow out, fast middle, overshoot by 10–20 %), settle 2–3 poses, **hold**.
- **Holds are alive but still**: nothing moves for 6–20 poses except perhaps one blink (closed for 2 poses), one breath, one trembling ear. Identical poses cost nothing: round slow curves with `on(v,n)` or make them stepwise so that long drifts do not produce a new picture for every pose. Never let everything drift all the time. Aim for 30–60 % different poses in a calm shot.
- Head leads, eyes lead the head by 1–2 poses, body follows, cloth and ears follow last (overlap).
- Weight: feet stay where they stand, nothing floats, nothing slides; what lands gives way for one pose.
- Thinking is visible *before* a line: a look, a breath, then the word. After the line: let it land.
- Comedy is seriousness plus precision. Nobody in the picture knows that it is funny.
- Restraint in the sad shots: the smallest movement that tells it.
- After `open` the toys are dead matter. Real lifelessness: slumped, tilted, one ear over an eye, no expression held on purpose.

## Framing and light

- 9:16 on a phone. Fill the height. Faces big. Important things between y = .10 and y = .70, away from the lower right corner. Check with `s.at(point)` or the tick on the sheet.
- Foreground, subject, background: depth in every picture; use the long lens (fov 20–35) with small f-numbers (blur 1.4–3) for closeness, the wide lens (fov 45–70) near the floor for power.
- `cam.look(eye,to,fov,blur,focus)`: fov is the horizontal angle in degrees, blur the f-number (None = sharp), focus the point that is sharp.
- The light comes from the judge's torch (`N.beam`, `N.hold(G)`, `N.front()`); a cold thin rim separates figures from the dark. Faces must be readable: at least one eye catches light, muzzles do not burn out. Black is allowed to be black, but the subject never drowns.
- The three colours (mustard, red, sky blue) belong to sock, scarf, backpack.
- No amber anywhere before `enter`.
- If a camera must stand where a set piece is, hide the piece: `N.C.hide('tower')` (invisible, but still throws shadows), `N.C.hide('tower',solid=True)` (gone).
- Puppets that only watch in the background still need a pose that tells the story (looking, turned away, arm lowered).

## Continuity

Same staging in all shots of one world: accused at the origin on his saucer, dinosaur at (−.45,.15), rabbit on the box at (.52,.22), gallery `C.places`, the empty block at the bear's left, judge on the tower (y = +1.1). Screen direction: seen from the tower's side (camera toward −Y), the bear's left is on the **right** side of the picture. Use the builders in `stage.py` instead of your own versions; if you need another shared builder, write it in your own module and mention it.

## Rules of the house

- Write only your own `scenes_<letter>.py` (and test files in your scratch folder). Never edit models, `stage.py`, `shoot.py`, `post.py` or other people's scenes. If a model has a fault, work around it in your scene and report it precisely.
- No git, no network, no new packages, no image or video generators. No names of AI models in files.
- Code: compact and readable, English comments, key times as numbers with a word what happens there.
- The user of this film reads nothing of your code; the director reads your report. Say honestly what is weak.
