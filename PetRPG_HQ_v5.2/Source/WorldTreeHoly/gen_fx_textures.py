"""세계수 신성 연출용 이펙트 텍스처 (절차적 생성, numpy + Pillow).

모든 텍스처는 '가산 혼합(LightEmission = 1)' 기준으로 만든다.
  - 바깥은 RGB 도 검정, 알파도 0  → 알파가 살아 있든 없든 네모난 테두리가 생기지 않는다.
  - RGB = sqrt(P)·색, A = sqrt(P) → 알파가 살아 있으면 곱해져서 P, 없으면 sqrt(P) (조금 더 퍼질 뿐 부드러움은 유지).
Beam 텍스처는 이미지 가로(U) = 빛줄기 길이 방향, 세로(V) = 폭 방향 기준.
(스튜디오에서 가로 띠로 보이면 90도 돌린 *_R 텍스처를 쓰도록 HQ_ZoneFX 의 HOLY.rotatedBeamTex 를 true 로.)
"""
import math, os, sys
import numpy as np
from PIL import Image

def _grid(w, h):
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    return np.meshgrid(u, v)            # U[h,w], V[h,w]

def _sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def _vnoise1(x, seed):
    """부드러운 1차원 값 노이즈 (주기 없음)."""
    r = np.random.default_rng(seed).random(4096)
    i = np.floor(x).astype(np.int64); f = x - i
    f = f * f * (3 - 2 * f)
    return r[i % 4096] * (1 - f) + r[(i + 1) % 4096] * f

def _vnoise2(x, y, seed):
    r = np.random.default_rng(seed).random((256, 256))
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = r[yi % 256, xi % 256]; b = r[yi % 256, (xi + 1) % 256]
    c = r[(yi + 1) % 256, xi % 256]; d = r[(yi + 1) % 256, (xi + 1) % 256]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def _fbm2(x, y, seed, octaves=4):
    s = 0.0; amp = 0.5; tot = 0.0
    for o in range(octaves):
        s = s + amp * _vnoise2(x * 2 ** o, y * 2 ** o, seed + o * 17); tot += amp; amp *= 0.5
    return s / tot

