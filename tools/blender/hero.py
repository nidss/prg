"""The player: one low-poly body with hair, clothes and armour that the game shows or hides.

Everything is cut from flat facets; only the face is smooth, with large eyes drawn on it as thin layers.
"""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

PREVIEW = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None
reset()
X = lambda s, p: (p[0] * s, p[1], p[2])
B = {'root': ((0, 0, 0), (0, 0, .2), None), 'hips': ((0, 0, .5), (0, 0, .62), 'root'), 'spine': ((0, 0, .62), (0, 0, .9), 'hips'),
     'head': ((0, 0, .93), (0, 0, 1.5), 'spine'), 'cape': ((0, .13, .88), (0, .2, .35), 'spine')}
SIDES = ((1, 'L'), (-1, 'R'))
for s, n in SIDES:
    B[f'arm{n}'] = (X(s, (.17, 0, .84)), X(s, (.27, 0, .66)), 'spine')
    B[f'fore{n}'] = (X(s, (.27, 0, .66)), X(s, (.33, -.02, .5)), f'arm{n}')
    B[f'hand{n}'] = (X(s, (.33, -.02, .5)), X(s, (.35, -.03, .41)), f'fore{n}')
    B[f'leg{n}'] = (X(s, (.095, 0, .5)), X(s, (.1, 0, .27)), 'hips')
    B[f'shin{n}'] = (X(s, (.1, 0, .27)), X(s, (.1, .01, .06)), f'leg{n}')
    B[f'foot{n}'] = (X(s, (.1, .01, .06)), X(s, (.106, -.15, .03)), f'shin{n}')
rig = skeleton('hero', B)
sin, cos, pi = math.sin, math.cos, math.pi
SKIN, SKIN2 = '#ffe0c8', '#f3b79b'
objs = []
def part(name, ao=.45, **k):
    m = Model(name); m.kw = dict(ao=ao, ao_len=.3, rig=rig, floor=False, **k); objs.append(m); return m


# --- cutting shapes ------------------------------------------------------------------------------
def tint(c, k): return tuple(np.clip(rgb(c) * k, 0, 1))

def tube(m, secs, n=8, phase=.5, caps=(1, 1), hem=0, rough=.03, seed=1, end=None):
    """Bands between rings. A ring is (point, (rx, ry), colour of the band after it, weights)."""
    rng = np.random.default_rng(seed); P = [Vector(s[0]) for s in secs]; rings = []
    for i, (p, r, c, w) in enumerate(secs):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); x = Vector((1, 0, 0)); x = (x - t * x.dot(t)).normalized(); y = t.cross(x); rx, ry = r if isinstance(r, tuple) else (r, r)
        ring = []
        for j in range(n):
            a = (j + phase) * math.tau / n; k = 1 + rng.uniform(-rough, rough); q = P[i] + x * rx * cos(a) * k + y * ry * sin(a) * k
            if hem and i == len(secs) - 1: q += t * hem * (1 if j % 2 else -.6)
            ring.append(q)
        rings.append(ring)
    def vert(q, c, w):
        v = m.bm.verts.new(q); v[m.col] = (*rgb(c), 1)
        for b, x in ({w: 1.} if isinstance(w, str) else w).items(): v[m.wgt][m._bone(b)] = x
        return v
    for i in range(len(rings) - 1):
        c = secs[i][2]; c0, c1 = c if isinstance(c, list) else (c, c)
        a = [vert(q, c0, secs[i][3]) for q in rings[i]]; b = [vert(q, c1, secs[i + 1][3]) for q in rings[i + 1]]
        for j in range(n): m.bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    c = secs[0][2]; c = c[0] if isinstance(c, list) else c
    if caps[0]: m.bm.faces.new([vert(q, c, secs[0][3]) for q in rings[0]][::-1])
    if caps[1]: m.bm.faces.new([vert(q, end or secs[-2][2] if not isinstance(secs[-2][2], list) else end or secs[-2][2][1], secs[-1][3]) for q in rings[-1]])

def gem(m, p, r, color, bone, scale=(1, 1, 1), rot=(0, 0, 0), detail=1, top=None):
    vs = bmesh.ops.create_icosphere(m.bm, subdivisions=detail, radius=r)['verts']; m._finish(vs, p, rot, scale, color, bone, False, top)

C = Vector((0, 0, 1.25))
def face(d):
    """Surface of the head in a direction: wide cheeks, a small chin, a flat front."""
    x, y, z = d; low = max(0, -z)
    w = 1 + .075 * math.exp(-((z + .38) / .3) ** 2) - .46 * low ** 2.4
    return Vector((.365 * x * w, (.33 if y > 0 else .315) * y * (1 - .16 * low ** 2.2), .335 * z * (1 if z > 0 else .93)))
def way(az, el): a, e = math.radians(az), math.radians(el); return Vector((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))   # 0 is the front

m = part('skin', ao=.28); skin = m
grid = [[m.bm.verts.new(C + face(way(j * 10, -90 + i * 9))) for j in range(36)] for i in range(1, 20)]; ends = [m.bm.verts.new(C + face(Vector((0, 0, z)))) for z in (-1, 1)]
for i in range(18):
    for j in range(36): m.bm.faces.new((grid[i][j], grid[i][(j + 1) % 36], grid[i + 1][(j + 1) % 36], grid[i + 1][j]))
for j in range(36): m.bm.faces.new((ends[0], grid[0][(j + 1) % 36], grid[0][j])); m.bm.faces.new((ends[1], grid[-1][j], grid[-1][(j + 1) % 36]))
for v in m.bm.verts:
    p = v.co; c = rgb(SKIN)
    for s in (1, -1): c = c + (rgb('#ff9c88') - c) * max(0, 1 - math.hypot((p.x - s * .215) / .085, (p.z - 1.105) / .05)) * .6 * (p.y < 0)
    v[m.col] = (*c, 1); v[m.wgt][m._bone('head')] = 1.
for f in m.bm.faces: f.smooth = True
m.bm.normal_update(); tree = BVHTree.FromBMesh(m.bm)

def on(u, z, off):
    """A point drawn on the face at u across and z up, lifted off the skin."""
    a = u / .335; d = Vector((sin(a), -cos(a), 0)); h = tree.ray_cast(d * 1.2 + Vector((0, 0, z)), -d); return h[0] + h[1] * off
def draw(m, rows, off, bone='head'):
    """rows of ((u, z), colour): neighbouring rows are joined."""
    vs = [[m.bm.verts.new(on(*p, off)) for p, _ in r] for r in rows]
    for a, r in zip(vs, rows):
        for v, (_, c) in zip(a, r): v[m.col] = (*rgb(c), 1); v[m.wgt][m._bone(bone)] = 1.
    for a, b in zip(vs, vs[1:]):
        for i in range(len(a) - 1):
            f = m.bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); f.smooth = True
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - C) < 0: f.normal_flip()
def oval(m, u, z, w, h, off, col, pw=2.0, n=28, rings=4):
    """col is a colour or a function of the height, -1 to 1."""
    f = col if callable(col) else lambda t: col
    def pt(k, i): a = i * math.tau / n; x, y = cos(a), sin(a); x, y = math.copysign(abs(x) ** (2 / pw), x), math.copysign(abs(y) ** (2 / pw), y); return ((u + x * w * k, z + y * h * k), f(y * k))
    draw(m, [[pt(k / rings if k else .02, i) for i in range(n + 1)] for k in range(rings + 1)], off)
