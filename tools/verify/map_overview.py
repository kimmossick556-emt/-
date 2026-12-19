"""지금 맵 상태 지도: 지형(재질 + 음영) + 오브젝트 배치 + 몬스터(반응 범위) + 구역 + 세계수 빛줄기 자리"""
import json, math, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FD = 'venv/lib/python3.13/site-packages/koreanize_matplotlib/fonts/'
F = lambda s, b=True: ImageFont.truetype(FD + ('NanumGothicBold.ttf' if b else 'NanumGothic.ttf'), s)
H = np.load('work/terrain_H.npy'); Mt = np.load('work/terrain_M.npy')        # [z, x], 4 스터드/칸
NC, HALF, CELL = 640, 1280, 4.0
X0, X1, Z0, Z1 = -980, 1040, -1010, 1040       # 그릴 범위 (스터드)
S = 1.0                                        # 픽셀/스터드
COL = {1: (58, 138, 170), 2: (108, 168, 82), 3: (86, 150, 70), 4: (222, 206, 150), 5: (236, 242, 250), 6: (128, 126, 120), 7: (70, 62, 66),
       8: (150, 60, 40), 9: (110, 90, 70), 10: (176, 150, 108), 11: (190, 220, 240), 12: (120, 170, 232), 13: (235, 235, 230), 14: (196, 150, 104), 15: (100, 104, 112)}
i0, i1 = int((X0 + HALF) / CELL), int((X1 + HALF) / CELL); j0, j1 = int((Z0 + HALF) / CELL), int((Z1 + HALF) / CELL)
import base64, glob, struct
_parts = []
for f in sorted(glob.glob('work/scripts/ServerStorage/PetRPG/TerrainBuilder/Data/D*.ModuleScript.lua')):
    _parts.append(re.search(r'return\s*"(.*?)"\s*$', open(f, encoding='utf-8').read(), re.S).group(1))
_buf = base64.b64decode(''.join(_parts)); _o = 0
for _ci in range(NC):
    _cj = 0
    while _cj < NC: _cj += _buf[_o]; _o += 4
_nb = _buf[_o]; _o += 1
H = H.copy(); Mt = Mt.copy(); cave = np.zeros(H.shape, bool)
for _ in range(_nb):
    a0, a1, b0, b1 = struct.unpack_from('<4H', _buf, _o); _o += 8
    for _ci in range(a0, a1):
        for _cj in range(b0, b1):
            nr = _buf[_o]; _o += 1 + 3 * nr
    cave[a0:a1, b0:b1] = True
print('cave boxes', _nb, 'cells', int(cave.sum()))
H[cave] = 61.0; Mt[cave] = 7
h = H[j0:j1, i0:i1]; m = Mt[j0:j1, i0:i1]
rgb = np.zeros(h.shape + (3,), np.float32)
for k, c in COL.items(): rgb[m == k] = c
water = h <= -1.0
depth = np.clip((-1.0 - h) / 22.0, 0, 1)
sea = np.stack([40 + 20 * (1 - depth), 120 + 40 * (1 - depth), 165 + 30 * (1 - depth)], -1)
rgb[water] = sea[water]
gz, gx = np.gradient(np.where(water, -1.0, h), CELL)
shade = np.clip(1.0 + 0.9 * (-gx * 0.6 - gz * 0.6), 0.55, 1.35)
rgb = np.clip(rgb * shade[..., None], 0, 255).astype(np.uint8)
W, Hh = int((X1 - X0) * S), int((Z1 - Z0) * S)
img = Image.fromarray(rgb).resize((W, Hh), Image.BICUBIC).convert('RGBA')
ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
P = lambda x, z: ((x - X0) * S, (z - Z0) * S)
def circ(x, z, r, **kw): px, pz = P(x, z); d.ellipse([px - r * S, pz - r * S, px + r * S, pz + r * S], **kw)
def dot(x, z, r, fill, outline=None): px, pz = P(x, z); d.ellipse([px - r, pz - r, px + r, pz + r], fill=fill, outline=outline)
def text(x, z, s, size=20, fill=(255, 255, 255, 255), anchor='mm', dx=0, dy=0):
    px, pz = P(x, z); d.text((px + dx, pz + dy), s, font=F(size), fill=fill, anchor=anchor, stroke_width=3, stroke_fill=(20, 24, 30, 235))
