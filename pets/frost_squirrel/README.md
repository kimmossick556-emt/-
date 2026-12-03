# 서리다람쥐 (frost squirrel) - Tripo 모델 후처리 파이프라인

Tripo로 만든 `서리다람쥐.glb` (188만 삼각형, 단일 메쉬)를 게임용 애셋으로 바꾸는 단계별 스크립트.
모든 단계는 결정적이고, 큰 산출물은 `build/frost/` (git 제외)에 쓴다.

좌표: glTF 기준 미터, Y up. 이 모델의 동물은 `(-0.643, 0, 0.766)` 방향을 보고, 꼬리는 +X 쪽으로 뻗는다.

| 단계 | 모듈 | 하는 일 | 결과 |
|---|---|---|---|
| 1 | `tail_fluff` | 납작한 판 모양 꼬리(두께 약 0.11 m)의 양쪽 면을 돔 모양으로 벌려 볼륨을 만든다. 꼬리가 아닌 정점, UV, 인덱스, 텍스처는 바이트 단위로 그대로 둔다. | `tail.glb` (꼬리 두께 약 0.30 m) |
| 2a | `lowpoly` | 가중치 쿼드릭 엣지 콜랩스로 19,200 삼각형까지 줄인다. 가중치 = 보이는 정도 x 부위 중요도(얼굴 > 머리 > 몸/꼬리 > 떠 있는 리본). | `low_mesh.npz` |
| 2b | `bake` | xatlas UV, Blender MikkTSpace 탄젠트, 최근접점 방식으로 색/러프니스/노멀을 새 아틀라스(4096)에 옮긴다. | `bake/` |
| 2c | `static_glb` | 리깅 전 정적 로우폴리 GLB. | `out/low_static.glb` |
| 3 | `rig` | 뼈대(구조 38개 + 리본/가닥 체인 65개)와 스킨 가중치(정점당 최대 4개). | `rig.json`, `rig.npz` |
| 4 | `wind_fx`, `motion`, `assemble` | 바람 이펙트(604 삼각형: 바닥 회오리는 뼈 5개, 바람결과 눈꽃은 모프 타깃 23개), `Idle_Wind` 6초 루프, Blender 조립과 GLB/.blend 내보내기. | `frost_squirrel.glb`, `.blend` |

## 실행

```bash
pip install -r requirements.txt pymeshlab        # pymeshlab 은 libopengl0 필요 (apt-get install libopengl0)
python3 -m pets.frost_squirrel.tail_fluff  build/frost/source.glb build/frost/tail.glb --debug build/frost/debug
python3 -m pets.frost_squirrel.lowpoly     build/frost/tail.glb build/frost/low_mesh.npz --triangles 19200 \
        --debug build/frost/debug/lowpoly_debug.npz
python3 -m pets.frost_squirrel.bake        build/frost/tail.glb build/frost/low_mesh.npz build/frost/bake --size 4096
python3 -m pets.frost_squirrel.rig         build/frost/bake build/frost/low_mesh.npz \
        build/frost/debug/tail_fluff_debug.npz build/frost/debug/lowpoly_debug.npz build/frost/rig
python3 -m pets.frost_squirrel.assemble    build/frost/bake build/frost/rig build/frost/frost_squirrel.glb \
        --blend build/frost/frost_squirrel.blend
python3 -m pets.frost_squirrel.static_glb  build/frost/bake build/frost/out/low_static.glb --tex-dir build/frost/tex
```

`rig` 는 `build/frost/tail.glb` 를 현재 작업 폴더 기준으로 읽으므로 저장소 루트에서 실행한다.
4096 베이크는 약 11분 걸린다 (2048 은 약 1분).

## 단계별 메모

### 1. 꼬리 (`tail_fluff.py`)
* 꼬리/몸 경계는 메쉬 위 조화 함수(harmonic field)로 구한다. 엉덩이 위쪽(y > 0.33)에서는 꼬리와 머리가
  메쉬상 떨어져 있다는 점을 시드로 쓴다.
* 변형은 Z 방향 공간 워프다. 꼬리 옆면의 무늬(소용돌이, 털 가닥)는 통째로 평행 이동하고, 두 면 사이
  코어만 늘어난다. 늘어남은 `MAX_STRETCH`(3.6배)로 제한한다. 정면 실루엣은 변하지 않는다.
* 움직이지 않는 몸/머리와 겹치지 않도록 앞쪽 돌출량은 여유 공간으로 제한한다.
* 꼬리에 붙어 다니는 떠 있는 리본은 같은 워프를 따라간다.

