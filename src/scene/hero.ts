import * as THREE from 'three';
import { Shadow, Sprite } from './sprite';

/** The heroine is drawn in code: the design only has her portrait, not a full figure. */
const W = 256, H = 320, FRAMES = 8;
const SKIN = '#f7d0b5', HAIR = '#5a4037', HAIR_LIGHT = '#7b594c', HOOD = '#b98296', HOOD_DARK = '#986478', HOOD_LIGHT = '#d3a3b3';
const PANTS = '#434a68', PANTS_DARK = '#343a55', BOOT = '#7a4a2a', BOOT_DARK = '#5f3820', INK = '#33201a';

type Dir = 'side' | 'front' | 'back';
type G = CanvasRenderingContext2D;

function stroke(g: G, color: string, w: number, ...pts: number[]) {
  g.strokeStyle = color; g.lineWidth = w; g.lineCap = g.lineJoin = 'round';
  g.beginPath(); g.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) g.lineTo(pts[i], pts[i + 1]);
  g.stroke();
}
function oval(g: G, color: string, x: number, y: number, rx: number, ry: number, rot = 0) {
  g.fillStyle = color; g.beginPath(); g.ellipse(x, y, rx, ry, rot, 0, 7); g.fill();
}
function shape(g: G, color: string, path: string) { g.fillStyle = color; g.fill(new Path2D(path)); }

function sideLeg(g: G, p: number, step: number, far: boolean) {
  const a = 0.62 * Math.sin(p) * step, b = a - 1.05 * Math.max(0, Math.cos(p)) * step;
  const kx = 126 + Math.sin(a) * 36, ky = 220 + Math.cos(a) * 36, fx = kx + Math.sin(b) * 34, fy = ky + Math.cos(b) * 34;
  stroke(g, far ? PANTS_DARK : PANTS, 27, 126, 220, kx, ky, fx, fy);
  g.save(); g.translate(fx, fy); g.rotate(-b * 0.8);
  shape(g, far ? BOOT_DARK : BOOT, 'M-15-10h29q3 8 11 9 9 2 9 13h-49z');
  g.restore();
}
function sideArm(g: G, p: number, step: number, far: boolean) {
  const a = -0.7 * Math.sin(p) * step + 0.05, b = a + 0.25 + 0.35 * step;
  const ex = 124 + Math.sin(a) * 28, ey = 166 + Math.cos(a) * 28, hx = ex + Math.sin(b) * 24, hy = ey + Math.cos(b) * 24;
  oval(g, SKIN, hx + Math.sin(b) * 9, hy + Math.cos(b) * 9, 10, 10);
  stroke(g, far ? HOOD_DARK : HOOD_LIGHT, 23, 124, 166, ex, ey, hx, hy);
}

function side(g: G, p: number, step: number, blink: boolean) {
  sideArm(g, p + Math.PI, step, true);
  sideLeg(g, p + Math.PI, step, true);
  sideLeg(g, p, step, false);
  shape(g, HOOD, 'M98 150q28-14 58 0 12 40 8 78-36 12-74 0-4-42 8-78z');
  shape(g, HOOD_DARK, 'M89 214q38 12 76 0l-1 15q-37 12-74 0z');
  shape(g, HOOD_DARK, 'M84 140q-6 28 20 32 26 2 34-22z');
  // head
  shape(g, HAIR, 'M126 32c-46 0-70 30-70 66 0 22-6 40-2 54 22 10 60 8 78 2z');
  oval(g, SKIN, 138, 100, 48, 47);
  oval(g, SKIN, 185, 107, 6, 6);
  shape(g, HAIR, 'M126 32c42-2 66 24 64 60-14-2-24-10-30-20-4 14-16 24-30 28-2 22 0 40-10 56-14 6-36 6-46 2-20-50-18-124 52-126z');
  shape(g, HAIR_LIGHT, 'M84 70q14-26 44-28-26 10-36 34z');
  if (blink) stroke(g, INK, 5, 158, 108, 172, 108);
  else { oval(g, INK, 165, 106, 7, 11); oval(g, '#fff', 168, 101, 2.8, 3.6); }
  oval(g, '#f0a59a', 152, 123, 9, 5.5);
  stroke(g, '#b5604f', 4, 168, 128, 177, 126);
  sideArm(g, p, step, false);
}

