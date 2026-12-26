# 피고인 곰돌이 (Teddy on Trial)

한밤중, 이불을 쌓아 올린 탑 아래에서 곰인형이 재판을 받는다. 죄명은 '엄마 아빠를 싸우게 한 죄'. 증거물 일 호는 뒤집어 벗은 양말 한 짝.

- 뉴테이크 AI 영상 공모전, AI 스토리텔링 부문 > AI 숏드라마 (세로 9:16, 2분 30초, 네 화)
- 모든 그림은 Claude가 쓴 코드로 만들었고, 목소리와 효과음은 ElevenLabs로 만들었다. 음악도 코드로 작곡했다. 이미지나 영상 생성 모델은 쓰지 않았다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `submit/` | 영상(작은 파일), 출품 글(작품명, 설명, 연출 의도, 사용 도구), 제출 방법, 썸네일, 자막, 제작 과정 그림 |
| `docs/` | 시나리오, 연출 규칙, 작업 기록, 엔진 사용법(`api.md`) |
| `audio/voice`, `audio/sfx` | 고른 목소리와 효과음, 낱말별 시각 |
| `engine/` | 영상을 만드는 코드 전부 |

## 코드에서 볼 곳

| 파일 | 하는 일 |
|---|---|
| `felt.py`, `toys.py` | 펠트, 코듀로이, 털실, 솜, 바느질 자국 같은 천의 재료와 꿰매는 법 |
| `rabbit.py`, `dino.py`, `girl_body.py`, `parents_body.py`, `heads_*.py` | 인형의 몸과 얼굴, 관절, 옷의 움직임 |
| `court.py`, `stage.py`, `gap.py`, `living.py`, `props*.py`, `turn.py` | 이불 탑과 텐트, 문틈, 거실, 소품, 뒤집히는 양말 |
| `timeline.py` | 장면 길이와 대사가 나오는 시각 |
| `scenes_*.py` | 장면 연출 39개 (자세, 카메라, 빛) |
| `quick.py`, `quick.cpp` | 연기와 구도를 빨리 확인하는 미리보기 |
| `shoot.py`, `clean.cpp`, `develop.py` | 최종 촬영: Blender Cycles로 빛을 계산하고, 직접 만든 거름망으로 잡티를 없애고, 필름처럼 현상 |
| `score.py`, `mix.py`, `sounds.py`, `voices.py`, `eleven.py` | 음악과 소리 |
| `retouch.py` | 다 찍은 사진의 작은 흠을 어둡게 하거나 바로 옆 천으로 덮기 |
| `letters.py`, `labels.py`, `post.py`, `making.py` | 자막, 바느질 이름표, 이어 붙이기, 제작 과정 그림 |

## 다시 만들기

필요한 것: Linux, `g++`, `ffmpeg`(rubberband 포함), Python 3.13과 `bpy 5.3 numpy scipy opencv-python-headless pillow OpenEXR pyopencolorio soundfile pyworld pyloudnorm`. 글꼴은 `engine/fonts/`에 내려받아 둔다(모두 SIL OFL 1.1, 목록은 `submit/01_출품정보.md`).

```sh
cd engine
python shoot.py bear quick                # 한 장면을 빨리 보기
python shoot.py bear lo                   # 작은 그림으로 모든 자세를 찍기 (어디가 움직이는지 알아낸다)
python shoot.py bear hi                   # 1080×1920으로 촬영
python shoot.py bear regrade              # 다시 찍지 않고 밝기와 색만 바꾸기
python retouch.py                         # 다 찍은 뒤 작은 흠 덮기 (장면마다 한 번만 적용된다)
python score.py && python mix.py          # 음악과 소리
python post.py hi ../build/film.mp4       # 전체 이어 붙이기
```
