// 갓월드 전역 설정. 브라우저와 서버가 함께 읽으므로 비밀 값(API 키)은 절대 넣지 않는다.
// API 키는 서버에서 process.env.ANTHROPIC_API_KEY 로만 읽는다.

export const CONFIG = {
  // 모델 ID와 가격(USD / 100만 토큰). 출처: Anthropic 모델 표(2026-11-03 기준 캐시).
  // 2단계에서 실제 호출 전에 공식 문서로 다시 확인한다.
  models: {
    default: 'claude-haiku-5-5', // 평상시 주민 두뇌
    important: 'claude-sonnet-5-5', // 첫 만남·갈등·죽음·신의 개입 목격
    command: 'claude-sonnet-5-5', // 자연어 명령창
  },
  pricing: {
    'claude-haiku-5-5': { input: 0.1, output: 0.5 },
    'claude-sonnet-5-5': { input: 2.0, output: 10.0 },
  },
  importantRatioMax: 0.1, // 중요 모델 호출 비율 상한
  dailyBudgetUsd: 3, // 하루 예산 한도

  brain: {
    minIntervalMs: 60_000, // 주민당 AI 호출 최소 간격(실제 시간)
    memoryTopK: 8,
    memoryMax: 50,
    thoughtLogMax: 30,
    inboxMax: 8,
  },

  sim: {
    mapSize: 64,
    ticksPerSecond: 10, // 1배속 기준 초당 틱. 1틱 = 게임 속 1분
    ticksPerDay: 1440,
    startHour: 6,
    nightStartHour: 21,
    nightEndHour: 6,
    maxStepsPerFrame: 64,
    minSpeed: 1,
    maxSpeed: 16,
    snapshotSlots: 5,
    checkpointEvery: 60, // 되감기용 자동 기록 간격(틱) = 게임 속 1시간
    checkpointKeep: 72, // 최근 72시간(3일)까지 되감기 가능
  },
};
