// 브라우저 진입점: 게임 생성 → 루프(advance → draw → UI 갱신)
import { createGame, advance } from './game.js';
import { godCommand } from './god/commands.js';
import { MockBrain } from './brain/mockBrain.js';
import { createRenderer } from './render/renderer.js';
import { createUI } from './ui/ui.js';

const SLOT_KEY = 'godworld.slots.v1';
const storage = {
  load() {
    try {
      return JSON.parse(localStorage.getItem(SLOT_KEY));
    } catch {
      return null;
    }
  },
  save(slots) {
    try {
      localStorage.setItem(SLOT_KEY, JSON.stringify(slots));
    } catch (err) {
      console.warn('스냅샷을 브라우저에 저장하지 못했다:', err);
    }
  },
};

const params = new URLSearchParams(location.search);
const seed = Number(params.get('seed')) || Math.floor(Math.random() * 1e6) + 1;

const status = await fetch('/api/status')
  .then((r) => r.json())
  .catch(() => ({ hasKey: false, relay: false }));
// 1단계는 중계 서버가 없으므로 키가 있어도 모의 두뇌를 쓴다
const brain = new MockBrain();
const modeEl = document.querySelector('#mode');
modeEl.textContent = '모의 모드';
modeEl.title = status.relay ? '' : status.hasKey ? 'API 키는 있지만 1단계에는 AI 중계가 없다' : 'API 키가 없어 규칙 기반 가짜 두뇌로 동작';
document.querySelector('#seed').textContent = `시드 ${seed}`;

const game = createGame({ seed, brain, storage });
const canvas = document.querySelector('#world');
const renderer = createRenderer(canvas);
const run = (type, p) => godCommand(game, type, p);
const ui = createUI({ game, renderer, canvas, run });

// 디버그·자동 검증용 핸들(콘솔에서 godworld.run('time.speed', {speed: 8}) 등)
window.godworld = { game, run };

let last = performance.now();
function frame(now) {
  const dt = Math.min(now - last, 250);
  last = now;
  advance(game, dt);
  renderer.draw(game, ui.state, now);
  ui.refresh();
  requestAnimationFrame(frame);
}
ui.refresh(true);
requestAnimationFrame(frame);
