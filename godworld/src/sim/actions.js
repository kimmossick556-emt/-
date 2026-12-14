// 행동 검증기와 실행기.
// AI(또는 모의 두뇌)는 JSON으로 행동만 고르고, 이 모듈이 가능 여부를 판단해 계획(plan)으로 바꾼다.
// 이동 경로는 A*로 게임 코드가 계산한다. 불가능한 행동은 거부하고 그 이유를 주민의 inbox에 넣는다.
import { CONFIG } from '../config.js';
import { clamp, logEvent, manhattan, pushInbox, timeOf } from './common.js';
import { DECO, decoAt, idx, inBounds, isPassable, isShore, placeLabel, setTile, stepCost, tileAt, TILE, TILE_NAMES, NEIGHBORS4 } from './map.js';
import { pathTo, pathToAdjacent, pathToNearest } from './pathfinding.js';
import { nextRandom } from './rng.js';

export const ACTIONS = ['move', 'talk', 'eat', 'sleep', 'work', 'build', 'pray'];
export const ACTION_NAMES = {
  move: '이동',
  talk: '대화',
  eat: '식사',
  sleep: '잠',
  work: '일',
  build: '건설',
  pray: '기도',
  wait: '휴식', // 내부 전용: 규칙 행동이 모두 막혔을 때 잠시 대기
};
export const BUILD_COST = 20;
const LIMITS = { thought: 300, say: 140, target: 60 };

// ───────────────────────── 1. 출력 파싱 ─────────────────────────

/**
 * AI 출력 → {thought, action, target, say}. JSON 객체 하나만 허용한다.
 * @returns {{ok:true, decision:object} | {ok:false, error:string}}
 */
export function parseDecision(raw) {
  let obj = raw;
  if (typeof raw === 'string') {
    const text = raw
      .trim()
      .replace(/^```(?:json)?\s*/i, '')
      .replace(/\s*```$/, '')
      .trim();
    if (!text.startsWith('{') || !text.endsWith('}')) return { ok: false, error: 'JSON 객체가 아님' };
    try {
      obj = JSON.parse(text);
    } catch {
      return { ok: false, error: 'JSON 문법 오류' };
    }
  }
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return { ok: false, error: 'JSON 객체가 아님' };

  const action = typeof obj.action === 'string' ? obj.action.trim().toLowerCase() : '';
  if (!ACTIONS.includes(action)) return { ok: false, error: `알 수 없는 행동 '${String(obj.action ?? '')}'` };

  const str = (key, max) => {
    const val = obj[key];
    if (val === undefined || val === null) return '';
    if (typeof val === 'number') return String(val);
    if (typeof val !== 'string') return null;
    return val.trim().slice(0, max);
  };
  const thought = str('thought', LIMITS.thought);
  const target = str('target', LIMITS.target);
  const say = str('say', LIMITS.say);
  if (thought === null || target === null || say === null) return { ok: false, error: '필드 형식이 문자열이 아님' };
  return { ok: true, decision: { thought, action, target, say } };
}

// ───────────────────────── 2. 목적지 해석 ─────────────────────────

const COORD_RE = /^\(?\s*(-?\d{1,3})\s*,\s*(-?\d{1,3})\s*\)?$/;
const PLACE_WORDS = {
  home: ['home', '집', '우리집', '내 집'],
  village: ['village', '마을', '광장', '마을 광장'],
  farm: ['farm', '밭', '농장'],
  forest: ['forest', '숲'],
  water: ['water', 'shore', '물', '물가', '강', '호수', '강가'],
  here: ['here', '여기', '이곳', '제자리'],
};

function placeKind(text) {
  const key = text.toLowerCase();
  return Object.keys(PLACE_WORDS).find((k) => PLACE_WORDS[k].includes(key)) ?? null;
}

export function findVillager(world, target) {
  const t = target.trim();
  return world.villagers.find((o) => o.name === t || `#${o.id}` === t) ?? null;
}

