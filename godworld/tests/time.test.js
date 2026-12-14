// godCommand 경로로 실행하는 시간 권능 테스트(모의 모드)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, stepGame, advance } from '../src/game.js';
import { godCommand } from '../src/god/commands.js';
import { CONFIG } from '../src/config.js';
import { ManualBrain } from './helpers.js';

function makeGame(extra = {}) {
  let now = 0;
  const game = createGame({ seed: 11, clock: () => now, ...extra });
  return { game, tickClock: (ms) => (now += ms) };
}

test('godCommand: 모르는 명령·잘못된 인자는 거부한다', () => {
  const { game } = makeGame();
  assert.equal(godCommand(game, 'time.fly', {}).ok, false);
  assert.match(godCommand(game, 'time.fly', {}).error, /알 수 없는 명령/);
  assert.equal(godCommand(game, 'time.speed', null).ok, false);
  assert.equal(godCommand(game, 'time.pause', { paused: 'yes' }).ok, false);
});

test('일시정지: 멈춘 동안은 틱이 흐르지 않고, 다시 켜면 흐른다', () => {
  const { game } = makeGame();
  const t0 = game.world.tick;
  assert.deepEqual(godCommand(game, 'time.pause', {}).result, { paused: true });
  assert.equal(advance(game, 1000), 0);
  assert.equal(game.world.tick, t0);
  assert.deepEqual(godCommand(game, 'time.pause', { paused: false }).result, { paused: false });
  assert.equal(advance(game, 1000), CONFIG.sim.ticksPerSecond);
  assert.equal(game.world.tick, t0 + CONFIG.sim.ticksPerSecond);
});

test('배속: 1~16 정수만 허용하고, 배속만큼 틱이 빨라진다', () => {
  const { game } = makeGame();
  for (const bad of [0, 17, 2.5, '4', undefined]) assert.equal(godCommand(game, 'time.speed', { speed: bad }).ok, false, `거부: ${bad}`);
  assert.equal(godCommand(game, 'time.speed', { speed: 16 }).ok, true);
  assert.equal(godCommand(game, 'time.speed', { speed: 4 }).ok, true);
  const t0 = game.world.tick;
  for (let i = 0; i < 10; i++) advance(game, 100); // 실제 1초
  assert.equal(game.world.tick - t0, 4 * CONFIG.sim.ticksPerSecond);
});

test('스냅샷: 저장 후 진행하다 불러오면 저장 시점에서 다시 시작한다', () => {
  const saved = [];
  const storage = { load: () => null, save: (slots) => saved.push(slots.map((s) => s && s.tick)) };
  const { game, tickClock } = makeGame({ storage });
  stepGame(game, 30);
  assert.equal(godCommand(game, 'time.save', { slot: 2 }).ok, true);
  assert.deepEqual(saved.at(-1), [null, null, game.world.tick, null, null], '저장소에 기록');
  const snapTick = game.world.tick;
  const snapVillager = structuredClone(game.world.villagers[0]);

  tickClock(120_000);
  stepGame(game, 300);
  assert.notEqual(game.world.tick, snapTick);
  const epoch = game.epoch;

  const r = godCommand(game, 'time.load', { slot: 2 });
  assert.equal(r.ok, true);
  assert.equal(game.world.tick, snapTick);
  assert.deepEqual(game.world.villagers[0], snapVillager);
  assert.equal(game.epoch, epoch + 1);
  assert.match(game.world.log.at(-1).text, /슬롯 3의 시점으로/);

  // 저장본은 불러온 뒤 세계가 바뀌어도 오염되지 않는다
  stepGame(game, 50);
  assert.equal(game.slots[2].data.tick, snapTick);
});

test('스냅샷: 슬롯 범위 밖·빈 슬롯은 거부하고, 저장소의 슬롯을 복원한다', () => {
  const { game } = makeGame();
  assert.equal(godCommand(game, 'time.save', { slot: 5 }).ok, false);
  assert.equal(godCommand(game, 'time.save', { slot: -1 }).ok, false);
  assert.match(godCommand(game, 'time.load', { slot: 0 }).error, /비어 있다/);

  godCommand(game, 'time.save', { slot: 0 });
  const persisted = structuredClone(game.slots);
  const { game: game2 } = makeGame({ storage: { load: () => persisted, save() {} } });
  assert.equal(game2.slots[0].tick, game.slots[0].tick);
  assert.equal(godCommand(game2, 'time.load', { slot: 0 }).ok, true);
});

test('되감기: 자동 기록으로 과거 시점에 돌아가고 그 뒤 기록은 버린다', () => {
  const { game } = makeGame();
  const start = game.world.tick; // 06:00, 기록 1개
  stepGame(game, 60 * 5); // 5시간
  assert.equal(game.checkpoints.length, 6);
  const r = godCommand(game, 'time.rewind', { hours: 2 });
  assert.equal(r.ok, true);
  assert.equal(game.world.tick, start + 60 * 3);
  assert.equal(game.checkpoints.at(-1).tick, game.world.tick);
  assert.equal(game.checkpoints.length, 4);

  // 기록 사이 시점을 고르면 그 이전 가장 가까운 기록으로 간다
  stepGame(game, 30);
  assert.equal(godCommand(game, 'time.rewind', { toTick: start + 60 + 10 }).result.tick, start + 60);
});

test('되감기: 기록보다 먼 과거·미래·잘못된 값은 거부한다', () => {
  const { game } = makeGame();
  stepGame(game, 90);
  assert.match(godCommand(game, 'time.rewind', { hours: 10 }).error, /최대 1시간 전/);
  assert.match(godCommand(game, 'time.rewind', { toTick: game.world.tick + 5 }).error, /과거로만/);
  assert.equal(godCommand(game, 'time.rewind', { hours: -1 }).ok, false);
  assert.equal(godCommand(game, 'time.rewind', {}).ok, false);
});

test('되감기 기록은 최대 보관 개수를 넘지 않는다', () => {
  const { game } = makeGame();
  stepGame(game, CONFIG.sim.checkpointEvery * (CONFIG.sim.checkpointKeep + 10));
  assert.equal(game.checkpoints.length, CONFIG.sim.checkpointKeep);
});

test('불러오기 전에 보낸 AI 요청의 늦은 응답은 버린다', async () => {
  const brain = new ManualBrain();
  const { game } = makeGame({ brain });
  godCommand(game, 'time.save', { slot: 0 });
  stepGame(game, 1); // 첫 계획 요청
  assert.equal(brain.calls.length, 1);
  godCommand(game, 'time.load', { slot: 0 });
  brain.reply(0, { thought: '늦은 생각', action: 'pray', target: '', say: '' });
  await game.scheduler.flush();
  assert.equal(game.scheduler.stats.stale, 1);
  assert.equal(game.world.villagers[0].thoughts.length, 0);
});

test('같은 시드·같은 입력이면 세계가 똑같이 흘러간다(되감기 재현성)', async () => {
  const run = async () => {
    const { game, tickClock } = makeGame();
    for (let i = 0; i < 40; i++) {
      stepGame(game, 30);
      tickClock(30_000);
      await game.scheduler.flush();
    }
    return JSON.stringify(game.world);
  };
  assert.equal(await run(), await run());
});
