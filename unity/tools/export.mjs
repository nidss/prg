// Takes the rules, words and land of the web version and writes them down for Unity. node unity/tools/export.mjs
// The land: x runs east and z south there; Unity turns z around when it reads this.
import { rolldown } from 'rolldown';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { pathToFileURL } from 'node:url';
import { deflateSync, crc32 } from 'node:zlib';

const root = resolve(import.meta.dirname, '../..'), src = join(root, 'src/rpg'), out = join(root, 'unity/game/Assets');
const dir = mkdtempSync(join(tmpdir(), 'aiq-'));
const fake = () => new Proxy(function () {}, { get: (_, k) => (k === Symbol.toPrimitive ? () => '' : fake()), apply: () => fake(), construct: () => fake(), set: () => true });
const real = new Set(['zone']);

async function load(lang) {
  globalThis.localStorage = { getItem: (k) => (k === 'prior-squad-lang' ? lang : null), setItem() {} };
  globalThis.document = { documentElement: {}, createElement: () => fake(), addEventListener() {}, querySelector: () => null }; globalThis.window = globalThis; globalThis.addEventListener ??= () => {};
  const entry = `export * as data from '${src}/data.ts'; export * as world from '${src}/world.ts'; export * as zones from '${src}/zones.ts'; export * as jobs from '${src}/jobs.ts'; export * as lang from '${src}/lang.ts'; export * as plans from '${src}/plans.ts';`;
  const b = await rolldown({
    input: 'entry', platform: 'node', transform: { define: { 'import.meta.env.DEV': 'false', 'import.meta.env.BASE_URL': '"/"' } },
    plugins: [{ name: 'entry', resolveId: (i) => (i === 'entry' ? '\0entry' : null), load: (i) => (i === '\0entry' ? entry : null),
      transform: (code, id) => (id.endsWith('/world.ts') ? code + `\nexport const probe = { ground, soil, shore, road, kerb, townD, arenaD, inside, noise, onDeck, solid, tall, W, H, CELL, get spots() { return spots; }, get walks() { return walks; }, get bridge() { return bridge; }, set(z) { zone = z; ARENA.x = z.ax; bridge = z.river ? riverZ(0) : 0; layout(); } };` : null) }],
  });
  const file = join(dir, lang + '.mjs'); await b.write({ file, format: 'esm', codeSplitting: false }); return import(pathToFileURL(file));
}
function png(w, h, rgba) {
  const raw = Buffer.alloc(h * (w * 4 + 1)); for (let j = 0; j < h; j++) rgba.copy(raw, j * (w * 4 + 1) + 1, j * w * 4, (j + 1) * w * 4);
  const part = (t, d) => { const a = Buffer.concat([Buffer.from(t), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(crc32(a)); return Buffer.concat([l, a, c]); };
  const head = Buffer.alloc(13); head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part('IHDR', head), part('IDAT', deflateSync(raw, { level: 9 })), part('IEND', Buffer.alloc(0))]);
}
const save = (name, v) => { writeFileSync(join(out, name), v); console.log(name, Math.round(v.length / 1024) + ' kB'); };

const flat = (o) => Object.entries(o).map(([id, v]) => ({ id, ...v })), ask = (a) => a.map((q) => ({ q: q.q, a: q.a, why: q.why })), r2 = (v) => Math.round(v * 1000) / 1000;
const hex = (c) => '#' + c.map((v) => Math.max(0, Math.min(255, Math.round(v * 255))).toString(16).padStart(2, '0')).join('');
/** How a town looks: sky, water, paving and what floats in the air. */
const look = (Z) => ({ water: Z.water, sky: Z.sky, pave: hex(Z.land.pave), ruin: hex(Z.land.ruinPave), edge: hex(Z.land.edge), paving: ['slabs', 'pixels', 'hex', 'planks', 'circuit'].indexOf(Z.town.paving), accent: Z.town.accent, grass: Z.grass, coast: Z.coast ?? 0, air: Z.air ? { fall: 0, drift: 0, glow: false, ...Z.air } : undefined });

