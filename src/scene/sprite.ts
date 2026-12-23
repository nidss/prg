import * as THREE from 'three';

/** Sprites lean back towards the camera so they are not squashed by the high viewpoint. */
export const LEAN = 0.3;
/** Ground depth is stretched a little to make up for the viewing angle. */
export const DEPTH = 1.15;
/** Size of the open map in map pixels; 100 of them make one scene unit. */
export const area = { w: 1920, h: 1080 };
export const wx = (x: number) => (x - area.w / 2) / 100;
export const wz = (y: number) => ((y - area.h / 2) / 100) * DEPTH;
export const mapX = (x: number) => x * 100 + area.w / 2;
export const mapY = (z: number) => (z / DEPTH) * 100 + area.h / 2;

export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const clock = { value: 0 };

const loader = new THREE.TextureLoader();
const cache = new Map<string, Promise<THREE.Texture>>();
export function texture(url: string): Promise<THREE.Texture> {
  let t = cache.get(url);
  if (!t) {
    t = loader.loadAsync(import.meta.env.BASE_URL + url.slice(1)).then((tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.anisotropy = 4;
      return tex;
    });
    t.catch(() => cache.delete(url)); // let a later visit try again
    cache.set(url, t);
  }
  return t;
}

// Unit quad standing on y = 0.
const quad = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);

const vert = /* glsl */ `
  uniform float uTime, uSway, uPhase;
  varying vec2 vUv;
  void main() {
    vUv = uv;
    vec3 p = position;
    float bend = uv.y * uv.y * uSway;
    p.x += (sin(uTime * 1.4 + uPhase) + .4 * sin(uTime * 3.1 + uPhase * 2.)) * bend;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
  }`;
const frag = /* glsl */ `
  uniform sampler2D map;
  uniform float uFlash, uOpacity, uFoot, uFlip;
  uniform vec4 uTint; // hue turn, saturation, brightness, and whether only green parts change
  uniform float uTinted;
  varying vec2 vUv;
  void main() {
    vec4 c = texture2D(map, vec2(mix(vUv.x, 1. - vUv.x, uFlip), vUv.y));
    if (c.a < .01) discard;
    if (uTinted > .5) {
      vec3 s = pow(c.rgb, vec3(1. / 2.2)), k = vec3(.57735), g = vec3((s.r + s.g + s.b) / 3.);
      vec3 turned = s * cos(uTint.x) + cross(k, s) * sin(uTint.x) + k * dot(k, s) * (1. - cos(uTint.x));
      float m = mix(1., clamp((s.g - s.r + .02) / .08, 0., 1.), uTint.w);
      c.rgb = pow(clamp(mix(s, (g + (turned - g) * uTint.y) * uTint.z, m), 0., 1.), vec3(2.2));
    }
    c.rgb *= mix(1. - uFoot, 1., smoothstep(0., .3, vUv.y));
    c.rgb = mix(c.rgb, vec3(1.), uFlash);
    gl_FragColor = vec4(c.rgb, c.a * uOpacity);
    #include <colorspace_fragment>
  }`;

/** Hue turn in degrees, saturation, brightness, and 1 to change only the green parts. */
export type Tint = number[];

export interface SpriteOptions { sway?: number; order?: number; foot?: number; flip?: boolean; opacity?: number; tint?: Tint }

export class Sprite extends THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial> {
  constructor(tex: THREE.Texture, public w: number, public h: number, o: SpriteOptions = {}) {
    super(quad, new THREE.ShaderMaterial({
      vertexShader: vert, fragmentShader: frag, transparent: true, depthTest: false, depthWrite: false,
      uniforms: {
        map: { value: tex }, uTime: clock, uSway: { value: calm ? 0 : o.sway ?? 0 }, uPhase: { value: Math.random() * 6.3 },
        uFlash: { value: 0 }, uOpacity: { value: o.opacity ?? 1 }, uFoot: { value: o.foot ?? 0 }, uFlip: { value: o.flip ? 1 : 0 }, uTint: { value: new THREE.Vector4() }, uTinted: { value: 0 },
      },
    }));
    this.tint(o.tint);
    this.scale.set(w, h, 1);
    this.rotation.x = -LEAN;
    this.renderOrder = o.order ?? 0;
  }
  set(name: 'uFlash' | 'uOpacity' | 'uFoot' | 'uFlip', v: number) { this.material.uniforms[name].value = v; }
  tint(t?: Tint) {
    this.material.uniforms.uTinted.value = t ? 1 : 0;
    if (t) this.material.uniforms.uTint.value.set((t[0] * Math.PI) / 180, t[1], t[2], t[3] ?? 0);
  }
  swap(tex: THREE.Texture, w: number, h: number) {
    this.material.uniforms.map.value = tex;
    this.w = w; this.h = h;
    this.scale.set(w, h, 1);
  }
}

const shadowVert = /* glsl */ `
  uniform vec2 uCast;
  varying vec2 vUv;
  void main() {
    vUv = uv;
    vec3 p = vec3(position.x + position.y * uCast.x, 0., -position.y * uCast.y);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
  }`;
const shadowFrag = /* glsl */ `
  uniform sampler2D map;
  uniform float uOpacity, uFlip;
  varying vec2 vUv;
  void main() {
    float a = texture2D(map, vec2(mix(vUv.x, 1. - vUv.x, uFlip), vUv.y), 1.5).a;
    gl_FragColor = vec4(.16, .1, .2, a * uOpacity * (1. - .55 * vUv.y));
  }`;

/** The sprite's own outline, laid flat on the ground away from the sun. */
export class Shadow extends THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial> {
  constructor(tex: THREE.Texture, w: number, h: number, opacity = 0.3, flip = false) {
    super(quad, new THREE.ShaderMaterial({
      vertexShader: shadowVert, fragmentShader: shadowFrag, transparent: true, depthTest: false, depthWrite: false,
      uniforms: {
        map: { value: tex }, uOpacity: { value: opacity }, uFlip: { value: flip ? 1 : 0 },
        uCast: { value: new THREE.Vector2((0.62 * h) / w, 0.3 * h) },
      },
    }));
    this.scale.set(w, 1, 1);
    this.renderOrder = 10;
    this.frustumCulled = false;
  }
}