function frontLeg(g: G, x: number, lift: number, back: boolean) {
  stroke(g, back ? PANTS_DARK : PANTS, 28, x, 220, x, 280 - lift);
  shape(g, back ? BOOT_DARK : BOOT, back
    ? `M${x - 16} ${270 - lift}h32v${26}q-16 6-32 0z`
    : `M${x - 16} ${272 - lift}h32q5 26-2 30-14 6-28 0-7-4-2-30z`);
}
function frontArm(g: G, x: number, s: number, swing: number) {
  const hx = x + s * 14, hy = 212 - swing * 13;
  oval(g, SKIN, hx, hy + 11, 10, 10);
  stroke(g, HOOD_DARK, 23, x, 168, x + s * 11, 190, hx, hy);
}

function facing(g: G, p: number, step: number, blink: boolean, back: boolean) {
  const s = Math.sin(p) * step;
  frontLeg(g, 111, Math.max(0, s) * 17, back); frontLeg(g, 145, Math.max(0, -s) * 17, back);
  frontArm(g, 93, -1, -s); frontArm(g, 163, 1, s);
  if (!back) shape(g, HAIR, 'M128 32c-52 0-72 32-70 68 0 22-6 40-2 52 40 14 104 14 144 0 4-12-2-30-2-52 2-36-18-68-70-68z');
  shape(g, HOOD, 'M96 152q32-14 64 0 12 38 9 76-40 12-82 0-3-40 9-76z');
  shape(g, HOOD_DARK, 'M87 214q41 13 82 0v15q-41 12-82 0z');
  if (back) {
    shape(g, HOOD_DARK, 'M90 146q38-12 76 0 4 46-38 50-42-4-38-50z');
    shape(g, HAIR, 'M128 32c-52 0-72 32-70 68 0 22-6 40-2 52 40 16 104 16 144 0 4-12-2-30-2-52 2-36-18-68-70-68z');
    shape(g, HAIR_LIGHT, 'M80 78q12-28 42-32-22 12-30 38z');
    stroke(g, '#49332c', 4, 104, 132, 102, 150); stroke(g, '#49332c', 4, 150, 130, 153, 150);
    return;
  }
  shape(g, HOOD_DARK, 'M94 148q34 22 68 0l4 12q-38 26-76 0z');
  stroke(g, '#fff2ea', 4, 117, 168, 115, 190); stroke(g, '#fff2ea', 4, 139, 168, 141, 188);
  shape(g, HOOD_DARK, 'M106 196h44l6 20h-56z');
  oval(g, SKIN, 128, 102, 53, 48);
  shape(g, HAIR, 'M128 32c-46 0-66 30-64 74 14-4 22-14 26-26 4 6 8 8 12 10 10-4 18-10 22-18 10 14 34 20 52 22 6 8 10 12 16 12 2-44-18-74-64-74z');
  shape(g, HAIR_LIGHT, 'M84 72q14-26 40-30-22 14-30 32z');
  for (const x of [106, 150]) {
    if (blink) stroke(g, INK, 5, x - 7, 111, x + 7, 111);
    else { oval(g, INK, x, 109, 7.5, 11); oval(g, '#fff', x + 3, 104, 3, 3.8); }
  }
  oval(g, '#f0a59a', 92, 126, 9, 5.5); oval(g, '#f0a59a', 164, 126, 9, 5.5);
  stroke(g, '#b5604f', 4, 122, 131, 128, 134, 134, 131);
}

