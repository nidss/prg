import '@fontsource/kanit/400.css';
import '@fontsource/kanit/500.css';
import '@fontsource/kanit/600.css';
import '@fontsource/kanit/700.css';
import '@fontsource/chango/400.css';
import './rpg.css';
import * as THREE from 'three';
import { Effects } from './fx';
import { Game, MobUnit, Unit, fresh, type Save } from './game';
import { HAIR, EYES, Puppet, loadModels, type Look } from './models';
import { JOBS } from './jobs';
import { BOTS, HEROES, MOBS, PEOPLE, type Hero } from './data';
import { UI, about } from './ui';
import { drop, fromFile, keep, newId, same, saves, type Saved } from './saves';
import { PORTAL, World, blocked, height, wallAt, zone } from './world';
import { ZONES, zoneOf, type Zone } from './zones';
import { choose, lang, other, tr } from './lang';
import { sfx } from '../sfx';

const canvas = document.querySelector<HTMLCanvasElement>('#view')!, touch = matchMedia('(pointer: coarse)').matches;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, touch ? 1.5 : 2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.06;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(48, 1, 0.1, 700);
scene.fog = new THREE.Fog('#c4e8e6', 48, 175);
const sun = new THREE.DirectionalLight('#fff0d2', 3.1), size = touch ? 1024 : 2048;
sun.castShadow = true; sun.shadow.mapSize.set(size, size); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.05;
Object.assign(sun.shadow.camera, { left: -32, right: 32, top: 32, bottom: -32, near: 1, far: 150 });
const fill = new THREE.HemisphereLight('#d5ecff', '#a9a878', 2.5); scene.add(sun, sun.target, fill);
function light(z: Zone) { const k = z.sky, f = scene.fog as THREE.Fog; f.color.set(k.fog); f.near = k.near; f.far = k.far; sun.color.set(k.sun); sun.intensity = k.power; fill.color.set(k.up); fill.groundColor.set(k.down); fill.intensity = k.fill; }

const resize = () => { renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.fov = camera.aspect < 1 ? 60 : 48; camera.updateProjectionMatrix(); };
addEventListener('resize', resize); resize();

const resume = sessionStorage.getItem('resume'); sessionStorage.removeItem('resume');           // set when the language changes during play
let slots = saves(); const old = slots.find((s) => s.id === resume) ?? null, draft = sessionStorage.getItem('draft'), first = zoneOf((old ?? (draft ? null : slots[0]))?.data.zone ?? 'golang'), $load = document.querySelector<HTMLElement>('#load')!;
const bar = (k: number) => { $load.querySelector<HTMLElement>('u')!.style.width = k * 100 + '%'; };
await Promise.all([loadModels(first, bar), document.fonts.load('600 16px Kanit', 'Aก'), document.fonts.load('700 16px Kanit', 'Aก'), document.fonts.load('400 30px Chango')]);
const world = new World(); world.load(first); light(first); scene.add(world.group);
const ui = new UI(), fx = new Effects(document.querySelector('#names')!); scene.add(fx.group);
const save: Save = fresh('Hero', HEROES[0].look);
const game = new Game(save, fx, ui, camera); ui.game = game; scene.add(game.scene);

