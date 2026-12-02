"""Minimal GLB reader / writer for single-mesh Tripo exports (numpy only).

Reads the raw JSON + BIN chunks so that untouched data (textures, UVs, indices)
can be written back byte-for-byte while only selected accessors are replaced.
"""
from __future__ import annotations

import json
import struct
from dataclasses import dataclass

import numpy as np

_DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


@dataclass
class Glb:
    json: dict
    bin: bytearray

    def accessor(self, index: int) -> np.ndarray:
        """Return a *copy* of accessor data as an (N, C) array."""
        acc = self.json["accessors"][index]
        bv = self.json["bufferViews"][acc["bufferView"]]
        dt = np.dtype(_DT[acc["componentType"]])
        nc = _NC[acc["type"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride", 0) or dt.itemsize * nc
        if stride == dt.itemsize * nc:
            arr = np.frombuffer(self.bin, dt, acc["count"] * nc, off).reshape(acc["count"], nc)
        else:
            raw = np.frombuffer(self.bin, np.uint8, acc["count"] * stride, off).reshape(acc["count"], stride)
            arr = raw[:, : dt.itemsize * nc].copy().view(dt).reshape(acc["count"], nc)
        return arr.copy()

    def write_accessor(self, index: int, data: np.ndarray) -> None:
        """Overwrite accessor data in place (same count / type); updates min/max."""
        acc = self.json["accessors"][index]
        bv = self.json["bufferViews"][acc["bufferView"]]
        dt = np.dtype(_DT[acc["componentType"]])
        nc = _NC[acc["type"]]
        data = np.ascontiguousarray(data, dtype=dt).reshape(acc["count"], nc)
        stride = bv.get("byteStride", 0) or dt.itemsize * nc
        if stride != dt.itemsize * nc:
            raise ValueError("interleaved buffer views are not supported for writing")
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        self.bin[off: off + data.nbytes] = data.tobytes()
        if "min" in acc:
            acc["min"] = [float(v) for v in data.min(axis=0)]
            acc["max"] = [float(v) for v in data.max(axis=0)]

    def image_bytes(self, index: int) -> bytes:
        img = self.json["images"][index]
        bv = self.json["bufferViews"][img["bufferView"]]
        off = bv.get("byteOffset", 0)
        return bytes(self.bin[off: off + bv["byteLength"]])


def read_glb(path: str) -> Glb:
    with open(path, "rb") as fh:
        data = fh.read()
    magic, version, total = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2:
        raise ValueError("not a GLB 2.0 file")
    off = 12
    js = None
    binary = bytearray()
    while off + 8 <= total:
        length, kind = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + length]
        if kind == 0x4E4F534A:
            js = json.loads(chunk.decode("utf8"))
        elif kind == 0x004E4942 and not binary:
            binary = bytearray(chunk)
        off += 8 + length
    return Glb(js, binary)


def write_glb(path: str, glb: Glb) -> None:
    js = json.dumps(glb.json, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    js += b" " * ((4 - len(js) % 4) % 4)
    binary = bytes(glb.bin) + b"\0" * ((4 - len(glb.bin) % 4) % 4)
    glb.json["buffers"][0]["byteLength"] = len(binary)
    js = json.dumps(glb.json, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A))
        fh.write(js)
        fh.write(struct.pack("<II", len(binary), 0x004E4942))
        fh.write(binary)


def mesh_arrays(glb: Glb, mesh: int = 0, prim: int = 0) -> dict:
    p = glb.json["meshes"][mesh]["primitives"][prim]
    out = {"indices": glb.accessor(p["indices"]).reshape(-1, 3).astype(np.int64)}
    for key, idx in p["attributes"].items():
        out[key] = glb.accessor(idx)
    return out


def write_simple_glb(path: str, positions, faces, colors=None, normals=None) -> None:
    """Write an untextured debug GLB (optional per-vertex RGB colours in 0..1)."""
    positions = np.ascontiguousarray(positions, np.float32)
    faces = np.ascontiguousarray(faces, np.uint32).reshape(-1)
    chunks, views, accessors, attrs = [], [], [], {}

    def add(data: np.ndarray, ctype: int, atype: str, target: int, minmax: bool = False) -> int:
        off = sum(len(c) for c in chunks)
        raw = data.tobytes()
        raw += b"\0" * ((4 - len(raw) % 4) % 4)
        chunks.append(raw)
        views.append({"buffer": 0, "byteOffset": off, "byteLength": data.nbytes, "target": target})
        acc = {"bufferView": len(views) - 1, "componentType": ctype, "count": len(data) if data.ndim > 1 else data.size,
               "type": atype}
        if minmax:
            acc["min"] = [float(v) for v in data.min(axis=0)]
            acc["max"] = [float(v) for v in data.max(axis=0)]
        accessors.append(acc)
        return len(accessors) - 1

    attrs["POSITION"] = add(positions, 5126, "VEC3", 34962, True)
    if normals is not None:
        attrs["NORMAL"] = add(np.ascontiguousarray(normals, np.float32), 5126, "VEC3", 34962)
    if colors is not None:
        attrs["COLOR_0"] = add(np.ascontiguousarray(colors, np.float32), 5126, "VEC3", 34962)
    idx = add(faces, 5125, "SCALAR", 34963)
    js = {
        "asset": {"version": "2.0", "generator": "petforge-debug"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "debug"}],
        "meshes": [{"primitives": [{"attributes": attrs, "indices": idx, "material": 0, "mode": 4}]}],
        "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}}],
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": 0}],
    }
    write_glb(path, Glb(js, bytearray(b"".join(chunks))))


