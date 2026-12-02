#!/bin/sh
# Review sheets for every clip: 8 battle-view frames, 4 closer three-quarter frames, 4 with the skeleton overlay.
#   sh scripts/sheets.sh [html] [outdir] [clip-filter]
cd "$(dirname "$0")/.."
HTML=${1:-Flame_Lich_Rig.html}; OUT=${2:-shots}; F=${3:-.}
Q="[-5.2,3.3,6.2],[0,2.1,1.0]"
run() { echo "$1" | grep -Eq "$F" || return 0; node scripts/shot.mjs "$HTML" "$OUT" "new_$1" "$1@$2@$5" "$1@$3@$Q" "$1@$4@$Q@skel" --w 400 --h 300 --cols 4 2>&1 | tail -2; }
run Idle               "0.0,1.0,2.0,3.0,4.0,5.0,6.0,7.0"          "1.5,4.9,5.6,7.5"   "1.5,4.9,5.6,7.5"   battle
run Attack1_EmberOrbs  "0.5,0.78,0.86,1.12,1.34,1.9,2.02,2.3"     "0.78,0.86,1.94,2.04" "0.78,0.86,1.94,2.04" battle
run Attack2_CloakSlash "0.55,0.75,0.8,0.86,1.3,1.6,1.68,2.2"      "0.74,0.82,1.58,1.7"  "0.74,0.82,1.58,1.7"  melee
run Attack3_ThornRing  "0.5,1.03,1.1,1.25,1.4,2.1,2.6,3.05"       "0.6,1.04,1.12,2.7"  "0.6,1.04,1.12,2.7"  battle
run Attack4_HellSpikes "0.3,0.7,0.94,1.03,1.2,1.5,2.2,3.1"        "0.7,0.95,1.04,2.0"  "0.7,0.95,1.04,2.0"  slam
run Attack5_DoomSun    "0.5,1.5,2.4,3.4,3.95,4.1,4.3,4.5,4.9,5.5,6.4,7.4" "2.4,3.9,4.1,4.9" "2.4,3.9,4.1,4.9" ultimate