def stroke(m, pts, off, color):
    """pts: (u, z, thickness)."""
    draw(m, [[((u, z + t / 2), color) for u, z, t in pts], [((u, z - t / 2), color) for u, z, t in pts]], off)
def blend(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * min(1, max(0, t)))

iris = Model('iris'); iris.kw = dict(ao=0, rig=rig); objs.append(iris)
EZ, LASH = 1.195, '#2b1a20'
for s in (1, -1):
    u = s * .158
    oval(skin, u, EZ, .094, .097, .003, lambda t: blend('#ffffff', '#cfc3cc', (t - .35) * 1.6), 2.5)
    oval(iris, u - s * .01, EZ - .004, .072, .085, .0055, lambda t: blend('#ffffff', '#5a5560', t * .9 + .35), 2.2)
    oval(skin, u - s * .01, EZ - .002, .037, .05, .0075, '#1a1118', 2.2)
    oval(skin, u - .026, EZ + .04, .0215, .027, .0105, '#ffffff', 2.2, 14, 2); oval(skin, u + .022, EZ - .042, .0115, .0135, .0105, '#ffffff', 2, 10, 2)
    top = [(-.098, .04, .004), (-.084, .068, .012), (-.05, .092, .02), (0, .103, .025), (.05, .096, .028), (.086, .072, .03), (.108, .046, .022), (.132, .05, .003)]
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in top], .009, LASH)
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in ((.03, -.0965, .003), (.055, -.086, .008), (.078, -.058, .003))], .007, '#7a4a48')
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in ((-.04, .127, .002), (.01, .138, .006), (.06, .128, .005), (.085, .108, .002))], .004, '#eab59c')
stroke(skin, [(x, 1.046 + abs(x) ** 1.7 * 1.3, .011 - abs(x) * .13) for x in (-.055, -.04, -.02, 0, .02, .04, .055)], .004, '#a8443f')
stroke(skin, [(-.012, 1.118, .002), (0, 1.1155, .006), (.012, 1.118, .002)], .004, '#eba78c')
for s in (1, -1):   # ears and neck
    tube(m, [((s * .33, .035, 1.17), (.03, .055), SKIN, 'head'), ((s * .39, .04, 1.19), (.03, .078), SKIN, 'head'), ((s * .428, .055, 1.215), (.018, .05), SKIN, 'head')], n=6, rough=0)
    tube(m, [((s * .385, .008, 1.185), (.02, .042), SKIN2, 'head'), ((s * .415, .018, 1.205), (.012, .028), SKIN2, 'head')], n=5, rough=0)
tube(m, [((0, .015, .84), (.085, .075), SKIN, 'spine'), ((0, .015, .98), (.075, .07), SKIN, {'spine': .5, 'head': .5})], n=8, rough=0)

# --- hair, painted light so the game can tint it -------------------------------------------------
H = '#ffffff'
m = part('hair_brow', ao=0)
for s in (1, -1): stroke(m, [(s * a, z, t) for a, z, t in ((.062, 1.326, .018), (.09, 1.337, .034), (.16, 1.362, .032), (.225, 1.36, .02), (.25, 1.35, .004))], .01, '#d9d4d4')

def cap(m, low, thick, cols=16, rows=5, seed=3, top=1., shade=.8):
    """A shell of facets over the skull. low(az) is how far down it comes, thick(az, t) how far it stands off."""
    rng = np.random.default_rng(seed); g = []
    for i in range(rows + 1):
        row = []
        for j in range(cols):
            az = (j + .5 * (i % 2)) * 360 / cols; az = (az + 180) % 360 - 180; t = i / rows; el = 82 + (low(az) - 82) * t
            d = way(az, el); row.append(C + face(d) * (1 + thick(az, t) * rng.uniform(.8, 1.2)) + Vector((0, 0, .03 * (1 - t) * top)))
        g.append(row)
    def quad(ps, k):
        f = m.bm.faces.new([m.bm.verts.new(p) for p in ps]); k *= rng.uniform(.94, 1.06)
        for v in f.verts: v[m.col] = (min(1, k), min(1, k), min(1, k), 1); v[m.wgt][m._bone('head')] = 1.
    for i in range(rows):
        k = 1 - (1 - shade) * (i / (rows - 1)) ** 1.3
        for j in range(cols):
            a, b, c, d = g[i][j], g[i][(j + 1) % cols], g[i + 1][(j + 1) % cols], g[i + 1][j]
            for q in (((d, b, a), (d, c, b)) if i % 2 == 0 else ((d, c, a), (c, b, a))): quad(q, k)
    mid = C + Vector((0, 0, .36 * top + .0)); mid.z = max(p.z for p in g[0]) + .012
    for j in range(cols): quad((g[0][j], g[0][(j + 1) % cols], mid), 1.)
    for j in range(cols):   # the edge folds back to the head
        a, b = g[-1][j], g[-1][(j + 1) % cols]; quad((a, C + (a - C) * .86, C + (b - C) * .86, b), .62)

def lock(m, pts, bone='head', k=1., ridge=.55, away=None):
    """A chunk of hair along points of (x, y, z, width, thickness), flat to the head with a ridge outside."""
    P = [Vector(p[:3]) for p in pts]; rings = []
    for i, p in enumerate(pts):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); o = P[i] - (away or C); o.z *= .6; o = (o - t * o.dot(t)).normalized(); s = o.cross(t)
        w, h = p[3], p[4]; rings.append([P[i] + s * w, P[i] + s * w * ridge + o * h * .8, P[i] - s * w * .15 + o * h, P[i] - s * w + o * h * .1, P[i] - o * h * .45])
    rng = np.random.default_rng(int(abs(pts[0][0]) * 997) + len(pts))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(5):
            q = [a[j], b[j], b[(j + 1) % 5], a[(j + 1) % 5]]; kk = k * (.7 if j in (3, 4) else (1., .95, .88)[j]) * rng.uniform(.96, 1.03) * (1 - .1 * i / len(rings))
            f = m.bm.faces.new([m.bm.verts.new(p) for p in q]); f.normal_update()
            if f.normal.dot(f.calc_center_median() - (P[i] + P[i + 1]) / 2) < 0: f.normal_flip()
            for v in f.verts: v[m.col] = (min(1, kk),) * 3 + (1,); v[m.wgt][m._bone(bone)] = 1.
    for r in (rings[0], rings[-1]):
        f = m.bm.faces.new([m.bm.verts.new(p) for p in r]); f.normal_update()
        if f.normal.dot(f.calc_center_median() - sum(P, Vector()) / len(P)) < 0: f.normal_flip()
        for v in f.verts: v[m.col] = (k * .9,) * 3 + (1,); v[m.wgt][m._bone(bone)] = 1.
def hug(az, el, off, w, h): p = C + face(way(az, el)) * (1 + off); return (*p, w, h)
def ramp(az, *ks):
    a = abs(az); return float(np.interp(a, [k[0] for k in ks], [k[1] for k in ks]))
def bangs(m, k=1.):   # swept from a parting on one side
    lock(m, [hug(24, 66, .12, .06, .03), hug(2, 46, .16, .1, .05), hug(-22, 28, .15, .085, .045), hug(-42, 10, .12, .02, .012)], k=k)
    lock(m, [hug(26, 64, .13, .05, .03), hug(14, 44, .17, .08, .05), hug(-2, 27, .15, .055, .035), hug(-12, 17, .12, .008, .008)], k=k * .97)
    lock(m, [hug(26, 66, .12, .05, .03), hug(40, 42, .16, .085, .05), hug(52, 22, .14, .06, .04), hug(58, 2, .12, .012, .01)], k=k)
