import * as THREE from 'three';
import palettes from '../data/palettes.json';
import { LANGS, type LangId } from '../data/languages';
import { questsOf, type Quest } from '../data/quests';
import { progress } from '../state';
import { sfx } from '../sfx';
import { drawBadge, starTexture } from './badge';
import { Hero } from './hero';
import { Shadow, Sprite, type Tint, area, calm, clock, mapX, mapY, texture, wx, wz } from './sprite';
import { Land, Terrain } from './terrain';
import { Walk, bridgeMesh, type Bridge, type Point } from './walk';

interface Item { tex: string; x: number; base: number; w: number; h: number; lift: number; kind: string; flip: number; tint?: Tint }
interface MapData { size: number[]; items: Item[]; bridges: Bridge[]; spots: Record<string, number[]>; start: number[]; exit?: number[]; names?: [text: string, x: number, y: number][] }
export type Target = { type: 'town'; id: LangId } | { type: 'quest'; id: string } | { type: 'exit'; id: 0 };
/** x and z are where the player stands to enter the town or talk to the monster. */
interface Spot { target: Target; x: number; z: number; meshes: Sprite[]; hover: number }
interface Monster { q: Quest; x: number; z: number; body: Sprite; shadow: Shadow; badge: Sprite; spot: Spot; dead: boolean; y0: number; hurt: number }

export interface MapEvents { arrive(t: Target): void; hover(t: Target | null): void; near(t: Target | null): void }

export type MapName = 'world' | LangId;
const files = import.meta.glob<MapData>('../data/maps/*.json', { import: 'default' });
const dataOf = (name: MapName) => files[`../data/maps/${name}.json`]();
/** Each town's monsters have their own colours. */
const HIDE: Partial<Record<MapName, Tint>> = {
  java: [25, 1.1, 1.05], kotlin: [150, 0.9, 1], swift: [-35, 1.2, 1.05], php: [240, 0.9, 1.05], perl: [15, 0.45, 0.8],
  python: [70, 0.9, 1], css: [185, 1, 1.05], ruby: [-70, 1.1, 1], vb: [200, 0.4, 0.62],
};
const PLANTS = /(palm|tree|grove|bush)/;
const WOODS = /(forest|wood|pines|swamp|darkwood|obelisk)/;
const WALK = 3.6, RUN = 6.2;
/** Draw order: scenery goes by its foot on the map, these sit above all of it. */
const ORDER = { ghost: 10000, badge: 11000, slash: 19000, spark: 20000 };
const ease = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** The colour change of a sprite tint, for flat colours. */
function shade(hex: string, tint?: Tint) {
  if (!tint) return hex;
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)), a = (tint[0] * Math.PI) / 180, grey = (c[0] + c[1] + c[2]) / 3, n = Math.sqrt(1 / 3);
  const turned = c.map((v, i) => v * Math.cos(a) + n * (c[(i + 2) % 3] - c[(i + 1) % 3]) * Math.sin(a) + grey * (1 - Math.cos(a)));
  return `rgb(${turned.map((v) => Math.round((grey + (v - grey) * tint[1]) * tint[2])).join(' ')})`;
}

/** Starts fetching every picture a map needs, so it is ready by the time the player goes there. */
export async function preload(name: MapName) {
  const data = await dataOf(name).catch(() => null); // load() reports failures
  if (!data) return;
  const urls = new Set([`/assets/${name}/land.webp`, '/assets/ui/clouds.webp', ...data.items.map((i) => `/assets/${i.tex}.webp`)]);
  if (name === 'world') LANGS.forEach((l) => urls.add(`/assets/ui/banner-${l.id}.webp`));
  else ['bone', ...questsOf(name).map((q) => q.sprite)].forEach((m) => urls.add(`/assets/mon/${m}.webp`));
  urls.forEach((u) => texture(u).catch(() => {}));
}

export class MapScene {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(30, 1, 0.1, 200);
  active = true;
  /** Set while a dialog or a fight has the player's attention. */
  paused = false;

