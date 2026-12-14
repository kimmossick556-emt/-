// 작은 픽셀 버퍼: 도형을 찍고, 자동 외곽선을 두른 뒤 캔버스로 굽는다.
// 외부 이미지 없이 코드로 픽셀아트 스프라이트를 만든다.

const cache = new Map();
export function rgba(hex) {
  let v = cache.get(hex);
  if (v) return v;
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? [...h].map((c) => c + c).join('') : h.slice(0, 6), 16);
  const a = h.length === 8 ? parseInt(h.slice(6, 8), 16) : 255;
  v = [(n >> 16) & 255, (n >> 8) & 255, n & 255, a];
  cache.set(hex, v);
  return v;
}

export class PixelBuf {
  constructor(w, h) {
    this.w = w;
    this.h = h;
    this.px = new Array(w * h).fill(null);
  }
  set(x, y, c) {
    x |= 0;
    y |= 0;
    if (x >= 0 && y >= 0 && x < this.w && y < this.h) this.px[y * this.w + x] = c;
    return this;
  }
  get(x, y) {
    return x >= 0 && y >= 0 && x < this.w && y < this.h ? this.px[y * this.w + x] : null;
  }
  rect(x, y, w, h, c) {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c);
    return this;
  }
  // 채운 원(픽셀 기준)
  disc(cx, cy, r, c) {
    for (let y = Math.floor(cy - r); y <= cy + r; y++)
      for (let x = Math.floor(cx - r); x <= cx + r; x++) if ((x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.6) this.set(x, y, c);
    return this;
  }
  // 이미 칠해진 픽셀만 조건에 따라 다시 칠한다(음영·하이라이트)
  shade(fn) {
    for (let y = 0; y < this.h; y++)
      for (let x = 0; x < this.w; x++) {
        const cur = this.px[y * this.w + x];
        if (cur === null) continue;
        const next = fn(x, y, cur);
        if (next) this.px[y * this.w + x] = next;
      }
    return this;
  }
  // 비어 있고 상하좌우에 칠해진 픽셀이 있으면 외곽선 색으로
  outline(c) {
    const add = [];
    for (let y = 0; y < this.h; y++)
      for (let x = 0; x < this.w; x++) {
        if (this.get(x, y) !== null) continue;
        if (this.get(x + 1, y) || this.get(x - 1, y) || this.get(x, y + 1) || this.get(x, y - 1)) add.push([x, y]);
      }
    for (const [x, y] of add) this.set(x, y, c);
    return this;
  }
  mirror() {
    const out = new PixelBuf(this.w, this.h);
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) out.px[y * this.w + (this.w - 1 - x)] = this.px[y * this.w + x];
    return out;
  }
  toCanvas() {
    const cv = document.createElement('canvas');
    cv.width = this.w;
    cv.height = this.h;
    const ctx = cv.getContext('2d');
    const img = ctx.createImageData(this.w, this.h);
    this.px.forEach((c, i) => {
      if (c === null) return;
      const [r, g, b, a] = rgba(c);
      img.data.set([r, g, b, a], i * 4);
    });
    ctx.putImageData(img, 0, 0);
    return cv;
  }
}