def sides(m, bottom, k=.95, top=40):
    for s in (1, -1): lock(m, [hug(s * 62, top, .1 if top > 30 else .04, .07 if top > 30 else .05, .04), hug(s * 68, 8, .15, .085, .05), (s * .335, -.12, 1.1, .07, .04), (s * .3, -.15, bottom, .012, .012)], k=k)

m = part('hair_bob')
cap(m, lambda a: ramp(a, (0, 34), (40, 24), (62, -8), (90, -34), (180, -52)), lambda a, t: .1 + .13 * t * ramp(a, (0, 0), (60, .3), (100, 1), (180, 1)))
bangs(m); sides(m, .95)
for a in (88, 118, 150, 180, -150, -118, -88): lock(m, [hug(a, 40, .04, .07, .04), hug(a, 8, .17, .125, .06), hug(a, -24, .25, .125, .06), (*(C + Vector((sin(math.radians(a)) * .37, -cos(math.radians(a)) * .35, -.33 - .03 * (a % 60 > 20)))), .03, .02)], k=.95)
m = part('hair_long')
cap(m, lambda a: ramp(a, (0, 34), (40, 24), (62, -8), (90, -30), (180, -45)), lambda a, t: .1 + .1 * t * ramp(a, (0, 0), (60, .3), (100, 1), (180, 1)))
for s in (1, -1):   # parted in the middle
    lock(m, [hug(s * 2, 68, .12, .05, .03), hug(s * 20, 46, .17, .1, .055), hug(s * 44, 22, .16, .085, .05), hug(s * 60, -8, .16, .06, .04), (s * .3, -.19, .98, .012, .012)])
    lock(m, [hug(s * 82, 10, .18, .09, .05), (s * .35, .02, 1.0, .09, .05), (s * .33, .06, .78, .07, .045), (s * .27, .08, .6, .012, .012)], k=.93)
for x, z in ((-.2, .56), (-.07, .47), (.07, .49), (.2, .55)): lock(m, [(x * 1.1, .33, 1.3, .1, .05), (x * 1.2, .35, 1.02, .11, .055), (x * 1.15, .29, .76, .095, .05), (x * .9, .23, z, .012, .012)], k=.9, away=Vector((0, -.2, 1)))
m = part('hair_short')
cap(m, lambda a: ramp(a, (0, 38), (40, 28), (62, 6), (90, -4), (180, -34)), lambda a, t: .1 + .05 * sin(t * 3))
bangs(m)
for s in (1, -1): lock(m, [hug(s * 66, 34, .1, .06, .035), hug(s * 72, 10, .14, .06, .035), hug(s * 70, -12, .1, .01, .01)], k=.95)
for a, e, b, z in ((-150, 62, -175, .2), (-90, 60, -110, .15), (20, 74, 60, .2), (110, 62, 130, .2), (170, 50, 178, .1), (-30, 76, -80, .2)):
    p = C + face(way(a, e)) * 1.08; q = way(b, 20); lock(m, [(*p, .1, .05), (*(p + q * .1 + Vector((0, 0, .07))), .075, .045), (*(p + q * .2 + Vector((0, 0, z * .55))), .008, .008)], k=1.02)
for a in (125, 155, 180, -155, -125): lock(m, [hug(a, 0, .12, .1, .04), hug(a, -22, .18, .08, .04), hug(a, -42, .15, .01, .01)], k=.88)
m = part('hair_tail')
cap(m, lambda a: ramp(a, (0, 34), (40, 24), (62, 4), (90, -10), (130, -42), (180, -56)), lambda a, t: .09)
bangs(m); sides(m, 1.0)
tube(m, [((0, .3, 1.47), (.055, .06), '#ff5f6d', 'head'), ((0, .36, 1.51), (.065, .06), '#ff5f6d', 'head')], n=7)
for x, y, z, w in ((0, .62, .78, .1), (.09, .56, .9, .075), (-.09, .57, .86, .075)): lock(m, [(x * .3, .35, 1.51, .05, .05), (x * .9, .52, 1.5, w, .07), (x * 1.3, .62, 1.24, w * 1.1, .075), (x, y, z, .012, .012)], k=.96, away=Vector((0, .1, 1.15)))
m = part('hair_hat')   # flat on top, for under a hat
cap(m, lambda a: ramp(a, (0, 30), (40, 20), (62, -6), (90, -28), (180, -45)), lambda a, t: .03 + .13 * t * ramp(a, (0, .3), (60, .4), (100, 1), (180, 1)), top=0)
lock(m, [hug(26, 25, .02, .05, .02), hug(4, 22, .11, .065, .035), hug(-22, 16, .12, .055, .035), hug(-38, 2, .11, .01, .01)]); lock(m, [hug(24, 25, .02, .05, .02), hug(42, 20, .11, .06, .035), hug(56, 2, .12, .012, .01)])
sides(m, .93, top=20)
for a in (110, 145, 180, -145, -110): lock(m, [hug(a, 0, .16, .12, .05), hug(a, -30, .24, .11, .05), (*(C + Vector((sin(math.radians(a)) * .33, -cos(math.radians(a)) * .33, -.42))), .012, .012)], k=.9)

# --- clothes ------------------------------------------------------------------------------------------
def torso(m, secs, **k): tube(m, [((0, y, z), r, c, w) for y, z, r, c, w in secs], **{'n': 10, **k})
def arms(m, cols, r=1., bare=False, wide=0):
    """cols: upper arm, forearm, cuff."""
    for s, n in SIDES:
        A, F = f'arm{n}', f'fore{n}'; up, low, cuff = cols
        tube(m, [(X(s, (.125, 0, .865)), .05 * r, up, {'spine': .5, A: .5}), (X(s, (.185, 0, .835)), .082 * r, up, A), (X(s, (.25, 0, .7)), .066 * r, up, {A: .7, F: .3}), (X(s, (.285, -.004, .63)), (.068 + wide * .3) * r, low, F), (X(s, (.315, -.014, .555)), (.074 + wide) * r, low, F)], n=7, caps=(0, 1), seed=n == 'L')
        tube(m, [(X(s, (.309, -.012, .57)), (.083 + wide) * r, cuff, F), (X(s, (.327, -.019, .52)), (.088 + wide * 1.2) * r, cuff, F)], n=7, seed=n == 'L')
def fists(m, color):
    for s, n in SIDES:
        b = f'hand{n}'; gem(m, X(s, (.343, -.032, .452)), .083, color, b, scale=(.88, 1, .98), rot=(0, s * -15, 0), detail=2)
        tube(m, [(X(s, (.3, -.075, .475)), .038, color, b), (X(s, (.315, -.12, .455)), .038, color, b), (X(s, (.345, -.137, .435)), .024, color, b)], n=5, rough=0)
def legs(m, c, r=1.):
    for s, n in SIDES: tube(m, [(X(s, (.08, 0, .54)), (.095 * r, .11 * r), c, {'hips': .6, f'leg{n}': .4}), (X(s, (.093, 0, .44)), (.1 * r, .108 * r), c, f'leg{n}'), (X(s, (.1, 0, .29)), .087 * r, c, {f'leg{n}': .5, f'shin{n}': .5}), (X(s, (.1, .004, .14)), .08 * r, c, f'shin{n}')], n=7, caps=(0, 0), seed=n == 'L')