// --- faces for the panels ------------------------------------------------------------------------------------------
const photos = new Map<string, string>();
function photo(key: string, dress: (p: Puppet) => void, whole = false) {
  const spec = MOBS[key], kind = spec?.rig ?? 'hero';
  const w = whole ? 300 : 200, h = whole ? 380 : 200, p = new Puppet(kind, 1, spec?.tint), s = new THREE.Scene(), c = new THREE.PerspectiveCamera(26, w / h, 0.1, 40), l = new THREE.DirectionalLight('#fff3dc', 2.7), t = new THREE.WebGLRenderTarget(w, h, { samples: 4 }), px = new Uint8Array(w * h * 4);
  dress(p); p.root.rotation.y = kind === 'hero' ? -0.28 : 0.75; l.position.set(-2, 3, 4); s.add(p.root, l, new THREE.HemisphereLight('#e2f0ff', '#c9a98a', 2)); p.still();
  const [y, d] = kind !== 'hero' ? ({ slime: [0.45, 3], raptor: [0.85, 5.4], stego: [0.75, 6.4], tyrant: [2.1, 13], crab: [0.45, 5.9], wisp: [0.98, 4.6], golem: [1.1, 6], shroom: [0.62, 3.5], serpent: [0.95, 4.6], drone: [1.05, 5], mammoth: [1.15, 8.4], dragon: [2, 11], glitch: [0.85, 4.6], bug: [0.45, 5.2], chat: [0.85, 4.6], popup: [1.05, 5.2], virus: [0.7, 4.2], bot: [1.2, 6], server: [1.15, 6.6] } as Record<string, [number, number]>)[kind] : whole ? [0.7, 5.3] : [1.24, 3.25];
  c.position.set(0, y + 0.1, d); c.lookAt(0, y, 0);
  const tone = renderer.toneMapping, clear = renderer.getClearAlpha(); renderer.toneMapping = THREE.NoToneMapping; renderer.setClearAlpha(0); renderer.setRenderTarget(t); renderer.clear(); renderer.render(s, c); renderer.readRenderTargetPixels(t, 0, 0, w, h, px); renderer.setRenderTarget(null); renderer.toneMapping = tone; renderer.setClearAlpha(clear);
  const e = document.createElement('canvas'); e.width = w; e.height = h; const g = e.getContext('2d')!, im = g.createImageData(w, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const a = ((h - 1 - j) * w + i) * 4, b = (j * w + i) * 4; for (let q = 0; q < 3; q++) { const v = Math.min(1, px[a + q] / 255 / Math.max(0.004, px[a + 3] / 255)); im.data[b + q] = 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055); } im.data[b + 3] = px[a + 3]; }
  g.putImageData(im, 0, 0); t.dispose(); p.dispose();
  return e.toDataURL();
}
ui.face = (who) => {
  const s = game.s, look: Look = { ...s.look, suit: s.suit?.id.slice(5) }, mine = who === 'me' || who === 'full', key = mine ? who + JSON.stringify([look, s.weapon?.id]) : who;
  let p = photos.get(key);
  if (!p) {
    const n = PEOPLE.find((x) => x.id === who), b = BOTS.find((x) => 'bot:' + x.name === who);
    p = mine ? photo('hero', (h) => { h.wear(look); if (who === 'full') h.hold(s.weapon?.id ?? null); }, who === 'full') : n || b ? photo('hero', (h) => h.wear((n ?? b)!.look)) : photo(who, () => {});
    photos.set(key, p);
  }
  return p;
};
ui.portrait = (s) => { const look: Look = { ...s.look, suit: s.suit?.id.slice(5) }, key = 'me' + JSON.stringify([look, s.weapon?.id]); let p = photos.get(key); if (!p) photos.set(key, p = photo('hero', (h) => h.wear(look))); return p; };
ui.build();

/** Fetch a town, build it, and do the rest once it stands. False if it could not be loaded. */
let moving = false;
async function travel(z: Zone, then: () => void) {
  moving = true; let ok = true;
  $load.querySelector('b')!.textContent = z.name; bar(0); $load.classList.remove('done');
  try {
    await Promise.all([loadModels(z, bar), new Promise((r) => setTimeout(r, 500))]);
    await new Promise((r) => setTimeout(r, 30));          // let the full bar show before the heavy part
    ui.forget(); world.load(z); light(z); game.populate(); then(); focus.copy(game.me.pos); view.now = view.far; last = performance.now();
  } catch { ok = false; const t = tr('Could not load that town. Check your connection and try again.'), e = document.querySelector<HTMLElement>('.title .err'); if (e) { e.textContent = t; e.hidden = false; } else ui.toast(t, 'bad'); }
  $load.classList.add('done'); moving = false; return ok;
}
/** Step through the portal and arrive at the other town's. */
ui.depart = async (id) => {
  if (moving) return; const z = zoneOf(id); keys.clear(); game.stop(); game.save();
  await travel(z, () => { game.arrive(); view.yaw = PORTAL.turn + Math.PI + 0.85; ui.log(tr('Welcome to {0}.', z.name), 'good'); });
};

