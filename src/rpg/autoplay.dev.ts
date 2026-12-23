// Development only: plays the game by itself, much faster than real time, to test the whole quest line.
import * as D from './data';
import { zone } from './world';
export function autoplay(rpg: any) {
  const { game: g, ui, tick, renderer } = rpg, draw = renderer.render.bind(renderer), one = (q: string) => document.querySelector<HTMLElement>(q);
  const all = [...Object.values(D.ASK).flat(), ...Object.values(D.CLAIMS).flat()], far = (p: any) => Math.hypot(p.x - g.me.pos.x, p.z - g.me.pos.z);
  let deaths = 0; const drops: Record<string, number> = {}; let lastDeath = '';
  const run = (s: number) => { renderer.render = () => {}; for (let i = 0; i < s * 30; i++) tick(1 / 30); renderer.render = draw; };
  const answer = (wrong = false) => {
    const o = [...document.querySelectorAll<HTMLElement>('[data-opt]')]; if (!o.length) return false;
    const a = all.find((x) => x.q === one('.panel h2')!.textContent)!; o.find((b) => (b.querySelector('span')!.textContent === a.a[0]) !== wrong)!.click(); one('.why .go')!.click(); return true;
  };
  const step = () => {
    if (one('.panel.fallen')) { deaths++; lastDeath += ` lv${g.s.level}@${g.me.pos.x.toFixed(0)},${g.me.pos.z.toFixed(0)}`; one('[data-do=wake]')!.click(); return 'wake'; }
    if (answer(Math.random() < 0.15)) return 'ask';
    if (one('.panel.talk')) {
      for (const q of ['[data-finish]', '[data-accept]', '[data-show]', '[data-quiz]']) if (one(q)) { one(q)!.click(); return q; }
      if (one('#repo')) { one('#repo')!.querySelector('input')!.value = 'github.com/me/tiny-bot'; (one('#repo') as HTMLFormElement).requestSubmit(); return 'repo'; }
      if (one('[data-repo]')) { one('[data-repo]')!.click(); return 'repo?'; }
      one('[data-do=close]')!.click(); return 'close';
    }
    const s = g.s, v = (x: any) => x ? ((D.ITEMS[x.id].atk ?? 0) + (D.ITEMS[x.id].def ?? 0)) * D.RARITY[x.r].k : 0;
    s.bag.forEach((b: any, i: number) => { if (!b) return; const it = D.ITEMS[b.id]; if (it.slot && (it.level ?? 1) <= s.level) { if (v(b) > v(s[it.slot])) g.use(i); else if (v(b) < v(s[it.slot])) { s.bag[i] = null; s.gold += it.price * 0.4 | 0; } } });
    if (s.hp < g.stats.hp * 0.5) g.quick(g.count('potion_hp') ? 'potion_hp' : 'elixir');
    if (g.target?.kind === 'mob' && !g.target.dead && g.auto) { if (s.hp < g.stats.hp * 0.55) g.cast(2); g.cast(0); g.cast(3); g.cast(1); return 'fight'; }
    if (g.path.length) return 'walk';
    const near = g.drops.find((d: any) => far(d.pos) < 9 && s.bag.includes(null) && d.t < 20); if (near) { g.go(near.pos.x, near.pos.z); return 'loot'; }
    const rank = (q: D.Quest) => (g.status(q) === 'ready' ? 0 : 10) + q.level, Q = D.QUESTS.filter((q) => q.town === zone.id && ['ready', 'on'].includes(g.status(q))).sort((a, b) => rank(a) - rank(b)), open = D.QUESTS.find((q) => q.town === zone.id && g.status(q) === 'open');
    if (Q[0] && g.status(Q[0]) === 'ready') { g.follow(Q[0]); return 'hand in ' + Q[0].id; }
    if (open) { g.talk(g.npcs.find((n: any) => n.who.id === open.from)); return 'open ' + open.id; }
    if (Q[0]) { g.follow(Q[0]); return 'do ' + Q[0].id; }
    if (D.QUESTS.every((q) => g.status(q) === 'done')) return 'END';
    if (g.onward && g.open(g.onward)) return 'TRAVEL';
    const own = D.LIFE[zone.id].mobs.slice(0, 3), key = own.filter((k) => D.MOBS[k].level <= s.level).at(-1) ?? own[0], m = g.mobs.filter((x: any) => x.key === key && !x.dead).sort((a: any, b: any) => far(a.pos) - far(b.pos))[0];
    if (m) g.go(m.pos.x, m.pos.z, () => g.click(m)); return 'grind ' + key;
  };
  let clock = 0; const levels: string[] = [];
  const towns: string[] = [];
  const journal: string[] = [];
  const play = async (sec: number, wall = 20) => {
    const start = performance.now();
    const seen: string[] = []; let level = g.s.level;
    for (let t = 0; t < sec; t += 0.4) { const r = step(); localStorage.setItem('crumb', `${r} ${zone.id} ${Math.round(clock)} ${JSON.stringify([g.me.pos.x, g.me.pos.z, g.path.slice(0, 3), g.target?.name])}`); if (journal.at(-1)?.split(' ~')[0] !== r) journal.push(`${r} ~${Math.round(clock)} ${zone.id} ${g.me.pos.x.toFixed(0)},${g.me.pos.z.toFixed(0)} hp${g.s.hp | 0}`); if (r === 'END') { seen.push(r); break; } if (performance.now() - start > wall * 1000) break;
      if (r === 'TRAVEL') { towns.push(`${zone.id} lv${g.s.level} ${Math.round(clock)}s d${deaths} g${g.s.gold} ${g.s.weapon?.id} ${g.s.suit?.id}`); const to = g.onward.id; g.gate(); run(25); if (!one('.panel.travel')) { seen.push('NO GATE'); break; } one(`[data-town=${to}]`)!.click(); await new Promise((q) => setTimeout(q, 2500)); continue; } if (!['fight', 'walk', 'ask'].includes(r) && seen.at(-1) !== r) seen.push(r); run(0.4); clock += 0.4; if (g.s.level !== level) { level = g.s.level; levels.push(`${level}@${Math.round(clock)}s`); } }
    void drops; return { towns, zone: zone.id, level: g.s.level, clock: Math.round(clock), levels: levels.join(' '), gold: g.s.gold, deaths, lastDeath, at: [g.me.pos.x, g.me.pos.z].map((x: number) => x.toFixed(0)).join(), done: D.QUESTS.filter((q) => g.status(q) === 'done').length, worn: [g.s.weapon?.id, g.s.weapon?.r, g.s.suit?.id, g.s.suit?.r], bag: g.s.bag.filter(Boolean).map((b: any) => b.id + 'x' + b.n).join(), seen: seen.slice(-22).join(' | ') };
  };
  ui.close(); return { journal, play, run, step, answer };
}
