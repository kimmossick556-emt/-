// 캔버스 렌더러: 지형(캐시) → 선택 주민 경로 → 주민 → 말풍선 → 밤/날씨 오버레이
import { MAP_SIZE, TILE, tileAt, moveCostOf, idx } from '../sim/map.js';
import { darknessAt } from '../sim/common.js';
import { hash01 } from '../sim/rng.js';

const JOB_COLOR = { farmer: '#f2d16b', woodcutter: '#e0873e', fisher: '#6bc6f2', builder: '#c58af2' };

const mix = (a, b, t) => {
  const pa = a.match(/\w\w/g).map((h) => parseInt(h, 16));
  const pb = b.match(/\w\w/g).map((h) => parseInt(h, 16));
  return `rgb(${pa.map((v, i) => Math.round(v + (pb[i] - v) * t)).join(',')})`;
};

export function createRenderer(canvas) {
  const ctx = canvas.getContext('2d');
  const ts = canvas.width / MAP_SIZE;
  const terrain = document.createElement('canvas');
  terrain.width = canvas.width;
  terrain.height = canvas.height;
  const tctx = terrain.getContext('2d');
  let cacheKey = '';
  let cacheWorld = null;

  function drawTerrain(world) {
    const { tiles, res } = world.map;
    for (let y = 0; y < MAP_SIZE; y++) {
      for (let x = 0; x < MAP_SIZE; x++) {
        const i = idx(x, y);
        const t = tiles[i];
        const n = hash01(world.seed, x, y);
        const px = x * ts;
        const py = y * ts;
        tctx.fillStyle =
          t === TILE.WATER
            ? mix('2f6aa8', '3a7cc0', n)
            : t === TILE.MOUNTAIN
              ? mix('6f6f75', '85858c', n)
              : t === TILE.FARM
                ? mix('7a5a32', 'd9b84c', res[i] / 100)
                : mix('55913f', '64a24b', n);
        tctx.fillRect(px, py, ts, ts);
        if (t === TILE.FOREST) {
          const r = 2 + (res[i] / 100) * 3.5;
          tctx.fillStyle = mix('2c6a30', '1f4f24', n);
          tctx.beginPath();
          tctx.arc(px + ts / 2, py + ts / 2, r, 0, Math.PI * 2);
          tctx.fill();
        } else if (t === TILE.MOUNTAIN) {
          tctx.fillStyle = '#a9a9b0';
          tctx.beginPath();
          tctx.moveTo(px + ts / 2, py + 2);
          tctx.lineTo(px + ts - 2, py + ts - 2);
          tctx.lineTo(px + 2, py + ts - 2);
          tctx.fill();
        } else if (t === TILE.FARM) {
          tctx.fillStyle = 'rgba(60,40,20,0.35)';
          for (let k = 2; k < ts; k += 4) tctx.fillRect(px, py + k, ts, 1);
        } else if (t === TILE.HOUSE) {
          tctx.fillStyle = '#8b5a2b';
          tctx.fillRect(px + 2, py + 5, ts - 4, ts - 6);
          tctx.fillStyle = '#b8402f';
          tctx.beginPath();
          tctx.moveTo(px + 1, py + 6);
          tctx.lineTo(px + ts / 2, py + 1);
          tctx.lineTo(px + ts - 1, py + 6);
          tctx.fill();
        }
      }
    }
  }

  function villagerPos(world, v) {
    const p = v.plan;
    if (!p || p.pathIndex >= p.path.length) return { x: v.x, y: v.y };
    const [nx, ny] = p.path[p.pathIndex];
    const f = Math.min(1, v.moveProgress / moveCostOf(tileAt(world, nx, ny)));
    return { x: v.x + (nx - v.x) * f, y: v.y + (ny - v.y) * f };
  }

  function drawBubble(text, cx, cy) {
    ctx.font = '11px system-ui, sans-serif';
    const w = Math.min(220, ctx.measureText(text).width + 10);
    const x = Math.max(2, Math.min(canvas.width - w - 2, cx - w / 2));
    const y = Math.max(2, cy - 30);
    ctx.fillStyle = 'rgba(255,255,255,0.92)';
    ctx.beginPath();
    ctx.roundRect(x, y, w, 17, 5);
    ctx.fill();
    ctx.fillStyle = '#1b1b1b';
    ctx.fillText(text, x + 5, y + 12.5, w - 10);
  }

  function drawWeather(world, nowMs) {
    const type = world.weather;
    if (type === 'drought') {
      ctx.fillStyle = 'rgba(255,185,70,0.13)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      return;
    }
    if (type !== 'rain' && type !== 'storm') return;
    const storm = type === 'storm';
    if (storm) {
      ctx.fillStyle = 'rgba(20,24,40,0.25)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
    ctx.strokeStyle = storm ? 'rgba(200,215,255,0.55)' : 'rgba(170,200,255,0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    const count = storm ? 260 : 140;
    const fall = (nowMs / (storm ? 2 : 3)) % canvas.height;
    for (let k = 0; k < count; k++) {
      const x = hash01('rx', k) * canvas.width;
      const y = (hash01('ry', k) * canvas.height + fall) % canvas.height;
      ctx.moveTo(x, y);
      ctx.lineTo(x - (storm ? 4 : 2), y + 8);
    }
    ctx.stroke();
  }

  return {
    tileSize: ts,

    draw(game, ui, nowMs) {
      const world = game.world;
      const key = `${world.map.version}|${Math.floor(world.tick / 30)}`;
      if (key !== cacheKey || world !== cacheWorld) {
        drawTerrain(world);
        cacheKey = key;
        cacheWorld = world;
      }
      ctx.drawImage(terrain, 0, 0);

      const selected = world.villagers.find((v) => v.id === ui.selectedId);
      if (selected?.alive && selected.plan && selected.plan.pathIndex < selected.plan.path.length) {
        ctx.strokeStyle = 'rgba(255,213,107,0.8)';
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.moveTo((selected.x + 0.5) * ts, (selected.y + 0.5) * ts);
        for (const [x, y] of selected.plan.path.slice(selected.plan.pathIndex)) ctx.lineTo((x + 0.5) * ts, (y + 0.5) * ts);
        ctx.stroke();
        ctx.setLineDash([]);
      }

      for (const v of world.villagers) {
        const pos = villagerPos(world, v);
        const cx = (pos.x + 0.5) * ts;
        const cy = (pos.y + 0.5) * ts;
        if (!v.alive) {
          ctx.strokeStyle = '#ddd';
          ctx.beginPath();
          ctx.moveTo(cx - 3, cy - 3);
          ctx.lineTo(cx + 3, cy + 3);
          ctx.moveTo(cx + 3, cy - 3);
          ctx.lineTo(cx - 3, cy + 3);
          ctx.stroke();
          continue;
        }
        if (v.id === ui.selectedId) {
          ctx.strokeStyle = '#ffd56b';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(cx, cy, 8, 0, Math.PI * 2);
          ctx.stroke();
          ctx.lineWidth = 1;
        }
        ctx.fillStyle = JOB_COLOR[v.job] ?? '#fff';
        ctx.strokeStyle = '#111';
        ctx.beginPath();
        ctx.arc(cx, cy, 5, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        if (v.plan?.action === 'sleep' && v.plan.done > 0) {
          ctx.fillStyle = '#fff';
          ctx.font = '10px system-ui';
          ctx.fillText('z', cx + 5, cy - 5);
        }
        ctx.font = '10px system-ui, sans-serif';
        ctx.fillStyle = '#fff';
        ctx.strokeStyle = 'rgba(0,0,0,0.7)';
        ctx.lineWidth = 3;
        const nw = ctx.measureText(v.name).width;
        ctx.strokeText(v.name, cx - nw / 2, cy + 16);
        ctx.fillText(v.name, cx - nw / 2, cy + 16);
        ctx.lineWidth = 1;
        if (v.say) drawBubble(v.say.text, cx, cy);
      }

      const dark = darknessAt(world.tick);
      if (dark > 0) {
        ctx.fillStyle = `rgba(8,14,40,${0.55 * dark})`;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
      drawWeather(world, nowMs);
    },

    // 화면 좌표 → 타일 좌표
    tileFromEvent(ev) {
      const rect = canvas.getBoundingClientRect();
      const x = ((ev.clientX - rect.left) / rect.width) * MAP_SIZE;
      const y = ((ev.clientY - rect.top) / rect.height) * MAP_SIZE;
      return { x, y };
    },
  };
}
