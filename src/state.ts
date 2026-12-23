import type { LangId } from './data/languages';
import { MAX_STARS, QUESTS } from './data/quests';

export type Status = 'new' | 'pending' | 'reject' | 'approve';

export interface Progress {
  status: Status;
  hints: number;
  answer: string;
  score: number;
  comment: string;
  rejects: number;
  /** When the pending answer gets its review. */
  dueAt: number;
}

interface Save { first: string; last: string; signedIn: boolean; coins: number; quests: Record<number, Progress> }

const KEY = 'prior-squad-v1';
const REVIEW_MS = 5000;

const fresh = (): Save => ({ first: 'Amanda', last: 'Mitchell', signedIn: false, coins: 12, quests: {} });

function load(): Save {
  try {
    return { ...fresh(), ...JSON.parse(localStorage.getItem(KEY) ?? '{}') };
  } catch {
    return fresh();
  }
}

export const save = load();
const listeners = new Set<() => void>();
export const onChange = (fn: () => void) => void listeners.add(fn);

export function commit() {
  try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { /* private mode: play without saving */ }
  listeners.forEach((fn) => fn());
}

export const progress = (id: number): Progress =>
  (save.quests[id] ??= { status: 'new', hints: 0, answer: '', score: 0, comment: '', rejects: 0, dueAt: 0 });

export const stars = () => QUESTS.reduce((n, q) => n + progress(q.id).score, 0);

export function totals(lang: LangId) {
  if (lang !== 'golang') return { approve: 0, reject: 0, score: 0, success: 0 };
  const list = QUESTS.map((q) => progress(q.id));
  const approve = list.filter((p) => p.status === 'approve').length;
  return {
    approve,
    reject: list.reduce((n, p) => n + p.rejects, 0),
    score: stars(),
    success: Math.round((approve / QUESTS.length) * 100),
  };
}

export function buyHint(id: number): boolean {
  const p = progress(id);
  if (save.coins < 1 || p.hints >= 2) return false;
  save.coins -= 1;
  p.hints += 1;
  commit();
  return true;
}

/** Returns an owner/repo path, just an owner, or null when the text is not a GitHub link. */
export function parseGithub(text: string) {
  const m = text.trim().match(/^(?:https?:\/\/)?(?:www\.)?github\.com\/([\w-]+)(?:\/([\w.-]+))?(?:\/\S*)?$/i);
  return m ? { owner: m[1], repo: m[2] as string | undefined } : null;
}

export function submit(id: number, answer: string) {
  Object.assign(progress(id), { status: 'pending', answer: answer.trim(), dueAt: Date.now() + REVIEW_MS });
  commit();
}

/**
 * Stand-in for the human supervisor in the design. It only checks that the link points
 * at a repository; it does not read the code.
 */
export function reviewDue(): { id: number; approved: boolean } | null {
  const q = QUESTS.find((x) => progress(x.id).status === 'pending' && progress(x.id).dueAt <= Date.now());
  if (!q) return null;
  const p = progress(q.id);
  const approved = !!parseGithub(p.answer)?.repo;
  if (approved) {
    p.status = 'approve';
    p.score = Math.max(0.5, q.difficulty - p.hints * 0.5);
    p.comment = p.hints ? 'Approved. Each hint you used took half a star.' : 'Approved. Full score, no hints used.';
    save.coins += Math.ceil(q.difficulty);
  } else {
    p.status = 'reject';
    p.rejects += 1;
    p.comment = 'This link opens a profile, not a repository. Please send github.com/owner/repo.';
  }
  commit();
  return { id: q.id, approved };
}

const RIVALS = ['Anya P.', 'Ben K.', 'Chai S.', 'Dao W.', 'Ekk T.', 'Fah N.', 'Gun R.', 'Ing M.', 'Jay L.', 'Kao B.', 'Lek C.', 'Mint J.'];
/** Sample opponents, spread evenly over the score range. */
export function ranking() {
  const list = RIVALS.map((name, i) => ({ name, score: Math.round((MAX_STARS * (12 - i)) / 13 * 2) / 2, me: false }));
  list.push({ name: `${save.first} ${save.last}`.trim(), score: stars(), me: true });
  return list.sort((a, b) => b.score - a.score || Number(b.me) - Number(a.me));
}
