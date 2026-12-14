// A* 길찾기(4방향). 목표는 좌표 하나 또는 조건 함수로 줄 수 있다.
import { MAP_SIZE, MIN_STEP_COST, idx, inBounds, isPassableType, stepCost, NEIGHBORS4 } from './map.js';

class MinHeap {
  constructor() {
    this.items = [];
  }
  get size() {
    return this.items.length;
  }
  push(item) {
    const a = this.items;
    a.push(item);
    let i = a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (a[p].f <= a[i].f) break;
      [a[p], a[i]] = [a[i], a[p]];
      i = p;
    }
  }
  pop() {
    const a = this.items;
    const top = a[0];
    const last = a.pop();
    if (a.length) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = i * 2 + 1;
        const r = l + 1;
        let m = i;
        if (l < a.length && a[l].f < a[m].f) m = l;
        if (r < a.length && a[r].f < a[m].f) m = r;
        if (m === i) break;
        [a[m], a[i]] = [a[i], a[m]];
        i = m;
      }
    }
    return top;
  }
}

/**
 * @param world
 * @param from {x,y}
 * @param isGoal (x,y) => boolean
 * @param hint {x,y} | null  — 휴리스틱 기준점(없으면 다익스트라)
 * @returns {{path: number[][], goal: {x:number,y:number}, cost:number} | null}
 *   path는 출발점을 뺀 도착점까지의 칸 목록
 */
export function searchPath(world, from, isGoal, hint = null, maxExpand = MAP_SIZE * MAP_SIZE) {
  const tiles = world.map.tiles;
  if (!inBounds(from.x, from.y)) return null;
  if (isGoal(from.x, from.y)) return { path: [], goal: { x: from.x, y: from.y }, cost: 0 };
  const h = hint ? (x, y) => (Math.abs(x - hint.x) + Math.abs(y - hint.y)) * MIN_STEP_COST : () => 0;
  const g = new Float64Array(MAP_SIZE * MAP_SIZE).fill(Infinity);
  const came = new Int32Array(MAP_SIZE * MAP_SIZE).fill(-1);
  const start = idx(from.x, from.y);
  g[start] = 0;
  const open = new MinHeap();
  open.push({ i: start, f: h(from.x, from.y) });
  let expanded = 0;
  while (open.size && expanded < maxExpand) {
    const { i } = open.pop();
    const x = i % MAP_SIZE;
    const y = (i / MAP_SIZE) | 0;
    if (i !== start && isGoal(x, y)) {
      const path = [];
      for (let cur = i; cur !== start; cur = came[cur]) path.push([cur % MAP_SIZE, (cur / MAP_SIZE) | 0]);
      path.reverse();
      return { path, goal: { x, y }, cost: g[i] };
    }
    expanded++;
    for (const [dx, dy] of NEIGHBORS4) {
      const nx = x + dx;
      const ny = y + dy;
      if (!inBounds(nx, ny)) continue;
      const ni = idx(nx, ny);
      if (!isPassableType(tiles[ni])) continue;
      const ng = g[i] + stepCost(world, nx, ny);
      if (ng < g[ni]) {
        g[ni] = ng;
        came[ni] = i;
        open.push({ i: ni, f: ng + h(nx, ny) });
      }
    }
  }
  return null;
}

export function pathTo(world, from, to) {
  return searchPath(world, from, (x, y) => x === to.x && y === to.y, to);
}

// 목표 칸 자체 또는 그 옆(맨해튼 거리 1)의 통행 가능한 칸까지
export function pathToAdjacent(world, from, to) {
  return searchPath(world, from, (x, y) => Math.abs(x - to.x) + Math.abs(y - to.y) <= 1, to);
}

export function pathToNearest(world, from, predicate) {
  return searchPath(world, from, predicate, null);
}
