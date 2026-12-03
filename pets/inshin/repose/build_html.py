"""usage: build_html.py <orig.html> <new.glb> <out.html> <halo_scale>
Embeds the re-posed GLB and moves the head/chest/halo anchors to the new pose."""
import sys, base64, re
sys.path.insert(0, sys.path[0]); import posefield as pf
import numpy as np
src, glb, out, hs = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
lines = open(src, encoding='utf-8').read().split('\n')
i = next(k for k, l in enumerate(lines) if l.startswith('<script id="inshin-glb"'))
lines[i] = '<script id="inshin-glb" type="application/octet-stream">' + base64.b64encode(open(glb, 'rb').read()).decode() + '</script>'
html = '\n'.join(lines)

head0 = np.array([0.000, 1.679, -0.027]); chest0 = np.array([0.000, 1.331, -0.008]); halo0 = np.array([0.004, 1.728, -0.216])
head, chest = pf.deform(np.array([head0, chest0]), 'body')
halo = head + hs * (halo0 - head0)
top = pf.deform(np.array([[0.0, 1.80, -0.02]]), 'body')[0][1]
hsz = f"{pf.P['HEAD_S']:g}"
f = lambda v: f'new V3({v[0]:.3f}, {v[1]:.3f}, {v[2]:.3f})'
old_anchor = '''const ANCHOR = {
  head: new V3(0.000, 1.679, -0.027),
  chest: new V3(0.000, 1.331, -0.008),
  haloCenter: new V3(0.004, 1.728, -0.216),
};'''
new_anchor = f'''const ANCHOR = {{                     // 자세 수정본 기준 (가슴 활짝 · 배 살짝 내밂 · 머리 {pf.P['HEAD_S']:g}배)
  head: {f(head)},
  chest: {f(chest)},
  haloCenter: {f(halo)},
}};
const HALO_SCALE = {hs:g};              // 후광·머리 궤도 고리 크기: 작아진 머리에 맞춤 (1 = 원래 크기)'''
assert old_anchor in html; html = html.replace(old_anchor, new_anchor)
rep = [
 (' * 기준점은 모델 좌표(m, Y-up, 정면 +Z). 발끝 y≈0.02 · 머리끝 y≈1.80 으로 기존 블렌더 본체와 같은 크기. */',
  f' * 기준점은 모델 좌표(m, Y-up, 정면 +Z). 발끝 y≈0.02 · 머리끝 y≈{top:.2f}.\n'
  ' * 자세 수정: 상체를 뒤로 약 5.5° 젖혀 가슴을 열고(흉골 약 1.9cm 위·1.1cm 앞), 어깨를 약 1.5cm 뒤로(팔은 어깨를 따라감),\n'
  f' * 어깨 폭을 양쪽 {pf.P["narrow"]*100:.1f}cm씩 좁힘(삼각근 기준 약 0.48m → 0.435m, 가슴은 그대로),\n'
  f' * 배꼽 주변을 약 1.7cm 앞으로 내밀고, 머리를 목 위에서 {hsz}배로 줄임 (목은 위쪽으로 자연스럽게 가늘어짐).\n'
  ' * 오브젝트 공간 노멀맵도 같은 변형으로 회전시켜 음영이 새 자세를 따라감. */'),
 ('  haloPivot.position.copy(ANCHOR.haloCenter); root.add(haloPivot);',
  '  haloPivot.position.copy(ANCHOR.haloCenter); haloPivot.scale.setScalar(HALO_SCALE); root.add(haloPivot);'),
 ('    orbitGroup.position.copy(headPos).sub(fxFollow.position); orbitGroup.position.y += 0.06;',
  '    orbitGroup.position.copy(headPos).sub(fxFollow.position); orbitGroup.position.y += 0.06 * HALO_SCALE;'),
 ('const orbitGroup = new THREE.Group(); fxRoot.add(orbitGroup);',
  'const orbitGroup = new THREE.Group(); fxRoot.add(orbitGroup);   // 크기는 onLoad 에서 HALO_SCALE 로 맞춤'),
 ("  haloSpin = buildHalo(); haloPivot.add(haloSpin.group);",
  "  haloSpin = buildHalo(); haloPivot.add(haloSpin.group);\n  orbitGroup.scale.setScalar(HALO_SCALE);"),
]
for a, b in rep:
    assert a in html, a; html = html.replace(a, b)
old_c = '<!-- 본체: 캐릭터 시트를 Figma Weave(구 Weavy)의 Hunyuan 3D V3로 3D화한 모델 (inshin_hunyuan_web.glb'
assert old_c in html
open(out, 'w', encoding='utf-8').write(html)
print('top', round(top, 4), 'head', head.round(4), 'chest', chest.round(4), 'halo', halo.round(4))