function resolvePlace(world, v, target) {
  const t = target.trim();
  if (!t) return { kind: 'none' };
  const m = t.match(COORD_RE);
  if (m) {
    const x = Number(m[1]);
    const y = Number(m[2]);
    return { kind: 'point', x, y, label: `(${x},${y})` };
  }
  const kind = placeKind(t);
  if (kind === 'here') return { kind: 'point', x: v.x, y: v.y, label: '제자리' };
  if (kind === 'home') return { kind: 'point', ...v.home, label: '집' };
  if (kind === 'village') return { kind: 'point', ...world.map.village, label: '마을 광장' };
  if (kind === 'farm') return { kind: 'nearest', pred: (x, y) => tileAt(world, x, y) === TILE.FARM, label: '밭' };
  if (kind === 'forest') return { kind: 'nearest', pred: (x, y) => tileAt(world, x, y) === TILE.FOREST, label: '숲' };
  if (kind === 'water') return { kind: 'nearest', pred: (x, y) => isShore(world, x, y), label: '물가' };
  const other = findVillager(world, t);
  if (other) return { kind: 'villager', villager: other, label: other.name };
  return { kind: 'unknown' };
}

// ───────────────────────── 3. 검증 → 계획 ─────────────────────────

const reject = (reason) => ({ ok: false, reason });

function makePlan(action, label, route, extra = {}) {
  return {
    action,
    label,
    path: route.path,
    pathIndex: 0,
    goal: route.goal,
    goalKind: 'exact',
    duration: 0,
    done: 0,
    ...extra,
  };
}

// 직업별 일터 조건
export function workPredicate(world, job) {
  const { tiles, res } = world.map;
  if (job === 'farmer') return (x, y) => tiles[idx(x, y)] === TILE.FARM && res[idx(x, y)] >= 10;
  if (job === 'fisher') return (x, y) => isShore(world, x, y);
  // 나무꾼과 목수는 숲에서 나무를 얻는다
  return (x, y) => tiles[idx(x, y)] === TILE.FOREST && res[idx(x, y)] >= 10;
}

function buildSitePredicate(world) {
  // 빈 풀밭(꽃밭은 허용)이면서 이웃에 집이 없는 칸. 길·광장·다리 위에는 짓지 않는다
  return (x, y) =>
    tileAt(world, x, y) === TILE.GRASS &&
    (decoAt(world, x, y) === DECO.NONE || decoAt(world, x, y) === DECO.FLOWER) &&
    !NEIGHBORS4.some(([dx, dy]) => tileAt(world, x + dx, y + dy) === TILE.HOUSE);
}

function routeToPoint(world, v, p) {
  if (!inBounds(p.x, p.y)) return { error: '세상 밖이다' };
  if (!isPassable(world, p.x, p.y)) return { error: `${TILE_NAMES[tileAt(world, p.x, p.y)]} 위로는 갈 수 없다` };
  const r = pathTo(world, v, p);
  return r ? { route: r } : { error: '그곳까지 가는 길이 없다' };
}

