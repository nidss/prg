// How the skills of every class play out. Their names, prices and pictures are in jobs.ts.
import * as THREE from 'three';
import { MobUnit, type Game } from './game';
import { blocked, height } from './world';

type Play = (g: Game, m: MobUnit, color: string) => void;
const { PI, sin, cos, atan2, hypot, random } = Math;
const flat = (a: THREE.Vector3, b: THREE.Vector3) => hypot(a.x - b.x, a.z - b.z);
/** Everything alive around a point. */
const around = (g: Game, x: number, z: number, r: number) => g.mobs.filter((o) => !o.dead && hypot(o.pos.x - x, o.pos.z - z) < r + o.size);
/** Everything alive in front of the hero, up to half an angle to each side. */
const before = (g: Game, r: number, half: number) => around(g, g.me.pos.x, g.me.pos.z, r).filter((o) => { const a = atan2(o.pos.x - g.me.pos.x, o.pos.z - g.me.pos.z) - g.me.want; return flat(o.pos, g.me.pos) < 1.2 || Math.abs(atan2(sin(a), cos(a))) < half; });
const turn = (g: Game) => { const t = g.target; if (t instanceof MobUnit && !t.dead) g.me.look(t.pos.x, t.pos.z); };
function heal(g: Game, part: number, color: string) { g.heal(g.stats.hp * part); g.fx.beam(g.me.pos.x, g.me.pos.z, color, 0.9, 1); g.sound('win'); }

