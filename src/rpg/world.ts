import * as THREE from 'three';
import { kit, paint, shape, time } from './models';
import { ZONES, type Zone } from './zones';

// The land: x runs west to east, z runs north (minus) to south (plus). One unit is about a metre.
export const X = 82, Z0 = -126, Z1 = 88;
const PX = 115, PZ0 = -160, PZ1 = 122;             // the ground goes on past the edge you can reach
export const TOWN = { x: 36, z0: 18, z1: 82 };
export const ARENA = { x: 0, z: -102, r: 17 };
export const PORTAL = { x: -27, z: 50 };
/** The town whose land is loaded. */
export let zone: Zone = ZONES[0];
export const FOUNTAIN = { x: 0, z: 50 };
const WATER = -0.75;

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const hash = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
function noise(x: number, y: number) {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return (hash(i, j) * (1 - a) + hash(i + 1, j) * a) * (1 - b) + (hash(i, j + 1) * (1 - a) + hash(i + 1, j + 1) * a) * b;
}
const fbm = (x: number, y: number) => noise(x, y) * 0.6 + noise(x * 2.1 + 7, y * 2.1) * 0.28 + noise(x * 4.3, y * 4.3 + 3) * 0.12;
export function random(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }

const riverZ = (x: number) => { const r = zone.river!, a = r.amp * zone.bend; return r.z + Math.sin(x * 0.05) * 7 * a + Math.sin(x * 0.12 + 1) * 1.4; };
const roadX = (z: number) => zone.bend * (z > -20 ? 6 * Math.sin(((z - 18) / 38) * Math.PI * 2) * smooth(18, 10, z) * smooth(-20, -12, z) : 9 * Math.sin(((z + 36) / 48) * Math.PI * 2) * smooth(-34, -44, z) * smooth(-88, -78, z)) + ARENA.x * smooth(-46, -82, z);
let bridge = 0;

/** How far a point is from the nearest path. */
function road(x: number, z: number) {
  let d = 99;
  if (z < 20 && z > ARENA.z + 2) d = Math.abs(x - roadX(z));
  if (Math.abs(x) < 48) d = Math.min(d, Math.abs(z - (-62 + Math.sin(x * 0.09) * 4 * zone.bend)) + Math.max(0, Math.abs(x) - 44));
  if (Math.abs(x) < 44) d = Math.min(d, Math.abs(z - (2 + Math.sin(x * 0.1) * 5 * zone.bend)) + Math.max(0, Math.abs(x) - 40));
  return d;
}
const townD = (x: number, z: number) => Math.hypot(Math.max(0, Math.abs(x) - TOWN.x), Math.max(0, TOWN.z0 - z, z - TOWN.z1));
const arenaD = (x: number, z: number) => Math.hypot(x - ARENA.x, z - ARENA.z);
/** Distance to the nearest water: river, pond or sea. Below zero is in it. */
function shore(x: number, z: number) {
  let d = zone.river ? Math.abs(z - riverZ(x)) - 4.4 : 99;
  for (const [a, b, r] of zone.ponds) if (r) d = Math.min(d, Math.hypot(x - a, z - b) + (noise(x * 0.3, z * 0.3) - 0.5) * 2.4 - r);
  if (zone.coast) d = Math.min(d, zone.coast + Math.sin(z * 0.07) * 4 + Math.sin(z * 0.19) * 1.5 - x);
  return d;
}
/** How far inside the land you can walk on; the sea side has no cliffs. */
const inside = (x: number, z: number) => Math.min(zone.coast ? X + x : X - Math.abs(x), z - Z0, Z1 - z);

function ground(x: number, z: number) {
  const w = shore(x, z), edge = inside(x, z);
  let h = (fbm(x * 0.045 + 3 + zone.seed - 77, z * 0.045) - 0.42) * zone.hills;
  if (zone.steps) { const k = h / zone.steps, i = Math.floor(k); h = (i + smooth(0.35, 0.65, k - i)) * zone.steps; }
  h *= smooth(0, 12, townD(x, z)) * smooth(2, 9, road(x, z)) * smooth(0.6, 10.6, w) * smooth(ARENA.r + 1, ARENA.r + 9, arenaD(x, z));
  h += smooth(4, -14, edge) * (7 + 9 * fbm(x * 0.08, z * 0.08)) * smooth(-1.4, 4.6, w);
  return h - smooth(1.8, -1.8, w) * 2.3;
}
/** Height to stand at, which on the bridge is its deck. */
export function height(x: number, z: number) {
  const b = Math.abs(z - bridge);
  if (zone.river && Math.abs(x) < 2.2 && b < 6.1) return Math.max(ground(x, z), 1.3 * 1.15 * (1 - (b / 6) ** 2) + 0.14);
  return ground(x, z);
}

// --- what blocks the way ----------------------------------------------------------------------------
const CELL = 0.5, W = Math.round((X * 2) / CELL), H = Math.round((Z1 - Z0) / CELL);
const solid = new Uint8Array(W * H), tall = new Float32Array(W * H);
const cell = (x: number, z: number) => { const i = Math.floor((x + X) / CELL), j = Math.floor((z - Z0) / CELL); return i < 0 || j < 0 || i >= W || j >= H ? -1 : j * W + i; };
export const blocked = (x: number, z: number) => { const c = cell(x, z); return c < 0 || solid[c] === 1; };
/** How high the building at a point is, for keeping the camera out of walls. */
export const wallAt = (x: number, z: number) => { const c = cell(x, z); return c < 0 ? 0 : tall[c]; };
function stamp(x: number, z: number, w: number, d: number, rot: number, high: number, pad = 0.38) {
  const r = Math.hypot(w, d) / 2 + pad, c = Math.cos(rot), s = Math.sin(rot);
  for (let a = x - r; a <= x + r; a += CELL) for (let b = z - r; b <= z + r; b += CELL) {
    const k = cell(a, b); if (k < 0) continue;
    const px = -X + (Math.floor((a + X) / CELL) + 0.5) * CELL - x, pz = Z0 + (Math.floor((b - Z0) / CELL) + 0.5) * CELL - z;
    const u = Math.abs(px * c - pz * s), v = Math.abs(px * s + pz * c);
    if (w === d && rot === 0 ? Math.hypot(px, pz) < w / 2 + pad : u < w / 2 + pad && v < d / 2 + pad) solid[k] = 1;
    if (high && u < w / 2 && v < d / 2) tall[k] = Math.max(tall[k], high);
  }
}