function frame(dir: Dir, p: number, step: number, blink = false) {
  const make = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
  const body = make(), g = body.getContext('2d')!;
  g.translate(0, step ? 2 - 6 * Math.abs(Math.sin(p)) * (dir === 'side' ? -1 : 1) - (dir === 'side' ? 6 : 0) : 0);
  if (dir === 'side') side(g, p, step, blink); else facing(g, p, step, blink, dir === 'back');
  // dark outline, so she reads against a busy map
  const ink = make(), i = ink.getContext('2d')!;
  i.drawImage(body, 0, 0); i.globalCompositeOperation = 'source-in'; i.fillStyle = INK; i.fillRect(0, 0, W, H);
  const out = make(), o = out.getContext('2d')!;
  for (let a = 0; a < 16; a++) o.drawImage(ink, Math.cos(a * Math.PI / 8) * 4.5, Math.sin(a * Math.PI / 8) * 4.5);
  o.drawImage(body, 0, 0);
  const t = new THREE.CanvasTexture(out);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

const DIRS: Dir[] = ['side', 'front', 'back'];
let sheet: Record<Dir, { walk: THREE.Texture[]; idle: THREE.Texture; blink: THREE.Texture }> | null = null;
const frames = () => (sheet ??= Object.fromEntries(DIRS.map((d) => [d, {
  walk: Array.from({ length: FRAMES }, (_, k) => frame(d, (k / FRAMES) * Math.PI * 2, 1)),
  idle: frame(d, 0, 0), blink: frame(d, 0, 0, true),
}])) as NonNullable<typeof sheet>);

const TALL = 1.02, WIDE = (TALL * W) / H;

export class Hero extends THREE.Group {
  private body: Sprite;
  /** Faint copy above the scenery, so she is never lost behind a forest. */
  private ghost: Sprite;
  private shadow: Shadow;
  private dir: Dir = 'front';
  private flip = false;
  private cycle = 0;
  private hop = 0;
  private lastFoot = 0;

  constructor() {
    super();
    const t = frames().front.idle;
    this.body = new Sprite(t, WIDE, TALL);
    this.ghost = new Sprite(t, WIDE, TALL, { order: 10000, opacity: 0.38 });
    this.shadow = new Shadow(t, WIDE, TALL, 0.36);
    this.shadow.renderOrder = 60;
    this.add(this.shadow, this.body, this.ghost);
  }

  /** Turn towards a direction on the map. */
  face(x: number, z: number) {
    if (Math.abs(x) > Math.abs(z) * 0.8) { this.dir = 'side'; this.flip = x < 0; }
    else { this.dir = z > 0 ? 'front' : 'back'; this.flip = false; }
  }
  jump() { this.hop = 1; }

  /** Places the figure; `moved` is the distance walked since the last frame. Returns true when a foot lands. */
  pose(x: number, y: number, z: number, moved: number, order: number, dt: number, t: number): boolean {
    const f = frames()[this.dir], walking = moved > 0.0005;
    this.cycle = walking ? this.cycle + moved * 1.05 : 0;
    const tex = walking ? f.walk[Math.floor(this.cycle * FRAMES) % FRAMES] : t % 3.7 < 0.13 ? f.blink : f.idle;
    this.hop = Math.max(0, this.hop - dt * 3.2);
    const up = Math.sin(this.hop * Math.PI) * 0.35, breath = walking ? 1 : 1 + Math.sin(t * 2.4) * 0.012;
    for (const s of [this.body, this.ghost]) {
      s.material.uniforms.map.value = tex;
      s.set('uFlip', this.flip ? 1 : 0);
      s.position.set(x, y + up - 0.045, z);
      s.scale.set(WIDE / breath, TALL * breath, 1);
    }
    this.body.renderOrder = order;
    this.shadow.material.uniforms.map.value = tex;
    this.shadow.material.uniforms.uFlip.value = this.flip ? 1 : 0;
    this.shadow.position.set(x, y + 0.012, z);
    const foot = Math.floor(this.cycle * 2);
    const landed = walking && foot !== this.lastFoot;
    this.lastFoot = foot;
    return landed;
  }
}