const VALIDATORS = {
  move(world, v, d) {
    const place = resolvePlace(world, v, d.target);
    if (place.kind === 'none') return reject('어디로 갈지 정하지 않았다');
    if (place.kind === 'unknown') return reject(`'${d.target}'(이)라는 곳을 모른다`);
    if (place.kind === 'point') {
      const r = routeToPoint(world, v, place);
      if (r.error) return reject(r.error);
      return { ok: true, plan: makePlan('move', place.label, r.route) };
    }
    if (place.kind === 'nearest') {
      const r = pathToNearest(world, v, place.pred);
      if (!r) return reject(`갈 수 있는 ${place.label}이(가) 없다`);
      return { ok: true, plan: makePlan('move', place.label, r) };
    }
    const other = place.villager;
    if (other === v) return reject('이미 자기 자신과 함께 있다');
    if (!other.alive) return reject(`${other.name}은(는) 이미 세상을 떠났다`);
    const r = pathToAdjacent(world, v, other);
    if (!r) return reject(`${other.name}에게 가는 길이 없다`);
    return { ok: true, plan: makePlan('move', other.name, r, { goalKind: 'adjacent', goal: { x: other.x, y: other.y } }) };
  },

  talk(world, v, d) {
    if (!d.target) return reject('누구와 이야기할지 정하지 않았다');
    const other = findVillager(world, d.target);
    if (!other) return reject(`'${d.target}'(이)라는 주민은 없다`);
    if (other === v) return reject('자기 자신과는 대화할 수 없다');
    if (!other.alive) return reject(`${other.name}은(는) 이미 세상을 떠났다`);
    const r = pathToAdjacent(world, v, other);
    if (!r) return reject(`${other.name}에게 가는 길이 없다`);
    return {
      ok: true,
      plan: makePlan('talk', other.name, r, {
        goalKind: 'adjacent',
        goal: { x: other.x, y: other.y },
        duration: 10,
        talkTo: other.id,
        retries: 0,
        line: d.say,
      }),
    };
  },

  eat(world, v) {
    if (world.stock.food < 1) return reject('창고에 식량이 없다');
    const r = pathTo(world, v, v.home) ?? { path: [], goal: { x: v.x, y: v.y } };
    return { ok: true, plan: makePlan('eat', '집', r, { duration: 15 }) };
  },

  sleep(world, v, d) {
    const here = placeKind(d.target || '') === 'here';
    const r = (!here && pathTo(world, v, v.home)) || { path: [], goal: { x: v.x, y: v.y } };
    const atHome = r.goal.x === v.home.x && r.goal.y === v.home.y;
    return { ok: true, plan: makePlan('sleep', atHome ? '집' : '제자리', r, { duration: 720 }) };
  },

  work(world, v, d) {
    const pred = workPredicate(world, v.job);
    let r;
    const place = resolvePlace(world, v, d.target || '');
    if (place.kind === 'point') {
      if (!inBounds(place.x, place.y) || !pred(place.x, place.y)) return reject(`${place.label}은(는) 내 일을 할 수 있는 곳이 아니다`);
      const res = routeToPoint(world, v, place);
      if (res.error) return reject(res.error);
      r = res.route;
    } else {
      r = pathToNearest(world, v, pred);
      if (!r) return reject('일할 수 있는 곳이 없다');
    }
    return { ok: true, plan: makePlan('work', placeLabel(world, r.goal.x, r.goal.y), r, { duration: 60, site: r.goal }) };
  },

  build(world, v, d) {
    if (world.stock.wood < BUILD_COST) return reject(`나무가 부족하다 (${Math.floor(world.stock.wood)}/${BUILD_COST})`);
    const ok = buildSitePredicate(world);
    let site;
    const place = resolvePlace(world, v, d.target || '');
    if (place.kind === 'point') {
      if (!inBounds(place.x, place.y) || !ok(place.x, place.y)) return reject(`${place.label}에는 집을 지을 수 없다`);
      site = { x: place.x, y: place.y };
    } else {
      const near = pathToNearest(world, world.map.village, ok);
      if (!near) return reject('집 지을 빈 땅이 없다');
      site = near.goal;
    }
    const r = pathToAdjacent(world, v, site);
    if (!r) return reject('집 지을 곳까지 가는 길이 없다');
    return { ok: true, plan: makePlan('build', `(${site.x},${site.y})`, r, { duration: 120, site }) };
  },

  pray() {
    return { ok: true, plan: makePlan('pray', '하늘', { path: [], goal: null }, { duration: 20 }) };
  },
};

/** 검증기: 결정 → {ok:true, plan} | {ok:false, reason} */
export function planAction(world, v, decision) {
  if (!v || !v.alive) return reject('죽은 주민은 행동할 수 없다');
  if (v.possessed) return reject('신에게 빙의된 상태다');
  const fn = VALIDATORS[decision.action];
  if (!fn) return reject(`알 수 없는 행동 '${decision.action}'`);
  return fn(world, v, decision);
}

function recordThought(world, v, entry) {
  v.thoughts.push({ tick: world.tick, ...entry });
  if (v.thoughts.length > CONFIG.brain.thoughtLogMax) v.thoughts.splice(0, v.thoughts.length - CONFIG.brain.thoughtLogMax);
}

