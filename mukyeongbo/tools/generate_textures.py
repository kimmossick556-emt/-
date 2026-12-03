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


def sumi_alpha(x, y, cx, cy, radius, bank, off=(0.0, 0.0), warp=0.26, cloud=0.32, fine=0.05,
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
    a = a + (mid - wash) * smoothstep(0.06, 0.24, fw)
    wet = smoothstep(0.13, 0.34, fc)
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


# 가는 삐침(먹 덩이에서 튕겨 나간 실 같은 줄)을 그릴지. 가시처럼 보여서 끈다.
# 꺼 두어도 난수는 그대로 쓰이므로 나머지 무늬(번짐·점·획)는 한 픽셀도 달라지지 않는다.
HAIRLINES = False


def flick(ink, x0, y0, ang, length, w0, turns, strength=1.0, upto=1.0):
    """가늘어지며 휘는 먹 줄. upto(0~1)만큼만 그린다."""
    if not HAIRLINES:
        return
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


def scribble(ink, cx, cy, r, rng, w=1.0, strength=0.75, turns=2.4):
    """붓끝이 휘갈기고 지나간 가는 고리 줄."""
    th0 = rng.uniform(0, 2 * math.pi)
    p1, p2 = rng.uniform(0, 2 * math.pi, 2)
    sq = rng.uniform(0.45, 0.8)
    rot = rng.uniform(0, math.pi)
    n = int(60 * turns)
    prev = None
    for k in range(n + 1):
        t = k / n
        th = th0 + t * turns * 2 * math.pi
        rr = r * (0.55 + 0.45 * t) * (1.0 + 0.18 * math.sin(3 * th + p1) + 0.10 * math.sin(5 * th + p2))
        lx, ly = rr * math.cos(th), rr * sq * math.sin(th)
        px = cx + lx * math.cos(rot) - ly * math.sin(rot)
        py = cy + lx * math.sin(rot) + ly * math.cos(rot)
        if prev is not None:
            wk = w * (0.6 + 0.6 * math.sin(math.pi * t)) * (0.8 + 0.4 * math.sin(7 * th + p1))
            ink.streak(prev[0], prev[1], px, py, wk, wk, strength * (0.6 + 0.4 * math.sin(math.pi * t)))
        prev = (px, py)


def speckle(ink, cx, cy, r, rng, strength=1.0):
    """아주 작은 먹 점. 조금 큰 것은 윤곽을 울퉁불퉁하게."""
    if r > 2.5:
        ink.blob(cx, cy, r, rng, wobble=0.22, beta=2.2, strength=strength)
    else:
        ink.disk(cx, cy, r, strength=strength)


# ----------------------------------------------------------------------------
# 1) 먹 튀김 플립북 4x4 (첫 칸에서 이미 크게 터져 있다 → 가장자리가 번지며 퍼짐 → 마르며 옅어짐)
#    임팩트는 0번 칸이 맡는다: 점에서 자라나는 칸이 없어야 출발·도착 순간에 '팡' 하고 읽힌다.
# ----------------------------------------------------------------------------
def make_splash_flipbook(seed=11):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    bank = Bank(rng, 1024)
    x, y = grid(F, F)

    lobes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.25, 0.55), rng.uniform(0.45, 0.7)) for _ in range(3)]
    n_sat = 8
    sat_ang = rng.uniform(0, 2 * math.pi, n_sat)
    sat_dist = rng.uniform(0.20, 0.37, n_sat) * F
    sat_r = rng.uniform(0.016, 0.046, n_sat) * F
    sat_delay = rng.uniform(0.0, 0.10, n_sat)
    sat_off = rng.uniform(0, 900, (n_sat, 2))
    n_flick = 10
    fl_ang = rng.uniform(0, 2 * math.pi, n_flick)
    fl_len = rng.uniform(0.10, 0.34, n_flick) * F
    fl_w = rng.uniform(0.35, 0.95, n_flick) * SS
    fl_turn = [flick_params(rng, curl=0.9) for _ in range(n_flick)]
    fl_die = rng.uniform(0.35, 0.75, n_flick)
    n_dot = 90
    dot_ang = rng.uniform(0, 2 * math.pi, n_dot)
    dot_dist = (rng.uniform(0.10, 1.0, n_dot) ** 0.8) * F * 0.43
    dot_r = (rng.pareto(2.4, n_dot) * 0.003 + 0.002).clip(0.002, 0.013) * F
    dot_tone = rng.uniform(0.45, 1.0, n_dot)
    dot_die = rng.uniform(0.35, 1.0, n_dot)
    dot_delay = rng.uniform(0.0, 0.12, n_dot)
    dry_noise = bank.s("cloud", x * 1.3 + 400, y * 1.3 + 150) + 0.35 * bank.s("fine", x * 1.2, y * 1.2)

    sheet = np.zeros((1024, 1024))
    for f in range(16):
        t = f / 15.0
        ink = Ink(F, F)
        # 농담이 시간에 따라 빠진다: 짙은 먹 → 중간 먹 → 옅은 먹물 → 거의 안 보임
        wash = 0.40 * (1.0 - 0.88 * smoothstep(0.62, 1.0, t))
        mid = wash + 0.34 * (1.0 - smoothstep(0.42, 0.9, t))
        core = mid + 0.24 * (1.0 - smoothstep(0.25, 0.7, t))
        spread = ease_out(0.46 + t * 4.2, 2.4)             # 0번 칸에서 이미 4분의 3쯤 퍼져 있다
        radius = F * (0.055 + 0.150 * spread + 0.035 * t)   # 빠르게 퍼진 뒤 천천히 번진다
        tone = dict(wash=wash, mid=mid, core=core, warp=0.18 + 0.20 * t, cloud=0.24 + 0.14 * t)
        sumi_blot(ink, c, c, radius, bank, off=(40.0, 70.0), **tone)
        for ang, dist, size in lobes:   # 한쪽으로 불거진 덩이(동그랗지 않게)
            sumi_blot(ink, c + math.cos(ang) * radius * dist, c + math.sin(ang) * radius * dist,
                      radius * size, bank, off=(ang * 90.0, 310.0), **tone)
        # 옆으로 튄 작은 먹 덩이
        for i in range(n_sat):
            tt = t + 0.05 - sat_delay[i] * 0.5
            if tt <= 0:
                continue
            d = radius * 0.5 + (sat_dist[i] - radius * 0.5) * ease_out(tt * 3.0 + 0.35, 2.2)
            sumi_blot(ink, c + math.cos(sat_ang[i]) * d, c + math.sin(sat_ang[i]) * d, sat_r[i] * (0.8 + 0.5 * t),
                      bank, off=tuple(sat_off[i]), **tone)
        # 가늘게 튕겨 나간 먹 줄
        grow = ease_out(0.5 + t * 4.0, 1.8)
        for i in range(n_flick):
            fade = 1.0 - smoothstep(fl_die[i] - 0.25, fl_die[i], t)
            if fade <= 0.02:
                continue
            start = radius * 0.55
            flick(ink, c + math.cos(fl_ang[i]) * start, c + math.sin(fl_ang[i]) * start, fl_ang[i],
                  fl_len[i], fl_w[i], fl_turn[i], strength=0.9 * fade, upto=grow)
        # 잔 먹 점
        for i in range(n_dot):
            tt = t + 0.04 - dot_delay[i] * 0.4
            if tt <= 0:
                continue
            fade = 1.0 - smoothstep(dot_die[i] - 0.3, dot_die[i], t)
            if fade <= 0.02:
                continue
            d = dot_dist[i] * ease_out(tt * 3.0 + 0.4, 2.0)
            speckle(ink, c + math.cos(dot_ang[i]) * d, c + math.sin(dot_ang[i]) * d, dot_r[i],
                    np.random.default_rng(seed * 1000 + i), strength=dot_tone[i] * fade)
        # 마르면서 군데군데 먼저 빠진다
        thr = -3.0 + 3.6 * smoothstep(0.35, 1.0, t)
        a = ink.a * smoothstep(thr - 0.55, thr + 0.55, dry_noise)
        frame = downsample(edge_fade(a, 6 * SS))
        r, col = divmod(f, 4)
        sheet[r * 256:(r + 1) * 256, col * 256:(col + 1) * 256] = frame
    return sheet


