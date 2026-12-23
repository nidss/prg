import { LANGS, type LangId } from './languages';
import { golang } from './quests/golang';
import { towns } from './quests/towns';

export interface Task {
  name: string;
  /** Stars, in halves. */
  difficulty: number;
  detail: string;
  must: string[];
  hints: [string, string];
  sprite?: Beast;
  flip?: boolean;
}

export interface Quest extends Task {
  /** Unique over all languages, and the key in the saved game. Golang keeps the plain numbers it started with. */
  id: string;
  lang: LangId;
  /** Number on its own map. Where it stands is in maps/<lang>.json. */
  no: number;
  sprite: Beast;
  /** Size in map pixels, and how high it flies. */
  w: number; h: number; fly: number;
}

/** Monster pictures with their size in map pixels and flying height. */
const BEASTS = {
  m1: [191, 94, 34], m2: [254, 133, 0], m3: [214, 162, 0], m4: [401, 189, 0], m5: [234, 157, 0],
  m6: [254, 141, 0], m8: [225, 170, 0], m9: [248, 185, 58], m10: [310, 95, 0],
} as const;
export type Beast = keyof typeof BEASTS;

/** Who guards an easy, a middling and a hard quest. Each map starts at another place in the line. */
const CAST: Beast[][] = [['m1', 'm6', 'm8', 'm2'], ['m3', 'm5', 'm10', 'm2'], ['m4', 'm9']];

const LIST = Object.fromEntries(LANGS.map(({ id: lang }, turn) => {
  const used = [turn, turn, turn], tasks = lang === 'golang' ? golang : towns[lang];
  return [lang, tasks.map((t, i): Quest => {
    const k = t.difficulty <= 2 ? 0 : t.difficulty < 4 ? 1 : 2;
    const sprite = t.sprite ?? CAST[k][used[k]++ % CAST[k].length], [w, h, fly] = BEASTS[sprite];
    return { flip: i % 3 === 1 && !t.sprite, ...t, id: lang === 'golang' ? String(i + 1) : `${lang}-${i + 1}`, lang, no: i + 1, sprite, w, h, fly };
  })];
})) as Record<LangId, Quest[]>;

export const questsOf = (lang: LangId) => LIST[lang];
export const maxStars = (lang: LangId) => LIST[lang].reduce((n, q) => n + q.difficulty, 0);
export const ALL = Object.values(LIST).flat();
export const quest = (id: string) => ALL.find((q) => q.id === id)!;
