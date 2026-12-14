// 행동 검증기(파싱 → 가능 여부 → 계획)와 실행 테스트
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseDecision, planAction, applyDecision, executePlan, BUILD_COST } from '../src/sim/actions.js';
import { setTile, TILE, tileAt } from '../src/sim/map.js';
import { worldFromAscii, addVillager, resAt } from './helpers.js';

const MAP = [
  '..........',
  '.H....F...', // 집(1,1), 밭(6,1)
  '..........',
  '..~~~.....', // 물
  '..~~~..TT.', // 숲(7,4),(8,4)
  '..........',
  '......^^^.',
  '......^.^.', // 산으로 둘러싸인 (7,7)
  '......^^^.',
];

const decide = (action, target = '', extra = {}) => ({ thought: '테스트', action, target, say: '', ...extra });

test('parseDecision: 올바른 JSON은 통과하고 필드를 정리한다', () => {
  const r = parseDecision('{"thought":"배고파","action":"EAT","target":"","say":"밥!"}');
  assert.equal(r.ok, true);
  assert.deepEqual(r.decision, { thought: '배고파', action: 'eat', target: '', say: '밥!' });

  const fenced = parseDecision('```json\n{"thought":"","action":"move","target":"3,4"}\n```');
  assert.equal(fenced.ok, true);
  assert.equal(fenced.decision.target, '3,4');

  const num = parseDecision({ action: 'move', target: 5 });
  assert.equal(num.decision.target, '5');

  const long = parseDecision({ action: 'pray', say: 'ㅋ'.repeat(500) });
  assert.equal(long.decision.say.length, 140);
});

test('parseDecision: JSON이 아니거나 형식이 틀리면 거부한다', () => {
  assert.equal(parseDecision('좋아, 밥을 먹을게. {"action":"eat"}').ok, false);
  assert.equal(parseDecision('{"action": eat}').ok, false);
  assert.equal(parseDecision('[{"action":"eat"}]').ok, false);
  assert.match(parseDecision('{"action":"fly"}').error, /알 수 없는 행동/);
  assert.equal(parseDecision({ action: 'eat', thought: { a: 1 } }).ok, false);
  assert.equal(parseDecision(null).ok, false);
});

test('move: 좌표로 이동은 A* 경로를 만들고 물을 피한다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 3, y: 2 });
  const r = planAction(w, v, decide('move', '3,5'));
  assert.equal(r.ok, true);
  assert.deepEqual(r.plan.path.at(-1), [3, 5]);
  for (const [x, y] of r.plan.path) assert.notEqual(tileAt(w, x, y), TILE.WATER);
  // 바로 아래로 3칸이지만 물을 돌아가야 하므로 더 길다
  assert.ok(r.plan.path.length > 3);
});

test('move: 물·산·세상 밖·갇힌 곳·모르는 곳은 거부한다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 1, y: 2 });
  assert.match(planAction(w, v, decide('move', '3,3')).reason, /물 위로는 갈 수 없다/);
  assert.match(planAction(w, v, decide('move', '6,6')).reason, /산 위로는/);
  assert.match(planAction(w, v, decide('move', '70,2')).reason, /세상 밖/);
  assert.match(planAction(w, v, decide('move', '7,7')).reason, /가는 길이 없다/);
  assert.match(planAction(w, v, decide('move', '용궁')).reason, /모른다/);
  assert.match(planAction(w, v, decide('move', '')).reason, /정하지 않았다/);
});

test('move: 장소 이름(밭·숲·물가·집)을 가장 가까운 칸으로 해석한다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 9, y: 0 });
  const farm = planAction(w, v, decide('move', '밭'));
  assert.deepEqual(farm.plan.goal, { x: 6, y: 1 });
  const forest = planAction(w, v, decide('move', 'forest'));
  assert.equal(tileAt(w, forest.plan.goal.x, forest.plan.goal.y), TILE.FOREST);
  const home = planAction(w, v, decide('move', '집'));
  assert.deepEqual(home.plan.goal, { x: 1, y: 1 });
});

test('eat: 창고가 비면 거부, 있으면 집으로 가서 먹는다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 4, y: 1 });
  w.stock.food = 0;
  assert.match(planAction(w, v, decide('eat')).reason, /식량이 없다/);
  w.stock.food = 3;
  v.needs.hunger = 80;
  const r = applyDecision(w, v, decide('eat'));
  assert.equal(r.ok, true);
  for (let i = 0; i < 40 && v.plan; i++) executePlan(w, v);
  assert.equal(v.plan, null);
  assert.deepEqual({ x: v.x, y: v.y }, { x: 1, y: 1 });
  assert.equal(w.stock.food, 2);
  assert.ok(v.needs.hunger <= 35);
  assert.equal(v.lastResult.ok, true);
});

