import * as THREE from 'three';
import { calm, clock, texture } from './sprite';

/** The town illustration, shifted per pixel by a depth map, with snow falling in front. */
export class HomeScene {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 10);
  private mat!: THREE.ShaderMaterial;
  private snow!: THREE.ShaderMaterial;
  private pointer = new THREE.Vector2();

  async load() {
    const [map, depth] = await Promise.all([texture('/assets/ui/home.webp'), texture('/assets/ui/home-depth.png')]);
    depth.colorSpace = THREE.NoColorSpace;
    this.mat = new THREE.ShaderMaterial({
      uniforms: { map: { value: map }, depth: { value: depth }, uShift: { value: new THREE.Vector2() }, uCover: { value: new THREE.Vector2(1, 1) } },
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D map, depth; uniform vec2 uShift, uCover; varying vec2 vUv;
        void main() {
          vec2 uv = (vUv - .5) * uCover * .95 + .5, p = uv;
          for (int i = 0; i < 4; i++) p = uv - uShift * (texture2D(depth, p).r - .45);
          gl_FragColor = vec4(texture2D(map, p).rgb, 1.);
          #include <colorspace_fragment>
        }`,
      depthTest: false,
    });
    const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat);
    bg.frustumCulled = false;
    this.scene.add(bg);

    const n = calm ? 0 : 260, seed = new Float32Array(n * 3);
    for (let i = 0; i < seed.length; i++) seed[i] = Math.random();
    const geo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(seed, 3));
    this.snow = new THREE.ShaderMaterial({
      uniforms: { uTime: clock, uShift: this.mat.uniforms.uShift, uPx: { value: 1 } }, transparent: true, depthTest: false,
      vertexShader: /* glsl */ `
        uniform float uTime, uPx; uniform vec2 uShift; varying float vA;
        void main() {
          float z = position.z;
          float x = fract(position.x + sin(uTime * .4 + position.y * 30.) * .02 + uTime * .008 * z);
          float y = fract(position.y - uTime * (.025 + .06 * z));
          gl_Position = vec4(vec2(x, y) * 2.2 - 1.1 + uShift * z * 4., 0., 1.);
          gl_PointSize = uPx * (2. + 8. * z * z); vA = .45 + .45 * z;
        }`,
      fragmentShader: `varying float vA; void main() { float d = length(gl_PointCoord - .5); gl_FragColor = vec4(1., 1., 1., vA * smoothstep(.5, .2, d)); }`,
    });
    const pts = new THREE.Points(geo, this.snow);
    pts.frustumCulled = false; pts.renderOrder = 1;
    this.scene.add(pts);
    return this;
  }

  move(x: number, y: number) { this.pointer.set(x, y); }

  update(dt: number, aspect: number) {
    const art = 1920 / 1082;
    this.mat.uniforms.uCover.value.set(Math.min(1, aspect / art), Math.min(1, art / aspect));
    this.snow.uniforms.uPx.value = Math.min(devicePixelRatio, 2) * (innerHeight / 900);
    const t = clock.value, s = this.mat.uniforms.uShift.value as THREE.Vector2;
    const want = calm ? new THREE.Vector2() : new THREE.Vector2(this.pointer.x * 0.026 + Math.sin(t * 0.3) * 0.006, this.pointer.y * 0.014);
    s.lerp(want, 1 - Math.exp(-3 * dt));
  }
}
