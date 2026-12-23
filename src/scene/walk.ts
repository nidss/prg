import * as THREE from 'three';
import { wx, wz } from './sprite';
import type { Land } from './terrain';

/** Where the player can walk: a grid of 10 px cells over the map. All coordinates here are map pixels. */
const CELL = 10;

export interface Block { img: CanvasImageSource & { width: number; height: number }; x: number; y: number; w: number; h: number; id: string; flip: boolean }
/** Centre, length and direction in degrees (0 runs left to right, 90 runs up and down). */
export interface Bridge { x: number; y: number; len: number; deg: number }
export interface Point { x: number; y: number }

export const BRIDGE_W = 46;
const ARCH = 0.15;

/** How much of a picture, from its foot up, stands in the way. The rest is height, so she can walk behind it. */
const FOOT: [RegExp, number][] = [
  [/(cloud|birds|boat|balloon|skycastle|label)/, 0],
  [/(tree|palm)/, 0.1],
  [/(bush|grove|dome)/, 0.2],
  [/(forest|wood|pines|swamp|darkwood)/, 0.36],
  [/(peak|alp|ridge|rocks|cave|perlhill)/, 0.5],
  [/./, 0.34],
];

export class Walk {
  /** 1 where she can stand. */
  readonly free: Uint8Array;
  /** 1 where she can also get to from the start. */
  readonly reach: Uint8Array;
  private gw: number;
  private gh: number;

  constructor(land: Land, blocks: Block[], private bridges: Bridge[], start: Point) {
    const GW = this.gw = land.w, GH = this.gh = land.h;
    this.free = new Uint8Array(GW * GH);
    this.reach = new Uint8Array(GW * GH);
    const c = document.createElement('canvas');
    c.width = GW; c.height = GH;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    for (const b of blocks) {
      const p = FOOT.find(([r]) => r.test(b.id))![1];
      if (!p) continue;
      g.setTransform(b.flip ? -1 : 1, 0, 0, 1, (b.x + (b.flip ? b.w : 0)) / CELL, (b.y + b.h * (1 - p)) / CELL);
      g.drawImage(b.img, 0, b.img.height * (1 - p), b.img.width, b.img.height * p, 0, 0, b.w / CELL, (b.h * p) / CELL);
    }
    const solid = g.getImageData(0, 0, GW, GH).data;
    const bad = (x: number, y: number) => land.get('water', x, y) > 0.35 || land.get('lava', x, y) > 0.35 || solid[(y * GW + x) * 4 + 3] > 110;
    for (let y = 3; y < GH - 2; y++) for (let x = 2; x < GW - 2; x++) {
      const near = bad(x, y) || bad(x - 1, y) || bad(x + 1, y) || bad(x, y - 1) || bad(x, y + 1);
      if (!near || this.on(x * CELL + 5, y * CELL + 5, 6)) this.free[y * GW + x] = 1;
    }
    const s = this.nearest(start, this.free), todo = [this.at(s.x, s.y)];
    this.reach[todo[0]] = 1;
    while (todo.length) {
      const i = todo.pop()!;
      for (const j of [i - 1, i + 1, i - GW, i + GW]) if (this.free[j] && !this.reach[j]) { this.reach[j] = 1; todo.push(j); }
    }
  }

  private at(x: number, y: number) {
    return Math.min(this.gh - 1, Math.max(0, Math.floor(y / CELL))) * this.gw + Math.min(this.gw - 1, Math.max(0, Math.floor(x / CELL)));
  }
  ok(x: number, y: number) { return this.reach[this.at(x, y)] === 1; }

  private on(x: number, y: number, inset = 0): Bridge | undefined {
    return this.bridges.find((b) => { const [u, v] = this.local(b, x, y); return Math.abs(u) <= b.len / 2 + inset && Math.abs(v) <= BRIDGE_W / 2 - inset; });
  }
  private local(b: Bridge, x: number, y: number) {
    const a = (b.deg * Math.PI) / 180, dx = x - b.x, dy = y - b.y;
    return [dx * Math.cos(a) + dy * Math.sin(a), dy * Math.cos(a) - dx * Math.sin(a)];
  }
  /** Height of the bridge deck under a point, or 0 on open ground. */
  deck(x: number, y: number) {
    const b = this.on(x, y);
    return b ? 0.04 + ARCH * (1 - ((2 * this.local(b, x, y)[0]) / b.len) ** 2) : 0;
  }

  /** Closest cell she can use. `from` keeps the answer at or below a line, in front of a town for example. */
  nearest(p: Point, cells = this.reach, from = 0): Point {
    let best = Infinity, r: Point = p;
    for (let y = 0; y < this.gh; y++) for (let x = 0; x < this.gw; x++) {
      if (!cells[y * this.gw + x]) continue;
      const cx = x * CELL + 5, cy = y * CELL + 5, d = (cx - p.x) ** 2 + (cy - p.y) ** 2;
      if (cy >= from && d < best) { best = d; r = { x: cx, y: cy }; }
    }
    return r;
  }

