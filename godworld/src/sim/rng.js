// 시드 기반 난수(mulberry32). 상태를 평범한 숫자로 world에 저장해서
// 스냅샷/되감기 후에도 같은 결과가 재현되게 한다.

export function nextRandom(holder) {
  let t = (holder.rngState = (holder.rngState + 0x6d2b79f5) >>> 0);
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

export function randInt(holder, n) {
  return Math.floor(nextRandom(holder) * n);
}

export function pick(holder, arr) {
  return arr[randInt(holder, arr.length)];
}

// 상태 없이 쓰는 결정적 해시 → [0,1). 모의 두뇌처럼 world를 건드리면 안 되는 곳에서 쓴다.
export function hash01(...parts) {
  let h = 2166136261 >>> 0;
  for (const part of parts) {
    const s = String(part);
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    h ^= 0x9e3779b9;
  }
  return nextRandom({ rngState: h });
}
