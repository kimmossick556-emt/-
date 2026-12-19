"""몬스터 자리 늘리기 (12명 동시 사냥 기준): 기존 21자리는 그대로 두고 빈 들판에 무리를 추가한다.

    python gen_spawns.py <지형 높이 npy> <지형 재질 npy> <placements.json> <MonsterStats.lua> <LabelData.lua> <출력 폴더>

자리 조건: 풀밭(Grass/LeafyGrass), 경사 18도 미만, 길에서 14 스터드 이상, 나무·바위에서 떨어짐,
로비·세계수 광장·보스방·순간이동 지점 밖, 같은 무리끼리는 종류별 간격 유지, 다른 종류 무리와는 반응 범위가 겹치지 않음.
"""
import json, math, re, sys, random
import numpy as np
Hp, Mp, PLp, STp, LBp, OUT = sys.argv[1:7]
H = np.load(Hp); Mt = np.load(Mp)                      # [z, x], 4 스터드/칸, 중심 -1280..1280
NC, HALF, CELL = 640, 1280, 4.0
gz, gx = np.gradient(H, CELL); SLOPE = np.degrees(np.arctan(np.hypot(gx, gz)))
def cell(x, z): return int((z + HALF) / CELL), int((x + HALF) / CELL)
def hgt(x, z):                                          # 쌍선형 보간 높이
    fx = (x + HALF) / CELL - 0.5; fz = (z + HALF) / CELL - 0.5
    i, j = int(math.floor(fx)), int(math.floor(fz)); a, b = fx - i, fz - j
    return (H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b
GRASS = (2, 3); PATH = 10
path = (Mt == PATH)
def near_path(x, z, r=14):
    j, i = cell(x, z); k = int(math.ceil(r / CELL))
    return path[j - k:j + k + 1, i - k:i + k + 1].any()
def ground_ok(x, z, r=10):
    for dx, dz in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
        j, i = cell(x + dx, z + dz)
        if Mt[j, i] not in GRASS or H[j, i] < 0.8 or SLOPE[j, i] > 18: return False
    return True
obst = []
for p in json.load(open(PLp))['placements']:
    a = p['a']; s = p.get('s', 1)
    if a.startswith('PL_Tree'): obst.append((p['x'], p['z'], 9 * s))
    elif a.startswith(('PL_Cliff', 'PL_Rock_Large', 'PL_Ruin', 'PL_SeaStack', 'PL_Log')): obst.append((p['x'], p['z'], 14 * s))
    elif a.startswith(('PL_Rock', 'PL_Fence', 'PL_Signpost', 'PL_Bush')): obst.append((p['x'], p['z'], 5))
KEEP_OUT = [(0, 845, 290), (0, 0, 250), (-437.6, -486.0, 345), (510.5, -510.5, 430),            # 로비, 세계수 광장, 얼음·화산 보스방
            (0, 915, 110), (0, 106, 110), (-203.4, -225.9, 110), (-242.2, -269.0, 110), (271.5, -271.5, 110), (309.7, -309.7, 110)]   # 순간이동 지점
src = open(STp, encoding='utf-8').read()
old = [(k, float(x), float(y), float(z), float(r), float(h)) for k, x, y, z, r, h in
       re.findall(r'key = "(\w+)", cframe = \{([-\d\.]+), ([-\d\.]+), ([-\d\.]+)[^}]*\}, radius = ([\d\.]+), height = ([\d\.]+)', src)]
assert len(old) == 21
AGGRO = {'rabbit': 50, 'boar': 65, 'insect': 55, 'worm': 70, 'plant': 90}
SPACE = {'rabbit': 30, 'boar': 42, 'insect': 36, 'worm': 56}
DIMS = {k: (r, h) for k, x, y, z, r, h in old}
YOFF = {k: float(np.mean([y - hgt(x, z) for kk, x, y, z, r, h in old if kk == k])) for k in DIMS}
# 추가할 무리: (종류, 중심 x, z, 마릿수)
CAMPS = [
    ('rabbit', -75, 565, 4), ('rabbit', 95, 400, 4), ('rabbit', -400, 440, 5), ('rabbit', 410, 455, 5),
    ('boar', 560, 330, 4), ('boar', 595, 110, 3), ('boar', 610, -45, 3),
    ('insect', -415, 70, 4), ('insect', -680, 130, 4),
    ('worm', 90, -335, 3), ('worm', 0, -600, 3),
]
rnd = random.Random(1217)
placed = [(k, x, z) for k, x, y, z, r, h in old]; new = []
for key, cx, cz, n in CAMPS:
    got = []
    for attempt in range(40000):
        if len(got) == n: break
        a = rnd.uniform(0, math.tau); rr = rnd.uniform(0, 30 + 0.7 * SPACE[key] * math.sqrt(n)) * math.sqrt(rnd.random()) + 6
        x, z = cx + math.cos(a) * rr, cz + math.sin(a) * rr
        if not ground_ok(x, z) or near_path(x, z): continue
        if any(math.hypot(x - ox, z - oz) < orad + 6 for ox, oz, orad in obst): continue
        if any(math.hypot(x - kx, z - kz) < kr for kx, kz, kr in KEEP_OUT): continue
        ok = True
        for k2, x2, z2 in placed + [(key, g[0], g[1]) for g in got]:
            dd = math.hypot(x - x2, z - z2)
            if k2 == key and dd < SPACE[key]: ok = False; break
            if k2 != key and dd < AGGRO[key] + AGGRO[k2] + 15: ok = False; break
        if ok: got.append((x, z))
    assert len(got) == n, (key, cx, cz, len(got))
    for x, z in got:
        placed.append((key, x, z)); yaw = rnd.uniform(0, math.tau)
        new.append({'key': key, 'x': round(x, 3), 'y': round(hgt(x, z) + YOFF[key], 3), 'z': round(z, 3), 'cos': round(math.cos(yaw), 4), 'sin': round(math.sin(yaw), 4), 'camp': [cx, cz]})
def num(v):
    v = round(float(v), 4); return str(int(v)) if v == int(v) else repr(v)
# ---- MonsterStats.lua
ent = ''.join(', {key = "%s", cframe = {%s, %s, %s, %s, 0, %s, 0, 1, 0, %s, 0, %s}, radius = %s, height = %s}' % (
    s['key'], num(s['x']), num(s['y']), num(s['z']), num(s['cos']), num(s['sin']), num(-s['sin']), num(s['cos']), num(DIMS[s['key']][0]), num(DIMS[s['key']][1])) for s in new)
tail = '},\n}'
i = src.rindex(tail); assert src[i - 1] == '}'
out = src[:i] + ent + src[i:]
out = out.replace('-- 몬스터 능력치와 자리 (HTML 미리보기에서 옮김)\n', '-- 몬스터 능력치와 자리 (HTML 미리보기에서 옮김)\n-- 22번부터는 12명 동시 사냥 기준으로 빈 들판에 추가한 자리 (Source/MonsterSpawns/gen_spawns.py). 1~21번은 원래 자리 그대로.\n', 1)
open(OUT + '/MonsterStats.lua', 'w', encoding='utf-8').write(out)
# ---- LabelData.lua
lab = open(LBp, encoding='utf-8').read()
LAB = {'rabbit': ('[일반] 맹수 토끼', 'e1e1e1', 4.734), 'boar': ('[엘리트] 광폭 멧돼지', 'ffa046', 7.122), 'insect': ('[고급] 지하 벌레', '59aefc', 6.951), 'worm': ('[레어] 대지의 벌레', 'c97dff', 10.07)}
add = ''.join('\t{"%s", %s, %s, %s, "%s", 110, 0, 0},\n' % (LAB[s['key']][0], num(s['x']), num(s['y'] + LAB[s['key']][2]), num(s['z']), LAB[s['key']][1]) for s in new)
j = lab.rindex('}'); open(OUT + '/LabelData.lua', 'w', encoding='utf-8').write(lab[:j] + add + lab[j:])
json.dump({'added': new, 'yOffset': YOFF}, open(OUT + '/added_spawns.json', 'w'), ensure_ascii=False, indent=1)
tot = {}
for k, _, _ in placed: tot[k] = tot.get(k, 0) + 1
print('added', len(new), '-> total', len(placed), tot)
for key, cx, cz, n in CAMPS:
    pts = [(s['x'], s['z']) for s in new if s['camp'] == [cx, cz]]
    nn = [min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in pts if b is not a) for a in pts]
    print('  %-7s x%d camp (%4d,%4d) spread %3.0f x %3.0f, nearest %2.0f..%2.0f, from lobby %4.0f, from tree %4.0f' % (key, n, cx, cz, max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts), min(nn), max(nn), math.hypot(cx, cz - 845), math.hypot(cx, cz)))