def boots(m, c, sole, cuff, high=.24, torn=.02):
    for s, n in SIDES:
        b, a = f'shin{n}', f'foot{n}'
        tube(m, [(X(s, (.1, .008, high)), (.1, .102), c, b), (X(s, (.1, .012, .12)), (.09, .098), c, {b: .6, a: .4}), (X(s, (.102, .0, .035)), (.1, .115), c, a)], n=8, seed=n == 'L')
        tube(m, [(X(s, (.102, .06, .065)), (.09, .062), c, a), (X(s, (.106, -.06, .068)), (.098, .068), c, a), (X(s, (.111, -.165, .045)), (.07, .042), c, a)], n=8, seed=n == 'L')
        m.box(X(s, (.106, -.045, .018)), (.205, .3, .036), sole, rot=(0, 0, s * 3), bevel=.03, bone=a)
        tube(m, [(X(s, (.1, .008, high + .045)), (.118, .12), cuff, b), (X(s, (.1, .008, high - .035)), (.112, .114), cuff, b)], n=8, hem=torn, seed=n == 'L')
def belt(m, c, z=.56, r=(.205, .172), h=.055): tube(m, [((0, 0, z + h / 2), r, c, 'hips'), ((0, 0, z - h / 2), (r[0] * 1.02, r[1] * 1.02), c, 'hips')], n=10, rough=0)
def frame(m, x, y, z, w, h, c, bone, t=.022):
    for s in (1, -1): m.box((x + s * (w / 2 - t / 2), y, z), (t, .028, h), c, bevel=.006, bone=bone); m.box((x, y, z + s * (h / 2 - t / 2)), (w, .028, t), c, bevel=.006, bone=bone)

T, T2, SP, HP = '#ffffff', '#d2ccd2', 'spine', 'hips'
m = part('hands'); fists(m, SKIN)
m = part('top')
torso(m, [(0, .9, (.1, .09), T, SP), (0, .865, (.165, .125), T, SP), (0, .74, (.185, .152), T, SP), (0, .6, (.205, .17), T, {SP: .5, HP: .5}), (0, .53, (.2, .168), T2, HP), (0, .475, (.19, .16), T2, HP)], caps=(0, 1))
tube(m, [((0, -.095, .895), (.15, .035), T2, SP), ((0, .03, .925), (.155, .05), T2, SP), ((0, .15, .87), (.15, .075), T2, SP), ((0, .2, .74), (.075, .03), T2, SP)], n=7)   # hood at rest
arms(m, (T, T, T2))
for s in (1, -1): tube(m, [((s * .045, -.142, .85), .008, T, SP), ((s * .05, -.168, .74), .008, T, SP), ((s * .05, -.17, .715), .014, T, SP)], n=5)
m.prism([(-.115, .56), (.115, .56), (.08, .68), (-.08, .68)], -.187, -.15, T2, bone=SP)
m = part('legs'); legs(m, T); tube(m, [((0, 0, .56), (.17, .14), T, HP), ((0, 0, .44), (.165, .14), T, HP)], n=9, caps=(0, 1))
m = part('boots'); boots(m, '#8a5638', '#4a3026', '#b0764e')

# --- ranger: cowl, wide belt, torn hems ---
G, G2, L, L2, GO, ST = '#2f8a6b', '#1f6a57', '#9a6240', '#6a4131', '#f2c14e', '#c4c9d2'
m = part('ranger')
torso(m, [(0, .88, (.12, .1), G, SP), (0, .85, (.165, .13), G, SP), (0, .7, (.18, .15), G, SP), (0, .56, (.19, .16), G2, HP), (0, .46, (.225, .195), G2, HP), (0, .345, (.25, .22), G2, HP)], hem=.05, n=12, caps=(0, 1), end='#123f36')
torso(m, [(0, .545, (.2, .17), '#e9d9b4', HP), (0, .4, (.236, .205), '#e9d9b4', HP)], hem=-.03, n=12, caps=(0, 0))
torso(m, [(.01, .965, (.135, .125), '#46a783', SP), (0, .925, (.205, .175), '#3a9a78', SP), (-.005, .855, (.25, .205), G, SP), (-.005, .79, (.245, .2), G, SP)], hem=.045, n=11, caps=(0, 1), end=G2)
arms(m, ('#e9d9b4', L, L2)); fists(m, SKIN)
for s, n in SIDES: tube(m, [(X(s, (.283, -.004, .635)), .084, L, f'fore{n}'), (X(s, (.31, -.012, .565)), .09, L, f'fore{n}')], n=7); m.box(X(s, (.36, -.03, .6)), (.03, .06, .06), GO, rot=(0, s * -18, 0), bevel=.012, bone=f'fore{n}')
belt(m, L2, .555, (.208, .176), .075); frame(m, 0, -.19, .555, .115, .1, ST, HP); m.box((0, -.187, .555), (.02, .03, .07), ST, bevel=.005, bone=HP)
for s in (1, -1): m.box((s * .17, -.105, .5), (.09, .08, .1), L, rot=(0, 0, s * 38), bevel=.02, bone=HP); m.box((s * .175, -.115, .54), (.1, .09, .035), L2, rot=(0, 0, s * 38), bevel=.012, bone=HP)
legs(m, '#6d5a49'); boots(m, L, '#3d271e', L2, .26, .035)
m = part('ranger_hat', ao=.3)
def brim(m, secs, c, n=12, seed=2, k=lambda a: 0):
    rng = np.random.default_rng(seed); rs = [[Vector((sin(j * math.tau / n) * rx, y - cos(j * math.tau / n) * ry, z + k(j * math.tau / n) * (i > 0) + rng.uniform(-.006, .006))) for j in range(n)] for i, (y, z, rx, ry) in enumerate(secs)]
    for side in (1, -1):
        for a, b in zip(rs, rs[1:]):
            for j in range(n):
                q = [a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]]; q = [p + Vector((0, 0, .012 * side * (p.xy.length < secs[-1][2] * .86))) for p in (q if side > 0 else q[::-1])]
                f = m.bm.faces.new([m.bm.verts.new(p) for p in q])
                for v in f.verts: v[m.col] = (*tint(c, 1 if side > 0 else .72), 1); v[m.wgt][m._bone('head')] = 1.
brim(m, [(.03, 1.46, .3, .3), (.02, 1.445, .5, .5)], G, k=lambda a: .09 * abs(sin(a)) ** 3 - .03 * cos(a))
tube(m, [((0, .03, 1.44), (.335, .325), L2, 'head'), ((0, .035, 1.5), (.325, .315), G, 'head'), ((0, .05, 1.62), (.27, .25), G, 'head'), ((0, .1, 1.73), (.13, .16), G, 'head'), ((0, .13, 1.76), (.03, .06), G, 'head')], n=9)
lock(m, [(.31, .08, 1.5, .02, .012), (.36, .2, 1.68, .05, .014), (.36, .36, 1.8, .035, .012), (.34, .46, 1.8, .004, .004)], k=1.)
for f in m.bm.faces:   # the feather is red
    if all(v.co.x > .27 and v.co.y > .05 and v.co.z > 1.485 and v[m.col][0] == v[m.col][1] for v in f.verts):
        for v in f.verts: v[m.col] = (*tint('#f0604e', v[m.col][0]), 1)

