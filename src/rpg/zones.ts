// How each of the ten towns and the wild land north of it looks. What happens there is in data.ts and towns.ts.

import { PLANS, type Plan } from './plans';

type RGB = [number, number, number];
const rgb = (h: string): RGB => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as RGB;

export interface Zone {
  id: string; name: string; level: [number, number]; topic: string; subject: string;
  /** File with this town's buildings and plants; Goldport grows the shared plants. */
  set: string; rigs: string[]; seed: number;
  /** Streets, houses and everything else inside the town. */
  town: Plan;
  /** Which way the roads bend, how far the boss's arena is off centre, how hilly it is and whether the hills are stepped. */
  bend: 1 | -1; ax: number; hills: number; steps?: number;
  river: { z: number; amp: number } | null; ponds: [x: number, z: number, r: number][]; coast?: number;
  water: { kind: 'water' | 'lava' | 'ice'; deep: string; shallow: string; foam: string };
  land: { base: RGB; vary: RGB; west: RGB; east: RGB; path: RGB; bank: RGB; bed: RGB; pave: RGB; ruin: RGB; ruinPave: RGB; edge: RGB };
  sky: { low: string; high: string; fog: string; near: number; far: number; sun: string; power: number; up: string; down: string; fill: number };
  south: string[]; west: string[]; east: string[]; small: string[]; blooms: number; grass: number; blades?: [string, string]; woods: number;
  extras: { name: string; n: number; size: number; at: 'land' | 'water' | 'town' }[];
  air?: { color: string; color2: string; fall: number; drift: number; size: number; n: number; glow?: boolean };
  places: { meadow: string; watch: string; west: string; east: string; ruin: string };
  stalls?: string;
}

const land = (base: string, west: string, east: string, path: string, bank: string, bed: string, pave: string, ruin: string, edge: string, vary = 0.16): Zone['land'] => {
  const b = rgb(base);
  return { base: b.map((v) => v * (1 - vary * 0.6)) as RGB, vary: b.map((v) => v * vary * 1.2) as RGB, west: rgb(west), east: rgb(east), path: rgb(path), bank: rgb(bank), bed: rgb(bed), pave: rgb(pave), ruin: rgb(ruin), ruinPave: rgb(ruin).map((v) => Math.min(1, v * 1.25 + 0.06)) as RGB, edge: rgb(edge) };
};
const FLOWERS = ['bush', 'berry', 'bush', 'stump', 'mushroom', 'mushroom'];

