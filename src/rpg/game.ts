import * as THREE from 'three';
import { ARENA, FOUNTAIN, PORTAL, TOWN, blocked, height, route, slide, zone } from './world';
import { ZONES, type Zone } from './zones';
import { tr } from './lang';
import { Effects } from './fx';
import { Puppet, prop, type Look } from './models';
import { BOTS, CHATTER, ITEMS, LIFE, MOBS, PEOPLE, QUESTS, RARITY, SKILLS, xpFor, type Mob, type Person, type Quest, type Rarity, type Slot } from './data';
import { sfx } from '../sfx';
import { keep, newId } from './saves';
import type { UI } from './ui';

export interface Stack { id: string; n: number; r: Rarity }
export interface Save {
  name: string; look: Look; level: number; xp: number; hp: number; mp: number; gold: number; bag: (Stack | null)[]; weapon: Stack | null; suit: Stack | null;
  quests: Record<string, { got: number[]; done?: boolean }>; repo?: string; repos?: Record<string, string>; at?: [number, number]; zone?: string;
}
export const BAG = 24;
export const fresh = (name: string, look: Look): Save => ({
  name, look, level: 1, xp: 0, hp: 999, mp: 999, gold: 20, bag: [{ id: 'potion_hp', n: 3, r: 0 }, ...Array<null>(BAG - 1).fill(null)],
  weapon: { id: 'sword_wood', n: 1, r: 0 }, suit: { id: 'suit_cloth', n: 1, r: 0 }, quests: {},
});

