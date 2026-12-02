# 세계수 신성 연출 패치 (v5.2 기준, 수정분만)

`PetRPG_HQ_v5.2` 폴더 위에 그대로 덮어쓰면 되는 **바뀐 파일만** 들어 있다. 배치(placements.json)·지형·다른 지역은 건드리지 않았다.

## 무엇이 문제였나
옛 `WT_HolyLight` 의 빛줄기는 네온 재질의 **각진 막대 11개**(반투명 0.94 + 속심 0.9)였다.
가장자리가 칼같이 잘리고, 아래 끝이 높이 75~90 에서 끊겨 공중에 떠 있었으며, 움직임도 없었다.

## 어떻게 바꿨나
로블록스에서 가장자리가 부드럽게 그려지는 것들(Beam · 입자 · 실제 조명)로 전부 다시 만들었다.

| 구분 | 내용 |
|---|---|
| 빛줄기 | 잎 지붕 속에서 시작해 **바닥까지 닿는** Beam 다발 26줄기. 한 줄기 = 넓고 옅은 빛 덩어리 + 밝은 속심 + 옅은 빛 가닥 2~3개. 가장자리는 텍스처로 부드럽게 사라지고, 줄기마다 따로 천천히 밝아졌다 어두워진다. 방향은 세계수 구역의 해 방향(13.5시)이며 먼 한 점을 향해 살짝 모여 부챗살처럼 보인다 |
| 빛 웅덩이 | 빛줄기가 닿는 자리마다 **SpotLight**(바닥·캐릭터·풀이 실제로 밝아짐) + 바닥 빛 번짐 + (돌바닥에는) 천천히 도는 나뭇잎 사이 햇빛 얼룩 |
| 빛 먼지 | 빛줄기 안에서만 반짝이며 떠다니는 알갱이 |
| 줄기 | 줄기 실루엣 바깥으로 번지는 후광 2겹, 심장 구멍의 빛 덩어리 + 빛살 12가닥 + 조명이 **숨쉬듯 맥동**, 민트빛 결이 한 박자 늦게 따라 밝아짐 |
| 하늘 | 수관 전체의 은은한 빛 번짐 + 수관 위로 솟는 넓고 부드러운 **빛기둥**(로비·초원에서도 보이는 표식) |
| 성소 | 떠오르는 빛 방울, 윗단 둘레에서 피어오르는 빛, 잎 지붕에서 떨어지는 **빛 꽃잎**, 수반 물 반짝임과 물결 고리 |
| 바닥 문양 | 옛 고리 몇 줄 → **연꽃 고리 · 팔각별(겹친 두 정사각형) · 룬 문자 고리 2개**로 된 만다라. 룬 고리 두 개가 서로 반대로 천천히 돌고, 나무에서 바깥으로 빛 물결이 번져 나간다 |
| 조명(셰이더) | 세계수 구역 프리셋 조정: 밝기는 유지하되 노출을 0.6 → 0.5 로 낮춰 하얗게 뜨지 않게 하고(빛줄기가 묻히지 않게), 금빛 대기·햇무리·대비·채도를 올림. 빛 번짐은 더 넓고 부드럽게(크기 28 → 44, 문턱 1.6 → 1.3). 햇살(SunRays)도 강화. **다른 지역 값은 그대로** |

빛줄기가 닿는 자리는 가지·공중섬에 가리지 않고 바닥이 평평한 곳만 골랐고, 문양의 매듭·별 꼭짓점·수반 위·앞 계단 꼭대기(심장 구멍 앞)·도착 지점 양옆에 맞췄다.

