import * as THREE from 'three';
import { DEPTH, clock } from './sprite';

const W = 19.2, D = 10.8 * DEPTH;

const hash = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
function noise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y), f = (t: number) => t * t * (3 - 2 * t), u = f(x - xi), v = f(y - yi);
  const mix = (a: number, b: number, t: number) => a + (b - a) * t;
  return mix(mix(hash(xi, yi), hash(xi + 1, yi), u), mix(hash(xi, yi + 1), hash(xi + 1, yi + 1), u), v);
}

const MW = 192, MH = 108;

/** Low-resolution, blurred copy of the water mask: the land sinks to level zero near water. */
function readMask(img: CanvasImageSource) {
  const c = document.createElement('canvas');
  c.width = MW; c.height = MH;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.filter = 'blur(2px)';
  g.drawImage(img, 0, 0, MW, MH);
  const d = g.getImageData(0, 0, MW, MH).data;
  return (u: number, v: number) => {
    const x = Math.min(MW - 1, Math.max(0, Math.round(u * (MW - 1)))), y = Math.min(MH - 1, Math.max(0, Math.round(v * (MH - 1))));
    return Math.min(1, (d[(y * MW + x) * 4] / 255) * 2);
  };
}

export class Terrain extends THREE.Group {
  private wet: (u: number, v: number) => number;

  constructor(ground: THREE.Texture, water: THREE.Texture) {
    super();
    water.colorSpace = THREE.NoColorSpace;
    this.wet = readMask(water.image as CanvasImageSource);

    const geo = new THREE.PlaneGeometry(W, D, 160, 104).rotateX(-Math.PI / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, this.heightAt(p.getX(i), p.getZ(i)));
    geo.computeVertexNormals();
    const top = new THREE.Mesh(geo, new THREE.ShaderMaterial({
      uniforms: { map: { value: ground }, wet: { value: water }, uTime: clock },
      vertexShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vN;
        void main() { vUv = uv; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D map, wet; uniform float uTime;
        varying vec2 vUv; varying vec3 vN;
        void main() {
          float w = smoothstep(.35, .8, texture2D(wet, vUv).r);
          vec2 q = vUv * vec2(190., 106.);
          float a = sin(q.x * .9 + q.y * 1.7 + uTime * 1.5), b = sin(q.y * 2.6 - q.x * .5 - uTime * 1.1);
          vec3 c = texture2D(map, vUv + w * vec2(a, b) * vec2(.0011, .0016)).rgb;
          c += w * .16 * smoothstep(.72, 1., a * b);
          float light = dot(normalize(vN), normalize(vec3(-.55, 1., .35)));
          c *= mix(clamp(1. + (light - .84) * 1.35, .72, 1.16), 1., w);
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
    const u = x / W + 0.5, v = z / D + 0.5;
    const edge = Math.min(1, Math.max(0, Math.min(u, 1 - u) * 14)) * Math.min(1, Math.max(0, Math.min(v, 1 - v) * 9));
    const n = noise(x * 0.42 + 11, z * 0.5 + 5) * 0.75 + noise(x * 1.1 + 3, z * 1.2 + 9) * 0.25;
    return n * 0.85 * edge * (1 - this.wet(u, v));
  }
}