  private clear(a: Point, b: Point) {
    const n = Math.ceil(Math.hypot(b.x - a.x, b.y - a.y) / 3);
    for (let i = 0; i <= n; i++) if (!this.ok(a.x + ((b.x - a.x) * i) / n, a.y + ((b.y - a.y) * i) / n)) return false;
    return true;
  }

  /** Shortest way round everything in between, as a few straight legs. Empty when there is none. */
  path(from: Point, to: Point): Point[] {
    if (!this.ok(to.x, to.y)) to = this.nearest(to);
    if (this.clear(from, to)) return [to];
    const a = this.nearest(from), start = this.at(a.x, a.y), end = this.at(to.x, to.y);
    const cost = new Float32Array(this.gw * this.gh).fill(Infinity), prev = new Int32Array(this.gw * this.gh).fill(-1);
    const ex = end % this.gw, ey = Math.floor(end / this.gw);
    const buckets: number[][] = []; // open cells by estimated length, in tenths of a cell
    const push = (i: number, c: number) => {
      const f = Math.floor((c + Math.hypot((i % this.gw) - ex, Math.floor(i / this.gw) - ey)) * 10);
      (buckets[f] ??= []).push(i);
    };
    cost[start] = 0; push(start, 0);
    for (let f = 0; f < buckets.length && prev[end] < 0; f++) {
      const open = buckets[f];
      while (open?.length) {
        const i = open.pop()!;
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          const j = i + dy * this.gw + dx;
          if (j === i || !this.reach[j] || !this.reach[i + dx] || !this.reach[i + dy * this.gw]) continue;
          const c = cost[i] + (dx && dy ? Math.SQRT2 : 1);
          if (c < cost[j] - 1e-4) { cost[j] = c; prev[j] = i; push(j, c); }
        }
      }
    }
    if (prev[end] < 0) return [];
    const cells: Point[] = [to];
    for (let i = prev[end]; i >= 0 && i !== start; i = prev[i]) cells.push({ x: (i % this.gw) * CELL + 5, y: Math.floor(i / this.gw) * CELL + 5 });
    cells.push(from);
    cells.reverse();
    const out: Point[] = [];
    for (let i = 0; i < cells.length - 1;) {
      let j = cells.length - 1;
      while (j > i + 1 && !this.clear(cells[i], cells[j])) j--;
      out.push(cells[(i = j)]);
    }
    return out;
  }
}

let planks: THREE.CanvasTexture | null = null;
function plankTexture() {
  if (planks) return planks;
  const c = document.createElement('canvas');
  c.width = 256; c.height = 160;
  const g = c.getContext('2d')!;
  for (let i = 0; i < 10; i++) {
    const x = i * 25.6;
    g.fillStyle = '#5b3519'; g.fillRect(x, 10, 25.6, 140);
    g.fillStyle = ['#c08a4e', '#b27c42', '#c99558'][i % 3]; g.fillRect(x + 1.5, 12 + (i % 2) * 3, 22.6, 134);
    g.fillStyle = '#0000001f'; g.fillRect(x + 8, 40 + (i % 4) * 14, 3, 50);
  }
  for (const y of [14, 132]) { g.fillStyle = '#6d4020'; g.fillRect(0, y, 256, 15); g.fillStyle = '#9a6233'; g.fillRect(0, y, 256, 6); }
  planks = new THREE.CanvasTexture(c);
  planks.colorSpace = THREE.SRGBColorSpace;
  planks.anisotropy = 4;
  return planks;
}

/** An arched plank deck with its shadow on the water. */
export function bridgeMesh(b: Bridge) {
  const group = new THREE.Group(), a = (b.deg * Math.PI) / 180;
  for (const shade of [true, false]) {
    const geo = new THREE.PlaneGeometry(1, 1, 12, 1), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const u = p.getX(i) * b.len, v = -p.getY(i) * BRIDGE_W, lift = shade ? 0.012 : 0.04 + ARCH * (1 - (2 * p.getX(i)) ** 2);
      p.setXYZ(i, wx(b.x + u * Math.cos(a) - v * Math.sin(a)) + (shade ? 0.09 : 0), lift, wz(b.y + u * Math.sin(a) + v * Math.cos(a)) + (shade ? 0.07 : 0));
    }
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
      ...(shade ? { color: 0x2a1a33, opacity: 0.35 } : { map: plankTexture() }), transparent: true, depthTest: false, side: THREE.DoubleSide,
    }));
    m.renderOrder = shade ? 12 : 50;
    m.frustumCulled = false;
    group.add(m);
  }
  return group;
}
