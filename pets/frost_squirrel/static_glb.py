"""Write the baked low-poly mesh as a static GLB (preview / hand-off before rigging).

Usage:  python3 -m pets.frost_squirrel.static_glb <bake_dir> <out.glb> [--jpeg-quality 93]
"""
from __future__ import annotations

import argparse
import io
import os

import numpy as np
from PIL import Image

from .glbio import write_textured_glb


def split_corners(faces: np.ndarray, tangents: np.ndarray, sign: np.ndarray):
    """Split vertices whose corners got different MikkTSpace tangents."""
    q = np.round(tangents.reshape(-1, 3) * 512).astype(np.int64)
    key = np.concatenate([faces.reshape(-1, 1), q, sign.reshape(-1, 1).astype(np.int64)], 1)
    uniq, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return uniq[:, 0], first, inverse.reshape(-1, 3)


def encode(path: str, jpeg_quality: int | None, size: int | None = None) -> bytes:
    img = Image.open(path).convert("RGB")
    if size and img.width != size:
        img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    if jpeg_quality:
        img.save(buf, "JPEG", quality=jpeg_quality, subsampling=0, optimize=True)
    else:
        img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def load_split(bake_dir: str):
    d = np.load(os.path.join(bake_dir, "low_uv.npz"))
    vert, first, faces = split_corners(d["faces"], d["tangents"], d["tangent_sign"])
    tan = np.concatenate([d["tangents"].reshape(-1, 3)[first], d["tangent_sign"].reshape(-1, 1)[first]], 1)
    return {"positions": d["positions"][vert], "normals": d["normals"][vert], "uv": d["uv"][vert],
            "tangents": tan, "faces": faces, "source_vertex": d["vmap"][vert]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bake_dir")
    ap.add_argument("output")
    ap.add_argument("--tex-dir", help="use the final JPEG textures written by assemble.py instead of re-encoding")
    ap.add_argument("--jpeg-quality", type=int, default=93)
    a = ap.parse_args()
    m = load_split(a.bake_dir)
    if a.tex_dir:
        images = {k: open(os.path.join(a.tex_dir, f"frost_squirrel_{k}.jpg"), "rb").read()
                  for k in ("basecolor", "orm", "normal")}
    else:
        images = {"basecolor": encode(os.path.join(a.bake_dir, "basecolor.png"), a.jpeg_quality),
                  "orm": encode(os.path.join(a.bake_dir, "orm.png"), 90),
                  "normal": encode(os.path.join(a.bake_dir, "normal.png"), None)}
    write_textured_glb(a.output, m["positions"], m["normals"], m["uv"], m["faces"], images, m["tangents"],
                       name="frost_squirrel")
    print({k: len(v) for k, v in images.items()}, "vertices", len(m["positions"]), "triangles", len(m["faces"]))


if __name__ == "__main__":
    main()