# ----------------------------------------------------------------------------
# 2) 굵은 일획 갈필 붓획 (머리 / 몸통(가로 타일) / 꼬리 + 전체 한 획) + 흰 바탕
# ----------------------------------------------------------------------------
def make_brush_strip(seed=23):
    """3조각(머리|몸통|꼬리)이 이어진 긴 띠를 만든다. 돌려주는 값: (먹 획, 흰 바탕, 조각 폭, 조각 높이)
    획의 윤곽은 굵고 곧은 한 획이고, 속은 붓털이 머금은 먹 양에 따라 짙은 줄 / 옅은 줄 / 빈 줄(飛白)로 채운다.
    몸통은 거의 다 짙게 차 있고(빈 줄은 몇 가닥만), 꼬리에서만 마른 붓처럼 갈라진다.
    굵기 변화와 결 노이즈가 조각 폭을 주기로 반복되므로 조각 경계에서 정확히 이어진다."""
    rng = np.random.default_rng(seed)
    PW, PH = 512 * SS, 256 * SS       # 조각 하나의 작업 해상도
    W = PW * 3
    two_pi = 2.0 * math.pi
    n_long = np.tile(fft_noise(PH, PW, rng, beta=2.0, ax=30.0, ay=1.0), (1, 3))
    n_fine = np.tile(fft_noise(PH, PW, rng, beta=1.4, ax=10.0, ay=1.0), (1, 3))
    n_spec = np.tile(fft_noise(PH, PW, rng, beta=0.6, ax=2.5, ay=1.0), (1, 3))
    n_edge = np.tile(fft_noise(PH, PW, rng, beta=2.0, ax=6.0, ay=1.0), (1, 3))
    bristle = noise1d(PH, rng, beta=1.3)[:, None]   # 붓털별 먹 머금은 정도(세로 방향)
    x, y = grid(PH, W)
    u = x / PW                        # 0..3 (0~1 머리, 1~2 몸통, 2~3 꼬리)
    conv = smoothstep(0.10, 0.95, u)  # 머리에서는 가닥이 한 덩어리, 몸통으로 가며 풀린다
    meander = PH * (0.010 * np.sin(two_pi * u + 0.6) + 0.005 * np.sin(2 * two_pi * u + 2.1)) * conv
    mid = PH * 0.5 + meander
    # 윤곽: 굵은 한 획(곧은 띠). 굵기가 아주 조금 숨 쉬고, 꼬리로 가며 좁아진다.
    # 꼬리가 갈라지는 것은 윤곽이 아니라 아래의 '마른 붓' 계산이 맡는다(붓털 사이가 벌어져 갈래가 된다).
    p1, p2 = rng.uniform(0, two_pi, 2)
    half = PH * 0.42 * (1.0 + (0.045 * np.sin(two_pi * u + p1) + 0.025 * np.sin(2 * two_pi * u + p2)) * conv)
    tt = np.clip(u - 2.0, 0.0, 1.0)
    half = half * (1.0 - 0.45 * tt ** 1.4)
    depth = half - np.abs(y - mid)
    # 머리(起筆): 둥글게 눌러 찍은 시작
    rise = np.clip((u - 0.07) / 0.24, 0.0, 1.0)
    env = PH * 0.44 * np.sqrt(np.clip(rise * (2.0 - rise), 0.0, 1.0))
    depth = np.minimum(depth, env - np.abs(y - mid))
    depth = depth + PH * 0.012 * n_edge                      # 가장자리가 반듯하지 않게
    inside = smoothstep(-PH * 0.008, PH * 0.010, depth)      # 가장자리는 살짝 번진 듯 부드럽게
    # 먹 머금은 정도: 머리는 흥건, 몸통은 飛白이 군데군데, 꼬리는 마른 붓
    vn = (y - mid) / (PH * 0.46)
    dry = np.interp(u, [0.0, 0.2, 0.5, 1.0, 2.0, 2.4, 3.0], [-3.2, -3.0, -2.1, -1.75, -1.75, -0.3, 1.9])
    # 붓털(가로줄)마다 먹 양이 달라, 마른 붓털이 지나간 자리는 길게 이어진 빈 줄이 된다
    grain = 1.0 * bristle + 0.65 * n_long + 0.32 * n_fine + 0.14 * n_spec
    near_edge = smoothstep(PH * 0.04, 0.0, depth)             # 가닥 가장자리일수록 1
    load = grain - dry - 1.2 * np.abs(vn) ** 5 - 0.8 * near_edge
    # 농담: 먹을 조금 머금은 붓털은 옅은 줄, 많이 머금은 붓털은 짙은 줄
    tone = 0.34 * smoothstep(-0.35, 0.05, load) + 0.34 * smoothstep(0.0, 0.6, load) + 0.32 * smoothstep(0.5, 1.5, load)
    a = inside * tone
    a = a * (0.92 + 0.08 * smoothstep(-1.0, 1.0, n_spec))     # 종이 결
    # 머리 쪽은 젖어 있어 획 밖으로 먹물이 옅게 번진다(이음매 전에 사라진다)
    wet = 1.0 - smoothstep(0.30, 0.85, u)
    a = np.maximum(a, 0.5 * blur(a, 7.0 * SS) * wet * smoothstep(-1.2, 0.6, n_edge))
    a = np.clip(a, 0, 1)
    # 붓을 처음 댄 자리: 먹이 고여 번진 덩이, 잔 점, 가는 삐침
    ink = Ink(PH, W)
    bank = Bank(rng, 1024)
    sumi_blot(ink, PW * 0.20, PH * 0.50, PH * 0.25, bank, off=(120.0, 40.0), squash=0.82)
    sumi_blot(ink, PW * 0.13, PH * 0.44, PH * 0.13, bank, off=(600.0, 220.0), warp=0.3)
    for _ in range(26):
        px = rng.uniform(0.03, 0.40) * PW
        py = PH * 0.5 + rng.choice([-1, 1]) * PH * rng.uniform(0.40, 0.47)
        speckle(ink, px, py, float(np.clip(rng.pareto(2.2) * 1.2 + 0.8, 0.8, 4.5)) * SS, rng, strength=rng.uniform(0.45, 1.0))
    for _ in range(5):
        ang = math.pi + rng.normal(0, 0.9)
        flick(ink, PW * 0.14, PH * (0.5 + rng.uniform(-0.18, 0.18)), ang, PH * rng.uniform(0.18, 0.32),
              rng.uniform(0.5, 1.1) * SS, flick_params(rng, curl=0.9), strength=0.8)
    a = screen(a, ink.a)
    yy = np.minimum(y, PH - y)
    a = a * smoothstep(1.0 * SS, 6.0 * SS, yy)
    # 흰 바탕: 먹 획 '뒤'에 흰색으로 깔아, 붓털이 지나가지 않은 빈 줄(飛白)이 흰 결로 비치게 한다.
    # 획 가장자리에서는 먹보다 먼저 사라지므로 흰 테두리는 생기지 않는다.
    load_back = grain - (dry - 1.5) - 2.0 * np.abs(vn) ** 3 - 2.6 * smoothstep(PH * 0.07, 0.0, depth)
    back = smoothstep(0.0, PH * 0.02, depth) * smoothstep(-0.25, 0.35, load_back) * smoothstep(0.10, 0.22, u)
    back = np.clip(back, 0, 1) * smoothstep(1.0 * SS, 6.0 * SS, yy)
    return a, back, PW, PH