const LANDS: Omit<Zone, 'town'>[] = [
  { id: 'golang', name: 'Goldport', level: [1, 7], topic: 'AI basics', subject: 'How models read, learn, fail and use tools', set: 'golang', rigs: ['slime', 'raptor', 'server', 'tyrant'], seed: 77, bend: 1, ax: 0, hills: 6,
    river: { z: -27.2, amp: 1 }, ponds: [], water: { kind: 'water', deep: '#1a6b9e', shallow: '#40adcc', foam: '#edfaff' },
    land: { base: [0.34, 0.54, 0.24], vary: [0.13, 0.1, 0.04], west: [0.27, 0.5, 0.25], east: [0.68, 0.61, 0.24], path: [0.72, 0.56, 0.36], bank: [0.83, 0.74, 0.5], bed: [0.3, 0.42, 0.42], pave: [0.6, 0.6, 0.58], ruin: [0.46, 0.4, 0.47], ruinPave: [0.56, 0.5, 0.6], edge: [0.5, 0.52, 0.36] },
    sky: { low: '#b6dcda', high: '#4298be', fog: '#accfce', near: 48, far: 175, sun: '#fff0d6', power: 2.8, up: '#c4dcec', down: '#8c8f68', fill: 2.1 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'pine', 'pine', 'tree_b'], east: ['tree_d', 'tree_d', 'tree_a'], small: FLOWERS, blooms: 1, grass: 1, woods: 1, extras: [],
    places: { meadow: 'Token Meadow', watch: 'North Watch', west: 'Overfit Woods', east: 'Leaking Fields', ruin: 'Ruins of Certainty' } },
  { id: 'css', name: 'Prismont', level: [8, 11], topic: 'Images', subject: 'Making and reading pictures with AI', set: 'css', rigs: ['slime', 'popup', 'crab', 'glitch'], seed: 131, bend: -1, ax: -14, hills: 4.4,
    river: { z: -25, amp: 1.25 }, ponds: [[32, 20, 6]], water: { kind: 'water', deep: '#3f74a8', shallow: '#7aaec4', foam: '#d4e2ea' },
    land: land('#7da88f', '#a288a0', '#8b84ae', '#a8988a', '#b4aa94', '#5f8aa4', '#85809c', '#756e98', '#868fa6', 0.12),
    sky: { low: '#c6b4cc', high: '#6484b8', fog: '#b7aac2', near: 50, far: 180, sun: '#ffe8d8', power: 2.3, up: '#c4c2de', down: '#a094a4', fill: 2.6 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_a', 'tree_a', 'pine'], east: ['tree_d', 'tree_d', 'tree_b'], small: ['bush', 'berry', 'crystal', 'bush'], blooms: 1.3, grass: 0.8, blades: ['#4f8a70', '#a4c8a8'], woods: 0.85,
    extras: [{ name: 'pencils', n: 16, size: 1.6, at: 'land' }], air: { color: '#d987b4', color2: '#74c4c0', fall: 0.5, drift: 0.8, size: 0.1, n: 120 },
    places: { meadow: 'Swatch Meadow', watch: 'Easel Post', west: 'Blurry Woods', east: 'Six-Finger Fields', ruin: 'Studio of Shortcuts' } },
  { id: 'perl', name: 'Pearlwell', level: [11, 14], topic: 'Prompting', subject: 'Asking clearly and getting structured answers', set: 'perl', rigs: ['bug', 'chat', 'serpent', 'wisp'], seed: 212, bend: 1, ax: 16, hills: 7,
    river: null, ponds: [[-17, -25, 9], [15, -30, 7]], water: { kind: 'water', deep: '#1a90a8', shallow: '#58bcb8', foam: '#dcf0ec' },
    land: land('#c6aa76', '#b89564', '#c8b283', '#ab8a5c', '#a8ae6a', '#4c908c', '#9c8a70', '#8d7a68', '#b08c5c', 0.1),
    sky: { low: '#e6d0aa', high: '#4f98bc', fog: '#d6c19c', near: 46, far: 170, sun: '#ffe6bc', power: 2.6, up: '#c8dcec', down: '#ac8e64', fill: 2.1 },
    south: ['tree_a', 'tree_b', 'tree_d'], west: ['tree_d', 'pine', 'pine'], east: ['tree_a', 'tree_c', 'tree_b'], small: ['bush', 'berry', 'bush'], blooms: 0.12, grass: 0.16, blades: ['#94803a', '#d0c088'], woods: 0.45,
    extras: [{ name: 'tent', n: 7, size: 3.4, at: 'land' }], air: { color: '#ffe8b0', color2: '#fff8e0', fall: 0.1, drift: 2.6, size: 0.07, n: 150 },
    places: { meadow: 'Whisper Dunes', watch: 'Oasis Camp', west: 'Rambling Sands', east: 'Broken Brackets', ruin: 'Court of Vague Wishes' } },
  { id: 'php', name: 'Tuskmere', level: [14, 17], topic: 'Memory', subject: 'Search, documents and long-term memory', set: 'php', rigs: ['slime', 'popup', 'bot', 'mammoth'], seed: 318, bend: -1, ax: 10, hills: 3.4,
    river: { z: -24, amp: 1.5 }, ponds: [[-30, -40, 6], [28, -34, 7], [24, 5, 4], [-52, -6, 8], [55, -16, 8], [-19, -62, 0]], water: { kind: 'water', deep: '#2a6a60', shallow: '#78b890', foam: '#d8f0c8' },
    land: land('#6f8c52', '#527460', '#84904f', '#8c744f', '#7c7c50', '#34503f', '#7c6d58', '#5f6666', '#647256', 0.2),
    sky: { low: '#b4caae', high: '#648f94', fog: '#a4baa0', near: 34, far: 140, sun: '#fff0cc', power: 2.4, up: '#bcd6cc', down: '#6f7f58', fill: 2.4 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'tree_c', 'tree_d'], east: ['tree_b', 'tree_b', 'tree_a'], small: ['bush', 'bush', 'berry', 'mushroom'], blooms: 0.5, grass: 1.1, blades: ['#4a7038', '#c0d078'], woods: 1.1,
    extras: [{ name: 'lily', n: 30, size: 0, at: 'water' }], air: { color: '#e8ff90', color2: '#a8ffc0', fall: -0.12, drift: 0.4, size: 0.11, n: 90, glow: true },
    places: { meadow: 'Duplicate Marsh', watch: 'Heron Post', west: 'Stale Woods', east: 'Chunk Flats', ruin: 'Hall of the Forgetter' } },
  { id: 'java', name: 'Mochaven', level: [17, 20], topic: 'Cost and speed', subject: 'Tokens, caching, latency and budgets', set: 'java', rigs: ['slime', 'wisp', 'bot', 'server'], seed: 404, bend: 1, ax: -8, hills: 9.5,
    river: { z: -28, amp: 0.8 }, ponds: [[-30, -34, 5], [36, -28, 6], [22, -92, 6], [-46, -92, 7]], water: { kind: 'lava', deep: '#ff8a1c', shallow: '#e0380c', foam: '#ffe070' },
    land: land('#7f6750', '#524344', '#6c5147', '#9a7850', '#443535', '#b03810', '#74665f', '#443840', '#4c3e40', 0.2),
    sky: { low: '#cc9870', high: '#74566c', fog: '#b0846c', near: 40, far: 155, sun: '#ffd8a8', power: 2.6, up: '#d8bcb0', down: '#94705c', fill: 2.6 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_c', 'pine'], east: ['tree_c', 'tree_b', 'tree_d'], small: ['bush', 'berry', 'crystal', 'berry'], blooms: 0.15, grass: 0.5, blades: ['#6a7030', '#d0b858'], woods: 0.75,
    extras: [], air: { color: '#ffb040', color2: '#ff6020', fall: -0.9, drift: 0.7, size: 0.09, n: 150, glow: true },
    places: { meadow: 'Retry Plantation', watch: 'Kettle Camp', west: 'Burning Grove', east: 'Slow Roast Slopes', ruin: 'Crater of the Burn Rate' } },
  { id: 'swift', name: 'Swiftmill', level: [20, 23], topic: 'Voice', subject: 'Speech, live conversation and deepfakes', set: 'swift', rigs: ['virus', 'chat', 'mammoth', 'drone'], seed: 523, bend: 1, ax: 18, hills: 8,
    river: { z: -30, amp: 1.1 }, ponds: [[-26, 8, 5]], water: { kind: 'water', deep: '#2478b8', shallow: '#70c8e8', foam: '#ffffff' },
    land: land('#b89c4f', '#ab7440', '#aca655', '#9a754c', '#c4b484', '#54707c', '#988c7c', '#847868', '#987c4c', 0.16),
    sky: { low: '#e6cda8', high: '#4a8cbe', fog: '#d4c1a6', near: 52, far: 185, sun: '#ffe2b0', power: 2.7, up: '#c4d8ec', down: '#a07c4c', fill: 2.1 },
    south: ['tree_a', 'tree_b', 'tree_d'], west: ['tree_c', 'tree_a', 'tree_c'], east: ['tree_b', 'tree_d', 'pine'], small: ['bush', 'berry', 'bush', 'stump'], blooms: 0.6, grass: 1.2, blades: ['#94722c', '#dcc478'], woods: 0.8,
    extras: [{ name: 'hay', n: 18, size: 2, at: 'land' }, { name: 'turret', n: 9, size: 2, at: 'land' }], air: { color: '#ff9a40', color2: '#ffd060', fall: 0.6, drift: 2.4, size: 0.14, n: 130 },
    places: { meadow: 'Noisy Fields', watch: 'Weathervane', west: 'Echo Woods', east: 'Long Pause Hills', ruin: 'Tower of Borrowed Voices' } },
  { id: 'kotlin', name: 'Violet Quay', level: [23, 26], topic: 'Small models', subject: 'Running AI on phones and laptops', set: 'kotlin', rigs: ['slime', 'drone', 'server', 'popup'], seed: 618, bend: -1, ax: -16, hills: 5.5,
    river: { z: -26, amp: 1 }, ponds: [], coast: 60, water: { kind: 'water', deep: '#2f3c8c', shallow: '#6474b8', foam: '#d0c8e4' },
    land: land('#6b739f', '#5b5688', '#767098', '#8c7e92', '#a499ab', '#465590', '#5c5a86', '#54507c', '#666188', 0.14),
    sky: { low: '#bd98b8', high: '#464688', fog: '#988ab0', near: 44, far: 165, sun: '#ffd4cc', power: 2.1, up: '#aeacd8', down: '#7c74a0', fill: 2.8 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'tree_d', 'pine'], east: ['tree_b', 'tree_a', 'tree_d'], small: ['bush', 'berry', 'bush', 'mushroom'], blooms: 0.8, grass: 0.95, blades: ['#4c4c8c', '#9c94c8'], woods: 0.9,
    extras: [{ name: 'boat', n: 9, size: 0, at: 'water' }], air: { color: '#fff0ff', color2: '#c0b0ff', fall: -0.15, drift: 0.7, size: 0.08, n: 110, glow: true },
    places: { meadow: 'Cache Shore', watch: 'Lantern Post', west: 'Drained Pines', east: 'Heavy Harbour', ruin: 'Wreck of Captain Bloat' } },
  { id: 'python', name: 'Coilwood', level: [26, 29], topic: 'Machine learning', subject: 'Data, training and what a model really learned', set: 'python', rigs: ['shroom', 'raptor', 'glitch', 'serpent'], seed: 733, bend: -1, ax: 12, hills: 8,
    river: { z: -25, amp: 1.4 }, ponds: [[-34, 12, 5], [34, -36, 6]], water: { kind: 'water', deep: '#0e7078', shallow: '#40c0b0', foam: '#e0fff0' },
    land: land('#437a38', '#2c603b', '#5f7d34', '#8c7750', '#8a8c5a', '#244c45', '#4a6257', '#505e4f', '#486444', 0.24),
    sky: { low: '#a4cca4', high: '#3c8482', fog: '#8fb494', near: 34, far: 140, sun: '#fff2c4', power: 2.6, up: '#b8dcc8', down: '#4f6432', fill: 2.0 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_d', 'pine', 'tree_a'], east: ['tree_b', 'pine', 'tree_c'], small: ['bush', 'bush', 'berry', 'mushroom'], blooms: 0.8, grass: 1.3, blades: ['#1f5c30', '#86bc58'], woods: 1.35,
    extras: [], air: { color: '#fff890', color2: '#a0ffb0', fall: -0.1, drift: 0.4, size: 0.1, n: 100, glow: true },
    places: { meadow: 'Mislabelled Glade', watch: 'Canopy Camp', west: 'Underfit Jungle', east: 'Black Box Steps', ruin: 'Pit of the Local Minimum' } },
  { id: 'ruby', name: 'Rubyridge', level: [29, 32], topic: 'Coding with AI', subject: 'Assistants, review, tests and technical debt', set: 'ruby', rigs: ['bug', 'drone', 'bot', 'tyrant'], seed: 847, bend: 1, ax: -18, hills: 13, steps: 2.6,
    river: { z: -27, amp: 0.9 }, ponds: [[40, -30, 5]], water: { kind: 'water', deep: '#a83048', shallow: '#c86878', foam: '#ecd0d0' },
    land: land('#a4705c', '#8c4e44', '#ac8066', '#b98c6e', '#c09a80', '#6c3040', '#80626a', '#5c3c48', '#8c5044', 0.14),
    sky: { low: '#e2b496', high: '#a85f72', fog: '#c99c8a', near: 48, far: 175, sun: '#ffdab0', power: 2.5, up: '#dcc0c0', down: '#925a48', fill: 2.4 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['tree_d', 'pine', 'tree_a'], east: ['tree_b', 'pine', 'tree_c'], small: ['bush', 'berry', 'crystal', 'bush', 'crystal'], blooms: 0.1, grass: 0.35, blades: ['#8c4438', '#d8a478'], woods: 0.6,
    extras: [{ name: 'cart', n: 12, size: 1.5, at: 'land' }], air: { color: '#ff90a8', color2: '#ffe0d0', fall: 0.12, drift: 0.6, size: 0.08, n: 110, glow: true },
    places: { meadow: 'Copy-Paste Canyon', watch: 'Pickaxe Post', west: 'Autocomplete Gulch', east: 'Flaky Mines', ruin: 'Vault of Old Debts' } },
  { id: 'vb', name: 'Winterbasic', level: [32, 35], topic: 'Then and next', subject: 'AI winters, rules, limits and responsibility', set: 'vb', rigs: ['chat', 'mammoth', 'bot', 'dragon'], seed: 951, bend: -1, ax: 0, hills: 8.5,
    river: { z: -27, amp: 1.2 }, ponds: [[-28, 6, 6], [30, -36, 7], [-40, -88, 6]], water: { kind: 'ice', deep: '#6298bc', shallow: '#94bcd2', foam: '#d0e2ec' },
    land: land('#b2c0cf', '#9cb0c3', '#adbccd', '#929cab', '#9cb6c8', '#6890aa', '#66778c', '#70809a', '#92a6b9', 0.08),
    sky: { low: '#b2c4da', high: '#4c70a4', fog: '#a4b8ce', near: 34, far: 145, sun: '#ffeedc', power: 1.9, up: '#b4c8e2', down: '#8090a4', fill: 2.1 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['tree_a', 'pine', 'pine'], east: ['tree_d', 'tree_c', 'tree_a'], small: ['bush', 'berry', 'crystal', 'bush'], blooms: 0, grass: 0.12, blades: ['#8094a4', '#c0ccd4'], woods: 0.95,
    extras: [{ name: 'snowman', n: 9, size: 1.3, at: 'land' }], air: { color: '#dce6f0', color2: '#c4d4e4', fall: 2.1, drift: 0.9, size: 0.11, n: 420 },
    places: { meadow: 'Snowed-in Promises', watch: 'Ember Hut', west: 'Forest of Experts', east: 'Brittle Glacier', ruin: 'Throne of the Long Winter' } },
];
export const ZONES: Zone[] = LANDS.map((z) => ({ ...z, town: PLANS[z.id] }));
export const zoneOf = (id: string) => ZONES.find((z) => z.id === id) ?? ZONES[0];