test('work: 직업에 맞는 일터만 허용하고 수확하면 창고가 늘어난다', () => {
  const w = worldFromAscii(MAP);
  const farmer = addVillager(w, { name: '도윤', job: 'farmer', x: 5, y: 1 });
  const cutter = addVillager(w, { name: '서하', job: 'woodcutter', x: 5, y: 1 });

  assert.match(planAction(w, cutter, decide('work', '6,1')).reason, /내 일을 할 수 있는 곳이 아니다/);
  const before = w.stock.food;
  const crop = resAt(w, 6, 1);
  assert.equal(applyDecision(w, farmer, decide('work')).ok, true);
  assert.deepEqual(farmer.plan.site, { x: 6, y: 1 });
  for (let i = 0; i < 80 && farmer.plan; i++) executePlan(w, farmer);
  assert.equal(farmer.plan, null);
  assert.ok(w.stock.food > before, '식량이 늘어야 한다');
  assert.ok(resAt(w, 6, 1) < crop, '밭의 곡식이 줄어야 한다');

  // 밭을 없애면 농부는 일할 곳이 없다
  setTile(w, 6, 1, TILE.GRASS);
  assert.match(planAction(w, farmer, decide('work')).reason, /일할 수 있는 곳이 없다/);
});

test('talk: 없는 주민·자기 자신·죽은 주민은 거부, 살아 있는 주민과는 대화한다', () => {
  const w = worldFromAscii(MAP);
  const a = addVillager(w, { name: '아린', x: 0, y: 0 });
  const b = addVillager(w, { name: '도윤', x: 5, y: 0 });
  assert.match(planAction(w, a, decide('talk', '유령')).reason, /주민은 없다/);
  assert.match(planAction(w, a, decide('talk', '아린')).reason, /자기 자신/);
  assert.match(planAction(w, a, decide('talk')).reason, /정하지 않았다/);

  assert.equal(applyDecision(w, a, decide('talk', '도윤', { say: '안녕' })).ok, true);
  for (let i = 0; i < 60 && a.plan; i++) executePlan(w, a);
  assert.equal(a.lastResult.ok, true);
  assert.equal(a.relations[b.id], 3);
  assert.equal(b.relations[a.id], 3);
  assert.match(b.inbox.at(-1).text, /아린이\(가\) 말을 걸었다: "안녕"/);

  b.alive = false;
  assert.match(planAction(w, a, decide('talk', '도윤')).reason, /세상을 떠났다/);
});

test('build: 나무가 모자라면 거부, 충분하면 빈 풀밭에 집을 짓는다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { job: 'builder', x: 3, y: 1 });
  assert.match(planAction(w, v, decide('build')).reason, /나무가 부족하다/);
  w.stock.wood = BUILD_COST + 5;
  assert.match(planAction(w, v, decide('build', '1,1')).reason, /집을 지을 수 없다/);
  assert.match(planAction(w, v, decide('build', '1,2')).reason, /집을 지을 수 없다/, '집 바로 옆도 안 됨');
  assert.equal(applyDecision(w, v, decide('build')).ok, true);
  const site = v.plan.site;
  assert.equal(tileAt(w, site.x, site.y), TILE.GRASS);
  for (let i = 0; i < 200 && v.plan; i++) executePlan(w, v);
  assert.equal(tileAt(w, site.x, site.y), TILE.HOUSE);
  assert.equal(w.stock.wood, 5);
});

test('죽은 주민의 행동은 거부한다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 1, y: 2 });
  v.alive = false;
  assert.match(planAction(w, v, decide('pray')).reason, /죽은 주민/);
});

test('applyDecision: 거부되면 계획은 그대로 두고 이유를 다음 관찰(inbox)에 넣는다', () => {
  const w = worldFromAscii(MAP);
  const v = addVillager(w, { x: 1, y: 2 });
  applyDecision(w, v, decide('move', '9,0'));
  const plan = v.plan;
  w.stock.food = 0;
  const r = applyDecision(w, v, decide('eat'));
  assert.equal(r.ok, false);
  assert.equal(v.plan, plan, '기존 계획 유지');
  const last = v.inbox.at(-1);
  assert.equal(last.kind, 'rejected');
  assert.equal(last.action, 'eat');
  assert.match(last.text, /식량이 없다/);
  assert.equal(v.thoughts.at(-1).rejected, '창고에 식량이 없다');

  const bad = applyDecision(w, v, 'JSON 아님');
  assert.equal(bad.ok, false);
  assert.match(v.inbox.at(-1).text, /행동으로 이어지지 못했다/);
});

test('이동 중 길이 막히면 다시 길을 찾고, 완전히 막히면 실패를 inbox에 남긴다', () => {
  // 산으로 둘러싸인 2줄짜리 통로
  const w = worldFromAscii(['^^^^^^^', '^H....^', '^.....^', '^^^^^^^']);
  const v = addVillager(w, { x: 1, y: 1 });
  applyDecision(w, v, decide('move', '5,1'));
  setTile(w, 3, 1, TILE.WATER); // 가는 길 한가운데를 물로
  for (let i = 0; i < 40 && v.plan; i++) executePlan(w, v);
  assert.deepEqual({ x: v.x, y: v.y }, { x: 5, y: 1 }, '아랫줄로 돌아서 도착');
  assert.equal(v.lastResult.ok, true);

  applyDecision(w, v, decide('move', '1,1'));
  setTile(w, 3, 2, TILE.MOUNTAIN); // 남은 길도 막음
  for (let i = 0; i < 40 && v.plan; i++) executePlan(w, v);
  assert.equal(v.plan, null);
  assert.equal(v.lastResult.ok, false);
  assert.equal(v.inbox.at(-1).kind, 'failed');
  assert.equal(v.wantsThink, '행동 실패');
});
