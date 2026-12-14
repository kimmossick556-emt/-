// 오른쪽 패널 UI. 모든 버튼은 run(type, params) → godCommand 경로만 쓴다.
import { CONFIG } from '../config.js';
import { timeOf, WEATHER } from '../sim/common.js';
import { tileAt, TILE_NAMES } from '../sim/map.js';
import { ACTION_NAMES } from '../sim/actions.js';
import { jobName } from '../sim/villager.js';
import { buildBrainInput, observationText } from '../brain/observation.js';
import { rewindRange } from '../god/time.js';

const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const SOURCE_NAMES = { ai: 'AI', mock: '모의', rule: '규칙', test: '테스트' };

export function createUI({ game, renderer, canvas, run }) {
  const state = { selectedId: game.world.villagers[0]?.id ?? null, showObs: false };
  let toastTimer = 0;

  function toast(text, isError = false) {
    const el = $('#toast');
    el.textContent = text;
    el.className = `show${isError ? ' error' : ''}`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (el.className = ''), 1800);
  }

  function exec(type, params, okText) {
    const r = run(type, params);
    if (!r.ok) toast(r.error, true);
    else if (okText) toast(typeof okText === 'function' ? okText(r.result) : okText);
    refresh(true);
    return r;
  }

  // ── 시간 권능 ──
  $('#btn-pause').addEventListener('click', () => exec('time.pause', {}));
  $('#speed').addEventListener('input', (e) => exec('time.speed', { speed: Number(e.target.value) }));
  document.querySelectorAll('[data-speed]').forEach((b) =>
    b.addEventListener('click', () => exec('time.speed', { speed: Number(b.dataset.speed) })),
  );
  document.querySelectorAll('[data-rewind]').forEach((b) =>
    b.addEventListener('click', () =>
      exec('time.rewind', { hours: Number(b.dataset.rewind) }, (r) => `⏪ ${timeOf(r.tick).text}(으)로 되감음`),
    ),
  );
  $('#slots').addEventListener('click', (e) => {
    const btn = e.target.closest('button[data-slot]');
    if (!btn) return;
    const slot = Number(btn.dataset.slot);
    if (btn.dataset.op === 'save') exec('time.save', { slot }, `슬롯 ${slot + 1}에 저장`);
    else exec('time.load', { slot }, (r) => `슬롯 ${slot + 1} 시점(${timeOf(r.tick).text})에서 다시 시작`);
  });
  window.addEventListener('keydown', (e) => {
    if (e.target instanceof HTMLInputElement) return;
    if (e.code === 'Space') {
      e.preventDefault();
      exec('time.pause', {});
    }
  });

  // ── 주민 선택 ──
  canvas.addEventListener('click', (e) => {
    const p = renderer.tileFromEvent(e);
    let best = null;
    let bestD = 2.5;
    for (const v of game.world.villagers) {
      const d = Math.hypot(v.x + 0.5 - p.x, v.y + 0.5 - p.y);
      if (d < bestD) [best, bestD] = [v, d];
    }
    if (best) {
      state.selectedId = best.id;
      refresh(true);
    }
  });
  $('#btn-obs').addEventListener('click', () => {
    state.showObs = !state.showObs;
    refresh(true);
  });

  // 버튼이 든 목록은 내용이 바뀔 때만 다시 그린다(클릭 도중 DOM이 바뀌지 않도록)
  let slotSig = '';
  function renderSlots() {
    const sig = game.slots.map((s) => s?.tick ?? '-').join(',');
    if (sig === slotSig) return;
    slotSig = sig;
    $('#slots').innerHTML = game.slots
      .map(
        (s, i) => `<li><span class="info">${i + 1}. ${s ? esc(s.timeText) : '<span class="muted">빈 슬롯</span>'}</span>
        <button data-slot="${i}" data-op="save">저장</button>
        <button data-slot="${i}" data-op="load" ${s ? '' : 'disabled'}>불러오기</button></li>`,
      )
      .join('');
  }

  const bar = (label, value, color) =>
    `<div class="muted">${label} ${Math.round(value)}</div><div class="bar"><i style="width:${value}%;background:${color}"></i></div>`;

  function renderVillager() {
    const world = game.world;
    const v = world.villagers.find((x) => x.id === state.selectedId) ?? world.villagers[0];
    if (!v) return ($('#villager').innerHTML = '<span class="muted">주민이 없다</span>');
    state.selectedId = v.id;
    const p = v.plan;
    const plan = p
      ? `${ACTION_NAMES[p.action]} → ${esc(p.label)} <span class="muted">[${SOURCE_NAMES[p.source] ?? p.source}]</span>${
          p.pathIndex < p.path.length
            ? ` 이동 중 ${p.pathIndex}/${p.path.length}칸`
            : p.action === 'sleep'
              ? ` ${p.done}분째`
              : p.duration
                ? ` ${p.done}/${p.duration}분`
                : ''
        }`
      : '<span class="muted">생각 중</span>';
    const sched = game.scheduler;
    const wait = Math.ceil(sched.cooldownLeft(v.id) / 1000);
    const next = sched.pending.has(v.id) ? '응답 기다리는 중' : wait > 0 ? `${wait}초 뒤 가능` : '가능';
    const thoughts = v.thoughts
      .slice(-5)
      .reverse()
      .map((t) => {
        const head = `<span class="muted">${timeOf(t.tick).text.slice(-5)} [${SOURCE_NAMES[t.source] ?? t.source}]</span>`;
        if (t.error) return `<li class="rej">${head} 해석 실패: ${esc(t.error)}</li>`;
        const act = `${ACTION_NAMES[t.action]}${t.target ? `(${esc(t.target)})` : ''}`;
        return `<li class="${t.rejected ? 'rej' : ''}">${head} ${esc(t.thought)} → ${act}${t.say ? ` “${esc(t.say)}”` : ''}${
          t.rejected ? ` ✗ ${esc(t.rejected)}` : ''
        }</li>`;
      })
      .join('');
    const inbox = v.inbox.map((m) => `<li>${esc(m.text)}</li>`).join('');
    $('#villager').innerHTML = `
      <dl class="kv">
        <dt>이름</dt><dd>${esc(v.name)} · ${esc(jobName(v.job))}${v.alive ? '' : ' <b style="color:#ff8a80">사망</b>'}</dd>
        <dt>성격</dt><dd>${esc(v.personality)}</dd>
        <dt>위치</dt><dd>(${v.x}, ${v.y}) ${TILE_NAMES[tileAt(world, v.x, v.y)]}</dd>
        <dt>행동</dt><dd>${v.alive ? plan : '-'}</dd>
        <dt>AI 호출</dt><dd>${next}</dd>
      </dl>
      ${bar('배고픔', v.needs.hunger, '#e0873e')}
      ${bar('피로', v.needs.fatigue, '#8a7cf2')}
      ${bar('건강', v.needs.health, '#5fc47a')}
      <div class="muted">최근 생각</div>
      <ol class="thoughts">${thoughts || '<li class="muted">아직 없음</li>'}</ol>
      ${inbox ? `<div class="muted" style="margin-top:6px">다음 관찰에 들어갈 일</div><ol class="thoughts">${inbox}</ol>` : ''}`;
    $('#btn-obs').textContent = state.showObs ? '관찰 숨기기' : '현재 관찰(두뇌 입력) 보기';
    $('#obs').hidden = !(state.showObs && v.alive);
    if (state.showObs && v.alive) $('#obs').textContent = observationText(buildBrainInput(world, v));
  }

  function renderLog() {
    $('#log').innerHTML = game.world.log
      .slice(-14)
      .reverse()
      .map((l) => `<li class="${l.kind}"><span class="t">${timeOf(l.tick).text}</span>${esc(l.text)}</li>`)
      .join('');
  }

  let lastRefresh = 0;
  function refresh(force = false) {
    const now = performance.now();
    if (!force && now - lastRefresh < 250) return;
    lastRefresh = now;
    const w = game.world;
    const t = timeOf(w.tick);
    $('#clock').textContent = `${t.text} ${t.isNight ? '🌙' : '☀️'}`;
    $('#weather').textContent = `날씨 ${WEATHER[w.weather].name}`;
    $('#stock').textContent = `식량 ${Math.floor(w.stock.food)} · 나무 ${Math.floor(w.stock.wood)}`;
    $('#btn-pause').textContent = game.time.paused ? '▶ 재개' : '⏸ 일시정지';
    $('#btn-pause').classList.toggle('active', game.time.paused);
    $('#speed').value = game.time.speed;
    $('#speed-label').textContent = `${game.time.speed}배속`;
    document.querySelectorAll('[data-speed]').forEach((b) => b.classList.toggle('active', Number(b.dataset.speed) === game.time.speed));
    const rr = rewindRange(game);
    $('#rewind-range').textContent = `(최대 ${rr.hours}시간 전 · 최근 ${CONFIG.sim.checkpointKeep}시간 보관)`;
    renderSlots();
    renderVillager();
    renderLog();
  }

  return { state, refresh, toast };
}