def split_brush(a, PW, PH):
    """3조각 띠를 머리/몸통/꼬리/전체로 나눈다."""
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


def make_brush_textures():
    """돌려주는 값: (먹 획 조각, 흰 바탕 조각)"""
    a, back, PW, PH = make_brush_strip()
    return split_brush(a, PW, PH), split_brush(back, PW, PH)


# ----------------------------------------------------------------------------
# 3) 먹방울 3종 (번진 먹 덩이 + 가는 꼬리. 머리가 그림 '아래쪽', 꼬리가 '위쪽')
#    코드가 먹방울을 날아가는 방향으로 돌려 주므로 방향을 바꾸지 말 것.
# ----------------------------------------------------------------------------
def make_drops(seed=37):
    rng = np.random.default_rng(seed)
    S = 256 * SS
    c = S / 2
    bank = Bank(rng, 1024)
    out = []
    # A: 번진 먹 한 방울 + 곁방울
    ink = Ink(S, S)
    sumi_blot(ink, c, c, S * 0.25, bank, off=(10.0, 30.0), warp=0.26, cloud=0.30)
    sumi_blot(ink, c + S * 0.09, c - S * 0.07, S * 0.14, bank, off=(500.0, 90.0), warp=0.3)
    for ang, dist, r in [(0.6, 0.37, 0.034), (2.5, 0.39, 0.02), (4.3, 0.35, 0.042), (5.4, 0.40, 0.015)]:
        sumi_blot(ink, c + math.cos(ang) * S * dist, c + math.sin(ang) * S * dist, S * r, bank, off=(ang * 200.0, 700.0))
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # B: 날아가는 먹방울(머리는 아래, 위로 짧고 뭉툭한 꼬리. 바늘처럼 길게 뽑지 않는다)
    ink = Ink(S, S)
    sumi_blot(ink, c - S * 0.01, S * 0.70, S * 0.17, bank, off=(250.0, 480.0), warp=0.24, cloud=0.28)
    pts = 16
    for k in range(pts):
        s0, s1 = k / pts, (k + 1) / pts
        bend = lambda q: c - S * 0.01 + S * 0.075 * math.sin(q * 2.2) * q
        w = lambda q: S * (0.085 * (1 - q) ** 1.5 + 0.016)
        ink.streak(bend(s0), S * (0.64 - 0.20 * s0), bend(s1), S * (0.64 - 0.20 * s1), w(s0), w(s1), strength=0.95 - 0.5 * s0)
    speckle(ink, c + S * 0.085, S * 0.065, S * 0.012, rng, 0.8)
    speckle(ink, c - S * 0.17, S * 0.34, S * 0.018, rng, 0.6)
    speckle(ink, c + S * 0.19, S * 0.52, S * 0.011, rng, 0.9)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # C: 흩뿌린 먹 점 무리(짙은 점과 옅은 점이 섞인다)
    ink = Ink(S, S)
    for i in range(11):
        ang = rng.uniform(0, 2 * math.pi)
        dist = abs(rng.normal(0, 0.17)) * S
        r = float(np.clip(rng.pareto(1.8) * 0.018 + 0.014, 0.014, 0.075)) * S
        dist = min(dist, S * 0.44 - r * 1.6 - 6 * SS)
        k = rng.uniform(0.55, 1.0)
        sumi_blot(ink, c + math.cos(ang) * dist, c + math.sin(ang) * dist, r, bank, off=(i * 97.0, i * 53.0),
                  squash=rng.uniform(0.7, 1.0), angle=ang, wash=0.40 * k, mid=0.74 * k, core=0.98 * k)
    for _ in range(26):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.05, 0.43) * S
        speckle(ink, c + math.cos(ang) * dist, c + math.sin(ang) * dist, rng.uniform(0.8, 2.6) * SS, rng, rng.uniform(0.4, 1.0))
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    return out