## 들어 있는 파일
| 파일 | 상태 | 내용 |
|---|---|---|
| `Roblox_Import/WorldTree/WT_HolyLight.glb` | **교체** | 바닥 문양 네온 메시 6조각(`SigilUpper` `RunesUpper` `SigilInner` `SigilStar` `RunesLower` `SigilOuter`, 각 LOD0/1/2) + 이펙트 텍스처 운반용 사각형 9개(`FXTex_*_LOD0`). 옛 부품 `Rays` `RaysCore` `Circle` 은 없어짐 |
| `PetRPG_World_v5.2.rbxlx` | **수정** | 스크립트 4개의 Source 만 바뀜 (아래). 나머지는 v5.2 와 글자 하나 다르지 않음 |
| `Data/manifests.json` | **수정** | `WT_HolyLight` 항목만 바뀜 |
| `Textures_Roblox_1K/WorldTree/WT_HolyLight/*.png` | 새 파일 | 이펙트 텍스처 9장 원본 (GLB 안에도 들어 있음. 직접 올려 쓸 때의 예비) |
| `Source/WorldTreeHoly/lua/*.lua` | 새 파일 | 바뀐 스크립트 4개의 전문 + v5.2 대비 `.diff` 3개 + `WT_HolyLight.manifest.json`(항목 하나) |
| `Source/WorldTreeHoly/gen_holylight.py`, `gen_fx_textures.py` | 새 파일 | GLB·텍스처 생성기 (numpy + Pillow 만 필요. `python gen_holylight.py <출력 폴더>`) |
| `Source/WorldTreeHoly/apply_to_place.py` | 새 파일 | 아무 v5.2 계열 플레이스 파일에 스크립트 4개만 덮어쓰는 도구 |
| `Previews/Regions/v52h_*.jpg` | 새 파일 | 미리보기 렌더 6장: 이전·이후 비교, 도착 지점, 성소 앞, 문양, 멀리서, 아랫단 눈높이 (아래 '검증' 참고: 블렌더로 흉내 낸 그림이라 실제 화면과 다를 수 있음) |

바뀐 스크립트 4개:
- `ServerStorage.PetRPG.HQ.Manifest` — `WT_HolyLight` 항목과 부품 이름 색인
- `ServerStorage.PetRPG.Tools.SetupHQMap` — ① `FXTex_*` 부품의 텍스처 주소를 `ReplicatedStorage.PetRPG_HQ_FX` 폴더 속성에 기록 ② `FXTex_*` 는 맵에 배치하지 않음 ③ 목록에서 빠진 옛 템플릿(옛 빛줄기) 자동 정리
- `StarterPlayerScripts.HQ_ZoneFX` — "세계수 신성 연출" 구역 추가 (위 표의 빛줄기~바닥 문양 움직임 전부), 햇살 강화
- `StarterPlayerScripts.ZoneLighting` — `holy` 프리셋 조정, 프리셋에 빛 번짐 크기(`bsz`)·문턱(`bth`) 추가

## 적용 방법
### 가) 스튜디오에 이미 v5.2 맵을 설치해 둔 경우
1. `Roblox_Import/WorldTree/WT_HolyLight.glb` 를 **3D 가져오기**로 넣는다. **텍스처 가져오기(Import Textures)를 꼭 켠다.** 메시 이름은 바꾸지 않는다.
2. 스크립트 4개의 내용을 `Source/WorldTreeHoly/lua/` 의 같은 이름 파일로 통째로 바꾼다.
   (또는 `python Source/WorldTreeHoly/apply_to_place.py 내맵.rbxlx 결과.rbxlx` 로 한 번에)
3. 명령줄에서 `require(game.ServerStorage.PetRPG.Tools.SetupHQMap)()` 를 다시 실행한다. 출력에 `이펙트 텍스처 9개`, `옛 템플릿 정리 9` 가 보이면 정상이다.
4. 저장한다. 보스·몬스터는 다시 설치할 필요 없다(배치가 다시 놓이므로 평소처럼 보스 설치 순서만 지키면 된다).

### 나) 처음부터 설치하는 경우
이 폴더를 v5.2 폴더에 덮어쓴 뒤 README_v5.2.md 의 순서 그대로 하면 된다.

### 다) 원본 파이프라인(Source) 을 가진 다른 세션에서 합칠 때
- `WT_HolyLight` 를 만들던 Blender 스크립트 대신 `gen_holylight.py` 의 출력(GLB + `WT_HolyLight.manifest.json`)을 쓴다.
- `manifests.json` 의 `WT_HolyLight` 항목을 `WT_HolyLight.manifest.json` 으로 바꾼다. 스키마는 그대로다
  (`FXTex_*` 부품은 `kind: "textured"`, `alpha: true`, LOD 한 단계. **이름이 `FXTex_` 로 시작하면 운반용**이라는 약속만 SetupHQMap 이 안다. 생성기 쪽에 새 필드는 없다).
- Lua 4개는 `lua/*.lua` 로 바꾸거나, 그쪽 소스가 v5.2 에서 더 바뀌었다면 `lua/*.diff` 를 보고 합친다. Manifest 는 평소처럼 manifests.json 에서 다시 만들면 된다.
- `placements.json` 은 바꿀 것이 없다 (`WT_HolyLight` 가 원점에 한 번 놓이는 것 그대로).
- README 의 세계수 항목(오브젝트 표의 `WT_HolyLight` 줄, 지역별 셰이더 표의 세계수 줄)만 위 표 내용으로 고치면 된다.

