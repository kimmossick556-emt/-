"""Replace zero-length glTF TANGENT entries with a unit vector perpendicular to the vertex NORMAL (in place)."""
import json, struct, sys
import numpy as np
for path in sys.argv[1:]:
    data = bytearray(open(path, "rb").read())
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    bin_off = 20 + jlen + 8
    def view(acc_i, ncomp):
        a = doc["accessors"][acc_i]; bv = doc["bufferViews"][a["bufferView"]]
        assert a["componentType"] == 5126 and bv.get("byteStride", ncomp * 4) == ncomp * 4
        off = bin_off + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(data, np.float32, a["count"] * ncomp, off).reshape(-1, ncomp), off
    fixed = 0
    for m in doc["meshes"]:
        for p in m["primitives"]:
            at = p["attributes"]
            if "TANGENT" not in at:
                continue
            T, toff = view(at["TANGENT"], 4); N, _ = view(at["NORMAL"], 3)
            T = T.copy()
            bad = np.nonzero(np.linalg.norm(T[:, :3], axis=1) < 0.5)[0]
            for i in bad:
                n = N[i] / np.linalg.norm(N[i])
                ref = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
                t = np.cross(n, ref); t /= np.linalg.norm(t)
                T[i] = [*t, 1.0]
            data[toff:toff + T.nbytes] = T.astype(np.float32).tobytes()
            fixed += len(bad)
    open(path, "wb").write(data)
    print(path.split("/")[-1], "fixed tangents:", fixed)
