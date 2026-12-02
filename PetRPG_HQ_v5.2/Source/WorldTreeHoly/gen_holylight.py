"""WT_HolyLight.glb 생성기 (v5.2 세계수 신성 연출 패치)

만드는 것
  1) 성소 바닥의 신성 문양 (네온 메시, 부품별로 따로 움직일 수 있게 6조각)
       SigilUpper   : 윗단(바닥 23.7) 연꽃 고리
       RunesUpper   : 윗단 룬 문자 고리 (천천히 회전)
       SigilInner   : 아랫단(바닥 13.7) 안쪽 연꽃 고리
       SigilStar    : 아랫단 팔각별(겹친 두 정사각형) + 매듭 장식
       RunesLower   : 아랫단 룬 문자 고리 (반대 방향으로 회전)
       SigilOuter   : 아랫단 바깥 테두리 고리 + 눈금
  2) 이펙트 텍스처 운반용 사각형 (FXTex_*): 3D 가져오기 때 텍스처가 같이 올라가게 하는 용도. 맵에는 배치되지 않음.

좌표: glTF 그대로 = 로블록스 오브젝트 좌표 (+Y 위). 원점 = 세계수 중심 바닥.
출력: <out>/WT_HolyLight.glb, <out>/WT_HolyLight.manifest.json, <out>/textures/*.png
"""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_fx_textures

Y_LOWER = 13.7          # 아랫단 바닥
Y_UPPER = 23.7          # 윗단 바닥
LIFT0, LIFT1 = 0.03, 0.12   # 바닥 위로 띄우는 높이 (아랫면, 윗면)
GOLD = (1.0, 0.9255, 0.5882)     # #ffec96 (원래 빛 색)
PALE = (1.0, 0.949, 0.7059)      # #fff2b4

# ---------------------------------------------------------------------------------- 메시 조립
class Mesh:
    def __init__(self, floor_y):
        self.y0 = floor_y + LIFT0; self.y1 = floor_y + LIFT1
        self.P = []; self.N = []; self.T = []

    def _quad(self, a, b, c, d, n):
        """a,b,c,d (3D) 를 법선 n 방향이 앞면이 되게 삼각형 2개로."""
        base = len(self.P)
        self.P += [a, b, c, d]; self.N += [n, n, n, n]
        fn = np.cross(np.subtract(b, a), np.subtract(c, a))
        if np.dot(fn, n) >= 0: self.T += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
        else:                  self.T += [(base, base + 2, base + 1), (base, base + 3, base + 2)]

    def ribbon(self, pts, width, closed=False):
        """바닥(XZ) 위 폴리라인(pts: N x 2)을 폭 width 의 납작한 띠로 (윗면 + 양 옆면 + 끝면)."""
        pts = np.asarray(pts, dtype=np.float64); n = len(pts)
        if closed and np.allclose(pts[0], pts[-1]): pts = pts[:-1]; n -= 1
        hw = width / 2.0
        L = np.zeros((n, 2)); R = np.zeros((n, 2))
        for i in range(n):
            if closed: p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
            else:      p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[min(i + 1, n - 1)]
            d1 = p1 - p0; d2 = p2 - p1
            if np.hypot(*d1) < 1e-9: d1 = d2
            if np.hypot(*d2) < 1e-9: d2 = d1
            d1 = d1 / np.hypot(*d1); d2 = d2 / np.hypot(*d2)
            n1 = np.array([-d1[1], d1[0]]); n2 = np.array([-d2[1], d2[0]])
            m = n1 + n2; ml = np.hypot(*m)
            if ml < 1e-6: m = n1; k = 1.0
            else:
                m = m / ml; k = 1.0 / max(np.dot(m, n1), 0.35)      # 마이터 이음 (너무 뾰족하면 제한)
            L[i] = p1 + m * hw * k; R[i] = p1 - m * hw * k
        y0, y1 = self.y0, self.y1
        segs = n if closed else n - 1
        for i in range(segs):
            j = (i + 1) % n
            l0 = (L[i][0], y1, L[i][1]); l1 = (L[j][0], y1, L[j][1])
            r0 = (R[i][0], y1, R[i][1]); r1 = (R[j][0], y1, R[j][1])
            self._quad(l0, l1, r1, r0, (0.0, 1.0, 0.0))
            for (e0, e1, sgn) in ((L[i], L[j], 1.0), (R[i], R[j], -1.0)):
                d = e1 - e0; dl = np.hypot(*d)
                if dl < 1e-9: continue
                nn = np.array([-d[1], d[0]]) / dl * sgn
                self._quad((e0[0], y1, e0[1]), (e1[0], y1, e1[1]), (e1[0], y0, e1[1]), (e0[0], y0, e0[1]), (nn[0], 0.0, nn[1]))
        if not closed:
            for (i, sgn) in ((0, -1.0), (n - 1, 1.0)):
                k = 1 if i == 0 else n - 2
                d = (pts[i] - pts[k]); d = d / max(np.hypot(*d), 1e-9)
                self._quad((L[i][0], y1, L[i][1]), (R[i][0], y1, R[i][1]), (R[i][0], y0, R[i][1]), (L[i][0], y0, L[i][1]), (d[0], 0.0, d[1]))

    def fill(self, pts):
        """볼록 다각형을 채운 납작한 판."""
        pts = np.asarray(pts, dtype=np.float64); n = len(pts)
        c = pts.mean(0); y0, y1 = self.y0, self.y1
        for i in range(n):
            a = pts[i]; b = pts[(i + 1) % n]
            base = len(self.P)
            tri = [(c[0], y1, c[1]), (a[0], y1, a[1]), (b[0], y1, b[1])]
            self.P += tri; self.N += [(0.0, 1.0, 0.0)] * 3
            fn = np.cross(np.subtract(tri[1], tri[0]), np.subtract(tri[2], tri[0]))
            self.T.append((base, base + 1, base + 2) if fn[1] >= 0 else (base, base + 2, base + 1))
            d = b - a; dl = np.hypot(*d)
            nn = np.array([d[1], -d[0]]) / max(dl, 1e-9)
            if np.dot(nn, (a + b) / 2 - c) < 0: nn = -nn
            self._quad((a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1]), (nn[0], 0.0, nn[1]))

    def arrays(self):
        return np.asarray(self.P, np.float32), np.asarray(self.N, np.float32), np.asarray(self.T, np.uint32)