  private terrain!: Terrain;
  land!: Land;
  private data!: MapData;
  private hero = new Hero();
  private walk!: Walk;
  private props: { x: number; z: number; r: number; parts: THREE.Object3D[] }[] = [];
  /** Position of the player in the scene, x and z. */
  private pos = new THREE.Vector2();
  private vel = new THREE.Vector2();
  private route: { legs: Point[]; spot: Spot | null; run: boolean } | null = null;
  /** The place she is standing at; it opens again only after she has walked away. */
  private last: Spot | null = null;
  private marker!: THREE.Mesh<THREE.RingGeometry, THREE.MeshBasicMaterial>;
  private spots: Spot[] = [];
  private monsters: Monster[] = [];
  private movers: ((t: number) => void)[] = [];
  private sparks: { m: Sprite; v: THREE.Vector3; life: number }[] = [];
  private sparkTex = [starTexture('#ffc21a'), starTexture('#ff3b1f')];
  private look = new THREE.Vector2();
  private pan = new THREE.Vector2();
  private dist = 24;
  private zoom = 16.5;
  private focus: { id: string; x: number; z: number; dist: number } | null = null;
  private shake = 0;
  private pointer = new THREE.Vector2();
  private sway = new THREE.Vector2();
  private ray = new THREE.Raycaster();
  private hovered: Spot | null = null;
  private close: Spot | null = null;
  private keys = new Set<string>();

  /** `from` is the town she has just left, so she comes back out of its gate. */
  constructor(readonly name: MapName, private events: MapEvents, private from: LangId | null = null) {}