/**
 * 두뇌 출력을 받아 파싱·검증하고 계획으로 적용한다.
 * 거부되면 현재 계획은 그대로 두고 이유를 inbox에 넣는다(다음 관찰에 포함).
 */
export function applyDecision(world, v, raw, source = 'ai', meta = {}) {
  const parsed = parseDecision(raw);
  if (!parsed.ok) {
    recordThought(world, v, { source, error: parsed.error, raw: String(typeof raw === 'string' ? raw : JSON.stringify(raw)).slice(0, 200), ...meta });
    pushInbox(world, v, `내 생각이 행동으로 이어지지 못했다(${parsed.error})`, 'rejected');
    return { ok: false, reason: parsed.error };
  }
  const d = parsed.decision;
  const res = planAction(world, v, d);
  recordThought(world, v, { source, ...d, rejected: res.ok ? null : res.reason, ...meta });
  if (d.say && d.action !== 'talk') v.say = { text: d.say, until: world.tick + 120 };
  if (!res.ok) {
    const what = `${ACTION_NAMES[d.action]}${d.target ? `(${d.target})` : ''}`;
    pushInbox(world, v, `${what}을(를) 하려 했지만 불가능했다: ${res.reason}`, 'rejected', { action: d.action });
    return res;
  }
  startPlan(world, v, res.plan, source);
  return res;
}

export function startPlan(world, v, plan, source) {
  v.plan = { ...plan, source, startedTick: world.tick };
  v.moveProgress = 0;
}

// 규칙 행동까지 막혔을 때 쓰는 대기 계획(틱마다 재시도하지 않도록)
export function waitPlan(ticks = 30) {
  return makePlan('wait', '제자리', { path: [], goal: null }, { duration: ticks });
}

// ───────────────────────── 4. 실행 ─────────────────────────

export function finishPlan(world, v, ok, note) {
  const p = v.plan;
  v.plan = null;
  v.moveProgress = 0;
  v.lastResult = { tick: world.tick, action: p?.action, ok, note };
  if (!ok) {
    pushInbox(world, v, `${ACTION_NAMES[p?.action] ?? '행동'} 실패: ${note}`, 'failed', { action: p?.action });
    v.wantsThink = '행동 실패';
  }
}

function replan(world, v, p) {
  const r = p.goalKind === 'adjacent' ? pathToAdjacent(world, v, p.goal) : pathTo(world, v, p.goal);
  if (!r) return false;
  p.path = r.path;
  p.pathIndex = 0;
  return true;
}

function stepMovement(world, v, p) {
  v.moveProgress += 0.5 * world.rules.moveSpeed;
  while (p.pathIndex < p.path.length) {
    const [nx, ny] = p.path[p.pathIndex];
    if (!isPassable(world, nx, ny)) {
      if (!replan(world, v, p)) return finishPlan(world, v, false, '길이 막혔다');
      continue;
    }
    const cost = stepCost(world, nx, ny);
    if (v.moveProgress < cost) return;
    v.moveProgress -= cost;
    v.x = nx;
    v.y = ny;
    p.pathIndex++;
  }
  v.moveProgress = 0;
}

const weatherYield = (world) => (world.weather === 'storm' ? 0.5 : world.weather === 'drought' ? 0.8 : 1);