def polar(r, a):
    return np.array([r * math.cos(a), r * math.sin(a)])

def circle(r, seg, a0=0.0):
    return [polar(r, a0 + 2 * math.pi * i / seg) for i in range(seg)]

def ring(m, r, w, seg):
    m.ribbon(circle(r, seg), w, closed=True)

def dot(m, c, r, seg=10):
    m.fill([c + polar(r, 2 * math.pi * i / seg) for i in range(seg)])

def diamond(m, c, a, rr, rt):
    """c 중심, 방사 방향 a 로 길쭉한 마름모 (반지름 방향 rr, 접선 방향 rt)."""
    er = polar(1, a); et = np.array([-er[1], er[0]])
    m.fill([c + er * rr, c + et * rt, c - er * rr, c - et * rt])

def lotus(m, a, r_in, r_out, half_ang, w, steps=14, inner=True):
    """안쪽 고리에 밑동을 대고 바깥으로 뾰족한 연꽃잎 윤곽 (겹선)."""
    def outline(scale, r0, r1):
        pts = []
        for sgn in (1.0, -1.0):
            side = []
            for i in range(steps + 1):
                s = i / steps
                ang = half_ang * scale * (1 - s) ** 0.72 * (0.62 + 0.38 * math.sin(math.pi * min(s * 1.25, 1.0)))
                side.append(polar(r0 + (r1 - r0) * s, a + sgn * ang))
            pts.append(side)
        return pts[0] + pts[1][::-1][1:]
    m.ribbon(outline(1.0, r_in, r_out), w)
    if inner:
        m.ribbon(outline(0.52, r_in + (r_out - r_in) * 0.10, r_in + (r_out - r_in) * 0.72), w * 0.7)

