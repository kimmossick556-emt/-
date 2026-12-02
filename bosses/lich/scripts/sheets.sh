#!/bin/sh
# Review sheets for every clip: 8 battle-view frames, 4 closer three-quarter frames, 4 with the skeleton overlay.
#   sh scripts/sheets.sh [html] [outdir] [clip-filter]
cd "$(dirname "$0")/.."
HTML=${1:-Flame_Lich_Rig.html}; OUT=${2:-shots}; F=${3:-.}
Q="[-5.2,3.3,6.2],[0,2.1,1.0]"
run() { echo "$1" | grep -Eq "$F" || return 0; node scripts/shot.mjs "$HTML" "$OUT" "new_$1" "$1@$2@$5" "$1@$3@$Q" "$1@$4@$Q@skel" --w 400 --h 300 --cols 4 2>&1 | tail -2; }
run Idle               "0.0,1.0,2.0,3.0,4.0,5.0,6.0,7.0"          "1.5,4.9,5.6,7.5"   "1.5,4.9,5.6,7.5"   battle
run Attack1_EmberOrbs  "0.45,0.86,1.0,1.32,1.45,1.82,1.96,2.26"   "0.86,1.0,1.82,1.96" "0.86,1.0,1.82,1.96" battle
run Attack2_CloakSlash "0.4,0.8,0.9,0.96,1.15,1.64,1.78,2.2"      "0.8,0.95,1.64,1.8"  "0.8,0.95,1.64,1.8"  melee
run Attack3_ThornRing  "0.5,0.98,1.12,1.3,1.4,2.0,2.8,3.1"        "0.6,1.0,1.14,3.08"  "0.6,1.0,1.14,3.08"  battle
run Attack4_HellSpikes "0.4,0.76,0.95,1.1,1.3,1.47,2.0,2.9"       "0.76,0.95,1.2,2.4"  "0.76,0.95,1.2,2.4"  slam
run Attack5_DoomSun    "0.5,1.5,2.4,3.3,3.95,4.25,4.5,4.7,5.0,5.6,6.4,7.4" "2.4,3.95,4.2,4.9" "2.4,3.95,4.2,4.9" ultimate