# --- knight: plates over a blue tabard ---
S, S2, S3, BL, BL2 = '#d5dce6', '#a5b0c2', '#76819a', '#2f6fd0', '#2553a6'
m = part('knight')
torso(m, [(0, .9, (.12, .1), S2, SP), (0, .87, (.175, .14), S, SP), (-.005, .755, (.215, .18), S, SP), (0, .64, (.185, .158), S2, {SP: .6, HP: .4}), (0, .54, (.2, .17), S2, HP), (0, .4, (.25, .215), S2, HP)], n=10, caps=(0, 1), end=S3)
torso(m, [(.01, .95, (.12, .115), GO, SP), (0, .885, (.175, .15), GO, SP)], n=10, caps=(0, 0))
for y, z0, sg in ((-1, .33, 1), (1, .35, -1)):   # tabard, front and back
    def strip(w0, w1, lift, c, a, b, sg=sg, y=y):
        rows = [(z, np.interp(z, [.33, .54, .64, .755, .87], [.235, .178, .17, .19, .15])) for z in np.linspace(a, b, 5)]
        for (z, d), (zz, dd) in zip(rows, rows[1:]):
            q = [Vector((-w0 if z > .6 else -w1, y * (d + lift), z)), Vector((w0 if z > .6 else w1, y * (d + lift), z)), Vector((w0 if zz > .6 else w1, y * (dd + lift), zz)), Vector((-w0 if zz > .6 else -w1, y * (dd + lift), zz))]
            f = m.bm.faces.new([m.bm.verts.new(p) for p in (q if sg < 0 else q[::-1])]); f.normal_update()
            if f.normal.y * y < 0: f.normal_flip()
            for v in f.verts: v[m.col] = (*rgb(c), 1); k = min(1, max(0, (v.co.z - .5) / .28)); v[m.wgt][m._bone(SP)] = k; v[m.wgt][m._bone(HP)] = 1 - k
    strip(.105, .13, .008, GO, .85, z0); strip(.082, .107, .014, BL, .85, z0 + .025)
for i in range(4): a = i * pi / 2; m.box((cos(a) * .035, -.212, .745 + sin(a) * .035), (.034, .012, .034), GO, rot=(0, 45, 0), bevel=.003, bone=SP)
gem(m, (0, -.212, .745), .026, '#7ff0ff', SP, scale=(1, .5, 1))
arms(m, (S3, S, S2), 1.05); fists(m, S2)
for s, n in SIDES:
    A = f'arm{n}'; tube(m, [(X(s, (.12, 0, .925)), (.05, .08), S, A), (X(s, (.2, 0, .895)), (.105, .115), S, A), (X(s, (.262, 0, .8)), (.108, .118), GO, A), (X(s, (.27, 0, .782)), (.11, .12), GO, A)], n=8, seed=4)
    m.box(X(s, (.205, -.05, .47)), (.05, .2, .17), S, rot=(0, s * -14, s * 10), bevel=.02, bone=HP)
belt(m, '#7a4a35', .56, (.212, .182), .05); frame(m, 0, -.2, .56, .1, .085, GO, HP)
legs(m, S3); boots(m, S, S3, S2, .27, 0)
for s, n in SIDES: gem(m, X(s, (.1, -.085, .33)), .055, GO, f'shin{n}', scale=(1, .6, 1.1))
m = part('knight_hat', ao=.3)
def helm(az): return ramp(az, (0, 34), (38, 30), (52, -4), (70, -34), (180, -48))
cap(m, helm, lambda a, t: .13 + .03 * t, cols=16, rows=5, seed=1, shade=.9)
for f in m.bm.faces:
    for v in f.verts: c = v[m.col]; v[m.col] = (*tint(S, c[0]), 1)
def ring(m, pts, w, c, off=.17):
    for a, b in zip(pts, pts[1:]): p, q = C + face(way(*a)) * (1 + off), C + face(way(*b)) * (1 + off); tube(m, [(p, (w, w), c, 'head'), (q, (w, w), c, 'head')], n=5, rough=0)
ring(m, [(a, helm(a)) for a in (-76, -60, -52, -44, -30, -12, 0, 12, 30, 44, 52, 60, 76)], .02, GO); ring(m, [(0, e) for e in (34, 50, 68, 88)] + [(180, e) for e in (70, 50, 30, 5, -20, -45)], .022, GO, .16)
for y0, z0, y1, z1, y2, z2, w in ((-.1, 1.62, .02, 1.86, .2, 1.9, .07), (.04, 1.64, .24, 1.85, .44, 1.7, .08), (.18, 1.6, .42, 1.68, .55, 1.42, .075)):
    n0 = len(m.bm.faces); old = set(m.bm.faces); lock(m, [(0, y0, z0, .035, .05), (0, (y0 + y1) / 2 - .03, (z0 + z1) / 2, w, .07), (0, y1, z1, w, .06), (0, y2, z2, .01, .01)], away=Vector((0, .15, 1.4)))
    for f in m.bm.faces:
        if f not in old:
            for v in f.verts: v[m.col] = (*tint('#e8453f', v[m.col][0]), 1)

# --- mage: layered purple robe, ring buckle ---
P, P2, P3 = '#8a5fd0', '#5a3aa6', '#432a80'
m = part('mage')
torso(m, [(0, .89, (.13, .11), P2, SP), (0, .86, (.17, .135), P2, SP), (0, .7, (.18, .15), P2, SP), (0, .565, (.19, .16), P, HP), (0, .4, (.25, .22), P, HP), (0, .21, (.3, .275), P, HP), (0, .13, (.31, .285), GO, HP), (0, .1, (.312, .287), GO, HP)], n=12, caps=(0, 1), end=P3)
torso(m, [(0, .6, (.195, .165), P2, HP), (0, .43, (.262, .235), P2, HP)], hem=.05, n=12, caps=(0, 0))
torso(m, [(.015, .985, (.15, .145), P, SP), (0, .93, (.215, .185), P2, SP), (-.005, .85, (.275, .22), P2, SP), (-.005, .79, (.27, .215), P2, SP)], hem=.05, n=11, caps=(0, 1), end=P3)
m.prism([(-.06, .115), (.06, .115), (.045, .56), (-.045, .56)], -.01, .01, '#f3e8ff', bone=HP)
arms(m, (P2, P, GO), 1., wide=.035); fists(m, SKIN)
belt(m, P3, .565, (.2, .17), .08)
for i in range(8):
    a, b = i * math.tau / 8, (i + 1) * math.tau / 8; tube(m, [((cos(a) * .055, -.19, .565 + sin(a) * .055), .017, GO, HP), ((cos(b) * .055, -.19, .565 + sin(b) * .055), .017, GO, HP)], n=5, rough=0)
gem(m, (0, -.212, .87), .042, '#58e4ff', SP, scale=(1, .6, 1.2)); boots(m, P3, '#271848', P2, .16, 0)
m = part('mage_hat', ao=.3)
brim(m, [(.03, 1.47, .3, .3), (.03, 1.45, .44, .43), (.03, 1.42, .58, .56)], P2, 13, 5, lambda a: .05 * sin(a * 2 + .6))
tube(m, [((0, .03, 1.45), (.345, .335), GO, 'head'), ((0, .035, 1.52), (.33, .32), P, 'head'), ((0, .06, 1.68), (.235, .225), P, 'head'), ((.03, .12, 1.86), (.15, .145), P, 'head'), ((.12, .2, 1.98), (.085, .085), P, 'head'), ((.25, .25, 1.97), (.02, .02), P, 'head')], n=9)
frame(m, 0, -.305, 1.487, .12, .1, '#fff0b0', 'head', .025); gem(m, (.27, .26, 1.95), .05, GO, 'head')

