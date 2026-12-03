#!/usr/bin/env python3
"""묵영보(墨影步) 대쉬 VFX용 먹/붓 텍스처 절차적 생성기.

- 모든 텍스처는 '흰색(255,255,255) + 알파' 로 저장한다. 색은 엔진의 Color 속성으로 입힌다.
- 알파가 0인 픽셀도 RGB는 흰색으로 유지한다(필터링 시 가장자리가 어둡게 번지는 것 방지).
- 난수 시드가 고정되어 있어 다시 실행해도 같은 결과가 나온다.
- 먹(墨) 느낌을 내는 방법: 알파에 농담(濃淡: 짙은 먹 / 중간 먹 / 옅은 먹물)을 주고,
  윤곽은 물에 번진 것처럼 구름결로 흐트러뜨리고, 가장자리에 먹이 고인 테와 종이 결을 넣는다.
  딱딱한 윤곽과 곧은 방사형 줄기(물감 튄 모양)는 쓰지 않는다.
- 전체 인상은 '굵게 굽이치는 붓 물결'이다: 짙은 먹 가닥이 흐르며 붙었다 떨어지고(사이가 흰 결),
  끝은 가닥가닥 갈라져 마르고, 먹방울은 눈물방울 모양으로 날아간다.

사용법:  python3 tools/generate_textures.py            (출력: ./textures)
검사:    python3 tools/verify_textures.py
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")
SS = 2  # 슈퍼샘플 배율(안티에일리어싱)


# ----------------------------------------------------------------------------
# 공통 유틸
# ----------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fft_noise(h, w, rng, beta=2.0, ax=1.0, ay=1.0):
    """주기적(타일 가능) 컬러 노이즈. 평균 0, 표준편차 1.
    ax, ay 가 클수록 해당 축 방향으로 길게 늘어난(결이 긴) 노이즈가 된다."""
    white = rng.standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w
    f = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2)
    f[0, 0] = 1.0
    amp = f ** (-beta / 2.0)
    amp[0, 0] = 0.0
    out = np.fft.irfft2(np.fft.rfft2(white) * amp, s=(h, w))
    return (out - out.mean()) / (out.std() + 1e-9)


def noise1d(n, rng, beta=2.0):
    """주기적 1차원 노이즈(각도 방향 윤곽 흔들림 등에 사용)."""
    white = rng.standard_normal(n)
    f = np.fft.rfftfreq(n) * n
    f[0] = 1.0
    amp = f ** (-beta / 2.0)
    amp[0] = 0.0
    out = np.fft.irfft(np.fft.rfft(white) * amp, n=n)
    return (out - out.mean()) / (out.std() + 1e-9)


def blur(a, sigma):
    """FFT 가우시안 블러(가장자리 반사 패딩)."""
    if sigma <= 0:
        return a
    pad = int(sigma * 3) + 1
    p = np.pad(a, pad, mode="reflect")
    h, w = p.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2.0 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    out = np.fft.irfft2(np.fft.rfft2(p) * g, s=(h, w))
    return out[pad:-pad, pad:-pad]


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    return x + 0.5, y + 0.5


def downsample(a, factor=SS):
    """박스 필터 다운샘플."""
    h, w = a.shape
    return a.reshape(h // factor, factor, w // factor, factor).mean(axis=(1, 3))


def edge_fade(a, margin):
    """이미지 테두리에서 알파가 반드시 0이 되게 한다(플립북 프레임 간 번짐 방지)."""
    h, w = a.shape
    x, y = grid(h, w)
    d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    return a * smoothstep(0.0, margin, d - 1.0)


def save_white_alpha(alpha, name):
    """alpha(0..1 float) → 흰색 + 알파 RGBA PNG."""
    a8 = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba = np.empty(a8.shape + (4,), dtype=np.uint8)
    rgba[..., 0:3] = 255
    rgba[..., 3] = a8
    path = os.path.join(OUT_DIR, name)
    Image.fromarray(rgba, "RGBA").save(path, optimize=True)
    return path


class Ink:
    """먹 덩어리를 그리는 캔버스. 값은 0..1 커버리지(최대값 합성)."""

    def __init__(self, h, w):
        self.h, self.w = h, w
        self.a = np.zeros((h, w))
        self.x, self.y = grid(h, w)

    def _box(self, cx, cy, r):
        x0 = max(int(cx - r - 3), 0)
        x1 = min(int(cx + r + 4), self.w)
        y0 = max(int(cy - r - 3), 0)
        y1 = min(int(cy + r + 4), self.h)
        return x0, x1, y0, y1

    def disk(self, cx, cy, r, strength=1.0, aa=1.2):
        if r <= 0.05:
            return
        x0, x1, y0, y1 = self._box(cx, cy, r)
        if x0 >= x1 or y0 >= y1:
            return
        d = np.hypot(self.x[y0:y1, x0:x1] - cx, self.y[y0:y1, x0:x1] - cy)
        v = smoothstep(r + aa, r - aa, d) * strength
        np.maximum(self.a[y0:y1, x0:x1], v, out=self.a[y0:y1, x0:x1])

    def blob(self, cx, cy, r, rng, wobble=0.18, beta=2.6, squash=1.0, angle=0.0, strength=1.0):
        """윤곽이 울퉁불퉁한 먹 방울. squash<1 이면 angle 방향으로 길쭉해진다."""
        if r <= 0.3:
            return
        ext = r * (1.0 + wobble * 3.0) / max(min(squash, 1.0), 0.2)
        x0, x1, y0, y1 = self._box(cx, cy, ext)
        if x0 >= x1 or y0 >= y1:
            return
        dx = self.x[y0:y1, x0:x1] - cx
        dy = self.y[y0:y1, x0:x1] - cy
        ca, sa = math.cos(angle), math.sin(angle)
        u = dx * ca + dy * sa          # 길이 방향
        v = (-dx * sa + dy * ca) / squash  # 폭 방향(좁힘)
        d = np.hypot(u, v)
        th = np.arctan2(v, u)
        prof = noise1d(256, rng, beta)
        idx = ((th + math.pi) / (2 * math.pi) * 256).astype(int) % 256
        edge = r * (1.0 + wobble * prof[idx])
        val = smoothstep(edge + 1.2, edge - 1.2, d) * strength
        np.maximum(self.a[y0:y1, x0:x1], val, out=self.a[y0:y1, x0:x1])

    def streak(self, x0, y0, x1, y1, w0, w1, strength=1.0):
        """(x0,y0)→(x1,y1) 로 가늘어지는 먹 줄기(폭 w0→w1)."""
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 0.5:
            return
        m = max(w0, w1) + 3
        bx0 = max(int(min(x0, x1) - m), 0)
        bx1 = min(int(max(x0, x1) + m + 1), self.w)
        by0 = max(int(min(y0, y1) - m), 0)
        by1 = min(int(max(y0, y1) + m + 1), self.h)
        if bx0 >= bx1 or by0 >= by1:
            return
        px = self.x[by0:by1, bx0:bx1] - x0
        py = self.y[by0:by1, bx0:bx1] - y0
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        s = np.clip((px * ux + py * uy) / length, 0.0, 1.0)
        d = np.hypot(px - s * length * ux, py - s * length * uy)
        wid = w0 + (w1 - w0) * s
        val = smoothstep(wid + 1.0, wid - 1.0, d) * strength
        np.maximum(self.a[by0:by1, bx0:bx1], val, out=self.a[by0:by1, bx0:bx1])


def ease_out(t, p=2.0):
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** p


def screen(base, add):
    """먹을 덧칠한다(겹칠수록 짙어지되 1을 넘지 않는다)."""
    return 1.0 - (1.0 - base) * (1.0 - add)


# ----------------------------------------------------------------------------
# 먹 표현 도구
# ----------------------------------------------------------------------------
class Bank:
    """주기 노이즈 묶음. 임의 좌표로 샘플할 수 있다(좌표를 흔들어 번진 결을 만든다)."""

    def __init__(self, rng, n=1024):
        self.n = n
        self.cloud = fft_noise(n, n, rng, beta=2.7)   # 큰 구름결(번짐 윤곽)
        self.fine = fft_noise(n, n, rng, beta=1.8)    # 잔 결(가장자리 흐트러짐)
        self.grain = fft_noise(n, n, rng, beta=0.9)   # 종이 결(먹이 고르지 않게 먹은 자국)
        self.wx = fft_noise(n, n, rng, beta=3.2)      # 좌표 흔들기(가로)
        self.wy = fft_noise(n, n, rng, beta=3.2)      # 좌표 흔들기(세로)

    def s(self, name, sx, sy):
        a = getattr(self, name)
        return a[np.mod(sy, self.n).astype(int), np.mod(sx, self.n).astype(int)]


REF = 170.0  # 먹 덩어리 반지름이 이 값일 때 노이즈를 1:1로 쓴다(작은 덩어리도 같은 결이 보이게)


def sumi_alpha(x, y, cx, cy, radius, bank, off=(0.0, 0.0), warp=0.22, cloud=0.26, fine=0.05,
               squash=1.0, angle=0.0, wash=0.40, mid=0.74, core=0.98, halo=0.20, grain=0.12):
    """물 먹은 종이에 떨어진 먹 한 덩이.
    안쪽은 짙은 먹(core), 그 바깥은 중간 먹(mid), 가장자리는 옅은 먹물(wash)이고
    윤곽은 구름결로 번진다. 맨 가장자리에는 먹이 고인 얇은 테가 생긴다."""
    freq = REF / max(radius, 1.0)
    px, py = x - cx, y - cy
    sx, sy = px * freq + off[0], py * freq + off[1]
    qx = px + warp * radius * bank.s("wx", sx, sy)
    qy = py + warp * radius * bank.s("wy", sx, sy)
    ca, sa = math.cos(angle), math.sin(angle)
    u = qx * ca + qy * sa
    v = (-qx * sa + qy * ca) / squash
    f0 = 1.0 - np.hypot(u, v) / radius
    wsx, wsy = qx * freq + off[0] + 211.0, qy * freq + off[1] + 97.0
    c = bank.s("cloud", wsx, wsy)
    fn = bank.s("fine", wsx, wsy)
    c2 = bank.s("cloud", wsx * 0.6 + 505.0, wsy * 0.6 + 303.0)
    g = bank.s("fine", sx * 1.3 + 77.0, sy * 1.3 + 19.0)
    fw = f0 + cloud * c + fine * fn          # 옅은 먹물의 윤곽(많이 흐트러진다)
    fc = f0 + cloud * 0.55 * c               # 짙은 먹의 윤곽(덜 흐트러진다)
    a = wash * smoothstep(-0.02, 0.13, fw)   # 물기 많은 가장자리는 서서히 옅어진다
    a = a + (mid - wash) * smoothstep(0.10, 0.34, fw)
    wet = smoothstep(0.22, 0.44, fc)
    a = a + (core - mid) * wet
    # 가장자리에 먹이 고인 테
    a = a + 0.07 * (wash / 0.40) * smoothstep(0.02, 0.07, fw) * (1.0 - smoothstep(0.09, 0.17, fw)) * smoothstep(-0.6, 0.6, c2)
    # 윤곽 밖으로 스며 나간 아주 옅은 번짐
    a = a + halo * (wash / 0.40) * smoothstep(-0.34, 0.02, fw) ** 1.6 * (1.0 - smoothstep(0.0, 0.10, fw)) * smoothstep(-1.0, 0.8, c2)
    # 종이 결: 옅은 곳일수록 얼룩덜룩하다
    a = a * (1.0 - grain * (1.0 - wet) * smoothstep(-0.4, 1.4, g))
    return np.clip(a, 0.0, 1.0)


def sumi_blot(ink, cx, cy, radius, bank, **kw):
    """먹 덩이를 캔버스에 덧칠한다(덩이 주변만 계산)."""
    if radius < 0.8:
        return
    ext = radius * 2.1 / max(min(kw.get("squash", 1.0), 1.0), 0.25) + 6
    x0, x1 = max(int(cx - ext), 0), min(int(cx + ext) + 1, ink.w)
    y0, y1 = max(int(cy - ext), 0), min(int(cy + ext) + 1, ink.h)
    if x0 >= x1 or y0 >= y1:
        return
    val = sumi_alpha(ink.x[y0:y1, x0:x1], ink.y[y0:y1, x0:x1], cx, cy, radius, bank, **kw)
    # 계산 영역 테두리에서 끊겨 보이지 않게 가장자리로 갈수록 0으로
    d = np.hypot(ink.x[y0:y1, x0:x1] - cx, ink.y[y0:y1, x0:x1] - cy)
    val = val * smoothstep(ext, ext * 0.8, d)
    ink.a[y0:y1, x0:x1] = screen(ink.a[y0:y1, x0:x1], val)


def flick_params(rng, steps=18, curl=0.5):
    """붓끝에서 튕겨 나간 가는 먹 줄(삐침) 하나의 굽은 정도."""
    drift = rng.normal(0, curl) / steps
    return drift + rng.normal(0, curl * 0.35, steps) / math.sqrt(steps)


def flick(ink, x0, y0, ang, length, w0, turns, strength=1.0, upto=1.0):
    """가늘어지며 휘는 먹 줄. upto(0~1)만큼만 그린다."""
    steps = len(turns)
    seg = length / steps
    x, y, a = x0, y0, ang
    w_prev = w0
    for k in range(int(round(steps * min(max(upto, 0.0), 1.0)))):
        s = (k + 1) / steps
        nx, ny = x + math.cos(a) * seg, y + math.sin(a) * seg
        w = w0 * (1.0 - s) ** 1.2 + 0.30
        ink.streak(x, y, nx, ny, w_prev, w, strength * (1.0 - 0.55 * s))
        x, y, w_prev = nx, ny, w
        a += turns[k]


def speckle(ink, cx, cy, r, rng, strength=1.0):
    """아주 작은 먹 점. 조금 큰 것은 윤곽을 울퉁불퉁하게."""
    if r > 2.5:
        ink.blob(cx, cy, r, rng, wobble=0.22, beta=2.2, strength=strength)
    else:
        ink.disk(cx, cy, r, strength=strength)


# ----------------------------------------------------------------------------
# 굵은 붓 표현 도구 (물결치는 먹 줄기 / 눈물방울 먹방울 / 갈필 결)
# ----------------------------------------------------------------------------
BOLD = dict(wash=0.50, mid=0.86, core=1.0, halo=0.05, grain=0.06, warp=0.18, cloud=0.22, fine=0.04)


def tongue(ink, x0, y0, ang, length, w0, curl=0.0, upto=1.0, strength=1.0, belly=0.25, steps=22, turns=None):
    """굵게 시작해 뾰족하게 끝나며 한쪽으로 말리는 먹 줄기(파도 끝처럼).
    curl: 전체 길이 동안 꺾이는 각(rad). upto(0~1)만큼만 자라난 상태로 그린다(끝은 항상 뾰족하다)."""
    n = int(round(steps * min(max(upto, 0.0), 1.0)))
    if n < 1 or w0 <= 0.2:
        return x0, y0
    seg = length / steps
    x, y, a = x0, y0, ang

    def width(s):
        return w0 * (1.0 - s) ** 0.85 * (1.0 + belly * math.sin(math.pi * min(1.0, s * 1.6))) + 0.25

    for k in range(n):
        s0, s1 = k / n, (k + 1) / n
        a += curl / steps + (turns[k] if turns is not None else 0.0)
        nx, ny = x + math.cos(a) * seg, y + math.sin(a) * seg
        ink.streak(x, y, nx, ny, width(s0), width(s1), strength)
        x, y = nx, ny
    return x, y


def teardrop(ink, cx, cy, r, ang, tail=3.0, curl=0.0, strength=1.0):
    """눈물방울 먹방울. ang 방향으로 날아가는 모양(머리가 앞, 가는 꼬리가 뒤)."""
    if r < 0.4:
        return
    ink.disk(cx, cy, r, strength=strength)
    tongue(ink, cx, cy, ang + math.pi, r * tail, r * 0.93, curl=curl, strength=strength, belly=0.0, steps=14)


def polar_streaks(x, y, cx, cy, rng, n_theta=1024, n_r=256, r_max=1.0):
    """중심에서 바깥으로 뻗는 갈필 결(각도 방향으로 잘고, 반지름 방향으로 길다)."""
    n = fft_noise(n_theta, n_r, rng, beta=1.5, ax=14.0, ay=1.0)
    th = np.arctan2(y - cy, x - cx)
    rr = np.hypot(x - cx, y - cy) / r_max
    ti = ((th + math.pi) / (2 * math.pi) * n_theta).astype(int) % n_theta
    ri = np.clip(rr * 0.5 * n_r, 0, n_r - 1).astype(int)
    return n[ti, ri], rr


# ----------------------------------------------------------------------------
# 1) 먹 튀김 플립북 4x4 (터짐 → 줄기가 말려 나감 → 갈라지며 마름)
# ----------------------------------------------------------------------------
def make_splash_flipbook(seed=11):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    bank = Bank(rng, 1024)
    x, y = grid(F, F)
    streaks, rr = polar_streaks(x, y, c, c, rng, r_max=F * 0.5)

    lobes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.55), rng.uniform(0.45, 0.7)) for _ in range(3)]
    n_t = 8
    t_ang = np.sort(rng.uniform(0, 2 * math.pi, n_t)) + rng.normal(0, 0.2, n_t)
    t_len = rng.uniform(0.14, 0.36, n_t) * F
    t_w = rng.uniform(0.008, 0.024, n_t) * F
    t_curl = np.where(rng.uniform(0, 1, n_t) < 0.8, 1.0, -1.0) * rng.uniform(0.9, 2.2, n_t)   # 대부분 같은 쪽으로 말린다
    t_die = rng.uniform(0.5, 0.9, n_t)
    n_d = 11
    d_ang = rng.uniform(0, 2 * math.pi, n_d)
    d_dist = rng.uniform(0.24, 0.42, n_d) * F
    d_r = rng.uniform(0.007, 0.020, n_d) * F
    d_die = rng.uniform(0.45, 0.95, n_d)
    d_curl = rng.normal(0, 0.5, n_d)
    n_dot = 60
    dot_ang = rng.uniform(0, 2 * math.pi, n_dot)
    dot_dist = (rng.uniform(0.12, 1.0, n_dot) ** 0.8) * F * 0.43
    dot_r = (rng.pareto(2.4, n_dot) * 0.003 + 0.002).clip(0.002, 0.011) * F
    dot_die = rng.uniform(0.35, 1.0, n_dot)
    dry_noise = bank.s("cloud", x * 1.3 + 400, y * 1.3 + 150) + 0.3 * bank.s("fine", x * 1.2, y * 1.2)

    sheet = np.zeros((1024, 1024))
    for f in range(16):
        t = f / 15.0
        ink = Ink(F, F)
        spread = ease_out(t * 3.0, 2.4)
        radius = F * (0.05 + 0.115 * spread + 0.02 * t)
        tone = dict(BOLD)
        tone["mid"] = 0.50 + 0.36 * (1.0 - smoothstep(0.55, 0.95, t))
        tone["core"] = tone["mid"] + 0.14 * (1.0 - smoothstep(0.35, 0.8, t))
        sumi_blot(ink, c, c, radius, bank, off=(40.0, 70.0), **tone)
        for ang, dist, size in lobes:
            sumi_blot(ink, c + math.cos(ang) * radius * dist, c + math.sin(ang) * radius * dist,
                      radius * size, bank, off=(ang * 90.0, 310.0), **tone)
        # 말려 나가는 먹 줄기
        grow = ease_out(t * 3.0 + 0.05, 2.0)
        for i in range(n_t):
            thin = 1.0 - smoothstep(t_die[i] - 0.4, t_die[i], t)
            if thin <= 0.03:
                continue
            start = radius * 0.45
            tongue(ink, c + math.cos(t_ang[i]) * start, c + math.sin(t_ang[i]) * start, t_ang[i] - 0.35 * t_curl[i],
                   t_len[i], t_w[i] * thin, curl=t_curl[i], upto=grow, belly=0.5)
        # 날아가는 눈물방울 먹방울(머리가 바깥쪽)
        for i in range(n_d):
            life = 1.0 - smoothstep(d_die[i] - 0.3, d_die[i], t)
            if life <= 0.05 or t <= 0.0:
                continue
            e = ease_out(t * 2.4, 2.0)
            d = radius * 0.6 + (d_dist[i] - radius * 0.6) * e
            teardrop(ink, c + math.cos(d_ang[i]) * d, c + math.sin(d_ang[i]) * d, d_r[i] * life, d_ang[i],
                     tail=1.4 + 3.2 * (1.0 - e), curl=d_curl[i])
        for i in range(n_dot):
            fade = 1.0 - smoothstep(dot_die[i] - 0.3, dot_die[i], t)
            if fade <= 0.05 or t <= 0.0:
                continue
            d = dot_dist[i] * ease_out(t * 2.6 + 0.1, 2.0)
            ink.disk(c + math.cos(dot_ang[i]) * d, c + math.sin(dot_ang[i]) * d, dot_r[i] * (0.5 + 0.5 * fade))
        # 갈필: 바깥쪽일수록, 시간이 갈수록 붓결대로 갈라지며 빠진다
        thr = -3.2 + 3.9 * smoothstep(0.3, 1.0, t)
        keep = smoothstep(thr - 0.45, thr + 0.45, dry_noise + 0.75 * streaks + 1.1 * (1.0 - np.clip(rr, 0, 1)) - 0.6)
        a = ink.a * keep * (1.0 - 0.45 * smoothstep(0.75, 1.0, t))
        frame = downsample(edge_fade(a, 6 * SS))
        r, col = divmod(f, 4)
        sheet[r * 256:(r + 1) * 256, col * 256:(col + 1) * 256] = frame
    return sheet


# ----------------------------------------------------------------------------
# 2) 물결치는 붓획 (머리 / 몸통(가로 타일) / 꼬리 + 전체 한 획)
# ----------------------------------------------------------------------------
def make_brush_strip(seed=23):
    """3조각(머리|몸통|꼬리)이 이어진 긴 띠를 만든다.
    획은 여러 가닥의 먹 줄기가 흐르며 붙었다 떨어졌다 하는 모양이다(가닥 사이가 흰 결로 남는다).
    가닥의 굽이와 결 노이즈가 조각 폭을 주기로 반복되므로 조각 경계에서 정확히 이어진다."""
    rng = np.random.default_rng(seed)
    PW, PH = 512 * SS, 256 * SS       # 조각 하나의 작업 해상도
    W = PW * 3
    two_pi = 2.0 * math.pi
    n_long = np.tile(fft_noise(PH, PW, rng, beta=2.0, ax=34.0, ay=1.0), (1, 3))
    n_fine = np.tile(fft_noise(PH, PW, rng, beta=1.4, ax=12.0, ay=1.0), (1, 3))
    n_edge = np.tile(fft_noise(PH, PW, rng, beta=2.0, ax=6.0, ay=1.0), (1, 3))
    bristle = noise1d(PH, rng, beta=1.3)[:, None]
    x, y = grid(PH, W)
    u = x / PW                        # 0..3 (0~1 머리, 1~2 몸통, 2~3 꼬리)
    conv = smoothstep(0.10, 0.95, u)  # 머리에서는 가닥이 한 덩어리, 몸통으로 가며 풀린다
    meander = PH * (0.026 * np.sin(two_pi * u + 0.6) + 0.012 * np.sin(2 * two_pi * u + 2.1)) * conv
    mid = PH * 0.5 + meander
    K = 8
    base = np.linspace(-0.265, 0.265, K) + rng.normal(0, 0.010, K)
    depth = np.full((PH, W), -1e9)
    for i in range(K):
        k1, k2 = int(rng.integers(1, 3)), int(rng.integers(1, 4))
        p1, p2, p3 = rng.uniform(0, two_pi, 3)
        cen = base[i] * PH * (0.72 + 0.28 * conv)
        cen = cen + PH * (0.022 * np.sin(two_pi * k1 * u + p1) + 0.009 * np.sin(two_pi * 3 * u + p2)) * conv
        half = rng.uniform(0.044, 0.074) * PH * (1.0 + 0.32 * np.sin(two_pi * k2 * u + p3))
        half = half * (1.0 + 0.9 * (1.0 - conv))
        # 꼬리: 가닥마다 다른 길이에서 뾰족하게 끝나고, 살짝 부챗살로 벌어진다
        end = rng.uniform(2.30, 2.95)
        tt = np.clip((u - 2.0) / (end - 2.0), 0.0, 1.0)
        half = half * np.where(u > 2.0, (1.0 - tt) ** rng.uniform(0.7, 1.3), 1.0)
        cen = cen + np.where(u > 2.0, np.sign(base[i]) * rng.uniform(0.0, 0.07) * PH * (u - 2.0) ** 2, 0.0)
        depth = np.maximum(depth, np.where(half > 1.0, half - np.abs(y - (mid + cen)), -1e9))
    # 머리(起筆): 둥글게 눌러 찍은 시작
    rise = np.clip((u - 0.07) / 0.24, 0.0, 1.0)
    env = PH * 0.41 * np.sqrt(np.clip(rise * (2.0 - rise), 0.0, 1.0))
    depth = np.minimum(depth, env - np.abs(y - mid))
    depth = depth + PH * 0.010 * n_edge                      # 가장자리가 반듯하지 않게
    alpha = smoothstep(-1.3, 1.3, depth)
    # 갈필: 머리는 먹이 흥건, 몸통은 긴 흰 결이 조금, 꼬리는 마른 붓
    vn = (y - mid) / (PH * 0.40)
    dry = np.interp(u, [0.0, 0.3, 0.9, 1.0, 2.0, 2.4, 3.0], [-3.4, -3.0, -1.8, -1.75, -1.75, -0.75, 0.9])
    field = 0.9 * n_long + 0.45 * n_fine + 0.5 * bristle - dry - 1.1 * np.abs(vn) ** 4
    field = field - 0.9 * smoothstep(PH * 0.03, 0.0, depth)   # 가닥 가장자리는 더 말라 있다
    keep = smoothstep(-0.12, 0.12, field)
    tone = 0.80 + 0.20 * smoothstep(-0.3, 0.9, field)
    a = np.clip(alpha * keep * tone, 0, 1)
    # 흐름을 따라 길게 난 가는 흰 결(붓털이 갈라진 자리). 몸통 폭을 주기로 반복된다
    slit = np.zeros((PH, W))
    for j in range(5):
        q1, q2, q3 = rng.uniform(0, two_pi, 3)
        line = PH * (rng.uniform(-0.22, 0.22) + 0.030 * np.sin(two_pi * u + q1) + 0.012 * np.sin(two_pi * 2 * u + q2))
        gate = smoothstep(-0.15, 0.55, np.sin(two_pi * int(rng.integers(1, 3)) * u + q3)) * conv
        thick = PH * rng.uniform(0.004, 0.009) * gate
        slit = np.maximum(slit, smoothstep(thick + 1.2, thick - 0.6, np.abs(y - (mid + line))) * (gate > 0.05))
    a = a * (1.0 - 0.92 * slit)
    # 붓을 댄 자리에서 뒤로 튄 먹방울
    ink = Ink(PH, W)
    for _ in range(9):
        px = rng.uniform(0.035, 0.30) * PW
        side = rng.choice([-1, 1])
        py = PH * 0.5 + side * PH * rng.uniform(0.30, 0.42)
        teardrop(ink, px, py, rng.uniform(1.6, 4.6) * SS, math.pi + side * rng.uniform(0.1, 0.7), tail=rng.uniform(2.0, 3.6),
                 curl=rng.normal(0, 0.4))
    for _ in range(22):
        px = rng.uniform(0.03, 0.42) * PW
        py = PH * 0.5 + rng.choice([-1, 1]) * PH * rng.uniform(0.33, 0.45)
        ink.disk(px, py, float(np.clip(rng.pareto(2.2) * 1.0 + 0.7, 0.7, 3.2)) * SS)
    a = np.maximum(a, ink.a)
    yy = np.minimum(y, PH - y)
    a = a * smoothstep(1.0 * SS, 6.0 * SS, yy)
    return a, PW, PH


def make_brush_textures():
    a, PW, PH = make_brush_strip()
    x, _ = grid(PH, PW * 3)
    full_src = a * smoothstep(3 * SS, 10 * SS, x) * smoothstep(3 * SS, 10 * SS, PW * 3 - x)
    pieces = {}
    pieces["head"] = downsample(a[:, 0:PW] * smoothstep(1 * SS, 6 * SS, x[:, 0:PW]))
    pieces["body"] = downsample(a[:, PW:2 * PW])
    tail_x = x[:, 0:PW]
    pieces["tail"] = downsample(a[:, 2 * PW:3 * PW] * smoothstep(1 * SS, 6 * SS, PW - tail_x))
    # 전체 한 획: 3조각 띠를 1024x256 으로 축소
    full_img = Image.fromarray((np.clip(full_src, 0, 1) * 65535).astype(np.uint16).astype(np.int32), "I")
    full = np.asarray(full_img.resize((1024, 256), Image.BOX), dtype=np.float64) / 65535.0
    pieces["full"] = full
    return pieces


# ----------------------------------------------------------------------------
# 3) 먹방울 3종 (눈물방울 모양. 머리가 그림 '아래쪽', 꼬리가 '위쪽')
#    코드가 먹방울을 날아가는 방향으로 돌려 주므로 방향을 바꾸지 말 것.
# ----------------------------------------------------------------------------
def make_drops(seed=37):
    rng = np.random.default_rng(seed)
    S = 256 * SS
    c = S / 2
    down = math.pi / 2          # 그림 좌표에서 아래쪽
    out = []
    # A: 통통한 눈물방울
    ink = Ink(S, S)
    teardrop(ink, c, S * 0.66, S * 0.150, down, tail=3.3, curl=0.28)
    ink.disk(c + S * 0.20, S * 0.36, S * 0.022)
    ink.disk(c - S * 0.17, S * 0.50, S * 0.013)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # B: 길게 끌리는 가는 먹방울
    ink = Ink(S, S)
    teardrop(ink, c + S * 0.02, S * 0.76, S * 0.088, down, tail=7.2, curl=-0.42)
    ink.disk(c - S * 0.14, S * 0.30, S * 0.016)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # C: 작은 눈물방울 둘과 잔 점
    ink = Ink(S, S)
    teardrop(ink, c - S * 0.10, S * 0.62, S * 0.092, down + 0.22, tail=3.0, curl=0.3)
    teardrop(ink, c + S * 0.15, S * 0.44, S * 0.056, down - 0.18, tail=3.4, curl=-0.3)
    for _ in range(7):
        ink.disk(c + rng.uniform(-0.3, 0.3) * S, rng.uniform(0.2, 0.85) * S, rng.uniform(0.008, 0.02) * S)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    return out


# ----------------------------------------------------------------------------
# 4) 바닥 데칼 3종 (말려 나간 먹 자국 / 한쪽으로 쏠린 자국 / 붓 자국)
# ----------------------------------------------------------------------------
def make_ground_radial(seed=41):
    rng = np.random.default_rng(seed)
    S = 512 * SS
    c = S / 2
    bank = Bank(rng, 1024)
    ink = Ink(S, S)
    x, y = ink.x, ink.y
    streaks, rr = polar_streaks(x, y, c, c, rng, r_max=S * 0.5)
    # 말려 나간 먹 줄기
    n_t = 10
    angs = np.sort(rng.uniform(0, 2 * math.pi, n_t)) + rng.normal(0, 0.2, n_t)
    for ang in angs:
        start = S * rng.uniform(0.06, 0.11)
        curl = (1.0 if rng.uniform() < 0.8 else -1.0) * rng.uniform(0.9, 2.2)   # 대부분 같은 쪽으로 말린다
        tongue(ink, c + math.cos(ang) * start, c + math.sin(ang) * start, ang - 0.35 * curl, S * rng.uniform(0.14, 0.34),
               S * rng.uniform(0.008, 0.026), curl=curl, belly=0.5)
    ink.a = ink.a * smoothstep(-0.5, 0.2, 0.9 * streaks + 1.6 * (1.0 - np.clip(rr, 0, 1)) - 0.55)
    # 가운데 먹 덩이
    sumi_blot(ink, c, c, S * 0.17, bank, off=(20.0, 60.0), **BOLD)
    for _ in range(4):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.06, 0.13) * S
        sumi_blot(ink, c + math.cos(ang) * d, c + math.sin(ang) * d, S * rng.uniform(0.07, 0.11), bank,
                  off=(rng.uniform(0, 900), rng.uniform(0, 900)), **BOLD)
    # 눈물방울 먹방울(머리가 바깥쪽)과 잔 점
    for _ in range(16):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.27, 0.43) * S
        teardrop(ink, c + math.cos(ang) * d, c + math.sin(ang) * d, S * rng.uniform(0.006, 0.019), ang + rng.normal(0, 0.2),
                 tail=rng.uniform(1.8, 4.2), curl=rng.normal(0, 0.4))
    for _ in range(110):
        ang = rng.uniform(0, 2 * math.pi)
        dist = (rng.uniform(0.25, 1.0) ** 0.8) * S * 0.45
        ink.disk(c + math.cos(ang) * dist, c + math.sin(ang) * dist, float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.009)) * S)
    return downsample(edge_fade(ink.a, 8 * SS))


def make_ground_directional(seed=43):
    """먹이 이미지 '위쪽'으로 쏠려 튄 자국(발로 박차고 나간 방향의 반대로 깔아 쓴다)."""
    rng = np.random.default_rng(seed)
    S = 512 * SS
    cx, cy = S / 2, S * 0.78
    bank = Bank(rng, 1024)
    ink = Ink(S, S)
    x, y = ink.x, ink.y
    streaks, rr = polar_streaks(x, y, cx, cy, rng, r_max=S * 0.72)
    up = -math.pi / 2
    # 위로 말려 올라간 먹 줄기
    for _ in range(10):
        ang = up + rng.normal(0, 0.42)
        start = S * rng.uniform(0.03, 0.08)
        ln = rng.uniform(0.22, 0.52) * S * (1.0 - 0.35 * min(abs(ang - up), 1.5))
        tongue(ink, cx + math.cos(ang) * start, cy + math.sin(ang) * start, ang, ln, S * rng.uniform(0.008, 0.026),
               curl=rng.choice([-1.0, 1.0]) * rng.uniform(0.5, 1.7), belly=0.5)
    ink.a = ink.a * smoothstep(-0.5, 0.2, 0.9 * streaks + 1.7 * (1.0 - np.clip(rr, 0, 1)) - 0.6)
    # 박찬 자리의 먹 덩이
    sumi_blot(ink, cx, cy, S * 0.11, bank, off=(70.0, 20.0), squash=0.85, angle=math.pi / 2, **BOLD)
    sumi_blot(ink, cx + S * 0.05, cy - S * 0.05, S * 0.065, bank, off=(480.0, 300.0), **BOLD)
    sumi_blot(ink, cx - S * 0.055, cy - S * 0.03, S * 0.055, bank, off=(820.0, 610.0), **BOLD)
    # 위로 날아간 눈물방울 먹방울과 잔 점
    for _ in range(18):
        ang = up + rng.normal(0, 0.5)
        dist = rng.uniform(0.22, 0.66) * S
        px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        if S * 0.05 < px < S * 0.95 and S * 0.05 < py < S * 0.95:
            teardrop(ink, px, py, S * rng.uniform(0.006, 0.018), ang + rng.normal(0, 0.15), tail=rng.uniform(2.0, 4.5),
                     curl=rng.normal(0, 0.35))
    for _ in range(120):
        ang = up + rng.normal(0, 0.55)
        dist = (rng.uniform(0.08, 1.0) ** 0.9) * S * 0.72
        px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        if 0 < px < S and 0 < py < S:
            ink.disk(px, py, float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.009)) * S)
    return downsample(edge_fade(ink.a, 8 * SS))


def make_ground_brushmark(seed=47):
    """발을 쓸듯 그은 짧고 굵은 초승달 붓 자국."""
    rng = np.random.default_rng(seed)
    S = 512 * SS
    x, y = grid(S, S)
    # 이미지 아래쪽 바깥에 중심을 둔 원호
    ocx, ocy, R = S * 0.5, S * 1.30, S * 0.86
    dx, dy = x - ocx, y - ocy
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dx, -dy)                 # 0 = 위쪽, 좌(-)우(+)
    span = 0.50
    s = (ang + span) / (2 * span)             # 획 진행 0..1 (왼쪽 → 오른쪽)
    sc = np.clip(s, 0, 1)
    half = S * 0.135 * np.sin(sc * math.pi) ** 0.55 * (1.15 - 0.5 * sc)
    v = (rad - R) / np.maximum(half, 1e-3)
    NW, NH = 1024, 256
    n_long = fft_noise(NH, NW, rng, beta=2.0, ax=30.0, ay=1.0)
    n_fine = fft_noise(NH, NW, rng, beta=1.3, ax=9.0, ay=1.0)
    n_edge = fft_noise(NH, NW, rng, beta=2.2, ax=4.0, ay=1.0)
    bristle = noise1d(NH, rng, beta=1.3)
    si = np.clip((s * 0.8 + 0.1) * NW, 0, NW - 1).astype(int)
    vi = np.clip((v * 0.5 + 0.5) * (NH - 1), 0, NH - 1).astype(int)
    inside = smoothstep(1.0, 0.93, np.abs(v) + 0.07 * n_edge[vi, si]) * (s > 0) * (s < 1)
    field = 0.9 * bristle[vi] + 0.9 * n_long[vi, si] + 0.4 * n_fine[vi, si]
    field = field - (-2.9 + 3.9 * sc ** 1.3 + 1.2 * np.abs(v) ** 4)
    a = inside * smoothstep(-0.12, 0.12, field) * (0.80 + 0.20 * smoothstep(-0.3, 0.9, field))
    ink = Ink(S, S)
    ink.a = np.clip(a, 0, 1)
    # 시작점 쪽에 먹이 고인 덩이와 뒤로 튄 먹방울
    bank = Bank(rng, 1024)
    sx, sy = ocx + R * math.sin(-span * 0.86), ocy - R * math.cos(-span * 0.86)
    sumi_blot(ink, sx, sy, S * 0.075, bank, off=(90.0, 410.0), **BOLD)
    for _ in range(8):
        a0 = math.pi + rng.normal(0, 0.9)
        d0 = S * rng.uniform(0.08, 0.17)
        px, py = sx + math.cos(a0) * d0, sy + math.sin(a0) * d0 * 0.8
        if px > S * 0.03:
            teardrop(ink, px, py, S * rng.uniform(0.006, 0.014), a0, tail=rng.uniform(2.0, 3.6), curl=rng.normal(0, 0.4))
    for _ in range(50):
        a0 = rng.uniform(0, 2 * math.pi)
        d0 = min(abs(rng.normal(0, 0.10)) * S + S * 0.07, S * 0.2)
        ink.disk(sx + math.cos(a0) * d0, sy + math.sin(a0) * d0 * 0.8, float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.009)) * S)
    return downsample(edge_fade(ink.a, 8 * SS))


# ----------------------------------------------------------------------------
# 5) 먹구름 플립북 4x4 (몽글몽글한 먹 구름이 말리며 퍼지다 흩어진다)
# ----------------------------------------------------------------------------
def make_smoke_flipbook(seed=53):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    bank = Bank(rng, 1024)
    x, y = grid(F, F)
    n_p = 15
    ang = rng.uniform(0, 2 * math.pi, n_p)
    dist0 = rng.uniform(0.02, 0.10, n_p) * F
    r0 = rng.uniform(0.060, 0.125, n_p) * F
    spread = rng.uniform(1.3, 2.6, n_p)
    die = rng.uniform(0.55, 1.0, n_p)
    rise = rng.uniform(0.02, 0.09, n_p) * F
    spin = rng.choice([-1.0, 1.0], n_p)
    phase = rng.uniform(0, 1, n_p)
    wxn = bank.s("wx", x * 0.9, y * 0.9)
    wyn = bank.s("wy", x * 0.9, y * 0.9)
    dry_noise = bank.s("cloud", x * 1.2 + 200, y * 1.2 + 640) + 0.35 * bank.s("fine", x * 1.3, y * 1.3)

    sheet = np.zeros((1024, 1024))
    for f in range(16):
        t = f / 15.0
        qx = x + F * 0.030 * (0.5 + t) * wxn
        qy = y + F * 0.030 * (0.5 + t) * wyn
        union = np.zeros((F, F))
        tone = np.zeros((F, F))
        grow = ease_out(t * 2.2 + 0.15, 2.0)
        for i in range(n_p):
            life = 1.0 - smoothstep(die[i] - 0.5, die[i], t)
            ri = r0[i] * (0.5 + 0.8 * grow) * life
            if ri < 1.0:
                continue
            d_i = dist0[i] * (1.0 + spread[i] * ease_out(t, 1.6))
            px = c + math.cos(ang[i]) * d_i
            py = c + math.sin(ang[i]) * d_i - rise[i] * t
            ddx, ddy = qx - px, qy - py
            dd = np.hypot(ddx, ddy)
            inside = smoothstep(-1.5, 1.5, ri - dd)
            # 구름 한 덩이: 바깥쪽 테는 짙은 먹, 안쪽은 옅은 먹. 나중 덩이가 앞 덩이를 덮는다
            outward = (ddx * math.cos(ang[i]) + ddy * math.sin(ang[i])) / np.maximum(dd, 1e-6)
            rim = smoothstep(0.55, 0.97, dd / ri) * (0.30 + 0.70 * smoothstep(-0.5, 0.6, outward))
            tone = tone * (1.0 - inside) + inside * (0.60 + 0.40 * rim)
            union = np.maximum(union, inside)
        a = union * tone
        thr = -3.2 + 3.4 * smoothstep(0.35, 1.0, t)
        a = a * smoothstep(thr - 0.4, thr + 0.4, dry_noise) * (0.97 - 0.5 * smoothstep(0.7, 1.0, t))
        if f == 15:
            a = a * 0.6
        frame = downsample(edge_fade(a, 10 * SS))
        rr_, cc = divmod(f, 4)
        sheet[rr_ * 256:(rr_ + 1) * 256, cc * 256:(cc + 1) * 256] = frame
    return sheet


# ----------------------------------------------------------------------------
# 6) 흰 반짝임 (네 갈래 빛. 흰색으로만 쓴다)
# ----------------------------------------------------------------------------
def make_glint():
    S = 256 * SS
    c = S / 2.0
    x, y = grid(S, S)
    dx, dy = np.abs(x - c) / (S * 0.46), np.abs(y - c) / (S * 0.46)
    r = np.hypot(dx, dy)

    def spike(along, across, reach, thick):
        t = np.clip(1.0 - along / reach, 0.0, 1.0)
        return t ** 1.6 * np.exp(-(across / (thick * (t + 0.04))) ** 2)

    a = np.maximum(spike(dx, dy, 1.0, 0.030), spike(dy, dx, 1.0, 0.030))
    ddx, ddy = (dx + dy) / math.sqrt(2), np.abs(dx - dy) / math.sqrt(2)
    a = np.maximum(a, 0.7 * spike(ddx, ddy, 0.42, 0.028))
    a = np.maximum(a, np.exp(-(r / 0.085) ** 2))
    a = np.clip(a + 0.22 * np.exp(-(r / 0.30) ** 2) * smoothstep(1.0, 0.5, r), 0, 1)
    return downsample(edge_fade(a, 5 * SS))


# ----------------------------------------------------------------------------
# 미리보기 시트
# ----------------------------------------------------------------------------
def make_preview(files):
    """회색 배경 위에 모든 텍스처를 검정/흰색으로 물들여 나란히 깐다."""
    cell_w, cell_h, pad, label_h = 420, 300, 18, 26
    cols = 2
    rows = len(files)
    W = pad + cols * (cell_w + pad)
    H = pad + 44 + rows * (cell_h + label_h + pad)
    sheet = Image.new("RGB", (W, H), (128, 128, 128))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
        font_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 18)
    except OSError:
        font = font_b = ImageFont.load_default()
    draw.text((pad, pad), "MukYeongBo ink textures  |  left: tinted BLACK   right: tinted WHITE   (bg = gray 128)",
              fill=(255, 255, 255), font=font_b)
    y = pad + 44
    for name in files:
        img = Image.open(os.path.join(OUT_DIR, name)).convert("RGBA")
        alpha = img.getchannel("A")
        scale = min(cell_w / img.width, cell_h / img.height)
        size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
        alpha_s = alpha.resize(size, Image.LANCZOS)
        for ci, tint in enumerate([(0, 0, 0), (255, 255, 255)]):
            x0 = pad + ci * (cell_w + pad)
            draw.rectangle([x0 - 1, y - 1, x0 + cell_w, y + cell_h], outline=(96, 96, 96))
            layer = Image.new("RGB", size, tint)
            ox = x0 + (cell_w - size[0]) // 2
            oy = y + (cell_h - size[1]) // 2
            sheet.paste(layer, (ox, oy), alpha_s)
        draw.text((pad, y + cell_h + 4), f"{name}   {img.width}x{img.height}", fill=(0, 0, 0), font=font)
        y += cell_h + label_h + pad
    path = os.path.join(OUT_DIR, "00_preview_sheet.png")
    sheet.save(path, optimize=True)
    return path


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = []

    def emit(alpha, name):
        save_white_alpha(alpha, name)
        files.append(name)
        print(f"  saved {name}  {alpha.shape[1]}x{alpha.shape[0]}")

    print("generating textures →", os.path.normpath(OUT_DIR))
    emit(make_splash_flipbook(), "01_ink_splash_flipbook_4x4.png")
    brush = make_brush_textures()
    emit(brush["full"], "02_brush_stroke_full.png")
    emit(brush["head"], "02a_brush_stroke_head.png")
    emit(brush["body"], "02b_brush_stroke_body.png")
    emit(brush["tail"], "02c_brush_stroke_tail.png")
    for i, d in enumerate(make_drops()):
        emit(d, f"03{'abc'[i]}_ink_drop_{'abc'[i]}.png")
    emit(make_ground_radial(), "04a_ground_splat_radial.png")
    emit(make_ground_directional(), "04b_ground_splat_directional.png")
    emit(make_ground_brushmark(), "04c_ground_brush_mark.png")
    emit(make_smoke_flipbook(), "05_ink_smoke_flipbook_4x4.png")
    emit(make_glint(), "06_glint_star.png")
    print("  saved", os.path.basename(make_preview(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
