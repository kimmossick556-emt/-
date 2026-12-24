# 시끄러운 당신 (Out Loud)

보이는 글자마다 소리 내어 읽던 시끄러운 남편. 그가 떠난 뒤에야, 아내는 그 까닭을 읽는다.

- 뉴테이크 AI 영상 공모전, AI 스토리텔링 부문 > AI 단편영화/드라마 (가로 16:9)
- 모든 그림은 Claude가 쓴 코드로 그렸고, 목소리와 효과음은 ElevenLabs로 만들었다. 음악도 코드로 작곡했다. 이미지나 영상 생성 모델은 쓰지 않았다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `submit/` | 영화(작은 파일), 출품 글(작품명, 설명, 연출 의도, 사용 도구), 제출 방법, 썸네일, 자막, 제작 과정 그림 |
| `docs/` | 공모전 요강 정리, 시나리오, 장면 목록 |
| `audio/voice`, `audio/fx` | 고른 목소리와 효과음, 음절별 시각 |
| `engine/` | 영화를 만드는 코드 전부 |

## 코드에서 볼 곳

| 파일 | 하는 일 |
|---|---|
| `hanji.cpp`, `stage.py` | 종이 한 장의 결, 두께, 비침, 그림자와 렌즈 흐림을 계산하는 그림 프로그램 |
| `glyph.py` | 한글을 획 단위로 나누고 흩뜨리고 다시 맞추기 |
| `cast.py`, `sets.py`, `street.py`, `kit.py` | 인형, 방과 골목, 소품 |
| `timeline.py` | 장면 길이와 대사가 나오는 시각 |
| `s1.py` ~ `s7.py`, `s5r.py`, `s6x.py` | 장면 연출 44개 |
| `score.py` | 음악 |
| `mix.py`, `sounds.py`, `voices.py`, `eleven.py` | 소리 만들기와 섞기 |
| `captions.py`, `assemble.py`, `poster.py`, `making.py` | 자막, 이어 붙이기, 썸네일, 제작 과정 그림 |

## 다시 만들기

필요한 것: Linux, `g++`, `ffmpeg`, `fluidsynth`와 `musescore-general-soundfont`(MIT), Python 3.13과 `numpy scipy shapely opencv-python-headless pillow fonttools soundfile pyloudnorm`. 글꼴은 `engine/fonts/`에 내려받아 둔다(모두 SIL OFL 1.1, 목록은 `submit/01_출품정보.md`).

```sh
cd engine
python film.py stills s1a 1.0,2.0 half out.png   # 한 장면을 그림 몇 장으로 보기
python film.py render final s1a s1b              # 장면을 1080p로 그리기
python score.py && python mix.py parts           # 음악과 소리
python assemble.py final ../build/out_loud.mp4   # 전체 이어 붙이기
```

1080p 한 장을 그리는 데 CPU 코어 하나로 장면에 따라 2초에서 50초, 평균 11초쯤 걸린다. 전체는 약 5,800장(4분 1초)이다.

## 다른 곳에 올릴 때 꼭 넣을 문장

뉴테이크 AI 영상 공모전 ― NEW TAKE ON AI (주최·주관 뉴테이크, AI-Kive) 출품작