for (const lang of ['en', 'th']) {
  const { data: D, jobs, zones, lang: L } = await load(lang), town = Object.fromEntries(Object.entries(D.LIFE).flatMap(([t, l]) => l.mobs.map((m) => [m, t])));
  save(`Resources/Data/${lang}.json`, JSON.stringify({
    lang, zones: zones.ZONES.map((z) => ({ id: z.id, name: z.name, topic: z.topic, subject: z.subject, places: z.places, level: z.level, look: look(z), mobs: D.LIFE[z.id].mobs, stock: D.LIFE[z.id].stock, shop: D.LIFE[z.id].shop, chat: z.id === 'golang' ? D.CHATTER : D.LIFE[z.id].chat, claims: ask(D.CLAIMS[z.id]) })),
    items: flat(D.ITEMS), rarity: D.RARITY, heroes: D.HEROES.map(({ look, ...h }) => h), mobs: Object.entries(D.MOBS).map(([id, m]) => ({ id, town: town[id], ...m, loot: m.loot.map(([id, p]) => ({ id, p })) })), people: D.PEOPLE,
    quests: D.QUESTS.map((q) => ({ ...q, items: (q.items ?? []).map(([id, n, r]) => ({ id, n, r: r ?? 0 })) })), ask: Object.entries(D.ASK).map(([id, v]) => ({ id, list: ask(v) })), bots: D.BOTS,
    jobs: Object.entries(jobs.JOBS).map(([id, j]) => ({ id, trait: j.trait, skills: j.skills.map((k) => ({ ...k, reach: k.reach ?? -1, icon: [...k.icon.matchAll(/ d="([^"]+)"/g)].map((m) => m[1]).join(' ') })) })),
    ui: Object.entries(L.words?.ui ?? {}).map(([en, text]) => ({ en, text })),
  }));
}
const { world: { probe: P }, world: W, zones } = await load('en');
for (const Z of zones.ZONES) {
  P.set(Z); const at = `World/${Z.id}/`; mkdirSync(join(out, at), { recursive: true });
  const X0 = -115, X1 = 115, Z0 = -160, Z1 = 122;
  const nx = 461, nz = 565, h = new Int16Array(nx * nz); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const v = Math.round(P.ground(X0 + i * .5, Z0 + j * .5) * 500); if (Math.abs(v) > 32767) throw Error('too high'); h[j * nx + i] = v; }
  save(at + 'height.bytes', Buffer.from(h.buffer)); save(at + 'solid.bytes', Buffer.from(P.solid)); save(at + 'tall.bytes', Buffer.from(Uint8Array.from(P.tall, (v) => Math.min(255, v * 10))));
  const w = 1150, t = 1410, soil = Buffer.alloc(w * t * 4), mask = Buffer.alloc(w * t * 4), c8 = (v) => Math.max(0, Math.min(255, Math.round(v * 255))), sm = (a, b, v) => { v = Math.max(0, Math.min(1, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
  for (let j = 0; j < t; j++) for (let i = 0; i < w; i++) {
    const x = X0 + (i + .5) / w * (X1 - X0), z = Z0 + (j + .5) / t * (Z1 - Z0), k = (j * w + i) * 4, s = P.soil(x, z), inTown = P.townD(x, z) === 0 || (P.townD(x, z) < 6 && Math.abs(x) < 4);
    for (let q = 0; q < 3; q++) soil[k + q] = c8(s[q]); soil[k + 3] = 255;
    const d = P.road(x, z) + (P.noise(x * 1.3, z * 1.3) - .5) * 1.1; mask[k] = c8(sm(2.6, 1.4, d) * (P.townD(x, z) === 0 ? 0 : 1)); mask[k + 1] = c8(P.shore(x, z) / 8 + .5); mask[k + 2] = c8(s[3]); mask[k + 3] = c8(inTown ? Math.max(-1, Math.min(1, P.kerb(x, z))) * .5 + .5 : 1);
  }
  save(at + 'soil.bytes', png(w, t, soil)); save(at + 'mask.bytes', png(w, t, mask));
  const spots = []; for (const [name, list] of Object.entries(P.spots)) spots.push({ name, at: list.flatMap((s) => [r2(s.x), r2(s.z), r2(s.r), r2(s.s), r2(s.y ?? P.ground(s.x, s.z) - (/^(tree|pine|rock|bush|berry)/.test(name) ? .08 : 0))]) });
  const T = Z.town;
  save(at + 'world.json', JSON.stringify({ x: W.X, z0: W.Z0, z1: W.Z1, cell: P.CELL, w: P.W, h: P.H, arena: [W.ARENA.x, W.ARENA.z, W.ARENA.r], town: [W.TOWN.x, W.TOWN.z0, W.TOWN.z1], start: T.start, hub: [T.hub[0], T.hub[1], T.hub[2] ?? 0], hall: T.hall, portal: [W.PORTAL.x, W.PORTAL.z, W.PORTAL.turn], river: !!Z.river, bridge: P.bridge, decks: T.decks.flat(), walks: P.walks.flat(), spots }));
  console.log(Z.id, spots.map((s) => s.name + ':' + s.at.length / 5).join(' '));
}
rmSync(dir, { recursive: true });