/** Step towards a direction, sliding along whatever is in the way. */
export function slide(p: THREE.Vector3, dx: number, dz: number) {
  for (const a of [0, 0.5, -0.5, 1, -1, 1.4, -1.4]) {
    const c = Math.cos(a), s = Math.sin(a), k = a ? c * 0.9 + 0.1 : 1, x = p.x + (dx * c - dz * s) * k, z = p.z + (dx * s + dz * c) * k;
    if (!blocked(x, z)) { p.x = x; p.z = z; return true; }
  }
  return false;
}
const clear = (ax: number, az: number, bx: number, bz: number) => {
  const n = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.35);
  for (let i = 1; i <= n; i++) if (blocked(ax + (bx - ax) * i / n, az + (bz - az) * i / n)) return false;
  return true;
};

const cost = new Float32Array(W * H), from = new Int32Array(W * H), mark = new Uint32Array(W * H);
let visit = 0;
/** Shortest way between two points around obstacles, as corners to walk to. Empty when there is none. */
export function route(ax: number, az: number, bx: number, bz: number): [number, number][] {
  if (blocked(bx, bz)) {                        // aim for the nearest open spot instead
    let best: [number, number] | null = null;
    for (let r = 0.5; r < 6 && !best; r += 0.5) for (let a = 0; a < 6.28; a += 0.4) { const x = bx + Math.cos(a) * r, z = bz + Math.sin(a) * r; if (!blocked(x, z) && (!best || Math.hypot(x - ax, z - az) < Math.hypot(best[0] - ax, best[1] - az))) best = [x, z]; }
    if (!best) return [];
    [bx, bz] = best;
  }
  if (clear(ax, az, bx, bz)) return [[bx, bz]];
  const start = cell(ax, az), goal = cell(bx, bz);
  if (start < 0) return [];
  visit++;
  const gx = goal % W, gz = Math.floor(goal / W), guess = (c: number) => { const dx = Math.abs((c % W) - gx), dz = Math.abs(Math.floor(c / W) - gz); return Math.max(dx, dz) + 0.414 * Math.min(dx, dz); };
  const heap: [number, number][] = [[guess(start), start]];
  const push = (f: number, c: number) => { let i = heap.length; heap.push([f, c]); while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
  const pop = () => { const top = heap[0], last = heap.pop()!; if (heap.length) { heap[0] = last; for (let i = 0;;) { let m = i; const l = 2 * i + 1; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (l + 1 < heap.length && heap[l + 1][0] < heap[m][0]) m = l + 1; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top[1]; };
  cost[start] = 0; mark[start] = visit; from[start] = -1;
  while (heap.length) {
    const c = pop();
    if (c === goal) {
      const pts: [number, number][] = [];
      for (let k = c; k !== start; k = from[k]) pts.push([-X + ((k % W) + 0.5) * CELL, Z0 + (Math.floor(k / W) + 0.5) * CELL]);
      pts.reverse();
      const out: [number, number][] = [];
      let x = ax, z = az;
      for (let i = 0; i < pts.length;) { let j = Math.min(pts.length - 1, i + 60); while (j > i && !clear(x, z, ...pts[j])) j--; out.push(pts[j]); [x, z] = pts[j]; i = j + 1; }
      return out;
    }
    const cx = c % W, cz = Math.floor(c / W);
    for (let dx = -1; dx < 2; dx++) for (let dz = -1; dz < 2; dz++) {
      const nx = cx + dx, nz = cz + dz; if ((!dx && !dz) || nx < 0 || nz < 0 || nx >= W || nz >= H) continue;
      const n = nz * W + nx; if (solid[n] || (dx && dz && (solid[cz * W + nx] || solid[nz * W + cx]))) continue;
      const g = cost[c] + (dx && dz ? 1.414 : 1);
      if (mark[n] !== visit || g < cost[n]) { mark[n] = visit; cost[n] = g; from[n] = c; push(g + guess(n), n); }
    }
  }
  return [];
}

// --- placing things -----------------------------------------------------------------------------------
interface Spot { x: number; z: number; r: number; s: number; y?: number }
let spots: Record<string, Spot[]> = {};
function put(name: string, x: number, z: number, r = 0, s = 1, y?: number) { (spots[name] ??= []).push({ x, z, r, s, y }); }
const building = (name: string, x: number, z: number, r: number, w: number, d: number, high: number) => { put(name, x, z, r); stamp(x, z, w, d, r, high); };
const { PI } = Math;

/** Turn a front towards a point. */
const facing = (x: number, z: number, tx: number, tz: number) => Math.atan2(tx - x, tz - z);
function homes(): [string, number, number, number][] {
  if (zone.plan === 'ring') {
    const kinds = ['house_a', 'house_b', 'house_c', 'house_b', 'house_a', 'house_b', 'house_a', 'house_c'], out: [string, number, number, number][] = [];
    [32, 62, 118, 148, 212, 242, 298, 328].forEach((d, i) => { const a = d / 180 * PI, x = Math.cos(a) * 19.5, z = 50 + Math.sin(a) * 19.5; out.push([kinds[i], x, z, facing(x, z, 0, 50)]); });
    [[28, 27], [-28, 27], [28, 73], [-28, 73], [31, 39], [31, 61], [-31, 37], [-31, 63]].forEach(([x, z], i) => out.push([kinds[(i + 1) % 8], x, z, facing(x, z, 0, 50)]));
    return out;
  }
  if (zone.plan === 'street') {
    const out: [string, number, number, number][] = [];
    [-30, -21.5, -13, 13, 21.5, 30].forEach((x, i) => { out.push([['house_b', 'house_a', 'house_c', 'house_a', 'house_b', 'house_a'][i], x, 28, 0], [['house_a', 'house_c', 'house_b', 'house_b', 'house_a', 'house_c'][i], x, 71.5, PI]); });
    out.push(['house_a', 30, 44, -PI / 2], ['house_b', 30, 55, -PI / 2], ['house_c', 22, 57, PI], ['house_b', -19, 58, PI]);
    return out;
  }
  return ([['house_a', -17, 27, 1], ['house_b', -17, 35.5, 1], ['house_c', -18.5, 61, 1], ['house_b', -17, 70, 1], ['house_c', 17, 35, -1], ['house_a', 17, 26.5, -1], ['house_b', 18, 61, -1], ['house_a', 17, 70, -1],
    ['house_b', -29, 28, 1], ['house_a', -29, 37, 1], ['house_c', -29, 64, 1], ['house_a', -29, 73, 1], ['house_a', 29, 28, -1], ['house_c', 29, 37.5, -1], ['house_a', 29, 63, -1], ['house_b', 29, 72, -1]] as const).map(([n, x, z, s]) => [n, x, z, s * PI / 2]);
}
/** How sure it is that a point in town is a street, 0 to 1. */
function street(x: number, z: number) {
  let p = Math.max(smooth(4.6, 4.1, Math.abs(x)) * smooth(68, 67, z), smooth(12.5, 12, Math.hypot(x, z - 50)), smooth(2.7, 2.2, Math.abs(z - 50)) * smooth(30, 29, Math.abs(x)));
  if (zone.plan === 'square') p = Math.max(p, smooth(1.6, 1.2, Math.abs(Math.abs(x) - 23.3)) * smooth(26, 27, z) * smooth(75, 74, z));
  if (zone.plan === 'ring') p = Math.max(p, smooth(1.5, 1.1, Math.abs(Math.hypot(x, z - 50) - 24.6)) * smooth(74, 72, z));
  if (zone.plan === 'street') p = Math.max(p, smooth(1.9, 1.5, Math.abs(z - 34)) * smooth(33, 32, Math.abs(x)), smooth(1.9, 1.5, Math.abs(z - 65)) * smooth(33, 32, Math.abs(x)));
  return p;
}

function layout() {
  spots = {}; solid.fill(0); tall.fill(0);
  const rnd = random(zone.seed), free = (x: number, z: number, d: number) => { for (let a = -d; a <= d; a += CELL) for (let b = -d; b <= d; b += CELL) if (blocked(x + a, z + b)) return false; return true; };
  // water, bridge sides and the steep edge
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const x = -X + (i + 0.5) * CELL, z = Z0 + (j + 0.5) * CELL, b = zone.river ? Math.abs(z - bridge) : 99;
    const deck = Math.abs(x) < 1.75 && b < 7;
    if (shore(x, z) < 0.5 && !deck) solid[j * W + i] = 1;
    if (b < 6.6 && Math.abs(x) > 1.75 && Math.abs(x) < 2.7) solid[j * W + i] = 1;
    if (inside(x, z) < 1.5) solid[j * W + i] = 1;
  }
  if (zone.river) put('bridge', 0, bridge, PI / 2, 1, 0);
  // walls
  const { x: tx, z0, z1 } = TOWN;
  building('gate', 0, z0, 0, 0, 0, 0);
  for (const s of [-1, 1]) stamp(s * 3.6, z0, 2.4, 2.4, 0.0001, 6.5);
  for (let x = 8; x <= 32; x += 8) for (const s of [-1, 1]) building('wall', s * x, z0, 0, 8, 1, 3.8);
  for (let x = -32; x <= 32; x += 8) building('wall', x, z1, 0, 8, 1, 3.8);
  for (let z = z0 + 4; z < z1; z += 8) for (const s of [-1, 1]) building('wall', s * tx, z, PI / 2, 8, 1, 3.8);
  for (const s of [-1, 1]) for (const z of [z0, z1, (z0 + z1) / 2]) building('turret', s * tx, z, 0, 3.7, 3.7, 7);
  // the town
  building('hall', 0, 73, PI, 11, 7.6, 9);
  building('fountain', FOUNTAIN.x, FOUNTAIN.z, 0, 5, 5, 0); stamp(FOUNTAIN.x, FOUNTAIN.z, 2, 2, 0, 4.4);
  for (const [n, x, z, r] of homes()) building(n, x, z, r, n === 'house_c' ? 4.9 : 4.2, n === 'house_b' ? 4 : 3.8, n === 'house_b' ? 6 : 4.4);
  building('stall_red', -9.5, 41.5, 0.5, 2.7, 1.8, 0); building('stall_blue', 9.5, 41.5, -0.5, 2.7, 1.8, 0); building('stall_red', 10.5, 58, PI + 0.6, 2.7, 1.8, 0); building('stall_blue', -10.5, 58, PI - 0.6, 2.7, 1.8, 0);
  building('board', 6.2, 25, -PI / 2, 2.4, 0.5, 0); building('signpost', 4.6, 13.5, PI, 0.4, 0.4, 0); building('signpost', 4.2, -37, 0.3, 0.4, 0.4, 0);
  building('portal', PORTAL.x, PORTAL.z, PI / 2, 4.2, 4.2, 0);
  for (const z of [23, 31, 39, 62]) for (const s of [-1, 1]) building('lamp', s * 4.9, z, s > 0 ? PI : 0, 0.3, 0.3, 0);
  for (const [x, z] of [[22, 47], [22, 53], [-19, 47], [-19, 53]] as const) building('lamp', x, z, z > 50 ? PI / 2 : -PI / 2, 0.3, 0.3, 0);
  for (const a of [0.8, 2.35, 3.93, 5.5]) building('bench', Math.cos(a) * 5.6, 50 + Math.sin(a) * 5.6, -a - PI / 2 + PI, 1.7, 0.5, 0);
  for (const [n, x, z, r] of [['crate', 12.8, 31, 0.2], ['crate', 13.4, 30.1, 0.8], ['barrel', 12.6, 29.7, 0], ['barrel', -13.4, 31.2, 0], ['crate', -13.2, 30, 0.4], ['barrel', 7.2, 40.2, 0], ['crate', -7, 40, 0.5], ['barrel', 13, 65.6, 0], ['crate', -13.4, 65.5, 0.3], ['barrel', 25, 32.6, 0], ['crate', -25, 32.5, 0.9]] as const) if (free(x, z, 0.5)) building(n, x, z, r, 0.8, 0.8, 0);
  for (const [x, z] of [[-11, 50], [11.5, 50], [-24, 43], [24, 43], [-23, 57], [23.5, 57], [-33, 55], [33, 46], [-33, 45], [33, 55], [-22, 78], [22, 78], [-11, 24], [11, 23]]) { const s = 0.8 + rnd() * 0.4; if (free(x, z, 1.3) && street(x, z) < 0.1) { put('tree_c', x, z, rnd() * 6, s); stamp(x, z, 0.7, 0.7, 0, 0); } }
  for (let i = 0; i < 90; i++) { const x = (rnd() * 2 - 1) * 33, z = 21 + rnd() * 58; if (Math.abs(x) > 6 && Math.abs(z - 50) > 4 && street(x, z) < 0.1 && free(x, z, 0.6)) { const n = i % 5 === 0 || rnd() > zone.blooms ? zone.small[i % 2] : ['bush', 'flower_a', 'flower_b', 'flower_c', 'flower_b'][i % 5]; put(n, x, z, rnd() * 6, n === 'bush' ? 0.8 + rnd() * 0.4 : 1.2); } }
  // ruins around the boss
  for (let i = 0; i < 12; i++) { const a = (i / 12) * PI * 2 + 0.26; if (Math.sin(a) > 0.9) continue; building(i % 3 === 1 ? 'pillar_broken' : 'pillar', ARENA.x + Math.cos(a) * ARENA.r, ARENA.z + Math.sin(a) * ARENA.r, a, 1.5, 1.5, 0); }
  building('arch', ARENA.x, ARENA.z + ARENA.r + 1, 0, 0, 0, 0);
  for (const s of [-1, 1]) stamp(ARENA.x + s * 2.2, ARENA.z + ARENA.r + 1, 1.4, 1.4, 0, 0);
  for (let i = 0; i < 14; i++) { const a = rnd() * PI * 2, r = ARENA.r + 2 + rnd() * 5, x = ARENA.x + Math.cos(a) * r, z = ARENA.z + Math.sin(a) * r; if (free(x, z, 0.8) && road(x, z) > 3) { const s = 0.8 + rnd() * 0.9; put('crystal', x, z, rnd() * 6, s); stamp(x, z, s, s, 0, 0); } }
  // cliffs along the edge
  for (let t = 0; t < 1; t += 1 / 84) {
    const w = X * 2 + 6, h = Z1 - Z0 + 6, l = t * 2 * (w + h);
    const [x, z] = l < w ? [-X - 3 + l, Z0 - 3] : l < w + h ? [X + 3, Z0 - 3 + l - w] : l < 2 * w + h ? [X + 3 - (l - w - h), Z1 + 3] : [-X - 3, Z1 + 3 - (l - 2 * w - h)];
    if (shore(x, z) < 3.6) continue;
    const s = 0.8 + rnd() * 0.8; put('cliff', x + (rnd() - 0.5) * 3, z + (rnd() - 0.5) * 3, rnd() * 6.28, s, ground(x, z) - 1.6 * s);
    if (rnd() < 0.7) { const k = 7 + rnd() * 12, a = Math.atan2(z - (Z0 + Z1) / 2, x); put('pine', x + Math.cos(a) * k, z + Math.sin(a) * k, rnd() * 6, 1.3 + rnd()); }
  }
  for (const e of zone.extras) {
    for (let i = 0, n = 0; i < 900 && n < e.n; i++) {
      const x = (rnd() * 2 - 1) * (X + (zone.coast ? 20 : -6)), z = Z0 + 8 + rnd() * (Z1 - Z0 - 14), w = shore(x, z), s = 0.85 + rnd() * 0.4;
      if (e.at === 'water') { if (w > -1.6 || (e.name === 'boat' && w > -3.4) || (zone.river && Math.abs(x) < 6 && Math.abs(z - bridge) < 9)) continue; put(e.name, x, z, rnd() * 6, e.name === 'boat' ? s * 1.2 : s, WATER + 0.03); n++; continue; }
      if (townD(x, z) < 5 || arenaD(x, z) < ARENA.r + 6 || w < 4 || road(x, z) < 3 + e.size || Math.abs(ground(x, z)) > 2.2 || !free(x, z, e.size * 0.7 + 0.6)) continue;
      put(e.name, x, z, rnd() * 6, s); stamp(x, z, e.size * s, e.size * s, 0, e.size > 3 ? 3 : 0); n++;
    }
  }
  // woods and meadow
  const some = (a: readonly string[]) => a[Math.floor(rnd() * a.length)];
  for (let i = 0; i < 2600; i++) {
    const x = (rnd() * 2 - 1) * (X - 3), z = Z0 + 3 + rnd() * (Z1 - Z0 - 6), d = road(x, z);
    if (townD(x, z) < 4 || arenaD(x, z) < ARENA.r + 3.5 || shore(x, z) < 2.6) continue;
    const wood = fbm(x * 0.06 + 40 + zone.seed, z * 0.06), k = rnd(), north = z < -34;
    if (d > 4.5 && k < (wood - 0.42) * 1.5 * zone.woods && free(x, z, 1.7)) {
      const n = some(north ? (x < ARENA.x * 0.5 ? zone.west : zone.east) : zone.south), s = 0.95 + rnd() * 0.65;
      put(n, x, z, rnd() * 6.28, s); stamp(x, z, 0.75 * s, 0.75 * s, 0, 0);
    } else if (d > 3 && k > 0.95 && free(x, z, 1.2)) { const s = 0.6 + rnd() * 1.1; put(['rock_a', 'rock_b', 'rock_c'][i % 3], x, z, rnd() * 6, s); stamp(x, z, 1.7 * s, 1.7 * s, 0, 0); }
    else if (d > 2.2 && k > 0.82 && free(x, z, 0.6)) put(zone.small[i % zone.small.length], x, z, rnd() * 6, 0.8 + rnd() * 0.6);
    else if (d > 1.8 && k > 0.82 - 0.22 * zone.blooms && free(x, z, 0.3)) put(['flower_a', 'flower_b', 'flower_c'][Math.floor(noise(x * 0.09, z * 0.09) * 2.99)], x, z, rnd() * 6, 1 + rnd() * 0.7);
  }
  for (let i = 0; i < 26; i++) { const s = i % 2 ? 1 : -1, z = 13 - i * 1.02; if (z > -14) { const x = roadX(z) + s * 3.4; if (i % 4 < 2 && free(x, z, 0.4)) { put('fence', x, z, PI / 2 + 0.15, 1); stamp(x, z, 2.1, 0.15, PI / 2, 0, 0.3); } } }
}

// --- drawing it -------------------------------------------------------------------------------------------
/** Colour of the ground, and in the last value how much of it is paved. */
function soil(x: number, z: number): [number, number, number, number] {
  const L = zone.land, n = fbm(x * 0.12, z * 0.12), f = noise(x * 1.3, z * 1.3), north = smooth(-30, -48, z), west = smooth(12, -14, x), ruin = smooth(ARENA.r + 12, ARENA.r - 2, arenaD(x, z)), v = 0.9 + n * 0.22;
  let c: number[] = L.base.map((b, i) => b + n * L.vary[i]);
  const mix = (o: readonly number[], k: number, m = 1) => { c = c.map((q, i) => q + (o[i] * m - q) * k); };
  mix(L.west, north * west, v); mix(L.east, north * (1 - west) * 0.85, v); mix(L.ruin, ruin * 0.9, v);
  const t = townD(x, z), inTown = t === 0, d = road(x, z) + (f - 0.5) * 1.1;
  mix(L.path, smooth(2.5, 1.6, d) * (inTown ? 0 : 1) * (1 - ruin * 0.4), 1 + f * 0.09);
  const w = shore(x, z); mix(L.bank, smooth(3, 1, w + (f - 0.5) * 1.2)); mix(L.bed, smooth(0, -1.4, w));
  let pave = 0;
  if (inTown || (t < 2 && Math.abs(x) < 4)) pave = street(x, z);
  pave = Math.max(pave, smooth(ARENA.r - 0.5, ARENA.r - 1.5, arenaD(x, z) + (f - 0.5) * 3) * 0.85);
  if (pave) mix(ruin > 0.5 ? L.ruinPave : L.pave, pave);
  mix(L.edge, smooth(2, -8, inside(x, z)) * 0.6);
  return [c[0], c[1], c[2], pave];
}

export let mapPicture: HTMLCanvasElement;
export const toMap = (x: number, z: number): [number, number] => [(x + PX) / (PX * 2), (z - PZ0) / (PZ1 - PZ0)];

function terrain() {
  const w = 1150, h = 1410, data = new Uint8Array(w * h * 4), pic = new ImageData(w >> 1, h >> 1);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const c = soil(-PX + ((i + 0.5) / w) * PX * 2, PZ0 + ((j + 0.5) / h) * (PZ1 - PZ0)), k = (j * w + i) * 4;
    for (let q = 0; q < 4; q++) data[k + q] = clamp(c[q]) * 255;
    if (!(i & 1) && !(j & 1)) { const m = ((j >> 1) * (w >> 1) + (i >> 1)) * 4; for (let q = 0; q < 3; q++) pic.data[m + q] = data[k + q]; pic.data[m + 3] = 255; }
  }
  mapPicture = document.createElement('canvas'); mapPicture.width = w >> 1; mapPicture.height = h >> 1;
  mapPicture.getContext('2d')!.putImageData(pic, 0, 0);
  const tex = new THREE.DataTexture(data, w, h); tex.colorSpace = THREE.SRGBColorSpace; tex.magFilter = THREE.LinearFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true; tex.anisotropy = 4; tex.needsUpdate = true;
  const nx = 190, nz = 234, geo = new THREE.PlaneGeometry(PX * 2, PZ1 - PZ0, nx, nz).rotateX(-PI / 2).translate(0, 0, (PZ0 + PZ1) / 2), p = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, ground(x, z)); uv.setXY(i, ...toMap(x, z)); }
  geo.computeVertexNormals();
  const mat = new THREE.MeshLambertMaterial({ map: tex });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vGround;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGround = position.xz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec2 vGround;
      vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
      float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i).x, h2(i + vec2(1, 0)).x, f.x), mix(h2(i + vec2(0, 1)).x, h2(i + 1.).x, f.x), f.y); }`)
      .replace('#include <map_fragment>', `
      vec4 soil = texture2D(map, vMapUv); vec3 col = soil.rgb;
      float far = smoothstep(26., 60., vViewPosition.z);
      float d = vn(vGround * 3.) * .5 + vn(vGround * 9.) * .5; col *= 1. + (d - .5) * .22 * (1. - far * .6);
      if (soil.a > .02) {
        vec2 g = vGround * 2.1, id = floor(g); float a = 9., b = 9.; vec2 who;
        for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = vec2(x, y), q = o + .5 + (h2(id + o) - .5) * .62 - fract(g); float l = max(abs(q.x), abs(q.y)) * .45 + length(q) * .55; if (l < a) { b = a; a = l; who = id + o; } else if (l < b) b = l; }
        float gap = smoothstep(.03, .13, b - a); vec3 stone = col * (.86 + h2(who).x * .28) * (.93 + .1 * smoothstep(.5, .0, a));
        col = mix(col, mix(col * .62, stone, mix(gap, .85, far)), soil.a);
      }
      diffuseColor.rgb *= col;`);
  };
  const m = new THREE.Mesh(geo, mat); m.receiveShadow = true;
  return m;
}

function water() {
  const w = 230, h = 282, data = new Uint16Array(w * h), half = THREE.DataUtils.toHalfFloat;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) data[j * w + i] = half(Math.max(-20, Math.min(20, shore(-PX + ((i + 0.5) / w) * PX * 2, PZ0 + ((j + 0.5) / h) * (PZ1 - PZ0)))));
  const tex = new THREE.DataTexture(data, w, h, THREE.RedFormat, THREE.HalfFloatType); tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.needsUpdate = true;
  const { kind, deep, shallow, foam } = zone.water, c = (q: string) => { const v = new THREE.Color().setStyle(q, THREE.LinearSRGBColorSpace); return new THREE.Vector3(v.r, v.g, v.b); };
  const mat = new THREE.ShaderMaterial({
    transparent: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), time, bed: { value: tex }, deep: { value: c(deep) }, shallow: { value: c(shallow) }, foam: { value: c(foam) }, kind: { value: ['water', 'lava', 'ice'].indexOf(kind) } }, fog: true,
    vertexShader: `varying vec3 p; varying vec2 at; #include <fog_pars_vertex>
      void main() { p = position; at = uv; vec4 mvPosition = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mvPosition; #include <fog_vertex>
      }`.replace(/; #include/g, ';\n#include'),
    fragmentShader: `uniform float time; uniform sampler2D bed; uniform vec3 deep, shallow, foam; uniform int kind; varying vec3 p; varying vec2 at;
      #include <common>
      #include <fog_pars_fragment>
      vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
      float h(vec2 q) { return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5); }
      float n(vec2 q) { vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
      void main() {
        float s = texture2D(bed, at).r; if (s > 2.6) discard;
        float speed = kind == 1 ? .25 : kind == 2 ? 0. : 1.;
        vec2 q = p.xz * vec2(.7, 1.3) + vec2(time * -1.1 * speed, 0.); float w = n(q) * .6 + n(q * 2.3 + time * .4 * speed) * .4;
        vec3 c; float a = .86;
        if (kind == 1) {                      // lava: a dark crust that cracks open
          float k = abs(n(q * .9 + time * .05) + n(q * 2.1 - time * .04) * .5 - .75); c = mix(foam, deep, smoothstep(0., .1, k)); c = mix(c, shallow, smoothstep(.08, .26, k)); c = mix(c, shallow * .22, smoothstep(.24, .42, k)); c = mix(c, foam, smoothstep(-.7, .2, s + w * .8 - .5) * .8); c = pow(c, vec3(2.2)) * 1.25; a = 1.;
        } else {
          c = mix(deep, shallow, smoothstep(-3.6, .6, s) * .8 + w * .3);
          if (kind == 2) { float k = min(abs(n(p.xz * .55) - .5), abs(n(p.xz * .8 + 9.) - .5)); c = mix(c, foam, smoothstep(.035, .0, k) * .8 + smoothstep(.55, .8, n(p.xz * .3 + 4.)) * .5); a = .96; }
          else c += smoothstep(.70, .74, w) * .22;
          c = mix(c, foam, smoothstep(-.1, .5, s + w * .9 * speed) * .75); c = min(c, vec3(1.));
          c = pow(c, vec3(2.2));
        }
        gl_FragColor = vec4(c, a);
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  });
  const far = zone.coast ? 500 : 0;               // an open sea runs on to the horizon
  const m = new THREE.Mesh(new THREE.PlaneGeometry(PX * 2 + far * 2, PZ1 - PZ0 + far * 2).rotateX(-PI / 2).translate(0, 0, (PZ0 + PZ1) / 2), mat), uv = m.geometry.attributes.uv, q = m.geometry.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, ...toMap(q.getX(i), q.getZ(i)));
  m.position.y = kind === 'ice' ? WATER + 0.2 : WATER; m.renderOrder = 1;
  return m;
}

