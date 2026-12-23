// The ten town plans. A town lies between x -36 and 36 and z 18 and 82; the road from the wild comes in at (0, 18).
// Turns are in degrees and say where a front looks: 0 south, 90 east, 180 north, -90 west.

export type Shape =
  | { at: 'disc'; x: number; z: number; r: number }
  | { at: 'ring'; x: number; z: number; r: number; half: number }
  | { at: 'line'; half: number; pts: [number, number][] }
  | { at: 'box'; x0: number; z0: number; x1: number; z1: number };
type Spot = [x: number, z: number, turn: number];
export type Home = [kind: 'house_a' | 'house_b' | 'house_c', x: number, z: number, turn: number];

export interface Plan {
  /** Where you begin, wake up and come home to. */
  start: [number, number];
  /** The centrepiece, and how deep it stands. */
  hub: [number, number, number?];
  hall: Spot; portal: Spot;
  homes: Home[]; stalls: Spot[];
  /** Guard, teacher, shop, builder. */
  people: Spot[];
  streets: Shape[]; paving: 'slabs' | 'pixels' | 'hex' | 'planks' | 'circuit'; accent: string;
  /** Lakes and canals inside the town, and the decks over them. */
  water: Shape[]; decks: Spot[];
  walls: [number, number][][]; turrets: [number, number][];
  props: [name: 'screen' | 'rack' | 'pad' | 'crystal', x: number, z: number, turn: number][];
  /** How many trees to look for room for. */
  trees: number;
}

const disc = (x: number, z: number, r: number): Shape => ({ at: 'disc', x, z, r });
const ring = (x: number, z: number, r: number, half: number): Shape => ({ at: 'ring', x, z, r, half });
const line = (half: number, ...pts: [number, number][]): Shape => ({ at: 'line', half, pts });
const box = (x0: number, z0: number, x1: number, z1: number): Shape => ({ at: 'box', x0, z0, x1, z1 });
const RAD = Math.PI / 180, KINDS = ['house_a', 'house_b', 'house_c'] as const;
/** A point some way from the middle (0, 50) at an angle: 0 is east, 90 south. */
const polar = (deg: number, r: number, x = 0, z = 50): [number, number] => [x + Math.cos(deg * RAD) * r, z + Math.sin(deg * RAD) * r];
const toward = (x: number, z: number, tx = 0, tz = 50) => Math.atan2(tx - x, tz - z) / RAD;
/** Houses on a circle, looking in. */
const round = (degs: number[], r: number, k = 0): Home[] => degs.map((d, i) => { const [x, z] = polar(d, r); return [KINDS[(i * 2 + k) % 3], x, z, toward(x, z)]; });
/** Houses along a line, all looking the same way. */
const row = (xs: number[], z: number, turn: number, k = 0): Home[] => xs.map((x, i) => [KINDS[(i + k) % 3], x, z, turn]);

/** Coilwood's one long street, winding in from the gate to the middle. */
const COIL = (deg: number) => 31 - ((deg + 90) / 90) * 3.55;
const coil = (deg: number, off = 0): [number, number] => polar(deg, COIL(deg) + off);

const ARMS = [-150, -30, 30, 90, 150];                 // Winterbasic's six arms; the sixth is the way in
const barb = (a: number, t: number): [number, number] => { const [x, z] = polar(a, 15), [u, v] = polar(a + t, 6.5, x, z); return [u, v]; };

const X4 = [40.4, 139.6, 220.4, 319.6];                // Rubyridge's crossing
const beside = (a: number, along: number, side: number, k: number): Home => { const [x, z] = polar(a, along), [u, v] = polar(a + 90 * side, 6.1, x, z); return [KINDS[k % 3], u, v, toward(u, v, x, z)]; };

