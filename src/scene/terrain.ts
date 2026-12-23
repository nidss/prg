import * as THREE from 'three';
import palettes from '../data/palettes.json';
import { DEPTH, area, clock } from './sprite';

const hash = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
function noise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y), f = (t: number) => t * t * (3 - 2 * t), u = f(x - xi), v = f(y - yi);
  const mix = (a: number, b: number, t: number) => a + (b - a) * t;
  return mix(mix(hash(xi, yi), hash(xi + 1, yi), u), mix(hash(xi, yi + 1), hash(xi + 1, yi + 1), u), v);
}

/** land.webp stacks these fields from top to bottom. A field is "on" where it is above one half. */
const LAYERS = ['water', 'light', 'dark', 'road', 'snow', 'lava'] as const;
export type Layer = (typeof LAYERS)[number];

/** Small copies of the fields for the height of the land, walking and the overview map. */
export class Land {
  readonly w = Math.round(area.w / 10);
  readonly h = Math.round(area.h / 10);
  private data: Uint8ClampedArray;

  constructor(img: CanvasImageSource) {
    const c = document.createElement('canvas');
    c.width = this.w; c.height = this.h * LAYERS.length;
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, 0, 0, c.width, c.height);
    this.data = g.getImageData(0, 0, c.width, c.height).data;
  }
  /** Field value from 0 to 1 at a cell of 10 map pixels. */
  get(l: Layer, x: number, y: number) {
    const cx = Math.min(this.w - 1, Math.max(0, x | 0)), cy = Math.min(this.h - 1, Math.max(0, y | 0));
    return this.data[((LAYERS.indexOf(l) * this.h + cy) * this.w + cx) * 4] / 255;
  }
  smooth(l: Layer, x: number, y: number) {
    const fx = x - 0.5, fy = y - 0.5, i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j;
    return (this.get(l, i, j) * (1 - u) + this.get(l, i + 1, j) * u) * (1 - v) + (this.get(l, i, j + 1) * (1 - u) + this.get(l, i + 1, j + 1) * u) * v;
  }
}

export class Terrain extends THREE.Group {
  private W = area.w / 100;
  private D = (area.h / 100) * DEPTH;

  constructor(tex: THREE.Texture, private land: Land, name: keyof typeof palettes) {
    super();
    const { W, D } = this;
    tex.colorSpace = THREE.NoColorSpace;
    tex.generateMipmaps = false;
    tex.minFilter = THREE.LinearFilter;

    const geo = new THREE.PlaneGeometry(W, D, Math.round(W * 6), Math.round(D * 6)).rotateX(-Math.PI / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, this.heightAt(p.getX(i), p.getZ(i)));
    geo.computeVertexNormals();
    const colors = Object.fromEntries(Object.entries(palettes[name]).map(([k, v]) => [k, { value: new THREE.Color(v) }]));
    const top = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: { land: { value: tex }, uTime: clock, uSize: { value: new THREE.Vector2(area.w, area.h) }, ...colors },
      vertexShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vN;
        void main() { vUv = uv; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D land; uniform float uTime; uniform vec2 uSize;
        uniform vec3 base, light, dark, road, rim, snow, water, foam, lava, glow;
        varying vec2 vUv; varying vec3 vN;
        float field(float k, vec2 off) {
          vec2 q = vec2(vUv.x, 1. - vUv.y) + off / uSize;
          return texture2D(land, vec2(q.x, 1. - (k + clamp(q.y, .002, .998)) / 6.)).r;
        }
        float on(float f, float at) { float w = max(fwidth(f) * .8, .004); return smoothstep(at - w, at + w, f); }
        void main() {
          vec2 q = vUv * uSize;
          vec3 c = mix(base, dark, on(field(2., vec2(0.)), .5));
          c = mix(c, light, on(field(1., vec2(0.)), .5));
          c = mix(c, snow, on(field(4., vec2(0.)), .5));
          float r = field(3., vec2(0.));
          c = mix(c, rim, on(r, .28) * .45);
          c = mix(c, road, on(r, .5));
          float lap = sin(q.x * .045 + uTime * .9) * cos(q.y * .06 - uTime * .7);
          float w = field(0., vec2(lap * 1.5));
          c = mix(c, rim, on(w, .26) * .5);
          float wet = on(w, .5);
          vec3 sea = mix(foam, water, on(w, .68 + lap * .05));
          float a = sin(q.x * .05 + q.y * .1 + uTime * 1.2) * sin(q.y * .15 - q.x * .028 - uTime * .9);
          sea += .1 * smoothstep(.78, .95, a) * on(w, .9);
          float sun = dot(normalize(vN), normalize(vec3(-.55, 1., .35)));
          c *= clamp(1. + (sun - .84) * 1.2, .76, 1.12);
          c = mix(c, sea, wet);
          float m = field(5., vec2(lap * 1.2));
          c = mix(c, vec3(.2, .12, .1), on(m, .3) * .45);
          float hot = .5 + .5 * sin(q.x * .035 + uTime * .8 + 2. * sin(q.y * .03 - uTime * .5));
          c = mix(c, mix(lava, glow, smoothstep(.62, 1., m) * (.25 + .6 * hot)), on(m, .5));
          gl_FragColor = vec4(c, 1.);
          #include <colorspace_fragment>
        }`,
    }));
    this.add(top);

    // The map is a slab of earth floating above the clouds.
    const side = new THREE.MeshBasicMaterial({ vertexColors: true });
    const box = new THREE.BoxGeometry(W, 1.5, D, 1, 4, 1).translate(0, -0.755, 0);
    const col = new Float32Array(box.attributes.position.count * 3);
    const bands = ['#5a3a22', '#7c5230', '#8f6238', '#a87a48', '#c99f62'].map((h) => new THREE.Color(h));
    for (let i = 0; i < box.attributes.position.count; i++) {
      const c = bands[Math.round(((box.attributes.position.getY(i) + 1.505) / 1.5) * 4)];
      const k = Math.abs(box.attributes.normal.getX(i)) > 0.5 ? 0.8 : 1;
      col.set([c.r * k, c.g * k, c.b * k], i * 3);
    }
    box.setAttribute('color', new THREE.BufferAttribute(col, 3));
    this.add(new THREE.Mesh(box, side));
  }

  heightAt(x: number, z: number): number {
    const u = x / this.W + 0.5, v = z / this.D + 0.5;
    const edge = Math.min(1, Math.max(0, Math.min(u, 1 - u) * this.W * 0.75)) * Math.min(1, Math.max(0, Math.min(v, 1 - v) * this.D * 0.75));
    const cx = u * this.land.w, cy = v * this.land.h;
    const flat = (1 - Math.min(1, Math.max(this.land.smooth('water', cx, cy), this.land.smooth('lava', cx, cy)) * 2.6)) * (1 - 0.45 * this.land.smooth('road', cx, cy));
    const n = noise(x * 0.42 + 11, z * 0.5 + 5) * 0.75 + noise(x * 1.1 + 3, z * 1.2 + 9) * 0.25;
    return n * 0.85 * edge * flat;
  }
}