/** Snow, petals, embers or fireflies that keep drifting around the camera. */
function air() {
  const a = zone.air; if (!a) return null;
  const g = new THREE.BufferGeometry(), pos = new Float32Array(a.n * 3), rnd = random(9); for (let i = 0; i < pos.length; i++) pos[i] = rnd();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const m = new THREE.Points(g, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: a.glow ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: { time, tall: { value: 900 }, eye: { value: new THREE.Vector3() }, one: { value: new THREE.Color(a.color) }, two: { value: new THREE.Color(a.color2) }, move: { value: new THREE.Vector3(a.fall, a.drift, a.size) }, glow: { value: a.glow ? 1 : 0 } },
    vertexShader: `uniform float time, tall, glow; uniform vec3 eye, move, one, two; varying vec4 c; void main() {
      vec3 box = vec3(44., 22., 44.), p = position * box; float r = fract(position.x * 91.7 + position.y * 37.3);
      p.y -= time * move.x * (.7 + r * .6); p.x += time * move.y * .8 + sin(time * (.6 + r) + r * 40.) * .9; p.z += cos(time * (.5 + r * .7) + r * 90.) * .9;
      p = mod(p - eye + box * .5, box) - box * .5 + eye; vec4 v = viewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = move.z * (.6 + r * .8) * tall / -v.z;
      c = vec4(mix(one, two, r), smoothstep(22., 14., length(p.xz - eye.xz)) * smoothstep(.6, 2., -v.z) * (glow > .5 ? .55 + .45 * sin(time * (1. + r * 2.) + r * 60.) : .9)); }`,
    fragmentShader: 'varying vec4 c; uniform float glow; void main() { float d = length(gl_PointCoord - .5) * 2.; float a = glow > .5 ? pow(max(0., 1. - d), 1.5) : smoothstep(1., .7, d); if (a < .02) discard; gl_FragColor = vec4(c.rgb, c.a * a); \n#include <colorspace_fragment>\n }',
  }));
  m.frustumCulled = false; m.renderOrder = 4;
  m.onBeforeRender = (r, _s, cam) => { const u = (m.material as THREE.ShaderMaterial).uniforms; u.tall.value = r.domElement.height * 1.1; (u.eye.value as THREE.Vector3).copy(cam.position); };
  return m;
}

