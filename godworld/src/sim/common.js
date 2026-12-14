// 여러 시뮬레이션 모듈이 함께 쓰는 시간·기록 도우미(순환 import를 피하려고 분리)
import { CONFIG } from '../config.js';

const { ticksPerDay, nightStartHour, nightEndHour } = CONFIG.sim;
export const WEATHER = {
  sunny: { name: '맑음', crop: 1 },
  rain: { name: '비', crop: 1.6 },
  drought: { name: '가뭄', crop: 0.2 },
  storm: { name: '폭풍', crop: 0.6 },
};

const pad = (n) => String(n).padStart(2, '0');

export function timeOf(tick) {
  const day = Math.floor(tick / ticksPerDay) + 1;
  const m = ((tick % ticksPerDay) + ticksPerDay) % ticksPerDay;
  const hour = Math.floor(m / 60);
  const minute = m % 60;
  const isNight = hour >= nightStartHour || hour < nightEndHour;
  return { day, hour, minute, isNight, text: `${day}일차 ${pad(hour)}:${pad(minute)}` };
}

// 렌더링용 어둠 정도(0=한낮, 1=한밤)
export function darknessAt(tick) {
  const h = (((tick % ticksPerDay) + ticksPerDay) % ticksPerDay) / 60;
  if (h >= 7 && h < 19) return 0;
  if (h >= 19 && h < 22) return (h - 19) / 3;
  if (h >= 4 && h < 7) return 1 - (h - 4) / 3;
  return 1;
}

export function logEvent(world, text, kind = 'info') {
  world.log.push({ tick: world.tick, text, kind });
  if (world.log.length > 200) world.log.splice(0, world.log.length - 200);
}

// 주민의 다음 관찰에 들어갈 사실(거부된 행동, 실패, 말 건 사람 등)
export function pushInbox(world, v, text, kind = 'info', extra = {}) {
  v.inbox.push({ tick: world.tick, text, kind, ...extra });
  if (v.inbox.length > CONFIG.brain.inboxMax) v.inbox.splice(0, v.inbox.length - CONFIG.brain.inboxMax);
}

export const clamp = (n, lo = 0, hi = 100) => Math.max(lo, Math.min(hi, n));
export const manhattan = (a, b) => Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