# 룬 문자 획 (엘더 푸타르크 꼴, 칸 0..1 x 0..1, v=0 이 아래)
RUNES = [
    [[(0.3, 0), (0.3, 1)], [(0.3, 0.55), (0.8, 0.88)], [(0.3, 0.26), (0.8, 0.59)]],
    [[(0.25, 0), (0.25, 1), (0.75, 0.6), (0.75, 0)]],
    [[(0.3, 0), (0.3, 1)], [(0.3, 0.78), (0.72, 0.5), (0.3, 0.22)]],
    [[(0.3, 0), (0.3, 1)], [(0.3, 1), (0.76, 0.72)], [(0.3, 0.66), (0.76, 0.38)]],
    [[(0.3, 0), (0.3, 1), (0.72, 0.76), (0.3, 0.5), (0.76, 0)]],
    [[(0.72, 0.9), (0.3, 0.5), (0.72, 0.1)]],
    [[(0.2, 0), (0.8, 1)], [(0.2, 1), (0.8, 0)]],
    [[(0.3, 0), (0.3, 1), (0.72, 0.74), (0.3, 0.48)]],
    [[(0.25, 0), (0.25, 1)], [(0.75, 0), (0.75, 1)], [(0.25, 0.64), (0.75, 0.36)]],
    [[(0.5, 0), (0.5, 1)], [(0.24, 0.64), (0.76, 0.36)]],
    [[(0.5, 0), (0.5, 1)]],
    [[(0.56, 1), (0.26, 0.74), (0.5, 0.52)], [(0.5, 0.48), (0.74, 0.26), (0.44, 0)]],
    [[(0.5, 0), (0.5, 1), (0.78, 0.76)], [(0.5, 0), (0.22, 0.24)]],
    [[(0.5, 0), (0.5, 1)], [(0.5, 0.52), (0.2, 1)], [(0.5, 0.52), (0.8, 1)]],
    [[(0.7, 1), (0.3, 0.67), (0.7, 0.33), (0.3, 0)]],
    [[(0.5, 0), (0.5, 1)], [(0.2, 0.66), (0.5, 1), (0.8, 0.66)]],
    [[(0.3, 0), (0.3, 1), (0.7, 0.76), (0.3, 0.52), (0.7, 0.26), (0.3, 0)]],
    [[(0.22, 0), (0.22, 1), (0.5, 0.6), (0.78, 1), (0.78, 0)]],
    [[(0.22, 0), (0.22, 1), (0.78, 0.45)], [(0.78, 0), (0.78, 1), (0.22, 0.45)]],
    [[(0.35, 0), (0.35, 1), (0.72, 0.66)]],
    [[(0.5, 0.14), (0.82, 0.5), (0.5, 0.86), (0.18, 0.5), (0.5, 0.14)]],
    [[(0.2, 0), (0.5, 0.38), (0.8, 0.68), (0.5, 1), (0.2, 0.68), (0.5, 0.38), (0.8, 0)]],
    [[(0.2, 0), (0.2, 1), (0.8, 0), (0.8, 1), (0.2, 0)]],
]

def rune_band(m, r_out, r_in, count, glyph_w, stroke, seed, sep_every=8):
    """룬 문자 고리: 글자 위쪽이 나무(안쪽)를 향함. sep_every 글자마다 마름모 구분점."""
    rng = np.random.default_rng(seed)
    h = r_out - r_in; rc = (r_out + r_in) / 2
    order = []
    while len(order) < count:
        perm = list(rng.permutation(len(RUNES)))
        if order and perm[0] == order[-1]: perm.reverse()
        order += perm
    for g in range(count):
        ac = 2 * math.pi * (g + 0.5) / count
        if sep_every and g % sep_every == 0:
            diamond(m, polar(rc, ac), ac, h * 0.30, h * 0.16)
            continue
        for stroke_pts in RUNES[order[g]]:
            pts = []
            for (u, v) in stroke_pts:
                r = r_out - v * h
                pts.append(polar(r, ac - (u - 0.5) * glyph_w / rc))
            m.ribbon(pts, stroke)

