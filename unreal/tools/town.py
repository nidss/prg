"""Goldport at the size of real people: storeys of three metres, doors one can walk through, windows set into the walls.

    Blender -b --factory-startup -P unreal/tools/town.py -- [picture folder]

Writes unreal/PriorSquad/Raw/town-golang.fbx. Fronts look to -y, the ground is z = 0, everything is in metres.
Borrows the way colours carry their material from unity/art/made.py and changes nothing there.
"""
import math, os, sys
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../unity/art'))
from made import *
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P') + 1] if '-P' in sys.argv else __file__))   # made.py has a HERE of its own
RAW = os.path.join(HERE, '../PriorSquad/Raw'); W = 1.6; KIT = os.environ.get('KIT', os.path.expanduser('~/Desktop/prg'))
kit.reset(); RND = np.random.default_rng(4)

STONE, STONE2, DARK, STEEL, GLASS, GLOW, SOIL = is_('#a39d92', 'stone'), is_('#857f76', 'stone'), is_('#33373d', 'metal'), is_('#8d949c', 'metal'), is_('#35495a', 'glass'), '#bfeaf2', is_('#4a3a2e', 'soil')
GLASS2, WARM, LEAF, LEAF2, CANVAS, WHITE = is_('#435a68', 'glass'), '#ffe2b0', is_('#3f6b2c', 'leaf'), is_('#8fb556', 'leaf'), is_('#e9e1d0', 'cloth'), is_('#ece7dc', 'plaster')
kit.SHINE[GLOW] = 1.; kit.SHINE[WARM] = 1.
wood = lambda c: is_(c, 'wood'); plaster = lambda c: is_(c, 'plaster'); roof = lambda c: is_(c, 'roof'); cloth = lambda c: is_(c, 'cloth')


# --- shapes ---------------------------------------------------------------------------------------------------
def face(m, pts, color, out=None):
    """One flat face; `out` is a direction it must look to."""
    vs = [m.bm.verts.new(p) for p in pts]; c = (*kit.rgb(color), 1)
    for v in vs: v[m.col] = c
    if out is not None:
        n = sum(((Vector(pts[i]) - Vector(pts[0])).cross(Vector(pts[i + 1]) - Vector(pts[0])) for i in range(1, len(pts) - 1)), Vector())
        if n.dot(Vector(out)) < 0: vs = vs[::-1]
    m.bm.faces.new(vs); stamp(m, vs, color); return vs
def body(m, low, high, color):
    """What stands between two outlines with the same number of corners."""
    mid = sum((Vector(p) for p in low + high), Vector()) / len(low + high)
    for q in [low, high] + [[low[i], low[(i + 1) % len(low)], high[(i + 1) % len(low)], high[i]] for i in range(len(low))]: face(m, q, color, sum((Vector(p) for p in q), Vector()) / len(q) - mid)
