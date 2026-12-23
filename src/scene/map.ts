import * as THREE from 'three';
import golang from '../data/golang.json';
import world from '../data/world.json';
import { LANGS, type LangId } from '../data/languages';
import { QUESTS, type Quest } from '../data/quests';
import { progress } from '../state';
import { sfx } from '../sfx';
import { drawBadge, starTexture } from './badge';
import { Shadow, Sprite, calm, clock, mapY, texture, wx, wz } from './sprite';
import { Terrain } from './terrain';

interface Item { id: string; x: number; y: number; w: number; h: number; base: number; lift: number; kind: string }
type Target = { type: 'town'; id: LangId } | { type: 'quest'; id: number };
interface Spot { target: Target; x: number; z: number; meshes: Sprite[]; hover: number }
interface Monster { q: Quest; body: Sprite; shadow: Shadow; badge: Sprite; spot: Spot; dead: boolean; y0: number; hurt: number }

export interface MapEvents { arrive(t: Target): void; hover(t: Target | null): void; near(t: Target | null): void }

const ITEMS: Record<string, Item[]> = { world: world as Item[], golang: golang as Item[] };
const PLANTS = /^(palm|tree|grove|bush)/;
const WOODS = /^(forest|wood|pines|swamp|darkwood|obelisk)/;
const ease = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function softDot() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!, r = g.createRadialGradient(32, 32, 4, 32, 32, 32);
  r.addColorStop(0, '#2a1a33'); r.addColorStop(1, '#2a1a3300');
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

/** Starts fetching every picture a map needs, so it is ready by the time the player goes there. */
export function preload(name: 'world' | 'golang') {
  const urls = ['ground.webp', 'water.png', ...ITEMS[name].map((i) => `${i.id}.webp`)].map((f) => `/assets/${name}/${f}`);
  urls.push('/assets/world/balloon.webp', '/assets/ui/clouds.webp');
  if (name === 'world') urls.push(...LANGS.map((l) => `/assets/ui/banner-${l.id}.webp`));
  else urls.push('/assets/mon/bone.webp', ...QUESTS.map((q) => `/assets/mon/${q.sprite}.webp`));
  urls.forEach((u) => texture(u).catch(() => {})); // load() reports failures
}

export class MapScene {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(30, 1, 0.1, 200);
  active = true;

  private terrain!: Terrain;
  private balloon!: Sprite;
  private balloonShadow!: THREE.Mesh;
  private pos = new THREE.Vector2();
  private vel = new THREE.Vector2();
  private goal: { x: number; z: number; spot: Spot | null } | null = null;
  private spots: Spot[] = [];
  private monsters: Monster[] = [];
  private movers: ((t: number) => void)[] = [];
  private sparks: { m: Sprite; v: THREE.Vector3; life: number }[] = [];
  private sparkTex = [starTexture('#ffc21a'), starTexture('#ff3b1f')];
  private look = new THREE.Vector2();
  private pan = new THREE.Vector2();
  private dist = 24;
  private zoom = 16.5;
  private focus: { id: number; x: number; z: number; dist: number } | null = null;
  private shake = 0;
  private pointer = new THREE.Vector2();
  private sway = new THREE.Vector2();
  private ray = new THREE.Raycaster();
  private hovered: Spot | null = null;
  private close: Spot | null = null;
  private keys = new Set<string>();

  constructor(readonly name: 'world' | 'golang', private events: MapEvents) {}

