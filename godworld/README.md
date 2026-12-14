# 갓월드

AI가 조종하는 주민들이 스스로 살아가는 2D 탑뷰 신 시뮬레이션. 플레이어는 신이다.

## 실행

```bash
cd godworld
npm install
npm start            # http://localhost:3000 (PORT 환경변수로 변경)
```

- `?seed=숫자`를 붙이면 같은 세계를 다시 만든다. 예: `http://localhost:3000/?seed=42`
- API 키(`ANTHROPIC_API_KEY`)는 서버 환경변수로만 읽는다. 키가 없으면 모의 모드(규칙 기반 가짜 두뇌)로 돈다.

## 테스트

```bash
npm test             # node --test, 모의 모드로만 실행(실제 API 호출 없음)
```

## 구조

| 경로 | 역할 |
|---|---|
| `src/config.js` | 모델 ID·가격·예산·시뮬레이션 상수(한 곳) |
| `src/sim/` | 맵 생성, A* 길찾기, 틱 진행, 주민 수치, 행동 검증기·실행기 |
| `src/brain/` | 두뇌 입력(관찰), 모의 두뇌, 호출 스케줄러(사건/계획 종료 시만, 주민당 60초 간격) |
| `src/god/` | `godCommand(type, params)` 단일 경로와 권능들 |
| `src/game.js` | 런타임: 시간 제어, 스냅샷 슬롯, 되감기 기록 |
| `src/render/`, `src/ui/`, `public/` | 캔버스 렌더링과 패널 |
| `server.js` | 정적 파일 제공, (2단계부터) AI 호출 중계 |

## 진행 단계

1. ✅ 맵 + 주민 1명 + 모의 모드 + 시간 권능
2. 중계 서버와 실제 API 호출 + 기억
3. 30명 확장 + 모델 배분 + 예산 가드
4. godCommand 이력·실행 취소 + 땅·자연·생명 권능
5. 마음·빙의·계시·규칙 권능 + 신앙
6. 자연어 명령창
