// 주민 생성과 매 틱 생리 수치 갱신
import { clamp, logEvent } from './common.js';
import { isPassable } from './map.js';
import { executePlan } from './actions.js';
import { pick } from './rng.js';

export const JOBS = {
  farmer: { name: '농부' },
  woodcutter: { name: '나무꾼' },
  fisher: { name: '어부' },
  builder: { name: '목수' },
};

export const NAMES = [
  '아린', '도윤', '서하', '이준', '하람', '민서', '지호', '소율', '태오', '나래',
  '건우', '다온', '유진', '시우', '라온', '예준', '하늘', '보람', '찬희', '은솔',
  '루다', '온유', '가람', '새봄', '해솔', '다솜', '한결', '미르', '초롱', '별하',
];

export const PERSONALITIES = [
  '부지런하고 말수가 적다. 맡은 일을 끝까지 해낸다.',
  '수다스럽고 사교적이다. 사람들과 어울리는 걸 좋아한다.',
  '게으르지만 낙천적이다. 낮잠을 사랑한다.',
  '신앙심이 깊고 조용하다. 자주 하늘을 올려다본다.',
  '의심이 많고 현실적이다. 눈으로 본 것만 믿는다.',
  '겁이 많고 조심스럽다. 낯선 일을 두려워한다.',
  '호기심이 많고 모험을 좋아한다. 새로운 곳을 찾아다닌다.',
];

export function spawnVillager(world, opts = {}) {
  const used = new Set(world.villagers.map((v) => v.name));
  const name = opts.name ?? NAMES.find((n) => !used.has(n)) ?? `주민${world.nextVillagerId}`;
  const houses = world.map.houses;
  const home = opts.home ?? houses[(world.nextVillagerId - 1) % houses.length] ?? world.map.village;
  const start = opts.x !== undefined ? { x: opts.x, y: opts.y } : { ...home };
  if (!isPassable(world, start.x, start.y)) throw new Error(`주민을 놓을 수 없는 칸: ${start.x},${start.y}`);
  const v = {
    id: world.nextVillagerId++,
    name,
    job: opts.job ?? pick(world, Object.keys(JOBS)),
    personality: opts.personality ?? pick(world, PERSONALITIES),
    x: start.x,
    y: start.y,
    home: { x: home.x, y: home.y },
    alive: true,
    bornTick: world.tick,
    needs: { hunger: 20, fatigue: 10, health: 100, ...opts.needs },
    relations: {},
    plan: null,
    moveProgress: 0,
    inbox: [],
    thoughts: [],
    memories: [],
    lastResult: null,
    wantsThink: '태어남',
    say: null,
  };
  world.villagers.push(v);
  logEvent(world, `${v.name}(${JOBS[v.job].name})이(가) 마을에 나타났다`, 'life');
  return v;
}

export function isSleeping(v) {
  return v.plan?.action === 'sleep' && v.plan.pathIndex >= v.plan.path.length && v.plan.done > 0;
}

function updateNeeds(world, v) {
  const n = v.needs;
  const sleeping = isSleeping(v);
  const working = v.plan && v.plan.action === 'work' && v.plan.done > 0;
  n.hunger = clamp(n.hunger + 0.05 * world.rules.hungerRate * (sleeping ? 0.5 : 1));
  if (!sleeping) n.fatigue = clamp(n.fatigue + 0.06 * (working ? 1.5 : 1));
  if (n.hunger >= 100) n.health -= 0.05;
  if (n.fatigue >= 100) n.health -= 0.03;
  if (n.hunger < 50 && n.fatigue < 70) n.health += 0.01;
  n.health = clamp(n.health);
  if (n.health <= 0 && world.rules.death) {
    v.alive = false;
    v.plan = null;
    v.diedTick = world.tick;
    const cause = n.hunger >= 100 ? '굶주림' : '탈진';
    logEvent(world, `${v.name}이(가) ${cause}으로 숨졌다`, 'death');
  }
}

export function jobName(job) {
  return JOBS[job]?.name ?? job;
}

export function updateVillager(world, v) {
  updateNeeds(world, v);
  if (!v.alive) return;
  executePlan(world, v);
  if (v.say && v.say.until <= world.tick) v.say = null;
}