const { PI } = Math;
const facing = (u: Unit) => Math.max(0.2, Math.cos(u.want - u.face));      // nobody runs sideways: slow until turned
const dist = (a: THREE.Vector3, b: THREE.Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
const pick = <T>(a: readonly T[]) => a[Math.floor(Math.random() * a.length)];

export class Unit {
  readonly pos = new THREE.Vector3();
  face = 0; want = 0; hp = 1; max = 1; dead = false; tall = 1.75; size = 0.6;
  constructor(readonly kind: 'me' | 'mob' | 'bot' | 'npc', readonly name: string, readonly puppet: Puppet) {}
  place(x: number, z: number, face = this.face) { this.pos.set(x, height(x, z), z); this.face = this.want = face; this.sync(1); }
  look(x: number, z: number) { this.want = Math.atan2(x - this.pos.x, z - this.pos.z); }
  private turning = 0; private readonly from = new THREE.Vector3();
  /** Turn towards where it wants to face, stand on the ground, and tell the puppet how fast all that went. */
  sync(dt: number) {
    if (dt >= 1) { this.face = this.want; this.turning = 0; this.from.copy(this.pos); this.puppet.pace = this.puppet.spin = 0; }
    else if (dt > 0) {
      const k = this.tall > 2.6 ? 70 : 230, c = 2 * Math.sqrt(k), h = dt / 3; for (let i = 0; i < 3; i++) { this.turning += (Math.atan2(Math.sin(this.want - this.face), Math.cos(this.want - this.face)) * k - this.turning * c) * h; this.face += this.turning * h; }
      const v = Math.min(9, dist(this.pos, this.from) / dt), p = this.puppet; p.pace += (v - p.pace) * Math.min(1, dt * 16); p.spin = this.turning; this.from.copy(this.pos);
    }
    this.pos.y += (height(this.pos.x, this.pos.z) - this.pos.y) * Math.min(1, dt * 18);
    this.puppet.root.position.copy(this.pos); this.puppet.root.rotation.y = this.face;
  }
  get head() { return new THREE.Vector3(this.pos.x, this.pos.y + this.tall, this.pos.z); }
  get chest() { return new THREE.Vector3(this.pos.x, this.pos.y + this.tall * 0.55, this.pos.z); }
}
export class MobUnit extends Unit {
  foe: Unit | null = null; wait = Math.random() * 4; next = 0; goal: [number, number] | null = null; back = false; gone = 0; stuck = 0;
  shield = false; steps = 0; stun = 0; stomp = 6; angryAt = 0; rush = 0;
  bubble: THREE.Mesh | null = null;
  constructor(readonly key: string, readonly spec: Mob, readonly home: { x: number; z: number; r: number }) { super('mob', spec.name, new Puppet(spec.rig, spec.scale, spec.tint)); this.tall = spec.tall; this.size = spec.size; this.hp = this.max = spec.hp; }
}
class Bot extends Unit { path: [number, number][] = []; wait = Math.random() * 6; foe: MobUnit | null = null; next = 0; weapon = ''; rush = 0; }
export class Npc extends Unit { hailed = false; constructor(readonly who: Person) { super('npc', who.name, new Puppet('hero')); } }
export interface Drop { item: Stack | null; gold: number; mesh: THREE.Object3D; pos: THREE.Vector3; t: number }

export class Game {
  readonly scene = new THREE.Group();
  readonly me: Unit;
  mobs: MobUnit[] = [];
  npcs: Npc[] = [];
  bots: Bot[] = [];
  drops: Drop[] = [];
  target: Unit | null = null;
  auto = false;
  paused = false;
  path: [number, number][] = [];
  private then: (() => void) | null = null;
  private prey: MobUnit | null = null;
  private later: { t: number; f: () => void }[] = [];
  readonly cool: Record<string, number> = {};
  private swing = 0; private reroute = 0; private fight = 0; private saved = 0; private chat = 8; private sinceHeal = 0;
  private trapped = 0; private readonly vel = new THREE.Vector2(); private going = 0;
  started = false;
  /** The character being played, and the save the game keeps of it by itself. */
  hero = newId(); own = newId(); private warned = false;

  constructor(public s: Save, readonly fx: Effects, readonly ui: UI, readonly camera: THREE.Camera) {
    this.me = new Unit('me', s.name, new Puppet('hero'));
    this.scene.add(this.me.puppet.root);
    this.me.place(0, 41.5, PI);
    this.dress();
    this.populate();
  }

  /** Fill the loaded land with its people and monsters, and clear away those of the last one. */
  populate() {
    for (const u of [...this.mobs, ...this.npcs, ...this.bots]) u.puppet.dispose();
    for (const d of this.drops) d.mesh.removeFromParent();
    this.mobs = []; this.npcs = []; this.bots = []; this.drops = []; this.later = []; this.target = null; this.auto = false; this.stop();
    for (const w of PEOPLE) if (w.town === zone.id) { const n = new Npc(w); n.puppet.wear(w.look); n.puppet.hold(w.weapon ?? null); n.place(w.x, w.z, w.turn); this.unstick(n.pos); n.place(n.pos.x, n.pos.z, w.turn); this.npcs.push(n); this.scene.add(n.puppet.root); }
    for (const k of LIFE[zone.id].mobs) for (const z of MOBS[k].zone) for (let i = 0; i < z.n; i++) this.spawn(k, z);
    for (const b of BOTS) { const u = new Bot('bot', b.name, new Puppet('hero')); u.puppet.wear(b.look); u.puppet.hold(b.weapon); u.weapon = b.weapon; u.hp = u.max = 32 * MOBS[LIFE[zone.id].mobs[0]].atk; const a = Math.random() * 6.28; u.place(FOUNTAIN.x + Math.cos(a) * 8, FOUNTAIN.z + Math.sin(a) * 8, a); this.bots.push(u); this.scene.add(u.puppet.root); }
  }

  private spawn(key: string, zone: { x: number; z: number; r: number }) {
    const m = new MobUnit(key, MOBS[key], zone); this.settle(m); this.mobs.push(m); this.scene.add(m.puppet.root);
  }
  private settle(m: MobUnit) {
    for (let i = 0; i < 60; i++) { const a = Math.random() * 6.28, r = Math.sqrt(Math.random()) * m.home.r, x = m.home.x + Math.cos(a) * r, z = m.home.z + Math.sin(a) * r; if (!blocked(x, z)) { m.place(x, z, m.spec.boss ? 0 : a); return; } }
    m.place(m.home.x, m.home.z);
  }

  // --- the player's numbers ------------------------------------------------------------------------------
  get stats() {
    const { level, weapon, suit } = this.s, w = weapon ? ITEMS[weapon.id] : null, a = suit ? ITEMS[suit.id] : null, kw = weapon ? RARITY[weapon.r].k : 1, ka = suit ? RARITY[suit.r].k : 1;
    return {
      hp: Math.round(92 + 18 * level + (a?.hp ?? 0) * ka), mp: Math.round(42 + 8 * level + (a?.mp ?? 0) * ka + (w?.mp ?? 0) * kw),
      atk: Math.round(5 + 2.2 * level + (w?.atk ?? 0) * kw), def: Math.round(level * 0.8 + (a?.def ?? 0) * ka), range: w?.range ?? 1.8, speed: w?.speed ?? 0.7, shot: w?.shot,
    };
  }
  dress() {
    const { s } = this; this.me.puppet.wear({ ...s.look, suit: s.suit?.id.slice(5) }); this.me.puppet.hold(s.weapon?.id ?? null);
    this.clampBars();
  }
  private clampBars() { const t = this.stats; this.me.max = t.hp; this.s.hp = Math.min(this.s.hp, t.hp); this.s.mp = Math.min(this.s.mp, t.mp); this.me.hp = this.s.hp; }
  get inTown() { const p = this.me.pos; return Math.abs(p.x) < TOWN.x && p.z > TOWN.z0 && p.z < TOWN.z1; }

  /** Keep the game as it stands: over the hero's own save, or as one the player asked for. */
  save(id = this.own) {
    if (!this.started) return false; this.s.at = [this.me.pos.x, this.me.pos.z]; this.s.zone = zone.id;
    const ok = keep({ id, hero: this.hero, auto: id === this.own, time: Date.now(), data: this.s });
    if (!ok && !this.warned && id === this.own) { this.warned = true; this.ui.log(tr('The game cannot save here. Use Save to keep it as a file.'), 'bad'); }
    return ok;
  }

  // --- bag and money --------------------------------------------------------------------------------------
  count(id: string) { return this.s.bag.reduce((n, b) => n + (b?.id === id ? b.n : 0), 0); }
  give(item: Stack) {
    const { bag } = this.s;
    if (ITEMS[item.id].stack) { const have = bag.find((b) => b?.id === item.id); if (have) { have.n += item.n; this.gained(); return true; } }
    const free = bag.indexOf(null); if (free < 0) return false;
    bag[free] = { ...item }; this.gained(); return true;
  }
  private gained() { this.checkItems(); this.ui.refresh(); }
  take(id: string, n: number) { for (const [i, b] of this.s.bag.entries()) if (b?.id === id && n > 0) { const k = Math.min(n, b.n); b.n -= k; n -= k; if (!b.n) this.s.bag[i] = null; } this.checkItems(); }
  use(i: number) {
    const b = this.s.bag[i]; if (!b || this.me.dead) return;
    const it = ITEMS[b.id];
    if (it.slot) {
      if ((it.level ?? 1) > this.s.level) { this.ui.toast(tr('Needs level {0}', it.level!), 'bad'); sfx('no'); return; }
      const old = this.s[it.slot as Slot]; this.s[it.slot as Slot] = b; this.s.bag[i] = old; this.dress(); sfx('click');
      this.fx.ring(this.me.pos.x, this.me.pos.z, 1.4, RARITY[b.r].color, 0.4);
    } else if (it.heal || it.mana) {
      const t = this.stats;
      if ((this.cool.potion ?? 0) > 0) return;
      if ((!it.heal || this.s.hp >= t.hp) && (!it.mana || this.s.mp >= t.mp)) { this.ui.toast(tr('Already full')); return; }
      this.cool.potion = 1.5; this.take(b.id, 1);
      const share = b.id === 'elixir' ? 0.67 : 0.25; if (it.heal) this.heal(Math.max(it.heal, t.hp * share));
      if (it.mana) { const n = Math.round(Math.max(it.mana, t.mp * share)); this.s.mp = Math.min(t.mp, this.s.mp + n); this.fx.text(this.me.head, '+' + n + ' MP', 'mana', this.camera); }
      sfx('win');
      this.fx.spark(this.me.pos.x, this.me.pos.y + 0.6, this.me.pos.z, it.heal ? '#ff6b6b' : '#6ba4ff', { n: 18, speed: 1, up: 2.4, fall: 0, spread: 0.4 });
    }
    this.ui.refresh(); this.save();
  }
  quick(id: string) { const i = this.s.bag.findIndex((b) => b?.id === id); if (i >= 0) this.use(i); else { this.ui.toast(tr('No {0} left', ITEMS[id].name), 'bad'); sfx('no'); } }
  heal(n: number) { const t = this.stats, was = this.s.hp; this.s.hp = Math.min(t.hp, this.s.hp + n); this.me.hp = this.s.hp; if (n > 5) this.fx.text(this.me.head, '+' + Math.round(this.s.hp - was), 'heal', this.camera); }

  gain(xp: number, gold: number) {
    this.s.gold += gold; this.s.xp += xp;
    if (xp) this.ui.log(gold ? tr('You gain {0} EXP and {1} gold.', xp, gold) : tr('You gain {0} EXP.', xp), 'xp');
    while (this.s.xp >= xpFor(this.s.level)) {
      this.s.xp -= xpFor(this.s.level); this.s.level++;
      const t = this.stats; this.s.hp = t.hp; this.s.mp = t.mp; this.clampBars();
      const { x, z } = this.me.pos; this.fx.beam(x, z, '#ffd45c', 1.1, 1.6); this.fx.ring(x, z, 4, '#ffd45c', 0.9); sfx('win');
      if (!this.me.puppet.busy) this.me.puppet.act('cheer');
      const sk = SKILLS.find((k) => k.level === this.s.level);
      this.ui.banner(tr('Level {0}', this.s.level), sk ? tr('New skill: {0}', sk.name) : tr('You feel stronger'));
      this.ui.log(tr('Level up! You are now level {0}.', this.s.level), 'good');
    }
    this.ui.refresh();
  }

  // --- moving ------------------------------------------------------------------------------------------------
  go(x: number, z: number, then: (() => void) | null = null) {
    this.path = route(this.me.pos.x, this.me.pos.z, x, z); this.then = then; this.prey = null;
    if (!this.path.length) { this.then = null; return false; }
    return true;
  }
  stop() { this.path = []; this.then = null; this.prey = null; }
  click(u: Unit) {
    if (u.kind === 'mob') { this.target = u; this.auto = true; this.stop(); }
    else if (u instanceof Npc) this.talk(u);
    else if (u.kind === 'bot') { this.target = u; this.auto = false; }
  }
  talk(n: Npc) {
    const meet = () => { this.stop(); this.me.look(n.pos.x, n.pos.z); n.look(this.me.pos.x, this.me.pos.z); this.auto = false; this.ui.dialog(n); };
    if (dist(this.me.pos, n.pos) < 2.6) meet(); else { const d = dist(this.me.pos, n.pos); this.go(n.pos.x + (this.me.pos.x - n.pos.x) / d * 1.5, n.pos.z + (this.me.pos.z - n.pos.z) / d * 1.5, meet); }
  }
  near() { return this.npcs.find((n) => dist(n.pos, this.me.pos) < 3.2) ?? null; }

  // --- fighting ------------------------------------------------------------------------------------------------
  private alive() { return this.mobs.filter((m) => !m.dead); }
  nearest(range = 16, not?: Unit | null) { let best: MobUnit | null = null, d = range; for (const m of this.alive()) { const q = dist(m.pos, this.me.pos) - (m.foe === this.me ? 4 : 0); if (m !== not && q < d) { d = q; best = m; } } return best; }
  cycle() { const list = this.alive().filter((m) => dist(m.pos, this.me.pos) < 22).sort((a, b) => dist(a.pos, this.me.pos) - dist(b.pos, this.me.pos)); if (list.length) this.target = list[(list.indexOf(this.target as MobUnit) + 1) % list.length]; }
  attack() { if (!(this.target instanceof MobUnit) || this.target.dead) this.target = this.nearest(); if (this.target) { this.auto = true; this.stop(); } else this.ui.toast(tr('Nothing to fight nearby')); }

  private strike(m: MobUnit, k: number, color = '#fff2c4') {
    if (m.dead) return;
    const t = this.stats, crit = Math.random() < 0.13; let n = t.atk * k * (0.87 + Math.random() * 0.26) * (crit ? 1.8 : 1);
    if (m.shield) { this.fx.text(m.head, tr('Immune'), 'dull', this.camera); this.fx.spark(m.chest.x, m.chest.y, m.chest.z, '#ffb05c', { n: 6 }); sfx('no'); return; }
    if (m.stun > 0) n *= 1.35;
    n = Math.max(1, Math.round(n)); m.hp -= n; m.puppet.hurt(); this.fight = 6;
    this.fx.text(m.head, String(n) + (crit ? '!' : ''), crit ? 'crit' : 'dealt', this.camera); const c = m.chest; this.fx.spark(c.x, c.y, c.z, color, { n: crit ? 22 : 11, speed: crit ? 5 : 3.4 }); sfx('hit');
    if (!m.back) m.foe = this.me;
    if (!m.puppet.busy && !m.spec.boss) m.puppet.act('hit');
    if (m.hp <= 0) return this.kill(m, true);
    if (m.spec.boss) { const at = [0.7, 0.35][m.steps]; if (at && m.hp / m.max < at) this.raise(m); }
  }
  private raise(m: MobUnit) {
    m.steps++; m.shield = true; m.puppet.act('roar'); this.auto = false;
    m.bubble = new THREE.Mesh(new THREE.SphereGeometry(Math.max(2.4, m.tall * 0.78) / m.spec.scale, 32, 20), new THREE.MeshBasicMaterial({ color: '#ff9d3c', transparent: true, opacity: 0.28, depthWrite: false, blending: THREE.AdditiveBlending }));
    m.bubble.position.y = m.tall * 0.46 / m.spec.scale; m.puppet.root.add(m.bubble);
    this.ui.banner(tr('Confident Nonsense'), tr('Find what is wrong with its claim'));
    this.after(1.1, () => { if (!m.dead && m.shield && !this.me.dead) this.ui.claim(m); });
  }
  /** What happens after the player answers the boss. */
  answered(m: MobUnit, right: boolean) {
    if (right) {
      m.shield = false; m.bubble?.removeFromParent(); m.bubble = null; m.stun = 5.5; m.puppet.act('hit', 0.5); this.target = m; this.auto = true;
      const c = m.chest; this.fx.spark(c.x, c.y, c.z, '#ffb05c', { n: 70, speed: 8, size: 0.4, life: 0.9 }); this.fx.ring(c.x, c.z, 6, '#ffb05c', 0.7); sfx('win'); this.ui.log(tr('The claim falls apart. {0} is stunned!', m.name), 'good');
    } else {
      m.hp = Math.min(m.max, m.hp + m.max * 0.04); this.s.hp = Math.max(1, this.s.hp - this.stats.hp * 0.12); this.me.hp = this.s.hp; this.me.puppet.hurt(); sfx('no'); this.ui.log(tr('It grows more certain and your head spins.'), 'bad');
      this.after(0.8, () => { if (!m.dead && m.shield && !this.me.dead) this.ui.claim(m); });
    }
  }
  private kill(m: MobUnit, mine: boolean) {
    m.dead = true; m.gone = 0; m.foe = null; m.puppet.act('die'); m.bubble?.removeFromParent(); m.bubble = null;
    if (this.target === m) { this.target = null; if (mine) { const n = this.mobs.find((o) => !o.dead && o.foe === this.me && dist(o.pos, this.me.pos) < 9); if (n) this.target = n; else this.auto = false; } }
    if (!mine) return;
    const g = m.spec.gold, gap = this.s.level - m.spec.level; this.gain(Math.max(1, Math.round(m.spec.xp * (gap > 3 ? Math.max(0.2, 1 - (gap - 3) * 0.2) : 1))), 0);
    this.drop(m.pos, null, g[0] + Math.floor(Math.random() * (g[1] - g[0] + 1)));
    for (const [id, p] of m.spec.loot) if (Math.random() < p) { const q = Math.random(), slot = ITEMS[id].slot; this.drop(m.pos, { id, n: 1, r: (!slot ? 0 : m.spec.boss ? (q < 0.3 ? 3 : 2) : q < 0.03 ? 3 : q < 0.14 ? 2 : q < 0.42 ? 1 : 0) as Rarity }, 0); }
    this.progress('kill', m.key);
    if (m.spec.boss) { this.ui.banner(tr('Victory!'), m.spec.falls ?? ''); sfx('win'); }
  }
  private drop(at: THREE.Vector3, item: Stack | null, gold: number) {
    const mesh = new THREE.Group(), body = prop(item ? ITEMS[item.id].model ?? item.id : 'coins', item ? ITEMS[item.id].tint : null), wear = item && ITEMS[item.id].slot, color = item ? RARITY[item.r].color : '#ffd45c';
    if (wear === 'weapon') { body.rotation.z = 0.9; body.position.y = 0.45; body.scale.setScalar(1.05); } else { body.scale.setScalar(item ? 1.35 : 1); body.position.y = 0.12; }
    mesh.add(body);
    if (wear) { const r = item.r, b = new THREE.Mesh(new THREE.CylinderGeometry(0.1 + r * 0.04, 0.16 + r * 0.05, 1.6 + r * 1.1, 12, 1, true).translate(0, 0.8 + r * 0.55, 0), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide })); mesh.add(b); }
    const a = Math.random() * 6.28, r = 0.5 + Math.random() * 1.1; let x = at.x + Math.cos(a) * r, z = at.z + Math.sin(a) * r; if (blocked(x, z)) { x = at.x; z = at.z; }
    const d: Drop = { item, gold, mesh, pos: new THREE.Vector3(x, height(x, z), z), t: 0 }; mesh.position.copy(at); this.drops.push(d); this.scene.add(mesh);
  }
  private pickUp(d: Drop) {
    if (d.item && !this.give(d.item)) { if (d.t > 1) { this.ui.toast(tr('Your bag is full'), 'bad'); d.t = -4; } return; }
    this.drops.splice(this.drops.indexOf(d), 1); d.mesh.removeFromParent();
    if (d.gold) { this.s.gold += d.gold; this.fx.text(this.me.head, tr('+{0} gold', d.gold), 'gold', this.camera); this.ui.refresh(); }
    if (d.item) { const it = ITEMS[d.item.id]; this.ui.loot(d.item); this.ui.log(tr('You pick up {0}.', it.name), 'loot', RARITY[d.item.r].color); }
    this.fx.spark(d.pos.x, d.pos.y + 0.4, d.pos.z, d.item ? RARITY[d.item.r].color : '#ffd45c', { n: 9, up: 2.4 }); sfx('coin');
  }

  cast(i: number) {
    const k = SKILLS[i], s = this.s; if (this.me.dead || this.paused) return;
    if (s.level < k.level) return this.ui.toast(tr('{0} unlocks at level {1}', k.name, k.level));
    if ((this.cool[k.id] ?? 0) > 0 || this.me.puppet.busy && this.swing > 0.3) return;
    if (s.mp < k.mp) { sfx('no'); return this.ui.toast(tr('Not enough MP'), 'bad'); }
    const t = this.stats, me = this.me;
    if (k.id === 'slash' || k.id === 'nova') {
      if (!(this.target instanceof MobUnit) || this.target.dead) this.target = this.nearest();
      const m = this.target as MobUnit | null; if (!m) return this.ui.toast(tr('No target'));
      const reach = k.id === 'nova' ? 12 : t.range + m.size + 0.6;
      if (dist(m.pos, me.pos) > reach) { this.auto = true; this.stop(); return this.ui.toast(tr('Too far away')); }
      me.look(m.pos.x, m.pos.z); this.auto = true; this.swing = 0.6;
      if (k.id === 'slash') { me.puppet.strike(1.1); this.after(0.2, () => { this.fx.slash(me.pos, me.want, k.color, 2.4); if (t.shot) this.fx.shoot(me.chest, () => m.chest, k.color, () => this.strike(m, 1.9, k.color)); else this.strike(m, 1.9, k.color); }); }
      else { me.puppet.act('cast', 1.2); const { x, z } = m.pos; this.fx.ring(x, z, 4, k.color, 0.8); this.after(0.3, () => this.fx.star(x, z, k.color, () => { for (const o of this.alive()) if (Math.hypot(o.pos.x - x, o.pos.z - z) < 4.4 + o.size) this.strike(o, 3.2, k.color); })); }
    } else if (k.id === 'spin') {
      me.puppet.act('spin'); this.swing = 0.7; this.fx.slash(me.pos, me.face, k.color, 3, true);
      for (const w of [0.2, 0.48]) this.after(w, () => { for (const o of this.alive()) if (dist(o.pos, me.pos) < 3.2 + o.size) { this.strike(o, 0.7, k.color); this.target ??= o; } });
    } else { if (s.hp >= t.hp) return this.ui.toast(tr('Already at full health')); me.puppet.act('cast', 1.2); this.swing = 0.5; this.heal(t.hp * 0.4); this.fx.beam(me.pos.x, me.pos.z, k.color, 0.9, 1); sfx('win'); }
    s.mp -= k.mp; this.cool[k.id] = k.cd;
  }

  private harm(n: number, by: MobUnit) {
    if (this.me.dead) return;
    const t = this.stats, d = Math.max(1, Math.round(n * (0.88 + Math.random() * 0.24) * 40 / (40 + t.def)));
    this.s.hp -= d; this.me.hp = this.s.hp; this.fight = 6; this.me.puppet.hurt(); this.fx.text(this.me.head, '-' + d, 'taken', this.camera); this.ui.hurt();
    if (!this.me.puppet.busy && this.swing <= 0.2) this.me.puppet.act('hit');
    if (!this.target && !this.path.length) { this.target = by; this.auto = true; }
    if (this.s.hp <= 0) {
      this.s.hp = 0; this.me.hp = 0; this.me.dead = true; this.stop(); this.auto = false; this.target = null; this.me.puppet.act('die'); sfx('no'); this.ui.log(tr('{0} defeated you.', by.name), 'bad');
      for (const m of this.mobs) if (m.foe === this.me) { m.foe = null; m.back = true; }
      this.after(1.3, () => this.ui.fallen(by.name));
    }
  }
  wake() { const t = this.stats; this.s.hp = t.hp; this.s.mp = t.mp; this.me.dead = false; this.clampBars(); this.me.puppet.revive(); this.me.place(0, 38, PI); this.fx.beam(0, 38, '#9fe8ff'); this.ui.refresh(); this.save(); }
  private after(t: number, f: () => void) { this.later.push({ t, f }); }

  // --- quests --------------------------------------------------------------------------------------------------
  status(q: Quest): 'locked' | 'open' | 'on' | 'ready' | 'done' {
    const st = this.s.quests[q.id];
    if (st?.done) return 'done';
    if (st) return q.goals.every((g, i) => st.got[i] >= g.n) ? 'ready' : 'on';
    return this.s.level >= q.level && (!q.after || this.s.quests[q.after]?.done) ? 'open' : 'locked';
  }
  mark(id: string): '' | '!' | '?' | '…' {
    let m: '' | '!' | '?' | '…' = '';
    for (const q of QUESTS) { const s = this.status(q), end = q.to ?? q.from; if (s === 'ready' && end === id) return '?'; if (s === 'open' && q.from === id) m = '!'; else if (s === 'on' && end === id && !m) m = '…'; }
    return m;
  }
  accept(q: Quest) { this.s.quests[q.id] = { got: q.goals.map(() => 0) }; this.checkItems(); this.ui.log(tr('Quest accepted: {0}', q.name), 'quest'); this.ui.refresh(); this.save(); sfx('click'); }
  progress(kind: string, what: string, n = 1) {
    for (const q of QUESTS) if (this.status(q) === 'on') q.goals.forEach((g, i) => {
      const st = this.s.quests[q.id]; if (g.kind !== kind || g.what !== what || st.got[i] >= g.n) return;
      st.got[i] = Math.min(g.n, st.got[i] + n); this.ui.log(`${q.name}: ${st.got[i]}/${g.n}`, 'quest'); if (this.status(q) === 'ready') { this.ui.toast(tr('{0}: ready to hand in', q.name), 'good'); sfx('win'); }
    });
    this.ui.refresh();
  }
  hand(id: string) { const st = this.s.quests[id]; if (!st || st.done) return; st.got[0] = 1; this.ui.refresh(); this.save(); sfx('win'); }
  private checkItems() { for (const q of QUESTS) { const st = this.s.quests[q.id]; if (st && !st.done) q.goals.forEach((g, i) => { if (g.kind === 'item') st.got[i] = Math.min(g.n, this.count(g.what)); }); } }
  finish(q: Quest) {
    const need = q.items?.filter(([id]) => !(ITEMS[id].stack && this.count(id))).length ?? 0;
    if (this.s.bag.filter((b) => !b).length < need) { this.ui.toast(tr('Make room in your bag first'), 'bad'); return false; }
    for (const g of q.goals) if (g.kind === 'item') this.take(g.what, g.n);
    this.s.quests[q.id].done = true;
    for (const [id, n, r] of q.items ?? []) this.give({ id, n, r: r ?? 0 });
    this.ui.log(tr('Quest complete: {0}', q.name), 'quest'); this.gain(q.xp, q.gold); sfx('win'); this.save(); return true;
  }
  /** Walk to someone and talk, or to the portal when they live in another town. */
  visit(id: string) { const n = this.npcs.find((x) => x.who.id === id); if (n) this.talk(n); else this.gate(); }
  /** Walk to the portal and open the travel map. */
  gate() {
    const open = () => { this.stop(); this.me.look(PORTAL.x, PORTAL.z); this.ui.travel(); };
    if (this.atGate) open(); else { this.auto = false; if (!this.go(PORTAL.x + 3.2, PORTAL.z, open)) this.ui.toast(tr('Cannot get there from here')); }
  }
  get atGate() { return Math.hypot(this.me.pos.x - PORTAL.x, this.me.pos.z - PORTAL.z) < 4.6; }
  /** A town opens a level before its first monsters suit you. */
  open(z: Zone) { return this.s.level >= z.level[0] - 1 || z.id === 'golang'; }
  /** The town to suggest next: the nearest one with work left that suits the player's level. */
  get onward(): Zone | null { const i = ZONES.findIndex((z) => z.id === zone.id), left = (z: Zone) => QUESTS.some((q) => q.town === z.id && q.goals[0].kind !== 'repo' && !this.s.quests[q.id]?.done); if (left(zone)) return null; return ZONES.slice(i + 1).find(left) ?? ZONES.find(left) ?? null; }
  arrive() { this.me.dead = false; this.me.place(PORTAL.x + 4.2, PORTAL.z, PI / 2); this.fx.beam(this.me.pos.x, this.me.pos.z, '#8fe8ff', 0.75, 1.1); this.ui.refresh(); this.save(); }
  /** Walk to wherever a quest needs you next. */
  follow(q: Quest) {
    if (this.me.dead) return;
    const s = this.status(q), g = q.goals.find((x, i) => this.s.quests[q.id].got[i] < x.n), person = (id: string) => this.visit(id);
    if (q.town !== zone.id) return this.gate();
    if (s === 'ready' || !g || g.kind === 'quiz' || g.kind === 'repo') return person(q.to ?? q.from);
    if (g.kind === 'talk') return person(g.what);
    const near = LIFE[zone.id].mobs, key = g.kind === 'kill' ? g.what : near[0], list = this.alive().filter((m) => m.key === key || (g.kind === 'item' && !m.spec.boss && m.spec.level <= this.s.level)).sort((a, b) => dist(a.pos, this.me.pos) - dist(b.pos, this.me.pos)), m = list[0];
    const [x, z] = m ? [m.pos.x, m.pos.z] : [MOBS[key].zone[0].x, MOBS[key].zone[0].z + (MOBS[key].boss ? 12 : 0)];
    this.auto = false; if (!this.go(x, z, () => { this.stop(); if (m && !m.dead) this.click(m); })) this.ui.toast(tr('Cannot get there from here')); else this.prey = m ?? null;
  }

  // --- every frame ------------------------------------------------------------------------------------------------
  update(dt: number, steer: { x: number; z: number }) {
    for (let i = this.later.length - 1; i >= 0; i--) if ((this.later[i].t -= dt) <= 0) this.later.splice(i, 1)[0].f();
    if (!this.paused) { this.updateMe(dt, steer); for (const m of this.mobs) this.updateMob(m, dt); }
    for (const b of this.bots) this.updateBot(b, dt);
    for (const n of this.npcs) { const d = dist(n.pos, this.me.pos); if (d > 6) n.want = n.who.turn; if (d < 5.5 && !n.hailed) { n.hailed = true; n.puppet.act('wave'); } else if (d > 16) n.hailed = false; n.puppet.gaze = d < 8 ? this.me.head : null; n.sync(dt); }
    const eye = this.camera.position;
    for (const u of [this.me, ...this.mobs, ...this.bots, ...this.npcs]) { const d = u === this.me ? 0 : Math.hypot(u.pos.x - eye.x, u.pos.z - eye.z); u.puppet.root.visible = d < 74 && !(u instanceof MobUnit && u.dead && u.gone > 4); if (d < 74) u.puppet.update(dt); }
    for (const d of [...this.drops]) {
      d.t += dt; const k = Math.min(1, Math.max(0, d.t) / 0.45); d.mesh.position.x += (d.pos.x - d.mesh.position.x) * k * 0.4; d.mesh.position.z += (d.pos.z - d.mesh.position.z) * k * 0.4; d.mesh.position.y = d.pos.y + Math.sin(k * PI) * 1.2 + (d.item ? 0.12 + Math.sin(d.t * 2.4) * 0.06 : 0); if (d.item) d.mesh.rotation.y += dt * 1.4;
      if (!this.me.dead && d.t > 0.6 && dist(d.pos, this.me.pos) < 1.7) this.pickUp(d); else if (d.t > 90) { this.drops.splice(this.drops.indexOf(d), 1); d.mesh.removeFromParent(); }
    }
    if (!this.started) return;
    if ((this.saved += dt) > 6) { this.saved = 0; this.save(); }
    if ((this.chat -= dt) < 0) { this.chat = 14 + Math.random() * 22; const b = pick(this.bots); const own = LIFE[zone.id].chat; this.ui.say(b.name, pick(own.length && Math.random() < 0.6 ? own : zone.id === 'golang' ? CHATTER : CHATTER.slice(-9))); }
  }

  private updateMe(dt: number, steer: { x: number; z: number }) {
    const { me, s } = this, t = this.stats, p = me.puppet;
    for (const k of Object.keys(this.cool)) this.cool[k] = Math.max(0, this.cool[k] - dt);
    this.swing -= dt; this.fight -= dt;
    if (me.dead) { this.vel.set(0, 0); this.going = 0; me.sync(dt); return; }
    p.ready = this.fight > 0 || (this.auto && this.target instanceof MobUnit);
    if ((this.sinceHeal += dt) > 1) { this.sinceHeal = 0; const calm = this.fight <= 0; if (s.hp < t.hp) { s.hp = Math.min(t.hp, s.hp + t.hp * (calm ? 0.035 : 0.004)); } s.mp = Math.min(t.mp, s.mp + (calm ? t.mp * 0.04 : 1.2)); me.hp = s.hp; }
    const v = 5.4; let moving = false; const hold = this.swing > 0.35 && p.busy, { vel } = this;
    if (steer.x || steer.z) {
      this.stop(); if (blocked(me.pos.x, me.pos.z)) this.free();
      const k = hold && this.target ? 0.5 : 1; vel.x += (steer.x * v * k - vel.x) * Math.min(1, dt * 13); vel.y += (steer.z * v * k - vel.y) * Math.min(1, dt * 13); this.going = vel.length();
      slide(me.pos, vel.x * dt, vel.y * dt); me.want = Math.atan2(steer.x, steer.z); moving = true;
    } else if (this.path.length) {
      if (this.prey && !this.prey.dead && dist(this.prey.pos, me.pos) < t.range + this.prey.size + 1) return this.click(this.prey);
      const last = this.path.length === 1 ? Math.hypot(this.path[0][0] - me.pos.x, this.path[0][1] - me.pos.z) : 99; this.going = Math.min(v, this.going + 26 * dt, Math.sqrt(2 * 24 * last) + 1.2); vel.set(0, 0);
      let left = this.going * dt;
      while (left > 0 && this.path.length) { const [x, z] = this.path[0], d = Math.hypot(x - me.pos.x, z - me.pos.z); if (d > 0.05) me.want = Math.atan2(x - me.pos.x, z - me.pos.z); if (d <= left) { me.pos.x = x; me.pos.z = z; left -= d; this.path.shift(); } else { me.pos.x += (x - me.pos.x) / d * left; me.pos.z += (z - me.pos.z) / d * left; left = 0; } }
      moving = true; if (!this.path.length) { const f = this.then; this.then = null; f?.(); }
    } else if (this.auto && this.target instanceof MobUnit) {
      const m = this.target, d = dist(m.pos, me.pos);
      if (m.dead) { this.target = null; this.auto = false; }
      else if (d > t.range + m.size) {
        if (!p.busy || this.swing <= 0.3) {
          this.reroute -= dt; this.going = Math.min(v, this.going + 26 * dt); vel.set(0, 0); const straight = Math.min(d - (t.range + m.size) * 0.85, this.going * dt);
          if (d < 9 && slide(me.pos, (m.pos.x - me.pos.x) / d * straight, (m.pos.z - me.pos.z) / d * straight)) { me.look(m.pos.x, m.pos.z); moving = true; this.trapped += dt; }
          else if (this.reroute <= 0) { this.reroute = 0.5; const way = route(me.pos.x, me.pos.z, m.pos.x, m.pos.z); if (way.length) { this.path = way.slice(0, 1); this.then = null; moving = true; } }
          if (this.trapped > 1.6) { this.trapped = 0; const way = route(me.pos.x, me.pos.z, m.pos.x, m.pos.z); this.path = way.slice(0, 2); }
        }
      } else { this.trapped = 0; me.look(m.pos.x, m.pos.z); if (this.swing <= 0 && !m.shield) { this.swing = t.speed; p.strike(Math.max(1, 0.62 / t.speed)); const color = t.shot ?? '#ffffff'; this.after(0.19, () => { if (me.dead) return; if (t.shot) { this.fx.shoot(me.chest, () => m.chest, color, () => this.strike(m, 1, color)); } else { this.fx.slash(me.pos, me.want, color); if (dist(m.pos, me.pos) < t.range + m.size + 1.2) this.strike(m, 1); } }); } }
    }
    if (!moving) { this.going = 0; if (vel.lengthSq() > 0.05) { slide(me.pos, vel.x * dt, vel.y * dt); vel.multiplyScalar(Math.max(0, 1 - dt * 15)); } }      // a short run-out
    if (p.stepped) { p.stepped = false; if (moving) { sfx('step'); if (!this.inTown) this.fx.spark(me.pos.x, me.pos.y + 0.08, me.pos.z, '#8a7a55', { n: 2, speed: 0.6, up: 0.7, size: 0.25, life: 0.35, fall: 1 }); } }
    const talk = this.target ? null : this.near(); p.gaze = this.target && !this.target.dead ? this.target.chest : talk ? talk.head : null;
    for (const m of this.mobs) if (!m.dead) {   // nobody walks through a monster
      const q = dist(m.pos, me.pos), min = m.size * 0.95 + 0.3; if (q >= min) continue;
      let a = q > 0.01 ? Math.atan2(me.pos.x - m.pos.x, me.pos.z - m.pos.z) : 0;
      if (this.path.length) {                  // step around it, on the side nearer to the way ahead
        const [gx, gz] = this.path[0], side = (me.pos.z - m.pos.z) * (gx - me.pos.x) - (me.pos.x - m.pos.x) * (gz - me.pos.z); a += (side < 0 ? -1 : 1) * v * dt / min;
        if (Math.hypot(gx - m.pos.x, gz - m.pos.z) < min + 0.1) { this.path.shift(); if (!this.path.length) { const f = this.then; this.then = null; f?.(); } }   // it stands on the spot
      }
      const x = m.pos.x + Math.sin(a) * min, z = m.pos.z + Math.cos(a) * min; if (!blocked(x, z)) { me.pos.x = x; me.pos.z = z; }
    }
    me.sync(dt);
  }
  private free() { this.unstick(this.me.pos); }
  private unstick(p: THREE.Vector3) { if (!blocked(p.x, p.z)) return; for (let r = 0.5; r < 8; r += 0.5) for (let a = 0; a < 6.28; a += 0.5) if (!blocked(p.x + Math.cos(a) * r, p.z + Math.sin(a) * r)) { p.x += Math.cos(a) * r; p.z += Math.sin(a) * r; return; } }

  private updateMob(m: MobUnit, dt: number) {
    const s = m.spec, p = m.puppet;
    if (m.dead) { m.gone += dt; if (m.gone > 2.4) p.root.position.y = m.pos.y - (m.gone - 2.4) * 0.9; if (m.gone > s.respawn && (dist(m.pos, this.me.pos) > 9 || s.boss)) { m.dead = false; m.hp = m.max; m.back = m.shield = false; m.steps = 0; m.stun = 0; p.revive(); this.settle(m); } return; }
    const far = dist(m.pos, this.me.pos);
    if (far > 80) return;
    if (m.stun > 0) { m.stun -= dt; if (Math.random() < 0.2) this.fx.spark(m.pos.x, m.pos.y + m.tall, m.pos.z, '#ffe45c', { n: 1, speed: 1.6, up: 0.4, fall: 0 }); m.sync(dt); return; }
    if (m.shield) { if (m.bubble) m.bubble.scale.setScalar(1 + Math.sin(performance.now() / 200) * 0.03); m.look(this.me.pos.x, this.me.pos.z); m.sync(dt); return; }
    const away = Math.hypot(m.pos.x - m.home.x, m.pos.z - m.home.z);
    if (m.foe && (m.foe.dead || away > m.home.r + (s.boss ? 17 : 15))) { m.foe = null; m.back = true; }
    if (m.back) { m.hp = Math.min(m.max, m.hp + m.max * dt * 0.5); if (away < m.home.r * 0.7 || (m.stuck += dt) > 9) { m.back = false; m.stuck = 0; m.steps = 0; m.hp = m.max; } }
    else if (!m.foe && s.angry && !this.me.dead && far < s.sight && this.started && !this.inTown) { m.foe = this.me; if (s.boss) { p.act('roar'); this.ui.banner(s.name, s.greets ?? ''); m.wait = 1.6; } }
    m.next -= dt; m.wait -= dt;
    let goal: [number, number] | null = null, speed = s.speed, moving = false;
    if (m.back) goal = [m.home.x, m.home.z];
    else if (m.foe) {
      const f = m.foe, d = dist(f.pos, m.pos), hit = s.range + f.size * 0.5;
      if (s.boss && (m.stomp -= dt) < 0 && d < 11 && !p.busy) { m.stomp = 7.5; m.wait = 1.7; const { x, z } = f.pos; this.fx.warn(x, z, 3.6, 1.15); p.act('roar', 1.4); this.after(1.15, () => { if (m.dead || m.shield) return; this.fx.ring(x, z, 5, '#ff7a3c', 0.5); this.fx.spark(x, height(x, z) + 0.3, z, '#ff9d4c', { n: 40, speed: 6, up: 4, size: 0.4 }); sfx('hit'); if (Math.hypot(this.me.pos.x - x, this.me.pos.z - z) < 3.7) this.harm(s.atk * 1.7, m); }); }
      else if (d > hit) { if (m.wait <= 0) goal = [f.pos.x, f.pos.z]; }
      else if (m.next <= 0 && !p.busy && m.wait <= 0) { m.next = s.every; p.act('attack'); this.after(p.length('attack') * 0.5, () => { if (m.dead || m.stun > 0 || m.shield || f.dead) return; if (dist(f.pos, m.pos) < hit + 0.7) { if (f === this.me) this.harm(s.atk, m); else { f.hp -= s.atk; f.puppet.hurt(); } } }); }
      m.look(f.pos.x, f.pos.z);
    } else if (m.goal) { goal = m.goal; speed *= 0.5; if (Math.hypot(goal[0] - m.pos.x, goal[1] - m.pos.z) < 0.5 || m.wait < -7) { m.goal = null; m.wait = 2 + Math.random() * 6; goal = null; } }
    else if (m.wait < 0) { const a = Math.random() * 6.28, r = Math.random() * m.home.r; m.goal = [m.home.x + Math.cos(a) * r, m.home.z + Math.sin(a) * r]; m.wait = 0; }
    if (goal && !(p.busy && m.foe)) {
      const dx = goal[0] - m.pos.x, dz = goal[1] - m.pos.z, d = Math.hypot(dx, dz) || 1; m.want = Math.atan2(dx, dz);
      if (blocked(m.pos.x, m.pos.z)) { m.pos.x += (m.home.x - m.pos.x) * dt * 0.3; m.pos.z += (m.home.z - m.pos.z) * dt * 0.3; }
      m.rush = Math.max(0.3, m.rush + (speed * facing(m) - m.rush) * Math.min(1, dt * 5)); moving = slide(m.pos, dx / d * m.rush * dt, dz / d * m.rush * dt); if (!moving) m.goal = null;
      for (const o of this.mobs) if (o !== m && !o.dead) { const q = dist(o.pos, m.pos), min = o.size + m.size; if (q < min && q > 0.01) { const k = (min - q) * 0.5 / q, x = m.pos.x + (m.pos.x - o.pos.x) * k, z = m.pos.z + (m.pos.z - o.pos.z) * k; if (!blocked(x, z)) { m.pos.x = x; m.pos.z = z; } } }
    }
    if (!moving) m.rush = 0; p.gaze = m.foe ? m.foe.chest : far < 7 && !this.me.dead ? this.me.chest : null;
    m.sync(dt);
  }

  /** The simulated adventurers: stroll about town and pick on slimes. */
  private updateBot(b: Bot, dt: number) {
    const p = b.puppet; b.next -= dt; b.wait -= dt;
    if (b.hp <= 0 && !b.dead) { b.dead = true; b.wait = 6; p.act('die'); }
    if (b.dead) { if (b.wait < 0) { b.dead = false; b.hp = b.max; b.foe = null; b.path = []; p.revive(); b.place(FOUNTAIN.x + 6, FOUNTAIN.z - 5); } return; }
    let moving = false; b.rush = Math.min(4.5 * facing(b) + 0.1, b.rush + 14 * dt);
    if (b.foe && (b.foe.dead || b.foe.foe === this.me || this.target === b.foe)) { if (b.foe.foe === b) b.foe.foe = null; b.foe = null; b.wait = 1 + Math.random() * 2; }
    if (b.foe) {
      const m = b.foe, d = dist(m.pos, b.pos), range = ITEMS[b.weapon].range! + 0.4; b.look(m.pos.x, m.pos.z);
      if (d > range) moving = slide(b.pos, (m.pos.x - b.pos.x) / d * b.rush * dt, (m.pos.z - b.pos.z) / d * b.rush * dt);
      else if (b.next < 0) { b.next = 1.1; p.strike(); m.foe ??= b; const shot = ITEMS[b.weapon].shot, land = () => { if (m.dead) return; m.hp -= Math.max(6, m.max * 0.05) * (0.8 + Math.random() * 0.6); m.puppet.hurt(); this.fx.spark(m.chest.x, m.chest.y, m.chest.z, '#fff', { n: 5 }); if (m.hp <= 0) this.kill(m, m.foe === this.me); }; this.after(0.2, () => { if (shot) this.fx.shoot(b.chest, () => m.chest, shot, land); else { this.fx.slash(b.pos, b.face, '#fff', 1.4); land(); } }); }
    } else if (b.path.length) {
      const [x, z] = b.path[0], d = Math.hypot(x - b.pos.x, z - b.pos.z), k = b.rush * dt; b.want = Math.atan2(x - b.pos.x, z - b.pos.z); if (d <= k) b.path.shift(); else { b.pos.x += (x - b.pos.x) / d * k; b.pos.z += (z - b.pos.z) / d * k; } moving = true;
      if (!b.path.length) b.wait = 2 + Math.random() * 6;
    } else if (b.wait < 0) {
      b.hp = Math.min(b.max, b.hp + 40); b.wait = 1;
      const m = this.mobs.find((o) => o.key === LIFE[zone.id].mobs[0] && !o.dead && !o.foe && dist(o.pos, b.pos) < 13);
      if (m && Math.random() < 0.8) b.foe = m;
      else { const spot = Math.random() < 0.5 ? pick([[-20, 6], [24, 4], [12, -6], [-12, -4]]) : pick([[7, 44], [-8, 56], [0, 30], [2, 64], [-22, 50], [20, 50], [10, 38]]); b.path = route(b.pos.x, b.pos.z, spot[0] + Math.random() * 4 - 2, spot[1] + Math.random() * 4 - 2); }
    }
    if (!moving) b.rush = 0; p.ready = !!b.foe; p.gaze = b.foe ? b.foe.chest : dist(b.pos, this.me.pos) < 4 ? this.me.head : null; b.sync(dt);
  }

  /** The name of the place you are in. */
  get place() { const { x, z } = this.me.pos; const p = zone.places; return this.inTown ? zone.name : Math.hypot(x - ARENA.x, z - ARENA.z) < ARENA.r + 4 ? p.ruin : z > -20 ? p.meadow : z > -46 && Math.abs(x) < 16 ? p.watch : x < 0 ? p.west : p.east; }
}
