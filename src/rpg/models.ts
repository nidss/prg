import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { Zone } from './zones';

export const time = { value: 0 };

/** A shift of all the colours of a model: hue in degrees, saturation and lightness as factors. */
export interface Tint { hue: number; sat: number; light: number }
const TURN = `uniform vec3 turn; vec3 shift(vec3 c) {
  float y = dot(c, vec3(.299, .587, .114)), i = dot(c, vec3(.596, -.274, -.322)), q = dot(c, vec3(.211, -.523, .312)), a = -turn.x;
  vec2 v = mat2(cos(a), sin(a), -sin(a), cos(a)) * vec2(i, q) * turn.y;
  return clamp(vec3(y + .956 * v.x + .621 * v.y, y - .272 * v.x - .647 * v.y, y - 1.106 * v.x + 1.703 * v.y) * turn.z, 0., 1.); }`;

/** What is missing from the alpha of a vertex says how shiny it is: cloth 0, hair in the middle, metal near 1. A full 1 is a lamp, which no shadow falls on. */
const GLOSS = `
  #if defined(USE_COLOR_ALPHA) && NUM_DIR_LIGHTS > 0
    float gloss = 1. - vColor.a;
    if (gloss > .97) outgoingLight = diffuseColor.rgb * 1.1;
    else if (gloss > .05) {
      vec3 eye = normalize(vViewPosition), sunny = directionalLights[0].direction; float hit = max(0., dot(normal, normalize(sunny + eye)));
      if (gloss > .55) { float sky = smoothstep(-.35, .95, reflect(-eye, normal).y); outgoingLight = mix(outgoingLight, diffuseColor.rgb * (.5 + .85 * sky), .55) + (diffuseColor.rgb + .35) * pow(hit, 46.) * .85; }
      else outgoingLight += (diffuseColor.rgb * .75 + .12) * (pow(hit, 22.) * gloss * .95 + pow(hit, 5.) * gloss * .16);
    }
  #endif`;

/** Painted matte surface with softened shadows and a light along the edges, which lifts characters off the background. */
export function paint(rim = 0, tint: Tint | null = null) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true });
  m.onBeforeCompile = (s) => {
      if (tint) {
        s.uniforms.turn = { value: new THREE.Vector3(tint.hue * Math.PI / 180, tint.sat, tint.light) };
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + TURN).replace('#include <color_fragment>', '#include <color_fragment>\n#ifdef USE_COLOR_ALPHA\nif (vColor.a > .4)\n#endif\ndiffuseColor.rgb = shift(diffuseColor.rgb);');
      }
      s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', !rim ? GLOSS + '\n#include <opaque_fragment>' : `
        float edge = pow(1. - max(0., dot(normalize(vViewPosition), normal)), 3.);
        outgoingLight = mix(outgoingLight, diffuseColor.rgb * vec3(1.12, 1.06, 1.04), .42);
        outgoingLight += edge * ${rim.toFixed(2)} * vec3(.75, .85, 1.) * (diffuseColor.rgb * .6 + .4);${GLOSS}
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'rim' + rim + (tint ? 'tint' : '');
  return m;
}
const still = paint();

type Kit = Record<string, THREE.BufferGeometry>;
interface Rigged { scene: THREE.Object3D; clips: { name: string; up: THREE.AnimationClip; low: THREE.AnimationClip | null }[] }
/** People have their clips cut in two at the waist, so that they can strike while the legs keep running. */
const LEGS = /^(root|hips|leg|shin|foot)/;
const cut = (c: THREE.AnimationClip, legs: boolean) => new THREE.AnimationClip(c.name, c.duration, c.tracks.filter((t) => LEGS.test(t.name) === legs));
export const kit: Kit = {};
const rigs: Record<string, Rigged> = {};
/** Models of each town that replace the shared ones of the same name. */
const local: Record<string, Kit> = {};
const SHARED = ['nature', 'gear', 'gear2'], loader = new GLTFLoader(), waiting = new Map<string, Promise<void>>();