## 조절하는 곳
`HQ_ZoneFX` 의 `local HOLY = { ... }`:
- `intensity` — 전체 빛 세기. 너무 밝으면 0.7, 더 강하게는 1.3
- `rotatedBeamTex` — **빛줄기가 길이 방향으로 부드럽지 않고 가로 띠처럼 보이면 `true`** (아래 '확인이 필요한 것' 참고)
- `skyPillar` `heartRays` `petals` — 하늘 빛기둥 / 심장 빛살 / 빛 꽃잎 켜고 끄기
- `runeSpin` — 룬 고리 회전 빠르기 배율 (0 = 멈춤)
- `sigilDim` — 바닥 문양 밝기. 너무 밝으면 올리고(~0.5), 더 밝게 하려면 내린다(~-0.25)

빛줄기 자리·폭·세기는 바로 아래 `HOLY_SHAFTS` 표, 조명은 `ZoneLighting` 의 `PRESETS.holy` 한 줄이다.
텍스처를 직접 올린 이미지로 바꾸고 싶으면 `ReplicatedStorage.PetRPG_HQ_FX` 폴더의 속성 값(`ShaftSoft`, `Glow` …)을 `rbxassetid://…` 로 고치면 된다.

## 성능
- 그래픽 품질 높음(자동 포함): Beam 131개, 입자 방출기 87개, SpotLight 26개. 중간: 78 / 59 / 20. 낮음·모바일: 23 / 13 / 0.
- 전부 플레이어 화면에만 있는 로컬 효과다(서버·네트워크 부담 없음). 입자는 나무에서 700 스터드 안에 있을 때만 켜진다.

## 검증한 것과 못 한 것
- 스크립트: 로블록스 API 를 흉내 낸 엄격한 가짜 환경(모르는 클래스·속성·자료형·열거형이면 바로 에러)에서
  `SetupHQMap`(591개 템플릿, 2,800곳 배치, 두 번 실행), `HQ_ZoneFX`(품질 3단계 + 모바일 + 텍스처 없는 경우, 1,200프레임), `ZoneLighting`(5개 지점) 을 에러 없이 실행했다.
  플레이스 파일은 스크립트 4개 외의 내용이 원본과 같은 것을 확인했다.
- 모양: `HQ_ZoneFX` 가 가짜 환경에서 실제로 만든 Beam·입자·조명을 그대로 뽑아 블렌더(Cycles)에서 빛을 더하는 카드로 그려 보았다(`Previews/Regions/v52h_*.jpg`).
  빛줄기 자리·폭·겹침과 문양 구도를 보는 용도이고, 로블록스 렌더러의 색·밝기·빛 번짐과 같지는 않다.
  (미리보기의 바닥 문양은 최종값보다 조금 밝게 그려져 있다. 렌더 뒤에 문양 기본 밝기를 한 단계 낮췄다.)
- **실제 로블록스 스튜디오에서는 돌려 보지 못했다.** 실제 Luau 문법 검사기도 이 환경에 설치할 수 없어 쓰지 못했다(표준 Lua 로 옮겨 실행해 확인).
- 그래서 처음 실행할 때 확인이 필요한 것:
  1. **Beam 텍스처 방향** — 이미지 가로가 빛줄기 길이 방향이라고 보고 만들었다. 공식 문서에 명시가 없어 확인하지 못했다. 반대라면 빛줄기가 가로 띠로 보이니 `HOLY.rotatedBeamTex = true` 로 바꾼다(90도 돌린 텍스처가 같이 들어 있다).
  2. **텍스처 주소** — 설치 출력에 `이펙트 텍스처 9개` 가 나오는지. 0개면 3D 가져오기 때 텍스처가 올라가지 않은 것이다. 그래도 기본 모양(겹친 Beam)으로는 동작하고, `Textures_Roblox_1K` 의 PNG 를 직접 올려 위 폴더 속성에 적어도 된다.
  3. **밝기** — 빛을 더하는 방식이라 실제 화면에서 과하거나 약할 수 있다. `HOLY.intensity` 와 `PRESETS.holy` 의 `expo` `bloom` 으로 맞춘다.
