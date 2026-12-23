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

/** Painted matte surface with softened shadows and a light along the edges, which lifts characters off the background. */
export function paint(rim = 0, tint: Tint | null = null) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true });
  if (rim || tint) {
    m.onBeforeCompile = (s) => {
      if (tint) {
        s.uniforms.turn = { value: new THREE.Vector3(tint.hue * Math.PI / 180, tint.sat, tint.light) };
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + TURN).replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = shift(diffuseColor.rgb);');
      }
      if (rim) s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `
        float edge = pow(1. - max(0., dot(normalize(vViewPosition), normal)), 3.);
        outgoingLight = mix(outgoingLight, diffuseColor.rgb * vec3(1.12, 1.06, 1.04), .42);
        outgoingLight += edge * ${rim.toFixed(2)} * vec3(.75, .85, 1.) * (diffuseColor.rgb * .6 + .4);
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'rim' + rim + (tint ? 'tint' : '');
  }
  return m;
}
const still = paint();

type Kit = Record<string, THREE.BufferGeometry>;
interface Rigged { scene: THREE.Object3D; clips: THREE.AnimationClip[] }
export const kit: Kit = {};
const rigs: Record<string, Rigged> = {};
/** Models of each town that replace the shared ones of the same name. */
const local: Record<string, Kit> = {};
const SHARED = ['town', 'nature', 'gear', 'gear2'], loader = new GLTFLoader(), waiting = new Map<string, Promise<void>>();

function fetchModel(n: string) {
  let p = waiting.get(n);
  if (!p) {
    p = loader.loadAsync(`models/${n}.glb`).then((g) => {
      const set = SHARED.includes(n) ? kit : n.startsWith('town-') ? (local[n.slice(5)] = {}) : null;
      if (set) g.scene.traverse((o) => { if (o instanceof THREE.Mesh) set[o.name] = o.geometry; }); else rigs[n] = { scene: g.scene, clips: g.animations };
    });
    p.catch(() => waiting.delete(n));          // a failed download may be tried again
    waiting.set(n, p);
  }
  return p;
}
/** Fetch what a town needs, and on the first call what every town shares. */
export async function loadModels(zone: Zone, progress: (part: number) => void) {
  const list = ['hero', ...SHARED, ...zone.rigs, ...(zone.set ? ['town-' + zone.set] : [])];
  let done = 0;
  await Promise.all(list.map(async (n) => { await fetchModel(n); progress(++done / list.length); }));
}
/** A building or plant as this town makes it. */
export const shape = (zone: Zone, name: string): THREE.BufferGeometry | undefined => local[zone.set]?.[name] ?? kit[name];

/** A single prop, such as a weapon or something lying on the ground. */
const dyes = new Map<string, THREE.Material>();
function dyed(t: Tint) { const k = [t.hue, t.sat, t.light].join(); let m = dyes.get(k); if (!m) dyes.set(k, m = paint(0, t)); return m; }
export function prop(name: string, tint: Tint | null = null) {
  const m = new THREE.Mesh<THREE.BufferGeometry, THREE.Material>(kit[name], tint ? dyed(tint) : still);
  m.castShadow = true;
  return m;
}

export interface Look { hair: string; hairColor: string; top: string; legs: string; eyes?: string; suit?: string; cape?: string }
/** Which outfit model a suit uses and how it is recoloured; filled in by the item list. */
export const SUITS: Record<string, { base: string; tint: Tint | null }> = {};
export const HAIR = ['bob', 'long', 'short', 'tail'];
export const EYES = ['#8a5fc0', '#3a86cc', '#3f9a70', '#c8843a', '#cf4a48', '#5c5a68'];

/** An animated character or monster. */
export class Puppet {
  readonly root = new THREE.Group();
  private readonly mixer: THREE.AnimationMixer;
  private readonly actions: Record<string, THREE.AnimationAction> = {};
  private readonly parts: Record<string, THREE.SkinnedMesh> = {};
  private readonly mats: THREE.MeshLambertMaterial[] = [];
  private readonly bones: THREE.Skeleton[] = [];
  private current = '';
  private once = '';
  private weapon: THREE.Object3D | null = null;
  private flash = 0;
  readonly kind: string;

  private readonly turn = new THREE.Vector3(0, 1, 1);

  constructor(kind: string, scale = 1, tint: Tint | null = null) {
    this.kind = kind;
    const body = clone(rigs[kind].scene);
    this.root.add(body);
    this.root.scale.setScalar(scale);
    const base = this.mat(tint), suit = kind === 'hero' ? this.mat({ hue: 0, sat: 1, light: 1 }) : base;
    if (suit !== base) { const make = suit.onBeforeCompile; suit.onBeforeCompile = (s, r) => { make.call(suit, s, r); s.uniforms.turn.value = this.turn; }; }
    body.traverse((o) => {
      if (!(o instanceof THREE.SkinnedMesh)) return;
      this.parts[o.name] = o;
      const same = this.bones.find((b) => b.bones.length === o.skeleton.bones.length && b.bones.every((x, i) => x === o.skeleton.bones[i] && b.boneInverses[i].equals(o.skeleton.boneInverses[i])));
      if (same) o.skeleton = same; else this.bones.push(o.skeleton);      // all parts move with one set of bones
      o.material = /^(hair|top$|legs$|cloak$|iris$)/.test(o.name) ? this.mat() : /^(ranger|knight|mage)/.test(o.name) ? suit : base;
      o.castShadow = true; o.frustumCulled = false;
    });
    this.mixer = new THREE.AnimationMixer(body);
    for (const c of rigs[kind].clips) this.actions[c.name] = this.mixer.clipAction(c);
    this.mixer.addEventListener('finished', () => { if (this.once !== 'die') this.once = ''; });
    this.play('idle');
    this.mixer.setTime(Math.random() * 2);
  }
  private mat(tint: Tint | null = null) { const m = paint(0.22, tint); this.mats.push(m); return m; }

  wear(l: Look) {
    const own = l.suit ? SUITS[l.suit] : undefined, suit = l.suit && l.suit !== 'cloth' ? own?.base ?? l.suit : '', t = own?.tint;
    this.turn.set((t?.hue ?? 0) * Math.PI / 180, t?.sat ?? 1, t?.light ?? 1);
    const on = new Set(suit ? ['skin', suit, suit + '_hat'] : ['skin', 'hands', 'top', 'legs', 'boots', 'hair_' + l.hair]);
    if (suit === 'ranger' || suit === 'mage') on.add('hair_hat');
    on.add('iris').add('hair_brow');
    if (l.cape) on.add('cloak');
    for (const [n, p] of Object.entries(this.parts)) {
      p.visible = on.has(n);
      const c = n.startsWith('hair') ? l.hairColor : n === 'top' ? l.top : n === 'legs' ? l.legs : n === 'cloak' ? l.cape : n === 'iris' ? l.eyes ?? EYES[0] : '';
      if (c) (p.material as THREE.MeshLambertMaterial).color.set(c);
    }
  }

  hold(name: string | null) {
    this.weapon?.removeFromParent();
    this.weapon = null;
    if (!name) return;
    const rest = rigs.hero.scene, hand = rest.getObjectByName('handR')!, m = prop(name);
    rest.updateMatrixWorld(true);
    const upright = /^(staff|bow)/.test(name);
    const want = new THREE.Quaternion().setFromEuler(new THREE.Euler(upright ? 0.12 : 1.25, 0, 0));
    m.quaternion.copy(hand.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(want));
    m.position.set(0, 0.055, 0);
    this.root.getObjectByName('handR')!.add(m);
    this.weapon = m;
  }

  get busy() { return this.once !== ''; }
  /** Loop a movement, or play one through once and then go back. */
  play(name: string, once = false, speed = 1) {
    if (!once && this.once) { this.current = this.once === 'die' ? this.current : name; return; }
    if (!once && this.current === name) { this.actions[name].timeScale = speed; return; }
    const next = this.actions[name];
    if (!next) return;
    for (const a of Object.values(this.actions)) if (a !== next && a.isRunning()) a.fadeOut(0.14);
    next.reset().setEffectiveWeight(1).fadeIn(once ? 0.06 : 0.16);
    next.timeScale = speed;
    next.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
    next.clampWhenFinished = once;
    next.play();
    if (once) this.once = name; else this.current = name;
  }
  length(name: string) { return this.actions[name]?.getClip().duration ?? 0; }
  revive() { this.once = ''; this.current = ''; this.mixer.stopAllAction(); this.play('idle'); }

  hurt() { this.flash = 1; }
  update(dt: number) {
    const was = this.once;
    this.mixer.update(dt);
    if (was && !this.once) { const back = this.current; this.current = ''; this.play(back || 'idle'); }
    if (this.flash > 0) {
      this.flash = Math.max(0, this.flash - dt * 6);
      for (const m of this.mats) m.emissive.setRGB(this.flash * 0.7, this.flash * 0.5, this.flash * 0.45);
    }
  }
  /** Free what belongs to this copy alone; geometry is shared. */
  dispose() { this.root.removeFromParent(); this.mats.forEach((m) => m.dispose()); this.bones.forEach((b) => b.dispose()); }
}