# ----------------------------------------------------------------------------
# 4) 바닥 데칼 3종 (번진 먹 자국 / 한쪽으로 쏠린 자국 / 붓 자국)
# ----------------------------------------------------------------------------
def make_ground_radial(seed=41):
    rng = np.random.default_rng(seed)
    S = 512 * SS
    c = S / 2
    bank = Bank(rng, 1024)
    ink = Ink(S, S)
    # 가운데 먹 덩이: 여러 덩이가 겹쳐 한쪽으로 불거진 모양
    sumi_blot(ink, c, c, S * 0.19, bank, off=(20.0, 60.0), warp=0.26, cloud=0.32)
    for _ in range(4):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.07, 0.15) * S
        sumi_blot(ink, c + math.cos(ang) * d, c + math.sin(ang) * d, S * rng.uniform(0.07, 0.12), bank,
                  off=(rng.uniform(0, 900), rng.uniform(0, 900)), warp=0.3, cloud=0.32)
    # 옆으로 튄 작은 덩이
    for _ in range(9):
        ang = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.24, 0.40) * S
        k = rng.uniform(0.6, 1.0)
        sumi_blot(ink, c + math.cos(ang) * d, c + math.sin(ang) * d, S * rng.uniform(0.012, 0.035), bank,
                  off=(rng.uniform(0, 900), rng.uniform(0, 900)), squash=rng.uniform(0.6, 1.0), angle=ang,
                  wash=0.40 * k, mid=0.74 * k, core=0.98 * k)
    # 가늘게 튕겨 나간 먹 줄
    for _ in range(15):
        ang = rng.uniform(0, 2 * math.pi)
        start = S * rng.uniform(0.10, 0.17)
        flick(ink, c + math.cos(ang) * start, c + math.sin(ang) * start, ang + rng.normal(0, 0.3),
              S * rng.uniform(0.07, 0.29), rng.uniform(0.45, 1.5) * SS, flick_params(rng, curl=1.0), strength=rng.uniform(0.55, 0.95))
    # 휘갈긴 가는 고리 줄과, 마른 붓이 한쪽으로 끌린 옅은 자국
    side = rng.uniform(0, 2 * math.pi)
    scribble(ink, c + math.cos(side) * S * 0.22, c + math.sin(side) * S * 0.22, S * 0.075, rng, w=0.55 * SS, strength=0.6, turns=2.7)
    for _ in range(7):
        ang = side + 0.5 + rng.normal(0, 0.16)
        start = S * rng.uniform(0.10, 0.16)
        off = rng.normal(0, S * 0.05)
        flick(ink, c + math.cos(ang) * start - math.sin(ang) * off, c + math.sin(ang) * start + math.cos(ang) * off, ang,
              S * rng.uniform(0.16, 0.32), rng.uniform(0.5, 1.3) * SS, flick_params(rng, curl=0.5), strength=rng.uniform(0.3, 0.6))
    for _ in range(170):
        ang = rng.uniform(0, 2 * math.pi)
        dist = (rng.uniform(0.2, 1.0) ** 0.8) * S * 0.45
        r = float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.012)) * S
        speckle(ink, c + math.cos(ang) * dist, c + math.sin(ang) * dist, r, rng, rng.uniform(0.4, 1.0))
    return downsample(edge_fade(ink.a, 8 * SS))


