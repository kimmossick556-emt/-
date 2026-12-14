// 모의 두뇌: API 키가 없을 때 쓰는 규칙 기반 가짜 두뇌.
// 실제 AI와 같은 입력(buildBrainInput)을 받고 같은 JSON을 낸다.
// flavor:false로 부르면 예산 초과·쿨다운 중에 쓰는 "단순 규칙 행동"이 된다.
import { hash01 } from '../sim/rng.js';

const TRAIT_WORDS = {
  diligent: ['부지런', '성실', '열심'],
  social: ['수다', '사교', '어울'],
  lazy: ['게으', '낮잠', '느긋'],
  pious: ['신앙', '경건', '기도', '하늘'],
  skeptic: ['의심', '현실'],
  timid: ['겁', '조심', '두려'],
  curious: ['호기심', '모험', '새로운'],
};

export function traitsOf(personality = '') {
  const t = {};
  for (const [trait, words] of Object.entries(TRAIT_WORDS)) t[trait] = words.some((w) => personality.includes(w));
  return t;
}

const LINES = {
  eat: {
    thought: ['배가 고프다. 뭘 좀 먹어야겠어.', '속이 비었다. 창고에서 먹을 걸 꺼내자.'],
    say: ['밥 먹으러 갑니다!', '배고파서 못 참겠어.'],
  },
  eatNoFood: {
    thought: ['창고가 비었다. 내가 먹을 걸 구해야 해.', '먹을 게 없다니... 일하러 가자.'],
    say: ['식량이 떨어졌어!', '먹을 걸 구해 올게.'],
  },
  sleep: {
    thought: ['몸이 무겁다. 좀 쉬어야겠다.', '해가 졌으니 집에 가서 자자.'],
    say: ['오늘은 여기까지.', '잘 자요.'],
  },
  work: {
    thought: ['할 일이 있으니 움직이자.', '마을을 위해 오늘도 일하자.'],
    say: ['일하러 갑니다.', '오늘도 힘내자!'],
  },
  pray: {
    thought: ['하늘에 누군가 있는 걸까. 기도해 보자.', '잠시 마음을 가라앉히고 기도하자.'],
    say: ['하늘이시여...', '오늘도 무사하길.'],
  },
  talk: {
    thought: ['저기 이웃이 있네. 말을 걸어 볼까.', '혼자 있으니 심심하다. 이야기 좀 하자.'],
    say: ['안녕! 잘 지내?', '오늘 날씨 어때?'],
  },
  build: {
    thought: ['나무가 넉넉하다. 집을 하나 더 짓자.', '마을이 커지려면 집이 필요해.'],
    say: ['새 집을 지을 거야!', '망치 들고 갑니다.'],
  },
  explore: {
    thought: ['저 너머엔 뭐가 있을까? 가 보자.', '물가 쪽으로 산책이나 해 볼까.'],
    say: ['잠깐 둘러보고 올게.', '모험이다!'],
  },
  retry: {
    thought: ['방금 하려던 건 안 됐다. 다른 걸 해 보자.'],
    say: ['음, 다른 방법을 찾아야겠네.'],
  },
};

/**
 * @param input buildBrainInput() 결과
 * @returns {{thought:string, action:string, target:string, say:string}}
 */
export function mockDecide(input, { flavor = true } = {}) {
  const me = input.villager;
  const o = input.observation;
  const tr = traitsOf(me.personality);
  const r = hash01(me.id, o.tick, 'mock');
  const rejected = new Set(o.inbox.filter((m) => m.kind === 'rejected' || m.kind === 'failed').map((m) => m.action));
  const blocked = (action) => rejected.has(action);
  const { hunger, fatigue } = me.needs;

  let kind;
  let action;
  let target = '';
  if (hunger >= 60 && o.stock.food > 0 && !blocked('eat')) [kind, action] = ['eat', 'eat'];
  else if (hunger >= 60) [kind, action] = ['eatNoFood', 'work'];
  else if (fatigue >= (tr.lazy ? 55 : 70) || (o.isNight && fatigue >= 15)) [kind, action, target] = ['sleep', 'sleep', 'home'];
  else if (o.isNight) [kind, action] = tr.pious ? ['pray', 'pray'] : ['sleep', 'sleep'];
  else if (o.nearby.length && r < (tr.social ? 0.4 : 0.12)) [kind, action, target] = ['talk', 'talk', o.nearby[0].name];
  else if (r < (tr.pious ? 0.25 : 0.04)) [kind, action] = ['pray', 'pray'];
  else if (me.job === 'builder' && o.stock.wood >= 20 && !blocked('build')) [kind, action] = ['build', 'build'];
  else if (r > (tr.curious ? 0.8 : 0.97)) [kind, action, target] = ['explore', 'move', 'water'];
  else if (blocked('work')) [kind, action, target] = ['retry', 'move', 'village'];
  else [kind, action] = ['work', 'work'];
  if (action === 'sleep' && !target) target = 'home';

  if (!flavor) return { thought: '(규칙 행동)', action, target, say: '' };
  const lines = LINES[kind];
  const r2 = hash01(me.id, o.tick, 'line');
  const thought = lines.thought[Math.floor(r2 * lines.thought.length)];
  // 말수 적은 성격은 덜 말한다
  const quiet = me.personality.includes('말수가 적') || tr.timid;
  const say = r2 < (quiet ? 0.2 : 0.6) ? lines.say[Math.floor(r2 * lines.say.length)] : '';
  return { thought, action, target, say };
}

export class MockBrain {
  constructor() {
    this.kind = 'mock';
  }
  async decide(input) {
    const decision = mockDecide(input);
    return { text: JSON.stringify(decision), model: 'mock', usage: { input_tokens: 0, output_tokens: 0 } };
  }
}
