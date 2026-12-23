// How each of the ten towns and the wild land north of it looks. What happens there is in data.ts and towns.ts.

type RGB = [number, number, number];
const rgb = (h: string): RGB => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as RGB;

export interface Zone {
  id: string; name: string; level: [number, number]; topic: string; subject: string;
  /** File with this town's buildings and plants; Goldport uses the shared set. */
  set: string; rigs: string[]; seed: number;
  /** How the houses stand: around a square, in rings, or along streets. */
  plan: 'square' | 'ring' | 'street';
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

export const ZONES: Zone[] = [
  { id: 'golang', name: 'Goldport', level: [1, 7], topic: 'AI basics', subject: 'How models read, learn, fail and use tools', set: '', rigs: ['slime', 'raptor', 'stego', 'tyrant'], seed: 77, plan: 'square', bend: 1, ax: 0, hills: 6,
    river: { z: -27.2, amp: 1 }, ponds: [], water: { kind: 'water', deep: '#1a6b9e', shallow: '#40adcc', foam: '#edfaff' },
    land: { base: [0.36, 0.6, 0.22], vary: [0.16, 0.12, 0.04], west: [0.27, 0.5, 0.25], east: [0.68, 0.61, 0.24], path: [0.72, 0.56, 0.36], bank: [0.83, 0.74, 0.5], bed: [0.3, 0.42, 0.42], pave: [0.8, 0.74, 0.64], ruin: [0.46, 0.4, 0.47], ruinPave: [0.56, 0.5, 0.6], edge: [0.5, 0.52, 0.36] },
    sky: { low: '#ccf0ed', high: '#45b0d4', fog: '#c4e8e6', near: 48, far: 175, sun: '#fff0d2', power: 3.1, up: '#d5ecff', down: '#a9a878', fill: 2.5 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'pine', 'pine', 'tree_b'], east: ['tree_d', 'tree_d', 'tree_a'], small: FLOWERS, blooms: 1, grass: 1, woods: 1, extras: [],
    places: { meadow: 'Token Meadow', watch: 'North Watch', west: 'Overfit Woods', east: 'Leaking Fields', ruin: 'Ruins of Certainty' } },
  { id: 'css', name: 'Prismont', level: [8, 11], topic: 'Images', subject: 'Making and reading pictures with AI', set: 'css', rigs: ['slime', 'wisp', 'crab', 'shroom'], seed: 131, plan: 'ring', bend: -1, ax: -14, hills: 4.4,
    river: { z: -25, amp: 1.25 }, ponds: [[32, 20, 6]], water: { kind: 'water', deep: '#6aa8f0', shallow: '#b0e8ff', foam: '#ffffff' },
    land: land('#a8e8c0', '#f4c0dc', '#cdbcf8', '#ffe8c0', '#fff0c8', '#90c8e0', '#f8e8f8', '#b8a8e0', '#c8d8f0', 0.12),
    sky: { low: '#ffe4f0', high: '#90c8ff', fog: '#fbe4f0', near: 50, far: 180, sun: '#fff0e8', power: 2.7, up: '#f0e8ff', down: '#d8c0c8', fill: 2.5 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_a', 'tree_a', 'pine'], east: ['tree_d', 'tree_d', 'tree_b'], small: ['bush', 'berry', 'crystal', 'bush'], blooms: 1.3, grass: 0.8, blades: ['#7fd0a8', '#e0ffe0'], woods: 0.85,
    extras: [{ name: 'pencils', n: 16, size: 1.6, at: 'land' }], air: { color: '#ffc8e0', color2: '#d0c8ff', fall: 0.7, drift: 0.8, size: 0.13, n: 170 },
    places: { meadow: 'Swatch Meadow', watch: 'Easel Post', west: 'Blurry Woods', east: 'Six-Finger Fields', ruin: 'Studio of Shortcuts' } },
  { id: 'perl', name: 'Pearlwell', level: [11, 14], topic: 'Prompting', subject: 'Asking clearly and getting structured answers', set: 'perl', rigs: ['crab', 'raptor', 'serpent', 'wisp'], seed: 212, plan: 'square', bend: 1, ax: 16, hills: 7,
    river: null, ponds: [[-17, -25, 9], [15, -30, 7], [-31, 24, 4]], water: { kind: 'water', deep: '#1a90a8', shallow: '#70e0d8', foam: '#f0fffc' },
    land: land('#eccf92', '#e2b878', '#f0d8a0', '#d8b078', '#c8d078', '#58a8a0', '#f0dcb0', '#a89078', '#d0a468', 0.1),
    sky: { low: '#ffeec8', high: '#58b8e0', fog: '#fae6c0', near: 46, far: 170, sun: '#ffe8b8', power: 3.3, up: '#e0f0ff', down: '#d8b078', fill: 2.3 },
    south: ['tree_a', 'tree_b', 'tree_d'], west: ['tree_d', 'pine', 'pine'], east: ['tree_a', 'tree_c', 'tree_b'], small: ['bush', 'berry', 'bush'], blooms: 0.12, grass: 0.16, blades: ['#b0983c', '#f0e0a0'], woods: 0.45,
    extras: [{ name: 'tent', n: 7, size: 3.4, at: 'land' }], air: { color: '#ffe8b0', color2: '#fff8e0', fall: 0.1, drift: 2.6, size: 0.07, n: 150 },
    places: { meadow: 'Whisper Dunes', watch: 'Oasis Camp', west: 'Rambling Sands', east: 'Broken Brackets', ruin: 'Court of Vague Wishes' } },
  { id: 'php', name: 'Tuskmere', level: [14, 17], topic: 'Memory', subject: 'Search, documents and long-term memory', set: 'php', rigs: ['slime', 'shroom', 'stego', 'mammoth'], seed: 318, plan: 'street', bend: -1, ax: 10, hills: 3.4,
    river: { z: -24, amp: 1.5 }, ponds: [[-30, -40, 6], [28, -34, 7], [24, 5, 4], [-52, -6, 8], [55, -16, 8], [-19, -62, 0]], water: { kind: 'water', deep: '#2a6a60', shallow: '#78b890', foam: '#d8f0c8' },
    land: land('#7a9a58', '#5a8068', '#94a058', '#a08458', '#8a8a58', '#3a5a4a', '#b8a888', '#6a7070', '#708060', 0.2),
    sky: { low: '#d8ecd0', high: '#80b8b8', fog: '#cce0c8', near: 34, far: 140, sun: '#fff0c8', power: 2.6, up: '#d8f0e8', down: '#889868', fill: 2.5 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'tree_c', 'tree_d'], east: ['tree_b', 'tree_b', 'tree_a'], small: ['bush', 'bush', 'berry', 'mushroom'], blooms: 0.5, grass: 1.1, blades: ['#4a7038', '#c0d078'], woods: 1.1,
    extras: [{ name: 'lily', n: 30, size: 0, at: 'water' }], air: { color: '#e8ff90', color2: '#a8ffc0', fall: -0.12, drift: 0.4, size: 0.11, n: 90, glow: true },
    places: { meadow: 'Duplicate Marsh', watch: 'Heron Post', west: 'Stale Woods', east: 'Chunk Flats', ruin: 'Hall of the Forgetter' } },
  { id: 'java', name: 'Mochaven', level: [17, 20], topic: 'Cost and speed', subject: 'Tokens, caching, latency and budgets', set: 'java', rigs: ['slime', 'wisp', 'stego', 'golem'], seed: 404, plan: 'ring', bend: 1, ax: -8, hills: 9.5,
    river: { z: -28, amp: 0.8 }, ponds: [[-30, -34, 5], [36, -28, 6], [22, -92, 6], [-46, -92, 7]], water: { kind: 'lava', deep: '#ff8a1c', shallow: '#e0380c', foam: '#ffe070' },
    land: land('#9a7048', '#5c4a4a', '#7a5040', '#c09868', '#4a3838', '#c83c10', '#b89878', '#4a3c44', '#564648', 0.2),
    sky: { low: '#ffc890', high: '#b87888', fog: '#e8b088', near: 40, far: 155, sun: '#ffd8a0', power: 3.0, up: '#ffe0d0', down: '#a86848', fill: 2.4 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_c', 'pine'], east: ['tree_c', 'tree_b', 'tree_d'], small: ['bush', 'berry', 'crystal', 'berry'], blooms: 0.15, grass: 0.5, blades: ['#6a7030', '#d0b858'], woods: 0.75,
    extras: [], air: { color: '#ffb040', color2: '#ff6020', fall: -0.9, drift: 0.7, size: 0.09, n: 150, glow: true },
    places: { meadow: 'Retry Plantation', watch: 'Kettle Camp', west: 'Burning Grove', east: 'Slow Roast Slopes', ruin: 'Crater of the Burn Rate' } },
  { id: 'swift', name: 'Swiftmill', level: [20, 23], topic: 'Voice', subject: 'Speech, live conversation and deepfakes', set: 'swift', rigs: ['raptor', 'wisp', 'mammoth', 'drone'], seed: 523, plan: 'street', bend: 1, ax: 18, hills: 8,
    river: { z: -30, amp: 1.1 }, ponds: [[-26, 8, 5]], water: { kind: 'water', deep: '#2478b8', shallow: '#70c8e8', foam: '#ffffff' },
    land: land('#d8b858', '#c88848', '#c8c060', '#b88858', '#e8d8a0', '#607888', '#d8c8b0', '#988878', '#b09058', 0.16),
    sky: { low: '#ffeccc', high: '#5aa8e8', fog: '#f4e4cc', near: 52, far: 185, sun: '#ffe0a8', power: 3.2, up: '#dcecff', down: '#c89858', fill: 2.3 },
    south: ['tree_a', 'tree_b', 'tree_d'], west: ['tree_c', 'tree_a', 'tree_c'], east: ['tree_b', 'tree_d', 'pine'], small: ['bush', 'berry', 'bush', 'stump'], blooms: 0.6, grass: 1.2, blades: ['#b08830', '#ffe890'], woods: 0.8,
    extras: [{ name: 'hay', n: 18, size: 2, at: 'land' }, { name: 'house_b', n: 4, size: 4.4, at: 'land' }], air: { color: '#ff9a40', color2: '#ffd060', fall: 0.6, drift: 2.4, size: 0.14, n: 130 },
    places: { meadow: 'Noisy Fields', watch: 'Weathervane', west: 'Echo Woods', east: 'Long Pause Hills', ruin: 'Tower of Borrowed Voices' } },
  { id: 'kotlin', name: 'Violet Quay', level: [23, 26], topic: 'Small models', subject: 'Running AI on phones and laptops', set: 'kotlin', rigs: ['slime', 'drone', 'golem', 'crab'], seed: 618, plan: 'square', bend: -1, ax: -16, hills: 5.5,
    river: { z: -26, amp: 1 }, ponds: [], coast: 60, water: { kind: 'water', deep: '#3a4ab8', shallow: '#8898f0', foam: '#fff0ff' },
    land: land('#98a0d8', '#8078b8', '#a8a0d0', '#c8b8c8', '#e8d8e0', '#5868a8', '#d8d0e4', '#686090', '#8880b0', 0.14),
    sky: { low: '#ffd0e0', high: '#8078d8', fog: '#e0c8ec', near: 44, far: 165, sun: '#ffd8d0', power: 2.8, up: '#e4dcff', down: '#8878b0', fill: 2.6 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['pine', 'tree_d', 'pine'], east: ['tree_b', 'tree_a', 'tree_d'], small: ['bush', 'berry', 'bush', 'mushroom'], blooms: 0.8, grass: 0.95, blades: ['#6868b8', '#d0c8ff'], woods: 0.9,
    extras: [{ name: 'boat', n: 9, size: 0, at: 'water' }], air: { color: '#fff0ff', color2: '#c0b0ff', fall: -0.15, drift: 0.7, size: 0.08, n: 110, glow: true },
    places: { meadow: 'Cache Shore', watch: 'Lantern Post', west: 'Drained Pines', east: 'Heavy Harbour', ruin: 'Wreck of Captain Bloat' } },
  { id: 'python', name: 'Coilwood', level: [26, 29], topic: 'Machine learning', subject: 'Data, training and what a model really learned', set: 'python', rigs: ['shroom', 'raptor', 'golem', 'serpent'], seed: 733, plan: 'ring', bend: -1, ax: 12, hills: 8,
    river: { z: -25, amp: 1.4 }, ponds: [[-34, 12, 5], [34, -36, 6]], water: { kind: 'water', deep: '#0e7078', shallow: '#40c0b0', foam: '#e0fff0' },
    land: land('#4a8a3c', '#2f6a40', '#6a8a38', '#a08858', '#a0a068', '#285850', '#b0ac90', '#5a6858', '#507048', 0.24),
    sky: { low: '#d0f0c8', high: '#50b0a8', fog: '#b8dcb8', near: 34, far: 140, sun: '#fff4c0', power: 3.0, up: '#d8ffe8', down: '#607838', fill: 2.4 },
    south: ['tree_a', 'tree_b', 'tree_c', 'tree_d'], west: ['tree_d', 'pine', 'tree_a'], east: ['tree_b', 'pine', 'tree_c'], small: ['bush', 'bush', 'berry', 'mushroom'], blooms: 0.8, grass: 1.3, blades: ['#1f6a34', '#a0e060'], woods: 1.35,
    extras: [], air: { color: '#fff890', color2: '#a0ffb0', fall: -0.1, drift: 0.4, size: 0.1, n: 100, glow: true },
    places: { meadow: 'Mislabelled Glade', watch: 'Canopy Camp', west: 'Underfit Jungle', east: 'Black Box Steps', ruin: 'Pit of the Local Minimum' } },
  { id: 'ruby', name: 'Rubyridge', level: [29, 32], topic: 'Coding with AI', subject: 'Assistants, review, tests and technical debt', set: 'ruby', rigs: ['crab', 'drone', 'golem', 'tyrant'], seed: 847, plan: 'street', bend: 1, ax: -18, hills: 13, steps: 2.6,
    river: { z: -27, amp: 0.9 }, ponds: [[40, -30, 5]], water: { kind: 'water', deep: '#a83048', shallow: '#f08898', foam: '#ffe8e8' },
    land: land('#cc7a58', '#a85a4c', '#d89468', '#e0a880', '#e8b898', '#803848', '#d8a898', '#6c4450', '#a85c4c', 0.14),
    sky: { low: '#ffd8b8', high: '#e88888', fog: '#f8c8b0', near: 48, far: 175, sun: '#ffd8a8', power: 3.0, up: '#ffe4e0', down: '#b87058', fill: 2.4 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['tree_d', 'pine', 'tree_a'], east: ['tree_b', 'pine', 'tree_c'], small: ['bush', 'berry', 'crystal', 'bush', 'crystal'], blooms: 0.1, grass: 0.35, blades: ['#a85040', '#ffc890'], woods: 0.6,
    extras: [{ name: 'cart', n: 12, size: 1.5, at: 'land' }], air: { color: '#ff90a8', color2: '#ffe0d0', fall: 0.12, drift: 0.6, size: 0.08, n: 110, glow: true },
    places: { meadow: 'Copy-Paste Canyon', watch: 'Pickaxe Post', west: 'Autocomplete Gulch', east: 'Flaky Mines', ruin: 'Vault of Old Debts' } },
  { id: 'vb', name: 'Winterbasic', level: [32, 35], topic: 'Then and next', subject: 'AI winters, rules, limits and responsibility', set: 'vb', rigs: ['wisp', 'mammoth', 'golem', 'dragon'], seed: 951, plan: 'square', bend: -1, ax: 0, hills: 8.5,
    river: { z: -27, amp: 1.2 }, ponds: [[-28, 6, 6], [30, -36, 7], [-40, -88, 6]], water: { kind: 'ice', deep: '#88c8ec', shallow: '#c8ecff', foam: '#ffffff' },
    land: land('#e4eef6', '#c8dcec', '#dce8f4', '#b8c0cc', '#c8e0f0', '#90b8d0', '#c4d0dc', '#8898b4', '#b8ccdc', 0.06),
    sky: { low: '#eef6fc', high: '#88b8e0', fog: '#dcebf6', near: 34, far: 145, sun: '#fff4e4', power: 2.3, up: '#e4f0ff', down: '#a8bcd0', fill: 2.1 },
    south: ['tree_a', 'tree_b', 'tree_c'], west: ['tree_a', 'pine', 'pine'], east: ['tree_d', 'tree_c', 'tree_a'], small: ['bush', 'berry', 'crystal', 'bush'], blooms: 0, grass: 0.12, blades: ['#a8bccc', '#f4faff'], woods: 0.95,
    extras: [{ name: 'snowman', n: 9, size: 1.3, at: 'land' }], air: { color: '#ffffff', color2: '#e8f4ff', fall: 2.1, drift: 0.9, size: 0.11, n: 420 },
    places: { meadow: 'Snowed-in Promises', watch: 'Ember Hut', west: 'Forest of Experts', east: 'Brittle Glacier', ruin: 'Throne of the Long Winter' } },
];
export const zoneOf = (id: string) => ZONES.find((z) => z.id === id) ?? ZONES[0];
