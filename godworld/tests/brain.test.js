// 두뇌 호출 스케줄러와 모의 두뇌 테스트
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, stepGame } from '../src/game.js';
import { mockDecide } from '../src/brain/mockBrain.js';
import { buildBrainInput, observationText } from '../src/brain/observation.js';
import { parseDecision, ACTIONS } from '../src/sim/actions.js';
import { ManualBrain } from './helpers.js';

test('스케줄러: 주민당 최소 60초 간격을 지키고, 기다리는 동안은 규칙 행동을 한다', async () => {
  const brain = new ManualBrain();
  let now = 0;
  const game = createGame({ seed: 3, brain, clock: () => now });
  const v = game.world.villagers[0];

  stepGame(game, 1);
  assert.equal(brain.calls.length, 1, '처음 한 번 호출');
  assert.equal(v.plan.source, 'rule', '응답 기다리는 동안 규칙 행동');

  brain.reply(0, { thought: '기도하자', action: 'pray', target: '', say: '' });
  await game.scheduler.flush();
  assert.equal(v.plan.source, 'ai');
  assert.equal(v.plan.action, 'pray');

  // 실제 시간이 흐르지 않으면 계획이 끝나고 사건이 생겨도 다시 부르지 않는다
  v.wantsThink = '테스트 사건';
  stepGame(game, 500);
  assert.equal(brain.calls.length, 1);

  now += 59_999;
  stepGame(game, 1);
  assert.equal(brain.calls.length, 1, '60초 전에는 안 부른다');
  now += 1;
  stepGame(game, 1);
  assert.equal(brain.calls.length, 2, '60초가 지나고 사건이 있으니 부른다');
  assert.equal(brain.calls[1].input.observation.reason, '테스트 사건');
});

test('스케줄러: 응답을 기다리는 동안에는 같은 주민을 중복 호출하지 않는다', () => {
  const brain = new ManualBrain();
  let now = 0;
  const game = createGame({ seed: 3, brain, clock: () => now });
  stepGame(game, 1);
  now += 120_000;
  game.world.villagers[0].wantsThink = '사건';
  stepGame(game, 5);
  assert.equal(brain.calls.length, 1);
});

test('스케줄러: 거부된 AI 행동은 다음 관찰에 들어간다', async () => {
  const brain = new ManualBrain();
  let now = 0;
  const game = createGame({ seed: 3, brain, clock: () => now });
  const v = game.world.villagers[0];
  game.world.stock.food = 0;
  stepGame(game, 1);
  brain.reply(0, { thought: '먹자', action: 'eat', target: '', say: '' });
  await game.scheduler.flush();
  assert.equal(game.scheduler.stats.rejected, 1);
  now += 60_000;
  v.wantsThink = '확인';
  stepGame(game, 1);
  const obs = brain.calls[1].input.observation;
  assert.ok(obs.inbox.some((m) => m.kind === 'rejected' && /식량이 없다/.test(m.text)));
  assert.match(observationText(brain.calls[1].input), /불가능했다: 창고에 식량이 없다/);
  assert.equal(v.inbox.length, 0, '관찰로 넘긴 뒤 비운다');
});

test('모의 두뇌: 다양한 상황에서 항상 형식에 맞는 JSON 하나를 낸다', () => {
  const game = createGame({ seed: 5 });
  const v = game.world.villagers[0];
  const input = buildBrainInput(game.world, v);
  for (let i = 0; i < 300; i++) {
    input.observation.tick = i * 37;
    input.observation.isNight = i % 3 === 0;
    input.observation.stock.food = i % 4;
    input.villager.needs = { hunger: (i * 7) % 101, fatigue: (i * 13) % 101, health: 100 };
    input.observation.nearby = i % 2 ? [{ name: '도윤', dist: 2, doing: 'work', affinity: 0 }] : [];
    const parsed = parseDecision(JSON.stringify(mockDecide(input)));
    assert.equal(parsed.ok, true);
    assert.ok(ACTIONS.includes(parsed.decision.action));
  }
});

test('모의 두뇌: 배고프고 식량이 있으면 먹고, 밤이 깊으면 잔다', () => {
  const game = createGame({ seed: 5 });
  const input = buildBrainInput(game.world, game.world.villagers[0]);
  input.villager.needs = { hunger: 80, fatigue: 10, health: 100 };
  input.observation.stock.food = 5;
  assert.equal(mockDecide(input).action, 'eat');
  input.villager.needs = { hunger: 10, fatigue: 40, health: 100 };
  input.observation.isNight = true;
  assert.equal(mockDecide(input).action, 'sleep');
});

test('모의 모드: 주민 1명이 여러 시드에서 4일 동안 살아남는다', async () => {
  for (const seed of [1, 2, 3, 4, 5]) {
    let now = 0;
    const game = createGame({ seed, clock: () => now });
    for (let h = 0; h < 24 * 4; h++) {
      stepGame(game, 60);
      now += 6_000;
      await game.scheduler.flush();
    }
    const v = game.world.villagers[0];
    assert.equal(v.alive, true, `시드 ${seed}: ${v.name} 생존`);
    assert.ok(v.needs.hunger < 100 && v.needs.fatigue < 100, `시드 ${seed}: 수치 정상`);
    assert.ok(game.scheduler.stats.calls > 1, '모의 두뇌가 여러 번 호출됨');
    assert.equal(game.scheduler.stats.errors, 0);
  }
});