# ---- 오브젝트 배치
pl = json.load(open('src/PetRPG_HQ_v5.2/Data/placements.json'))['placements']
cnt = {}
for p in pl:
    a = p['a']; x, z = p['x'], p['z']; s = p.get('s', 1)
    kind = None
    if a.startswith('PL_Tree'): kind = 'tree'; dot(x, z, 4.5 * s, (30, 92, 44, 230), (16, 60, 30, 255))
    elif a.startswith('PL_Bush'): kind = 'bush'; dot(x, z, 2.2, (60, 120, 50, 220))
    elif a.startswith(('PL_Rock', 'PL_Cliff', 'PL_SeaStack', 'PL_Ruin', 'PL_Log')): kind = 'rock'; dot(x, z, 3.2 if 'Small' not in a else 1.6, (120, 116, 108, 235), (70, 68, 64, 255))
    elif a.startswith(('PL_Flowers', 'PL_Grass')): kind = 'flower'; dot(x, z, 1.0, (250, 240, 170, 170))
    elif a.startswith(('PL_Fence', 'PL_Signpost')): kind = 'fence'; dot(x, z, 1.4, (120, 84, 50, 230))
    elif a.startswith('LB_'):
        kind = 'lobby'
        if any(k in a for k in ('House', 'Shop', 'Inn', 'Potion', 'Blacksmith', 'Exchange', 'Hatchery', 'Gate')): dot(x, z, 6, (196, 120, 90, 255), (90, 50, 40, 255))
        elif 'Floor' not in a and 'Wall' not in a: dot(x, z, 1.8, (230, 210, 170, 255))
    elif a.startswith('IC'): kind = 'ice'; dot(x, z, 4 if 'Cliff' in a or 'BackWall' in a else 2.2, (70, 92, 140, 235) if ('Cliff' in a or 'BackWall' in a or 'Boulder' in a) else (160, 215, 255, 235))
    elif a.startswith('VO'): kind = 'vol'; dot(x, z, 4 if any(k in a for k in ('Cliff', 'Mesa', 'Spire', 'Gate', 'Arch', 'Overhang')) else 2.2, (120, 50, 40, 235) if 'Lava' not in a and 'Crystal' not in a else (255, 150, 60, 240))
    elif a.startswith('WT_Island'): kind = 'wt'; dot(x, z, 16 * s, (150, 146, 136, 200), (90, 88, 82, 255))
    cnt[kind] = cnt.get(kind, 0) + 1
# ---- 세계수: 잎 지붕 범위, 성소, 빛줄기 자리
circ(0, 0, 200, outline=(40, 110, 60, 255), width=3); circ(0, 0, 200, fill=(40, 120, 60, 60))
circ(0, 0, 97, fill=(226, 224, 214, 255), outline=(120, 118, 110, 255), width=2); circ(0, 0, 49.5, fill=(240, 238, 228, 255), outline=(120, 118, 110, 255), width=2)
circ(0, 0, 26, fill=(196, 190, 172, 255), outline=(110, 104, 88, 255), width=2)
for ang in range(0, 360, 90):
    a = math.radians(ang); px, pz = P(math.cos(a) * 110, math.sin(a) * 110); d.rectangle([px - 9, pz - 9, px + 9, pz + 9], fill=(214, 212, 204, 255), outline=(120, 118, 110, 255))
lua = open('work/new/HQ_ZoneFX.lua', encoding='utf-8').read()
blk = lua[lua.index('local HOLY_SHAFTS = {'):lua.index('local SIGIL = {')]
shafts = [(float(a), float(b), float(w)) for a, b, w in re.findall(r'\{\s*(-?[\d\.]+),\s*(-?[\d\.]+),\s*(?:nil|[\d\.]+),\s*([\d\.]+),', blk)]
for x, z, w in shafts: circ(x, z, w * 0.8, fill=(255, 240, 150, 235), outline=(255, 255, 230, 255), width=1)
circ(0, 0, 88.3, outline=(255, 226, 120, 255), width=2); circ(0, 0, 62.5, outline=(255, 226, 120, 255), width=1)
# ---- 구역
circ(0, 845, 115, outline=(255, 230, 150, 255), width=4)
circ(-437.6, -486.0, 205, outline=(150, 200, 255, 255), width=4)
circ(510.5, -510.5, 292, outline=(255, 130, 100, 255), width=4)
# ---- 몬스터
src = open(sys.argv[2] if len(sys.argv) > 2 else 'work/scripts/ServerStorage/PetRPG/MonsterStats.ModuleScript.lua', encoding='utf-8').read()
mons = [(k, float(x), float(z)) for k, x, y, z in re.findall(r'key = "(\w+)", cframe = \{([-\d\.]+), ([-\d\.]+), ([-\d\.]+)', src)]
MC = {'rabbit': ((235, 235, 235), 50, '토끼'), 'boar': ((255, 160, 70), 65, '멧돼지'), 'insect': ((90, 174, 252), 55, '지하 벌레'), 'worm': ((201, 125, 255), 70, '대지의 벌레'), 'plant': ((255, 80, 90), 90, '식충식물')}
for k, x, z in mons:
    c, ag, _ = MC[k]; circ(x, z, ag, fill=c + (46,), outline=c + (200,), width=2)
for n, (k, x, z) in enumerate(mons):
    c, ag, _ = MC[k]
    if n >= 21: dot(x, z, 11, (255, 255, 255, 255), (20, 20, 20, 255))      # 새로 추가한 자리: 흰 테
    dot(x, z, 7 if k != 'plant' else 12, c + (255,), (30, 30, 30, 255))
