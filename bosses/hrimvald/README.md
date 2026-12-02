# Hrimvald Boss Viewer

Single-file viewer (`Hrimvald_Boss_Viewer.html`) of the frost sovereign: the seal-break cinematic, an idle stance and
four attacks, all procedural (no clip data), rendered with three.js r160 from the CDN.

## Layout

| Path | What |
| --- | --- |
| `src/template.html` | The page without its payloads (`{{…}}` placeholders). |
| `src/app.js` | The module script: ice prison, renderer/post, cloth, rig solver, attacks, effects, test hooks. |
| `assets/hrimvald_orig.glb` | Original rig (84 joints), input of the re-division. |
| `assets/hrimvald.glb` | Re-divided rig (156 joints) — generated, embedded in the page. |
| `assets/bones.json` | Joint list of the new rig (name, parent). |
| `assets/axe_head.glb`, `assets/poses.json`, `assets/sheet.jpg` | Axe head, key-pose library, reference sheet. |
| `rerig_hrimvald.mjs` | Turns `hrimvald_orig.glb` into `hrimvald.glb`. |
| `build.mjs` | Assembles the page. |
| `tools/` | `hshot2.mjs` (stills + contact sheets), `rigshot.mjs` (weight/bone inspector), `livecheck.mjs`, `nanprobe.mjs`. |

## Rebuild

```sh
cd bosses/tools && npm install          # once (gltf-transform, meshoptimizer, sharp, three)
cd ../hrimvald
node rerig_hrimvald.mjs                 # assets/hrimvald_orig.glb -> assets/hrimvald.glb (+ assets/bones.json)
node build.mjs                          # -> Hrimvald_Boss_Viewer.html
```

## The re-divided skeleton (84 → 156 joints)

Original joints keep their names and rest transforms; every new joint rests at identity in its chain.

| Area | Before | After |
| --- | --- | --- |
| Cape | 3 chains × 5 (`CapeL/M/R_01..05`) | 7 chains × 10: `CapeRO, R, MR, M, LM, L, LO` × `_01, _01b … _05, _05b` |
| Tabard | `Tabard_01..03` | + `Tabard_01b..03b` (6) |
| Tassets | `Left/RightTasset` | + `Left/RightTasset2` (hinged plate) |
| Spine | `Spine, Spine1, Spine2` | + `Spine3` (chest; shoulders, neck and cape hang from it) |
| Neck | `Neck` | + `Neck1` |
| Arms | `Arm, ForeArm` | + `ArmTwist`, `ForeArmTwist1`, `ForeArmTwist2` per side |
| Legs | `UpLeg, Leg` | + `UpLegTwist`, `LegTwist` per side |

Skinning changes made by `rerig_hrimvald.mjs`:

- The body is one fused shell and the leg/hip/arm bones used to bleed onto the cape (it was glued to the calves). The
  cape sheet is found by flood fill over mesh connectivity, the 998 triangles fusing it to legs/arms/tassets are cut
  and the 16 holes capped, and the sheet is re-skinned geometrically on the 7 × 10 grid (lateral hat functions between
  chains, smooth cross-fades at every joint). Body vertices no longer carry cape weight.
- Twist, spine, neck, tabard and tasset joints are serial splits of the old bones with the old weight redistributed
  along the bone axis.

## How the motion uses it (in `src/app.js`)

- `CLOTH`: position-based dynamics on the cape/tabard/tasset joints in world metres (fixed 1/120 s steps): pinned to
  the body, gravity, wind with gusts and travelling ripples, inextensible chains, lateral weave, bend limit, body
  capsules and the floor, pressure impulses from impacts; frozen inside the ice.
- `applyTwists()`: swing/twist distribution over the twist joints (wrist roll into the forearm, shoulder/hip roll
  kept off the root segment), pauldrons ride up with the arm.
- `solveRig()`: spine over four joints with a per-joint lag, neck over three, breathing, finger curl.

## Still frames (headless)

The page has a `?test` mode with `window.__hv` hooks (`shot(t, cam)`, `attack(id, t, cam)`, `idle(t, cam)`,
`pose(name, cam)`, `nan()`, `cloth()`, `bladePath(id)`, `dbg({...})`).