export const PLANS: Record<string, Plan> = {
  // a campus on a grid around a round plaza
  golang: {
    start: [0, 36.5], hub: [0, 46], hall: [0, 73, 180], portal: [-28, 46, 90],
    homes: [...row([-13, 13], 25, 0), ...row([-28.5, 28.5], 25, 0, 1), ...row([-13, 13], 35.4, 180, 1), ['house_a', -29, 35.5, 90], ['house_c', 29, 35.5, -90], ...row([-14, 14], 58.6, 0, 2), ['house_b', -29, 57, 90], ['house_a', 29, 57, -90], ...row([-14, 14], 70, 180), ...row([-28.5, 28.5], 70, 180, 1)],
    stalls: [[-9, 38.6, 45], [9, 38.6, -45], [17, 41.4, 0], [-17, 50.8, 180]],
    people: [[4.9, 22.5, -125], [3.6, 63.5, 160], [11.8, 42.6, -60], [-7.4, 43, 40]],
    streets: [disc(0, 46, 11), line(3.6, [0, 17], [0, 68]), line(2.6, [-32, 46], [32, 46]), line(1.8, [-32, 30.2], [32, 30.2]), line(1.8, [-32, 64], [32, 64]), line(1.6, [-22, 30], [-22, 64]), line(1.6, [22, 30], [22, 64])],
    paving: 'slabs', accent: '#58cfe8', water: [], decks: [],
    walls: [[[4, 18], [36, 18], [36, 82], [-36, 82], [-36, 18], [-4, 18]]], turrets: [[36, 18], [36, 82], [-36, 82], [-36, 18], [36, 50], [-36, 50]],
    props: [['screen', -8, 54.5, 145], ['pad', 30.5, 46, 0], ['screen', 6.4, 20.6, 0]], trees: 26,
  },
  // an open-air cinema: a crescent of studios in front of one huge screen
  css: {
    start: [2, 39], hub: [3, 50], hall: [-23.4, 50, 90], portal: [-11.6, 31.2, 32],
    homes: [...round([-64, -33, -17, 17, 33, 66, 86, 107], 19.3), ...round([-39, -13, 13, 39, 62, 84, 106], 28.2, 1)],
    stalls: [[-9.6, 40, 40], [-10.4, 60.4, 140], [12.6, 45, -70]],
    people: [[4.9, 23, -125], [-15.6, 45.6, 70], [11.6, 55.4, -110], [-3.4, 41, 20]],
    streets: [disc(0, 50, 13.5), ring(0, 50, 23.9, 1.5), line(3.4, [0, 17], [0, 40]), line(1.5, [0, 50], polar(-49, 24)), line(1.5, [0, 50], polar(0, 24)), line(1.5, [0, 50], polar(49, 24)), box(-19.6, 44, -8, 56)],
    paving: 'pixels', accent: '#d987b4', water: [], decks: [],
    walls: [[polar(-82, 32.4), ...[-64, -45, -25, -5, 15, 35, 55, 75, 95, 115, 135, 155, 175, 195, 215, 235, 252].map((d) => polar(d, 32.4)), polar(262, 32.4)]], turrets: [-45, 15, 75, 135, 195, 235].map((d) => polar(d, 32.4)),
    props: [['screen', -17, 66, 130], ['pad', -15, 73, 0], ['screen', 9.5, 38.5, -40]], trees: 22,
  },
  // an oasis: everything stands around a lake
  perl: {
    start: [0, 30], hub: [0, 50, -0.25], hall: [0, 75.4, 180], portal: [-25.5, 50, 90],
    homes: [...round([-60, -38, -15, 8, 31, 54, 126, 149, 211, 234], 23.4), ['house_a', 31, 27, -40], ['house_b', -31, 74, 130], ['house_c', 31, 74, -130], ['house_a', -31, 27, 40]],
    stalls: [[7.2, 27.4, -40], [-7.2, 27.4, 40], [19.4, 40.4, -60]],
    people: [[4.4, 22.4, -125], [4.4, 66.8, 160], [19.6, 57.4, -110], [-0.9, 42.4, 170]],
    streets: [ring(0, 50, 15.4, 2.9), line(3.2, [0, 17], [0, 36]), box(-21, 47.6, -14, 52.4), box(-4, 66, 4, 72), line(1.3, polar(-49, 17), [27.6, 26]), line(1.3, polar(42, 17), [27, 71]), line(1.3, polar(138, 17), [-27, 71]), line(1.3, polar(222, 17), [-27, 29])],
    paving: 'hex', accent: '#6fdccb', water: [disc(0, 50, 10)], decks: [[0, 42.4, 90]],
    walls: [], turrets: [[-33, 22], [33, 22], [-34, 50], [34, 50], [-22, 80], [22, 80]],
    props: [['screen', -10, 70.4, 160], ['pad', 26, 50.4, 0], ['screen', -20.4, 28.6, 30]], trees: 40,
  },
  // an archive on boardwalks over the marsh, with aisles of machines
  php: {
    start: [0, 41], hub: [0, 50], hall: [28.6, 50, -90], portal: [-29, 50, 90],
    homes: [...row([-27, -18, -9, 9, 18, 27], 25.4, 0), ...row([-27, -18, -9, 9, 18, 27], 74.6, 180, 1)],
    stalls: [[6.6, 44, -45], [-6.6, 44, 45], [6.8, 63.4, 0]],
    people: [[4.7, 22.4, -125], [20.4, 46.2, -70], [-6.6, 56, 140], [6.6, 56, -140]],
    streets: [box(-9.4, 41.6, 9.4, 58.4), line(3.2, [0, 17], [0, 74]), line(2.4, [-32, 31.6], [32, 31.6]), line(2.4, [-32, 50], [24, 50]), line(2.4, [-32, 68.4], [32, 68.4]), line(1.4, [-23, 31.6], [-23, 68.4]), line(1.4, [21.4, 31.6], [21.4, 68.4])],
    paving: 'planks', accent: '#8fdc72', water: [box(-19.4, 41.4, -13.4, 44.6), box(-19.4, 55.4, -13.4, 58.6), box(12.6, 41.8, 17.4, 44.2), box(12.6, 55.8, 17.4, 58.2), box(-33, 39, -27.4, 43), box(-33, 57, -27.4, 61)], decks: [],
    walls: [[[4, 18], [36, 18], [36, 40]], [[-36, 40], [-36, 18], [-4, 18]]], turrets: [[36, 18], [-36, 18], [36, 40], [-36, 40], [-33, 80], [33, 80]],
    props: [...[-19, -16.4, -13.8, -11.2, 11.2, 13.8, 16.4].flatMap((x) => [['rack', x, 36.4, 180], ['rack', x, 63.6, 0]] as Plan['props']), ['screen', 9.8, 38.4, 180], ['pad', 30, 38, 0]], trees: 22,
  },
  // a fortress with the plant in the middle of eight sides
  java: {
    start: [0, 27.4], hub: [0, 32.6], hall: [0, 52, 180], portal: [-26, 50, 90],
    homes: [...round([-54, -33, -11, 11, 33, 56], 25.4), ...round([90, 114, 136, 157, 203, 227], 25.4, 1)],
    stalls: [[8, 27.4, -45], [-8, 27.4, 45], [12, 66.5, -150]],
    people: [[4.7, 21.6, -125], [3.6, 45, 160], [15.6, 42, -60], [-8.4, 35.4, 60]],
    streets: [disc(0, 32.6, 7.6), ring(0, 52, 14.6, 3), line(3.4, [0, 17], [0, 28]), box(-4, 38, 4, 46), box(-22, 48, -14, 52), ...[-22, 22, 45, 68, 125].map((d) => line(1.1, polar(d, 15), polar(d, 29)))],
    paving: 'hex', accent: '#ff9448', water: [], decks: [],
    walls: [[[4, 18], [13.4, 18], [33, 37], [33, 63], [13.4, 82], [-13.4, 82], [-33, 63], [-33, 37], [-13.4, 18], [-4, 18]]], turrets: [[13.4, 18], [33, 37], [33, 63], [13.4, 82], [-13.4, 82], [-33, 63], [-33, 37], [-13.4, 18]],
    props: [['rack', -10.4, 66.8, 155], ['rack', -12.6, 65.4, 145], ['screen', 11.6, 37, -60], ['pad', 27.6, 50, 0]], trees: 12,
  },
  // one long avenue across the plain, no walls, turbines on both sides
  swift: {
    start: [0, 37], hub: [7, 46], hall: [-28.6, 46, 90], portal: [32, 46, -90],
    homes: [...row([-19, -11.4, 10, 17.6, 25.4], 37, 0), ...row([-18.6, -11, -3.4, 4.2, 11.8, 19.4, 27], 55, 180, 1), ...row([-22, -13, 14, 23], 71.6, 180, 2)],
    stalls: [[-13, 42.7, 0], [15, 49.4, 180], [20.6, 42.7, 0], [-6, 42.4, 20]],
    people: [[4.4, 23, -125], [-20.4, 43.4, 60], [22.6, 49, -160], [1.4, 49.4, 150]],
    streets: [line(4.6, [-23, 46], [32, 46]), line(3, [0, 17], [0, 46]), line(1.6, [-28, 66], [30, 66]), line(1.4, [-7.2, 46], [-7.2, 66]), line(1.4, [31.4, 46], [30, 66])],
    paving: 'slabs', accent: '#ffb35a', water: [], decks: [],
    walls: [], turrets: [[-28, 25], [-15, 24], [15, 24], [29, 25], [-32, 71], [3, 75], [32, 74], [-31, 34]],
    props: [['screen', 5.6, 33, -60], ['screen', -14.6, 60.6, 0], ['pad', 22, 60.8, 0]], trees: 30,
  },
  // a harbour cut by canals
  kotlin: {
    start: [0, 33.6], hub: [-4, 60], hall: [29.6, 60, -90], portal: [-30, 60, 90],
    homes: [...row([-29, -20.6, -12.2, 9, 17.4, 25.8], 27.4, 0), ['house_c', 31.8, 39, -90], ...row([-21.4, -13], 54.2, 0, 1), ...row([-21.4, -12.6, 4.6], 68.6, 180), ...row([23.4, 31.6], 75.4, 180, 2), ...row([-26, -17], 77.4, 0, 1)],
    stalls: [[6.6, 38.4, 180], [-9, 38.4, 180], [21, 47.2, 90]],
    people: [[4.6, 22.6, -125], [21.4, 55, 60], [22.6, 40.6, 160], [-10, 57.4, 90]],
    streets: [disc(-4, 60, 8.4), line(3.2, [0, 17], [0, 50]), line(2.2, [-33, 33.8], [33, 33.8]), line(2.3, [-27, 61.4], [24, 61.4]), box(18.8, 52, 24.4, 70), line(2, [26.4, 34], [26.4, 48], [21.6, 54]), line(1.6, [-24, 34], [-24, 61])],
    paving: 'circuit', accent: '#b88cf0', water: [line(2.5, [-66, 43.6], [13.4, 43.6], [13.4, 76]), disc(13.4, 76, 3.6)], decks: [[0, 43.6, 90], [-24, 43.6, 90], [13.4, 61.4, 0]],
    walls: [[[4, 18], [36, 18], [36, 82], [20, 82]], [[-36, 18], [-4, 18]]], turrets: [[36, 18], [36, 82], [20, 82], [-36, 18], [36, 50]],
    props: [['screen', 5.6, 52.6, -40], ['pad', -33, 78, 0], ['pad', -29.6, 38.6, 0], ['rack', 33, 47, -90], ['rack', 33, 49.4, -90]], trees: 20,
  },
  // one street that winds inwards like a coil, with the greenhouse at its end
  python: {
    start: [0, 26.4], hub: [-15.6, 65.6], hall: [0, 50, 0], portal: [-26, 38.4, 65],
    homes: [...[-52, -26, 0, 26, 50, 74, 98, 163].map((d, i) => { const [x, z] = coil(d, 5.6); return [KINDS[i % 3], x, z, toward(x, z)] as Home; }), ...[-60, -32, -4, 24, 52, 80].map((d, i) => { const [x, z] = coil(d, -6.6); return [KINDS[(i + 1) % 3], x, z, toward(x, z)] as Home; })],
    stalls: [[-22, 57.6, 100], [-8.4, 74.4, 200], [-7.4, 28.6, 30]],
    people: [[4.6, 23.2, -125], [3.8, 58.2, 150], [-10, 60.6, -60], [-19, 60, 130]],
    streets: [line(3, [0, 17], [2, 20]), line(2.3, ...Array.from({ length: 56 }, (_, i) => coil(-88 + i * 9.8))), disc(-15.6, 65.6, 6), box(-4.4, 54, 4.4, 60.4), line(1.6, polar(205, 18), [-23, 40])],
    paving: 'circuit', accent: '#86e89a', water: [], decks: [],
    walls: [], turrets: [[34, 22], [-34, 26], [34, 78], [-33, 79]],
    props: [['screen', -12, 25, 20], ['rack', 13.4, 44.4, 0], ['rack', 11, 43.6, 0], ['pad', -30, 52, 0]], trees: 46,
  },
  // two streets that cross like an X, inside walls that come to a point
  ruby: {
    start: [0, 41.4], hub: [0, 50], hall: [27, 50, -90], portal: [-27.4, 50, 90],
    homes: X4.flatMap((a, i) => [beside(a, 16, 1, i), beside(a, 16, -1, i + 1), beside(a, 24.4, i % 2 ? -1 : 1, i + 2)]),
    stalls: [[-10, 47.4, 90], [-10, 52.8, 90], [2.6, 60.4, 180]],
    people: [[4.4, 22.6, -125], [19, 47, -60], [-5.6, 58.4, 140], [6.6, 44.4, -60]],
    streets: [disc(0, 50, 9.6), line(2.6, [0, 17], [0, 44]), line(2.5, polar(220.4, 33), polar(40.4, 33)), line(2.5, polar(139.6, 33), polar(319.6, 33)), line(2.2, [-24, 50], [22, 50])],
    paving: 'slabs', accent: '#ff7c90', water: [], decks: [],
    walls: [[[4, 18], [22, 18], [36, 50], [22, 82], [-22, 82], [-36, 50], [-22, 18], [-4, 18]]], turrets: [[22, 18], [36, 50], [22, 82], [-22, 82], [-36, 50], [-22, 18]],
    props: [['crystal', 0, 68, 20], ['crystal', 5, 73, 80], ['crystal', -5.4, 72.4, 140], ['crystal', -19.6, 45.4, 0], ['crystal', -20, 55, 50], ['screen', 0, 77, 180], ['rack', 11.8, 55.4, -90], ['pad', 9.4, 69, 0]], trees: 14,
  },
  // a snowflake: six arms with side branches
  vb: {
    start: [0, 40.6], hub: [0, 50], hall: [25.6, 64.8, toward(25.6, 64.8)], portal: [-23.8, 63.8, toward(-23.8, 63.8)],
    homes: [...round([0, 60, 120, 180, 240, 300], 12.8), ...round([-2, 62, 118, 182, 236, 304], 26.4, 1)],
    stalls: [[-5, 31, 80], [5, 31, -80], [-5, 66, 90]],
    people: [[4.4, 23, -125], [15.4, 61.6, 50], [4.8, 69.4, -120], [-6.4, 45.4, 50]],
    streets: [disc(0, 50, 8.6), line(2.7, [0, 17], [0, 50]), ...ARMS.map((a) => line(2.1, [0, 50], polar(a, a === 90 ? 28 : a === -30 || a === -150 ? 30 : 21))), ...[...ARMS, -90].flatMap((a) => [-60, 60].map((t) => line(1.2, polar(a, 15), barb(a, t))))],
    paving: 'hex', accent: '#78ccf0', water: [], decks: [],
    walls: [], turrets: [[-29, 32.6], [29, 32.6], [-32, 72], [33, 78], [-14, 20.4], [14, 20.4]],
    props: [['screen', 0, 80.4, 180], ['pad', -26, 35.2, 0], ['rack', 6.4, 76.4, -90], ['rack', 6.4, 74, -90]], trees: 30,
  },
};

const seg = (x: number, z: number, [ax, az]: [number, number], [bx, bz]: [number, number]) => { const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - ax - dx * t, z - az - dz * t); };
/** How far a point is outside a shape; below zero is inside. */
export function off(s: Shape, x: number, z: number) {
  if (s.at === 'disc') return Math.hypot(x - s.x, z - s.z) - s.r;
  if (s.at === 'ring') return Math.abs(Math.hypot(x - s.x, z - s.z) - s.r) - s.half;
  if (s.at === 'box') { const a = Math.max(s.x0 - x, x - s.x1), b = Math.max(s.z0 - z, z - s.z1); return a > 0 && b > 0 ? Math.hypot(a, b) : Math.max(a, b); }
  let d = 99; for (let i = 1; i < s.pts.length; i++) d = Math.min(d, seg(x, z, s.pts[i - 1], s.pts[i]));
  return d - s.half;
}
export const nearest = (shapes: Shape[], x: number, z: number) => { let d = 99; for (const s of shapes) d = Math.min(d, off(s, x, z)); return d; };
