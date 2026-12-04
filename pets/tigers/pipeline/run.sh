#!/usr/bin/env bash
# Rebuild one rigged tiger from its Tripo GLB.
#   pets/tigers/pipeline/run.sh <name> <source.glb> <work_dir> <out_dir>
# <name> must have an entry in fit.py PARAMS (tiger, white_tiger).
# Needs: pip install -r requirements.txt (bpy 5.3, numpy, scipy, scikit-image, pillow).
set -euo pipefail
NAME=$1; SRC=$2; WORK=$3/$1; OUT=$4
P=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$WORK" "$OUT/previews"
python3 "$P/s1_import.py"     "$SRC" "$NAME" "$WORK"        # import (merged verts), reference renders
python3 "$P/s2_decimate.py"   "$NAME" "$WORK" 20000         # rotate to face -Y, collapse-decimate to <= 20000 tris
python3 "$P/s3_bake.py"       "$NAME" "$WORK" 4096          # 4K tangent normal map baked from the 2M-tri original
python3 "$P/s4_export_np.py"  "$NAME" "$WORK"               # low-poly -> numpy
python3 "$P/s5_analyze.py"    "$NAME" "$WORK"               # voxelize, extremities (paws, tail tip, nose)
python3 "$P/s8_paths.py"      "$NAME" "$WORK"               # medial centre lines: spine/tail/neck and the 4 legs
python3 "$P/s9_basis.py"      "$NAME" "$WORK"               # registered ortho renders for skeleton overlays
python3 "$P/fit.py"           "$NAME" "$WORK"               # fit the anatomical 32-bone skeleton -> <name>_bones.json + overlay sheets
python3 "$P/weights.py"       "$NAME" "$WORK"               # geodesic voxel binding (interior distances per bone)
python3 "$P/post_weights.py"  "$NAME" "$WORK"               # falloff, smoothing, 4 influences, normalize
python3 "$P/repose.py"        "$NAME" "$WORK"               # natural standing stance baked in as the bind pose -> <name>_natural.blend
python3 "$P/assemble.py"      "$NAME" "$WORK" "$OUT"        # bone rolls, GLB (4K) + FBX + IK .blend + GLB (2K)
python3 "$P/fix_tangents.py"  "$OUT/${NAME}_rigged.glb" "$OUT/${NAME}_rigged_2k.glb"
python3 "$P/skel_preview.py"  "$NAME" "$WORK" "$OUT" "$OUT/previews"   # skeleton x-ray + delivery sheet