  async load() {
    preload(this.name);
    const dir = `/assets/${this.name}/`;
    const items = ITEMS[this.name];
    const [ground, water, balloonTex, blobs, ...texs] = await Promise.all([
      texture(dir + 'ground.webp'), texture(dir + 'water.png'), texture('/assets/world/balloon.webp'), texture('/assets/ui/clouds.webp'),
      ...items.map((i) => texture(`${dir}${i.id}.webp`)),
    ]);
    this.scene.background = this.sky();
    this.terrain = new Terrain(ground, water);
    this.scene.add(this.terrain);
    this.addCloudSea(blobs);
    items.forEach((i, k) => i.kind !== 'balloon' && this.addItem(i, texs[k]));

    this.balloon = new Sprite(balloonTex, 0.87 * 1.15, 1.18 * 1.15);
    this.balloonShadow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.1, 0.85).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: softDot(), transparent: true, opacity: 0.4, depthTest: false }),
    );
    this.balloonShadow.renderOrder = 11;
    this.scene.add(this.balloon, this.balloonShadow);

    if (this.name === 'world') await this.addTowns();
    else await this.addMonsters();
    const [sx, sy] = this.name === 'world' ? [1120, 720] : [960, 900];
    this.pos.set(wx(sx), wz(sy));
    this.look.copy(this.pos);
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
    for (let i = 0; i < 9; i++) {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(22, 12).rotateX(-Math.PI / 2 + 0.25),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: 0.9 }),
      );
      const x = ((i % 3) - 1) * 17, z = (Math.floor(i / 3) - 1) * 12 - 1;
      m.position.set(x, -3.6 - (i % 2) * 0.7, z);
      this.scene.add(m);
      if (!calm) this.movers.push((t) => { m.position.x = x + Math.sin(t * 0.05 + i) * 2.2; });
    }
  }

  private addItem(i: Item, tex: THREE.Texture) {
    const x = wx(i.x + i.w / 2), z = wz(i.base), w = i.w / 100, h = i.h / 100;
    const y = this.terrain.heightAt(x, z);
    const floating = i.lift > 0;
    const up = floating ? i.lift / 100 : -Math.max(0, i.y + i.h - i.base) / 100;
    const sway = PLANTS.test(i.id) ? 0.035 : WOODS.test(i.id) ? 0.006 : 0;
    const s = new Sprite(tex, w, h, { sway, order: 100 + i.base + (i.kind === 'cloud' ? 140 : 0), foot: floating ? 0 : 0.16 });
    s.position.set(x, y + up, z);
    this.scene.add(s);
    const sh = new Shadow(tex, w, i.kind === 'cloud' ? h * 0.6 : h, i.kind === 'cloud' ? 0.12 : i.kind === 'birds' ? 0.1 : 0.27);
    sh.position.set(x + (floating ? up * 0.35 : 0), y + 0.01, z - (floating ? up * 0.1 : 0));
    this.scene.add(sh);
    if (calm) return;
    const p = Math.random() * 6;
    if (i.kind === 'cloud') this.movers.push((t) => { sh.position.x = s.position.x = x + Math.sin(t * 0.12 + p) * 0.28; s.position.y = y + up + Math.sin(t * 0.5 + p) * 0.04; });
    if (i.kind === 'float') this.movers.push((t) => { s.position.y = y + up + 0.09 + Math.sin(t * 0.9) * 0.09; });
    if (i.kind === 'boat') this.movers.push((t) => { s.rotation.z = Math.sin(t * 1.1) * 0.045; sh.position.x = s.position.x = x + Math.sin(t * 0.17) * 0.22; });
    if (i.kind === 'birds') this.movers.push((t) => {
      const a = t * 0.22 + p;
      s.position.set(x + Math.cos(a) * 0.9, y + up + Math.sin(t * 0.7 + p) * 0.12, z + Math.sin(a) * 0.5);
      s.scale.y = h * (0.86 + 0.18 * Math.abs(Math.sin(t * 6 + p)));
      sh.position.set(s.position.x + 0.3, y + 0.01, s.position.z);
    });
  }

  private async addTowns() {
    await Promise.all(LANGS.map(async (l) => {
      const tex = await texture(`/assets/ui/banner-${l.id}.webp`);
      const img = tex.image as HTMLImageElement; // stored at twice the map size
      const x = wx(l.x + l.w / 2), base = Math.min(1070, l.y + l.h + 6), z = wz(base);
      const s = new Sprite(tex, img.width / 200, img.height / 200, { order: 3000 + base });
      s.position.set(x, this.terrain.heightAt(x, z) + 0.05, z);
      this.scene.add(s);
      this.spots.push({ target: { type: 'town', id: l.id }, x, z: Math.min(z + 0.15, wz(1040)), meshes: [s], hover: 0 });
    }));
  }

  private async addMonsters() {
    const bone = await texture('/assets/mon/bone.webp');
    await Promise.all(QUESTS.map(async (q) => {
      const tex = await texture(`/assets/mon/${q.sprite}.webp`);
      const p = progress(q.id), dead = p.status === 'approve';
      const x = wx(q.x), z = wz(q.y), y0 = this.terrain.heightAt(x, z);
      const body = new Sprite(dead ? bone : tex, dead ? 2.45 : q.w / 100, dead ? 0.8 : q.h / 100, { order: (q.fly ? 1400 : 101) + q.y, flip: q.flip && !dead });
      const shadow = new Shadow(tex, q.w / 100, q.h / 100, 0.34, q.flip);
      shadow.visible = !dead;
      const b = drawBadge(q.id, p.status, q.difficulty, p.score);
      const badge = new Sprite(b.tex, b.w, b.h, { order: 2500 + q.y });
      this.scene.add(body, shadow, badge);
      const spot: Spot = { target: { type: 'quest', id: q.id }, x: x - 0.2, z: Math.min(z + 0.35, wz(1040)), meshes: [body, badge], hover: 0 };
      this.spots.push(spot);
      this.monsters.push({ q, body, shadow, badge, spot, dead, y0, hurt: 0 });
    }));
  }

  refresh(id: number) {
    const m = this.monsters.find((n) => n.q.id === id);
    if (!m) return;
    const p = progress(id), b = drawBadge(id, p.status, m.q.difficulty, p.score);
    (m.badge.material.uniforms.map.value as THREE.Texture).dispose();
    m.badge.swap(b.tex, b.w, b.h);
  }

  // ---- input ---------------------------------------------------------------

  key(code: string, down: boolean) {
    if (down) this.keys.add(code); else this.keys.delete(code);
    if (down && (code === 'Enter' || code === 'Space') && this.close) this.events.arrive(this.close.target);
  }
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
    if (s) return this.flyTo(s);
    this.ray.setFromCamera(new THREE.Vector2(nx, ny), this.camera);
    const hit = this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
    if (!hit) return;
    this.goal = { x: THREE.MathUtils.clamp(hit.x, -9.2, 9.2), z: THREE.MathUtils.clamp(hit.z, -5.6, 5.9), spot: null };
    this.pan.set(0, 0);
  }

  private flyTo(s: Spot) {
    sfx('whoosh');
    this.pan.set(0, 0);
    if (Math.hypot(this.pos.x - s.x, this.pos.y - s.z) < 0.5) return this.events.arrive(s.target);
    this.goal = { x: s.x, z: s.z, spot: s };
  }
  goTo(t: Target) {
    const s = this.spots.find((x) => x.target.type === t.type && x.target.id === t.id);
    if (s) this.flyTo(s);
  }

  // ---- battle --------------------------------------------------------------

  setFocus(id: number | null) {
    const m = this.monsters.find((n) => n.q.id === id);
    this.focus = m ? { id: m.q.id, x: m.spot.x + 0.2, z: m.spot.z - 0.6, dist: 9 } : null;
  }

  private burst(x: number, y: number, z: number, n: number) {
    for (let i = 0; i < n; i++) {
      const s = 0.12 + Math.random() * 0.16, m = new Sprite(this.sparkTex[i % 2], s, s, { order: 5000 });
      m.position.set(x, y, z);
      this.scene.add(m);
      const a = Math.random() * 6.3, v = 1 + Math.random() * 2.6;
      this.sparks.push({ m, v: new THREE.Vector3(Math.cos(a) * v, 1.6 + Math.random() * 3, Math.sin(a) * v * 0.5), life: 1 });
    }
  }

  /** Three hits, then the monster falls to bones and its stars fill in. */
  async defeat(id: number) {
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
    const s = new Sprite(t, 2, 1.7, { order: 4900, opacity: 0 });
    this.scene.add(s);
    return s;
  }

  // ---- frame ---------------------------------------------------------------

  update(dt: number, aspect: number) {
    const t = clock.value;
    this.movers.forEach((f) => f(t));
    this.fly(dt, t);
    this.animate(dt, t);

    // camera
    const f = this.focus;
    this.dist += ((f ? f.dist : this.zoom) - this.dist) * ease(3, dt);
    const half = this.dist * Math.tan(Math.PI / 12);
    const lx = Math.max(0, 9.9 - half * aspect * 0.86), lz = Math.max(0, 6.4 - half * 0.95);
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

  private fly(dt: number, t: number) {
    const k = this.keys, any = (...c: string[]) => (c.some((x) => k.has(x)) ? 1 : 0);
    const dir = new THREE.Vector2(any('KeyD', 'ArrowRight') - any('KeyA', 'ArrowLeft'), any('KeyS', 'ArrowDown') - any('KeyW', 'ArrowUp'));
    if (dir.lengthSq()) {
      this.goal = null; this.pan.set(0, 0);
      dir.normalize().multiplyScalar(4.4);
    } else if (this.goal) {
      dir.set(this.goal.x - this.pos.x, this.goal.z - this.pos.y);
      const d = dir.length();
      if (d < 0.12) {
        const s = this.goal.spot;
        this.goal = null;
        dir.set(0, 0);
        if (s && this.active) this.events.arrive(s.target);
      } else dir.setLength(Math.min(6.5, 1.2 + d * 3));
    }
    this.vel.lerp(dir, ease(6, dt));
    this.pos.addScaledVector(this.vel, dt);
    this.pos.set(THREE.MathUtils.clamp(this.pos.x, -9.3, 9.3), THREE.MathUtils.clamp(this.pos.y, -5.7, 6));
    const g = this.terrain.heightAt(this.pos.x, this.pos.y);
    const bob = calm ? 0 : Math.sin(t * 1.7) * 0.07;
    this.balloon.position.set(this.pos.x, g + 0.62 + bob, this.pos.y);
    this.balloon.rotation.z = -this.vel.x * 0.045 + (calm ? 0 : Math.sin(t * 1.1) * 0.03);
    this.balloon.renderOrder = 100 + mapY(this.pos.y) + 90;
    this.balloonShadow.position.set(this.pos.x + 0.2, g + 0.02, this.pos.y);
    this.balloonShadow.scale.setScalar(1 - bob);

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
      if (s.target.type === 'town') {
        const m = s.meshes[0], k = 1 + s.hover * 0.16;
        m.scale.set(m.w * k, m.h * k, 1);
      }
    }
    for (const m of this.monsters) {
      const beat = calm ? 0 : Math.sin(t * 2.1 + m.q.id * 1.7), fly = m.dead ? 0 : (m.q.fly ?? 0) / 100;
      const x = wx(m.q.x), z = wz(m.q.y), grow = 1 + m.spot.hover * 0.08;
      m.hurt = Math.max(0, m.hurt - dt * 4);
      m.body.set('uFlash', m.hurt * 0.85);
      const y = m.y0 + fly + (fly ? beat * 0.12 : 0);
      m.body.position.set(x + (m.hurt ? Math.sin(t * 60) * 0.06 * m.hurt : 0), y, z);
      const squash = m.dead || fly ? 1 : 1 + beat * 0.022;
      m.body.scale.set((m.body.w * grow) / squash, m.body.h * grow * squash, 1);
      if (fly && !calm) m.body.rotation.z = Math.sin(t * 1.3 + m.q.id) * 0.06;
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

  dispose() {
    this.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) (o.material as THREE.Material).dispose();
    });
  }
}