def bar(m, x, y, z, w, d, h, color, turn=0., bevel=0.):
    """A box standing on z."""
    if bevel: return m.box((x, y, z + h / 2), (w, d, h), color, rot=(0, 0, turn), bevel=bevel)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); q = [(x + u * w / 2 * c - v * d / 2 * s, y + u * w / 2 * s + v * d / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    body(m, [(*p, z) for p in q], [(*p, z + h) for p in q], color)
def beam(m, a, b, t, color, t2=None):
    """A square timber from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0))).normalized(); v = u.cross(d); t2 = t2 or t
    q = [u * i * t / 2 + v * j * t2 / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; body(m, [a + k for k in q], [b + k for k in q], color)
def rod(m, a, b, r, color, n=8):
    a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('Z', 'Y').to_euler(); m.cone(a, r, r, d.length, color, rot=tuple(math.degrees(v) for v in q), n=n // 2 if n > 9 else n, smooth=True)
def leaves(m, x, y, z, r, n=70, size=1.):
    c, t = kit.rgb(LEAF), kit.rgb(LEAF2)
    for _ in range(n):
        d = Vector(RND.normal(size=3)).normalized(); d.z = abs(d.z); p = Vector((x, y, z)) + d * r * RND.uniform(.4, 1); w = (d + Vector(RND.normal(size=3)) * .6).normalized(); l = RND.uniform(.09, .15) * size; e = w.cross(Vector((0, 0, 1)) + d * .3).normalized() * l * .36; k = min(1, .25 + .75 * d.z * RND.uniform(.6, 1.2))
        vs = [m.bm.verts.new(v) for v in (p, p + w * l * .5 + e, p + w * l, p + w * l * .5 - e)]; m.bm.faces.new(vs)
        for v in vs: v[m.col] = (*(c + (t - c) * k), 1); v[m.made] = (CLASS['leaf'] + 1, 0, 0)
def planter(m, x, y, z, w, d, h=.5, color=None, turn=0):
    bar(m, x, y, z, w, d, h, color or STONE, turn, bevel=.02); bar(m, x, y, z + h - .02, w - .1, d - .1, .04, SOIL, turn); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i in range(max(1, round(w / .4))):
        for j in range(max(1, round(d / .45))): u, v = -w / 2 + (i + .5) * w / max(1, round(w / .4)), -d / 2 + (j + .5) * d / max(1, round(d / .45)); leaves(m, x + u * c - v * s, y + u * s + v * c, z + h, RND.uniform(.2, .36), 46)


class Side:
    """One wall of a building. u runs to the right as one looks at it, z up, out towards the one who looks."""
    def __init__(s, m, cx, cy, w, d, k):
        a = k * math.pi / 2; s.m, s.deg = m, k * 90; s.t, s.n = Vector((math.cos(a), math.sin(a), 0)), Vector((math.sin(a), -math.cos(a), 0)); s.o = Vector((cx, cy, 0)) + s.n * ((d if k % 2 == 0 else w) / 2); s.w = w if k % 2 == 0 else d
    def at(s, u, z, out=0.): p = s.o + s.t * u + s.n * out; return (p.x, p.y, z)
    def bar(s, u, z, w, h, color, out=0., th=.08, bevel=0.): x, y, _ = s.at(u, 0, out + th / 2); bar(s.m, x, y, z, w, th, h, color, s.deg, bevel)
    def wall(s, z0, z1, color, holes=(), deep=.2, u0=None, u1=None, top=None):
        """The wall with holes (u, z, w, h) cut into it. `top` gives the height of a sloping edge."""
        u0, u1 = -s.w / 2 if u0 is None else u0, s.w / 2 if u1 is None else u1
        us = sorted({round(v, 4) for v in [u0, u1] + [q for u, z, w, h in holes for q in (u - w / 2, u + w / 2)]}); zs = sorted({round(v, 4) for v in [z0, z1] + [q for u, z, w, h in holes for q in (z, z + h)]})
        for a, b in zip(us, us[1:]):
            for c, d in zip(zs, zs[1:]):
                if not any(u - w / 2 < (a + b) / 2 < u + w / 2 and z < (c + d) / 2 < z + h for u, z, w, h in holes): face(s.m, [s.at(a, c), s.at(b, c), s.at(b, d), s.at(a, d)], color, s.n)
        for u, z, w, h in holes:
            a, b = u - w / 2, u + w / 2
            for p, q, o in (((a, z), (b, z), (0, 0, 1)), ((a, z + h), (b, z + h), (0, 0, -1)), ((a, z), (a, z + h), s.t), ((b, z), (b, z + h), -s.t)): face(s.m, [s.at(*p), s.at(*q), s.at(*q, -deep), s.at(*p, -deep)], color, o)
    def window(s, u, z, w, h, frame=DARK, cols=2, rows=1, sill=STONE, case=None, deep=.2):
        f = .07; face(s.m, [s.at(u - w / 2, z, -deep + .02), s.at(u + w / 2, z, -deep + .02), s.at(u + w / 2, z + h, -deep + .02), s.at(u - w / 2, z + h, -deep + .02)], GLASS if RND.random() < .6 else GLASS2, s.n)
        for a in (-1, 1): s.bar(u + a * (w / 2 - f / 2), z, f, h, frame, -deep + .02, .08)
        for a in (0, h - f): s.bar(u, z + a, w - 2 * f, f, frame, -deep + .02, .08)
        for i in range(1, cols): s.bar(u - w / 2 + w * i / cols, z + f, .05, h - 2 * f, frame, -deep + .02, .06)
        for i in range(1, rows): s.bar(u, z + h * i / rows, w - 2 * f, .05, frame, -deep + .02, .06)
        if sill: s.bar(u, z - .07, w + .24, .08, sill, -.02, .14)
        if case:
            for a in (-1, 1): s.bar(u + a * (w / 2 + .06), z, .12, h, case, 0, .035)
            s.bar(u, z + h, w + .36, .15, case, 0, .05)
    def door(s, u, z, w, h, color, frame=DARK, glass=False, deep=.2, canopy=None):
        s.window(u, z, w, h, frame, 1, 1, None, None, deep) if glass else s.bar(u, z, w, h, frame, -deep, .05)
        if not glass:
            s.bar(u, z + .02, w - .14, h - .1, color, -deep + .05, .04)
            for q in (.22, .95, 1.6): s.bar(u, z + q, w - .42, .5 if q > .5 else .6, color, -deep + .08, .025)
        s.bar(u + w / 2 - .2, z + .92, .04, .3 if glass else .16, STEEL, -deep + .1, .07); s.bar(u, z - .16, w + .6, .16, STONE, -.1, .75, .02)
        if canopy: s.bar(u, z + h + .22, w + .9, .1, canopy, 0, 1.05); [beam(s.m, s.at(u + a * (w / 2 + .3), z + h + .75), s.at(u + a * (w / 2 + .3), z + h + .3, .95), .035, DARK) for a in (-1, 1)]
        s.lamp(u + w / 2 + .38, z + 2.)
    def lamp(s, u, z): s.bar(u, z, .1, .3, DARK, 0, .06); s.bar(u, z + .05, .12, .2, WARM, .06, .1)
    def rail(s, u, z, w, out=0., color=DARK, h=1.05, glass=False):
        s.bar(u, z + h - .05, w, .05, color, out, .06)
        if glass: s.bar(u, z + .08, w - .1, h - .2, GLASS2, out + .02, .02)
        else:
            s.bar(u, z + .08, w, .04, color, out + .01, .04)
            for i in range(int(w / .13)): s.bar(u - w / 2 + (i + .5) * w / int(w / .13), z + .1, .022, h - .14, color, out + .02, .022)
        for i in range(int(w / 1.6) + 2): s.bar(u - w / 2 + .03 + (w - .06) * i / (int(w / 1.6) + 1), z, .06, h, color, out, .06)
    def balcony(s, u, z, w, d, floor, color=DARK, glass=False):
        s.bar(u, z - .18, w, .18, floor, 0, d, .02); s.rail(u, z, w, d - .08, color, glass=glass)
        for a in (-1, 1):
            q = Side.__new__(Side); q.m, q.deg, q.w = s.m, s.deg + a * 90, d; q.t, q.n = s.n * -a, s.t * a; q.o = Vector(s.at(u + a * (w / 2 - .08), 0, d / 2)); q.rail(0, z, d - .12, 0, color, glass=glass)
            beam(s.m, s.at(u + a * (w / 2 - .3), z - .9), s.at(u + a * (w / 2 - .3), z - .2, d * .75), .09, floor)


def gable(m, x0, x1, y0, y1, z, rise, color, wall, over=.55, along='y', trim=None, t=.16):
    """A pitched roof; the ridge runs along y or x. The triangles below it are closed with `wall`."""
    P = (lambda a, b, c: (a, b, c)) if along == 'y' else (lambda a, b, c: (b, a, c)); trim = trim or wood('#5c4433')
    if along != 'y': x0, x1, y0, y1 = y0, y1, x0, x1
    c, half = (x0 + x1) / 2, (x1 - x0) / 2; k = rise / half; e = over
    for y, o in ((y0, -1), (y1, 1)): face(m, [P(x0, y, z), P(x1, y, z), P(c, y, z + rise)], wall, P(0, o, 0))
    for s in (-1, 1):
        a, b = c + s * (half + e), c; za, zb = z - e * k, z + rise
        low = [P(a, y0 - e, za), P(a, y1 + e, za), P(b, y1 + e, zb), P(b, y0 - e, zb)]; body(m, low, [(p[0], p[1], p[2] + t * math.sqrt(1 + k * k)) for p in low], color)
        for i in range(1, 9): q = i / 9; xa, za2 = a + (b - a) * q, za + (zb - za) * q + t * math.sqrt(1 + k * k); beam(m, P(xa, y0 - e, za2), P(xa, y1 + e, za2), .035, color, .03)     # rows of tiles catch the light
        for y in (y0 - e, y1 + e): beam(m, P(a, y, za + .03), P(b, y, zb + .03), .06, trim, .26)
        for i in range(int((y1 - y0) / .7) + 1): y = y0 + (y1 - y0) * i / int((y1 - y0) / .7); beam(m, P(c + s * half, y, z - .08), P(a, y, za - .08), .08, trim, .12)
        rod(m, P(a + s * .07, y0 - e, za + .1), P(a + s * .07, y1 + e, za + .1), .075, STEEL, 8)
        rod(m, P(a + s * .07, y0 - e + .1, za + .1), P(c + s * (half + .06), y0 + .12, za - .35), .045, STEEL, 6); rod(m, P(c + s * (half + .06), y0 + .12, za - .35), P(c + s * (half + .06), y0 + .12, .15), .045, STEEL, 6)
    beam(m, P(c, y0 - e, z + rise + t + .06), P(c, y1 + e, z + rise + t + .06), .26, color, .12)
def chimney(m, x, y, z, h): bar(m, x, y, z, .62, .62, h, STONE2, bevel=.02); bar(m, x, y, z + h, .78, .78, .1, STONE, bevel=.02); [rod(m, (x + a, y, z + h + .08), (x + a, y, z + h + .36), .1, is_('#8a5a45', 'stone'), 8) for a in (-.15, .15)]
def solar(m, x, y, z, n, k=2):
    for i in range(n):
        for j in range(k):
            px, py = x + (i - (n - 1) / 2) * 1.08, y + j * 1.9; low = [(px - .5, py - .8, z + .25), (px + .5, py - .8, z + .25), (px + .5, py + .8, z + .95), (px - .5, py + .8, z + .95)]
            body(m, low, [(a, b - .02, c + .05) for a, b, c in low], DARK); face(m, [(a * 1. + (.04 if a < px else -.04), b - .03, c + .056) for a, b, c in low], GLASS, (0, -.4, 1)); [beam(m, (px + a, py + .75, z), (px + a, py + .75, z + .92), .04, STEEL) for a in (-.4, .4)]


# --- the houses: five windows wide, two or three storeys, no two pairs alike -----------------------------------------
def house_a(name, wall, timber, tiles, flip):
    """A town house with its gable to the street: stone foot, plaster below, boards above."""
    m = M(name); f = -1 if flip else 1; w, d = 9.6, 8.8; wall, timber, tiles, dark = plaster(wall), wood(timber), roof(tiles), wood('#4b382c')
    for k in range(4):
        s = Side(m, 0, 0, w, d, k); low, up = [], []
        if k == 0: low = [(-f * 2.9, 1.05, 1.5, 1.6, 'w'), (f * 2.9, 1.05, 1.5, 1.6, 'w'), (-f * .75, 1.05, 1.0, 1.6, 'w'), (f * 1.05, .32, 1.15, 2.25, 'd')]; up = [(-3., 4.35, 1.2, 1.55, 'w'), (3., 4.35, 1.2, 1.55, 'w'), (0, 3.62, 2.1, 2.3, 'g')]
        elif k == 2: low = [(-2.6, 1.05, 1.3, 1.5, 'w'), (2.6, 1.05, 1.3, 1.5, 'w'), (0, .32, 1., 2.2, 'd')]; up = [(-2.4, 4.35, 1.1, 1.5, 'w'), (2.4, 4.35, 1.1, 1.5, 'w')]
        else: low = [(-2.4, 1.05, 1.1, 1.5, 'w'), (1.6, 1.05, 1.1, 1.5, 'w')]; up = [(-2.2, 4.35, 1.1, 1.45, 'w'), (.2, 4.35, 1.1, 1.45, 'w'), (2.6, 4.35, 1.1, 1.45, 'w')]
        cut = lambda q: [a[:4] for a in q]
        s.wall(0, 3.35, wall, cut(low)); s.wall(3.35, 6.5, timber, cut(up))
        for u, z, a, h, t in low + up:
            if t == 'w': s.window(u, z, a, h, cols=2 if a > 1.05 else 1, rows=2, case=dark if z > 3 else None)
            elif t == 'd': s.door(u, z, a, h, wood('#6d4a33'), canopy=dark if k == 0 else None)
            else: s.window(u, z, a, h, cols=3, rows=1, sill=None, case=dark)
        doors = [(u - a / 2, u + a / 2) for u, z, a, h, t in low if t == 'd']; q = -s.w / 2 - .06
        for a, b in doors + [(s.w / 2 + .06, 0)]: s.bar((q + a) / 2, 0, a - q, .5, STONE, 0, .07, .02); q = b
        s.bar(0, 3.25, s.w + .16, .2, dark, 0, .09); s.bar(0, 6.34, s.w + .1, .16, dark, 0, .06)
        for a in (-1, 1): s.bar(a * (s.w / 2 - .07), 3.45, .2, 2.95, dark, 0, .05)
        if k == 0:
            s.balcony(0, 3.62, 3.4, 1.15, dark); s.wall(6.5, 6.5, timber)
            for i in range(-7, 8): u = i * .58; h = (1 - abs(u) / 4.8) * 4.2; s.bar(u, 6.5, .05, max(.05, h - .1), dark, 0, .025)
            s.bar(0, 7.35, 1.35, 1.35, dark, 0, .06); s.bar(0, 7.45, 1.15, 1.15, GLASS, .05, .025); s.bar(0, 7.45, .05, 1.15, dark, .06, .04); s.bar(0, 8., 1.15, .05, dark, .06, .04)
            planter(m, *s.at(-f * 2.9, 0, .5)[:2], 0, 1.7, .5, .42, dark)
    gable(m, -w / 2, w / 2, -d / 2, d / 2, 6.5, 4.2, tiles, timber, trim=dark); chimney(m, f * 2.6, 1.6, 7.6, 3.)
    return m
def house_b(name, wall, timber, flip):
    """Three storeys with a flat roof, a boarded bay with balconies, and a terrace on top."""
    m = M(name); f = -1 if flip else 1; w, d, H = 9.6, 8.8, 9.9; wall, timber, dark = plaster(wall), wood(timber), wood('#4b382c')
    for k in range(4):
        s = Side(m, 0, 0, w, d, k); hole = []
        for i in range(3):
            z = [.95, 4.15, 7.35][i]
            if k == 0: hole += [(-f * 3.2, z, 1.5, 1.75, 2, 2)] + ([(-f * .9, z, 1.5, 1.75, 2, 2)] if i else [(-f * .9, .32, 1.2, 2.3, 'd', 0)])
            elif k == 2: hole += [(-2.9, z, 1.4, 1.5, 2, 2), (0, z, 1.0, 1.5, 1, 2), (2.9, z, 1.4, 1.5, 2, 2)]
            else: hole += [(-2.5, z, 1.1, 1.6, 1, 2), (.3, z, 1.1, 1.6, 1, 2), (2.8, z, 1.1, 1.6, 1, 2)]
        s.wall(0, H, wall, [q[:4] for q in hole])
        for u, z, a, h, c, r in hole: s.door(u, z, a, h, wood('#3e5560'), canopy=DARK) if c == 'd' else s.window(u, z, a, h, cols=c, rows=r)
        doors = [(u - a / 2, u + a / 2) for u, z, a, h, c, r in hole if c == 'd']; q = -s.w / 2 - .06
        for a, b in doors + [(s.w / 2 + .06, 0)]: s.bar((q + a) / 2, 0, a - q, .55, STONE2, 0, .07, .02); q = b
        for z in (3.3, 6.5): s.bar(0, z, s.w + .08, .12, STONE, 0, .05)
        s.bar(0, H - .1, s.w + .3, .28, STONE, 0, .15, .02); s.rail(0, H + .18, s.w - .1, -.12)
    bay = (f * 2.75, -d / 2 - .55, 3.5, 1.5)   # the boarded bay
    for k in (0, 1, 3):
        s = Side(m, *bay, k)
        if k == 0:
            s.wall(.1, H + .6, timber, [(0, [.35, 3.6, 6.8][i], 2.7, 2.35 if i else 2.5) for i in range(3)])
            for i in range(3): s.window(0, [.35, 3.6, 6.8][i], 2.7, 2.35 if i else 2.5, cols=3, sill=None)
            for z in (3.6, 6.8): s.balcony(0, z, 3.5, 1.1, dark, glass=True)
            for i in range(8): u = (-1 if i < 4 else 1) * (1.42 + .1 * (i % 4)); s.bar(u, .1, .04, H + .5, dark, 0, .03)
        else: s.wall(.1, H + .6, timber)
        s.bar(0, H + .6, s.w + .12, .12, dark, -.02, .1)
    bar(m, bay[0], bay[1], H + .5, 3.4, 1.5, .1, STONE2); bar(m, 0, 0, H - .1, w - .1, d - .1, .16, STONE2)
    bar(m, -f * 2.8, 2.2, H + .06, 3., 3.2, 2.5, wall); bar(m, -f * 2.8, 2.2, H + 2.56, 3.5, 3.7, .14, dark); s = Side(m, -f * 2.8, 2.2, 3., 3.2, 0); s.door(0, H + .1, .95, 2.1, wood('#3e5560'))
    solar(m, f * 2.2, 1., H + .06, 3)
    for x in (-3.9, -.6): [bar(m, f * x, y, H + .06, .1, .1, 2.3, dark) for y in (-3.8, -1.)]
    for i in range(8): bar(m, -f * 2.25, -3.9 + i * .42, H + 2.36, 3.7, .06, .12, dark)
    planter(m, -f * 2.3, -3.75, H + .06, 2.6, .45, .45, dark); planter(m, -f * 3.2, -d / 2 - .4, 0, 1.9, .5, .45, STONE2)
    return m
def house_c(name, wall, timber, tiles, awning, flip):
    """A shop: glass and an awning below, the flat above set back behind a terrace, one long slope of roof."""
    m = M(name); f = -1 if flip else 1; w, d = 10.4, 8.8; wall, timber, tiles, dark, awning = plaster(wall), wood(timber), roof(tiles), wood('#4b382c'), cloth(awning)
    for k in range(4):
        s = Side(m, 0, 0, w, d, k)
        if k == 0: holes = [(-f * 2.75, .5, 3.9, 2.45), (f * 3.1, .5, 2.9, 2.45), (f * .45, .32, 1.5, 2.45)]
        elif k == 2: holes = [(-3., 1.1, 1.3, 1.4), (3., 1.1, 1.3, 1.4), (0, .32, 1., 2.2)]
        else: holes = [(-2.4, 1.1, 1.1, 1.4), (1.8, 1.1, 1.1, 1.4)]
        s.wall(0, 3.6, wall, holes)
        for i, (u, z, a, h) in enumerate(holes): s.door(u, z, a, h, dark, glass=k == 0) if z < .4 else s.window(u, z, a, h, cols=4 if a > 3 else 3 if a > 2 else 2, rows=1 if k == 0 else 2)
        doors = [(u - a / 2, u + a / 2) for u, z, a, h in holes if z < .4]; q = -s.w / 2 - .06
        for a, b in doors + [(s.w / 2 + .06, 0)]: s.bar((q + a) / 2, 0, a - q, .42, STONE2, 0, .07, .02); q = b
        s.bar(0, 3.55, s.w + .24, .3, dark, 0, .12, .02)
        if k == 0:
            n = 26; run = 9.6
            for i in range(n):   # a striped awning that sags a little
                a, b = -run / 2 + run * i / n, -run / 2 + run * (i + 1) / n; c = awning if i % 2 else CANVAS
                for p, q in (((.05, 3.42), (.75, 3.2)), ((.75, 3.2), (1.45, 2.88)), ((1.45, 2.88), (1.47, 2.62))): face(m, [s.at(a, p[1], p[0]), s.at(b, p[1], p[0]), s.at(b, q[1], q[0]), s.at(a, q[1], q[0])], c, tuple(s.n + Vector((0, 0, .8))))
            for u in (-run / 2, 0, run / 2): beam(m, s.at(u, 2.7, .02), s.at(u, 2.86, 1.42), .035, DARK)
    # upstairs, set back to the side
    uw, ud, ux, uy = 6.6, 6.8, -f * 1.9, 1.
    for k in range(4):
        s = Side(m, ux, uy, uw, ud, k); lift = 1.7; holes = {0: [(-1.5, 4.0, 2.2, 2.3), (1.7, 4.8, 1.4, 1.5)], 1: [(-1.6, 4.8, 1.2, 1.4), (1.4, 4.8, 1.2, 1.4)], 2: [(-1.6, 4.8, 1.2, 1.3), (1.5, 4.8, 1.2, 1.3)], 3: [(-1.4, 4.8, 1.2, 1.4), (1.6, 4.8, 1.2, 1.4)]}[k]
        s.wall(3.6, 6.9, timber, holes); [s.window(*q, cols=3 if q[2] > 2 else 2, rows=1 if q[2] > 2 else 2, case=dark, sill=None if q[2] > 2 else STONE) for q in holes]
        for a in (-1, 1): s.bar(a * (s.w / 2 - .06), 3.6, .18, 3.3, dark, 0, .05)
        q = s.w / 2; high = {0: (0, 0), 2: (lift, lift), 1: (0, lift), 3: (lift, 0)}[k]
        if any(high): face(m, [s.at(-q, 6.9), s.at(q, 6.9)] + ([s.at(q, 6.9 + high[1])] if high[1] else []) + ([s.at(-q, 6.9 + high[0])] if high[0] else []), timber, s.n)
    e = .6; y0, y1 = uy - ud / 2 - e, uy + ud / 2 + e; k = 1.7 / ud; z0, z1 = 6.9 - e * k, 6.9 + 1.7 + e * k; low = [(ux - uw / 2 - e, y0, z0), (ux + uw / 2 + e, y0, z0), (ux + uw / 2 + e, y1, z1), (ux - uw / 2 - e, y1, z1)]
    body(m, low, [(a, b, c + .2) for a, b, c in low], tiles); [beam(m, (low[0][0], y0 + (y1 - y0) * i / 12, z0 + (z1 - z0) * i / 12 + .2), (low[1][0], y0 + (y1 - y0) * i / 12, z0 + (z1 - z0) * i / 12 + .2), .035, tiles, .03) for i in range(1, 12)]
    beam(m, (low[0][0], y0 - .03, z0 + .1), (low[1][0], y0 - .03, z0 + .1), .06, dark, .26); rod(m, (low[0][0], y0 - .12, z0 + .05), (low[1][0], y0 - .12, z0 + .05), .075, STEEL)
    for i in range(10): x = ux - uw / 2 + uw * i / 9; beam(m, (x, uy - ud / 2, 6.82), (x, y0, z0 - .07), .08, dark, .12)
    bar(m, 0, 0, 3.6, w - .02, d - .02, .26, STONE2)
    for k in range(4): s = Side(m, 0, 0, w, d, k); s.rail(0, 3.86, s.w - .1, -.1)
    planter(m, f * 3.6, -3.7, 3.86, 2.4, .5, .5, dark); planter(m, f * 4.6, .8, 3.86, .5, 3.4, .5, dark); solar(m, f * 3.3, 1.4, 3.86, 2, 1); chimney(m, ux - f * 2., uy + 1.8, 7.6, 1.9)
    for x in (-4.4, 4.4): planter(m, f * x, -d / 2 - .45, 0, 1.2, .5, .5, STONE)
    return m


# --- the academy ------------------------------------------------------------------------------------------------
def hall():
    m = M('hall'); w, d = 23., 14.5; wall, timber, dark = plaster('#dfd8c9'), wood('#8b6445'), wood('#4b382c')
    for i in range(5): bar(m, 0, -1.2, .16 * i, w + 5 - i * .8, d + 5.2 - i * .8, .165, STONE, bevel=.02)
    z0 = .8; cy = 1.0
    for k in range(4):
        s = Side(m, 0, cy, w, d, k); n = 7 if k % 2 == 0 else 4; a = s.w / n
        if k == 0: holes = [((i - 3) * a, z0 + .02, a - .7, 6.) for i in range(7)]
        else: holes = [((i - (n - 1) / 2) * a, z0 + .9, 1.9, 4.6) for i in range(n)]
        s.wall(z0, 8.6, wall, holes, deep=.35)
        for u, z, b, h in holes: s.window(u, z, b, h, cols=2 if k else 3, rows=3, deep=.35, sill=None if k == 0 else STONE)
        if k == 0: s.bar(0, z0, 2.6, 3., DARK, -.3, .2); [s.bar(q * .62, z0 + .08, 1.1, 2.75, dark, -.1, .06) for q in (-1, 1)]; [s.bar(q * .14, z0 + 1., .05, .7, STEEL, -.04, .08) for q in (-1, 1)]
        for i in range(n + 1): s.bar((i - n / 2) * a, z0, .55, 7.6, STONE, 0, .18, .02)
        s.bar(0, z0, s.w + .3, .6, STONE2, 0, .24, .02); s.bar(0, 8.3, s.w + .5, .5, STONE, 0, .3, .03)
    # the porch
    for i in range(8): x = (i - 3.5) * 3.1; m.cone((x, -8.3, z0), .52, .52, .22, STONE, n=14); m.cone((x, -8.3, z0 + .2), .38, .32, 6.7, WHITE, n=14); m.cone((x, -8.3, z0 + 6.85), .33, .5, .3, STONE, n=14)
    bar(m, 0, -7.4, 7.95, w + 1.6, 3.6, .7, STONE, bevel=.04); bar(m, 0, -7.4, 7.86, w + 1., 3.1, .1, timber); bar(m, 0, -7.4, 8.65, w + 2.1, 4.1, .22, STONE, bevel=.03)
    for i in range(24): bar(m, (i - 11.5) * 1., -7.4, 7.74, .12, 3.1, .13, dark)
    s = Side(m, 0, -7.4, w + 1.6, 3.6, 0); s.bar(0, 8.12, 9.4, .06, GLOW, .02, .03)
    # upper storey, drum and dome
    for k in range(4):
        s = Side(m, 0, cy + .4, 17., 10.5, k); n = 6 if k % 2 == 0 else 4; a = s.w / n; holes = [((i - (n - 1) / 2) * a, 9.7, a - 1., 1.9) for i in range(n)]; s.wall(8.6, 12.4, timber, holes); [s.window(*q, cols=2, sill=None, case=dark) for q in holes]; s.bar(0, 12.3, s.w + .7, .3, STONE, 0, .4, .03); s.rail(0, 12.6, s.w, -.1)
    bar(m, 0, cy, 8.55, w - .1, d - .1, .2, STONE2); bar(m, 0, cy + .4, 12.4, 16.8, 10.3, .15, STONE2)
    for x in (-1, 1): planter(m, x * 9.7, cy - 5.6, 8.75, 2.6, .8, .6, dark); solar(m, x * 6.3, cy + 1., 12.5, 3, 2)
    m.cone((0, cy + .4, 12.5), 4., 4., 1.9, WHITE, n=24); m.cone((0, cy + .4, 14.35), 4.3, 4.3, .28, STONE, n=24)
    for i in range(16): a = i / 16 * 2 * math.pi; x, y = math.cos(a) * 3.98, cy + .4 + math.sin(a) * 3.98; bar(m, x, y, 12.85, .1, .8, 1.15, GLASS, math.degrees(a)); bar(m, math.cos(a + .196) * 4., cy + .4 + math.sin(a + .196) * 4., 12.5, .22, .22, 1.9, STONE, math.degrees(a + .196))
    vs = m.ball((0, cy + .4, 14.6), 3.9, is_('#3f5964', 'metal'), scale=(1, 1, .82), n=22); bmesh.ops.delete(m.bm, geom=[v for v in vs if v.is_valid and v.co.z < 14.5], context='VERTS')
    for i in range(12):
        a = i / 12 * math.pi * 2; p = [(math.cos(a) * 3.94 * math.cos(q), cy + .4 + math.sin(a) * 3.94 * math.cos(q), 14.6 + 3.24 * math.sin(q)) for q in (0, .3, .6, .9, 1.2, 1.5)]; [beam(m, u, v, .07, STEEL) for u, v in zip(p, p[1:])]
    m.cone((0, cy + .4, 17.7), .5, .4, .7, STONE, n=10); rod(m, (0, cy + .4, 18.3), (0, cy + .4, 20.4), .05, STEEL); m.ball((0, cy + .4, 20.5), .2, GLOW, n=8)
    return m


# --- wall, towers, gate --------------------------------------------------------------------------------------------
def battlement(m, x0, x1, y, z, d=.4, h=.75):
    n = max(1, round((x1 - x0) / 1.6))
    for i in range(n): bar(m, x0 + (i + .5) * (x1 - x0) / n, y, z, (x1 - x0) / n * .58, d, h, STONE, bevel=.03); bar(m, x0 + (i + .5) * (x1 - x0) / n, y, z + h, (x1 - x0) / n * .66, d + .1, .1, STONE2, bevel=.02)
def wall():
    m = M('wall'); L = 8 * W; wall, dark = plaster('#d9d2c3'), wood('#4b382c')
    bar(m, 0, 0, 0, L + .05, 1.7, 1.3, STONE2, bevel=.04); bar(m, 0, 0, 1.3, L, 1.3, 3.1, wall); bar(m, 0, 0, 4.4, L, 1.75, .25, STONE, bevel=.03)
    for y in (-.7, .7): battlement(m, -L / 2, L / 2, y, 4.65, .32)
    for x in (-L / 2, 0): bar(m, x, 0, 0, 1.1, 2.1, 4.4, STONE, bevel=.05); bar(m, x, 0, 4.4, 1.3, 2.3, .28, STONE2, bevel=.03)
    for x in (-L / 4, L / 4):
        for k in (0, 2): s = Side(m, x, 0, 1, 1.3, k); s.bar(0, 2.2, .9, 1.5, STONE, 0, .05); s.bar(0, 2.3, .22, 1.3, DARK, .04, .03); s.lamp(1.6, 2.4)
    return m
def turret(name='turret', r=2.3, h=7.4):
    m = M(name); wall, dark, tiles = plaster('#d9d2c3'), wood('#4b382c'), roof('#59636d')
    m.cone((0, 0, 0), r + .3, r + .1, 1.6, STONE2, n=20); m.cone((0, 0, 1.6), r, r * .96, h - 1.6, wall, n=20); m.cone((0, 0, h - .3), r, r + .5, .5, STONE, n=20); m.cone((0, 0, h + .2), r + .5, r + .5, 1., STONE, n=20)
    for i in range(12): a = i / 12 * 2 * math.pi; bar(m, math.cos(a) * (r + .3), math.sin(a) * (r + .3), h + 1.2, .42, .62, .7, STONE, math.degrees(a), .03)
    for i in range(8): a = i / 8 * 2 * math.pi; bar(m, math.cos(a) * (r - .5), math.sin(a) * (r - .5), h + 1., .16, .16, 2.4, dark, math.degrees(a))
    m.cone((0, 0, h + 3.3), r + .65, .05, 3.1, tiles, n=20); m.cone((0, 0, h + 3.2), r + .68, r + .68, .12, dark, n=20); rod(m, (0, 0, h + 6.2), (0, 0, h + 7.3), .04, STEEL)
    for i in range(4): a = i / 4 * 2 * math.pi + .4; bar(m, math.cos(a) * (r - .03), math.sin(a) * (r - .03), 3.6, .12, .5, 1.5, STONE, math.degrees(a)); bar(m, math.cos(a) * (r + .02), math.sin(a) * (r + .02), 3.75, .1, .22, 1.2, GLASS, math.degrees(a))
    return m
def gate():
    m = M('gate'); wall, dark, tiles = plaster('#d9d2c3'), wood('#4b382c'), roof('#59636d'); x1 = 6.1
    for x in (-1, 1):
        cx = x * x1; bar(m, cx, 0, 0, 4.6, 4.6, 1.7, STONE2, bevel=.05)
        for k in range(4):
            s = Side(m, cx, 0, 4.2, 4.2, k); holes = [(0, 4.2, .7, 1.7), (-.95, 9.1, .9, 1.4), (.95, 9.1, .9, 1.4)]; s.wall(1.7, 11.2, wall, holes); [s.window(*q, cols=1, rows=2) for q in holes]
            for a in (-1, 1): s.bar(a * 1.95, 1.7, .45, 9.5, STONE, 0, .07, .02)
            s.bar(0, 8.2, 4.4, .25, STONE, 0, .14, .02); s.bar(0, 11.05, 4.7, .3, STONE, 0, .28, .03); s.lamp(1.3, 2.9)
        q = [(cx - 2.8, -2.8, 11.3), (cx + 2.8, -2.8, 11.3), (cx + 2.8, 2.8, 11.3), (cx - 2.8, 2.8, 11.3)]; [face(m, [q[i], q[(i + 1) % 4], (cx, 0, 14.9)], tiles, Vector(q[i]) + Vector(q[(i + 1) % 4]) - Vector((2 * cx, 0, 20))) for i in range(4)]; bar(m, cx, 0, 11.2, 5.62, 5.62, .14, dark); rod(m, (cx, 0, 14.8), (cx, 0, 16.2), .05, STEEL)
        # a banner on each tower
        s = Side(m, cx, 0, 4.2, 4.2, 0); s.bar(0, 7.9, 1.7, .08, DARK, .1, .08); c = cloth('#35606e')
        for a, b in ((7.9, 6.9), (6.9, 5.9)): face(m, [s.at(-.7, b, .16), s.at(.7, b, .16), s.at(.7, a, .16), s.at(-.7, a, .16)], c, s.n)
        face(m, [s.at(-.7, 5.9, .16), s.at(0, 5.45, .16), s.at(.7, 5.9, .16)], c, s.n); s.bar(0, 6.5, .5, .5, cloth('#d8c79a'), .165, .01)
    # the arch between them, and the room above it
    n, r, zc = 14, 4., 3.4
    for y, o in ((-1.5, -1), (1.5, 1)):
        for i in range(n):
            a, b = math.pi * i / n, math.pi * (i + 1) / n; p, q = (math.cos(a) * r, y, zc + math.sin(a) * r * .8), (math.cos(b) * r, y, zc + math.sin(b) * r * .8); face(m, [p, q, (q[0], y, 8.2), (p[0], y, 8.2)], wall, (0, o, 0))
            c = lambda t, e: (math.cos(t) * (r + e), zc + math.sin(t) * (r + e) * .8); u = [(*c(a + .012, 0),), (*c(b - .012, 0),), (*c(b - .012, .55),), (*c(a + .012, .55),)]; body(m, [(g[0], y, g[1]) for g in u], [(g[0], y + o * .1, g[1]) for g in u], STONE)
    for i in range(n): a, b = math.pi * i / n, math.pi * (i + 1) / n; face(m, [(math.cos(a) * r, -1.5, zc + math.sin(a) * r * .8), (math.cos(b) * r, -1.5, zc + math.sin(b) * r * .8), (math.cos(b) * r, 1.5, zc + math.sin(b) * r * .8), (math.cos(a) * r, 1.5, zc + math.sin(a) * r * .8)], STONE2, (-math.cos(a), 0, -math.sin(a)))
    bar(m, 0, 0, 8.1, 8.2, 3.6, .3, STONE, bevel=.03); [battlement(m, -4.05, 4.05, y, 8.4, .32) for y in (-1.6, 1.6)]
    for y, turn in ((-1.62, 0), (1.62, 180)):
        bar(m, 0, y, 7.0, 5.4, .1, .95, dark); cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'GOLDPORT'; cu.size = .78; cu.extrude = .03; cu.align_x = 'CENTER'; cu.resolution_u = 3; o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); me = o.to_mesh(); s = -1 if turn == 0 else 1
        for p in me.polygons: face(m, [(-s * me.vertices[i].co.x, y + s * (.06 + me.vertices[i].co.z), 7.2 + me.vertices[i].co.y) for i in p.vertices], is_('#d8c79a', 'metal'), (-s * p.normal.x, s * p.normal.z, p.normal.y))
        bpy.data.objects.remove(o)
    return m


# --- street furniture ---------------------------------------------------------------------------------------------------
def small():
    out = []; dark, plank = wood('#4b382c'), wood('#8f6a48')
    m = M('lamp'); m.cone((0, 0, 0), .19, .13, .5, DARK, n=10); m.cone((0, 0, .5), .07, .05, 3.7, DARK, n=8); beam(m, (0, 0, 4.15), (.75, 0, 4.4), .05, DARK); bar(m, .8, 0, 4.24, .5, .28, .1, DARK, bevel=.02); bar(m, .8, 0, 4.2, .4, .2, .04, WARM); out.append(m)
    m = M('bench')
    for i in range(4): bar(m, 0, -.21 + i * .14, .43, 2., .11, .045, plank, bevel=.01)
    for i in range(3): beam(m, (-1., .3 + i * .035, .58 + i * .15), (1., .3 + i * .035, .58 + i * .15), .11, plank, .035)
    for x in (-.75, .75): bar(m, x, 0, 0, .07, .5, .43, DARK, bevel=.01); beam(m, (x, .24, .4), (x, .39, .98), .06, DARK)
    out.append(m)
    m = M('fence'); L = 2.12 * W
    for x in (-L / 2, 0, L / 2): bar(m, x, 0, -.3, .13, .13, 1.45, plank, bevel=.015)
    for z in (.38, .92): beam(m, (-L / 2 - .1, -.08, z), (L / 2 + .1, -.08, z), .045, plank, .15)
    out.append(m)
    m = M('crate')
    bar(m, 0, 0, .02, .76, .76, .72, plank, bevel=.01)
    for x in (-1, 1):
        for y in (-1, 1): bar(m, x * .36, y * .36, 0, .1, .1, .78, dark)
    for k in range(4): s = Side(m, 0, 0, .78, .78, k); s.bar(0, .0, .74, .1, dark, 0, .025); s.bar(0, .67, .74, .1, dark, 0, .025); beam(m, s.at(-.3, .1, .01), s.at(.3, .67, .01), .09, dark, .02)
    out.append(m)
    m = M('barrel'); q = [(.27, 0), (.33, .22), (.355, .47), (.33, .72), (.27, .94)]
    for a, b in zip(q, q[1:]): m.cone((0, 0, a[1]), a[0], b[0], b[1] - a[1], plank, n=11)
    for z, r in ((.12, .315), (.32, .352), (.6, .352), (.8, .315)): m.cone((0, 0, z), r, r, .055, DARK, n=11)
    out.append(m)
    m = M('signpost'); bar(m, 0, 0, -.2, .13, .13, 3.1, dark, bevel=.015)
    for z, s in ((2.4, 1), (1.95, -1)):
        q = [(-s * .35, z), (s * .95, z), (s * 1.2, z + .16), (s * .95, z + .32), (-s * .35, z + .32)]; body(m, [(x, -.075, h) for x, h in q], [(x, -.13, h) for x, h in q], plank); beam(m, (s * .0, -.14, z + .16), (s * .75, -.14, z + .16), .05, GLOW if s > 0 else is_('#d8c79a', 'plain'), .02)
    out.append(m)
    m = M('board'); [bar(m, x, 0, 0, .12, .12, 2.5, dark, bevel=.015) for x in (-1.15, 1.15)]; bar(m, 0, 0, .95, 2.3, .07, 1.35, plank); body(m, [(-1.45, -.4, 2.5), (1.45, -.4, 2.5), (1.45, .4, 2.5), (-1.45, .4, 2.5)], [(-1.45, -.03, 2.82), (1.45, -.03, 2.82), (1.45, .03, 2.82), (-1.45, .03, 2.82)], roof('#59636d'))
    for i, (x, z, w, h) in enumerate(((-.75, 1.5, .5, .65), (-.1, 1.35, .55, .8), (.6, 1.6, .55, .5), (.62, 1.1, .4, .4), (-.72, 1.08, .4, .34))): bar(m, x, -.045, z, w, .012, h, is_(('#e8dfc8', '#d9e2dc', '#e6d3b8')[i % 3], 'cloth')); [bar(m, x, -.055, z + h - .12 - q * .09, w * .72, .006, .025, DARK) for q in range(int(h / .13) - 1)]
    out.append(m)
    m = M('screen'); [bar(m, x, 0, 0, .22, .22, 2.6, DARK, bevel=.03) for x in (-1.5, 1.5)]; bar(m, 0, 0, 0, 4.2, .9, .35, STONE, bevel=.03); bar(m, 0, 0, 2.4, 5., .28, 2.9, DARK, bevel=.05); bar(m, 0, -.145, 2.52, 4.76, .02, 2.66, is_('#141c26', 'glass')); a, b = GLOW, WARM   # a small network
    layers = [[(-1.7, z) for z in (3.1, 3.85, 4.6)], [(0, z) for z in (2.85, 3.5, 4.2, 4.85)], [(1.7, z) for z in (3.45, 4.25)]]
    for p, q in zip(layers, layers[1:]): [beam(m, (*u[:1], -.165, u[1]), (*v[:1], -.165, v[1]), .025, STEEL, .01) for u in p for v in q]
    for i, p in enumerate(layers): [m.cone((x, -.16, z), .13, .13, .03, (a, b, a)[i], rot=(90, 0, 0), n=8) for x, z in p]
    out.append(m)
    for name, c in (('stall_red', '#a5493f'), ('stall_blue', '#46708a')):
        m = M(name); c = cloth(c); w, d = 3.6, 2.3
        for x in (-1, 1): bar(m, x * (w / 2 - .06), -d / 2 + .06, 0, .1, .1, 2.45, dark); bar(m, x * (w / 2 - .06), d / 2 - .06, 0, .1, .1, 2.95, dark)
        n = 12; y0, y1 = -d / 2 - .5, d / 2 + .15
        for i in range(n):
            a, b = -w / 2 - .15 + (w + .3) * i / n, -w / 2 - .15 + (w + .3) * (i + 1) / n; q = c if i % 2 else CANVAS
            for (ya, za), (yb, zb) in (((y1, 3.), (0, 2.68)), ((0, 2.68), (y0, 2.3)), ((y0, 2.3), (y0 - .02, 2.02))): face(m, [(a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb)], q, (0, -.4, 1))
        bar(m, 0, -d / 2 + .35, 0, w - .2, .75, .92, plank, bevel=.015); bar(m, 0, -d / 2 + .33, .92, w - .05, .92, .06, dark, bevel=.015); bar(m, 0, d / 2 - .3, .2, w - .3, .4, 1.7, plank)
        fruit = ['#b5432f', '#d99a3a', '#7f9d3f', '#8a5b8f'] if name == 'stall_red' else ['#58788c', '#c9b27a', '#6f8f86', '#a8644a']
        for i in range(4):
            x = -1.25 + i * .83; bar(m, x, -d / 2 + .3, .98, .74, .6, .16, plank); f = is_(fruit[i], 'plain')
            if name == 'stall_red': [m.ball((x - .24 + u * .16, -d / 2 + .1 + v * .14, 1.17 + RND.uniform(0, .05)), .085, f, n=5) for u in range(4) for v in range(4)]
            else: [bar(m, x - .22 + u * .22, -d / 2 + .3, 1.1, .14, .3, RND.uniform(.16, .34), f, bevel=.02) for u in range(3)]
        for z in (.75, 1.3): bar(m, 0, d / 2 - .42, z, w - .35, .3, .04, dark); [m.cone((-1.3 + i * .37, d / 2 - .45, z + .04), .09, .07, .26, is_(fruit[(i + int(z)) % 4], 'glass'), n=6) for i in range(8)]
        out.append(m)
    m = M('cafe')   # a table with two chairs under a sunshade
    m.cone((0, 0, 0), .26, .24, .04, DARK, n=9); m.cone((0, 0, .04), .035, .035, .68, DARK, n=6); m.cone((0, 0, .72), .42, .42, .035, plank, n=12); rod(m, (0, 0, .7), (0, 0, 2.6), .025, STEEL); q = 8
    for i in range(q): a, b = i / q * 2 * math.pi, (i + 1) / q * 2 * math.pi; face(m, [(math.cos(a) * 1.35, math.sin(a) * 1.35, 2.2), (math.cos(b) * 1.35, math.sin(b) * 1.35, 2.2), (0, 0, 2.65)], CANVAS if i % 2 else cloth('#5f7f78'), (0, 0, 1))
    for s in (-1, 1): bar(m, s * .78, 0, .43, .42, .42, .035, plank, bevel=.01); [bar(m, s * .78 + a, b, 0, .03, .03, .43, DARK) for a in (-.18, .18) for b in (-.18, .18)]; [bar(m, s * .97, b, .45, .03, .03, .45, DARK) for b in (-.18, .18)]; bar(m, s * .97, 0, .7, .03, .4, .18, plank)
    out.append(m)
    m = M('tub'); m.cone((0, 0, 0), .62, .8, .62, STONE, n=10); m.cone((0, 0, .6), .8, .8, .08, STONE2, n=10); m.cone((0, 0, .64), .7, .7, .06, SOIL, n=10); [leaves(m, math.cos(a) * .42, math.sin(a) * .42, .7, .38, 60) for a in np.linspace(0, 5.3, 6)]; leaves(m, 0, 0, .85, .5, 90); out.append(m)
    m = M('bollard'); m.cone((0, 0, 0), .11, .09, .85, STONE2, n=8); m.cone((0, 0, .85), .09, .09, .05, GLOW, n=8); m.cone((0, 0, .9), .1, .08, .05, STONE2, n=8); out.append(m)
    return out


def keep():
    """Monuments that only had to grow: brought over from the Unity version."""
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '../../unity/game/Assets/Models/town-golang.fbx')); out = []
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        if o.name not in ('portal', 'pad', 'fountain', 'spin', 'flyer', 'arch', 'pillar', 'pillar_broken', 'bridge'): bpy.data.objects.remove(o); continue
        k = .8 if o.name == 'flyer' else W; o.data.transform(Matrix.Scale(k, 4) @ o.matrix_world); o.matrix_world = Matrix.Identity(4); out.append(o)
    return out


if __name__ == '__main__':
    obs = keep(); made_ = [house_a('house_a', '#ddd2bd', '#8b6445', '#5b646c', 0), house_a('house_a2', '#b9bda9', '#6f5442', '#8a5644', 1), house_b('house_b', '#dcd5c8', '#94694a', 0), house_b('house_b2', '#c9a68c', '#6b5140', 1),
        house_c('house_c', '#d6cebf', '#7d5a42', '#5b646c', '#5f8078', 0), house_c('house_c2', '#c2c8c4', '#9a7050', '#8a5644', '#a8603f', 1), hall(), wall(), turret(), gate()]
    for m in made_ + small():
        big = m in made_; q = len(m.bm.verts); obs.append(build(m, detail=1.7 if big else None, reach=1.6 if big else .5, deep=.3 if big else .5, jitter=.035, sharp=35))
    print(' '.join(f'{o.name}:{tris(o)}' for o in obs))
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(RAW, 'town-golang.fbx'), use_selection=True, object_types={'MESH'}, colors_type='SRGB', bake_anim=False, mesh_smooth_type='OFF', axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS'); print('SAVED town')
    if ARGS:
        sc = bpy.context.scene; mat = bpy.data.materials['surface']; mat.use_nodes = True; t = mat.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); c = t.nodes.new('ShaderNodeVertexColor'); c.layer_name = 'col'; t.links.new(c.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .7
        man = [o for o in bpy.data.objects]; bpy.ops.import_scene.gltf(filepath=KIT + '/Modular Character Outfits - Fantasy[Standard]/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits/Male_Ranger.gltf') if os.path.isdir(KIT) else None; man = [o for o in bpy.data.objects if o not in man and o.type == 'ARMATURE']
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.6; sun.rotation_euler = (.85, .1, -.6); sc.collection.objects.link(sun); sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.6, .74, .95, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .75
        g = bpy.data.meshes.new('g'); g.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new('g', g)); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
        sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'AgX'
        for o in obs: o.hide_render = True
        def look(name, rows, eye, at, size=(1500, 760)):
            x = 0
            for n, px, py, turn in rows: o = bpy.data.objects[n]; o.hide_render = False; o.location = (px, py, 0); o.rotation_euler.z = math.radians(turn)
            cam.location = eye; cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = os.path.join(ARGS[0], name); bpy.ops.render.render(write_still=True)
            for n, *_ in rows: bpy.data.objects[n].hide_render = True
        if man: man[0].location = (0, -9, 0)
        look('houses1.png', [('house_a', -12, 0, 0), ('house_b', 0, 0, 0), ('house_c', 12, 0, 0), ('lamp', -5.9, -8, -90), ('bench', 5, -8.2, 0)], (4, -27, 4.5), (0, 0, 4.4))
        look('houses2.png', [('house_a2', -12, 0, 0), ('house_b2', 0, 0, 0), ('house_c2', 12, 0, 0), ('cafe', 9, -8, 0), ('tub', 5, -8, 0)], (-8, -25, 7), (0, 0, 4.2))
        look('back.png', [('house_a', -12, 0, 150), ('house_b', 0, 0, 120), ('house_c', 13, 0, 200)], (0, -27, 8), (0, 0, 4.2))
        if man: man[0].location = (-3, -13, 0)
        look('hall.png', [('hall', 0, 0, 0)], (-15, -34, 5), (0, 0, 7.6)); look('gate.png', [('gate', 0, 0, 0), ('wall', 8 * W, 0, 0), ('wall', -8 * W, 0, 0), ('turret', 20, 0, 0)], (-7, -30, 4), (2, 0, 5.4))
        if man: man[0].location = (0, -2.2, 0)
        look('small.png', [('stall_red', -5, 0, 0), ('stall_blue', 5, 0, 0), ('screen', 10.5, 2, 0), ('board', 1.8, 0, 0), ('signpost', -1.5, 0, 0), ('crate', -8, 0, 20), ('barrel', -7.3, .3, 0), ('fence', -10.5, 0, 0), ('bollard', 3, -2, 0), ('bridge', 0, 14, 0)], (0, -15, 3.4), (0, 0, 2.))
