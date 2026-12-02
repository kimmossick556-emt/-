# Flame Lich — rig, clips and viewer

`Flame_Lich_Rig.html` is the deliverable: one self-contained page (three r170 bundled inline, GLB embedded as base64,
Google Fonts only). Everything in it is rebuilt from the sources here.

## Layout

| Path | What |
| --- | --- |
| `assets/lich_source.glb` | the original Blender export (110 joints, STEP clips) — input only |
| `rerig_lich.mjs` | skeleton re-division + re-weighting → `assets/lich_rig.glb` (188 joints) |
| `author/core.mjs` | authoring kit: rig FK, second-order dynamics, key tracks, cloak strand simulation |
| `author/clips.mjs` | the six clips as timed parameter tracks + fx-joint choreography + event times |
| `author_clips.mjs` | bakes the clips into `assets/lich.glb` (meshopt) and writes `src/meta.json` (durations, events) |
| `src/` | viewer source: `stage.js` (renderer, frame pipeline, camera), `lich.js` (materials, clips), `fx.js` (particles, decals, ribbons, debris, shaders), `attacks.js` (effects locked to clip events), `dummy.js`, `main.js` (UI, loop, `window.__lich`), `template.html` |
| `build.mjs` | esbuild bundle + inline GLB → `Flame_Lich_Rig.html` |
| `scripts/` | `shot.mjs` (deterministic stills), `sheets.sh` (review sheets per clip), `smoke.mjs` (real-time UI test), `seam.mjs` (idle loop check), inspection helpers |

`assets/lich_rig.glb`, `assets/lich.glb` and the built page are regenerated outputs.

## Rebuild

```sh
cd bosses/tools && npm install          # once
cd ../lich
node rerig_lich.mjs assets/lich_source.glb assets/lich_rig.glb
node author_clips.mjs                   # -> assets/lich.glb + src/meta.json   (ONLY=Idle,Attack2_CloakSlash to re-bake some)
node build.mjs                          # -> Flame_Lich_Rig.html               (--nomin for readable output)
sh scripts/sheets.sh                    # review sheets -> shots/new_<clip>.png (8 battle, 4 three-quarter, 4 skeleton frames)
node scripts/smoke.mjs                  # boots the page, drives the UI, reports errors
node scripts/shot.mjs Flame_Lich_Rig.html shots name "Attack2_CloakSlash@0.8,0.95,1.1@melee" --w 400 --h 300
```

## Bone map (110 → 188)

- Torso: `body → spine → spine_1 → chest → chest_1 → neck → neck_1 → head → head_spike → head_spike_1`
  (`spine_1`, `chest_1`, `neck_1`, `head_spike_1` are new; narrow blends on armour).
- Wings: `shoulder.S → arm.S → claw.S → claw.S.up/_1/_2` and `claw.S.low/_1/_2` (S = L/R). `arm` and `claw` had no
  weights; they now carry the outer pauldron (elbow) and the blade roots (wrist). Each blade is a 3-joint talon.
- Cloak: 22 strands `cloakF_00..11`, `cloakB_00..09`, each `_0, _0b, _1, _1b, _2, _2b` (6 joints, smooth blends).
- Unchanged: `core`, `halo_head`, `halo_body`, `shard_00..04`, `rune`, `rune_stars` and the 17 effect joints
  `fx_orb_0..2`, `fx_slash`, `fx_ring`, `fx_halo2a/b`, `fx_sun`, `fx_burst`, `fx_vines`, `fx_spike_0..6`.
- three.js strips dots from node names: at runtime `claw.L.up_2` is `clawLup_2`.

## Clips

All authored procedurally: parameter tracks → second-order dynamics (with burst windows that let a release land in a
few frames) → drag terms down every chain → simulated cloak → keys (LINEAR, Idle 30/s, attacks 60/s, rotations int16).
`Idle` (8 s loop, seam cross-faded), `Attack1_EmberOrbs`, `Attack2_CloakSlash`, `Attack3_ThornRing`,
`Attack4_HellSpikes`, `Attack5_DoomSun`. Event times for the effects live in `src/meta.json`.

## Status

- [x] Re-rig (188 joints), verified against the original rest pose
- [x] New viewer source, frame pipeline, FX library, choreography for all five attacks, stand-in reactions
- [x] Burst/float re-timing from the boss-fight reference, all six clips: long wind-up → 3–6 frame coil → release inside a
      burst window (2–5 frames) → drifting recovery → long moving hold; the body travels (surge on the release, float back)
  - [x] Idle — wider slow float, talon flex beat, seam cross-faded into the previous loop
  - [x] Attack2_CloakSlash — dash-spin through the target, float, rising reverse cut with hang time, glide home
  - [x] Attack1_EmberOrbs — two whip throws, then an overhead spike with a full-body surge and a spread hold
  - [x] Attack3_ThornRing — whip throw with surge, moving hold on the grind, yank back through a flourish turn
  - [x] Attack4_HellSpikes — spinning rise with hang, coil, dive that stops dead, long crouched hold
  - [x] Attack5_DoomSun — slow rising charge, hang, coil, whole-body hurl, pillar of light, blown-back recovery
- [x] Viewer follows the bursts: afterimage smear, snap-zoom + whip + settle on the 전투 view, slash crescents at full
      size on the burst frame with a slow burn-off, dust ring where the body stops
- [x] Robe rebuilt as one heavy garment (`author/core.mjs` `Cloak`): strands live in the body frame and only a soft-limited
      slip (4.2 u/s) reaches the solver; near-critical damping at every level; two-sided links between neighbours; each
      segment held in a cone round its body-follow rest direction (12° root → 46° tip), below the horizon, turning at most
      7 rad/s; zero-phase Gaussian low-pass (σ 40 ms) on the baked strand keys. `node scripts/jitter.mjs` prints the
      numbers; before/after are in `shots/robe_before.json` / `shots/robe_after.json`; frames in `shots/robe_frames.png`.
- [x] Doom Sun charge rebuilt (`src/doomsun.js`): shaded star (radius 1.8, convection cells, sunspots, bright limb, colour
      temperature rising), corona with streaks/flares/prominences, 800 inflow streaks + 4 spiral ribbons, 3 glyph rune rings
      (+ the 2 thorn rings from the GLB), ground magic circle with spreading cracks, dust and rocks lifting, the star as key
      light with dimmed ambient and tighter vignette, light shafts, heat haze, pulse beats. Sheets: `shots/sun_charge.png`,
      `shots/sun_throw.png` (original: `shots/orig_atk5.png`).
- [ ] Known rough edges: strand keys still show small direction reversals faster than 8 Hz in the attacks (see the jitter
      report); explosion fire is stylised rather than photographic; action camera, smear and the new charge were checked in
      stills and by the real-time smoke test only, not watched at speed on a real GPU; `shots/new_*.png` review sheets are
      regenerated by `sh scripts/sheets.sh` and may predate the last robe/sun changes.
