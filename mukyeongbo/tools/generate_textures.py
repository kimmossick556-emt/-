#!/usr/bin/env python3
"""묵영보(墨影步) 대쉬 VFX용 먹/붓 텍스처 절차적 생성기.

- 모든 텍스처는 '흰색(255,255,255) + 알파' 로 저장한다. 색은 엔진의 Color 속성으로 입힌다.
- 알파가 0인 픽셀도 RGB는 흰색으로 유지한다(필터링 시 가장자리가 어둡게 번지는 것 방지).
- 난수 시드가 고정되어 있어 다시 실행해도 같은 결과가 나온다.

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


# ----------------------------------------------------------------------------
# 1) 먹 튀김 플립북 4x4 (퍼짐 → 흩어짐)
# ----------------------------------------------------------------------------
def make_splash_flipbook(seed=11):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    R = F * 0.5 - 8 * SS                      # 프레임 안에서 쓸 수 있는 최대 반지름
    n_ray = 24
    ray_ang = (np.arange(n_ray) + rng.uniform(-0.42, 0.42, n_ray)) / n_ray * 2 * math.pi
    ray_len = rng.uniform(0.45, 0.93, n_ray) * R
    ray_w = rng.uniform(0.008, 0.022, n_ray) * F
    ray_tip = rng.uniform(0.012, 0.036, n_ray) * F
    ray_die = rng.uniform(0.45, 0.97, n_ray)
    n_dot = 110
    dot_ang = rng.uniform(0, 2 * math.pi, n_dot)
    dot_dist = (rng.uniform(0.12, 1.0, n_dot) ** 0.75) * (R - 0.02 * F)
    dot_r = (rng.pareto(2.2, n_dot) * 0.005 + 0.0035).clip(0.0035, 0.026) * F
    dot_die = rng.uniform(0.30, 1.0, n_dot)
    dot_delay = rng.uniform(0.0, 0.16, n_dot)
    hole_noise = fft_noise(F, F, rng, beta=2.2)
    edge_seed = int(rng.integers(1, 1_000_000))
    x, y = grid(F, F)
    r_px = np.hypot(x - c, y - c)

    sheet = np.zeros((1024, 1024))
    for f in range(16):
        t = f / 15.0
        ink = Ink(F, F)
        # 중심 먹 덩어리: 빠르게 퍼졌다가 가운데부터 뜯겨 나간다
        core_r = F * (0.055 + 0.125 * ease_out(t * 3.4, 2.5))
        ink.blob(c, c, core_r, np.random.default_rng(edge_seed), wobble=0.20 + 0.22 * t, beta=1.7)
        erode = (t - 0.20) / 0.55
        if erode > 0:
            thr = -2.2 + 4.8 * erode - 1.5 * (1.0 - r_px / (core_r * 1.3)).clip(0, 1) * (0.4 + erode)
            ink.a *= smoothstep(thr - 0.12, thr + 0.12, hole_noise)
        # 방사형 줄기 + 끝 방울
        grow = ease_out(t * 2.4 + 0.12, 2.2)
        for i in range(n_ray):
            if t >= ray_die[i]:
                continue
            base = core_r * 0.6
            tip = base + (ray_len[i] - base) * grow
            detach = min(max((t - 0.26) / 0.34, 0.0), 1.0)   # 줄기가 뿌리부터 끊어진다
            base = base + (tip - base) * detach
            ca, sa = math.cos(ray_ang[i]), math.sin(ray_ang[i])
            shrink = 1.0 - smoothstep(ray_die[i] - 0.22, ray_die[i], t)
            if tip - base > 2:
                ink.streak(c + ca * base, c + sa * base, c + ca * tip, c + sa * tip,
                           ray_w[i] * (1.7 - 1.3 * detach), ray_w[i] * 0.35)
            if shrink > 0.05:
                ink.blob(c + ca * tip, c + sa * tip, ray_tip[i] * (0.45 + 0.55 * shrink),
                         np.random.default_rng(edge_seed + i), wobble=0.15, squash=0.7, angle=ray_ang[i])
        # 자유 비말
        for i in range(n_dot):
            tt = t - dot_delay[i]
            if tt <= 0 or t >= dot_die[i]:
                continue
            d = dot_dist[i] * ease_out(tt * 2.4 + 0.1, 2.0)
            shrink = 1.0 - 0.6 * smoothstep(dot_die[i] - 0.25, dot_die[i], t)
            ink.disk(c + math.cos(dot_ang[i]) * d, c + math.sin(dot_ang[i]) * d, dot_r[i] * shrink)
        frame = downsample(edge_fade(ink.a, 6 * SS))
        r, col = divmod(f, 4)
        sheet[r * 256:(r + 1) * 256, col * 256:(col + 1) * 256] = frame
    return sheet


# ----------------------------------------------------------------------------
# 2) 갈필 붓획 (머리 / 몸통(가로 타일) / 꼬리 + 전체 한 획)
# ----------------------------------------------------------------------------
def make_brush_strip(seed=23):
    """3조각(머리|몸통|꼬리)이 이어진 긴 띠를 만든다.
    결 노이즈가 조각 폭을 주기로 반복되므로 조각 경계에서 결이 정확히 이어진다."""
    rng = np.random.default_rng(seed)
    PW, PH = 512 * SS, 256 * SS       # 조각 하나의 작업 해상도
    W = PW * 3
    # 가로로 긴 결(붓털 자국) 노이즈 — 가로 주기 = PW
    n_long = np.tile(fft_noise(PH, PW, rng, beta=2.0, ax=26.0, ay=1.0), (1, 3))
    n_fine = np.tile(fft_noise(PH, PW, rng, beta=1.4, ax=9.0, ay=1.0), (1, 3))
    n_spec = np.tile(fft_noise(PH, PW, rng, beta=0.6, ax=2.5, ay=1.0), (1, 3))
    bristle = noise1d(PH, rng, beta=1.3)[:, None]   # 붓털별 먹 머금은 정도(세로 방향)
    x, y = grid(PH, W)
    u = x / PW                        # 0..3 (0~1 머리, 1~2 몸통, 2~3 꼬리)
    # 중심선과 반폭: 몸통 구간은 주기 1 이라 이음매 값이 같다
    wob = 0.035 * np.sin(2 * math.pi * u) + 0.02 * np.sin(4 * math.pi * u + 1.3)
    center = PH * (0.5 + wob * 0.6)
    half = PH * 0.40 * (1.0 + 0.05 * np.sin(2 * math.pi * u + 0.7))
    # 머리(起筆): 눌러 찍어 둥글고 살짝 두툼하게 시작
    head_in = 0.055
    rise = np.clip((u - head_in) / 0.20, 0.0, 1.0)
    half = half * np.where(u < 1.0, np.sqrt(np.clip(rise * (2.0 - rise), 0, 1)) * (1.0 + 0.10 * np.exp(-((u - 0.30) / 0.14) ** 2)), 1.0)
    # 꼬리(收筆): 붓끝처럼 가늘어짐
    tail = np.clip((u - 2.0) / 0.93, 0.0, 1.0)
    half = half * np.where(u > 2.0, (1.0 - tail) ** 0.85, 1.0)
    v = (y - center) / np.maximum(half, 1e-3)        # -1..1 가 획 내부
    inside = smoothstep(1.0, 0.94, np.abs(v)) * (half > 1.5)
    # 마름 정도: 머리는 먹이 흥건, 몸통은 飛白이 보이고, 꼬리는 거의 마른 붓
    dry = np.interp(u, [0.0, 0.25, 0.8, 1.0, 2.0, 2.45, 3.0], [-2.6, -2.2, -0.75, -0.55, -0.55, 0.25, 1.9])
    edge_dry = 1.5 * np.abs(v) ** 5                   # 획 가장자리는 더 말라 있다
    field = 0.95 * bristle + 0.85 * n_long + 0.38 * n_fine + 0.16 * n_spec
    a = inside * smoothstep(-0.10, 0.10, field - dry - edge_dry)
    # 머리 가장자리를 거칠게(먹이 번진 윤곽)
    rough = smoothstep(0.0, 0.5, u) + (1 - smoothstep(0.0, 0.5, u)) * smoothstep(-0.5, 0.2, n_fine + 1.2 - 2.4 * np.clip(np.abs(v) - 0.80, 0, 1) * 5)
    a = a * rough
    a = np.clip(a, 0, 1)
    # 머리 주변 먹 튀김 몇 점
    ink = Ink(PH, W)
    for _ in range(16):
        px = rng.uniform(0.01, 0.34) * PW
        side = rng.choice([-1, 1])
        py = PH * 0.5 + side * PH * rng.uniform(0.40, 0.485)
        ink.disk(px, py, rng.uniform(1.5, 5.0) * SS * 0.6)
    a = np.maximum(a, ink.a)
    # 위아래 테두리 여백 보장
    yy = np.minimum(y, PH - y)
    a = a * smoothstep(1.0 * SS, 5.0 * SS, yy)
    return a, PW, PH


def make_brush_textures():
    a, PW, PH = make_brush_strip()
    x, _ = grid(PH, PW * 3)
    full_src = a * smoothstep(0, 4 * SS, x) * smoothstep(0, 4 * SS, PW * 3 - x)
    pieces = {}
    pieces["head"] = downsample(a[:, 0:PW] * smoothstep(0, 4 * SS, x[:, 0:PW]))
    pieces["body"] = downsample(a[:, PW:2 * PW])
    tail_x = x[:, 0:PW]
    pieces["tail"] = downsample(a[:, 2 * PW:3 * PW] * smoothstep(0, 4 * SS, PW - tail_x))
    # 전체 한 획: 3조각 띠를 1024x256 으로 축소
    full_img = Image.fromarray((np.clip(full_src, 0, 1) * 65535).astype(np.uint16).astype(np.int32), "I")
    full = np.asarray(full_img.resize((1024, 256), Image.BOX), dtype=np.float64) / 65535.0
    pieces["full"] = full
    return pieces


# ----------------------------------------------------------------------------
# 3) 먹방울 3종
# ----------------------------------------------------------------------------
def make_drops(seed=37):
    rng = np.random.default_rng(seed)
    S = 256 * SS
    c = S / 2
    out = []
    # A: 둥근 먹방울 + 곁방울
    ink = Ink(S, S)
    ink.blob(c, c, S * 0.27, rng, wobble=0.10, beta=2.8)
    for ang, dist, r in [(0.6, 0.39, 0.035), (2.5, 0.41, 0.022), (4.3, 0.37, 0.045), (5.4, 0.43, 0.016)]:
        ink.disk(c + math.cos(ang) * S * dist, c + math.sin(ang) * S * dist, S * r)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # B: 날아가는 먹방울(머리는 아래, 꼬리는 위로 휘며 가늘어짐)
    ink = Ink(S, S)
    ink.blob(c - S * 0.01, S * 0.70, S * 0.165, rng, wobble=0.10, beta=2.6)
    pts = 14
    for k in range(pts):
        s0, s1 = k / pts, (k + 1) / pts
        bend = lambda q: c - S * 0.01 + S * 0.075 * math.sin(q * 2.2) * q
        w = lambda q: S * (0.125 * (1 - q) ** 1.7 + 0.006)
        ink.streak(bend(s0), S * (0.66 - 0.56 * s0), bend(s1), S * (0.66 - 0.56 * s1), w(s0), w(s1))
    ink.disk(c + S * 0.085, S * 0.055, S * 0.013)
    ink.disk(c - S * 0.17, S * 0.34, S * 0.02)
    ink.disk(c + S * 0.19, S * 0.52, S * 0.012)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    # C: 흩뿌린 비말 무리
    ink = Ink(S, S)
    for _ in range(13):
        ang = rng.uniform(0, 2 * math.pi)
        dist = abs(rng.normal(0, 0.19)) * S
        r = float(np.clip(rng.pareto(1.8) * 0.018 + 0.012, 0.012, 0.085)) * S
        dist = min(dist, S * 0.47 - r - 6 * SS)
        ink.blob(c + math.cos(ang) * dist, c + math.sin(ang) * dist, r, rng, wobble=0.12, squash=rng.uniform(0.7, 1.0), angle=ang)
    out.append(downsample(edge_fade(ink.a, 5 * SS)))
    return out


# ----------------------------------------------------------------------------
# 4) 바닥 데칼 3종 (방사형 튀김 / 한쪽으로 쏠린 튀김 / 붓 자국)
# ----------------------------------------------------------------------------
def make_ground_radial(seed=41):
    rng = np.random.default_rng(seed)
    S = 512 * SS
    c = S / 2
    ink = Ink(S, S)
    ink.blob(c, c, S * 0.17, rng, wobble=0.30, beta=2.0)
    for _ in range(26):
        ang = rng.uniform(0, 2 * math.pi)
        ln = rng.uniform(0.20, 0.44) * S
        w = rng.uniform(0.006, 0.02) * S
        ca, sa = math.cos(ang), math.sin(ang)
        ink.streak(c + ca * S * 0.10, c + sa * S * 0.10, c + ca * ln, c + sa * ln, w * 1.6, w * 0.25)
        ink.blob(c + ca * ln, c + sa * ln, w * rng.uniform(1.2, 2.4), rng, wobble=0.15, squash=0.7, angle=ang)
    for _ in range(150):
        ang = rng.uniform(0, 2 * math.pi)
        dist = (rng.uniform(0.2, 1.0) ** 0.8) * S * 0.47
        r = float(np.clip(rng.pareto(2.0) * 0.004 + 0.002, 0.002, 0.02)) * S
        ink.disk(c + math.cos(ang) * dist, c + math.sin(ang) * dist, r)
    # 가운데에 마른 붓 결을 조금 넣어 평면적인 얼룩을 피한다
    n = fft_noise(S, S, rng, beta=1.6)
    ink.a *= 0.86 + 0.14 * smoothstep(-0.6, 0.4, n)
    ink.a *= smoothstep(-2.3, -1.7, n)
    return downsample(edge_fade(ink.a, 8 * SS))


def make_ground_directional(seed=43):
    """먹이 이미지 '위쪽'으로 쏠려 튄 자국(발로 박차고 나간 방향의 반대로 깔아 쓴다)."""
    rng = np.random.default_rng(seed)
    S = 512 * SS
    cx, cy = S / 2, S * 0.80
    ink = Ink(S, S)
    ink.blob(cx, cy, S * 0.115, rng, wobble=0.30, beta=2.0, squash=0.8, angle=math.pi / 2)
    for _ in range(34):
        ang = -math.pi / 2 + rng.normal(0, 0.42)
        ln = rng.uniform(0.18, 0.74) * S * (1.0 - 0.45 * abs(ang + math.pi / 2))
        w = rng.uniform(0.005, 0.02) * S
        ca, sa = math.cos(ang), math.sin(ang)
        ink.streak(cx + ca * S * 0.06, cy + sa * S * 0.06, cx + ca * ln, cy + sa * ln, w * 1.8, w * 0.2)
        ink.blob(cx + ca * ln, cy + sa * ln, w * rng.uniform(1.3, 2.6), rng, wobble=0.15, squash=0.55, angle=ang)
    for _ in range(170):
        ang = -math.pi / 2 + rng.normal(0, 0.55)
        dist = (rng.uniform(0.08, 1.0) ** 0.9) * S * 0.78
        r = float(np.clip(rng.pareto(2.0) * 0.004 + 0.002, 0.002, 0.018)) * S
        px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        if 0 < px < S and 0 < py < S:
            ink.blob(px, py, r, rng, wobble=0.1, squash=0.6, angle=ang)
    n = fft_noise(S, S, rng, beta=1.6)
    ink.a *= smoothstep(-2.3, -1.7, n)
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
    inside = smoothstep(1.0, 0.9, np.abs(v)) * (s > 0) * (s < 1)
    # 원호를 따라 긴 결: (s, v) 좌표계에서 노이즈를 샘플
    NW, NH = 1024, 256
    n_long = fft_noise(NH, NW, rng, beta=2.0, ax=22.0, ay=1.0)
    n_fine = fft_noise(NH, NW, rng, beta=1.3, ax=7.0, ay=1.0)
    bristle = noise1d(NH, rng, beta=1.3)
    si = np.clip((s * 0.8 + 0.1) * NW, 0, NW - 1).astype(int)
    vi = np.clip((v * 0.5 + 0.5) * (NH - 1), 0, NH - 1).astype(int)
    field = 0.9 * bristle[vi] + 0.85 * n_long[vi, si] + 0.4 * n_fine[vi, si]
    dry = -2.0 + 3.3 * np.clip(s, 0, 1) ** 1.25 + 1.3 * np.abs(v) ** 4
    a = inside * smoothstep(-0.10, 0.10, field - dry)
    ink = Ink(S, S)
    ink.a = a
    # 시작점 쪽에 먹이 고인 덩어리와 튄 점
    sx, sy = ocx + R * math.sin(-span * 0.86), ocy - R * math.cos(-span * 0.86)
    ink.blob(sx, sy, S * 0.085, rng, wobble=0.25, beta=2.0)
    for _ in range(60):
        a0 = rng.uniform(0, 2 * math.pi)
        d0 = min(abs(rng.normal(0, 0.10)) * S + S * 0.07, S * 0.2)
        ink.disk(sx + math.cos(a0) * d0, sy + math.sin(a0) * d0 * 0.8,
                 float(np.clip(rng.pareto(2.0) * 0.004 + 0.002, 0.002, 0.016)) * S)
    return downsample(edge_fade(ink.a, 8 * SS))


# ----------------------------------------------------------------------------
# 5) 먹 번짐/연기 플립북 4x4
# ----------------------------------------------------------------------------
def make_smoke_flipbook(seed=53):
    rng = np.random.default_rng(seed)
    F = 256 * SS
    c = F / 2.0
    N = F * 2  # 노이즈 원본(주기적)을 넉넉히 만들어 프레임마다 다른 위치/배율로 샘플
    na = fft_noise(N, N, rng, beta=2.6)
    nb = fft_noise(N, N, rng, beta=2.6)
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
        zoom = 1.0 / (0.55 + 0.75 * ease_out(t, 1.6))
        bx = (dx * zoom + 0.5) * F + 37.0
        by = (dy * zoom + 0.5) * F + 91.0 - t * F * 0.10  # 살짝 위로 피어오름
        warp = 26.0 * SS * (0.5 + t)
        qx = bx + warp * sample(wx, bx, by)
        qy = by + warp * sample(wy, bx, by)
        n = (1.0 - t) * sample(na, qx, qy) + t * sample(nb, qx + 300, qy + 170)
        n = n / math.sqrt((1 - t) ** 2 + t ** 2)
        radius = 0.20 + 0.34 * ease_out(t * 1.3, 2.0)
        edge = radius * (1.0 + 0.22 * lob)
        body = smoothstep(edge, edge * 0.30, r)                 # 중심 1 → 가장자리 0
        dens = body * (0.74 + 0.34 * n)
        thr = 0.17 + 0.66 * smoothstep(0.15, 1.0, t) ** 1.2    # 시간이 갈수록 뜯겨 나감
        a = smoothstep(thr, thr + 0.34, dens)
        a = a * (0.94 - 0.30 * t)
        a = blur(a, 1.8 * SS)
        if f == 15:
            a = a * 0.6
        frame = downsample(edge_fade(a, 10 * SS))
        rr, cc = divmod(f, 4)
        sheet[rr * 256:(rr + 1) * 256, cc * 256:(cc + 1) * 256] = frame
    return sheet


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
    print("  saved", os.path.basename(make_preview(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
