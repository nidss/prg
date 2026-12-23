import * as THREE from 'three';
import { height } from './world';
import { prop } from './models';

const MAX = 700;
const v = new THREE.Vector3();

interface Live { t: number; len: number; step: (k: number, dt: number) => void; end: () => void }

/** Sparks, rings, shots and floating numbers. */
export class Effects {
  readonly group = new THREE.Group();
  private readonly pos = new Float32Array(MAX * 3);
  private readonly col = new Float32Array(MAX * 3);
  private readonly size = new Float32Array(MAX);
  private readonly vel = new Float32Array(MAX * 3);
  private readonly life = new Float32Array(MAX);
  private readonly full = new Float32Array(MAX).fill(1);
  private readonly big = new Float32Array(MAX);
  private readonly fall = new Float32Array(MAX);
  private next = 0;
  private readonly geo = new THREE.BufferGeometry();
  private readonly live: Live[] = [];

  constructor(private readonly layer: HTMLElement) {
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    this.geo.setAttribute('color', new THREE.BufferAttribute(this.col, 3));
    this.geo.setAttribute('size', new THREE.BufferAttribute(this.size, 1));
    const pts = new THREE.Points(this.geo, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { tall: { value: 900 } },
      vertexShader: 'attribute float size; attribute vec3 color; varying vec3 c; uniform float tall; void main() { c = color; vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = size * tall / -p.z; }',
      fragmentShader: 'varying vec3 c; void main() { float d = length(gl_PointCoord - .5) * 2.; float a = pow(max(0., 1. - d), 1.6); gl_FragColor = vec4(c, a); }',
    }));
    pts.frustumCulled = false; pts.renderOrder = 5;
    pts.onBeforeRender = (r) => { (pts.material as THREE.ShaderMaterial).uniforms.tall.value = r.domElement.height * 0.9; };
    this.group.add(pts);
  }

  spark(x: number, y: number, z: number, color: string, o: { n?: number; speed?: number; up?: number; size?: number; life?: number; fall?: number; spread?: number } = {}) {
    const c = new THREE.Color(color), { n = 10, speed = 3, up = 1.5, size = 0.22, life = 0.55, fall = 6, spread = 0.1 } = o;
    for (let k = 0; k < n; k++) {
      const i = (this.next = (this.next + 1) % MAX), a = Math.random() * 6.28, b = Math.random() * 2 - 1, q = Math.sqrt(1 - b * b), s = speed * (0.4 + Math.random() * 0.8);
      this.pos.set([x + (Math.random() - 0.5) * spread * 2, y + (Math.random() - 0.5) * spread * 2, z + (Math.random() - 0.5) * spread * 2], i * 3);
      this.vel.set([Math.cos(a) * q * s, b * s * 0.7 + up, Math.sin(a) * q * s], i * 3);
      this.col.set([c.r, c.g, c.b], i * 3);
      this.life[i] = this.full[i] = life * (0.6 + Math.random() * 0.7); this.big[i] = size * (0.6 + Math.random() * 0.8); this.fall[i] = fall;
    }
  }

  private run(len: number, step: Live['step'], end: () => void) { this.live.push({ t: 0, len, step, end }); }
  private show(o: THREE.Mesh) { this.group.add(o); return () => { o.removeFromParent(); o.geometry.dispose(); (o.material as THREE.Material).dispose(); }; }
  private glow(color: string, opacity = 0.9) { return new THREE.MeshBasicMaterial({ color, transparent: true, opacity, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }); }

  /** A ring that spreads over the ground. */
  ring(x: number, z: number, r: number, color: string, len = 0.5) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.72, 1, 40).rotateX(-Math.PI / 2), this.glow(color)); m.position.set(x, height(x, z) + 0.12, z);
    this.run(len, (k) => { m.scale.setScalar(0.2 + r * (1 - (1 - k) ** 2)); (m.material as THREE.MeshBasicMaterial).opacity = (1 - k) * 0.9; }, this.show(m));
  }
  /** The bright trail of a swing. */
  slash(at: THREE.Vector3, face: number, color: string, r = 1.5, whole = false) {
    const span = whole ? Math.PI * 2 : 2.4, geo = new THREE.RingGeometry(r * 0.55, r, 28, 1, -span / 2, span), n = geo.attributes.position.count, c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const u = (i % 29) / 28, k = (i >= 29 ? 1 : 0.1) * (whole ? 0.8 : Math.sin(u * Math.PI)); c.fill(k, i * 3, i * 3 + 3); }
    geo.setAttribute('color', new THREE.BufferAttribute(c, 3)); geo.rotateX(-Math.PI / 2);
    const mat = this.glow(color, 0.6), a0 = whole ? 0.8 : 0.6; mat.vertexColors = true;
    const m = new THREE.Mesh(geo, mat); m.position.set(at.x, at.y + 0.85, at.z); m.rotation.set(whole ? 0 : 0.35, face - Math.PI / 2, 0, 'YXZ');
    const y0 = m.rotation.y; this.run(whole ? 0.55 : 0.24, (k) => { m.rotation.y = y0 + (whole ? k * 9 : 0.9 - k * 1.8); mat.opacity = a0 * (1 - k * k); }, this.show(m));
  }
  /** A column of light, for levels and deliveries. */
  beam(x: number, z: number, color: string, r = 0.9, len = 1.1) {
    const y = height(x, z), m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 7, 24, 1, true).translate(0, 3.5, 0), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: new THREE.Color(color) }, a: { value: 1 } },
      vertexShader: 'varying float h; void main() { h = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform vec3 c; uniform float a; varying float h; void main() { gl_FragColor = vec4(c, pow(1. - h, 1.7) * a); }',
    }));
    m.position.set(x, y, z);
    this.run(len, (k) => { (m.material as THREE.ShaderMaterial).uniforms.a.value = Math.sin(Math.min(1, k * 4) * Math.PI / 2) * (1 - k) * 1.3; m.scale.set(1 - k * 0.5, 1, 1 - k * 0.5); if (Math.random() < 0.6) this.spark(x + (Math.random() - 0.5) * r * 2, y + 0.2, z + (Math.random() - 0.5) * r * 2, color, { n: 1, speed: 0.2, up: 3.5, fall: 0, life: 0.9 }); }, this.show(m));
  }
  /** Red circle that fills up before a heavy blow lands. */
  warn(x: number, z: number, r: number, len: number) {
    const y = height(x, z) + 0.1, make = (inner: number, a: number) => { const m = new THREE.Mesh(new THREE.RingGeometry(inner, 1, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ff3b2e', transparent: true, opacity: a, depthWrite: false })); m.position.set(x, y, z); return m; };
    const a = make(0.94, 0.95), b = make(0, 0.38), ea = this.show(a), eb = this.show(b); a.scale.setScalar(r);
    this.run(len, (k) => b.scale.setScalar(r * Math.max(0.01, k)), () => { ea(); eb(); });
  }
  /** A shot that flies to a moving mark and then calls back. */
  shoot(from: THREE.Vector3, to: () => THREE.Vector3, color: string, hit: () => void) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 8), new THREE.MeshBasicMaterial({ color })); m.position.copy(from);
    const start = from.clone(), len = Math.max(0.1, from.distanceTo(to()) / 19), end = this.show(m);
    this.run(len, (k) => { m.position.lerpVectors(start, to(), k); m.position.y += Math.sin(k * Math.PI) * 0.35; this.spark(m.position.x, m.position.y, m.position.z, color, { n: 2, speed: 0.4, up: 0, fall: 0, life: 0.3, size: 0.3 }); }, () => { end(); hit(); });
  }
  star(x: number, z: number, color: string, hit: () => void) {
    const y = height(x, z), m = prop('core'), mat = new THREE.MeshBasicMaterial({ color: '#f6d9ff' }); m.material = mat; m.scale.setScalar(3.4);
    this.group.add(m);
    this.run(0.5, (k) => { m.position.set(x - (1 - k) * 5, y + (1 - k) * 13, z + (1 - k) * 3); m.rotation.y = k * 9; this.spark(m.position.x, m.position.y + 0.6, m.position.z, color, { n: 4, speed: 1, up: 1, fall: 0, size: 0.5, life: 0.5, spread: 0.4 }); },
      () => { m.removeFromParent(); mat.dispose(); this.ring(x, z, 4.6, color, 0.6); this.ring(x, z, 3, '#ffffff', 0.4); this.spark(x, y + 0.5, z, color, { n: 60, speed: 8, up: 4, size: 0.45, life: 0.8 }); hit(); });
  }

  /** Text that jumps out of a character. */
  text(at: THREE.Vector3, text: string, kind: string, camera: THREE.Camera) {
    v.copy(at).project(camera);
    if (v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1) return;
    const e = document.createElement('b'); e.className = 'num ' + kind; e.textContent = text;
    e.style.left = (v.x * 0.5 + 0.5) * innerWidth + (Math.random() - 0.5) * 46 + 'px'; e.style.top = (0.5 - v.y * 0.5) * innerHeight + 'px';
    e.onanimationend = () => e.remove();
    this.layer.append(e);
    if (this.layer.querySelectorAll('.num').length > 40) this.layer.querySelector('.num')!.remove();
  }

  update(dt: number) {
    for (let i = 0; i < MAX; i++) {
      if (this.life[i] <= 0) { this.size[i] = 0; continue; }
      this.life[i] -= dt; this.vel[i * 3 + 1] -= this.fall[i] * dt;
      for (let q = 0; q < 3; q++) this.pos[i * 3 + q] += this.vel[i * 3 + q] * dt;
      this.size[i] = this.big[i] * Math.max(0, this.life[i] / this.full[i]) ** 0.6;
    }
    for (const n of ['position', 'color', 'size']) this.geo.attributes[n].needsUpdate = true;
    for (let i = this.live.length - 1; i >= 0; i--) {
      const l = this.live[i]; l.t += dt; l.step(Math.min(1, l.t / l.len), dt);
      if (l.t >= l.len) { this.live.splice(i, 1); l.end(); }
    }
  }
}