def to_rgba(P, color=(1.0, 1.0, 1.0), seed=1):
    """P(0..1 세기) -> RGBA uint8. color 는 (3,) 또는 [h,w,3]."""
    P = np.clip(P, 0.0, 1.0)
    s = np.sqrt(P)
    col = np.asarray(color, dtype=np.float64)
    rgb = s[..., None] * (col if col.ndim == 3 else col[None, None, :])
    out = np.concatenate([rgb, s[..., None]], -1) * 255.0
    out += np.random.default_rng(seed).random(out.shape) - 0.5      # 디더링: 8비트 줄무늬(밴딩) 방지
    out[P <= 0.0] = 0.0
    return np.clip(np.round(out), 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 빛줄기 A: 넓고 부드러운 빛 덩어리
def shaft_soft(w=512, h=256):
    U, V = _grid(w, h)
    d = np.abs(V - 0.5) * 2.0
    across = (0.55 * np.exp(-(d / 0.30) ** 2) + 0.45 * np.exp(-(d / 0.62) ** 2)) * (1 - d * d) ** 2
    along = _sm(0.0, 0.07, U) * _sm(1.0, 0.93, U)
    dust = 0.80 + 0.20 * _fbm2(U * 5.0, V * 2.5, 11)
    streak = 0.88 + 0.12 * _vnoise1(V * 9.0 + 0.6 * _vnoise1(U * 2.0, 5), 7)
    return across * along * dust * streak

# ---------------------------------------------------------------- 빛줄기 B: 가는 빛 가닥이 보이는 속심
def shaft_streak(w=512, h=256):
    U, V = _grid(w, h)
    d = np.abs(V - 0.5) * 2.0
    rng = np.random.default_rng(23)
    P = 0.42 * np.exp(-(d / 0.45) ** 2)
    for k in range(8):                       # 가닥은 굵고 흐리게 (가늘면 실선 다발처럼 보임)
        c = rng.uniform(0.18, 0.82)
        wid = rng.uniform(0.028, 0.075)
        amp = rng.uniform(0.22, 0.62) * (1.0 - 0.75 * abs(c - 0.5) * 2)
        wob = 0.012 * (_vnoise1(U * 1.7 + k * 3.1, 31 + k) - 0.5)                # 가닥이 아주 살짝 휨
        life = 0.45 + 0.55 * _vnoise1(U * rng.uniform(1.2, 3.0) + k * 7.3, 53 + k)  # 길이 방향으로 밝았다 흐려짐
        P = P + amp * life * np.exp(-((V - c - wob) / wid) ** 2)
    P = P * (1 - d * d) ** 2 * _sm(0.0, 0.07, U) * _sm(1.0, 0.93, U)
    return P / P.max()

# ---------------------------------------------------------------- 둥근 빛 번짐
def glow(n=256):
    U, V = _grid(n, n)
    r = np.hypot(U - 0.5, V - 0.5) * 2.0
    P = 0.55 * np.exp(-(r / 0.16) ** 2) + 0.30 * np.exp(-(r / 0.40) ** 2) + 0.15 * np.clip(1 - r, 0, 1) ** 2
    return P * np.clip(1 - r * r, 0, 1) ** 2

# ---------------------------------------------------------------- 반짝이는 빛 알갱이 (네 갈래 별빛)
def spark(n=256):
    U, V = _grid(n, n)
    x = (U - 0.5) * 2.0; y = (V - 0.5) * 2.0
    r = np.hypot(x, y)
    P = np.exp(-(r / 0.055) ** 2) + 0.32 * np.exp(-(r / 0.20) ** 2)
    arm = lambda a, b, L, T: np.exp(-(np.abs(b) / T) ** 2) * np.exp(-(np.abs(a) / L) ** 1.4)
    P = P + 0.80 * (arm(x, y, 0.30, 0.012) + arm(y, x, 0.30, 0.012))
    xd = (x + y) / math.sqrt(2); yd = (x - y) / math.sqrt(2)
    P = P + 0.22 * (arm(xd, yd, 0.15, 0.010) + arm(yd, xd, 0.15, 0.010))
    return np.clip(P, 0, 1) * np.clip(1 - r * r, 0, 1) ** 2

# ---------------------------------------------------------------- 빛 꽃잎 (금빛 잎사귀)
def petal(n=256):
    U, V = _grid(n, n)
    y = (0.5 - V) * 2.0                       # 위가 +
    x = (U - 0.5) * 2.0 - 0.10 * np.sin(y * 1.9)   # 살짝 휜 잎
    s = np.clip((y + 0.84) / 1.68, 0.0, 1.0)  # 0 = 잎자루, 1 = 잎끝
    half = 0.40 * np.sin(math.pi * s) ** 0.75 * (1.0 - 0.38 * s)
    edge = half - np.abs(x)
    mask = _sm(-0.012, 0.030, edge) * (np.abs(y) < 0.84)
    rib = np.exp(-(np.abs(x) / 0.030) ** 2)
    veins = 0.5 + 0.5 * np.cos((np.abs(x) * 1.25 - (y + 1.0) * 0.9) * 26.0)
    rim = np.exp(-(np.clip(edge, 0, 1) / 0.05) ** 2)
    P = mask * (0.42 + 0.34 * rib + 0.10 * veins * (1 - rib) + 0.30 * rim)
    P = P + 0.22 * np.exp(-((np.hypot(x * 1.5, y)) / 0.75) ** 2) * (1 - mask)    # 잎 둘레의 옅은 빛 번짐
    r = np.hypot((U - 0.5) * 2, (V - 0.5) * 2)
    P = np.clip(P, 0, 1) * np.clip(1 - r ** 4, 0, 1)
    base = np.array([1.0, 0.97, 0.84]); tip = np.array([1.0, 0.84, 0.46])
    col = base[None, None, :] * (1 - s[..., None]) + tip[None, None, :] * s[..., None]
    return P, col

# ---------------------------------------------------------------- 나뭇잎 사이 햇빛 얼룩 (코모레비)
def dapple(n=512):
    U, V = _grid(n, n)
    rng = np.random.default_rng(71)
    acc = np.zeros((n, n))
    for k in range(86):
        a = rng.uniform(0, 2 * math.pi); rr = 0.40 * math.sqrt(rng.random())
        cx = 0.5 + rr * math.cos(a); cy = 0.5 + rr * math.sin(a)
        rad = rng.uniform(0.022, 0.085)
        ell = rng.uniform(0.75, 1.0); th = rng.uniform(0, math.pi)
        dx = U - cx; dy = V - cy
        xr = dx * math.cos(th) + dy * math.sin(th); yr = (-dx * math.sin(th) + dy * math.cos(th)) / ell
        d = np.hypot(xr, yr) / rad
        acc += rng.uniform(0.35, 1.0) * (1 - _sm(0.55, 1.0, d))
    P = 1 - np.exp(-acc * 0.9)
    r = np.hypot(U - 0.5, V - 0.5) * 2.0
    return P * np.clip(1 - r ** 2, 0, 1) ** 1.5

# ---------------------------------------------------------------- 퍼져 나가는 빛 고리
def ring(n=256):
    U, V = _grid(n, n)
    r = np.hypot(U - 0.5, V - 0.5) * 2.0
    P = np.exp(-((r - 0.74) / 0.030) ** 2) + 0.28 * np.exp(-((r - 0.74) / 0.11) ** 2)
    return np.clip(P, 0, 1) * np.clip(1 - r ** 6, 0, 1)

def build():
    """-> {이름: RGBA uint8 배열}"""
    out = {}
    sa = shaft_soft(); sb = shaft_streak()
    out['FXTex_ShaftSoft'] = to_rgba(sa, seed=2)
    out['FXTex_ShaftStreak'] = to_rgba(sb, seed=3)
    out['FXTex_ShaftSoftR'] = to_rgba(sa.T.copy(), seed=4)      # 90도 돌린 예비본
    out['FXTex_ShaftStreakR'] = to_rgba(sb.T.copy(), seed=5)
    out['FXTex_Glow'] = to_rgba(glow(), seed=6)
    out['FXTex_Spark'] = to_rgba(spark(), seed=7)
    P, col = petal()
    out['FXTex_Petal'] = to_rgba(P, col, seed=8)
    out['FXTex_Dapple'] = to_rgba(dapple(), seed=9)
    out['FXTex_Ring'] = to_rgba(ring(), seed=10)
    return out

if __name__ == '__main__':
    dst = sys.argv[1] if len(sys.argv) > 1 else 'fx_textures'
    os.makedirs(dst, exist_ok=True)
    for name, arr in build().items():
        Image.fromarray(arr, 'RGBA').save(os.path.join(dst, f'WT_HolyLight_{name}_ColorMap.png'), optimize=True)
        print(name, arr.shape)