m = part('cloak', ao=.35)
ROW = 6
for i in range(ROW):
    def at(i, x):
        w, y = .15 + i * .035, .165 + i * .024; z = .92 - i * .118; return Vector((x * w, y + .035 * (1 - x * x), z + (.05 * (1 if round(x * 2.5 + 2.5) % 2 else -.5) if i == ROW else 0)))
    xs = [-1, -.6, -.2, .2, .6, 1]
    for a, b in zip(xs, xs[1:]):
        q = [at(i, a), at(i, b), at(i + 1, b), at(i + 1, a)]
        for sd in (1, -1):
            f = m.bm.faces.new([m.bm.verts.new(p + Vector((0, .008 * sd, 0))) for p in (q if sd < 0 else q[::-1])]); f.normal_update()
            if f.normal.y * sd < 0: f.normal_flip()
            k = (1 if round(a * 2.5 + 2.5) % 2 else .9) * (1 - i * .03) * (1 if sd > 0 else .7)
            for v in f.verts: v[m.col] = (k, k, k, 1); v[m.wgt][m._bone('cape')] = 1.
built = {m.name: m.build(**m.kw) for m in objs}

# --- movement -----------------------------------------------------------------------------------
# Arms: x swings one forward (below 0) or back. For the right one, y above 0 lifts a hanging arm outward and z below 0
# takes a raised one outward; the left one is the mirror image.
HIP, KNEE, ANKLE, BALL, HEEL = (0, .5), (0, .27), (.01, .06), (-.09, 0), (.07, 0)
def stand(x=0, y=0, z=-.012, turn=0, roll=0, tilt=0, L=(0, 0, 0), R=(0, 0, 0), wide=0):
    """The hips moved and turned while each foot stays where it is told: (forward, up, toes down in degrees) from its place at rest."""
    out = {'hips@': (x, y, z), 'hips': (tilt, roll, turn)}
    for s, n, (fwd, up, pitch) in ((1, 'L', L), (-1, 'R', R)):
        pv = BALL if pitch > 0 else HEEL; a = math.radians(pitch); dy, dz = ANKLE[0] - pv[0], ANKLE[1] - pv[1]
        ay, az = pv[0] - fwd + dy * cos(a) - dz * sin(a), pv[1] + up + dy * sin(a) + dz * cos(a)
        th, sh = reach_leg(HIP, KNEE, ANKLE, ay - y - s * .095 * sin(math.radians(turn)), az - z)
        out[f'leg{n}'] = (th - tilt, math.degrees(math.atan2(x, .44)) - roll - s * wide, -turn); out[f'shin{n}'] = (sh, 0, 0); out[f'foot{n}'] = (pitch - th - sh, 0, 0)
    return out
def gait(duty, step, lift, z, bob, lean, arm, elbow, strike, push, sway, yaw, twist, cape):
    """step: half the length of a stride on the ground. bob above 0 rises over the standing leg (walking), below 0 sinks onto it (running)."""
    def leg(u):
        along, air = stride(u, duty); u %= 1
        if air is None: k = u / duty; return -along * step, 0, -strike * max(0, 1 - k / .22) + push * max(0, (k - .55) / .45) ** 1.6
        return -along * step, lift * sin(pi * air) ** 1.3 * (1.25 - .5 * air), push * (1 - air) ** 1.4 * (1 + 1.2 * air) - strike * max(0, (air - .45) / .55) ** 1.5
    def f(t):
        c, mid = cos(t * 2 * pi), cos((t - duty / 2) * 2 * pi); up = cos((t - duty / 2) * 4 * pi); late = cos(t * 2 * pi - .5)
        p = stand(sway * mid, 0, z + bob * up, -yaw * c, -mid * 2.5, lean * .35, leg(t), leg(t + .5))
        p.update({'spine': (lean * .65 + up * (2 if bob < 0 else 1), mid * 2.5 + sway * 40 * mid, (twist + yaw) * c), 'head': (-lean * .8 - up * 1.5, 0, -twist * .85 * c),
                  'armL': (arm * c + lean * .2, 9, 0), 'armR': (-arm * c + lean * .2, -9, 0), 'foreL': (-elbow + elbow * .45 * late, 0, -9), 'foreR': (-elbow - elbow * .45 * late, 0, 9),
                  'handL': (6 * late, 0, 0), 'handR': (-6 * late, 0, 0), 'cape': (cape - up * 5, 0, c * 4)})
        return p
    return f
smooth, snap, settle = (lambda u: u * u * (3 - 2 * u)), (lambda u: u ** 2.2), (lambda u: 1 - (1 - u) ** 2.6)
def keyed(*ks):
    """Move between poses given as (time, pose, how to get there)."""
    def f(t):
        for (t0, a, *_), (t1, b, *how) in zip(ks, ks[1:]):
            if t <= t1 or b is ks[-1][1]:
                u = (how[0] if how else smooth)(min(1, max(0, (t - t0) / (t1 - t0)))); z = (0, 0, 0)
                return {n: tuple(x + (y - x) * u for x, y in zip(a.get(n, z), b.get(n, z))) for n in set(a) | set(b)}
    return f
def mix(a, b, k): return {n: tuple(x + (y - x) * k for x, y in zip(a.get(n, (0, 0, 0)), b.get(n, (0, 0, 0)))) for n in set(a) | set(b)}
def arms_down(**k): return {'armR': (2, -7, 0), 'armL': (2, 7, 0), 'foreR': (-16, 0, -6), 'foreL': (-16, 0, 6), **k}
def idle(t):
    """Breathing, while the weight passes slowly from one leg to the other."""
    br, w = sin(t * 4 * pi), sin(t * 2 * pi); lag = sin(t * 4 * pi - .7)
    return {**stand(w * .022, 0, -.016 + br * .003 - abs(w) * .004, w * 3, -w * 2.6, 0, wide=1), 'spine': (br * 1.5, w * 3.4, -w * 2), 'head': (-br * .9 + 1, -w * 1.6, sin(t * 2 * pi - .8) * 5),
            'armL': (2 + lag * 1.6, 7 + br * 1.4, 0), 'armR': (2 + lag * 1.6, -7 - br * 1.4, 0), 'foreL': (-16 - lag * 2, 0, 6), 'foreR': (-16 - lag * 2, 0, -6), 'cape': (lag * 2.5 - 1, 0, w * 2)}
R = idle(0)
def guard(t):
    """Ready to fight: knees bent, one foot ahead, never quite still."""
    br, w = sin(t * 4 * pi), sin(t * 2 * pi)
    return {**stand(w * .012, -.01, -.05 + br * .006, 16, 0, 4, L=(.09, 0, 0), R=(-.08, 0, 8), wide=2), 'spine': (8 + br * 1.6, 0, -8 + w * 2), 'head': (-9 - br, 0, -8),
            'armR': (-26 + br * 2, 6, -8), 'foreR': (-58 - br * 3, 0, 6), 'armL': (-20 - br * 2, -8, 0), 'foreL': (-72 + br * 3, 0, -22), 'cape': (6 + br * 3, 0, 0)}
