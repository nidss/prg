"""The city: houses, walls, market, bridge and ruins. Every object is one piece the game places many times."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

PREVIEW = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None
reset()
objs, rng = [], np.random.default_rng(5)
STONE, STONE2, WOOD, WOOD2, CREAM, GOLD, GLOW = '#b9b3ab', '#8d8a90', '#7d4f30', '#5b3722', '#f6e6c8', '#f0b73c', '#ffdf8a'
def new(name): m = Model(name); objs.append(m); return m
def mixc(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * t)
def vary(c, k=.09): return tuple(np.clip(rgb(c) * (1 + rng.uniform(-k, k)), 0, 1))

def roof(m, w, d, z, h, color, over=.35, y=0, x=0, rows=6, turn=False):
    """Two sides of overlapping tile rows on a gable that runs along x (or y when turned)."""
    if turn: w, d = d, w
    half = d / 2 + over; L = math.hypot(half, h * (half / (d / 2))); a = math.atan2(h, d / 2)
    old = set(m.bm.verts)
    n = max(4, round((w + over * 2) / .42))
    for s in (1, -1):
        for r in range(rows):
            u = (r + .5) / rows; yy, zz = s * half * (1 - u), z + h * 1 - (half * (1 - u)) * math.tan(a) + .05 + .07 / math.cos(a)
            for i in range(n):
                tw = (w + over * 2) / n; xx = -w / 2 - over + tw * (i + .5)
                m.box((xx, yy, zz), (tw * .97, L / rows * 1.32, .075), vary(mixc(color, '#ffffff', .1 * u), .1), rot=(-s * (math.degrees(a) - 5), 0, 0), bevel=.025)
    m.box((0, 0, z + h + .1), (w + over * 2 + .08, .2, .16), vary(color, .02), bevel=.05)
    m.prism([(-d / 2, z), (d / 2, z), (0, z + h - .06)], -w / 2 + .02, w / 2 - .02, CREAM, axis='x')
    for s in (1, -1):  # barge boards
        for t in (1, -1): m.box((s * (w / 2 + over - .04), t * half / 2, z + h - half / 2 * math.tan(a) + .0), (.09, L * 1.02, .17), WOOD2, rot=(-t * math.degrees(a), 0, 0), bevel=.02)
    vs = [v for v in m.bm.verts if v not in old]
    bmesh.ops.transform(m.bm, matrix=Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi / 2 if turn else 0, 4, 'Z'), verts=vs)

def window(m, x, y, z, w=.6, h=.75, side='y', s=-1, box=True):
    def at(dx, dy, dz): return (x + dx, y + dy * s, z + dz) if side == 'y' else (x + dy * s, y + dx, z + dz)
    def sz(a, b, c): return (a, b, c) if side == 'y' else (b, a, c)
    m.box(at(0, .02, 0), sz(w, .05, h), GLOW, bevel=0, top='#fff4c9'); m.box(at(0, .05, 0), sz(.05, .05, h), WOOD2, bevel=0); m.box(at(0, .05, 0), sz(w, .05, .05), WOOD2, bevel=0)
    for k in (1, -1): m.box(at(k * w / 2, .05, 0), sz(.08, .1, h + .1), WOOD, bevel=.015); m.box(at(k * (w / 2 + .17), .045, 0), sz(.24, .05, h), '#4f8f8a', bevel=.015)
    for k in (1, -1): m.box(at(0, .05, k * h / 2), sz(w + .12, .1, .08), WOOD, bevel=.015)
    if box:
        m.box(at(0, .16, -h / 2 - .14), sz(w + .1, .2, .16), WOOD, bevel=.02)
        for i in range(5): m.ball(at((i - 2) * w / 5, .17, -h / 2 - .02 + (i % 2) * .03), .085, ('#ff6f7d', '#ffd45c', '#ffffff')[i % 3], n=6); m.ball(at((i - 2) * w / 5 + .05, .2, -h / 2 - .07), .075, '#5ba24a', n=6)
def door(m, x, y, z=.0, w=.85, h=1.55, color='#8a4b2c'):
    m.box((x, y - .03, z + h / 2), (w, .1, h), color, bevel=.02); m.cone((x, y + .02, z + h), w / 2, w / 2, .1, color, rot=(90, 0, 0), n=16)
    for i in (-1, 0, 1): m.box((x + i * w / 3.1, y - .085, z + h / 2 + .05), (.03, .02, h * .95), WOOD2, bevel=0)
    for s in (1, -1): m.box((x + s * (w / 2 + .07), y - .05, z + h / 2), (.14, .18, h + .05), STONE, bevel=.03)
    for i in range(7):
        a = math.radians(i * 30); m.box((x + math.cos(a) * (w / 2 + .08), y - .05, z + h + .02 + math.sin(a) * (w / 2 + .08)), (.17, .18, .24), vary(STONE), rot=(0, 90 - i * 30, 0), bevel=.03)
    m.ball((x + w * .3, y - .1, z + h * .5), .045, GOLD, n=8); m.box((x, y - .3, z + .05), (w + .5, .55, .14), STONE, bevel=.04)
def base(m, w, d, h=.4):
    m.box((0, 0, h / 2), (w + .14, d + .14, h), STONE2, bevel=.04)
    for s in (1, -1):
        n = round(w / .55)
        for i in range(n): m.box((-w / 2 + (i + .5) * w / n, s * (d / 2 + .07), h * (.3 + .4 * (i % 2))), (w / n * .85, .1, h * .5), vary(STONE), bevel=.04)
def timber(m, w, d, z0, z1, color=CREAM, braces=True):
    m.box((0, 0, (z0 + z1) / 2), (w, d, z1 - z0), mixc(color, '#d9b98a', .25), bevel=0, top=color)
    for x in (-1, 1):
        for y in (-1, 1): m.box((x * w / 2, y * d / 2, (z0 + z1) / 2), (.2, .2, z1 - z0), WOOD, bevel=.03)
    for z in (z0 + .08, z1 - .08):
        for y in (-1, 1): m.box((0, y * d / 2, z), (w + .1, .16, .17), WOOD, bevel=.03)
        for x in (-1, 1): m.box((x * w / 2, 0, z), (.16, d + .1, .17), WOOD, bevel=.03)
    if braces:
        for s in (1, -1):
            for y in (1, -1): m.box((s * (w / 2 - .42), y * d / 2, (z0 + z1) / 2), (.12, .11, (z1 - z0) * 1.02), WOOD, rot=(0, s * 24, 0), bevel=.02)
            m.box((s * w / 2, 0, (z0 + z1) / 2), (.11, .14, z1 - z0), WOOD, bevel=.02)
def chimney(m, x, y, z, h=1.2):
    for i in range(int(h / .2)): m.box((x, y, z + i * .2 + .1), (.46 - .02 * (i % 2), .46 - .02 * (i % 2), .19), vary('#a5695a', .12), bevel=.025)
    m.box((x, y, z + h), (.58, .58, .12), STONE2, bevel=.03)

m = new('house_a'); base(m, 4, 3.4); timber(m, 4, 3.4, .4, 2.7); roof(m, 4, 3.4, 2.7, 1.7, '#d2603f', rows=6); door(m, -.9, -1.72, .32); window(m, .85, -1.72, 1.6); window(m, 2.02, .3, 1.6, side='x', s=1); window(m, -2.02, .3, 1.6, side='x', s=-1); chimney(m, 1.2, .8, 3.2, 1.5); window(m, 2.0, 0, 3.35, .45, .5, side='x', s=1, box=False)
m = new('house_b'); base(m, 3.4, 3.4); timber(m, 3.4, 3.4, .4, 2.5, '#f3d9b8'); timber(m, 3.8, 3.8, 2.5, 4.5, '#fbf0da'); roof(m, 3.8, 3.8, 4.5, 2.1, '#3f7fb5', rows=7, turn=True); door(m, .7, -1.72, .32, color='#3f6f8f'); window(m, -.75, -1.72, 1.55); window(m, -.85, -1.92, 3.5); window(m, .85, -1.92, 3.5); window(m, 1.92, 0, 3.5, side='x', s=1); window(m, -1.92, 0, 3.5, side='x', s=-1); window(m, 0, -1.92, 5.15, .5, .55, box=False); chimney(m, -1.1, .9, 5.0, 1.4)
m = new('house_c')  # shop with an awning
base(m, 4.6, 3.6); timber(m, 4.6, 3.6, .4, 2.9, '#f8ead0', braces=False); roof(m, 4.6, 3.6, 2.9, 1.8, '#5d9a4f', rows=6); door(m, 1.5, -1.82, .32, color='#6b3f8f')
m.box((-.75, -1.84, 1.55), (2.3, .06, 1.15), GLOW, bevel=0, top='#fff4c9')
for x in (-1.95, -.75, .45): m.box((x, -1.88, 1.55), (.1, .1, 1.3), WOOD, bevel=.02)
for z in (.93, 2.17): m.box((-.75, -1.88, z), (2.5, .14, .12), WOOD, bevel=.02)
m.box((-.75, -2.12, .92), (2.5, .5, .1), WOOD, bevel=.03, top='#a4683e')
for i in range(8): m.box((-1.97 + i * .35, -2.28, 2.36), (.345, 1.0, .06), ('#e4574a', '#fff4e4')[i % 2], rot=(24, 0, 0), bevel=.01); m.ball((-1.97 + i * .35, -2.73, 2.14), .172, ('#e4574a', '#fff4e4')[i % 2], scale=(1, .15, .8), n=8)
for i, (n, c) in enumerate((('p', '#e33b4c'), ('p', '#3c74e8'), ('p', '#e9b02c'), ('p', '#53b96a'))): m.ball((-1.6 + i * .52, -2.14, 1.08), .13, c, n=10); m.cone((-1.6 + i * .52, -2.14, 1.18), .045, .045, .12, '#e6f2f7', n=8)
m.box((2.55, -2.2, 2.5), (.08, .08, .9), WOOD2, rot=(90, 0, 0), bevel=.01); m.cone((2.55, -2.45, 1.95), .34, .34, .08, WOOD, rot=(0, 90, 0), n=20); m.ball((2.62, -2.45, 1.95), .15, '#e33b4c', scale=(.3, 1, 1), n=10)
chimney(m, -1.5, .9, 3.5, 1.4)

m = new('hall')  # the academy
m.box((0, 0, .25), (11, 7.6, .5), STONE, bevel=.08, top='#cfc9c0'); m.box((0, -4.1, .14), (4.6, 1.4, .28), STONE, bevel=.05); m.box((0, 0, 3.0), (9.6, 6.2, 5), '#e9dfcc', bevel=.06, top='#fff7e6')
for x in (-4.8, -2.4, 2.4, 4.8): m.box((x, -3.15, 2.7), (.5, .4, 4.4), STONE, bevel=.06); m.box((x, -3.15, 4.95), (.66, .56, .3), GOLD, bevel=.05)
for x in (-1.6, 1.6): m.cone((x, -3.9, .4), .32, .28, 3.5, '#fffaf0', n=14); m.cone((x, -3.9, 3.85), .42, .42, .2, GOLD, n=14); m.cone((x, -3.9, .35), .42, .42, .2, STONE, n=14)
m.prism([(-2.4, 4.05), (2.4, 4.05), (0, 5.4)], -4.5, -3.1, '#fff7e6', top='#ffffff'); m.box((0, -3.8, 4.05), (5, 1.6, .2), GOLD, bevel=.04); m.ball((0, -4.52, 4.6), .33, '#48c8ff', scale=(1, .3, 1), n=16)
roof(m, 9.6, 6.2, 5.6, 2.6, '#4a62c4', rows=8, over=.5); door(m, 0, -3.12, .5, w=1.7, h=2.3, color='#5a3a8a')
for x in (-3.6, 3.6): window(m, x, -3.12, 2.2, .9, 1.3); window(m, x, -3.12, 4.3, .8, .9, box=False)
for s in (1, -1):
    for y in (-1.5, 1.2): window(m, s * 4.82, y, 2.6, .9, 1.4, side='x', s=s, box=False)
m.cone((0, 0, 7.6), 1.25, 1.2, 2.2, '#f2e8d6', n=8, smooth=False); m.cone((0, 0, 9.8), 1.65, .02, 2.7, '#4a62c4', n=8, smooth=False, top='#7f95ee'); m.ball((0, 0, 12.6), .22, GOLD, n=10)
for i in range(4): a = math.radians(i * 90 + 22.5 * 0); m.cone((math.sin(a) * 1.14, -math.cos(a) * 1.14, 8.75), .52, .52, .1, '#fff8dc', rot=(90, 0, math.degrees(a)), n=18); m.box((math.sin(a) * 1.26, -math.cos(a) * 1.26, 8.88), (.05, .05, .32), WOOD2, bevel=0)

def crenel(m, x0, x1, y, z, t=.7, n=None):
    n = n or round((x1 - x0) / 1.1)
    for i in range(n): m.box((x0 + (i + .5) * (x1 - x0) / n, y, z + .3), ((x1 - x0) / n * .55, t, .6), vary(STONE), bevel=.05)
def bricks(m, w, h, y, z=0, n=14, x=0):
    for _ in range(n): m.box((x + rng.uniform(-w / 2 + .3, w / 2 - .3), y, z + rng.uniform(.3, h - .3)), (rng.uniform(.35, .6), .07, .24), vary(STONE2, .18), bevel=.03)
m = new('wall'); m.box((0, 0, 1.8), (8, 1, 3.6), '#a09a96', bevel=.05, top='#c6beb2'); m.box((0, 0, .25), (8.05, 1.3, .5), STONE2, bevel=.06); m.box((0, 0, 3.62), (8.05, 1.25, .2), STONE, bevel=.05); crenel(m, -4, 4, -.45, 3.7, .32); crenel(m, -4, 4, .45, 3.7, .32); bricks(m, 7.6, 3.4, -.52, n=16); bricks(m, 7.6, 3.4, .52, n=16)
m = new('turret'); m.cone((0, 0, 0), 1.75, 1.5, 5.2, '#a09a96', n=14, top='#cbc3b6'); m.cone((0, 0, 0), 1.95, 1.85, .6, STONE2, n=14); m.cone((0, 0, 5.1), 1.55, 1.9, .5, STONE, n=14)
for i in range(9): a = i * math.tau / 9; m.box((math.cos(a) * 1.68, math.sin(a) * 1.68, 5.85), (.35, .62, .55), vary(STONE), rot=(0, 0, math.degrees(a)), bevel=.05)
m.cone((0, 0, 5.6), 1.35, 1.3, .9, CREAM, n=14); m.cone((0, 0, 6.4), 1.95, .02, 2.6, '#4a62c4', n=14, top='#8a9cf0'); m.cone((0, 0, 8.9), .03, .03, 1.2, WOOD2, n=6); m.prism([(0, 9.5), (.9, 9.75), (0, 10.05)], -.015, .015, '#e4574a', top='#ff8a70')
for i in range(12): a = rng.uniform(0, math.tau); z = rng.uniform(.8, 4.6); r = 1.74 - z * .048; m.box((math.cos(a) * r, math.sin(a) * r, z), (.08, .5, .24), vary(STONE2, .18), rot=(0, 0, math.degrees(a)), bevel=.03)
m = new('gate')
for s in (1, -1):
    m.box((s * 3.6, 0, 3), (2.2, 2.2, 6), '#a09a96', bevel=.07, top='#cbc3b6'); m.box((s * 3.6, 0, .3), (2.5, 2.5, .6), STONE2, bevel=.07); m.box((s * 3.6, 0, 6.05), (2.6, 2.6, .35), STONE, bevel=.06); bricks(m, 1.8, 5.6, -1.12, n=9, x=s * 3.6); bricks(m, 1.8, 5.6, 1.12, n=9, x=s * 3.6)
    for a, b in ((-.9, -.9), (.9, -.9), (-.9, .9), (.9, .9)): m.box((s * 3.6 + a, b, 6.5), (.6, .6, .6), vary(STONE), bevel=.05)
    m.prism([(s * 3.6 - .55, 4.9), (s * 3.6 + .55, 4.9), (s * 3.6 + .55, 2.6), (s * 3.6, 2.15), (s * 3.6 - .55, 2.6)], -1.2, -1.15, '#3b4fa8', top='#5f7ce0'); m.prism([(s * 3.6 - .55, 4.9), (s * 3.6 + .55, 4.9), (s * 3.6 + .55, 2.6), (s * 3.6, 2.15), (s * 3.6 - .55, 2.6)], 1.15, 1.2, '#3b4fa8', top='#5f7ce0'); m.ball((s * 3.6, -1.2, 3.75), .27, GOLD, scale=(1, .2, 1), n=12); m.ball((s * 3.6, 1.2, 3.75), .27, GOLD, scale=(1, .2, 1), n=12)
m.box((0, 0, 5.1), (5.2, 1.5, 1.3), '#b5aea4', bevel=.05); crenel(m, -2.5, 2.5, -.6, 5.75, .35, 5); crenel(m, -2.5, 2.5, .6, 5.75, .35, 5)
for i in range(9): a = math.radians(i * 22.5); m.box((math.cos(a) * 2.55, 0, 3.0 + math.sin(a) * 1.75), (.62, 1.65, .5), vary(STONE), rot=(0, 90 - i * 22.5, 0), bevel=.05)
for i in range(5): m.box((-1.7 + i * .85, 0, 4.35), (.09, .09, 1.0), '#4b4650', bevel=.02); m.cone((-1.7 + i * .85, 0, 3.85), .002, .07, .2, '#4b4650', n=4)

m = new('fountain'); m.cone((0, 0, 0), 2.5, 2.5, .2, STONE2, n=20); m.cone((0, 0, .1), 2.15, 2.15, .55, STONE, n=20); m.cone((0, 0, .62), 2.3, 2.3, .14, '#d8d1c6', n=20); m.cone((0, 0, .7), 1.95, 1.95, .08, '#4fb8e0', n=20, top='#8fe0f6')
m.cone((0, 0, .6), .42, .28, 1.3, STONE, n=12); m.cone((0, 0, 1.8), .35, 1.0, .3, '#d8d1c6', n=16); m.cone((0, 0, 2.08), .9, .9, .05, '#8fe0f6', n=16); m.cone((0, 0, 2.05), .2, .14, .7, STONE, n=10); m.cone((0, 0, 3.05), .001, .32, .42, '#2fb4f0', n=6, smooth=False, top='#a8f0ff'); m.cone((0, 0, 3.47), .32, .001, .62, '#48c8ff', n=6, smooth=False, top='#e8fcff')
for i in range(6): a = i * math.tau / 6; m.clay([Blob((math.cos(a) * .85, math.sin(a) * .85, 2.05), .05, (math.cos(a) * 1.12, math.sin(a) * 1.12, 1.75), .06, color='#b8ecfa'), Blob((math.cos(a) * 1.12, math.sin(a) * 1.12, 1.75), .06, (math.cos(a) * 1.25, math.sin(a) * 1.25, .75), .09, color='#8fdcf2')], h=.07, k=.02)
m = new('lamp'); m.cone((0, 0, 0), .2, .14, .25, '#4b4650', n=8); m.cone((0, 0, .2), .06, .05, 2.5, '#4b4650', n=8); m.box((.2, 0, 2.62), (.5, .06, .06), '#4b4650', bevel=.01); m.cone((.4, 0, 2.1), .13, .17, .36, '#ffe08a', n=6, smooth=False, top='#fff6cf'); m.cone((.4, 0, 2.46), .23, .04, .16, '#4b4650', n=6, smooth=False); m.cone((.4, 0, 2.06), .15, .15, .05, '#4b4650', n=6)
for nm, c in (('stall_red', '#e4574a'), ('stall_blue', '#4a7fd6')):
    m = new(nm)
    for x in (-1.2, 1.2):
        for y in (-.7, .7): m.box((x, y, 1.1), (.1, .1, 2.2), WOOD, bevel=.02)
    m.box((0, -.4, .5), (2.5, .8, 1.0), WOOD, bevel=.04, top='#a4683e'); m.box((0, -.4, 1.03), (2.7, .95, .08), '#c08a52', bevel=.02)
    for i in range(8):
        for s in (1, -1): m.box((-1.225 + i * .35, s * .48, 2.36), (.345, 1.1, .06), (c, '#fff4e4')[i % 2], rot=(-s * 24, 0, 0), bevel=.01)
        m.ball((-1.225 + i * .35, -.98, 2.1), .172, (c, '#fff4e4')[i % 2], scale=(1, .15, .8), n=8)
    for i in range(3):
        m.box((-.8 + i * .8, -.42, 1.13), (.62, .6, .14), WOOD2, bevel=.02)
        for j in range(7): m.ball((-.8 + i * .8 + rng.uniform(-.2, .2), -.42 + rng.uniform(-.2, .2), 1.24 + rng.uniform(0, .05)), .1, vary(('#e8453c', '#f2a93b', '#6fbf52') [i] if c[1] == 'e' else ('#8a5bd6', '#48b8e0', '#f0d060')[i], .08), n=7)
m = new('crate'); m.box((0, 0, .4), (.76, .76, .76), '#a4713f', bevel=.02, top='#c08a52')
for s in (1, -1):
    for z in (.08, .72): m.box((0, s * .39, z), (.82, .06, .12), WOOD, bevel=.015); m.box((s * .39, 0, z), (.06, .82, .12), WOOD, bevel=.015)
    for t in (1, -1): m.box((s * .37, t * .37, .4), (.12, .12, .8), WOOD, bevel=.015)
m = new('barrel'); m.cone((0, 0, 0), .3, .38, .45, '#a4683e', n=12); m.cone((0, 0, .45), .38, .3, .45, '#a4683e', n=12, top='#b97c4c'); [m.cone((0, 0, z), r, r, .07, '#5d5a63', n=12) for z, r in ((.12, .345), (.42, .395), (.7, .35))]; m.cone((0, 0, .87), .27, .27, .02, WOOD2, n=12)
m = new('bench'); m.box((0, 0, .45), (1.7, .45, .08), '#b97c4c', bevel=.02); m.box((0, .24, .8), (1.7, .07, .3), '#b97c4c', bevel=.02, rot=(-8, 0, 0)); [m.box((x, 0, .22), (.12, .42, .44), STONE2, bevel=.03) for x in (-.65, .65)]; [m.box((x, .22, .65), (.08, .07, .6), WOOD, bevel=.015, rot=(-8, 0, 0)) for x in (-.6, .6)]
m = new('fence'); [m.box((x, 0, .45), (.14, .14, .95), WOOD, bevel=.03, top='#a4683e') for x in (-1, 1)]; [m.box((0, 0, z), (2.1, .07, .13), '#a4713f', bevel=.02) for z in (.4, .72)]
m = new('signpost'); m.cone((0, 0, 0), .09, .07, 2.3, WOOD, n=8); m.prism([(-.2, 1.65), (.95, 1.65), (1.2, 1.85), (.95, 2.05), (-.2, 2.05)], -.09, -.02, '#c08a52', top='#e0b07a'); m.prism([(.2, 1.15), (-.85, 1.15), (-1.1, 1.33), (-.85, 1.51), (.2, 1.51)], -.09, -.02, '#b07a45', top='#d0a06a'); [m.rock((x, y, .08), .17, STONE, seed=i) for i, (x, y) in enumerate(((.15, .1), (-.16, .05), (.02, -.17)))]
m = new('board'); [m.box((x, 0, 1), (.14, .14, 2), WOOD, bevel=.03) for x in (-1, 1)]; m.box((0, 0, 1.35), (1.95, .1, 1.15), '#b97c4c', bevel=.02); [m.box((0, s * .3, 2.15), (2.5, .7, .07), vary('#d2603f', .05), rot=(-s * 26, 0, 0), bevel=.02) for s in (1, -1)]
for i, (x, z, r) in enumerate(((-.6, 1.5, 4), (0, 1.35, -5), (.6, 1.52, 3), (-.35, 1.02, -4), (.4, 1.0, 6))): m.box((x, -.07, z), (.42, .02, .5 if i < 3 else .34), '#fff6df', rot=(0, r, 0), bevel=0); m.ball((x, -.09, z + .19), .03, '#e33b4c', n=6)
m = new('bridge')
N = 18; L, H, W = 12., 1.15, 4.2
arc = lambda x: H * (1 - (2 * x / L) ** 2)
for i in range(N):
    x = -L / 2 + (i + .5) * L / N; a = math.degrees(math.atan(-8 * H * x / L ** 2)); m.box((x, 0, arc(x) + .02), (L / N * 1.04, W, .24), vary('#c2b9ac', .07), rot=(0, -a, 0), bevel=.03)
    for s in (1, -1): m.box((x, s * W / 2, arc(x) + .3), (L / N * 1.04, .34, .5), vary(STONE, .06), rot=(0, -a, 0), bevel=.04); m.box((x, s * W / 2, arc(x) + .62), (L / N * 1.06, .46, .14), '#d8d1c6', rot=(0, -a, 0), bevel=.03)
for s in (1, -1):
    m.prism([(-L / 2, -1.4), (-L / 2, arc(L / 2) - .05)] + [(x, arc(x) - .05) for x in np.linspace(-L / 2 + .5, L / 2 - .5, 9)] + [(L / 2, arc(L / 2) - .05), (L / 2, -1.4)] + [(x, -1.4 + 1.75 * math.sqrt(max(0, 1 - (x / 3.9) ** 2))) for x in np.linspace(3.9, -3.9, 13)], s * W / 2 - .15, s * W / 2 + .15, '#9a948f', top='#beb6aa')
    for x in (-L / 2, L / 2): m.box((x, s * W / 2, .45), (.6, .6, 1.5), STONE, bevel=.06); m.ball((x, s * W / 2, 1.38), .27, '#d8d1c6', n=10)
m = new('portal')
for i in range(3): m.cone((0, 0, i * .16), 2.3 - i * .32, 2.3 - i * .32, .17, vary(STONE, .04), n=20)
for i in range(15): a = math.radians(-36 + i * 252 / 14); m.box((math.cos(a) * 1.75, 0, 2.35 + math.sin(a) * 1.75), (.5, .62, .5), vary('#8f8aa6', .08), rot=(0, 90 - math.degrees(a), 0), bevel=.06); (m.ball((math.cos(a) * 1.75, -.3, 2.35 + math.sin(a) * 1.75), .11, '#6ff0ff', n=8) if i % 2 == 0 else None)
m = new('pillar'); m.box((0, 0, .2), (1.3, 1.3, .4), STONE2, bevel=.07); m.cone((0, 0, .35), .5, .44, 3.4, '#aaa3a6', n=10, top='#cfc8c0', smooth=False); m.box((0, 0, 3.85), (1.2, 1.2, .35), STONE, bevel=.07, rot=(0, 3, 8)); [m.rock((math.cos(i * 2.1) * .8, math.sin(i * 2.1) * .8, .15), .26, STONE2, seed=i) for i in range(4)]; [m.ball((math.cos(i) * .45, math.sin(i) * .45, .6 + i * .5), .17, '#6f9a4c', scale=(1, 1, .6), n=6) for i in range(6)]
m = new('pillar_broken'); m.box((0, 0, .2), (1.3, 1.3, .4), STONE2, bevel=.07); m.cone((0, 0, .35), .5, .47, 1.3, '#aaa3a6', n=10, smooth=False); m.rock((.02, 0, 1.7), .42, '#bdb6b2', seed=3, scale=(1, 1, .6)); m.cone((1.0, .5, .42), .44, .42, 1.7, '#b5aeae', n=10, rot=(0, 90, 24), smooth=False); [m.rock((math.cos(i * 1.7) * 1.0, math.sin(i * 1.7) * .9, .12), .24, STONE2, seed=i + 9) for i in range(5)]
m = new('arch'); [(m.box((s * 2.2, 0, 1.7), (1, 1.1, 3.4), '#a49da2', bevel=.08, top='#c6bfba'), m.box((s * 2.2, 0, .2), (1.4, 1.5, .4), STONE2, bevel=.07), m.box((s * 2.2, 0, 3.5), (1.3, 1.4, .3), STONE, bevel=.06)) for s in (1, -1)]
for i in range(8): a = math.radians(11 + i * 22.5); (m.box((math.cos(a) * 2.2, 0, 3.6 + math.sin(a) * 2.0), (.95, 1.0, .82), vary('#b5aeae', .08), rot=(0, 90 - math.degrees(a), 0), bevel=.07) if i != 5 else None)
[m.ball((s * 2.2 + rng.uniform(-.4, .4), -.5, rng.uniform(.6, 3.4)), .24, '#6f9a4c', scale=(1, .6, .8), n=6) for s in (1, -1) for _ in range(4)]

built = [m.build(ao=.55, ao_len=1.1, jitter=.02) for m in objs]
export('town'); save_blend('town')
if PREVIEW:
    x = 0
    pos = dict(house_a=(-9, 0), house_b=(-3.5, 1), house_c=(2.5, 0), hall=(3, 13), wall=(-9, 12), turret=(-14, 11), gate=(-9, 20), fountain=(9, 1), lamp=(6, -3), stall_red=(-2, -5), stall_blue=(2, -5), crate=(4.4, -4), barrel=(5.2, -4.4), bench=(12, -2), fence=(12, -4.5), signpost=(7.6, -4.4), board=(-6, -4.6), bridge=(15, 13), portal=(14, 3), pillar=(17.5, 2), pillar_broken=(17, -2), arch=(20, 6))
    for o in built: o.location = (*pos[o.name], 0)
    studio(1500, 900, (2.5, 4, 1.5), 48, yaw=-12, pitch=30, lens=50); shot(PREVIEW + '/town.png')