# ---------------------------------------------------------------------------------- 문양 디자인
def build_sigil():
    parts = {}
    # ---- 윗단: 연꽃 고리
    m = Mesh(Y_UPPER)
    ring(m, 46.0, 0.40, 160); ring(m, 44.95, 0.14, 160); ring(m, 41.75, 0.14, 160); ring(m, 34.8, 0.30, 128)
    for i in range(16):
        a = 2 * math.pi * (i + 0.5) / 16
        lotus(m, a, 35.05, 41.5, 0.40 * 2 * math.pi / 16, 0.16)
        diamond(m, polar(40.2, 2 * math.pi * i / 16), 2 * math.pi * i / 16, 0.62, 0.30)
    parts['SigilUpper'] = (m, GOLD, 0.12)
    # ---- 윗단: 룬 고리 (회전)
    m = Mesh(Y_UPPER)
    ring(m, 44.62, 0.07, 128); ring(m, 42.08, 0.07, 128)        # 가는 테 (경계 상자를 정확히 원형 대칭으로)
    rune_band(m, 44.40, 42.30, 64, 1.55, 0.15, seed=7)
    parts['RunesUpper'] = (m, PALE, 0.05)
    # ---- 아랫단 안쪽: 연꽃 고리
    m = Mesh(Y_LOWER)
    ring(m, 51.0, 0.22, 192); ring(m, 62.5, 0.34, 224); ring(m, 61.55, 0.12, 224)
    for i in range(24):
        a = 2 * math.pi * (i + 0.5) / 24
        lotus(m, a, 51.2, 60.6, 0.42 * 2 * math.pi / 24, 0.18)
        dot(m, polar(59.2, 2 * math.pi * i / 24), 0.34)
    parts['SigilInner'] = (m, GOLD, 0.12)
    # ---- 아랫단: 팔각별 (겹친 두 정사각형, 겹선) + 매듭 장식
    m = Mesh(Y_LOWER)
    R = 88.3
    for k in range(2):
        a0 = k * math.pi / 4
        m.ribbon([polar(R, a0 + j * math.pi / 2) for j in range(4)], 0.34, closed=True)
        m.ribbon([polar(R - 3.3, a0 + j * math.pi / 2) for j in range(4)], 0.13, closed=True)
    for i in range(8):
        a = i * math.pi / 4                       # 별 꼭짓점 (계단·길 방향 포함)
        c = polar(79.2, a)
        m.ribbon([c + p for p in circle(2.5, 28)], 0.16, closed=True)
        m.ribbon([c + p for p in circle(1.35, 20)], 0.10, closed=True)
        dot(m, c, 0.55)
        diamond(m, polar(84.6, a), a, 1.15, 0.5)
        b = a + math.pi / 8                       # 두 정사각형이 만나는 매듭
        c = polar(R * math.cos(math.pi / 4) / math.cos(math.pi / 8), b)
        m.ribbon([c + p for p in circle(3.3, 32)], 0.18, closed=True)
        m.ribbon([c + p for p in circle(1.9, 24)], 0.10, closed=True)
        dot(m, c, 0.7)
        for s in (-1, 1):                          # 매듭에서 바깥 고리 쪽으로 뻗는 잎 두 장
            lotus(m, b + s * 0.085, 72.6, 81.4, 0.036, 0.13, steps=10, inner=False)
        diamond(m, polar(85.6, b), b, 1.5, 0.55)
    parts['SigilStar'] = (m, GOLD, 0.10)
    # ---- 아랫단: 룬 고리 (회전)
    m = Mesh(Y_LOWER)
    ring(m, 92.62, 0.07, 256); ring(m, 89.78, 0.07, 256)
    rune_band(m, 92.40, 90.00, 144, 1.75, 0.16, seed=19)
    parts['RunesLower'] = (m, PALE, 0.05)
    # ---- 아랫단: 바깥 테두리
    m = Mesh(Y_LOWER)
    ring(m, 94.2, 0.50, 256); ring(m, 93.2, 0.16, 256); ring(m, 89.2, 0.18, 256)
    for i in range(96):
        a = 2 * math.pi * i / 96
        if i % 12 == 0: diamond(m, polar(93.7, a), a, 0.46, 0.30)
    parts['SigilOuter'] = (m, GOLD, 0.12)
    return parts