G0 = guard(0)
animate(rig, 'idle', 5.2, idle)
animate(rig, 'guard', 1.8, guard)
animate(rig, 'walk', .8, gait(.6, .17, .05, -.03, .01, 3, 24, 22, 20, 42, .018, 7, 8, 8))
animate(rig, 'run', .44, gait(.27, .26, .14, -.055, -.026, 15, 52, 74, 10, 58, .012, 11, 15, 40))
look = lambda yaw, w: {**stand(w * .024, 0, -.018, w * 4, -w * 3, 0, wide=1), 'spine': (1, w * 3.6, yaw * .3), 'head': (-3, -w * 4, yaw * .75), 'armL': (2, 7, 0), 'armR': (2, -7, 0), 'foreL': (-16, 0, 6), 'foreR': (-16, 0, -6)}
animate(rig, 'look', 3.6, keyed((0, R), (.17, look(52, 1), settle), (.4, look(46, 1)), (.58, look(-50, -1), settle), (.8, look(-44, -1)), (1, R)))
high = {**stand(0, -.01, -.004, tilt=-3, L=(0, .0, 10), R=(0, .0, 10)), 'spine': (-13, 0, 0), 'head': (-16, 0, 8), 'armR': (-160, -14, 0), 'armL': (-168, 20, 0), 'foreR': (-24, 0, 0), 'foreL': (-40, 0, 0), 'cape': (12, 0, 0)}
animate(rig, 'stretch', 3., keyed((0, R), (.12, {**stand(z=-.03), 'spine': (8, 0, 0), 'head': (8, 0, 0), **arms_down()}), (.36, high, settle), (.62, mix(high, {**high, 'spine': (-15, 5, 8), 'head': (-14, 6, -8)}, 1)), (.82, {**stand(z=-.03), 'spine': (7, 0, 0), 'head': (4, 0, 0), **arms_down()}, snap), (1, R)))

# Strikes land a third of the way in: gather, whip through, carry past the mark, come to rest
back1 = {**stand(-.02, .035, -.05, -24, 0, -3, L=(.06, 0, 0), R=(-.07, 0, 6)), 'spine': (-9, 0, -34), 'head': (4, 0, 46), 'armR': (-128, -46, 0), 'foreR': (-72, 0, 0), 'handR': (-22, 0, 0), 'armL': (-54, -8, -8), 'foreL': (-50, 0, -14)}
hit1 = {**stand(.02, -.09, -.085, 22, 0, 9, L=(.2, 0, -2), R=(-.11, 0, 34)), 'spine': (17, 0, 34), 'head': (-14, 0, -44), 'armR': (-66, 0, 6), 'foreR': (-8, 0, 0), 'handR': (20, 0, 0), 'armL': (30, -26, 0), 'foreL': (-54, 0, 0), 'cape': (26, 0, 0)}
past1 = {**stand(.02, -.1, -.095, 28, 0, 12, L=(.2, 0, 0), R=(-.11, 0, 38)), 'spine': (23, 0, 46), 'head': (-18, 0, -54), 'armR': (-44, 0, 50), 'foreR': (-22, 0, 14), 'handR': (30, 0, 0), 'armL': (38, -30, 0), 'foreL': (-44, 0, 0), 'cape': (34, 0, 0)}
animate(rig, 'attack', .667, keyed((0, G0), (.19, back1, settle), (.32, hit1, snap), (.43, past1, settle), (.6, mix(past1, G0, .15)), (1, G0)))
back2 = {**stand(.02, .02, -.06, 26, 0, 2, L=(.1, 0, 0), R=(-.07, 0, 8)), 'spine': (8, 0, 44), 'head': (-6, 0, -56), 'armR': (-78, 0, 62), 'foreR': (-70, 0, 20), 'handR': (-10, 0, 0), 'armL': (22, -22, 0), 'foreL': (-50, 0, 0)}
hit2 = {**stand(-.02, -.07, -.075, -14, 0, 5, L=(.02, 0, 10), R=(.14, 0, 0)), 'spine': (8, 0, -22), 'head': (-8, 0, 32), 'armR': (-78, 0, 4), 'foreR': (-6, 0, 0), 'handR': (14, 0, 0), 'armL': (12, -28, 0), 'foreL': (-50, 0, 0), 'cape': (24, 0, 0)}
past2 = {**stand(-.025, -.075, -.08, -22, 0, 5, L=(.02, 0, 16), R=(.14, 0, 0)), 'spine': (5, 0, -40), 'head': (-6, 0, 54), 'armR': (-66, 0, -62), 'foreR': (-14, 0, 0), 'handR': (18, 0, 0), 'armL': (-6, -30, 0), 'foreL': (-56, 0, 0), 'cape': (30, 0, 0)}
animate(rig, 'attack2', .667, keyed((0, G0), (.19, back2, settle), (.32, hit2, snap), (.43, past2, settle), (.6, mix(past2, G0, .15)), (1, G0)))
# The bow stays upright in the outstretched hand while the other one draws
aim_ = lambda pull, rec=0: {**stand(0, .01, -.045, 34, 0, 0, L=(-.06, 0, 0), R=(.1, 0, 0), wide=2), 'spine': (-1 - rec, 0, 30), 'head': (0, 0, -60), 'armR': (-88 - rec, 0, -58), 'foreR': (-3, 0, 0), 'handR': (88 + rec, 0, 0), 'armL': (-86, 0, -58 + pull * 92), 'foreL': (-8, 20 + pull * 104, 0)}
loose = lambda rec: {**aim_(1, rec), 'armL': (-80, -20, 62), 'foreL': (-20, 66, 0)}
animate(rig, 'shoot', .7, keyed((0, G0), (.13, aim_(0), settle), (.29, aim_(1), smooth), (.34, loose(8), settle), (.6, loose(2)), (1, G0)))
animate(rig, 'zap', .7, keyed((0, G0), (.18, {**stand(0, .04, -.05, -20, 0, -4, L=(.05, 0, 0), R=(-.08, 0, 6)), 'spine': (-10, 0, -22), 'head': (4, 0, 36), 'armR': (-24, 24, -14), 'foreR': (-96, 0, 0), 'handR': (62, 0, 0), 'armL': (-64, 0, 6), 'foreL': (-26, 0, 0)}, settle),
    (.32, {**stand(0, -.09, -.08, 18, 0, 8, L=(.18, 0, 0), R=(-.1, 0, 30)), 'spine': (14, 0, 20), 'head': (-14, 0, -30), 'armR': (-86, 0, 14), 'foreR': (-6, 0, 0), 'handR': (66, 0, 0), 'armL': (30, -28, 0), 'foreL': (-50, 0, 0), 'cape': (28, 0, 0)}, snap), (.55, {**stand(0, -.08, -.075, 16, 0, 7, L=(.18, 0, 0), R=(-.1, 0, 26)), 'spine': (12, 0, 17), 'head': (-12, 0, -26), 'armR': (-78, 0, 12), 'foreR': (-10, 0, 0), 'handR': (62, 0, 0), 'armL': (24, -26, 0), 'foreL': (-50, 0, 0), 'cape': (16, 0, 0)}), (1, G0)))
def spin(t):
    u = min(1, max(0, (t - .12) / .7)); u = 1 - (1 - u) ** 1.9 if u > .5 else u * 1.4641; k = min(1, t / .16) * min(1, (1 - t) / .22); k = smooth(k); crouch = sin(pi * min(1, t / .2)) * .05
    p = stand(0, 0, -.05 * k - crouch, 0, 0, 0, L=(.07 * k, .02 * k, 24 * k), R=(-.08 * k, .06 * k, 34 * k), wide=8 * k)
    p.update({'root': (0, 0, -720 * u), 'armR': (-14 * k, 56 * k - 7, 0), 'armL': (-10 * k, -50 * k + 7, 0), 'foreR': (-16 + 8 * k, 0, 0), 'foreL': (-16 - 10 * k, 0, 0), 'spine': (9 * k, -7 * k, 16 * k), 'head': (-6 * k, 5 * k, -26 * k), 'cape': (55 * k, 0, 0)})
    return p