def write_textured_glb(path: str, positions, normals, uvs, faces, images: dict, tangents=None,
                       roughness: float = 1.0, metallic: float = 1.0, name: str = "mesh") -> None:
    """Static textured GLB.  images: {"basecolor": bytes, "orm": bytes, "normal": bytes} (PNG or JPEG)."""
    chunks, views, accessors = [], [], []

    def blob(raw: bytes, target: int | None = None) -> int:
        off = sum(len(c) for c in chunks)
        chunks.append(raw + b"\0" * ((4 - len(raw) % 4) % 4))
        view = {"buffer": 0, "byteOffset": off, "byteLength": len(raw)}
        if target:
            view["target"] = target
        views.append(view)
        return len(views) - 1

    def acc(data: np.ndarray, ctype: int, atype: str, target: int, minmax: bool = False) -> int:
        a = {"bufferView": blob(data.tobytes(), target), "componentType": ctype, "count": len(data), "type": atype}
        if minmax:
            a["min"] = [float(v) for v in data.min(axis=0)]
            a["max"] = [float(v) for v in data.max(axis=0)]
        accessors.append(a)
        return len(accessors) - 1

    attrs = {"POSITION": acc(np.ascontiguousarray(positions, np.float32), 5126, "VEC3", 34962, True),
             "NORMAL": acc(np.ascontiguousarray(normals, np.float32), 5126, "VEC3", 34962),
             "TEXCOORD_0": acc(np.ascontiguousarray(uvs, np.float32), 5126, "VEC2", 34962)}
    if tangents is not None:
        attrs["TANGENT"] = acc(np.ascontiguousarray(tangents, np.float32), 5126, "VEC4", 34962)
    idx_data = np.ascontiguousarray(faces, np.uint32).reshape(-1)
    idx = acc(idx_data, 5125, "SCALAR", 34963)
    accessors[idx]["count"] = int(idx_data.size)
    imgs, texs = [], {}
    for key, raw in images.items():
        mime = "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg"
        imgs.append({"name": key, "bufferView": blob(raw), "mimeType": mime})
        texs[key] = len(imgs) - 1
    material = {"name": name + "_mat", "pbrMetallicRoughness": {"metallicFactor": metallic, "roughnessFactor": roughness}}
    if "basecolor" in texs:
        material["pbrMetallicRoughness"]["baseColorTexture"] = {"index": texs["basecolor"]}
    if "orm" in texs:
        material["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": texs["orm"]}
    if "normal" in texs:
        material["normalTexture"] = {"index": texs["normal"]}
    js = {
        "asset": {"version": "2.0", "generator": "petforge"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": attrs, "indices": idx, "material": 0, "mode": 4}]}],
        "materials": [material], "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": 0}],
        "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
        "images": imgs, "textures": [{"source": i, "sampler": 0} for i in range(len(imgs))],
    }
    write_glb(path, Glb(js, bytearray(b"".join(chunks))))