def make_ground_directional(seed=43):
    """먹이 이미지 '위쪽'으로 쏠려 튄 자국(발로 박차고 나간 방향의 반대로 깔아 쓴다)."""
    rng = np.random.default_rng(seed)
    S = 512 * SS
    cx, cy = S / 2, S * 0.78
    bank = Bank(rng, 1024)
    ink = Ink(S, S)
    # 위로 쓸려 올라간 옅은 먹 자국(마른 붓으로 스친 듯). HAIRLINES 가 꺼져 있으면 그리지 않는다
    x, y = ink.x, ink.y
    n_long = bank.s("fine", x * 6.0, y * 0.35)
    n_cloud = bank.s("cloud", x * 0.8 + 300, y * 0.8)
    for _ in range(7):
        ang = -math.pi / 2 + rng.normal(0, 0.30)
        ln = rng.uniform(0.30, 0.62) * S
        w = rng.uniform(0.018, 0.045) * S
        ca, sa = math.cos(ang), math.sin(ang)
        smear = Ink(S, S)
        strength = rng.uniform(0.35, 0.6)
        if HAIRLINES:   # 끝이 뾰족한 줄기라 가시처럼 보인다: 삐침과 함께 끈다(방향은 위로 튄 점과 작은 덩이가 알려 준다)
            smear.streak(cx + ca * S * 0.04, cy + sa * S * 0.04, cx + ca * ln, cy + sa * ln, w, w * 0.15, strength=strength)
            ink.a = screen(ink.a, smear.a * smoothstep(-0.5, 0.7, n_long + 0.5 * n_cloud))
    # 박찬 자리의 먹 덩이
    sumi_blot(ink, cx, cy, S * 0.12, bank, off=(70.0, 20.0), squash=0.85, angle=math.pi / 2, warp=0.28, cloud=0.32)
    sumi_blot(ink, cx + S * 0.05, cy - S * 0.06, S * 0.07, bank, off=(480.0, 300.0), warp=0.3, cloud=0.3)
    sumi_blot(ink, cx - S * 0.06, cy - S * 0.03, S * 0.06, bank, off=(820.0, 610.0), warp=0.3, cloud=0.3)
    # 위로 튕겨 나간 가는 먹 줄과 점
    for _ in range(13):
        ang = -math.pi / 2 + rng.normal(0, 0.6)
        start = S * rng.uniform(0.05, 0.11)
        ln = rng.uniform(0.08, 0.46) * S * (1.0 - 0.35 * min(abs(ang + math.pi / 2), 1.5))
        flick(ink, cx + math.cos(ang) * start, cy + math.sin(ang) * start, ang, ln, rng.uniform(0.45, 1.6) * SS,
              flick_params(rng, curl=1.0), strength=rng.uniform(0.55, 0.95))
    for i in range(12):
        ang = -math.pi / 2 + rng.normal(0, 0.5)
        dist = rng.uniform(0.2, 0.62) * S
        k = rng.uniform(0.6, 1.0)
        sumi_blot(ink, cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, S * rng.uniform(0.010, 0.028), bank,
                  off=(i * 71.0, i * 133.0), squash=0.6, angle=ang, wash=0.40 * k, mid=0.74 * k, core=0.98 * k)
    for _ in range(190):
        ang = -math.pi / 2 + rng.normal(0, 0.55)
        dist = (rng.uniform(0.08, 1.0) ** 0.9) * S * 0.72
        r = float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.011)) * S
        px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        if 0 < px < S and 0 < py < S:
            speckle(ink, px, py, r, rng, rng.uniform(0.4, 1.0))
    return downsample(edge_fade(ink.a, 8 * SS))


