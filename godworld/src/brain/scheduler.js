// 두뇌 호출 스케줄러.
// - 틱마다 부르지 않는다: 계획이 끝났거나(plan 없음) 사건이 생겼을 때(wantsThink)만 요청한다.
// - 주민당 최소 간격(기본 60초, 실제 시간)을 지킨다. 기다리는 동안은 단순 규칙 행동으로 움직인다.
// - 되감기/불러오기로 세계가 바뀌면(epoch 변경) 늦게 도착한 응답은 버린다.
import { CONFIG } from '../config.js';
import { applyDecision, planAction, startPlan, waitPlan } from '../sim/actions.js';
import { buildBrainInput } from './observation.js';
import { mockDecide } from './mockBrain.js';

export class BrainScheduler {
  constructor({ brain, clock = () => Date.now(), minIntervalMs = CONFIG.brain.minIntervalMs } = {}) {
    this.brain = brain;
    this.clock = clock;
    this.minIntervalMs = minIntervalMs;
    this.enabled = true; // 3단계 예산 가드가 끈다
    this.lastCall = new Map(); // 주민 id → 마지막 호출 시각(ms)
    this.pending = new Map(); // 주민 id → 요청 토큰
    this.inflight = new Set();
    this.stats = { calls: 0, applied: 0, rejected: 0, stale: 0, errors: 0, rule: 0 };
  }

  get source() {
    return this.brain?.kind === 'mock' ? 'mock' : 'ai';
  }

  cooldownLeft(id, now = this.clock()) {
    const last = this.lastCall.get(id);
    return last === undefined ? 0 : Math.max(0, this.minIntervalMs - (now - last));
  }

  canCall(id, now) {
    return this.enabled && !!this.brain && !this.pending.has(id) && this.cooldownLeft(id, now) === 0;
  }

  update(game) {
    const now = this.clock();
    for (const v of game.world.villagers) {
      if (!v.alive || v.possessed) continue;
      if ((!v.plan || v.wantsThink) && this.canCall(v.id, now)) this.request(game, v, now);
      if (!v.plan) this.autopilot(game.world, v);
    }
  }

  // 단순 규칙 행동(쿨다운·응답 대기·예산 초과 중)
  autopilot(world, v) {
    this.stats.rule++;
    const decision = mockDecide(buildBrainInput(world, v), { flavor: false });
    const res = planAction(world, v, decision);
    startPlan(world, v, res.ok ? res.plan : waitPlan(), 'rule');
  }

  request(game, v, now) {
    const input = buildBrainInput(game.world, v);
    v.inbox = [];
    v.wantsThink = null;
    this.lastCall.set(v.id, now);
    this.stats.calls++;
    const token = Symbol(v.id);
    const epoch = game.epoch;
    const id = v.id;
    this.pending.set(id, token);
    let call;
    try {
      call = Promise.resolve(this.brain.decide(input)); // 요청은 지금 바로 보낸다
    } catch (err) {
      call = Promise.reject(err);
    }
    const job = call
      .then((res) => {
        const cur = game.world.villagers.find((x) => x.id === id);
        if (game.epoch !== epoch || !cur || !cur.alive || cur.possessed) {
          this.stats.stale++;
          return;
        }
        const out = applyDecision(game.world, cur, res.text, this.source, { model: res.model });
        if (out.ok) this.stats.applied++;
        else this.stats.rejected++;
        game.onBrainResult?.({ villager: cur, result: res, outcome: out });
      })
      .catch((err) => {
        this.stats.errors++;
        console.warn('[brain] 호출 실패:', err?.message ?? err);
      })
      .finally(() => {
        if (this.pending.get(id) === token) this.pending.delete(id);
        this.inflight.delete(job);
      });
    this.inflight.add(job);
  }

  // 세계가 통째로 바뀐 뒤: 기다리던 응답은 epoch 검사로 버려지므로 대기표만 비운다
  onEpochChange() {
    this.pending.clear();
  }

  async flush() {
    while (this.inflight.size) await Promise.allSettled([...this.inflight]);
  }
}