function fetchModel(n: string) {
  let p = waiting.get(n);
  if (!p) {
    // Count up when the movements in the models change: the code needs the matching files, not older ones a browser still holds
    p = loader.loadAsync(`models/${n}.glb?v=3`).then((g) => {
      const set = SHARED.includes(n) ? kit : n.startsWith('town-') ? (local[n.slice(5)] = {}) : null;
      if (set) g.scene.traverse((o) => { if (o instanceof THREE.Mesh) set[o.name] = o.geometry; }); else rigs[n] = { scene: g.scene, clips: g.animations.map((c) => n === 'hero' ? { name: c.name, up: cut(c, false), low: cut(c, true) } : { name: c.name, up: c, low: null }) };
    });
    p.catch(() => waiting.delete(n));          // a failed download may be tried again
    waiting.set(n, p);
  }
  return p;
}
/** Fetch what a town needs, and on the first call what every town shares. */
export async function loadModels(zone: Zone, progress: (part: number) => void) {
  const list = ['hero', ...SHARED, ...zone.rigs, 'town-' + zone.set];
  let done = 0;
  await Promise.all(list.map(async (n) => { await fetchModel(n); progress(++done / list.length); }));
}
/** A building or plant as this town makes it. */
export const shape = (zone: Zone, name: string): THREE.BufferGeometry | undefined => local[zone.set]?.[name] ?? kit[name];

/** Items that borrow the model of another one; filled in by the item list. */
export const AS: Record<string, string> = {};
/** A single prop, such as a weapon or something lying on the ground. */
const dyes = new Map<string, THREE.Material>();
function dyed(t: Tint) { const k = [t.hue, t.sat, t.light].join(); let m = dyes.get(k); if (!m) dyes.set(k, m = paint(0, t)); return m; }
export function prop(name: string, tint: Tint | null = null) {
  const m = new THREE.Mesh<THREE.BufferGeometry, THREE.Material>(kit[AS[name] ?? name], tint ? dyed(tint) : still);
  m.castShadow = true;
  return m;
}

export interface Look { hair: string; hairColor: string; top: string; legs: string; eyes?: string; suit?: string; cape?: string }
/** Which outfit model a suit uses and how it is recoloured; filled in by the item list. */
export const SUITS: Record<string, { base: string; tint: Tint | null }> = {};
export const HAIR = ['short', 'knot', 'bob', 'tail', 'long'];
/** Skin that an outfit leaves bare. */
const BARE: Record<string, string[]> = { knight: ['hands'], brawler: ['hands', 'bare_arms'], mage: ['hands', 'bare_legs'], ranger: ['hands', 'bare_legs'], shadow: [] };
export const EYES = ['#8a5fc0', '#3a86cc', '#3f9a70', '#c8843a', '#cf4a48', '#5c5a68', '#2f6fe0', '#e08a1c', '#a03be0', '#6cb52c'];

/** Ground covered in one round of a walk, and the most rounds a second, for a monster of scale 1. */
const STRIDE: Record<string, [length: number, most: number]> = { slime: [1.3, 1.7], raptor: [1.56, 2.6], tyrant: [2.44, 1.35], stego: [0.73, 1.5], crab: [1.1, 2.4], wisp: [2.4, 1.2], golem: [0.95, 1.3], shroom: [0.8, 2.4], serpent: [1.5, 1.8], drone: [2.4, 1.6], mammoth: [0.95, 1.35], dragon: [1.6, 1.15], glitch: [2.2, 1.4], bug: [0.95, 2.6], chat: [1.1, 2.4], popup: [2.2, 1.4], virus: [1.7, 2], bot: [0.95, 1.6], server: [0.95, 1.4] };
const WALK = 0.453, RUN = 1.79;
/** Movements that take the whole body, even on the run. */
const WHOLE = ['die', 'spin', 'roar', 'cheer'];
const clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep, X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion();

/** The two blows that follow each other, by what is in the hand. */
const STYLE: Record<string, [string, string]> = { sword: ['attack', 'attack2'], dagger: ['attack', 'stab2'], fist: ['jab', 'jab2'], bow: ['shoot', 'shoot'], staff: ['zap', 'zap'] };
/** Gestures that need no weapon: it stays lowered. */
const CALM = ['wave', 'cheer', 'hit', 'die'];
interface Act { up: THREE.AnimationAction; low: THREE.AnimationAction | null; long: number }
interface Shot { name: string; act: Act; w: number; legs: number; out: boolean }