  async load() {
    void preload(this.name);
    const data = this.data = await dataOf(this.name);
    [area.w, area.h] = data.size;
    const [ground, blobs, ...texs] = await Promise.all([
      texture(`/assets/${this.name}/land.webp`), texture('/assets/ui/clouds.webp'), ...data.items.map((i) => texture(`/assets/${i.tex}.webp`)),
    ]);
    this.scene.background = this.sky();
    this.land = new Land(ground.image as HTMLImageElement);
    this.terrain = new Terrain(ground, this.land, this.name);
    this.scene.add(this.terrain, ...data.bridges.map(bridgeMesh));
    this.addCloudSea(blobs);
    data.items.forEach((i, k) => this.addItem(i, texs[k]));

    const blocks = data.items.map((i, k) => ({ img: texs[k].image as HTMLImageElement, id: i.tex, x: i.x, y: i.base - i.h, w: i.w, h: i.h, flip: !!i.flip }));
    const [sx, sy] = data.start;
    this.walk = new Walk(this.land, blocks, data.bridges, { x: sx, y: sy });
    this.scene.add(this.hero);
    this.marker = new THREE.Mesh(new THREE.RingGeometry(0.16, 0.23, 28).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthTest: false }));
    this.marker.renderOrder = 61;
    this.scene.add(this.marker);

    if (this.name === 'world') await this.addTowns();
    else { await this.addMonsters(this.name); this.addExit(); }
    data.names?.forEach((n) => this.addName(...n));

    const home = this.from && this.spots.find((s) => s.target.id === this.from);
    const at = home ? { x: mapX(home.x), y: mapY(home.z) } : this.walk.nearest({ x: sx, y: sy });
    this.last = home || null;
    this.pos.set(wx(at.x), wz(at.y));
    this.look.copy(this.pos);
    if (this.name !== 'world') this.hero.face(0, -1);
    return this;
  }

  // ---- building ------------------------------------------------------------

  private sky() {
    const c = document.createElement('canvas');
    c.width = 4; c.height = 256;
    const g = c.getContext('2d')!, l = g.createLinearGradient(0, 0, 0, 256);
    l.addColorStop(0, '#5fb9ea'); l.addColorStop(0.45, '#a9dcf5'); l.addColorStop(1, '#e6f6fd');
    g.fillStyle = l; g.fillRect(0, 0, 4, 256);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }

  private addCloudSea(tex: THREE.Texture) {
    const nx = Math.ceil(area.w / 1500) + 1, nz = Math.ceil(area.h / 1100) + 1;
    for (let i = 0; i < nx * nz; i++) {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(22, 12).rotateX(-Math.PI / 2 + 0.25),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.9 }),
      );
      const x = ((i % nx) - (nx - 1) / 2) * 17, z = (Math.floor(i / nx) - (nz - 1) / 2) * 12 - 1;
      m.position.set(x, -3.6 - (i % 2) * 0.7, z);
      this.scene.add(m);
      if (!calm) this.movers.push((t) => { m.position.x = x + Math.sin(t * 0.05 + i) * 2.2; });
    }
  }

  private addItem(i: Item, tex: THREE.Texture) {
    const x = wx(i.x + i.w / 2), z = wz(i.base), w = i.w / 100, h = i.h / 100;
    const y = i.kind === 'boat' || i.kind === 'sea' ? 0 : this.terrain.heightAt(x, z);
    if (i.kind === 'label') return this.addLabel(tex, x, y, z, w, h);
    const cloud = i.kind === 'cloud', up = i.lift / 100;
    const sway = PLANTS.test(i.tex) ? 0.035 : WOODS.test(i.tex) ? 0.006 : 0;
    const s = new Sprite(tex, w, h, { sway, order: 100 + i.base + (cloud || i.kind === 'birds' ? 500 : 0), foot: up ? 0 : 0.16, flip: !!i.flip, opacity: cloud ? 0.92 : 1, tint: i.tint });
    s.position.set(x, y + up, z);
    const sh = new Shadow(tex, w, cloud ? h * 0.6 : h, cloud ? 0.12 : i.kind === 'birds' ? 0.1 : 0.27, !!i.flip);
    sh.position.set(x + up * 0.35, y + 0.01, z - up * 0.1);
    this.scene.add(s, sh);
    this.props.push({ x, z, r: Math.max(w, h) + 1.5, parts: [s, sh] });
    if (calm) return;
    const p = Math.random() * 6;
    if (i.kind === 'cloud') this.movers.push((t) => { sh.position.x = s.position.x = x + Math.sin(t * 0.12 + p) * 0.28; s.position.y = y + up + Math.sin(t * 0.5 + p) * 0.04; });
    if (i.kind === 'float' || i.kind === 'balloon') this.movers.push((t) => { s.position.y = y + up + 0.09 + Math.sin(t * 0.9) * 0.09; });
    if (i.kind === 'boat') this.movers.push((t) => { s.rotation.z = Math.sin(t * 1.1) * 0.045; sh.position.x = s.position.x = x + Math.sin(t * 0.17) * 0.22; });
    if (i.kind === 'birds') this.movers.push((t) => {
      const a = t * 0.22 + p;
      s.position.set(x + Math.cos(a) * 0.9, y + up + Math.sin(t * 0.7 + p) * 0.12, z + Math.sin(a) * 0.5);
      s.scale.y = h * (0.86 + 0.18 * Math.abs(Math.sin(t * 6 + p)));
      sh.position.set(s.position.x + 0.3, y + 0.01, s.position.z);
    });
  }

  /** Place names lie flat on the ground. */
  private addLabel(tex: THREE.Texture, x: number, y: number, z: number, w: number, h: number) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h * 1.25).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false }));
    m.position.set(x, y + 0.02, z);
    m.renderOrder = 9;
    this.scene.add(m);
  }

  /** Closest place to stand near a point that she can really get to. */
  private stand(x: number, y: number) {
    const p = this.walk.nearest({ x, y });
    return { x: wx(p.x), z: wz(p.y) };
  }

  private async addTowns() {
    await Promise.all(LANGS.map(async (l) => {
      const tex = await texture(`/assets/ui/banner-${l.id}.webp`);
      const img = tex.image as HTMLImageElement; // stored at twice the map size
      const [tx, ty] = this.data.spots[l.id], base = ty - 76, x = wx(tx), z = wz(base);
      const s = new Sprite(tex, img.width / 200, img.height / 200, { order: 100 + base });
      s.position.set(x, this.terrain.heightAt(x, z) + 0.05, z);
      this.scene.add(s);
      this.spots.push({ target: { type: 'town', id: l.id }, ...this.stand(tx, ty), meshes: [s], hover: 0 });
    }));
  }

  private async addMonsters(lang: LangId) {
    const bone = await texture('/assets/mon/bone.webp');
    await Promise.all(questsOf(lang).map(async (q) => {
      const tex = await texture(`/assets/mon/${q.sprite}.webp`);
      const p = progress(q.id), dead = p.status === 'approve';
      const [mx, my] = this.data.spots[q.no];
      const x = wx(mx), z = wz(my), y0 = this.terrain.heightAt(x, z);
      const body = new Sprite(dead ? bone : tex, dead ? 2.45 : q.w / 100, dead ? 0.8 : q.h / 100, { order: (q.fly ? 400 : 101) + my, flip: q.flip && !dead, tint: dead ? undefined : HIDE[lang] });
      const shadow = new Shadow(tex, q.w / 100, q.h / 100, 0.34, q.flip);
      shadow.visible = !dead;
      const b = drawBadge(q.no, p.status, q.difficulty, p.score);
      const badge = new Sprite(b.tex, b.w, b.h, { order: ORDER.badge + my });
      this.scene.add(body, shadow, badge);
      const spot: Spot = { target: { type: 'quest', id: q.id }, ...this.stand(mx - q.w * 0.3, my + 52), meshes: [body, badge], hover: 0 };
      this.spots.push(spot);
      this.monsters.push({ q, x, z, body, shadow, badge, spot, dead, y0, hurt: 0 });
    }));
  }

  /** A signpost at the end of the road leads back to the world map. */
  private addExit() {
    const c = document.createElement('canvas');
    c.width = 320; c.height = 260;
    const g = c.getContext('2d')!;
    g.lineJoin = 'round'; g.strokeStyle = '#33201a'; g.lineWidth = 8;
    g.fillStyle = '#7a4a2a'; g.beginPath(); g.rect(146, 60, 28, 192); g.fill(); g.stroke();
    g.fillStyle = '#c08a4e'; g.beginPath(); g.moveTo(62, 28); g.lineTo(306, 28); g.lineTo(306, 116); g.lineTo(62, 116); g.lineTo(14, 72); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#33201a'; g.font = '400 38px Chango, Kanit, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('World map', 182, 74, 220);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const [ex, ey] = this.data.exit!, x = wx(ex + 95), z = wz(ey - 12), y = this.terrain.heightAt(x, z);
    const s = new Sprite(tex, 1.35, 1.1, { order: 100 + ey - 12 }), sh = new Shadow(tex, 1.35, 1.1);
    s.position.set(x, y, z); sh.position.set(x, y + 0.01, z);
    this.scene.add(s, sh);
    this.spots.push({ target: { type: 'exit', id: 0 }, ...this.stand(ex, ey), meshes: [s], hover: 0 });
  }

  /** The name of a place on a ribbon, lying where the design has it: at the foot of the building. */
  private addName(text: string, nx: number, ny: number) {
    const c = document.createElement('canvas'), g = c.getContext('2d')!, font = '400 40px Chango, Kanit, sans-serif';
    g.font = font;
    const w = Math.ceil(g.measureText(text).width) + 130, h = 92;
    c.width = w; c.height = h;
    const color = palettes[this.name].ribbon;
    g.lineJoin = 'round'; g.lineWidth = 5; g.strokeStyle = '#33201a';
    const shape = (fill: string, pts: number[][]) => { g.fillStyle = fill; g.beginPath(); pts.forEach(([a, b]) => g.lineTo(a, b)); g.closePath(); g.fill(); g.stroke(); };
    for (const s of [0, 1]) {
      const at = (a: number, b: number) => [s ? w - a : a, b];
      shape(shade(color, [0, 1, 0.72]), [at(4, 28), at(56, 28), at(56, 86), at(4, 86), at(20, 57)]);
    }
    shape(color, [[32, 8], [w - 32, 8], [w - 32, 70], [32, 70]]);
    g.font = font; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineWidth = 7; g.strokeText(text, w / 2, 41); g.fillStyle = '#fff6dc'; g.fillText(text, w / 2, 41);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const x = wx(nx), z = wz(ny), s = new Sprite(tex, w / 190, h / 190, { order: 60 });
    s.position.set(x, this.terrain.heightAt(x, z) + 0.02, z);
    this.scene.add(s);
  }

  refresh(id: string) {
    const m = this.monsters.find((n) => n.q.id === id);
    if (!m) return;
    const p = progress(id), b = drawBadge(m.q.no, p.status, m.q.difficulty, p.score);
    (m.badge.material.uniforms.map.value as THREE.Texture).dispose();
    m.badge.swap(b.tex, b.w, b.h);
  }

  // ---- input ---------------------------------------------------------------

  key(code: string, down: boolean) {
    if (down) this.keys.add(code); else this.keys.delete(code);
    if (down && (code === 'Enter' || code === 'Space')) this.enter();
  }
  /** Goes in at the place the prompt names. */
  enter() { if (this.close) this.head(this.close); }
  releaseKeys() { this.keys.clear(); }

  private pick(nx: number, ny: number): Spot | null {
    this.ray.setFromCamera(new THREE.Vector2(nx, ny), this.camera);
    let best: Spot | null = null, order = -1;
    for (const s of this.spots) for (const m of s.meshes) {
      if (m.renderOrder > order && this.ray.intersectObject(m, false).length) { best = s; order = m.renderOrder; }
    }
    return best;
  }

  move(nx: number, ny: number) {
    this.pointer.set(nx, ny);
    const s = this.pick(nx, ny);
    if (s !== this.hovered) { this.hovered = s; this.events.hover(s?.target ?? null); }
  }
  leave() { if (this.hovered) { this.hovered = null; this.events.hover(null); } }

  drag(dx: number, dy: number) {
    const k = (2 * this.dist * Math.tan(Math.PI / 12)) / innerHeight;
    this.pan.x -= dx * k; this.pan.y -= dy * k * 1.3;
  }
  wheel(dy: number) { this.zoom = THREE.MathUtils.clamp(this.zoom * Math.exp(dy * 0.0011), 8, 20); }

  click(nx: number, ny: number) {
    const s = this.pick(nx, ny);
    if (s) return this.head(s);
    this.ray.setFromCamera(new THREE.Vector2(nx, ny), this.camera);
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3();
    for (let i = 0; i < 4; i++) { // settle on the uneven ground under the pointer
      if (!this.ray.ray.intersectPlane(plane, hit)) return;
      plane.constant = -this.terrain.heightAt(hit.x, hit.z);
    }
    this.walkTo({ x: mapX(hit.x), y: mapY(hit.z) });
  }

  walkTo(p: Point, spot: Spot | null = null) {
    const from = { x: mapX(this.pos.x), y: mapY(this.pos.y) }, legs = this.walk.path(from, p);
    this.pan.set(0, 0);
    if (!legs.length) return;
    let far = 0;
    legs.reduce((a, b) => { far += Math.hypot(b.x - a.x, b.y - a.y); return b; }, from);
    this.route = { legs, spot, run: far > 700 };
    const end = legs[legs.length - 1], x = wx(end.x), z = wz(end.y);
    this.marker.position.set(x, this.terrain.heightAt(x, z) + 0.03, z);
  }
  /** Walks up to a town or a monster and opens it on arrival. */
  private head(s: Spot) {
    if (Math.hypot(this.pos.x - s.x, this.pos.y - s.z) < 0.5) return this.arrive(s);
    this.walkTo({ x: mapX(s.x), y: mapY(s.z) }, s);
  }
  goTo(t: Target) {
    const s = this.spots.find((x) => x.target.type === t.type && x.target.id === t.id);
    if (s) this.head(s);
  }
  private arrive(s: Spot) {
    this.last = s;
    this.route = null;
    const m = this.monsters.find((n) => n.spot === s);
    if (m) this.hero.face(m.x - this.pos.x, 0);
    if (this.active) this.events.arrive(s.target);
  }

  // ---- battle --------------------------------------------------------------

  setFocus(id: string | null) {
    const m = this.monsters.find((n) => n.q.id === id);
    this.focus = m ? { id: m.q.id, x: m.x, z: m.z - 0.25, dist: 9 } : null;
  }

  private burst(x: number, y: number, z: number, n: number) {
    for (let i = 0; i < n; i++) {
      const s = 0.12 + Math.random() * 0.16, m = new Sprite(this.sparkTex[i % 2], s, s, { order: ORDER.spark });
      m.position.set(x, y, z);
      this.scene.add(m);
      const a = Math.random() * 6.3, v = 1 + Math.random() * 2.6;
      this.sparks.push({ m, v: new THREE.Vector3(Math.cos(a) * v, 1.6 + Math.random() * 3, Math.sin(a) * v * 0.5), life: 1 });
    }
  }

  /** Three hits, then the monster falls to bones and its stars fill in. */
  async defeat(id: string) {
    const m = this.monsters.find((n) => n.q.id === id);
    if (!m || m.dead) return;
    this.setFocus(id);
    await wait(650);
    const slash = this.slash();
    for (let i = 0; i < 3; i++) {
      const cy = m.body.position.y + m.q.h / 200;
      slash.position.set(m.body.position.x, cy - 0.7, m.body.position.z + 0.02);
      slash.scale.x = i % 2 ? -2 : 2;
      slash.set('uOpacity', 1);
      m.hurt = 1; this.shake = 0.5;
      this.hero.jump();
      sfx('hit');
      this.burst(m.body.position.x, cy, m.body.position.z, 7);
      await wait(120);
      slash.set('uOpacity', 0);
      await wait(200);
    }
    this.scene.remove(slash);
    m.dead = true;
    m.shadow.visible = false;
    m.body.swap(await texture('/assets/mon/bone.webp'), 2.45, 0.8);
    m.body.set('uFlip', 0);
    m.body.tint();
    m.hurt = 1; this.shake = 1;
    this.burst(m.body.position.x, m.y0 + 0.6, m.body.position.z, 26);
    sfx('win');
    this.refresh(id);
    m.spot.hover = 1.8;
    await wait(1500);
    this.setFocus(null);
  }

  private slash() {
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const g = c.getContext('2d')!;
    g.beginPath(); g.moveTo(18, 30); g.quadraticCurveTo(190, 60, 240, 236); g.quadraticCurveTo(130, 110, 18, 30);
    g.fillStyle = '#fff'; g.shadowColor = '#ffd23d'; g.shadowBlur = 18; g.fill(); g.fill();
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    const s = new Sprite(t, 2, 1.7, { order: ORDER.slash, opacity: 0 });
    this.scene.add(s);
    return s;
  }

  // ---- frame ---------------------------------------------------------------

  update(dt: number, aspect: number) {
    const t = clock.value;
    this.movers.forEach((f) => f(t));
    this.step(dt, t);
    this.animate(dt, t);

    // camera
    const f = this.focus;
    this.dist += ((f ? f.dist : this.zoom) - this.dist) * ease(3, dt);
    const half = this.dist * Math.tan(Math.PI / 12);
    const lx = Math.max(0, area.w / 200 + 0.3 - half * aspect * 0.86), lz = Math.max(0, wz(area.h) + 0.2 - half * 0.95);
    const tx = THREE.MathUtils.clamp(f ? f.x : this.pos.x + this.pan.x, -lx, lx);
    const tz = THREE.MathUtils.clamp(f ? f.z : this.pos.y + this.pan.y - 0.6, -lz - 0.2, lz);
    if (!f) this.pan.set(THREE.MathUtils.clamp(this.pan.x, -lx - this.pos.x, lx - this.pos.x), THREE.MathUtils.clamp(this.pan.y, -lz - 0.2 - this.pos.y + 0.6, lz - this.pos.y + 0.6));
    this.look.x += (tx - this.look.x) * ease(3.2, dt);
    this.look.y += (tz - this.look.y) * ease(3.2, dt);
    this.sway.lerp(this.pointer, ease(2.5, dt));
    this.shake = Math.max(0, this.shake - dt * 3);
    const near = THREE.MathUtils.clamp((this.dist - 8) / 12, 0, 1);
    const pitch = THREE.MathUtils.degToRad(39 + near * 15) + (calm ? 0 : this.sway.y * -0.03);
    const yaw = calm ? 0 : this.sway.x * 0.085;
    const jx = calm ? 0 : (Math.random() - 0.5) * this.shake * 0.12;
    this.camera.aspect = aspect;
    // keep the centre of the view clear of the 93px sidebar
    this.camera.setViewOffset(innerWidth, innerHeight, 46 * Math.min(innerWidth / 1920, innerHeight / 1080), 0, innerWidth, innerHeight);
    this.camera.position.set(
      this.look.x + Math.sin(yaw) * Math.cos(pitch) * this.dist + jx,
      Math.sin(pitch) * this.dist + 0.3,
      this.look.y + Math.cos(yaw) * Math.cos(pitch) * this.dist,
    );
    this.camera.lookAt(this.look.x + jx, 0.3, this.look.y);
    this.camera.updateProjectionMatrix();
  }

  private step(dt: number, t: number) {
    const k = this.keys, any = (...c: string[]) => (c.some((x) => k.has(x)) ? 1 : 0);
    const dir = new THREE.Vector2(any('KeyD', 'ArrowRight') - any('KeyA', 'ArrowLeft'), any('KeyS', 'ArrowDown') - any('KeyW', 'ArrowUp'));
    const free = (x: number, z: number) => this.walk.ok(mapX(x), mapY(z));
    const p = this.pos, x0 = p.x, z0 = p.y;
    let arrived: Spot | null = null;
    if (!this.active || this.paused) this.vel.set(0, 0);
    else if (dir.lengthSq()) {
      this.route = null; this.pan.set(0, 0);
      this.vel.lerp(dir.normalize().multiplyScalar(any('ShiftLeft', 'ShiftRight') ? RUN : WALK), ease(14, dt));
      const nx = p.x + this.vel.x * dt, nz = p.y + this.vel.y * dt;
      if (free(nx, nz)) p.set(nx, nz);
      else if (free(nx, p.y)) p.x = nx; // slide along whatever is in the way
      else if (free(p.x, nz)) p.y = nz;
      this.hero.face(dir.x, dir.y);
    } else if (this.route) {
      let left = (this.route.run ? RUN : WALK) * dt;
      while (left > 0 && this.route) {
        const n = this.route.legs[0], dx = wx(n.x) - p.x, dz = wz(n.y) - p.y, d = Math.hypot(dx, dz);
        if (d > 0.02) this.hero.face(dx, dz);
        if (d > left) { p.x += (dx / d) * left; p.y += (dz / d) * left; break; }
        p.set(wx(n.x), wz(n.y));
        left -= d;
        this.route.legs.shift();
        if (!this.route.legs.length) { arrived = this.route.spot; this.route = null; }
      }
      this.vel.set(0, 0);
    } else this.vel.multiplyScalar(1 - ease(20, dt));

    const mx = mapX(p.x), my = mapY(p.y), ground = Math.max(this.terrain.heightAt(p.x, p.y), this.walk.deck(mx, my));
    if (this.hero.pose(p.x, ground, p.y, Math.hypot(p.x - x0, p.y - z0), 100 + my, dt, t)) sfx('step');
    this.marker.material.opacity += ((this.route ? 0.85 : 0) - this.marker.material.opacity) * ease(8, dt);
    this.marker.scale.setScalar(1 + (calm ? 0 : Math.sin(t * 6) * 0.12));
    for (const o of this.props) {
      const seen = Math.abs(o.x - this.look.x) < this.dist * 0.85 + o.r && Math.abs(o.z - this.look.y) < this.dist * 0.9 + o.r;
      for (const m of o.parts) m.visible = seen;
    }

    if (this.last && Math.hypot(this.last.x - p.x, this.last.z - p.y) > 0.95) this.last = null;
    // walking up to a town or a monster is enough; passing by on the way somewhere else is not
    if (!arrived && dir.lengthSq() && this.active && !this.paused) arrived = this.spots.find((s) => s !== this.last && Math.hypot(s.x - p.x, s.z - p.y) < 0.42) ?? null;
    if (arrived) this.arrive(arrived);

    let close: Spot | null = null, best = 1.15;
    for (const s of this.spots) {
      const d = Math.hypot(s.x - this.pos.x, s.z - this.pos.y);
      if (d < best) { best = d; close = s; }
    }
    if (close !== this.close) { this.close = close; this.events.near(close?.target ?? null); }
  }

  private animate(dt: number, t: number) {
    for (const s of this.spots) {
      const want = s === this.hovered || s === this.close ? 1 : 0;
      s.hover += (want - s.hover) * ease(9, dt);
      if (s.target.type !== 'quest') {
        const m = s.meshes[0], k = 1 + s.hover * 0.16;
        m.scale.set(m.w * k, m.h * k, 1);
      }
    }
    for (const m of this.monsters) {
      const beat = calm ? 0 : Math.sin(t * 2.1 + m.q.no * 1.7), fly = m.dead ? 0 : (m.q.fly ?? 0) / 100;
      const { x, z } = m, grow = 1 + m.spot.hover * 0.08;
      m.hurt = Math.max(0, m.hurt - dt * 4);
      m.body.set('uFlash', m.hurt * 0.85);
      const y = m.y0 + fly + (fly ? beat * 0.12 : 0);
      m.body.position.set(x + (m.hurt ? Math.sin(t * 60) * 0.06 * m.hurt : 0), y, z);
      const squash = m.dead || fly ? 1 : 1 + beat * 0.022;
      m.body.scale.set((m.body.w * grow) / squash, m.body.h * grow * squash, 1);
      if (fly && !calm) m.body.rotation.z = Math.sin(t * 1.3 + m.q.no) * 0.06;
      if (m.dead) m.body.rotation.z = 0;
      m.shadow.position.set(x + fly * 0.35, m.y0 + 0.012, z);
      const b = 1 + m.spot.hover * 0.14;
      const u = m.badge.material.uniforms.uOpacity, shown = !this.focus || this.focus.id === m.q.id ? 1 : 0;
      u.value += (shown - u.value) * ease(8, dt);
      m.badge.scale.set(m.badge.w * b, m.badge.h * b, 1);
      m.badge.position.set(x, y + m.body.h * Math.cos(0.3) * grow + 0.02 + beat * 0.02, z - m.body.h * Math.sin(0.3) * grow);
    }
    this.sparks = this.sparks.filter((s) => {
      s.life -= dt * 1.1;
      s.v.y -= 7 * dt;
      s.m.position.addScaledVector(s.v, dt);
      s.m.rotation.z += dt * 5;
      s.m.set('uOpacity', Math.max(0, Math.min(1, s.life * 2)));
      if (s.life > 0) return true;
      this.scene.remove(s.m); s.m.material.dispose();
      return false;
    });
  }

  /** Where the player and the places are, from 0 to 1 across the map, for the overview. */
  overview() {
    const at = (x: number, z: number): [number, number] => [mapX(x) / area.w, mapY(z) / area.h];
    return {
      hero: at(this.pos.x, this.pos.y),
      spots: this.spots.map((s) => ({ at: at(s.x, s.z), type: s.target.type, done: this.monsters.some((m) => m.spot === s && m.dead) })),
    };
  }

  /** Map pixels for a point given from 0 to 1 across the map. */
  place(u: number, v: number): Point { return { x: u * area.w, y: v * area.h }; }

  /** Larger scenery as coloured spots for the overview. */
  thickets() {
    return this.data.items.filter((i) => /forest|wood|pines|peak|hill|cave|tree|obelisk|volcano/.test(i.tex)).map((i) => ({
      x: (i.x + i.w / 2) / area.w, y: (i.base - i.h * 0.25) / area.h, r: i.w / 2.4 / area.w,
      color: /volcano/.test(i.tex) ? '#7d6a60' : /peak|hill|cave/.test(i.tex) ? shade(i.tex.startsWith('world') ? '#d99b1c' : '#a9b0b8', i.tint) : shade(/pines|obelisk|world\/tree/.test(i.tex) ? '#44767a' : /conifer|cypress|baretree/.test(i.tex) ? '#6f7a48' : '#5d9a45', i.tint),
    }));
  }

  dispose() {
    this.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) (o.material as THREE.Material).dispose();
    });
  }
}