# ---- 순간이동 지점
cfg = open('work/scripts/ReplicatedStorage/PetRPG/WorldConfig.ModuleScript.lua', encoding='utf-8').read()
for nm, x, z in re.findall(r'name = "([^"]+)", x = (-?[\d\.]+), z = (-?[\d\.]+)', cfg):
    px, pz = P(float(x), float(z)); d.polygon([(px, pz - 11), (px + 9, pz + 7), (px - 9, pz + 7)], fill=(120, 240, 255, 255), outline=(10, 40, 60, 255))
img = Image.alpha_composite(img, ov); ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
# ---- 이름
text(0, 845, '로비 (안전구역)', 26, (255, 236, 170, 255), dy=-140)
text(0, 0, '세계수', 30, (230, 255, 200, 255), dy=-230)
text(0, 0, '성소 · 빛줄기 26곳', 17, (255, 246, 190, 255), dy=132)
text(-437.6, -486, '얼음 보스방', 28, (190, 225, 255, 255), dy=-236)
text(510.5, -510.5, '화산 보스방', 28, (255, 170, 140, 255), dy=-322)
groups = []
for k, x, z in mons:
    for g in groups:
        if g[0] == k and min(math.hypot(x - q[0], z - q[1]) for q in g[1]) < 95: g[1].append((x, z)); break
    else: groups.append((k, [(x, z)]))
for k, pts in groups:
    cx = sum(p[0] for p in pts) / len(pts); cz = min(p[1] for p in pts)
    text(cx, cz, f'{MC[k][2]} {len(pts)}', 21, MC[k][0] + (255,), dy=-MC[k][1] - 16)
# ---- 눈금·축척·범례
for v in range(-900, 1001, 300):
    px, _ = P(v, 0); d.line([px, Hh - 16, px, Hh], fill=(255, 255, 255, 200), width=2); d.text((px, Hh - 20), f'x {v}', font=F(13, False), fill=(255, 255, 255, 230), anchor='mb')
    _, pz = P(0, v); d.line([0, pz, 16, pz], fill=(255, 255, 255, 200), width=2); d.text((20, pz), f'z {v}', font=F(13, False), fill=(255, 255, 255, 230), anchor='lm')
bx, bz = W - 360, Hh - 60
d.rectangle([bx - 14, bz - 34, bx + 314, bz + 22], fill=(16, 22, 30, 200))
d.line([bx, bz, bx + 300, bz], fill=(255, 255, 255, 255), width=5)
for t in (0, 100, 200, 300): d.line([bx + t, bz - 8, bx + t, bz + 8], fill=(255, 255, 255, 255), width=3)
d.text((bx + 150, bz - 20), '300 스터드 (걸어서 약 8초)', font=F(15), fill=(255, 255, 255, 255), anchor='mm')
MONS_N = mons
LG = [('circle', (30, 92, 44), '나무 %d' % cnt.get('tree', 0)), ('circle', (120, 116, 108), '바위·절벽·유적 %d' % cnt.get('rock', 0)), ('circle', (250, 240, 170), '꽃·풀 무더기 %d' % cnt.get('flower', 0)),
      ('circle', (196, 120, 90), '로비 건물'), ('circle', (255, 240, 150), '세계수 빛줄기가 닿는 자리'), ('circle', (70, 62, 66), '화산 동굴 구간 (지도에선 바위로 표시)'), ('ring', (235, 235, 235), '몬스터와 반응 범위 (총 %d마리, 흰 테 = 새 자리)' % len(MONS_N)), ('tri', (120, 240, 255), '순간이동 지점')]
lx, lz = 24, 24
d.rectangle([lx - 12, lz - 12, lx + 400, lz + 30 * len(LG) + 34], fill=(16, 22, 30, 205))
d.text((lx, lz), '펫 RPG 월드 v5.2 + 세계수 패치', font=F(18), fill=(255, 255, 255, 255))
for i, (shape, c, s) in enumerate(LG):
    y = lz + 40 + 30 * i
    if shape == 'tri': d.polygon([(lx + 10, y - 9), (lx + 19, y + 7), (lx + 1, y + 7)], fill=c + (255,))
    elif shape == 'ring': d.ellipse([lx, y - 10, lx + 20, y + 10], fill=c + (70,), outline=c + (255,), width=2); d.ellipse([lx + 6, y - 4, lx + 14, y + 4], fill=c + (255,))
    else: d.ellipse([lx + 2, y - 8, lx + 18, y + 8], fill=c + (255,), outline=(20, 20, 20, 255))
    d.text((lx + 32, y), s, font=F(15, False), fill=(240, 244, 248, 255), anchor='lm')
img = Image.alpha_composite(img, ov).convert('RGB')
img.save(sys.argv[1], quality=90)
print(img.size, cnt, len(shafts), 'shafts')