/** An animated character or monster. The game says how fast it goes and what it does; how that looks is decided here. */
export class Puppet {
  readonly root = new THREE.Group();
  private readonly body: THREE.Object3D;
  private readonly mixer: THREE.AnimationMixer;
  private readonly acts: Record<string, Act> = {};
  private readonly parts: Record<string, THREE.SkinnedMesh> = {};
  private readonly mats: THREE.MeshLambertMaterial[] = [];
  private readonly bones: THREE.Skeleton[] = [];
  private held: { m: THREE.Object3D; up: THREE.Quaternion; down: THREE.Quaternion }[] = [];
  private armed = 0;
  private moves = STYLE.sword;
  private stance = 'guard';
  private flash = 0;
  readonly kind: string;

  /** Speed over the ground and speed of turning, set every frame. */
  pace = 0; spin = 0;
  /** In a fight people stand ready instead of at ease. */
  ready = false;
  /** Something to look at. */
  gaze: THREE.Vector3 | null = null;
  /** Set when a foot comes down; the reader clears it. */
  stepped = false;
  private phase = Math.random();
  private readonly mixOf: Record<string, number> = {};
  private rest = 'idle';
  private bored = 4 + Math.random() * 10;
  private shots: Shot[] = [];
  private other = false;
  private lean = 0; private leanV = 0; private bank = 0; private was = 0;
  private yaw = 0; private nod = 0;
  private readonly head: THREE.Object3D | undefined;
  private readonly headRest = new THREE.Quaternion();
  private readonly headPose = new THREE.Quaternion();
  private readonly sway = { value: new THREE.Vector3() };
  private readonly swayV = new THREE.Vector3();

  private readonly turn = new THREE.Vector3(0, 1, 1);

