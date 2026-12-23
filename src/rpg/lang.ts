// The language of the game. English is written in the code itself; Thai lives in th.ts and is only downloaded when chosen.

/** Question, right answer, three wrong ones, and why. */
export type Six = [ask: string, right: string, b: string, c: string, d: string, why: string];
interface Land { name: string; topic: string; subject: string; /** Meadow, watch, west, east, ruin. */ places: [string, string, string, string, string] }
/** In the same order as the town's entry in towns.ts. */
export interface TownWords extends Land {
  people: [name: string, job: string, hello: string][]; mobs: [string, string, string, string]; boss: [greets: string, falls: string];
  weapon: [string, string]; suit: [string, string]; keep: [string, string];
  tales: [name: string, request: string, thanks: string][]; quiz: [Six[], Six[]]; claims: Six[]; chat: string[];
}
export interface Words {
  /** Interface text by its English wording; {0}, {1} are filled in. */
  ui: Record<string, string>;
  items: Record<string, [name: string, text: string]>; skills: Record<string, [name: string, text: string]>;
  first: Land & { shop: string; people: Record<string, [string, string, string]>; mobs: Record<string, string>; boss: [string, string]; quests: Record<string, [name: string, text: string, done: string, goal: string]>; ask: Record<string, Six[]>; claims: Six[]; chat: string[] };
  towns: Record<string, TownWords>;
}

export type Lang = 'en' | 'th';
const KEY = 'prior-squad-lang', kept = localStorage.getItem(KEY);
/** What the player chose, or else the language of the browser. */
export let lang: Lang = kept === 'th' || kept === 'en' ? kept : navigator.language.toLowerCase().startsWith('th') ? 'th' : 'en';
export let words: Words | null = null;
if (lang === 'th') try { words = (await import('./th')).default; } catch { lang = 'en'; }
document.documentElement.lang = lang;

/** Interface text in the chosen language. */
export function tr(text: string, ...fill: (string | number)[]) {
  const s = words?.ui[text] ?? text;
  if (import.meta.env.DEV && words && !(text in words.ui)) console.warn('No Thai for: ' + text);
  return s.replace(/\{(\d)\}/g, (_, i) => String(fill[Number(i)]));
}
/** Keep the choice; the page has to load again to use it. */
export function choose(l: Lang) { localStorage.setItem(KEY, l); }
/** The other language, by its own name. */
export const other: { id: Lang; name: string } = lang === 'th' ? { id: 'en', name: 'English' } : { id: 'th', name: 'ไทย' };