// --- the camera ------------------------------------------------------------------------------------------------------
const view = { yaw: 0, pitch: 0.42, far: 9.5, now: 9.5 }, focus = new THREE.Vector3(), eye = new THREE.Vector3(), title = { on: true, k: old ? 0 : 1 };
focus.copy(game.me.pos);
function aim(dt: number) {
  const p = game.me.pos; focus.x += (p.x - focus.x) * Math.min(1, dt * 14); focus.z += (p.z - focus.z) * Math.min(1, dt * 14); focus.y += (p.y - focus.y) * Math.min(1, dt * 8);
  title.k += ((title.on ? 1 : 0) - title.k) * Math.min(1, dt * 2.6);
  const yaw = view.yaw + title.k * (Math.PI + 0.28), pitch = view.pitch * (1 - title.k) + 0.1 * title.k, far = view.far * (1 - title.k) + 4.4 * title.k, up = 1.35 * (1 - title.k) + 1.0 * title.k;
  const dx = Math.sin(yaw) * Math.cos(pitch), dy = Math.sin(pitch), dz = Math.cos(yaw) * Math.cos(pitch); let d = far;
  for (let k = 1.2; k < far; k += 0.3) { const x = focus.x + dx * k, y = focus.y + up + dy * k, z = focus.z + dz * k; if (wallAt(x, z) > y || height(x, z) + 0.35 > y) { d = Math.max(1.6, k - 0.5); break; } }
  view.now += (d - view.now) * Math.min(1, dt * (d < view.now ? 16 : 4));
  eye.set(focus.x + dx * view.now, focus.y + up + dy * view.now, focus.z + dz * view.now); eye.y = Math.max(eye.y, height(eye.x, eye.z) + 0.3);
  camera.position.copy(eye); camera.lookAt(focus.x, focus.y + up, focus.z);
  if (title.k > 0.01 && camera.aspect > 1.1) camera.setViewOffset(innerWidth, innerHeight, innerWidth * -0.17 * title.k, 0, innerWidth, innerHeight); else if (title.k > 0.01) camera.setViewOffset(innerWidth, innerHeight, 0, innerHeight * 0.27 * title.k, innerWidth, innerHeight); else if (camera.view?.enabled) camera.clearViewOffset();
}