  constructor(kind: string, private readonly scale = 1, tint: Tint | null = null) {
    this.kind = kind;
    const body = this.body = clone(rigs[kind].scene);
    this.root.add(body);
    this.root.scale.setScalar(scale);
    const base = this.mat(tint), suit = kind === 'hero' ? this.mat({ hue: 0, sat: 1, light: 1 }) : base;
    if (suit !== base) { const make = suit.onBeforeCompile; suit.onBeforeCompile = (s, r) => { make.call(suit, s, r); s.uniforms.turn.value = this.turn; }; }
    body.traverse((o) => {
      if (!(o instanceof THREE.SkinnedMesh)) return;
      this.parts[o.name] = o;
      const same = this.bones.find((b) => b.bones.length === o.skeleton.bones.length && b.bones.every((x, i) => x === o.skeleton.bones[i] && b.boneInverses[i].equals(o.skeleton.boneInverses[i])));
      if (same) o.skeleton = same; else this.bones.push(o.skeleton);      // all parts move with one set of bones
      o.material = /^hair_(?!brow)/.test(o.name) ? this.loose(this.mat()) : /^(hair|top$|legs$|cloak$|iris$)/.test(o.name) ? this.mat() : /^(ranger|knight|mage|brawler|shadow)/.test(o.name) ? suit : base;
      o.castShadow = true; o.frustumCulled = false;
    });
    this.head = body.getObjectByName('head');
    if (this.head) { body.updateMatrixWorld(true); this.head.parent!.getWorldQuaternion(this.headRest); this.headPose.copy(this.head.quaternion); }
    this.mixer = new THREE.AnimationMixer(body);
    for (const c of rigs[kind].clips) this.acts[c.name] = { up: this.mixer.clipAction(c.up), low: c.low && this.mixer.clipAction(c.low), long: c.up.duration };
    for (const n of ['idle', 'guard', 'box', 'walk', 'run', 'look', 'stretch']) {
      const a = this.acts[n]; if (!a) continue; this.mixOf[n] = n === 'idle' ? 1 : 0;
      for (const x of [a.up, a.low]) if (x) { x.play(); x.time = Math.random() * a.long; if (n === 'walk' || n === 'run') x.timeScale = 0; else if (n === 'idle') x.timeScale = 0.9 + Math.random() * 0.2; }
    }
  }
  /** Hair whose ends trail behind the head. */
  private loose(m: THREE.MeshLambertMaterial) {
    const make = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      make.call(m, s, r); s.uniforms.sway = this.sway;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 sway;').replace('#include <begin_vertex>', `#include <begin_vertex>
        float low = clamp((1.32 - position.y) / .42, 0., 1.3); low *= low;
        transformed += low * vec3(sway.x * position.z, sway.y, sway.z - sway.x * position.x);`);
    };
    m.customProgramCacheKey = () => 'hair';
    return m;
  }
  private mat(tint: Tint | null = null) { const m = paint(0.22, tint); this.mats.push(m); return m; }

  wear(l: Look) {
    const own = l.suit ? SUITS[l.suit] : undefined, suit = l.suit && l.suit !== 'cloth' ? own?.base ?? l.suit : '', t = own?.tint;
    this.turn.set((t?.hue ?? 0) * Math.PI / 180, t?.sat ?? 1, t?.light ?? 1);
    const on = new Set(['skin', 'iris', ...(suit ? [suit, suit + '_hat', ...BARE[suit]] : ['hands', 'top', 'legs', 'boots'])]);
    for (const n of suit === 'mage' ? ['hair_hat'] : suit === 'shadow' ? ['hair_hood'] : ['hair_' + l.hair, 'tie_' + l.hair]) on.add(n);
    if (l.hair === 'short' || l.hair === 'knot') on.add('hair_brow_bold'); else on.add('hair_brow').add('lashes');
    if (l.cape && (!suit || suit === 'brawler')) on.add('cloak');
    for (const [n, p] of Object.entries(this.parts)) {
      p.visible = on.has(n);
      const c = n.startsWith('hair') ? l.hairColor : n === 'top' ? l.top : n === 'legs' ? l.legs : n === 'cloak' ? l.cape : n === 'iris' ? l.eyes ?? EYES[0] : '';
      if (c) (p.material as THREE.MeshLambertMaterial).color.set(c);
    }
  }

  hold(name: string | null) {
    for (const { m } of this.held) m.removeFromParent();
    this.held = []; const kind = name?.split('_')[0] ?? 'fist'; this.moves = STYLE[kind] ?? STYLE.sword; this.stance = kind === 'fist' ? 'box' : 'guard';
    if (!name || name === 'fist_new') return;          // the wraps are part of the outfit
    const rest = rigs.hero.scene, long = kind === 'bow' || (AS[name] ?? name) !== 'staff_star' && kind === 'staff';
    rest.updateMatrixWorld(true);
    for (const side of kind === 'fist' || kind === 'dagger' ? ['handR', 'handL'] : ['handR']) {
      const hand = rest.getObjectByName(side)!, m = prop(name), want = new THREE.Quaternion().setFromEuler(new THREE.Euler(kind === 'fist' ? 0 : kind === 'staff' || kind === 'bow' ? 0.12 : 1.45, 0, 0));
      const size = kind === 'fist' ? 1 : long ? 0.78 : kind === 'axe' ? 0.8 : 0.88, home = hand.getWorldQuaternion(new THREE.Quaternion()).invert(), up = home.clone().multiply(want), down = up.clone();
      if (kind === 'sword' || kind === 'axe' || kind === 'dagger') {          // at rest the blade hangs beside the leg, its tip just off the ground
        m.geometry.computeBoundingBox(); const drop = Math.min(0.86, 0.36 / (m.geometry.boundingBox!.max.y * size)), flat = Math.sqrt(1 - drop * drop), out = side === 'handR' ? -1 : 1;
        const y = new THREE.Vector3(out * flat * 0.72, -drop, flat * 0.694), z = new THREE.Vector3(out * 0.5, 0.35, 1).addScaledVector(y, -new THREE.Vector3(out * 0.5, 0.35, 1).dot(y)).normalize();
        down.setFromRotationMatrix(new THREE.Matrix4().makeBasis(y.clone().cross(z), y, z)).premultiply(home);
      }
      m.quaternion.copy(down); m.position.set(0, 0.065, 0); m.scale.setScalar(size);
      this.root.getObjectByName(side)!.add(m); this.held.push({ m, up, down });
    }
  }

  get busy() { return this.shots.some((s) => !s.out); }
  /** Do one thing, such as a blow or a cheer, and then go back to standing or walking. */
  act(name: string, speed = 1) {
    const a = this.acts[name]; if (!a) return;
    for (const s of this.shots) s.out = true;
    const old = this.shots.findIndex((s) => s.name === name); if (old >= 0) this.shots.splice(old, 1);
    for (const x of [a.up, a.low]) if (x) { x.reset().setLoop(THREE.LoopOnce, 1); x.timeScale = speed; x.clampWhenFinished = true; x.play().setEffectiveWeight(0); }
    this.shots.push({ name, act: a, w: 0, legs: 0, out: false });
  }
  /** Strike with what is in the hand; blades go right to left, then back. */
  strike(speed = 1) { this.other = !this.other; this.act(this.kind === 'hero' ? this.moves[this.other ? 1 : 0] : 'attack', speed); }
  length(name: string) { return this.acts[name]?.long ?? 0; }
  revive() { for (const s of this.shots) for (const x of [s.act.up, s.act.low]) x?.stop(); this.shots = []; this.pace = this.spin = this.was = 0; }

  /** Stand as if at rest, for a picture. */
  still() { const a = this.acts.idle; a.up.time = 0; if (a.low) a.low.time = 0; this.update(0.001); }
  hurt() { this.flash = 1; }
  /** How fast its movements run, for something that is slowed. */
  slow = 1;
  private faint = false;
  /** See-through, for a hero nobody notices. */
  ghost(on: boolean) { if (on === this.faint) return; this.faint = on; for (const m of this.mats) { m.transparent = on; m.opacity = on ? 0.32 : 1; m.needsUpdate = true; } for (const { m } of this.held) m.visible = !on; }
  update(dt: number) {
    dt *= this.slow; if (dt <= 0) return;
    const { acts, mixOf } = this, hero = this.kind === 'hero', v = this.pace / this.scale, near = (from: number, to: number, k: number) => from + (to - from) * Math.min(1, dt * k);

    // Standing, walking and running are mixed by speed, with both gaits kept in step
    const go = hero ? smooth(v, 0.12, 0.7) : smooth(v, 0.08, 0.5), fast = hero ? smooth(v, 1.3, 3.2) : 0, [len, most] = STRIDE[this.kind] ?? [1, 2];
    const turns = hero ? clamp(v / WALK, 0.9, 2.3) * (1 - fast) + clamp(v / RUN, 1.7, 3.1) * fast : clamp(v / len, 0.45, most), before = this.phase;
    if (go > 0.02) { this.phase = (this.phase + dt * turns) % 1; if (Math.floor(before * 2) !== Math.floor(this.phase * 2)) this.stepped = true; }
    if (hero) {
      if (go > 0.1 || this.ready || this.busy) { this.rest = this.ready ? this.stance : 'idle'; this.bored = 5 + Math.random() * 12; }
      else if (this.rest === 'guard' || this.rest === 'box') this.rest = 'idle';
      else if ((this.bored -= dt) < 0) {
        if (this.rest === 'idle') { this.rest = Math.random() < 0.7 ? 'look' : 'stretch'; const a = acts[this.rest]; a.up.time = a.low!.time = 0; this.bored = a.long - 0.3; } else { this.rest = 'idle'; this.bored = 7 + Math.random() * 14; }
      }
    }
    for (const n of Object.keys(mixOf)) if (n !== 'walk' && n !== 'run') mixOf[n] = near(mixOf[n], n === this.rest ? 1 : 0, 7);
    const still = Object.keys(mixOf).reduce((t, n) => t + (n === 'walk' || n === 'run' ? 0 : mixOf[n]), 0) || 1;

    // Single movements lie on top, the newest first; on the run they leave the legs alone
    let up = 1, low = 1;
    for (let i = this.shots.length - 1; i >= 0; i--) {
      const s = this.shots[i], left = (s.act.long - s.act.up.time) / Math.max(0.1, s.act.up.timeScale), last = s.name === 'die';
      if ((!last && left < 0.02) || (go > 0.3 && (s.name === 'cheer' || s.name === 'wave'))) s.out = true;       // no time to wave on the run
      const want = s.out || (!last && left < 0.18) ? 0 : 1; s.w += clamp(want - s.w, -dt / (s.out ? 0.1 : 0.18), dt / 0.07);
      s.legs = near(s.legs, WHOLE.includes(s.name) ? 1 : 1 - go, 14);
      const a = s.w * up, b = s.w * (s.act.low ? s.legs : 1) * low; up -= a; low -= b;
      s.act.up.setEffectiveWeight(a); s.act.low?.setEffectiveWeight(b);
      if (s.out && s.w <= 0) { s.act.up.stop(); s.act.low?.stop(); this.shots.splice(i, 1); }
    }
    for (const n of Object.keys(mixOf)) {
      const k = n === 'walk' ? go * (1 - fast) : n === 'run' ? go * fast : (1 - go) * mixOf[n] / still, a = acts[n];
      if (n === 'walk' || n === 'run') { a.up.time = this.phase * a.long; if (a.low) a.low.time = this.phase * a.long; }
      a.up.setEffectiveWeight(k * up); a.low?.setEffectiveWeight(k * low);
    }
    if (this.head) this.head.quaternion.copy(this.headPose);          // the mixer leaves alone what has not changed
    this.mixer.update(dt);

    // Lean into a start, back from a stop, and into turns
    const push = (v - this.was) / dt; this.was = v;
    this.leanV += ((clamp(push * 0.011, -0.2, 0.16) * low - this.lean) * 130 - this.leanV * 15) * Math.min(dt, 0.033); this.lean += this.leanV * Math.min(dt, 0.033);
    this.bank = near(this.bank, clamp(-this.spin * v * (hero ? 0.011 : 0.014), -0.2, 0.2) * low, 8);
    this.body.rotation.x = this.lean; this.body.rotation.z = this.bank;

    // Eyes on whoever matters
    if (this.head) {
      this.headPose.copy(this.head.quaternion); let yaw = 0, nod = 0;
      if (this.gaze) {
        const { x, y, z } = this.root.position, dx = this.gaze.x - x, dz = this.gaze.z - z, a = Math.atan2(dx, dz) - this.root.rotation.y, w = Math.atan2(Math.sin(a), Math.cos(a));
        if (Math.abs(w) < 1.9) { yaw = clamp(w, -0.95, 0.95); nod = clamp(-Math.atan2(this.gaze.y - y - (hero ? 1.12 : 1.2 * this.scale), Math.hypot(dx, dz) + 0.5), -0.4, 0.45); }
      }
      this.yaw = near(this.yaw, yaw, 5); this.nod = near(this.nod, nod, 5);
      q1.setFromAxisAngle(Y, this.yaw * up).multiply(q2.setFromAxisAngle(X, this.nod * up)); q2.copy(this.headRest).invert().multiply(q1).multiply(this.headRest); this.head.quaternion.premultiply(q2);
    }
    if (hero) {
      this.armed = near(this.armed, this.ready || this.shots.some((s) => !s.out && !CALM.includes(s.name)) ? 1 : 0, 16); for (const { m, up: a, down: b } of this.held) m.quaternion.slerpQuaternions(b, a, this.armed);
      const s = this.sway.value, d = this.swayV, h = Math.min(dt, 0.033), beat = Math.sin(this.phase * 4 * Math.PI) * go;
      d.x += ((clamp(-this.spin * 0.05, -0.4, 0.4) - s.x) * 110 - d.x * 9) * h; d.y += ((beat * (0.012 + 0.03 * fast) - s.y) * 260 - d.y * 16) * h; d.z += ((clamp(-v * 0.016 - push * 0.0016, -0.13, 0.08) - s.z) * 90 - d.z * 8) * h; s.addScaledVector(d, h);
    }

    if (this.flash > 0) {
      this.flash = Math.max(0, this.flash - dt * 6);
      for (const m of this.mats) m.emissive.setRGB(this.flash * 0.7, this.flash * 0.5, this.flash * 0.45);
    }
  }
  /** Free what belongs to this copy alone; geometry is shared. */
  dispose() { this.root.removeFromParent(); this.mats.forEach((m) => m.dispose()); this.bones.forEach((b) => b.dispose()); }
}
