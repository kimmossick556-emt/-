# 인신 자세 수정 (repose)

`../inshin.html` 에 내장된 모델(GLB)에 적용한 자세 수정 파이프라인.

| 항목 | 값 (`posefield.py` 의 `P`) |
|---|---|
| 머리 크기 | `HEAD_S = 0.90` (목 위 접합부 기준, 목은 위쪽으로 자연스럽게 가늘어짐) |
| 가슴 펴기 | 상체 뒤로 `lean_deg = 5.5°`, 흉골 위·앞으로 `chest_lift`, 가슴 폭 `chest_widen` |
| 어깨 | 뒤·아래로 `shoulder`, 폭은 양쪽 `narrow = 1.8cm`씩 안으로 (팔과 손은 어깨 관절을 그대로 따라감) |
| 배 내밀기 | 허리 앞으로 `belly_shift = 1.2cm` + 아랫배 둥글게 `bulge = 0.6cm` |
| 고개 | 목에서 `neck_deg = 3.5°` 되돌려 턱이 살짝 드는 정도(약 2°)만 남김 |

노멀맵(오브젝트 공간)도 같은 변형의 야코비안으로 회전시켜 음영이 새 자세를 따라감.
HTML 쪽에서는 `ANCHOR`(머리·가슴·후광 기준점)와 `HALO_SCALE`(후광·머리 궤도 고리 크기, 1 = 원래 크기)만 바뀜.

## 다시 만들기

```
mkdir -p /tmp/rp/node && cd /tmp/rp/node && npm init -y && \
  npm i @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 @gltf-transform/functions@4.5.1 meshoptimizer
cp <repo>/pets/inshin/repose/*.mjs .
# 1) 원본 HTML 에서 GLB 꺼내기 (84번째 줄의 base64)
sed -n '84p' 원본.html | sed -e 's/^<script[^>]*>//' -e 's/<\/script>.*$//' | base64 -d > /tmp/rp/orig.glb
# 2) 모델 좌표 배열로 풀기
node dump.mjs /tmp/rp/orig.glb /tmp/rp/dump
# 3) 자세 변형 (정점·법선) + 노멀맵 회전
python3 <repo>/pets/inshin/repose/apply.py <repo>/pets/inshin/repose /tmp/rp/dump /tmp/rp/def
python3 <repo>/pets/inshin/repose/normalmap.py <repo>/pets/inshin/repose /tmp/rp/dump /tmp/rp/normal.webp 92
# 4) 원래와 같은 압축(KHR_mesh_quantization + EXT_meshopt_compression)으로 다시 묶기
node rebuild.mjs /tmp/rp/orig.glb /tmp/rp/def /tmp/rp/new.glb /tmp/rp/normal.webp
# 5) HTML 에 넣고 기준점 갱신 (마지막 인자 = HALO_SCALE)
python3 <repo>/pets/inshin/repose/build_html.py 원본.html /tmp/rp/new.glb inshin.html 0.9
```

필요: Python 3 + numpy + Pillow(webp), Node 20+.