animate(rig, 'spin', .8, spin)
dip = {**stand(z=-.09, tilt=6), 'spine': (20, 0, 0), 'head': (10, 0, 0), 'armR': (-34, 8, 0), 'armL': (-34, -8, 0), 'foreR': (-78, 0, 0), 'foreL': (-78, 0, 0)}
up = {**stand(z=.0, tilt=-3, L=(0, 0, 16), R=(0, 0, 16)), 'armR': (-156, -22, 0), 'armL': (-156, 22, 0), 'foreR': (-16, 0, 0), 'foreL': (-16, 0, 0), 'handR': (10, 0, 0), 'spine': (-13, 0, 0), 'head': (-14, 0, 0), 'cape': (22, 0, 0)}
animate(rig, 'cast', .9, keyed((0, G0), (.2, dip, settle), (.38, up, snap), (.66, mix(up, dip, .08)), (1, R)))
animate(rig, 'hit', .4, keyed((0, R), (.22, {**stand(0, .075, -.05, 12, 0, -8, L=(.04, 0, -8), R=(-.12, 0, 0)), 'spine': (-15, 0, 14), 'head': (16, 4, 10), 'armL': (-44, -14, 0), 'armR': (-26, 20, 0), 'foreL': (-70, 0, -10), 'foreR': (-52, 0, 0)}, settle), (.5, {**stand(0, .03, -.045, 5, 0, 2, L=(.03, 0, 0), R=(-.08, 0, 0)), 'spine': (9, 0, 5), 'head': (-4, 0, 4), 'armL': (-14, 14, 0), 'armR': (-10, -14, 0), 'foreL': (-46, 0, 0), 'foreR': (-40, 0, 0)}), (1, R)))
knees = {**stand(0, .02, -.2, 6, 0, 6, L=(.02, 0, 20), R=(-.06, 0, 40)), 'spine': (24, 4, 8), 'head': (24, 0, 6), 'armL': (-8, 10, 0), 'armR': (4, -10, 0), 'foreL': (-24, 0, 0), 'foreR': (-18, 0, 0)}
fall = {**knees, 'hips@': (0, .06, -.2), 'root': (-34, 0, 0), 'root@': (0, .06, .02), 'spine': (-4, 0, 6), 'head': (-20, 0, 8), 'armL': (-50, -24, 0), 'armR': (-40, 24, 0)}
dead = {'root': (-86, 0, 0), 'root@': (0, .1, .12), 'armL': (-20, -40, 0), 'armR': (-26, 26, 0), 'foreL': (-34, 0, 0), 'foreR': (-14, 0, 0), 'legL': (-6, 9, 0), 'legR': (-22, -10, 0), 'shinR': (38, 0, 0), 'footL': (24, 0, 0), 'footR': (20, 0, 0), 'head': (6, 0, 22), 'spine': (0, 0, 4)}
animate(rig, 'die', 1.1, keyed((0, R), (.16, {**stand(0, .06, -.04, 8, 0, -8, R=(-.1, 0, 0)), 'spine': (-18, 0, 12), 'head': (-10, 0, 10), 'armL': (-30, -30, 0), 'armR': (-30, 30, 0), 'foreL': (-40, 0, 0), 'foreR': (-40, 0, 0)}, settle), (.42, knees), (.6, fall, snap), (.74, dead), (.82, {**dead, 'root': (-82, 0, 0), 'armL': (-30, -34, 0), 'armR': (-38, 20, 0), 'head': (-2, 0, 20)}, settle), (.92, dead, snap), (1, dead)))
def cheer(t):
    """Two hops with a crouch before each and a soft landing."""
    u = (t * 2) % 1; air = max(0, sin(pi * (u - .3) / .5)) if .3 < u < .8 else 0; low = max(0, cos(pi * (u - .16) / .3)) * .07 if u < .31 else max(0, sin(pi * (u - .8) / .2)) * .06 if u > .8 else 0; k = smooth(min(1, t / .15, (1 - t) / .15)); w = sin(t * 4 * pi)
    p = stand(0, 0, -.012 - low * k + .14 * air * k, L=(0, (.14 * air + .04 * air) * k, 34 * air * k), R=(0, (.14 * air + .0 * air) * k, 34 * air * k))
    return {**mix(R, {**R, 'armR': (-150 + low * 300, -18 - 16 * w, 0), 'armL': (-150 + low * 300, 18 - 16 * w, 0), 'foreR': (-24, 0, 0), 'foreL': (-24, 0, 0), 'spine': (-8 + low * 160, 0, 0), 'head': (-12, 6 * w, 0), 'cape': (24 * air, 0, 0)}, k), **p}
animate(rig, 'cheer', 1.5, cheer)
hello = lambda a: {**stand(.02, 0, -.016, 3, -2.5, 0, wide=1), 'spine': (-2, 5, 4), 'head': (-2, 7, 2), 'armL': (-14, -78 - a * .2, 0), 'foreL': (-6, -58 - a, 0), 'handL': (0, -a * .5, 0), 'armR': (3, -8, 0), 'foreR': (-18, 0, -6)}
animate(rig, 'wave', 1.7, keyed((0, R), (.2, hello(-14), settle), (.32, hello(20)), (.44, hello(-14)), (.56, hello(20)), (.7, hello(-6)), (1, R)))
export('hero'); save_blend('hero')

if PREVIEW:
    TINT = {'hair': '#8a4a32', 'top': '#f09ab4', 'legs': '#4f77b8', 'cloak': '#c2383a', 'iris': '#8a5fc0'}
    def colour(n, c):
        mt = material().copy(); nt = mt.node_tree; mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1; mix.inputs[7].default_value = (*rgb(c), 1)
        src = next(x for x in nt.nodes if x.type in ('VERTEX_COLOR', 'COLOR_ATTRIBUTE')); nt.links.new(src.outputs[0], mix.inputs[6]); nt.links.new(mix.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color'])
        for k, o in built.items():
            if k.startswith(n): o.data.materials[0] = mt
    base = ('hands', 'top', 'legs', 'boots')
    studio(620, 700, (0, 0, .95), 4.1, yaw=0, pitch=8)
    shots = [(base + ('hair_bob',), 'idle', 0, 22, '#8a4a32', '#8a5fc0'), (base + ('hair_long',), 'idle', .3, -30, '#b5482f', '#3f8f6a'), (base + ('hair_short',), 'run', .2, 35, '#f2cf62', '#2f7fc0'), (base + ('hair_tail',), 'idle', .5, 150, '#3b3450', '#5c5c6c'),
             (('ranger', 'ranger_hat', 'hair_hat'), 'idle', 0, 25, '#33303f', '#7a62b8'), (('knight', 'knight_hat', 'cloak'), 'attack', .28, -25, '#8a4a32', '#d0473f'), (('mage', 'mage_hat', 'hair_hat'), 'cast', .5, 20, '#efeaf2', '#5a5560'), (base + ('hair_bob',), 'idle', 0, 180, '#8a4a32', '#8a5fc0')]
    if os.environ.get('CLOSE'): studio(620, 700, (0, 0, 1.25), 1.9, yaw=0, pitch=6); shots = [(w, 'idle', 0, y, h, e) for (w, _, _, _, h, e), y in zip(shots, (0, -25, 20, 90, 0, 0, 0, 140))]
    for i, (w, an, t, yaw, hc, ec) in enumerate(shots):
        for n, c in {**TINT, 'hair': hc, 'iris': ec}.items(): colour(n, c)
        for n, o in built.items(): o.hide_render = n not in w + ('skin', 'iris', 'hair_brow')
        rig.rotation_euler.z = math.radians(yaw); play(rig, an, t); shot(f'{PREVIEW}/hero{i}.png')