# ---------------------------------------------------------------------------------- GLB 쓰기
class GLB:
    def __init__(self):
        self.bin = bytearray(); self.views = []; self.accessors = []
        self.j = {'asset': {'generator': 'PetRPG WorldTreeHoly generator', 'version': '2.0'},
                  'extensionsUsed': ['KHR_materials_emissive_strength'], 'scene': 0, 'scenes': [{'name': 'Scene', 'nodes': []}],
                  'nodes': [], 'materials': [], 'meshes': [], 'textures': [], 'images': [],
                  'samplers': [{'magFilter': 9729, 'minFilter': 9987}]}

    def _view(self, data, target=None):
        while len(self.bin) % 4: self.bin.append(0)
        v = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}
        if target: v['target'] = target
        self.bin += data; self.views.append(v)
        return len(self.views) - 1

    def acc(self, arr, kind, target):
        arr = np.ascontiguousarray(arr)
        ct = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype]
        a = {'bufferView': self._view(arr.tobytes(), target), 'componentType': ct, 'count': int(arr.shape[0]) if kind != 'SCALAR' else int(arr.size), 'type': kind}
        if kind == 'VEC3' and target == 34962 and arr.shape[1] == 3 and arr.dtype == np.float32:
            a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
        self.accessors.append(a)
        return len(self.accessors) - 1

    def image(self, name, png_bytes):
        self.j['images'].append({'bufferView': self._view(png_bytes), 'mimeType': 'image/png', 'name': name})
        self.j['textures'].append({'sampler': 0, 'source': len(self.j['images']) - 1})
        return len(self.j['textures']) - 1

    def mesh_node(self, name, prim):
        self.j['meshes'].append({'name': name, 'primitives': [prim]})
        self.j['nodes'].append({'mesh': len(self.j['meshes']) - 1, 'name': name})
        self.j['scenes'][0]['nodes'].append(len(self.j['nodes']) - 1)

    def save(self, path):
        self.j['accessors'] = self.accessors; self.j['bufferViews'] = self.views
        while len(self.bin) % 4: self.bin.append(0)
        self.j['buffers'] = [{'byteLength': len(self.bin)}]
        js = json.dumps(self.j, separators=(',', ':')).encode()
        js += b' ' * ((4 - len(js) % 4) % 4)
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, total))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(self.bin), 0x004E4942)); f.write(bytes(self.bin))

def png_bytes(arr, mode):
    b = io.BytesIO(); Image.fromarray(arr, mode).save(b, 'PNG', optimize=True); return b.getvalue()

def srgb_to_linear(c):
    return [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]

def r4(x): return round(float(x), 4)