export const PLAY: Record<string, Play> = {
  // --- swordsman
  bash(g, m, c) {
    g.me.puppet.strike(1); g.swing = 0.6;
    g.after(0.22, () => { g.fx.slash(g.me.pos, g.me.want, c, 2.5); g.strike(m, 1.8, c); g.stun(m, 1.5); const p = m.chest; g.fx.spark(p.x, p.y, p.z, '#fff0b0', { n: 26, speed: 6, size: 0.35 }); });
  },
  cleave(g, _m, c) {
    turn(g); g.me.puppet.strike(0.9); g.swing = 0.65;
    g.after(0.2, () => { g.fx.slash(g.me.pos, g.me.want, c, 3.6); g.fx.slash(g.me.pos, g.me.want, '#ffffff', 2.6); for (const o of before(g, 3.6, 1.35)) { g.strike(o, 1.7, c); g.target ??= o; } });
  },
  guard(g, _m, c) { g.me.puppet.act('cast', 1.2); g.swing = 0.5; heal(g, 0.2, c); g.boon.guard = Math.round(g.stats.hp * 0.35); g.boon.guardFor = 8; g.fx.dome(g.me, c, () => g.boon.guardFor > 0 && g.boon.guard > 0); },
  judge(g, m, c) {
    const { x, z } = m.pos; g.leap(x, z, 0.42, m.size + 1.1, 2.2); g.me.puppet.act('attack', 0.9); g.swing = 0.8; g.boon.safe = 0.5; g.fx.ring(x, z, 4.2, c, 0.5);
    g.fx.sword(x, z, c, 0.44, () => { for (const o of around(g, x, z, 4.3)) { g.strike(o, 3.3, c); g.stun(o, 0.8); } });
  },
  // --- fighter
  combo(g, m, c) {
    g.swing = 0.85; for (let i = 0; i < 4; i++) g.after(0.08 + i * 0.17, () => { if (m.dead || g.me.dead) return; g.me.look(m.pos.x, m.pos.z); g.me.puppet.strike(1.7); g.after(0.07, () => { g.strike(m, 0.52, c); if (i === 3) g.shove(m, 1.4); }); });
  },
  quake(g, _m, c) {
    g.me.puppet.act('spin', 1.2); g.swing = 0.7; const { x, z } = g.me.pos;
    g.after(0.3, () => { g.fx.ring(x, z, 5, c, 0.5); g.fx.ring(x, z, 3.4, '#ffffff', 0.35); for (let i = 0; i < 10; i++) { const a = (i / 10) * PI * 2; g.fx.spark(x + sin(a) * 2.6, height(x, z) + 0.2, z + cos(a) * 2.6, '#c9a27a', { n: 6, up: 4.5, speed: 1.5, size: 0.4 }); } for (const o of around(g, x, z, 3.9)) { g.strike(o, 1.35, c); g.stun(o, 0.9); g.shove(o, 1.8); g.target ??= o; } });
  },
  breath(g, _m, c) { g.me.puppet.act('cheer', 1.6); g.swing = 0.4; heal(g, 0.35, c); g.boon.haste = 8; },
  push(g, m, c) {
    const from = g.me.pos.clone(); g.leap(m.pos.x, m.pos.z, 0.24, m.size + 0.7, 0); g.me.puppet.strike(1.1); g.swing = 0.7; g.boon.safe = 0.35;
    for (let i = 1; i < 8; i++) g.fx.spark(from.x + (m.pos.x - from.x) * i / 8, from.y + 0.8, from.z + (m.pos.z - from.z) * i / 8, c, { n: 6, speed: 1.6, up: 0.6, size: 0.4, life: 0.4, fall: 0 });
    g.after(0.26, () => { const { x, z } = m.pos; g.fx.ring(x, z, 4.4, c, 0.45); g.fx.slash(g.me.pos, g.me.want, c, 2.8); for (const o of around(g, x, z, 3.6)) if (o !== m) { g.strike(o, 1.3, c); g.shove(o, 1.8); } g.strike(m, 3, c); g.shove(m, 2.2); });
  },
  // --- witch
  bolts(g, m, c) { g.me.puppet.strike(1); g.swing = 0.6; for (let i = 0; i < 3; i++) g.after(0.16 + i * 0.13, () => { const p = g.me.chest; p.x += (i - 1) * 0.5; p.y += 0.5; g.fx.shoot(p, () => m.chest, c, () => g.strike(m, 0.68, c), 1.4); }); },
  frost(g, m, c) {
    g.me.puppet.act('cast', 1.3); g.swing = 0.6; const { x, z } = m.pos; g.fx.ring(x, z, 3.6, c, 0.6);
    g.after(0.28, () => { g.fx.ice(x, z, 3.2); g.sound('hit'); for (const o of around(g, x, z, 3.7)) { g.strike(o, 1.25, c); g.slow(o, 4); } });
  },
  cache(g, _m, c) { g.me.puppet.act('cast', 1.2); g.swing = 0.5; heal(g, 0.3, c); const n = Math.round(g.stats.mp * 0.25); g.s.mp = Math.min(g.stats.mp, g.s.mp + n); g.fx.text(g.me.head, '+' + n + ' MP', 'mana', g.camera); },
  meteor(g, m, c) {
    g.me.puppet.act('cast', 1); g.swing = 0.7; const { x, z } = m.pos; g.fx.warn(x, z, 4.4, 0.7, c);
    for (let i = 0; i < 5; i++) { const a = i * 2.4 + 0.5, r = i ? 1.9 : 0, u = x + sin(a) * r, v = z + cos(a) * r; g.after(0.25 + i * 0.2, () => g.fx.meteor(u, v, c, () => { for (const o of around(g, u, v, 3.3)) g.strike(o, 0.8, c); })); }
  },
  // --- shadow
  backdoor(g, m, c) {
    const { me } = g, a = atan2(m.pos.x - me.pos.x, m.pos.z - me.pos.z), r = m.size + 0.9; g.fx.puff(me.pos, c);
    for (const d of [0, 0.5, -0.5, 1, -1, 1.6, -1.6]) { const x = m.pos.x + sin(a + d) * r, z = m.pos.z + cos(a + d) * r; if (!blocked(x, z)) { me.place(x, z, atan2(m.pos.x - x, m.pos.z - z)); break; } }
    g.fx.puff(me.pos, c); me.look(m.pos.x, m.pos.z); me.puppet.strike(1.5); g.swing = 0.5; g.after(0.14, () => { g.fx.slash(me.pos, me.want, c, 2.2); g.strike(m, 1.25, c, true); });
  },
  fan(g, _m, c) {
    turn(g); g.me.puppet.strike(1.2); g.swing = 0.6;
    g.after(0.18, () => { const { x, z } = g.me.pos, w = g.me.want; for (let i = -3; i < 4; i++) g.fx.bolt(x, z, w + i * 0.2, 7, c, 0.26, 0.6); g.after(0.12, () => { for (const o of before(g, 7, 0.8)) { g.strike(o, 1, c); g.venom(o, 0.9); g.target ??= o; } }); });
  },
  fade(g, _m, c) { g.fx.puff(g.me.pos, c); g.me.puppet.act('cast', 1.6); g.swing = 0.3; heal(g, 0.25, c); g.boon.hide = 4; g.boon.sure = true; g.auto = false; g.unseen(); },
  diffs(g, m, c) {
    const { me } = g; g.boon.safe = 1.5; g.swing = 1.5; g.fx.puff(me.pos, c);
    for (let i = 0; i < 8; i++) g.after(0.08 + i * 0.16, () => {
      if (m.dead || me.dead) return; const a = i * 2.4 + 1, r = m.size + 0.95, x = m.pos.x + sin(a) * r, z = m.pos.z + cos(a) * r;
      if (!blocked(x, z)) me.place(x, z, a + PI); me.look(m.pos.x, m.pos.z); me.puppet.strike(2); g.fx.puff(me.pos, c, 5); g.fx.slash(me.pos, me.want, i % 2 ? '#ffffff' : c, 2.3); g.strike(m, 0.44, c);
    });
  },
  // --- archer
  pierce(g, m, c) {
    g.me.puppet.strike(1.1); g.swing = 0.6;
    g.after(0.24, () => {
      const { x, z } = g.me.pos, w = atan2(m.pos.x - x, m.pos.z - z), dx = sin(w), dz = cos(w); g.fx.bolt(x, z, w, 14, c, 0.34, 1.3);
      for (const o of g.mobs) { const u = o.pos.x - x, v = o.pos.z - z, along = u * dx + v * dz; if (!o.dead && along > 0 && along < 14 && Math.abs(u * dz - v * dx) < o.size + 0.7) g.after(along / 42, () => g.strike(o, 1.85, c)); }
    });
  },
  volley(g, m, c) {
    g.me.puppet.strike(1); g.swing = 0.65; const list = [m, ...around(g, g.me.pos.x, g.me.pos.z, 13).filter((o) => o !== m).sort((a, b) => flat(a.pos, g.me.pos) - flat(b.pos, g.me.pos))].slice(0, 5);
    g.after(0.24, () => list.forEach((o, i) => g.after(i * 0.04, () => g.fx.shoot(g.me.chest, () => o.chest, c, () => g.strike(o, 1.25, c), 1.2))));
  },
  rollback(g, _m, c) { const t = g.target, a = t ? atan2(g.me.pos.x - t.pos.x, g.me.pos.z - t.pos.z) : g.me.face + PI, { x, z } = g.me.pos; g.fx.puff(g.me.pos, c); g.leap(x + sin(a) * 6, z + cos(a) * 6, 0.36, 0, 1.1, true); g.boon.safe = 0.4; g.swing = 0.3; heal(g, 0.3, c); g.boon.swift = 5; },
  rain(g, m, c) {
    g.me.puppet.strike(0.9); g.swing = 0.6; const { x, z } = m.pos; g.fx.warn(x, z, 4, 0.5, c);
    for (let i = 0; i < 7; i++) g.after(0.4 + i * 0.42, () => { for (let k = 0; k < 9; k++) { const a = random() * PI * 2, r = Math.sqrt(random()) * 3.8; g.fx.drop(x + sin(a) * r, z + cos(a) * r, c, random() * 0.25); } g.after(0.2, () => { for (const o of around(g, x, z, 4)) g.strike(o, 0.52, c); }); });
  },
  // --- newcomer
  slash(g, m, c) { const { shot } = g.stats; g.me.puppet.strike(1.1); g.swing = 0.6; g.after(0.2, () => { g.fx.slash(g.me.pos, g.me.want, c, 2.4); if (shot) g.fx.shoot(g.me.chest, () => m.chest, c, () => g.strike(m, 1.9, c)); else g.strike(m, 1.9, c); }); },
  spin(g, _m, c) { g.me.puppet.act('spin'); g.swing = 0.7; g.fx.slash(g.me.pos, g.me.face, c, 3, true); for (const w of [0.2, 0.48]) g.after(w, () => { for (const o of around(g, g.me.pos.x, g.me.pos.z, 3.2)) { g.strike(o, 0.7, c); g.target ??= o; } }); },
  heal(g, _m, c) { g.me.puppet.act('cast', 1.2); g.swing = 0.5; heal(g, 0.4, c); },
  nova(g, m, c) { g.me.puppet.act('cast', 1.2); g.swing = 0.6; const { x, z } = m.pos; g.fx.ring(x, z, 4, c, 0.8); g.after(0.3, () => g.fx.star(x, z, c, () => { for (const o of around(g, x, z, 4.4)) g.strike(o, 3.2, c); })); },
};