### 2. 로우폴리 (`lowpoly.py`, `bake.py`)
* pymeshlab 의 `planarquadric` 은 끈다. 켜면 얇은 리본이 30% 넘게 수축한다.
* 스컬프트 대비 표면 오차: 중앙값 약 0.3 mm, 90% 약 1.2 mm (모델 높이 0.79 m).
* 베이크는 광선이 아니라 최근접점을 쓴다. 얇은 리본의 앞뒷면이 섞이지 않게 노멀 방향을 확인한다.
* 노멀맵은 glTF 셰이더가 푸는 방식 그대로(정점 탄젠트/바이탄젠트 보간 후 정규화) 역산해서 굽는다.

### 3. 리그 (`rig.py`)
* 구조 뼈: root, hips, spine, chest, neck, head, 귀(ear, ear_tip, ear_fan 좌우), 볼(cheek 좌우),
  chest_fluff, 다리 4개(각 2뼈), 꼬리 체인 5개, 꼬리 로브 5쌍.
* 부위 마스크(꼬리 / 머리 / 몸)는 표면 조화 함수라서 붙어 있는 곳에서만 섞인다. 부위 안에서는 뼈까지의
  정규화 거리로 부드럽게 나눈다.
* 떠 있는 리본 11개와 본체에서 길게 뻗은 가닥 5개는 측지 중심선을 따라 3~5개 뼈 체인을 자동으로 만든다.

### 4. 바람대기 (`motion.py`, `wind_fx.py`)
* `Idle_Wind`: 6초(180프레임, 30 fps) 완전 루프. 모든 항이 클립 길이에 대해 주기적이다.
* 돌풍 세기는 바람 아래쪽 뼈일수록 늦게 도착한다(`GUST_SPEED`). 리본은 바람 방향으로 눕고 뿌리에서 끝으로
  파동이 흐른다. 귀/볼/가슴 털은 눌리며 떨리고, 꼬리는 전체가 흔들리며 로브가 뒤따른다.
* 이펙트(`wind_fx.py`) 구상: 바람이 몸을 감지 않고 발밑에 모인다. 얼굴과 몸은 가리지 않는다.
  * 바닥 회오리: 붓결 안개 원반 2장과 눈가루 원반 1장이 서로 다른 속도로 돌고, 가장자리에 낮은 눈보라 띠 2겹이
    선다. 무늬가 원 둘레로 반복되게 그려서(3회, 2회, 5회, 4회) 루프당 반복 단위의 정수배만큼만 돌려도 이어진다.
    뼈(`fx_whirl_*`, `fx_rim_*`)에 강체로 묶여 회전한다.
  * 바람결 6가닥: 회오리에서 떨어져 나와 나선으로 올라가다 꼬리부터 풀려 사라진다. 얼굴 앞은 낮게 지난다.
  * 눈 120개: 부드러운 알갱이, 육각 눈꽃, 네 갈래 반짝임, 얼음 조각이 회오리를 따라 돌며 떠오르고 뒤집힌다.
* 바람결과 눈은 정점이 실제로 이동해야 하므로 한 생애 주기를 스냅샷 24장으로 굽고 모프 타깃 23개
  (`fx_wind_01..23`)로 넣었다. 클립은 이웃한 두 장을 교차로 섞으며 6초에 두 바퀴 돈다. 뼈 애니메이션과 같은
  glTF 애니메이션(`Idle_Wind`)에 들어간다. 셰이더, 파티클, 발광은 쓰지 않는다.
* 질감은 전부 절차적으로 그린 스프라이트다. 재질은 `KHR_materials_unlit` 알파 블렌드이고, Blender 내보내기가
  unlit 을 쓰지 못해 `wind_fx.mark_unlit` 이 내보낸 GLB 를 고쳐 쓴다(이펙트의 노멀/탄젠트도 뺀다).

## 예산

| 항목 | 값 |
|---|---|
| 삼각형 | 본체 19,200 + 이펙트 604 = 19,804 |
| 정점 | 본체 15,769 |
| 뼈 | 108 (구조 38, 체인 65, 이펙트 5) |
| 모프 타깃 | 23 (이펙트 전용) |
| 텍스처 | basecolor 4096 JPEG, normal 4096 JPEG, ORM 1024 JPEG, 이펙트 스프라이트 2장 |

## 단일 HTML 뷰어

```bash
node tools/viewer/build.mjs --glb build/frost/frost_squirrel.glb --out build/frost/frost_squirrel.html \
     --title 서리다람쥐 --front-axis=-40 --no-bloom
```

`--front-axis=-40` 은 이 모델이 +Z 에서 -X 쪽으로 40도 돌아 서 있다는 뜻이다(정면 버튼이 얼굴을 비춘다).
`--no-bloom` 은 뷰어에서 발광 옵션을 뺀다.