function sky() {
  const c = (q: string) => { const v = new THREE.Color().setStyle(q, THREE.LinearSRGBColorSpace); return new THREE.Vector3(v.r, v.g, v.b); };
  const m = new THREE.Mesh(new THREE.SphereGeometry(420, 24, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { low: { value: c(zone.sky.low) }, high: { value: c(zone.sky.high) } },
    vertexShader: 'varying vec3 d; void main() { d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `uniform vec3 low, high; varying vec3 d; void main() { float h = max(0., normalize(d).y); vec3 c = mix(low, high, pow(h, .55)); float s = max(0., dot(normalize(d), normalize(vec3(-.55, .62, .5)))); c += vec3(1., .9, .7) * (pow(s, 600.) * 1.2 + pow(s, 12.) * .22); gl_FragColor = vec4(c, 1.); }`,
  }));
  m.renderOrder = -1;
  return m;
}

const SMALL = /^(flower|grass|mushroom)/, CHUNK = 32;
interface Patch { mesh: THREE.InstancedMesh; x: number; z: number; far: number }

const portalMat = new THREE.ShaderMaterial({
  transparent: true, side: THREE.DoubleSide, uniforms: { time }, vertexShader: 'varying vec2 u; void main() { u = uv - .5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'uniform float time; varying vec2 u; void main() { float r = length(u) * 2., a = atan(u.y, u.x); float s = sin(a * 3. + r * 9. - time * 2.5) * .5 + .5; gl_FragColor = vec4(mix(vec3(.25, .2, .8), vec3(.4, .95, 1.), s * (1. - r * .5)), smoothstep(1., .85, r) * .82); }',
});