// --- pointing --------------------------------------------------------------------------------------------------------------
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(), tmp = new THREE.Vector3();
function under(x: number, y: number): { unit?: Unit; at?: THREE.Vector3 } {
  ptr.set((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2); ray.setFromCamera(ptr, camera); const { origin: o, direction: v } = ray.ray;
  let unit: Unit | undefined, best = 1e9;
  for (const u of [...game.mobs, ...game.npcs, ...game.bots]) { if (u.dead || !u.puppet.root.visible) continue; for (const f of [0.25, 0.7]) { tmp.set(u.pos.x, u.pos.y + u.tall * f, u.pos.z); const d = tmp.distanceTo(o); if (d < best && ray.ray.distanceToPoint(tmp) < Math.max(u.size, u.tall * 0.36)) { best = d; unit = u; } } }
  let at: THREE.Vector3 | undefined, was = 0;
  for (let t = 1; t < 150; t += 0.4 + t * 0.012) {
    const px = o.x + v.x * t, py = o.y + v.y * t, pz = o.z + v.z * t; const w = wallAt(px, pz); if (w > 0 && w > py) { if (t < best) unit = undefined; break; }
    if (height(px, pz) > py) { let a = was, b = t; for (let i = 0; i < 12; i++) { const m = (a + b) / 2; if (height(o.x + v.x * m, o.z + v.z * m) > o.y + v.y * m) b = m; else a = m; } if (b < best - 2) unit = undefined; at = new THREE.Vector3(o.x + v.x * b, 0, o.z + v.z * b); break; }
    was = t;
  }
  return { unit, at };
}
const held = new Map<number, { x: number; y: number; sx: number; sy: number; moved: boolean; turned: boolean; button: number; stick: boolean }>(), stick = { x: 0, y: 0 }, pad = document.querySelector<HTMLElement>('.stick')!;
let pinch = 0;
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('pointerdown', (e) => {
  if (title.on) return; (document.activeElement as HTMLElement | null)?.blur?.(); canvas.setPointerCapture(e.pointerId);
  const isStick = e.pointerType === 'touch' && e.clientX < innerWidth * 0.42 && e.clientY > innerHeight * 0.4 && ![...held.values()].some((h) => h.stick);
  held.set(e.pointerId, { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, moved: false, turned: false, button: e.pointerType === 'mouse' && e.ctrlKey ? 2 : e.button, stick: isStick });
  if (isStick) { pad.hidden = false; pad.style.left = e.clientX + 'px'; pad.style.top = e.clientY + 'px'; }
});
/** The cursor shows what a click would do. Looked at again while the mouse rests, since what is under it may walk away. */
const mouse = { x: 0, y: 0, on: false, next: 0 };
function point() { mouse.next = 0.12; const { unit } = title.on || ui.busy ? {} : under(mouse.x, mouse.y); canvas.dataset.over = unit instanceof MobUnit ? 'mob' : unit?.kind === 'npc' ? 'npc' : ''; }
canvas.addEventListener('pointerleave', () => { mouse.on = false; });
canvas.addEventListener('pointermove', (e) => {
  const h = held.get(e.pointerId);
  if (!h) { if (e.pointerType === 'mouse') { mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = true; point(); } return; }
  const dx = e.clientX - h.x, dy = e.clientY - h.y; h.x = e.clientX; h.y = e.clientY; if (Math.hypot(h.x - h.sx, h.y - h.sy) > 6) h.moved = true;
  if (h.stick) { const x = h.x - h.sx, y = h.y - h.sy, d = Math.hypot(x, y), k = d > 48 ? 48 / d : 1; stick.x = d < 8 ? 0 : (x * k) / 48; stick.y = d < 8 ? 0 : (y * k) / 48; (pad.firstElementChild as HTMLElement).style.transform = `translate(${x * k}px,${y * k}px)`; return; }
  const looks = [...held.values()].filter((q) => !q.stick);
  if (looks.length > 1) { const d = Math.hypot(looks[0].x - looks[1].x, looks[0].y - looks[1].y); if (pinch) view.far = Math.min(17, Math.max(3.2, view.far * pinch / d)); pinch = d; return; }
  // The left mouse button only clicks; the right one turns the view, and so does a finger
  if (h.moved && (e.pointerType !== 'mouse' || h.button || e.buttons & 6)) { h.turned = true; view.yaw -= dx * 0.0052; view.pitch = Math.min(1.25, Math.max(-0.12, view.pitch + dy * 0.004)); canvas.dataset.over = 'drag'; }
});
const up = (e: PointerEvent) => {
  const h = held.get(e.pointerId); held.delete(e.pointerId); pinch = 0; if (!h) return; canvas.dataset.over = '';
  if (h.stick) { stick.x = stick.y = 0; pad.hidden = true; (pad.firstElementChild as HTMLElement).style.transform = ''; if (h.moved) return; }
  if (h.turned || e.type === 'pointercancel' || game.me.dead || ui.busy) { if (ui.busy && !h.turned) ui.close(); return; }
  const { unit, at } = under(e.clientX, e.clientY);
  if (unit) game.click(unit); else if (at && h.button === 0) { game.auto = false; if (game.go(at.x, at.z)) { const [x, z] = game.path[game.path.length - 1]; fx.ring(x, z, 0.7, '#fff2b0', 0.45); } }
};
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', (e) => { e.preventDefault(); view.far = Math.min(17, Math.max(3.2, view.far * (1 + e.deltaY * 0.0012))); }, { passive: false });

const keys = new Set<string>();
addEventListener('keydown', (e) => {
  if (title.on || (e.target as HTMLElement).tagName === 'INPUT') return; const k = e.key.toLowerCase(), c = e.code;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (['Space', 'Tab'].includes(c) || c.startsWith('Arrow')) { if (!(ui.busy && (e.target as HTMLElement).tagName === 'BUTTON')) e.preventDefault(); }
  if (k === 'escape') { if (ui.busy) ui.close(); else { game.target = null; game.auto = false; } return; }
  if (!e.repeat && ui.key(k)) return;
  keys.add(c); if (e.repeat) return;
  const panel = ({ KeyB: 'bag', KeyI: 'bag', KeyJ: 'log', KeyL: 'log', KeyM: 'map', KeyH: 'help', KeyK: 'save' } as Record<string, string>)[c]; if (panel) return ui.toggle(panel);
  if (ui.busy || game.me.dead) return;
  if (c === 'Space') game.attack(); else if (c === 'Tab') game.cycle(); else if (c === 'KeyF') { const n = game.near(); if (n) game.talk(n); else if (game.atGate) game.gate(); }
  else if (/^Digit[1-4]$/.test(c)) game.cast(Number(c[5]) - 1); else if (c === 'Digit5') game.quick('potion_hp'); else if (c === 'Digit6') game.quick('potion_mp'); else if (c === 'Digit7') game.goHome();
});
addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
addEventListener('visibilitychange', () => { if (document.hidden) game.save(); }); addEventListener('pagehide', () => game.save());
function swing(dt: number) { if (!ui.busy) view.yaw += ((keys.has('KeyE') ? 1 : 0) - (keys.has('KeyQ') ? 1 : 0)) * dt * 2.3; }
function steer() {
  let x = stick.x, y = stick.y; const on = (...c: string[]) => c.some((q) => keys.has(q)) ? 1 : 0;
  x += on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft'); y += on('KeyS', 'ArrowDown') - on('KeyW', 'ArrowUp'); const d = Math.hypot(x, y); if (d < 0.1 || (ui.busy && !stick.x && !stick.y)) return { x: 0, z: 0 }; if (d > 1) { x /= d; y /= d; }
  const c = Math.cos(view.yaw), s = Math.sin(view.yaw); return { x: x * c + y * s, z: -x * s + y * c };
}

// --- making a character --------------------------------------------------------------------------------------------------------
function begin() {
  title.on = false; game.started = true; document.body.classList.add('play'); shut();
  game.me.want = Math.PI; ui.refresh(); ui.log(tr('Welcome to {0}.', zoneOf(game.s.zone ?? 'golang').name) + ' ' + tr(touch ? 'Tap Help to see how to play.' : 'Press H or Help to see how to play.'), 'good');
}
const shut = () => document.querySelector('.title')?.remove();
/** Take up a saved game: in its town, where the hero stood. */
async function enter(slot: Saved) {
  if (moving) return; const s = structuredClone(slot.data), z = zoneOf(s.zone ?? 'golang'), own = slots.find((x) => x.auto && x.hero === slot.hero && same(x.data, s));
  const stand = () => {
    game.s = s; game.hero = slot.hero; game.me.puppet.revive();
    // Going back to an earlier save must not cost the later one, so from here on it gets a save of its own
    game.own = slot.auto ? slot.id : own?.id ?? newId();
    const home = zone.town.start, [x, y] = s.at ?? home, lost = y < -80 || blocked(x, y); game.me.place(...(lost ? home : [x, y] as const), Math.PI); if (s.hp <= 0) s.hp = game.stats.hp; game.dress(); focus.copy(game.me.pos); view.yaw = 0;
  };
  if (z.id === zone.id) stand(); else if (!await travel(z, stand)) return;
  begin();
}
const tongue = () => `<div class="tongue" role="group" aria-label="Language / ภาษา">${(['th', 'en'] as const).map((l) => `<button type="button" lang="${l}" aria-pressed="${l === lang}">${l === 'th' ? 'ไทย' : 'English'}</button>`).join('')}</div>`;
/** Pick one of the saves, or make someone new. */
function chooser(pick = slots[0]?.id) {
  shut(); if (!slots.length) return creator();
  const box = document.createElement('form'); box.className = 'title'; let asking = '';
  const draw = () => {
    box.innerHTML = `<h1>Prior Squad<b>Online</b></h1>${tongue()}<h2>${tr('Choose a save')}</h2>
      <ul class="saves">${slots.map((s) => asking === s.id ? `<li class="ask"><p>${tr('Delete this save?')} ${tr('This cannot be undone.')}</p><button type="button" class="go bad" data-gone="${s.id}">${tr('Delete')}</button><button type="button" class="go dull" data-stay>${tr('Cancel')}</button></li>` : `<li><label class="one"><input type="radio" name="save" value="${s.id}" ${s.id === pick ? 'checked' : ''}>${about(s, ui.portrait(s.data))}</label><button type="button" class="x" data-drop="${s.id}" aria-label="${tr('Delete')}">✕</button></li>`).join('')}</ul>
      <p class="err" role="alert" hidden></p><button class="go">${tr('Play')}</button><div class="row"><button type="button" class="go dull" data-new>${tr('New hero')}</button><button type="button" class="go dull" data-open>${tr('Open a save file')}</button><input type="file" accept=".json,application/json" hidden></div>`;
    for (const b of box.querySelectorAll<HTMLButtonElement>('.tongue button')) b.onclick = () => { if (b.lang !== lang) { choose(other.id); location.reload(); } };
    box.querySelector<HTMLInputElement>('[type=file]')!.onchange = async (e) => {
      const f = (e.target as HTMLInputElement).files?.[0], data = f && await fromFile(f), err = box.querySelector<HTMLElement>('.err')!; if (!f) return;
      const s: Saved | null = data ? { id: newId(), hero: newId(), auto: false, time: Date.now(), data } : null;
      if (!s || !keep(s)) { err.textContent = tr(s ? 'Could not save: this browser has no room or does not allow it.' : 'That file is not a save of this game.'); err.hidden = false; return; }
      slots = saves(); show(s.id); draw();
    };
  };
  const show = (id: string) => { pick = id; const s = slots.find((x) => x.id === id); if (s) { game.s = structuredClone(s.data); game.dress(); } };
  box.onchange = (e) => { const t = e.target as HTMLInputElement; if (t.name === 'save') show(t.value); };
  box.ondblclick = (e) => { if ((e.target as HTMLElement).closest('.one')) box.requestSubmit(); };
  box.onclick = (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('button'); if (!b) return; const d = b.dataset;
    if (d.drop) { asking = d.drop; draw(); } else if ('stay' in d) { asking = ''; draw(); } else if ('new' in d) creator(); else if ('open' in d) box.querySelector<HTMLInputElement>('[type=file]')!.click();
    else if (d.gone) { drop(d.gone); slots = slots.filter((s) => s.id !== d.gone); asking = ''; if (!slots.length) return creator(); if (pick === d.gone) show(slots[0].id); draw(); }
  };
  box.onsubmit = (e) => { e.preventDefault(); const s = slots.find((x) => x.id === pick); if (s) { sfx('win'); void enter(s); } };
  show(pick); draw(); document.body.append(box);
}
/** The face on a card, with the outfit that hero starts in. */
const card = (h: Hero) => { const key = 'card' + h.id; let p = photos.get(key); if (!p) photos.set(key, p = photo('hero', (q) => q.wear({ ...h.look, suit: h.suit.slice(5) }))); return p; };
function creator() {
  shut(); game.s = save; let hero = HEROES[0];
  const sw: Record<string, string[]> = { hairColor: ['#f0b45c', '#40353a', '#c49be6', '#464a96', '#b8562e', '#5b3a2c', '#e88fb4', '#4aa5a0', '#e8e4ee'], top: ['#e79ab4', '#5a8fe0', '#f2b441', '#63b56b', '#e2604f', '#8b6ad8', '#f3efe6', '#434a5e'], legs: ['#4f6fa8', '#3a3f55', '#7c5a3f', '#5c7a3c', '#8a4c6b', '#e4dccb'], eyes: EYES };
  const box = document.createElement('form'); box.className = 'title';
  box.innerHTML = `<h1>Prior Squad<b>Online</b></h1>${tongue()}<p>${tr('Monsters made of AI mistakes have overrun the north. Make a hero and find out what went wrong.')}</p>
    <label>${tr('Name')}<input name="name" maxlength="14" autocomplete="off" placeholder="${tr('Hero')}" spellcheck="false"></label>
    <fieldset class="heroes"><legend>${tr('Hero')}</legend>${HEROES.map((h) => `<label><input type="radio" name="as" value="${h.id}" ${h === hero ? 'checked' : ''}><img src="${card(h)}" alt=""><span>${tr(h.name)}</span></label>`).join('')}</fieldset>
    <section class="kit"></section>
    <fieldset class="cut"><legend>${tr('Hair')}</legend><div class="pick">${HAIR.map((h) => `<label><input type="radio" name="hair" value="${h}" ${h === hero.look.hair ? 'checked' : ''}><span>${tr({ bob: 'Bob', long: 'Long', short: 'Tousled', tail: 'Ponytail', knot: 'Topknot' }[h]!)}</span></label>`).join('')}</div></fieldset>
    ${Object.entries(sw).map(([k, cs]) => `<fieldset class="${k}"><legend>${tr({ hairColor: 'Hair colour', top: 'Hoodie', legs: 'Trousers', eyes: 'Eyes' }[k]!)}</legend><div class="dots">${cs.map((c, i) => `<label style="--c:${c}"><input type="radio" name="${k}" value="${c}" ${c === hero.look[k as 'top'] ? 'checked' : ''} aria-label="${tr('Colour {0}', i + 1)}"><i></i></label>`).join('')}</div></fieldset>`).join('')}
    <p class="err" role="alert" hidden></p><button class="go">${tr('Enter {0}', ZONES[0].name)}</button>${slots.length ? `<button type="button" class="go dull" data-back>${tr('Back to saves')}</button>` : ''}`;
  const put = (all: Record<string, string>) => { for (const [k, v] of Object.entries(all)) for (const r of box.querySelectorAll<HTMLInputElement>(`[type=radio][name=${k}]`)) r.checked = r.value === v; };
  const read = () => { const f = new FormData(box), v = (k: string) => String(f.get(k)); hero = HEROES.find((h) => h.id === v('as')) ?? hero; if (box.dataset.as !== hero.id) { box.dataset.as = hero.id; const j = JOBS[hero.id]; box.querySelector('.kit')!.innerHTML = `<ul>${j.skills.map((s) => `<li style="--c:${s.color}" title="${s.text}"><svg viewBox="0 0 24 24" fill="currentColor">${s.icon}</svg><span>${s.name}</span></li>`).join('')}</ul><p><b>${j.trait.name}</b> ${j.trait.text}</p>`; } game.s.job = hero.id; game.s.weapon = { id: hero.weapon, n: 1, r: 0 }; game.s.suit = { id: hero.suit, n: 1, r: 0 }; game.s.look = { hair: v('hair'), hairColor: v('hairColor'), top: v('top'), legs: v('legs'), eyes: v('eyes') }; return v('name').trim(); };
  box.oninput = (e) => { const t = e.target as HTMLInputElement; if (t.name === 'as') put({ ...HEROES.find((h) => h.id === t.value)!.look }); read(); game.dress(); if (t.name === 'as') game.me.puppet.strike(); };
  read(); game.dress();
  box.onsubmit = (e) => { e.preventDefault(); if (moving) return; const s = fresh(read() || tr('Hero'), game.s.look, hero);
    const start = () => { game.s = s; game.hero = newId(); game.own = newId(); game.dress(); const t = game.stats; s.hp = t.hp; s.mp = t.mp; game.me.place(...zone.town.start, Math.PI); }, go = () => { sfx('win'); game.me.puppet.act('cheer'); begin(); ui.toggle('help'); game.save(); };
    if (zone.id === ZONES[0].id) { start(); go(); } else void travel(ZONES[0], start).then((ok) => { if (ok) go(); }); };
  const back = box.querySelector<HTMLButtonElement>('[data-back]'); if (back) back.onclick = () => chooser();
  for (const b of box.querySelectorAll<HTMLButtonElement>('.tongue button')) b.onclick = () => { if (b.lang === lang) return; const name = read(); sessionStorage.setItem('draft', JSON.stringify({ name, as: hero.id, ...game.s.look })); choose(other.id); location.reload(); };
  const draft = sessionStorage.getItem('draft');             // what was picked before the language changed
  if (draft) { sessionStorage.removeItem('draft'); const { name, ...rest } = JSON.parse(draft) as Record<string, string>; box.querySelector<HTMLInputElement>('[name=name]')!.value = name; put(rest); read(); game.dress(); }
  document.body.append(box);
}

// --- running -----------------------------------------------------------------------------------------------------------------------
const project = (u: { x: number; y: number; z: number }): [number, number, number] => { tmp.set(u.x, u.y, u.z).project(camera); return [(tmp.x * 0.5 + 0.5) * innerWidth, (0.5 - tmp.y * 0.5) * innerHeight, tmp.z]; };
const mark = new THREE.Mesh(new THREE.RingGeometry(0.86, 1, 44).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#ff5b45', transparent: true, opacity: 0.85, depthWrite: false })); scene.add(mark);
function tick(dt: number) {
  swing(dt); game.update(dt, steer()); fx.update(dt); aim(dt); world.update(dt, camera.position);
  const t = game.target; mark.visible = !!t; if (t) { mark.position.set(t.pos.x, t.pos.y + 0.09, t.pos.z); mark.scale.setScalar(t.size * 1.35 * (1 + Math.sin(performance.now() / 180) * 0.04)); (mark.material as THREE.MeshBasicMaterial).color.set(t.kind === 'mob' ? '#ff5b45' : '#8fd0ff'); }
  const s = 64 / size * 4, ahead = title.on ? 0 : 7, x = Math.round((focus.x - Math.sin(view.yaw) * ahead) / s) * s, z = Math.round((focus.z - Math.cos(view.yaw) * ahead) / s) * s; sun.target.position.set(x, 0, z); sun.position.set(x - 38, 46, z + 34);
  camera.updateMatrixWorld(); if (mouse.on && !held.size && (mouse.next -= dt) < 0) point(); ui.frame(project); renderer.render(scene, camera);
}
let last = performance.now();
renderer.setAnimationLoop((now) => { const dt = Math.max(0, Math.min(0.05, (now - last) / 1000)); last = now; tick(dt); });

if (old) await enter(old); else if (draft) creator(); else chooser();
$load.classList.add('done');
if (import.meta.env.DEV) { const rpg = { game, ui, view, world, renderer, tick, fx, ZONES }; Object.assign(window, { rpg, autoplay: async () => (await import('./autoplay.dev')).autoplay(rpg), cards: async () => (await import('./tour.dev')).cards(rpg), tour: async (...a: unknown[]) => (await import('./tour.dev')).tour(rpg, ...(a as [string[], [number, number, number, number, number, number][]])) }); }