def make_ground_brushmark(seed=47):
    """발을 쓸듯 그은 짧고 굵은 초승달 붓 자국(갈필)."""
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
    half = S * 0.135 * np.sin(np.clip(s, 0, 1) * math.pi) ** 0.55 * (1.15 - 0.5 * np.clip(s, 0, 1))
    v = (rad - R) / np.maximum(half, 1e-3)
    # 원호를 따라 긴 결: (s, v) 좌표계에서 노이즈를 샘플
    NW, NH = 1024, 256
    n_long = fft_noise(NH, NW, rng, beta=2.0, ax=22.0, ay=1.0)
    n_fine = fft_noise(NH, NW, rng, beta=1.3, ax=7.0, ay=1.0)
    n_edge = fft_noise(NH, NW, rng, beta=2.2, ax=3.0, ay=1.0)
    bristle = noise1d(NH, rng, beta=1.3)
    si = np.clip((s * 0.8 + 0.1) * NW, 0, NW - 1).astype(int)
    vi = np.clip((v * 0.5 + 0.5) * (NH - 1), 0, NH - 1).astype(int)
    inside = smoothstep(1.0, 0.88, np.abs(v) + 0.08 * n_edge[vi, si]) * (s > 0) * (s < 1)
    load = 0.9 * bristle[vi] + 0.85 * n_long[vi, si] + 0.4 * n_fine[vi, si]
    load = load - (-2.0 + 3.3 * np.clip(s, 0, 1) ** 1.25 + 1.3 * np.abs(v) ** 4)
    tone = 0.30 * smoothstep(-0.35, 0.05, load) + 0.32 * smoothstep(0.0, 0.95, load) + 0.36 * smoothstep(0.8, 2.3, load)
    a = inside * tone
    wet = 1.0 - smoothstep(0.15, 0.6, s)
    a = np.maximum(a, 0.5 * blur(a, 6.0 * SS) * wet)
    ink = Ink(S, S)
    ink.a = np.clip(a, 0, 1)
    # 시작점 쪽에 먹이 고여 번진 덩이와 튄 점
    bank = Bank(rng, 1024)
    sx, sy = ocx + R * math.sin(-span * 0.86), ocy - R * math.cos(-span * 0.86)
    sumi_blot(ink, sx, sy, S * 0.085, bank, off=(90.0, 410.0), warp=0.28, cloud=0.32)
    sumi_blot(ink, sx + S * 0.04, sy - S * 0.03, S * 0.05, bank, off=(530.0, 120.0), warp=0.3, cloud=0.3)
    for _ in range(6):
        a0 = math.pi + rng.normal(0, 1.0)
        flick(ink, sx, sy, a0, S * rng.uniform(0.08, 0.17), rng.uniform(0.45, 1.2) * SS, flick_params(rng, curl=1.0), strength=0.8)
    for _ in range(70):
        a0 = rng.uniform(0, 2 * math.pi)
        d0 = min(abs(rng.normal(0, 0.10)) * S + S * 0.07, S * 0.2)
        speckle(ink, sx + math.cos(a0) * d0, sy + math.sin(a0) * d0 * 0.8,
                float(np.clip(rng.pareto(2.2) * 0.003 + 0.0015, 0.0015, 0.012)) * S, rng, rng.uniform(0.4, 1.0))
    return downsample(edge_fade(ink.a, 8 * SS))