```sh
cd bosses/hrimvald/tools
# s:<t> intro, a:<id>:<t> attack, i:<t> idle, p:<POSE>; append @side|front|back|3q|3qb|top[~dist[~height]] for a debug camera
node hshot2.mjs ../Hrimvald_Boss_Viewer.html ../shots/x s:10.1 a:1:1.04 a:1:1.04@side~17 --sheet ../shots/sheet.png --cols 3 --tile 480
node hshot2.mjs ../Hrimvald_Boss_Viewer.html ../shots/x i:3@back~15 --w 560 --dbg '{"fog":false,"bloom":false}' --keep
node rigshot.mjs ../assets/hrimvald.glb ../shots/rig.png --views back,left,front,3qb --bones --color '^Cape'
node livecheck.mjs ../Hrimvald_Boss_Viewer.html      # real page: intro, skip, every attack, replay; lists errors
```

`hshot2.mjs` reads the canvas drawing buffer directly; a page screenshot under software GL can catch the compositor
between presents and come out black.

## Status (burst / float re-timing pass)

- [x] Rhythm warp system (`def.warp`, `warpTime`, burst envelope → trail life, camera snap-zoom, moving holds)
- [x] Attack 1 re-timed (long rise → 4-frame cut, flourish, whirl, final drive with light pillar, 1.2 s moving hold)
- [x] Post-shatter rise re-timed (`simSpeed`: bullet time → burst rise at 1.5× → 0.2× float → full-speed driven plant at 10.8 s)
- [x] Attacks 2, 3, 4 re-timed (tables in `getActions()`); attack 3 leap has hang time and a gravity dive
- [x] Attack 4 re-authored as a moving hold: the free fist gathers the cold, coil, rear-up and butt slam, thrown-open
      recoil, then a steady hold: one slow sweep of the head and ordinary breath (`def.life`); the per-tick body pulse
      and the side-to-side weight shifts were removed after a playtest (they read as dancing)
- [x] Smear (afterimage pass on bursts), slash wave on sweeps, light pillar on finisher / landing / cold burst / plant
- [x] Verified: `tools/endcheck.mjs` (all four attacks run to their end, no errors, no non-finite values), stills in `shots/final/`
- [ ] Not done: new choreography (lunge with afterimages, recall dash), true skinned-mesh afterimages (the smear is a
      screen-space afterimage of bright parts), per-attack camera re-blocking (only the snap-zoom/push was added),
      a real-time playback review on a GPU (only stills and software-GL runs were checked here)

## Arm fix (after first playtest)

- Pose-library positions are offsets from a bone's ORIGINAL parent. They were being applied to bones that the
  re-division had re-parented under a new joint (twist, chest, neck, cloth), which added the two offsets and stretched
  every split limb (upper arm 0.455 -> 0.683, forearm 0.346 -> 0.577, legs likewise). `setupModel` now keeps the rest
  offset for those bones, so limb lengths match the original rig again.
- Twist joints are stateless and bounded: shortest-form roll, at most a quarter turn shared out, fading toward the
  180 degree flip (they used to clamp at 160 degrees and flip by up to 179 degrees in one frame).
- Arms have soft limits in `twoBoneIK` (`ARM_SOFT`): no dead-straight lock (about 166 degrees max) and no flat fold
  (about 32 degrees min).
- The elbow pole limiter measures from the previous frame, so the torso clearance can no longer throw the elbow
  across in a single frame (left elbow jump in attack 1: 1.4 m -> 0.27 m per frame).
- Checks: `__hv.bladePath(id)` now also returns the twist angles; `__hv.dbg({ notwist, noclear })` switch the twist
  joints and the torso clearance off for comparison.

## Attack 1 without the opening chop

The first slam into the ice was removed on request. He now steps in while carrying the axe up and over, coils and cuts
upward; the whirl and the final drive are unchanged. Later keys moved 1.314 s earlier, so the action is 6.436 s of
authored time (about 6.9 s on screen) with three hits (1.766 sweep, 3.406 sweep, 4.266 slam). The step forward and
the elbow poles that used to be set during the chop are now set on the carry keys (0.62, 0.803, 0.955).