// start: 도착 직후 한 번(오류 문자열 반환 시 실패, 'repath'면 다시 이동)
// tick: 하는 중 매 틱 / finished: 끝났는지 / complete: 끝날 때 효과(결과 문장 반환)
const RUNNERS = {
  move: {
    complete: (w, v, p) => `${p.label}에 도착했다`,
  },
  eat: {
    start(w) {
      if (w.stock.food < 1) return '창고에 식량이 없다';
      w.stock.food -= 1;
    },
    complete(w, v) {
      v.needs.hunger = clamp(v.needs.hunger - 45);
      return '밥을 먹었다';
    },
  },
  sleep: {
    tick(w, v) {
      const atHome = v.x === v.home.x && v.y === v.home.y;
      v.needs.fatigue = clamp(v.needs.fatigue - (atHome ? 0.35 : 0.2));
    },
    finished(w, v, p) {
      const night = timeOf(w.tick).isNight;
      return (!night && v.needs.fatigue <= 10) || v.needs.hunger >= 90 || p.done >= p.duration;
    },
    complete: (w, v) => (v.needs.hunger >= 90 ? '배가 고파 잠에서 깼다' : '잠에서 깼다'),
  },
  work: {
    start(w, v, p) {
      if (!workPredicate(w, v.job)(p.site.x, p.site.y)) return '일터가 사라졌거나 거둘 것이 없다';
    },
    complete(w, v, p) {
      const i = idx(p.site.x, p.site.y);
      v.needs.fatigue = clamp(v.needs.fatigue + 5);
      if (v.job === 'fisher') {
        const fish = Math.round((3 + nextRandom(w) * 4) * weatherYield(w));
        w.stock.food += fish;
        return `물고기를 ${fish}마리 잡았다`;
      }
      const take = Math.min(w.map.res[i], 40);
      w.map.res[i] = Math.round((w.map.res[i] - take) * 100) / 100;
      const gain = Math.max(1, Math.round((take / 4) * weatherYield(w)));
      if (v.job === 'farmer') {
        w.stock.food += gain;
        return `곡식을 거둬 식량 ${gain}을 얻었다`;
      }
      w.stock.wood += gain;
      return `나무 ${gain}을 베었다`;
    },
  },
  build: {
    start(w, v, p) {
      if (w.stock.wood < BUILD_COST) return '나무가 부족하다';
      if (!buildSitePredicate(w)(p.site.x, p.site.y)) return '그 자리에 이미 무언가 생겼다';
      w.stock.wood -= BUILD_COST;
    },
    complete(w, v, p) {
      setTile(w, p.site.x, p.site.y, TILE.HOUSE);
      w.map.houses.push({ x: p.site.x, y: p.site.y });
      logEvent(w, `${v.name}이(가) (${p.site.x},${p.site.y})에 집을 지었다`, 'build');
      return '집을 다 지었다';
    },
  },
  pray: {
    complete: () => '기도를 마쳤다',
  },
  wait: {
    complete: () => '잠시 쉬었다',
  },
  talk: {
    start(w, v, p) {
      const other = w.villagers.find((o) => o.id === p.talkTo);
      if (!other || !other.alive) return '대화 상대가 없다';
      if (manhattan(v, other) <= 2) return;
      if (p.retries >= 3) return `${other.name}을(를) 따라잡지 못했다`;
      p.retries++;
      p.goal = { x: other.x, y: other.y };
      return replan(w, v, p) ? 'repath' : `${other.name}에게 가는 길이 없다`;
    },
    complete(w, v, p) {
      const other = w.villagers.find((o) => o.id === p.talkTo);
      if (!other || !other.alive) return '대화 상대가 사라졌다';
      v.relations[other.id] = clamp((v.relations[other.id] ?? 0) + 3, -100, 100);
      other.relations[v.id] = clamp((other.relations[v.id] ?? 0) + 3, -100, 100);
      if (p.line) v.say = { text: p.line, until: w.tick + 120 };
      pushInbox(w, other, `${v.name}이(가) 말을 걸었다${p.line ? `: "${p.line}"` : ''}`, 'talk');
      other.wantsThink = other.wantsThink ?? '대화';
      return `${other.name}와(과) 이야기했다`;
    },
  },
};

export function executePlan(world, v) {
  const p = v.plan;
  if (!p) return;
  if (p.pathIndex < p.path.length) {
    stepMovement(world, v, p);
    if (v.plan !== p || p.pathIndex < p.path.length) return;
  }
  const runner = RUNNERS[p.action];
  if (p.done === 0) {
    const res = runner.start?.(world, v, p);
    if (res === 'repath') return;
    if (typeof res === 'string') return finishPlan(world, v, false, res);
  }
  if (p.action !== 'move') {
    p.done++;
    runner.tick?.(world, v, p);
    const finished = runner.finished ? runner.finished(world, v, p) : p.done >= p.duration;
    if (!finished) return;
  }
  const note = runner.complete(world, v, p);
  finishPlan(world, v, true, note);
}
