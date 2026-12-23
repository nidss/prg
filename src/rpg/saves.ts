// Saved games. Each one has its own entry in the browser's storage: one that the game keeps by itself for every hero, and those the player makes.
import { ITEMS, QUESTS, xpFor, type Rarity, type Slot } from './data';
import { EYES, HAIR } from './models';
import { ZONES } from './zones';
import { BAG, type Save, type Stack } from './game';
import { JOBS, jobOf } from './jobs';

export interface Saved { id: string; /** The same for all saves of one character. */ hero: string; auto: boolean; time: number; data: Save }
const KEY = 'prior-squad-save:', FIRST = 'prior-squad-rpg-v1';      // the second one held the only save before there were several
export const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

const obj = (x: unknown) => (x && typeof x === 'object' ? x : {}) as Record<string, unknown>;
const num = (x: unknown, low: number, high: number, other = low) => typeof x === 'number' && Number.isFinite(x) ? Math.min(high, Math.max(low, x)) : other;
const color = (x: unknown, other: string) => typeof x === 'string' && /^#[0-9a-f]{6}$/i.test(x) ? x : other;
const text = (x: unknown, most: number) => typeof x === 'string' ? x.slice(0, most) : '';
function stack(x: unknown, slot?: Slot): Stack | null {
  const { id, n, r } = obj(x); if (typeof id !== 'string' || !Object.hasOwn(ITEMS, id) || (slot && ITEMS[id].slot !== slot)) return null;
  return { id, n: ITEMS[id].stack ? Math.round(num(n, 1, 9999)) : 1, r: Math.round(num(r, 0, 3)) as Rarity };
}
/** Build a save out of whatever was read, field by field: a file may come from anywhere. */
export function clean(x: unknown): Save | null {
  const s = obj(x), k = obj(s.look); if (!Array.isArray(s.bag) || !s.look || typeof s.name !== 'string') return null;
  const level = Math.round(num(s.level, 1, 99)), quests: Save['quests'] = {}, repos: Record<string, string> = {}, bag = s.bag.slice(0, BAG).map((b) => stack(b));
  for (const q of QUESTS) {
    const had = Object.hasOwn(obj(s.quests), q.id) ? obj(obj(s.quests)[q.id]) : null; if (!had) continue; const got = Array.isArray(had.got) ? had.got : [];
    quests[q.id] = { got: q.goals.map((g, i) => Math.round(num(got[i], 0, g.n))), ...(had.done === true ? { done: true } : {}) };
    const url = text(obj(s.repos)[q.id], 300); if (url) repos[q.id] = url;
  }
  const at = Array.isArray(s.at) && s.at.length === 2 && s.at.every((v) => typeof v === 'number' && Number.isFinite(v)) ? s.at as [number, number] : undefined;
  return {
    name: text(s.name, 14).trim() || 'Hero', job: typeof s.job === 'string' && Object.hasOwn(JOBS, s.job) ? s.job : jobOf(stack(s.weapon, 'weapon')?.id), look: { hair: HAIR.includes(k.hair as string) ? k.hair as string : HAIR[0], hairColor: color(k.hairColor, '#5b3a2c'), top: color(k.top, '#e79ab4'), legs: color(k.legs, '#4f6fa8'), eyes: color(k.eyes, EYES[0]) },
    level, xp: Math.round(num(s.xp, 0, xpFor(level) - 1)), hp: num(s.hp, 0, 1e6), mp: num(s.mp, 0, 1e6), gold: Math.round(num(s.gold, 0, 1e9)), bag: [...bag, ...Array<null>(BAG - bag.length).fill(null)],
    weapon: stack(s.weapon, 'weapon'), suit: stack(s.suit, 'suit'), quests, ...(Object.keys(repos).length ? { repos } : {}), ...(typeof s.repo === 'string' ? { repo: text(s.repo, 300) } : {}),
    zone: ZONES.find((z) => z.id === s.zone)?.id ?? ZONES[0].id, ...(at ? { at } : {}),
  };
}

/** Keep a save. False when the browser has no room or does not allow it. */
export function keep(s: Saved) { try { localStorage.setItem(KEY + s.id, JSON.stringify({ hero: s.hero, auto: s.auto, time: s.time, data: s.data })); return true; } catch { return false; } }
export function drop(id: string) { try { localStorage.removeItem(KEY + id); } catch { /* nothing was kept */ } }
/** All saves, the newest first. */
export function saves(): Saved[] {
  const all: Saved[] = [];
  try {
    const first = localStorage.getItem(FIRST);
    if (first) { let data: Save | null = null; try { data = clean(JSON.parse(first)); } catch { /* not a save */ } if (data && keep({ id: newId(), hero: newId(), auto: true, time: Date.now(), data })) localStorage.removeItem(FIRST); }
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i)!; if (!key.startsWith(KEY)) continue;
      try { const x = obj(JSON.parse(localStorage.getItem(key)!)), data = clean(x.data), id = key.slice(KEY.length); if (data) all.push({ id, hero: text(x.hero, 40) || id, auto: x.auto === true, time: num(x.time, 0, 8e15), data }); } catch { /* damaged: leave it where it is */ }
    }
  } catch { /* storage is off */ }
  return all.sort((a, b) => b.time - a.time);
}
/** Whether two saves hold the same progress, wherever the hero stands. */
export const same = (a: Save, b: Save) => { const k = (s: Save) => JSON.stringify([s.level, s.xp, s.gold, s.bag, s.weapon, s.suit, s.quests]); return k(a) === k(b); };

const MARK = 'prior-squad-online';
/** Hand a save to the player as a file. */
export function toFile(data: Save) {
  const a = document.createElement('a'), url = URL.createObjectURL(new Blob([JSON.stringify({ game: MARK, version: 1, data }, null, 1)], { type: 'application/json' }));
  a.href = url; a.download = `prior-squad-${data.name.replace(/[^\p{L}\p{M}\p{N}_-]+/gu, '_')}-level-${data.level}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 10000);
}
export async function fromFile(f: File): Promise<Save | null> {
  if (f.size > 500_000) return null;
  try { const x = obj(JSON.parse(await f.text())); return x.game === MARK ? clean(x.data) : null; } catch { return null; }
}