def main(out_dir):
    os.makedirs(os.path.join(out_dir, 'textures'), exist_ok=True)
    g = GLB(); manifest_parts = []
    # ---- 네온 문양 부품
    for pname, (m, color, transp) in build_sigil().items():
        P, N, T = m.arrays()
        assert len(T) <= 20000, (pname, len(T))
        lin = srgb_to_linear(color)
        g.j['materials'].append({'doubleSided': False, 'emissiveFactor': lin,
                                 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': 6}},
                                 'name': f'WT_HolyLight_{pname}_Neon',
                                 'pbrMetallicRoughness': {'baseColorFactor': lin + [1], 'metallicFactor': 0, 'roughnessFactor': 0.5}})
        mat = len(g.j['materials']) - 1
        UV = np.stack([(P[:, 0] / 200 + 0.5), (P[:, 2] / 200 + 0.5)], 1).astype(np.float32)
        idx = T.reshape(-1).astype(np.uint16 if len(P) < 65536 else np.uint32)
        # LOD 를 바꾸지 않는 오브젝트라 세 단계가 같은 메시 데이터를 함께 씀 (파일 크기 절약)
        prim = {'attributes': {'POSITION': g.acc(P, 'VEC3', 34962), 'NORMAL': g.acc(N, 'VEC3', 34962),
                               'TEXCOORD_0': g.acc(UV, 'VEC2', 34962)},
                'indices': g.acc(idx, 'SCALAR', 34963), 'material': mat}
        for lod in range(3):
            g.mesh_node(f'WT_HolyLight_{pname}_LOD{lod}', dict(prim))
        mn = P.min(0).astype(np.float64); mx = P.max(0).astype(np.float64)
        lodinfo = {'tris': int(len(T)), 'center': [r4(v) for v in (mn + mx) / 2], 'size': [r4(v) for v in (mx - mn)]}
        manifest_parts.append({'name': pname, 'kind': 'neon', 'collide': 'none', 'castShadow': False, 'alpha': False,
                               'neon': [r4(c) for c in color], 'transparency': transp, 'lods': [lodinfo] * 3})
        print(f'{pname:12s} tris={len(T):6d} verts={len(P):6d} center={lodinfo["center"]} size={lodinfo["size"]}')
    # ---- 이펙트 텍스처 운반용 사각형
    flat_n = g.image('WT_HolyLight_FXTex_NormalMap', png_bytes(np.tile(np.array([[[128, 128, 255]]], np.uint8), (8, 8, 1)), 'RGB'))
    flat_orm = g.image('WT_HolyLight_FXTex_AO-WT_HolyLight_FXTex_RoughnessMap-WT_HolyLight_FXTex_MetalnessMap',
                       png_bytes(np.tile(np.array([[[255, 255, 0]]], np.uint8), (8, 8, 1)), 'RGB'))
    qP = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]], np.float32)
    qN = np.tile(np.array([[0, 1, 0]], np.float32), (4, 1))
    qUV = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    qT = np.tile(np.array([[1, 0, 0, 1]], np.float32), (4, 1))
    qI = np.array([0, 2, 1, 0, 3, 2], np.uint16)
    for tname, arr in gen_fx_textures.build().items():
        png = png_bytes(arr, 'RGBA')
        fn = f'WT_HolyLight_{tname}_ColorMap.png'
        open(os.path.join(out_dir, 'textures', fn), 'wb').write(png)
        ti = g.image(f'WT_HolyLight_{tname}_ColorMap', png)
        g.j['materials'].append({'alphaMode': 'BLEND', 'doubleSided': True, 'name': f'WT_HolyLight_{tname}_Mat',
                                 'normalTexture': {'index': flat_n}, 'occlusionTexture': {'index': flat_orm},
                                 'pbrMetallicRoughness': {'baseColorTexture': {'index': ti}, 'metallicRoughnessTexture': {'index': flat_orm}}})
        mat = len(g.j['materials']) - 1
        ai = g.acc(qI, 'SCALAR', 34963)
        prim = {'attributes': {'POSITION': g.acc(qP, 'VEC3', 34962), 'NORMAL': g.acc(qN, 'VEC3', 34962),
                               'TEXCOORD_0': g.acc(qUV, 'VEC2', 34962), 'TANGENT': g.acc(qT, 'VEC4', 34962)},
                'indices': ai, 'material': mat}
        g.mesh_node(f'WT_HolyLight_{tname}_LOD0', prim)
        manifest_parts.append({'name': tname, 'kind': 'textured', 'collide': 'none', 'castShadow': False, 'alpha': True,
                               'textures': {'BaseColor': fn}, 'high_tris': 2,
                               'lods': [{'tris': 2, 'center': [0.0, 0.0, 0.0], 'size': [2.0, 0.0, 2.0]}]})
    g.save(os.path.join(out_dir, 'WT_HolyLight.glb'))
    entry = {'name': 'WT_HolyLight', 'region': 'WorldTree', 'parts': manifest_parts, 'terrain': None,
             'lodDistances': [100000, 100000, 100000], 'cullDistance': 0,
             'description': '세계수 신성한 빛 v2: 성소 바닥의 신성 문양(연꽃 고리·팔각별·룬 고리, 부품별 애니메이션) + 이펙트 텍스처(FXTex_*: 빛줄기·빛 번짐·반짝임·빛 꽃잎·햇빛 얼룩·빛 고리). 빛줄기 자체는 HQ_ZoneFX 가 Beam 으로 그림',
             'pivot': 'ground-centre; +Y up; asset front = -Z (Roblox LookVector)'}
    json.dump(entry, open(os.path.join(out_dir, 'WT_HolyLight.manifest.json'), 'w'), ensure_ascii=False, indent=1)
    print('saved', os.path.join(out_dir, 'WT_HolyLight.glb'), os.path.getsize(os.path.join(out_dir, 'WT_HolyLight.glb')), 'bytes')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out')
