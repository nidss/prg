import '@fontsource/kanit/400.css';
import '@fontsource/kanit/500.css';
import '@fontsource/kanit/600.css';
import '@fontsource/kanit/700.css';
import '@fontsource/chango/400.css';
import './style.css';
import * as THREE from 'three';
import { LANGS, type LangId } from './data/languages';
import { quest } from './data/quests';
import { HomeScene } from './scene/home';
import { Overview } from './scene/overview';
import { MapScene, preload, type MapEvents, type Target } from './scene/map';
import { clock } from './scene/sprite';
import { toggleMute } from './sfx';
import { commit, reviewDue, save } from './state';
import { UI } from './ui';

const canvas = document.querySelector<HTMLCanvasElement>('#view')!;
const curtain = document.querySelector<HTMLElement>('#clouds')!;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });

let home: HomeScene | null = null;
let map: MapScene | null = null;
let busy = false;
/** The town whose gate she comes out of when she returns to the world map. */
let town: LangId | null = null;
let overview: Overview | null = null;
let place: 'home' | 'world' | LangId = 'home';

/** Fetches a town's pictures while the player is still on the way. */
const fetchTown = (t: Target | null) => { if (t?.type === 'town') void preload(t.id); };

const events: MapEvents = {
  arrive(t) {
    if (busy || ui.modal) return;
    if (t.type === 'exit') void go('world');
    else if (t.type === 'town') void go(t.id);
    else ui.openQuest(t.id);
  },
  hover(t) { canvas.dataset.hover = t ? t.type : ''; fetchTown(t); },
  near(t) { ui.prompt(t); fetchTown(t); },
};

const ui = new UI({
  go: (to) => void go(to),
  signIn() { save.signedIn = true; commit(); void go('world'); },
  signOut() { save.signedIn = false; commit(); void go('home'); },
  focusQuest: (id) => map?.setFocus(id),
  refreshQuest: (id) => map?.refresh(id),
  visit: (id) => map?.goTo({ type: 'quest', id }),
  enter: () => { if (!ui.modal && !busy) map?.enter(); },
});

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function go(to: 'home' | 'world' | LangId) {
  if (busy) return;
  busy = true;
  map?.releaseKeys();
  if (map) map.active = false;
  ui.closeAll();
  ui.prompt(null);
  curtain.classList.add('shut');
  await wait(650);
  try {
    if (to === 'home') {
      place = 'home';
      town = null;
      map?.dispose(); map = null;
      home ??= await new HomeScene().load();
      ui.showHome();
    } else {
      if (to !== 'world') town = to;
      map?.dispose(); map = null; overview = null;
      map = await new MapScene(to, events, to === 'world' ? town : null).load();
      place = to;
      ui.showMap(to);
      overview = new Overview(document.querySelector('.mini')!, map);
    }
    canvas.dataset.hover = '';
  } catch (e) {
    console.error(e);
    ui.toast('Could not load this map. Please reload the page.');
  }
  curtain.classList.remove('shut');
  busy = false;
  if (place === 'home') void preload('world');
  if (place === 'world') void preload('golang');
}

// ---- input -----------------------------------------------------------------

const norm = (e: PointerEvent): [number, number] => [(e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2];
let press: { x: number; y: number; moved: boolean } | null = null;

canvas.addEventListener('pointerdown', (e) => {
  if (e.button !== 0) return;
  press = { x: e.clientX, y: e.clientY, moved: false };
  canvas.setPointerCapture(e.pointerId);
});
addEventListener('pointermove', (e) => {
  const [x, y] = norm(e);
  home?.move(x, y);
  ui.tilt(x, y);
  if (!map) return;
  if (press) {
    if (Math.hypot(e.clientX - press.x, e.clientY - press.y) > 6) press.moved = true;
    if (press.moved) { map.drag(e.movementX, e.movementY); canvas.dataset.hover = 'drag'; }
  } else if (e.target === canvas) map.move(x, y);
  else map.leave();
});
canvas.addEventListener('pointerup', (e) => {
  if (press && !press.moved && map && !busy && !ui.modal) map.click(...norm(e));
  if (press?.moved) canvas.dataset.hover = '';
  press = null;
});
canvas.addEventListener('pointercancel', () => (press = null));
canvas.addEventListener('wheel', (e) => { e.preventDefault(); map?.wheel(e.deltaY); }, { passive: false });

addEventListener('keydown', (e) => {
  if (e.key === 'Escape') return ui.back();
  if (e.target instanceof HTMLInputElement || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.code === 'KeyM') return ui.toast(toggleMute() ? 'Sound off' : 'Sound on');
  if (ui.modal || busy || !map) return;
  if ((e.code === 'Enter' || e.code === 'Space') && e.target instanceof HTMLButtonElement) return;
  if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault();
  if (!e.repeat) map.key(e.code, true);
});
addEventListener('keyup', (e) => map?.key(e.code, false));
addEventListener('blur', () => map?.releaseKeys());

// ---- loop ------------------------------------------------------------------

function resize() {
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight, false);
  const s = Math.max(0.42, Math.min(innerWidth / 1920, innerHeight / 1080));
  document.documentElement.style.setProperty('--s', String(s));
  document.documentElement.style.setProperty('--dialog', String(Math.min(innerHeight / 1124, innerWidth / 824)));
  document.documentElement.style.setProperty('--panel', String((innerWidth - 93 * s) / 377));
  document.documentElement.style.setProperty('--side', String(innerHeight / 1080));
}
addEventListener('resize', resize);
resize();

let reviewing = false;
async function review() {
  if (reviewing || busy || ui.typing) return; // never throw away a half-typed answer
  const r = reviewDue();
  if (!r) return;
  reviewing = true;
  map?.refresh(r.id);
  const q = quest(r.id);
  if (place === q.lang && map) {
    if (r.approved) {
      ui.closeAll();
      ui.fight(true); // no input while the fight plays
      await map.defeat(r.id).finally(() => ui.fight(false));
    }
    ui.openQuest(r.id);
  } else ui.toast(`${LANGS.find((l) => l.id === q.lang)!.name} quest ${q.no} ${r.approved ? 'approved' : 'rejected'}`);
  reviewing = false;
}
setInterval(() => void review(), 400);

let last = performance.now();
renderer.setAnimationLoop((now) => {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  clock.value += dt;
  const aspect = innerWidth / innerHeight;
  if (map) { map.paused = ui.modal || busy; map.update(dt, aspect); overview?.draw(); renderer.render(map.scene, map.camera); }
  else if (place === 'home' && home) { home.update(dt, aspect); renderer.render(home.scene, home.camera); }
});

if (import.meta.env.DEV) Object.assign(window, { game: { get map() { return map; }, ui, save, go, renderer } });

await document.fonts.load('600 21px Kanit');
await document.fonts.load('700 25px Kanit');
void go(save.signedIn ? 'world' : 'home');