# ----------------------------------------------------------------------------
# 5) 먹구름 플립북 4x4 (몽글몽글한 먹 구름이 말리며 퍼지다 흩어진다)
# ----------------------------------------------------------------------------
def make_smoke_flipbook(seed=53):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    N = F * 2  # 노이즈 원본(주기적)을 넉넉히 만들어 프레임마다 다른 위치/배율로 샘플
    na = fft_noise(N, N, rng, beta=2.6)
    nb = fft_noise(N, N, rng, beta=2.6)
    nr = fft_noise(N, N, rng, beta=2.2)
    ng = fft_noise(N, N, rng, beta=0.9)
    wx = fft_noise(N, N, rng, beta=3.2)
    wy = fft_noise(N, N, rng, beta=3.2)
    lobe = noise1d(256, rng, beta=2.4)
    x, y = grid(F, F)
    dx, dy = (x - c) / F, (y - c) / F
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    lob = lobe[((th + math.pi) / (2 * math.pi) * 256).astype(int) % 256]

    def sample(n, sx, sy):
        ix = np.mod(sx, N).astype(int)
        iy = np.mod(sy, N).astype(int)
        return n[iy, ix]

    sheet = np.zeros((1024, 1024))
    for f in range(16):
        t = f / 15.0
        # 번짐이 바깥으로 퍼지며 결이 늘어난다(좌표를 중심 기준으로 축소 샘플 = 무늬 확대)
        zoom = 1.0 / (0.72 + 0.58 * ease_out(t * 1.6, 1.6))
        bx = (dx * zoom + 0.5) * F + 37.0
        by = (dy * zoom + 0.5) * F + 91.0 - t * F * 0.10  # 살짝 위로 피어오름
        warp = 46.0 * SS * (0.45 + 1.1 * t)                # 좌표를 크게 흔들어 실오라기 결을 만든다
        qx = bx + warp * sample(wx, bx, by)
        qy = by + warp * sample(wy, bx, by)
        n = (1.0 - t) * sample(na, qx, qy) + t * sample(nb, qx + 300, qy + 170)
        n = n / math.sqrt((1 - t) ** 2 + t ** 2)
        ridge = 1.0 - np.abs(sample(nr, qx * 1.6 + 90, qy * 1.6 + 40))     # 가는 먹 줄기
        radius = 0.29 + 0.17 * ease_out(t * 2.4, 2.0)
        edge = radius * (1.0 + 0.24 * lob)
        body = smoothstep(edge, edge * 0.25, r)                 # 중심 1 → 가장자리 0
        dens = body * (0.66 + 0.30 * n + 0.22 * (ridge - 0.45))
        thr = 0.17 + 0.52 * smoothstep(0.12, 1.0, t) ** 1.2    # 시간이 갈수록 옅은 곳부터 사라진다
        # 농담 세 겹: 옅은 먹물 / 중간 먹 / 짙은 먹
        a = 0.36 * smoothstep(thr, thr + 0.09, dens)
        a = a + 0.32 * smoothstep(thr + 0.10, thr + 0.28, dens)
        a = a + 0.28 * smoothstep(thr + 0.26, thr + 0.50, dens) * (1.0 - smoothstep(0.35, 0.85, t))
        a = a * (1.0 - 0.20 * smoothstep(-0.2, 1.4, sample(ng, bx * 2.0, by * 2.0)))   # 종이 결
        a = a * (1.0 - 0.45 * smoothstep(0.55, 1.0, t))
        a = a * smoothstep(0.49, 0.40, r)                       # 칸 가장자리에 닿기 전에 반드시 사라진다(네모나게 잘려 보이지 않게)
        a = blur(a, 0.7 * SS)
        if f == 15:
            a = a * 0.6
        frame = downsample(edge_fade(a, 10 * SS))
        rr, cc = divmod(f, 4)
        sheet[rr * 256:(rr + 1) * 256, cc * 256:(cc + 1) * 256] = frame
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
    brush, white = make_brush_textures()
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
    emit(white["full"], "07_brush_white_full.png")
    emit(white["head"], "07a_brush_white_head.png")
    emit(white["body"], "07b_brush_white_body.png")
    emit(white["tail"], "07c_brush_white_tail.png")
    print("  saved", os.path.basename(make_preview(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