export class World {
  readonly group = new THREE.Group();
  private patches: Patch[] = [];
  private clouds = new THREE.Group();
  sky!: THREE.Mesh;

  /** Tear the old land down and build another town's. Its models must be loaded. */
  load(next: Zone) {
    zone = next; ARENA.x = next.ax; bridge = next.river ? riverZ(0) : 0;
    const shared = new Set<unknown>([...Object.values(kit), portalMat]);
    this.group.traverse((o) => {
      if (o instanceof THREE.InstancedMesh) { o.dispose(); (o.material as THREE.Material).dispose(); return; }    // its geometry belongs to the models
      if (!(o instanceof THREE.Mesh || o instanceof THREE.Points)) return;
      if (!shared.has(o.geometry)) o.geometry.dispose();
      const m = o.material as THREE.MeshLambertMaterial & THREE.ShaderMaterial; if (shared.has(m)) return; m.map?.dispose(); (m.uniforms?.bed?.value as THREE.Texture | undefined)?.dispose(); m.dispose();
    });
    this.group.clear(); this.patches = []; this.clouds = new THREE.Group(); this.sky = sky();
    layout();
    const rnd = random(5);
    for (let i = 0; i < 26000 * zone.grass; i++) {
      const x = (rnd() * 2 - 1) * (X + 6), z = Z0 - 4 + rnd() * (Z1 - Z0 + 8);
      if ((townD(x, z) === 0 && street(x, z) > 0) || road(x, z) < 2.6 || shore(x, z) < 2.6 || arenaD(x, z) < ARENA.r + 4 || blocked(x, z) || noise(x * 0.16, z * 0.16) < 0.36) continue;
      put('grass', x, z, rnd() * 6.28, 0.8 + rnd() * 0.9);
    }
    const still = paint(), sway = paint(), blade = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    for (const [m, k] of [[sway, 0.02], [blade, 0.28]] as const) {
      m.onBeforeCompile = (s) => {
        s.uniforms.time = time;
        s.vertexShader = 'uniform float time;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 at = instanceMatrix[3]; float bend = sin(time * 1.6 + at.x * .35 + at.z * .25) + .4 * sin(time * 3.7 + at.x); transformed.x += bend * ${k} * position.y; transformed.z += bend * ${k * 0.6} * position.y;`);
        if (m === blade && zone.blades) { const [a, b] = zone.blades.map((c) => new THREE.Color(c)); s.uniforms.dark = { value: a }; s.uniforms.light = { value: b }; s.vertexShader = 'uniform vec3 dark, light;\n' + s.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb = mix(dark, light, clamp(position.y * 2.4, 0., 1.)) * instanceColor.rgb;'); }
        if (m === blade) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0., 1., 0.);');
      };
      const move = m.onBeforeCompile;
      m.onBeforeCompile = (s, r) => {   // leaves right in front of the camera thin out so you can see past them
        move.call(m, s, r);
        if (m === blade) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);');   // both sides of a blade catch the sun
        s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
          float near = smoothstep(2., 6.5, vViewPosition.z); if (near < 1. && fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(.06711056, .00583715)))) > near * .9 + .06) discard;`);
      };
      m.customProgramCacheKey = () => 'sway' + k + (m === blade && zone.blades ? 'own' : '');
    }
    const mtx = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), tint = new THREE.Color();
    for (const [name, list] of Object.entries(spots)) {
      const geo = shape(zone, name); if (!geo) continue;
      const cells = new Map<string, Spot[]>();
      for (const s of list) { const k = Math.floor(s.x / CHUNK) + ',' + Math.floor(s.z / CHUNK); cells.set(k, [...(cells.get(k) ?? []), s]); }
      for (const part of cells.values()) {
        const mesh = new THREE.InstancedMesh(geo, name === 'grass' ? blade : /^(tree|pine|bush|berry|flower)/.test(name) ? sway : still, part.length);
        let cx = 0, cz = 0;
        part.forEach((s, i) => {
          const y = s.y ?? ground(s.x, s.z) - (/^(tree|pine|rock|bush|berry)/.test(name) ? 0.08 : 0);
          mesh.setMatrixAt(i, mtx.compose(new THREE.Vector3(s.x, y, s.z), q.setFromAxisAngle(up, s.r), new THREE.Vector3(s.s, name === 'bridge' ? 1.3 : s.s, s.s)));
          if (/^(tree|pine|bush|grass)/.test(name)) { const v = 0.88 + hash(s.x, s.z) * 0.2; mesh.setColorAt(i, tint.setRGB(v * (0.95 + hash(s.z, s.x) * 0.12), v, v * 0.96)); }
          cx += s.x / part.length; cz += s.z / part.length;
        });
        mesh.castShadow = !SMALL.test(name); mesh.receiveShadow = true;
        mesh.computeBoundingSphere();
        this.patches.push({ mesh, x: cx, z: cz, far: name === 'grass' ? 58 : SMALL.test(name) ? 66 : 1e9 });
        this.group.add(mesh);
      }
    }
    const portal = new THREE.Mesh(new THREE.CircleGeometry(1.55, 32), portalMat), motes = air();
    portal.position.set(PORTAL.x, 2.35, PORTAL.z); portal.rotation.y = PI / 2;
    for (let i = 0; i < 16; i++) { const c = new THREE.Mesh(kit.cloud, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, transparent: true, opacity: 0.93 })); c.position.set((rnd() * 2 - 1) * 260, 62 + rnd() * 34, (rnd() * 2 - 1) * 280); c.scale.setScalar(4 + rnd() * 5); c.rotation.y = rnd() * 0.6; this.clouds.add(c); }
    this.group.add(terrain(), water(), this.sky, portal, this.clouds); if (motes) this.group.add(motes);
    this.drawMap();
  }

  /** Roofs, trees and walls on the map picture. */
  private drawMap() {
    const g = mapPicture.getContext('2d')!, w = mapPicture.width, h = mapPicture.height, k = w / (PX * 2);
    const box = (s: Spot, a: number, b: number, c: string) => { const [u, v] = toMap(s.x, s.z); g.save(); g.translate(u * w, v * h); g.rotate(-s.r); g.fillStyle = c; g.strokeStyle = '#0006'; g.lineWidth = 0.7; g.fillRect(-a * k / 2, -b * k / 2, a * k, b * k); g.strokeRect(-a * k / 2, -b * k / 2, a * k, b * k); g.restore(); };
    const { kind, shallow, deep } = zone.water; g.fillStyle = kind === 'lava' ? deep : shallow; for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) if (shore(-PX + ((i + 0.5) / w) * PX * 2, PZ0 + ((j + 0.5) / h) * (PZ1 - PZ0)) < 0) g.fillRect(i, j, 1, 1);
    const dye = (n: string) => {                 // the average colour of the upper half of a model
      const q = shape(zone, n); if (!q) return '#999'; q.computeBoundingBox(); const { min, max } = q.boundingBox!, p = q.attributes.position, v = q.attributes.color, sum = [0, 0, 0]; let k = 0;
      for (let i = 0; i < p.count; i++) if (p.getY(i) > min.y + (max.y - min.y) * 0.55) { sum[0] += v.getX(i); sum[1] += v.getY(i); sum[2] += v.getZ(i); k++; }
      return '#' + new THREE.Color(sum[0] / k, sum[1] / k, sum[2] / k).getHexString();
    };
    for (const [n, r] of [['tree_a', 1.5], ['tree_b', 1.7], ['tree_c', 1.3], ['tree_d', 1.5], ['pine', 1.4], ['rock_a', 1], ['crystal', 0.9], ['pillar', 0.8], ['tent', 1.8], ['hay', 1.1], ['boat', 1.4]] as const) { if (!spots[n]) continue; const c = dye(n); for (const s of spots[n]) { const [u, v] = toMap(s.x, s.z); g.fillStyle = c; g.beginPath(); g.arc(u * w, v * h, r * k * s.s, 0, 7); g.fill(); } }
    for (const [n, a, b] of [['bridge', 12, 4.4], ['wall', 8, 1.2], ['turret', 3.4, 3.4], ['gate', 9.4, 2.4], ['house_a', 4.6, 4], ['house_b', 4.4, 4.4], ['house_c', 5.2, 4.2], ['hall', 10.6, 7.2], ['fountain', 4, 4]] as const) { if (!spots[n]) continue; const c = dye(n); for (const s of spots[n]) box(s, a, b, c); }
    { const [u, v] = toMap(PORTAL.x, PORTAL.z); g.fillStyle = '#5a48e0'; g.strokeStyle = '#d8f8ff'; g.lineWidth = 1.6; g.beginPath(); g.arc(u * w, v * h, 2.2 * k, 0, 7); g.fill(); g.stroke(); }
  }

  update(dt: number, eye: THREE.Vector3) {
    time.value += dt;
    this.sky.position.copy(eye);
    this.clouds.position.x = ((time.value * 0.6 + 260) % 520) - 260;
    for (const p of this.patches) if (p.far < 1e8) p.mesh.visible = Math.hypot(p.x - eye.x, p.z - eye.z) < p.far;
  }
}
