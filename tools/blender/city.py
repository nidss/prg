"""Buildings of the ten towns: a modern city each, shaped after the part of AI its quests are about.
Every town has its own houses, hall, centrepiece, gate and small things under the same object names, so the game can swap a set in.
Fronts face -y. Colours marked with lit() are lamps that glow in the game."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
objs = []
rng = np.random.default_rng(11)
def new(name, **k): m = Model(name); m.kw = k; objs.append(m); return m
def mix(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * t)
def dark(c, t=.25): return mix(c, '#10131c', t)
def pale(c, t=.2): return mix(c, '#ffffff', t)

class P:
    """Palette of the town being built."""
    wall = wall2 = trim = base = roof = metal = glass = a = b = green = '#ffffff'
def palette(wall, wall2, trim, base, roof, a, b, glass='#2c4058', metal='#a9b3bf', green='#5f8f4c'):
    P.wall, P.wall2, P.trim, P.base, P.roof, P.a, P.b, P.glass, P.metal, P.green = wall, wall2, trim, base, roof, lit(a), lit(b), glass, metal, green
    SHINE[glass] = .72; SHINE[metal] = .6

# --- solids -------------------------------------------------------------------------------------------
def loft(m, rings, color, top=None, smooth=True, cap=True):
    """Skin over closed rings of points, from the bottom up."""
    c, t = rgb(color), rgb(top if top else color); a = 1 - (SHINE.get(color, 0) if isinstance(color, str) else 0); at = 1 - (SHINE.get(top, 0) if isinstance(top, str) else 0) if top else a
    lines = [[m.bm.verts.new(p) for p in r] for r in rings]
    for r in lines:
        for v in r: v[m.col] = (*c, a)
    n = len(lines[0])
    for lo, hi in zip(lines, lines[1:]):
        for i in range(n): m.bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i])).smooth = smooth
    out = [v for r in lines for v in r]
    if cap:
        for r, up in ((lines[0], 0), (lines[-1], 1)):
            vs = [m.bm.verts.new(v.co) for v in r]
            for v in vs: v[m.col] = (*(t if up else c), at if up else a)
            m.bm.faces.new(vs if up else vs[::-1]).smooth = False; out += vs
    return out
def outline(w, d, r, n=5):
    r = min(r, w / 2 - .001, d / 2 - .001)
    return [(sx * (w / 2 - r) + r * cos(a0 + i * pi / 2 / n), sy * (d / 2 - r) + r * sin(a0 + i * pi / 2 / n)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)) for i in range(n + 1)]
def slab(m, x, y, z, w, d, h, color, r=.45, top=None, b=.12, taper=1., n=5):
    """A block with round corners, softened along its upper edge. Stands on z."""
    ring = lambda k, zz, i=0: [(x + u * k * (1 - 2 * i / w), y + v * k * (1 - 2 * i / d), zz) for u, v in outline(w, d, r, n)]
    b = min(b, h * .45); rs = [ring(1, z), ring(taper, z + h - b)] + ([ring(taper, z + h - b * .35, b * .3), ring(taper, z + h, b)] if b else [])
    return loft(m, rs, color, top or pale(color, .1))
def drum(m, x, y, z, r, h, color, top=None, b=.1, r2=None, n=20):
    r2 = r if r2 is None else r2; ring = lambda q, zz: [(x + cos(i * tau / n) * q, y + sin(i * tau / n) * q, zz) for i in range(n)]; b = min(b, h * .45)
    return loft(m, [ring(r, z), ring(r2, z + h - b)] + ([ring(r2 - b * .3, z + h - b * .35), ring(max(.01, r2 - b), z + h)] if b else []), color, top or pale(color, .1))
def dome(m, x, y, z, r, color, sq=1., top=None, n=20, k=6):
    return loft(m, [[(x + cos(i * tau / n) * r * cos(j * pi / 2 / k), y + sin(i * tau / n) * r * cos(j * pi / 2 / k), z + sin(j * pi / 2 / k) * r * sq) for i in range(n)] for j in range(k)] + [[(x + cos(i * tau / n) * r * .06, y + sin(i * tau / n) * r * .06, z + r * sq) for i in range(n)]], color, top)
def ring(m, x, y, z, R, r, color, tilt=(0, 0, 0), n=28, k=6, part=1., start=0.):
    """A torus, or part of one, lying flat before it is tilted."""
    M = Matrix.Translation((x, y, z)) @ Euler([math.radians(a) for a in tilt]).to_matrix().to_4x4(); whole = part >= 1; cnt = n if whole else max(3, int(n * part) + 1); c = rgb(color); al = 1 - SHINE.get(color, 0)
    vs = [[m.bm.verts.new(M @ Vector(((R + r * cos(j * tau / k)) * cos(a), (R + r * cos(j * tau / k)) * sin(a), r * sin(j * tau / k)))) for j in range(k)] for a in (start * tau + i * tau * (1 if whole else part) / (n if whole else cnt - 1) for i in range(cnt))]
    for q in vs:
        for v in q: v[m.col] = (*c, al)
    for i in range(cnt if whole else cnt - 1):
        for j in range(k): m.bm.faces.new((vs[i][j], vs[(i + 1) % cnt][j], vs[(i + 1) % cnt][(j + 1) % k], vs[i][(j + 1) % k])).smooth = True
    if not whole: m.bm.faces.new(vs[0]).smooth = False; m.bm.faces.new(vs[-1][::-1]).smooth = False
def tube(m, pts, r, color, n=8):
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('Z', 'Y').to_euler(); m.cone(a, r, r, d.length, color, rot=tuple(math.degrees(v) for v in q), n=n)
    for p in pts[1:-1]: m.ball(p, r * 1.02, color, n=n)
def gem(m, x, y, z, r, h, c, c2, n=6):
    m.cone((x, y, z), .01, r, h * .4, c, n=n, smooth=False, top=mix(c, c2, .5)); m.cone((x, y, z + h * .4), r, .01, h * .6, mix(c, c2, .4), n=n, smooth=False, top=c2)
def moved(m, f, x=0, y=0, z=0, turn=0., tilt=0., size=1.):
    """Draw something, then put it somewhere else."""
    old = set(m.bm.verts); f(); vs = [v for v in m.bm.verts if v not in old]
    bmesh.ops.transform(m.bm, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Scale(size, 4), verts=vs)

# --- things on a wall ----------------------------------------------------------------------------------------
class Face:
    """One side of a building: u runs to the right as you look at it, z up. `off` is how far the wall is from the middle, `ang` which side it is (90: right)."""
    def __init__(s, m, off, ang=0, x=0, y=0): s.m, s.off, s.T = m, off, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(ang), 4, 'Z')
    def _put(s, vs): bmesh.ops.transform(s.m.bm, matrix=s.T, verts=[v for v in vs if v.is_valid]); return s
    def box(s, u, z, w, h, c, out=.0, th=.08, rot=0, bevel=0., top=None): return s._put(s.m.box((u, -s.off - out - th / 2 + .02, z), (w, th, h), c, rot=(0, rot, 0), bevel=bevel, top=top))
    def disc(s, u, z, r, c, out=0., th=.08, n=24, top=None, r2=None):
        vs = s.m.cone((u, -s.off - out + .02, z), r, r2 or r, th, c, rot=(90, 0, 0), n=n, top=top); return s._put(vs)
    def seg(s, a, b, t, c, out=.06, th=.05): d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d); return s.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, L + t * .6, t, c, out, th, rot=-math.degrees(math.atan2(d[1], d[0])))
    def line(s, pts, t, c, out=.06): [s.seg(a, b, t, c, out) for a, b in zip(pts, pts[1:])]; return s
    def hoop(s, u, z, R, r, c, out=.05, part=1., start=0.): old = set(s.m.bm.verts); ring(s.m, u, -s.off - out, z, R, r, c, (90, 0, 0), part=part, start=start); return s._put([v for v in s.m.bm.verts if v not in old])
    def glass(s, u, z, w, h, c=None, frame=True):
        if frame: s.box(u, z, w + .14, h + .14, P.trim, 0, .07, bevel=.02)
        s.box(u, z, w, h, c or P.glass, .05, .05, top=pale(P.glass, .22) if not c else None); return s
    def lamps(s, u, z, w, h, cols, rows, c=None, gap=.32, on=.6):
        """A block of small windows, some of them lit."""
        for i in range(cols):
            for j in range(rows): s.box(u - w / 2 + (i + .5) * w / cols, z - h / 2 + (j + .5) * h / rows, w / cols * (1 - gap), h / rows * (1 - gap), (c or P.b) if (i * 7 + j * 5 + int(u * 3)) % 10 < on * 10 else P.glass, .02, .06)
        return s
    def door(s, u=0., z=0., w=1.1, h=1.9, c=None):
        s.box(u, z + h / 2 + .05, w + .3, h + .22, P.trim, 0, .14, bevel=.04); s.box(u - w / 4, z + h / 2, w / 2 - .03, h, P.glass, .12, .05, top=pale(P.glass, .3)); s.box(u + w / 4, z + h / 2, w / 2 - .03, h, P.glass, .12, .05, top=pale(P.glass, .3))
        s.box(u, z + h + .04, w, .07, c or P.a, .13, .05); s.box(u, z + .06, w + .5, .12, P.base, 0, .6, bevel=.03); return s
    def screen(s, u, z, w, h, kind, c=None, c2=None, out=0.):
        """A dark display with a picture of light on it."""
        a, b = c or P.a, c2 or P.b; q = min(w, h); s.box(u, z, w + .16, h + .16, P.trim, out, .12, bevel=.04); s.box(u, z, w, h, '#141c2c', out + .11, .03, top='#22304a'); o = out + .14; t = q * .07; X = lambda x: u + x * w / 2; Z = lambda y: z + y * h / 2; L = lambda pts, col=a, k=1.: s.line([(X(x), Z(y)) for x, y in pts], t * k, col, o)
        if kind == 'bars': [s.box(X(-.7 + i * .28), z - h * .4 + h * v / 2, w * .09, h * v, a if i % 2 else b, o, .04) for i, v in enumerate((.3, .55, .4, .75, .62, .8))]
        if kind == 'wave': [s.box(X(-.85 + i * .155), z, w * .04, h * (.12 + .7 * abs(sin(i * 1.3 + .6)) * sin(pi * (i + .5) / 12)), a if i % 3 else b, o, .04) for i in range(12)]
        if kind == 'prompt': L([(-.7, .45), (-.35, 0), (-.7, -.45)]); s.box(X(.2), Z(-.42), w * .34, t * 1.2, b, o, .04)
        if kind == 'code': [s.box(X(-.75 + ind * .2) + w * ln / 2, Z(.72 - i * .29), w * ln, h * .07, (a, b, '#8fa3c8')[(i * 2) % 3], o, .04) for i, (ind, ln) in enumerate(((0, .34), (1, .5), (1, .28), (2, .42), (1, .36), (0, .2)))]
        if kind == 'chat': s.box(X(-.18), Z(.38), w * .56, h * .3, a, o, .04, bevel=.02); s.box(X(-.6), Z(.0), w * .08, h * .16, a, o, .04, rot=35); s.box(X(.2), Z(-.46), w * .5, h * .26, b, o, .04, bevel=.02); [s.box(X(-.42 + i * .22), Z(.38), w * .05, w * .05, '#141c2c', o + .02, .04) for i in range(3)]
        if kind == 'eye': L([(-.8, 0), (-.4, .42), (0, .55), (.4, .42), (.8, 0), (.4, -.42), (0, -.55), (-.4, -.42), (-.8, 0)]); s.disc(u, z, q * .17, b, o, .05)
        if kind == 'pic': s.disc(X(.45), Z(.4), q * .13, b, o, .04); L([(-.85, -.6), (-.35, .2), (0, -.3), (.3, .05), (.85, -.6), (-.85, -.6)])
        if kind == 'graph':
            N = [(-.7, .5), (-.7, -.5), (0, .7), (0, 0), (0, -.7), (.7, .35), (.7, -.35)]
            for i in range(2):
                for j in range(2, 5): L([N[i], N[j]], '#6f86ac', .35)
            for i in range(2, 5):
                for j in range(5, 7): L([N[i], N[j]], '#6f86ac', .35)
            for i, (x, y) in enumerate(N): s.disc(X(x), Z(y), q * .085, b if 1 < i < 5 else a, o + .02, .05, n=12)
        if kind == 'face': [s.box(X(d * .35), Z(.2), q * .12, q * .22, a, o, .04, bevel=.02) for d in (-1, 1)]; L([(-.35, -.3), (-.15, -.5), (.15, -.5), (.35, -.3)], b)
        if kind == 'gauge': s.hoop(u, Z(-.3), q * .42, t * .6, a, o, .5, 0.); s.seg((u, Z(-.3)), (u + q * .24, Z(-.3) + q * .26), t, b, o); s.disc(u, Z(-.3), t * 1.1, b, o, .05, n=12)
        if kind == 'heart': L([(-.75, 0), (-.35, 0), (-.18, .55), (.05, -.6), (.22, .25), (.32, 0), (.75, 0)])
        if kind == 'merge': L([(-.45, -.75), (-.45, .75)]); L([(-.45, -.35), (.4, .15), (.4, .7)], b); [s.disc(X(x), Z(y), q * .09, k, o + .02, .05, n=12) for x, y, k in ((-.45, -.7, a), (-.45, .7, a), (.4, .7, b))]
        return s

# --- things on a roof or beside a door ---------------------------------------------------------------------------
def solar(m, x, y, z, w=1.5, d=.95, tilt=24, turn=0):
    def f():
        m.box((0, 0, .08), (w, d, .06), '#24385e', rot=(tilt, 0, 0), bevel=.01, top='#35548a'); [m.box((-w / 2 + (i + 1) * w / 4, -.0, .12), (.03, d, .03), P.metal, rot=(tilt, 0, 0), bevel=0) for i in range(3)]; [m.box((s * w * .35, d * .25, -.05), (.06, .06, .3), P.trim, bevel=0) for s in (1, -1)]
    moved(m, f, x, y, z + d * .2, turn)
def antenna(m, x, y, z, h=1.4, c=None): m.cone((x, y, z), .06, .025, h, P.metal, n=6); [m.box((x, y, z + h * k), (.42 * (1.2 - k), .04, .04), P.metal, bevel=0) for k in (.55, .75)]; m.ball((x, y, z + h), .075, c or P.a, n=8)
def dish(m, x, y, z, r=.5, turn=0, tilt=40, c=None):
    def f(): loft(m, [[(cos(i * tau / 16) * q, sin(i * tau / 16) * q, zz) for i in range(16)] for q, zz in ((r * .1, 0), (r * .6, r * .12), (r, r * .36), (r * .94, r * .36), (r * .55, r * .17), (r * .1, r * .08))], P.metal); m.cone((0, 0, r * .05), .025, .02, r * .6, P.trim, n=5); m.ball((0, 0, r * .66), .06 + r * .04, c or P.a, n=8)
    m.cone((x, y, z), .08, .06, r * .7, P.trim, n=6); moved(m, f, x, y, z + r * .6, turn, tilt)
def green(m, x, y, z, w, d, n=6):
    m.box((x, y, z + .1), (w, d, .22), P.trim, bevel=.03, top='#4a3a2e'); [m.rock((x - w / 2 + (i + .5) * w / n, y + rng.uniform(-.2, .2) * d, z + .28), min(d * .42, .24) * rng.uniform(.8, 1.15), P.green, seed=i, rough=.12, top=pale(P.green, .22)) for i in range(n)]
def cooler(m, x, y, z, s=.8): m.box((x, y, z + s * .3), (s, s, s * .6), P.metal, bevel=.05); m.cone((x, y, z + s * .6), s * .36, s * .36, .03, P.trim, n=14); [m.box((x, y, z + s * .62), (s * .66, .05, .03), P.metal, rot=(0, 0, a), bevel=0) for a in (0, 60, 120)]
def plinth(m, w, d, h=.3, r=.6): slab(m, 0, 0, 0, w + .5, d + .5, h, P.base, r, b=.06); return h
def leds(F, u, z, n, gap=.16, s=.08): [F.box(u + (i - (n - 1) / 2) * gap, z, s, s, (P.a, P.b, P.a, '#8fa3c8')[(i + int(z * 7)) % 4], .05, .04) for i in range(n)]
def bubble(m, w, h, d, z, c, tail=-1):
    """A speech bubble standing up, its tail at the lower left (-1) or right."""
    b, L = w / 2, min(h, w) * .3; pts = [(sx * (b - L) + L * cos(a0 + i * pi / 10), z + h / 2 + sz * (h / 2 - L) + L * sin(a0 + i * pi / 10)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)) for i in range(6)]
    k = .1; mid = lambda q: [((x) * q, (zz - z - h / 2) * q + z + h / 2) for x, zz in pts]
    def at(ps, y): return [(x, y, zz) for x, zz in ps]
    loft(m, [at(mid(.96), d / 2), at(mid(1), d / 2 - k), at(mid(1), -d / 2 + k), at(mid(.96), -d / 2)], c, pale(c, .08)); m.prism([(tail * w * .18, z + .12), (tail * w * .42, z + .3), (tail * w * .46, z - h * .2)], -d * .3, d * .3, c)
def cylinder_stack(m, x, y, z, r, n, h, c, gap=.12, glow=True):
    for i in range(n): drum(m, x, y, z + i * (h + gap), r, h, c if i % 2 == 0 else P.wall2, b=.08, n=24); (drum(m, x, y, z + i * (h + gap) + h - .02, r * .93, gap + .04, P.a if i % 2 == 0 else P.b, b=0, n=24) if glow and i < n - 1 else None)
    return z + n * (h + gap) - gap
def steps(m, w, y, n=3, h=.14): [m.box((0, y - i * .3, (n - i) * h / 2), (w + i * .3, .34, (n - i) * h), P.base, bevel=.02) for i in range(n)]

def shop(m, col, cols, kind='chat', w=4.6, d=3.6, h=3.0, r=.4, z=.3):
    """The body of a shop: an open counter under a lit canopy."""
    plinth(m, w, d, z, r + .1); slab(m, 0, 0, z, w, d, h, col, r); F = Face(m, d / 2); F.box(-.7, z + 1.35, 2.5, 1.2, '#141c2c', -.02, .06, top='#2a3a58'); F.box(-.7, z + .66, 2.7, .16, P.trim, 0, .7, bevel=.03, top=P.metal); F.box(-.7, z + 1.62, 2.4, .05, P.b, .04, .05)
    [m.box((-1.7 + i * .5, -d / 2 - .4, z + .9), (.34, .34, .32), cols[i % len(cols)], rot=(0, 0, i * 9), bevel=.05, top=pale(cols[i % len(cols)], .25)) for i in range(5)]
    m.box((-.7, -d / 2 - .55, z + 2.12), (2.9, 1.2, .1), P.trim, bevel=.03, rot=(7, 0, 0)); F.box(-.7, z + 2.06, 2.9, .09, P.a, 1.1, .05); F.door(1.45, z, .9, 1.9); F.screen(-.7, z + 2.62, 1.9, .5, kind); return F

def common(gate='arch', wall='panel', turret='mast', lamp='arm', cols=('#d8604a', '#e0a840', '#6fae58')):
    """Gate, walls, lamps, stalls and the other small things, in the town's colours."""
    m = new('gate')
    if gate == 'arch':
        for s in (1, -1): slab(m, s * 3.6, 0, 0, 1.9, 1.9, 5.4, P.wall, .5, taper=.9); slab(m, s * 3.6, 0, 0, 2.4, 2.4, .5, P.base, .6); [Face(m, .93, a, s * 3.6).box(0, 2.6, .16, 3.4, P.a, .0, .05) for a in (0, 180)]
        ring(m, 0, 0, 3.4, 3.6, .36, P.trim, (90, 0, 0), part=.5); ring(m, 0, -.32, 3.4, 3.6, .07, P.a, (90, 0, 0), part=.5); ring(m, 0, .32, 3.4, 3.6, .07, P.a, (90, 0, 0), part=.5)
    if gate == 'pylon':
        for s in (1, -1): m.prism([(s * 2.6, 0), (s * 4.6, 0), (s * 4.0, 6.6), (s * 3.3, 6.6)], -.8, .8, P.wall, top=P.wall2); m.box((s * 3.6, 0, .2), (2.5, 2.2, .4), P.base, bevel=.06); [Face(m, .8, a).box(s * 3.6 * (1 if a == 0 else -1), 3.2, .5, 4.2, P.trim, 0, .06).box(s * 3.6 * (1 if a == 0 else -1), 3.2, .14, 3.8, P.a, .05, .05) for a in (0, 180)]
        m.box((0, 0, 5.6), (6.4, .5, .3), P.trim, bevel=.05); m.box((0, 0, 5.4), (6.0, .3, .08), P.b, bevel=0)
    if gate == 'screen':
        for s in (1, -1): slab(m, s * 3.6, 0, 0, 1.7, 1.7, 5.0, P.wall, .25); slab(m, s * 3.6, 0, 0, 2.2, 2.2, .45, P.base, .3)
        slab(m, 0, 0, 4.7, 9.4, 1.5, 1.9, P.trim, .3); [Face(m, .75, a).screen(0, 5.65, 7.6, 1.2, k) for a, k in ((0, 'wave'), (180, 'code'))]
    if gate == 'hoop':
        ring(m, 0, 0, 2.3, 4.0, .5, P.wall, (90, 0, 0), n=36, part=.72, start=-.11); [ring(m, 0, y, 2.3, 4.0, .1, P.a, (90, 0, 0), n=36, part=.7, start=-.1) for y in (-.46, .46)]; [slab(m, s * 3.6, 0, 0, 1.9, 2.0, .8, P.base, .4) for s in (1, -1)]
    if gate == 'bracket':
        for s in (1, -1): m.box((s * 3.9, 0, 3.0), (.9, 1.4, 6.0), P.wall, bevel=.1); [m.box((s * 3.3, 0, z), (1.9, 1.4, .8), P.wall, bevel=.1) for z in (.4, 5.7)]; m.box((s * 4.4, 0, 3.0), (.7, 1.5, 1.1), P.wall2, bevel=.1, rot=(0, 45, 0)); [Face(m, .7, a).box(s * 3.9 * (1 if a == 0 else -1), 3, .16, 4.2, P.a, 0, .05) for a in (0, 180)]
    m = new('wall')
    if wall == 'panel':
        slab(m, 0, 0, 0, 8.05, .9, .5, P.base, .05, b=.05); [slab(m, -3 + i * 2, 0, .4, 1.86, .42, 1.9, P.wall if i % 2 else P.wall2, .15) for i in range(4)]; m.box((0, 0, .62), (8, .5, .09), P.a, bevel=0); [m.box((x, 0, 1.3), (.26, .62, 2.6), P.trim, bevel=.05) for x in (-4, 0, 4)]; green(m, 0, 0, 2.2, 7.4, .5, 12)
    if wall == 'glass':
        slab(m, 0, 0, 0, 8.05, .8, .45, P.base, .05, b=.05); [m.box((-3.5 + i, 0, .4 + (.7 + .5 * abs(sin(i * 1.7)))), (.92, .16, 1.4 + abs(sin(i * 1.7))), (P.wall, P.glass, P.wall2, P.glass)[i % 4], bevel=.03) for i in range(8)]; m.box((0, 0, .5), (8, .3, .07), P.a, bevel=0)
    if wall == 'rack':
        slab(m, 0, 0, 0, 8.05, 1.1, .3, P.base, .05, b=.05)
        for i in range(4):
            x = -3 + i * 2; m.box((x, 0, 1.4), (1.8, .8, 2.3), P.trim, bevel=.05, top=P.wall2)
            for a in (0, 180): F = Face(m, .4, a); [(F.box(x * (1 if a == 0 else -1), .6 + j * .42, 1.5, .28, dark(P.wall, .3), 0, .06), leds(F, x * (1 if a == 0 else -1) + .4, .6 + j * .42, 4, .14, .07)) for j in range(5)]
    if wall == 'pipe':
        slab(m, 0, 0, 0, 8.05, 1.5, 2.2, P.wall, .05, taper=.94); [tube(m, [(-4, y, z), (4, y, z)], .2, P.metal) for y, z in ((-.78, 1.2), (.78, 1.2), (0, 2.6))]; [ring(m, x, 0, 2.6, .22, .06, P.trim, (0, 90, 0), n=12) for x in (-3, -1, 1, 3)]; [m.box((x, 0, 2.3), (.3, .7, .5), P.trim, bevel=.05) for x in (-2, 2)]; [Face(m, .74, a).box(0, 1.75, 7.6, .08, P.a, 0, .06) for a in (0, 180)]
    if wall == 'blade':
        slab(m, 0, 0, 0, 8.05, 1.0, .5, P.base, .05, b=.05); [m.prism([(-4 + i * 2, .4), (-2.1 + i * 2, .4), (-2.1 + i * 2, 2.1), (-3.1 + i * 2, 3.0), (-4 + i * 2, 2.1)], -.24, .24, P.wall if i % 2 else P.wall2, top=pale(P.wall, .12)) for i in range(4)]; m.box((0, 0, .66), (8, .56, .08), P.a, bevel=0)
    m = new('turret')
    if turret == 'mast': drum(m, 0, 0, 0, 1.6, .6, P.base, n=16); drum(m, 0, 0, .5, 1.25, 3.6, P.wall, r2=1.05); drum(m, 0, 0, 4.0, 1.5, .5, P.trim); drum(m, 0, 0, 4.5, 1.2, .8, P.glass); drum(m, 0, 0, 5.25, 1.5, .28, P.roof); antenna(m, 0, 0, 5.5, 2.0); ring(m, 0, 0, 4.25, 1.52, .06, P.a)
    if turret == 'turbine':
        drum(m, 0, 0, 0, 1.3, .5, P.base, n=16); m.cone((0, 0, .4), .5, .22, 8.0, P.wall, n=14, top='#e6e2d8'); m.box((0, -.2, 8.5), (.6, 1.3, .55), P.trim, bevel=.1); m.ball((0, -.95, 8.5), .3, P.a, n=10)
        for a in (20, 140, 260): m.box((sin(math.radians(a)) * 1.75, -.95, 8.5 + cos(math.radians(a)) * 1.75), (.34, .07, 3.2), '#e6e2d8', rot=(0, a, 0), bevel=.03, taper=.4)
    if turret == 'tank': drum(m, 0, 0, 0, 1.75, .4, P.base); z = cylinder_stack(m, 0, 0, .4, 1.45, 3, 1.25, P.wall); drum(m, 0, 0, z, 1.1, .3, P.trim); antenna(m, .4, 0, z + .3, 1.2)
    if turret == 'chimney': m.cone((0, 0, 0), 1.7, 1.05, 3.6, P.wall, n=20); m.cone((0, 0, 3.6), 1.05, 1.3, 1.8, P.wall, n=20, top=P.wall2); ring(m, 0, 0, 5.4, 1.28, .12, P.trim); drum(m, 0, 0, 5.2, 1.12, .12, P.a, b=0); [ring(m, 0, 0, z, r, .06, P.a) for z, r in ((1.6, 1.44), (3.5, 1.1))]
    if turret == 'spike': m.cone((0, 0, 0), 1.6, 1.2, 3.4, P.wall, n=6, smooth=False); m.cone((0, 0, 3.4), 1.2, 1.5, .5, P.trim, n=6, smooth=False); gem(m, 0, 0, 3.8, 1.0, 3.4, P.a, pale(P.a, .4))
    m = new('lamp', ao=.3)
    if lamp == 'arm': m.cone((0, 0, 0), .2, .13, .3, P.trim, n=10); m.cone((0, 0, .25), .07, .05, 2.7, P.trim, n=8); m.box((.35, 0, 2.95), (.85, .16, .08), P.trim, bevel=.03); m.box((.42, 0, 2.89), (.55, .11, .05), P.b, bevel=0)
    if lamp == 'ball': m.cone((0, 0, 0), .2, .12, .3, P.trim, n=10); m.cone((0, 0, .25), .06, .05, 2.2, P.trim, n=8); m.ball((0, 0, 2.65), .24, P.b, n=14); ring(m, 0, 0, 2.65, .34, .03, P.metal, (20, 0, 0), n=18)
    if lamp == 'post': slab(m, 0, 0, 0, .34, .34, 2.3, P.trim, .08, b=.04); [Face(m, .17, a).box(0, 1.5, .12, 1.2, P.b, 0, .03) for a in (0, 90, 180, 270)]
    if lamp == 'fork': m.cone((0, 0, 0), .2, .13, .3, P.trim, n=6, smooth=False); m.box((0, 0, 1.3), (.12, .12, 2.4), P.trim, bevel=.02); [m.box((s * .28, 0, 2.65), (.08, .1, .8), P.trim, rot=(0, s * 24, 0), bevel=.02) for s in (1, -1)]; m.box((0, 0, 2.8), (.3, .06, .3), P.b, rot=(0, 45, 0), bevel=0)
    for nm, c in (('stall_red', P.a), ('stall_blue', P.b)):
        m = new(nm); slab(m, 0, -.1, 0, 2.6, 1.1, .95, P.wall, .3, top=P.metal); F = Face(m, .65); F.box(0, .5, 1.9, .09, c, 0, .05); [m.box((-.8 + i * .54, -.2, 1.08), (.36, .4, .26), cols[(i + (nm[6] == 'b')) % len(cols)], bevel=.05, rot=(0, 0, i * 11)) for i in range(4)]
        [m.cone((s * 1.15, .55, 0), .06, .06, 2.4, P.trim, n=8) for s in (1, -1)]; slab(m, 0, 0, 2.35, 2.9, 1.9, .16, P.roof, .35, b=.05); m.box((0, -.93, 2.42), (2.3, .06, .07), c, bevel=0); Face(m, -.6).screen(0, 1.7, 1.5, .6, 'bars' if nm[6] == 'b' else 'chat', out=.02)
    m = new('crate'); m.box((0, 0, .4), (.8, .8, .78), P.wall2, bevel=.06, top=pale(P.wall2, .15)); [Face(m, .4, a).box(0, .4, .5, .08, P.a, 0, .04).box(0, .68, .6, .05, P.trim, 0, .03) for a in (0, 90, 180, 270)]
    m = new('barrel'); drum(m, 0, 0, 0, .36, .95, P.trim, n=14); drum(m, 0, 0, .3, .375, .3, P.metal, b=0, n=14); ring(m, 0, 0, .72, .365, .03, P.b, n=14)
    m = new('bench'); slab(m, 0, 0, .36, 1.8, .5, .12, P.wall, .2, b=.04); [slab(m, x, 0, 0, .3, .4, .38, P.trim, .08, b=.02) for x in (-.6, .6)]; m.box((0, 0, .33), (1.5, .3, .04), P.b, bevel=0)
    m = new('fence'); [m.box((x, 0, .5), (.12, .12, 1.0), P.trim, bevel=.03) for x in (-1, 1)]; m.box((0, 0, .82), (2.05, .07, .1), P.metal, bevel=.02); m.box((0, 0, .5), (2.0, .05, .05), P.a, bevel=0)
    m = new('signpost'); m.cone((0, 0, 0), .16, .1, .2, P.base, n=8); m.cone((0, 0, 0), .06, .05, 2.4, P.trim, n=8); F = Face(m, .05); F.box(.35, 1.95, 1.2, .36, P.trim, 0, .08, bevel=.04).box(.25, 1.95, .7, .07, P.a, .08, .03).line([(.62, 2.07), (.8, 1.95), (.62, 1.83)], .06, P.a, .08); F.box(-.35, 1.45, 1.1, .34, P.trim, 0, .08, bevel=.04).box(-.25, 1.45, .6, .07, P.b, .08, .03).line([(-.6, 1.56), (-.76, 1.45), (-.6, 1.34)], .06, P.b, .08)
    m = new('board'); [m.cone((x, 0, 0), .07, .07, 1.2, P.trim, n=8) for x in (-.8, .8)]; Face(m, .0).screen(0, 1.6, 2.1, 1.2, 'code'); m.box((0, .06, 1.6), (2.2, .1, 1.3), P.trim, bevel=.04)
    m = new('portal'); [drum(m, 0, 0, i * .15, 2.3 - i * .3, .16, P.base if i % 2 else P.trim, n=6 if i == 0 else 24, b=.03) for i in range(3)]; ring(m, 0, 0, 2.35, 1.78, .24, P.wall, (90, 0, 0), n=32, k=8); [ring(m, 0, y, 2.35, 1.72, .06, P.a, (90, 0, 0), n=32) for y in (-.22, .22)]
    for i in range(8): a = i * tau / 8 + .39; m.box((cos(a) * 1.95, 0, 2.35 + sin(a) * 1.95), (.34, .62, .34), P.trim, rot=(0, -math.degrees(a), 0), bevel=.06)
    [m.box((s * 1.5, 0, .55), (.6, .9, .8), P.trim, bevel=.08) for s in (1, -1)]
    m = new('screen'); m.box((0, 0, .15), (1.6, .8, .3), P.base, bevel=.08); m.box((0, .1, 1.2), (.3, .2, 2.2), P.trim, bevel=.04); m.box((0, .0, 3.0), (3.5, .24, 2.1), P.trim, bevel=.06); Face(m, .12).screen(0, 3.0, 3.2, 1.8, 'graph'); Face(m, .12, 180).screen(0, 3.0, 3.2, 1.8, 'wave')
    m = new('rack'); slab(m, 0, 0, 0, 1.9, 1.2, .16, P.base, .1, b=.03); m.box((0, 0, 1.45), (1.7, 1.0, 2.6), P.trim, bevel=.06, top=P.wall2)
    for a in (0, 180): F = Face(m, .5, a); [(F.box(0, .45 + j * .37, 1.45, .28, dark(P.wall2, .35), 0, .05), leds(F, .35, .45 + j * .37, 4, .14, .07), F.box(-.4, .45 + j * .37, .5, .05, P.metal, .05, .02)) for j in range(6)]
    m = new('pad'); drum(m, 0, 0, 0, 1.4, .16, P.base, b=.04); ring(m, 0, 0, .17, 1.1, .04, P.a); [m.box((x, 0, .17), (.14, .9, .03), P.b, bevel=0) for x in (-.35, .35)]; m.box((0, 0, .17), (.7, .14, .03), P.b, bevel=0)
    m = new('flyer', ao=.2); slab(m, 0, 0, 0, .9, .62, .3, P.wall, .22, b=.1); m.ball((0, -.3, .13), .11, P.a, n=10); m.box((0, 0, -.18), (.42, .42, .3), P.wall2, bevel=.05)
    for x in (-1, 1):
        for y in (-1, 1): m.box((x * .42, y * .34, .2), (.5, .07, .06), P.trim, rot=(0, 0, x * y * 38), bevel=.01); ring(m, x * .66, y * .52, .27, .26, .03, P.trim, n=14); m.cone((x * .66, y * .52, .26), .23, .23, .015, '#c8d4e4', n=14)
    m = new('deck', ao=.3); [m.box((-4.5 + (i + .5) * .6, 0, .08), (.56, 4.2, .14), mix(P.base, P.wall2, .3 + .3 * (i % 2)), bevel=.02) for i in range(15)]; [m.box((0, s * 1.4, -.12), (9, .3, .3), P.trim, bevel=.03) for s in (1, -1)]
    for s in (1, -1): [m.box((x, s * 2.05, .55), (.1, .1, .95), P.trim, bevel=.02) for x in (-4.3, -2.15, 0, 2.15, 4.3)]; m.box((0, s * 2.05, 1.02), (8.9, .12, .1), P.metal, bevel=.03); m.box((0, s * 2.05, .2), (8.9, .06, .06), P.a, bevel=0)
    m = new('bridge'); L, H, W = 12., 1.15, 4.2; arc = lambda x: H * (1 - (2 * x / L) ** 2)   # over the river; the game walks along the same curve
    for i in range(18):
        x = -L / 2 + (i + .5) * L / 18; q = math.degrees(math.atan(-8 * H * x / L ** 2)); m.box((x, 0, arc(x) + .02), (L / 18 * 1.02, W, .24), mix(P.base, P.wall2, .25 + .3 * (i % 2)), rot=(0, -q, 0), bevel=.02)
        for s in (1, -1): m.box((x, s * W / 2, arc(x) + .1), (L / 18 * 1.05, .4, .5), P.trim, rot=(0, -q, 0), bevel=.03); m.box((x, s * (W / 2 - .2), arc(x) + .22), (L / 18 * 1.05, .05, .07), P.a, rot=(0, -q, 0), bevel=0); m.box((x, s * W / 2, arc(x) + .95), (L / 18 * 1.05, .1, .09), P.metal, rot=(0, -q, 0), bevel=0); (m.box((x, s * W / 2, arc(x) + .6), (.09, .09, .75), P.trim, bevel=0) if i % 2 else None)
    [slab(m, s * L / 2, t * W / 2, -1.2, .8, .8, 2.7, P.wall, .2) for s in (1, -1) for t in (1, -1)]; [m.box((s * 2.4, 0, -.7), (.5, 3.4, 2.4), P.trim, bevel=.06) for s in (1, -1)]
    grey, soot = mix(P.trim, '#6a6a72', .35), mix(P.base, '#3c3a42', .45)   # machines that stopped long ago, around the boss
    def monolith(m, h, cut=0):
        m.prism([(-.62, .2), (.62, .2), (.6, h - cut), (-.6, h)], -.42, .42, grey, top=soot)
        for a in (0, 180): F = Face(m, .42, a); [F.box(0, .55 + j * .5, .98, .36, soot, 0, .05) for j in range(int((h - cut - .5) / .5))]; [F.box((-.3, .1, .32)[j % 3], .55 + j * .5, .14, .08, P.a if j % 3 == 1 else P.b, .04, .03) for j in range(0, int((h - cut - .5) / .5), 2)]
        m.box((0, 0, .15), (1.6, 1.2, .3), soot, bevel=.05)
    m = new('pillar'); monolith(m, 4.2); tube(m, [(.5, .4, 4.0), (.9, .7, 2.2), (.75, .9, .1)], .05, soot, 6); [m.rock((cos(i * 2.1) * .95, sin(i * 2.1) * .9, .1), .2, soot, seed=i) for i in range(4)]
    m = new('pillar_broken'); monolith(m, 2.1, .8); moved(m, lambda: m.box((0, 0, .8), (1.2, .8, 1.6), grey, bevel=.04, top=soot), 1.1, .5, .35, 24, 78); [m.rock((cos(i * 1.7) * 1.1, sin(i * 1.7) * 1.0, .1), .22, soot, seed=i + 9) for i in range(6)]
    m = new('arch'); [moved(m, lambda: monolith(m, 4.6), s * 2.2, 0, 0) for s in (1, -1)]; m.box((-.5, 0, 4.7), (5.2, .9, .8), grey, rot=(0, -4, 0), bevel=.06, top=soot); [Face(m, .45, a).line([(-1.4, 4.75), (-.4, 4.85), (0, 4.55), (.9, 4.8)], .07, P.a, 0) for a in (0, 180)]; tube(m, [(-2.4, -.4, 4.5), (-1.6, -.6, 3.4), (-1.0, -.4, 4.4)], .06, soot, 6)
    m = new('rail', ao=.3); slab(m, 0, 0, -.5, 2.02, .5, .62, P.base, .02, b=.04); [m.box((x, 0, .5), (.09, .09, .9), P.trim, bevel=.02) for x in (-.95,)]; m.box((0, 0, .92), (2.02, .08, .08), P.metal, bevel=.02); m.box((0, 0, .55), (2.02, .04, .04), P.trim, bevel=0)

# --- the towns ------------------------------------------------------------------------------------------------------
def golang():   # AI basics: a green, sunny campus
    palette('#d9d4c6', '#a9bccb', '#33475e', '#8d96a0', '#5d8f9e', '#58cfe8', '#ffc766', green='#64934c')
    m = new('house_a'); z = plinth(m, 4.2, 3.6); slab(m, 0, 0, z, 4.2, 3.6, 2.5, P.wall, .9); slab(m, .35, .2, z + 2.5, 3.2, 2.9, 1.5, P.wall2, .8); F = Face(m, 1.8); F.door(-.9, z); F.glass(.85, z + 1.4, 1.5, 1.1); Face(m, 1.25, 0, .35).glass(0, z + 3.3, 1.9, .8); [Face(m, 2.1, a).lamps(0, z + 1.5, 1.9, .9, 3, 2) for a in (90, -90)]; green(m, -1.5, -.9, z + 2.48, .8, 1.3, 3); solar(m, .3, .1, z + 4.0, 1.9, 1.2); m.box((.35, -1.28, z + 2.62), (2.4, .05, .06), P.a, bevel=0)
    m = new('house_b'); z = plinth(m, 3.6, 3.6, r=1.8); drum(m, 0, 0, z, 1.85, 2.1, P.wall, n=28); drum(m, 0, 0, z + 2.1, 1.7, .5, P.glass, b=0, n=28); drum(m, 0, 0, z + 2.6, 1.95, 1.8, P.wall2, n=28); drum(m, 0, 0, z + 4.4, 1.6, .35, P.roof, n=28); Face(m, 1.8).door(0, z); [Face(m, 1.9, a).glass(0, z + 3.5, .9, .8) for a in (-55, 0, 55, 125, -125, 180)]; ring(m, 0, 0, z + 2.62, 1.97, .05, P.a, n=32); [m.rock((cos(i * 1.26) * 1.0, sin(i * 1.26) * 1.0, z + 4.85), .34, P.green, seed=i, top=pale(P.green, .25), rough=.12) for i in range(5)]; antenna(m, 0, 0, z + 4.7, 1.3)
    m = new('house_c'); shop(m, P.wall, ('#d8705a', '#e0b050', '#6fae7a')); solar(m, -.9, .3, 3.3, 1.8, 1.3); green(m, 1.4, .2, 3.28, 1.1, 2.0, 4)
    m = new('hall'); slab(m, 0, 0, 0, 11, 7.4, .5, P.base, 1.2, b=.08); steps(m, 4.2, -3.9); slab(m, 0, 0, .5, 9.6, 6.0, 3.4, P.wall, 1.6); slab(m, 0, .3, 3.9, 7.6, 4.9, .5, P.trim, 1.4); drum(m, 0, .4, 4.3, 2.3, .7, P.wall2, n=32); dome(m, 0, .4, 5.0, 2.15, P.glass, .92, n=32, k=8); ring(m, 0, .4, 5.02, 2.25, .1, P.a, n=36)
    [ring(m, 0, .4, 5.0, 2.17, .045, P.metal, (90, 0, a), n=36, part=.5) for a in (0, 60, 120)]; ring(m, 0, .4, 6.3, 3.1, .09, P.b, (14, 8, 0), n=40); m.ball((2.95, .4, 6.0), .26, P.a, n=12)
    F = Face(m, 3.0); F.door(0, .5, 2.0, 2.5); [F.glass(s * 2.9, 2.2, 1.9, 2.0) for s in (1, -1)]; [F.box(s * 1.75, 2.2, .16, 2.9, P.a, 0, .06) for s in (1, -1)]; F.screen(0, 3.5, 2.6, .5, 'wave'); [Face(m, 4.8, a).lamps(0, 2.3, 3.6, 1.7, 5, 3) for a in (90, -90)]; [green(m, s * 3.3, .4, 3.88, 1.1, 3.4, 5) for s in (1, -1)]; [solar(m, s * 1.6, 2.6, 4.4, 1.4, .8, 24, 180) for s in (1, -1)]
    m = new('fountain'); drum(m, 0, 0, 0, 2.5, .3, P.base, n=32); drum(m, 0, 0, .2, 2.2, .4, P.wall, n=32, top='#58b8d8'); drum(m, 0, 0, .5, .8, .5, P.trim, r2=.6); [ring(m, 0, 0, .62 + i * .001, 1.9 - i * .5, .04, P.a, n=32) for i in range(2)]; [tube(m, [(cos(a) * .6, sin(a) * .6, .9), (cos(a) * 1.0, sin(a) * 1.0, 1.5), (cos(a) * .75, sin(a) * .75, 2.1)], .05, P.metal, 6) for a in (.5, 2.6, 4.7)]
    m = new('spin', ao=0); ring(m, 0, 0, 0, 1.0, .05, P.a, (0, 0, 0)); ring(m, 0, 0, 0, 1.0, .05, P.a, (70, 0, 40)); ring(m, 0, 0, 0, 1.0, .05, P.b, (70, 0, -50)); m.ball((0, 0, 0), .5, '#3f86b8', n=16, top='#8fd8e8'); [m.ball((cos(i * 2.4) * .98 * cos(i), sin(i * 2.4) * .98 * cos(i), sin(i) * .98), .09, P.b, n=8) for i in range(6)]
    common('arch', 'panel', 'mast', 'arm', ('#d8604a', '#e0a840', '#6fae58'))

def css():   # images: studios built like cameras, frames and pixels
    palette('#ab9dc2', '#8aa4c0', '#453d5e', '#938da8', '#9488b6', '#d987b4', '#74c4c0', glass='#2a2f52', green='#5b8a78'); PX = ('#c4809c', '#d0a870', '#70aa9c', '#7690c0', '#9a7ebc', '#b8707c')
    def pixels(F, u, z, w, h, cols, rows, seed=0): [F.box(u - w / 2 + (i + .5) * w / cols, z - h / 2 + (j + .5) * h / rows, w / cols * .92, h / rows * .92, PX[(i * 5 + j * 3 + i * j + seed) % 6], .0, .05 + .05 * ((i * 3 + j * 7) % 3)) for i in range(cols) for j in range(rows)]
    m = new('house_a')   # a camera
    z = plinth(m, 4.4, 3.4); slab(m, 0, 0, z, 4.4, 3.0, 2.9, P.wall, .5); slab(m, -.2, 0, z + 2.9, 1.7, 1.8, .7, P.trim, .25); F = Face(m, 1.5); F.disc(.55, z + 1.6, 1.12, P.trim, 0, .5); F.disc(.55, z + 1.6, .95, P.metal, .45, .1); F.disc(.55, z + 1.6, .78, P.glass, .5, .1, top='#5068a0'); F.disc(.3, z + 1.85, .16, P.b, .6, .03, n=14); F.hoop(.55, z + 1.6, 1.0, .05, P.a, .55); F.door(-1.45, z, .9, 1.8); F.box(1.8, z + 2.6, .4, .24, P.b, 0, .06); drum(m, 1.5, 0, z + 2.85, .35, .3, P.a, b=.08); [Face(m, 2.2, a).lamps(0, z + 1.6, 1.6, 1.2, 3, 2) for a in (90, -90)]
    m = new('house_b')   # a tower of pixels
    z = plinth(m, 3.6, 3.6, r=.3); m.box((0, 0, z + 2.5), (3.4, 3.4, 5.0), P.wall2, bevel=.08); F = Face(m, 1.7); F.door(-.75, z, 1.0, 1.9); F.glass(.9, z + 1.1, 1.1, 1.4); pixels(F, 0, z + 3.7, 3.2, 2.4, 6, 5); pixels(Face(m, 1.7, 90), 0, z + 3.7, 3.2, 2.4, 6, 5, 2); pixels(Face(m, 1.7, -90), 0, z + 3.7, 3.2, 2.4, 6, 5, 4); Face(m, 1.7, 180).lamps(0, z + 3, 2.6, 3, 4, 5); [m.box((x, y, z + 5.0 + h / 2), (.56, .56, h), PX[i], bevel=.02) for i, (x, y, h) in enumerate(((-1.4, -1.4, .56), (-.84, -1.4, .3), (1.4, 1.4, .8), (1.4, .84, .4), (-1.4, 1.4, .4)))]; antenna(m, .4, .2, z + 5, 1.2)
    m = new('house_c'); shop(m, P.wall, PX, 'pic'); [m.box((-1.9 + i * .55, .2, 3.45 + .1 * (i % 3)), (.5, 2.4, .3 + .2 * (i % 3)), PX[i % 6], bevel=.03) for i in range(8)]
    m = new('hall')   # the big screen
    slab(m, 0, 0, 0, 11, 7.4, .5, P.base, .8, b=.08); steps(m, 4.4, -3.9); slab(m, 0, .9, .5, 10.4, 4.4, 2.6, P.wall, .6); m.box((0, .5, 5.7), (10.2, 1.4, 6.0), P.trim, bevel=.2); F = Face(m, .2); F.box(0, 5.8, 9.4, 5.2, '#1a2140', 0, .06, top='#3a4478'); F.disc(2.6, 6.9, .8, '#d8a468', .06, .04, n=24)
    F.m.prism([(-4.6, 3.3), (-2.2, 6.4), (-.4, 4.4), (1.0, 5.6), (3.4, 3.3)], -.36, -.3, '#5f7fae', top='#8fb0c8'); F.m.prism([(-1.4, 3.3), (1.4, 4.9), (4.6, 3.3)], -.42, -.36, '#5f9a8c', top='#8fbca0'); [F.box(s * 4.72, 5.8, .09, 5.3, P.a, .06, .06) for s in (1, -1)]; [F.box(0, zz, 9.5, .09, P.a, .06, .06) for zz in (3.15, 8.45)]
    G = Face(m, 1.3); G.door(0, .5, 1.8, 2.0); [G.glass(s * 3.0, 1.75, 2.4, 1.4) for s in (1, -1)]; [drum(m, s * 4.9, -1.9, .5, .55, 3.2, P.wall2, n=18) for s in (1, -1)]; [m.ball((s * 4.9, -1.9, 3.95), .42, P.b, n=14) for s in (1, -1)]; [m.box((s * 3.0, 1.9, 5.0), (.3, .3, 5), P.metal, rot=(-18, 0, 0), bevel=.03) for s in (1, -1)]
    m = new('fountain'); drum(m, 0, 0, 0, 2.5, .3, P.base, n=6, b=.05); drum(m, 0, 0, .25, 1.9, .3, P.trim, n=6, b=.05); [m.prism([(0.6 + i * .3, .56), (2.3 + i * .02, .56), (2.3 + i * .02, .6), (.6, .6)], -.75 + i * .25, -.55 + i * .25, lit(c)) for i, c in enumerate(('#c9607a', '#cf9a58', '#c9c070', '#6cb088', '#6c98c8', '#9478c0'))]; drum(m, 0, 0, .5, .7, .9, P.wall, r2=.5, n=6)
    m = new('spin', ao=0); m.cone((0, 0, -1.0), 1.0, .02, 2.0, '#8fb0d0', n=3, smooth=False, top='#d8c8e8'); [m.box((cos(i * tau / 3 + pi) * .52, sin(i * tau / 3 + pi) * .52, -1.0), (.06, 1.75, .06), P.a, rot=(0, 0, i * 120), bevel=0) for i in range(3)]
    common('screen', 'glass', 'mast', 'post', PX[:3])

def perl():   # prompting: an oasis that talks in bubbles
    palette('#c4a67a', '#a98c68', '#4e3f35', '#9c8566', '#5a9a94', '#6fdccb', '#ffcf80', glass='#28454e', green='#6f8f4a')
    m = new('house_a'); z = plinth(m, 4.2, 3.6, r=1.4); slab(m, 0, 0, z, 4.2, 3.6, 1.9, P.wall, 1.3, taper=.97); dome(m, 0, 0, z + 1.85, 1.75, P.roof, .85, n=24); ring(m, 0, 0, z + 1.95, 1.76, .06, P.b, n=30); F = Face(m, 1.75); F.door(-.95, z, 1.0, 1.65); F.screen(.8, z + 1.05, 1.5, 1.0, 'prompt'); antenna(m, 0, 0, z + 3.3, 1.0, P.b); [Face(m, 2.06, a).glass(0, z + 1.1, 1.2, .8) for a in (90, -90)]
    m = new('house_b')   # a speech bubble
    z = plinth(m, 3.6, 3.0, r=.7); drum(m, -.2, .3, z, .9, 1.5, P.trim, n=18); Face(m, .6, 0, -.2, .3).door(0, z, .9, 1.35)
    bubble(m, 3.9, 2.8, 2.6, z + 1.45, P.wall, 1); F = Face(m, 1.3); [F.disc(-.85 + i * .85, z + 2.9, .27, P.a if i % 2 == 0 else P.b, 0, .1, n=18) for i in range(3)]; Face(m, 1.3, 180).screen(0, z + 2.9, 2.4, 1.4, 'chat'); dish(m, 1.1, .2, z + 4.2, .5, 30)
    m = new('house_c'); shop(m, P.wall, ('#c8604a', '#d8a040', '#5fa89a'), 'prompt', r=.9); dome(m, 1.1, .3, 3.25, 1.05, P.roof, .8); solar(m, -1.1, .3, 3.3, 1.7, 1.3)
    m = new('hall'); slab(m, 0, 0, 0, 11, 7.4, .5, P.base, 2.0, b=.08); steps(m, 4.0, -3.9); slab(m, 0, .3, .5, 9.4, 5.6, 2.6, P.wall, 2.2, taper=.96); dome(m, 0, .3, 3.0, 2.7, P.roof, .95, n=32, k=8); ring(m, 0, .3, 3.12, 2.72, .1, P.b, n=36); [ring(m, 0, .3, 3.05, 2.72, .05, P.metal, (90, 0, a), n=36, part=.5) for a in (30, 90, 150)]
    F = Face(m, 2.5); F.door(0, .5, 1.8, 2.2); [F.screen(s * 2.8, 1.9, 2.0, 1.2, k) for s, k in ((-1, 'prompt'), (1, 'chat'))]
    for s in (1, -1): m.cone((s * 4.6, -2.0, .5), .5, .3, 5.4, P.wall2, n=16); ring(m, s * 4.6, -2.0, 4.0, .4, .06, P.a, n=18); dome(m, s * 4.6, -2.0, 5.9, .5, P.roof, 1.1, n=16); m.ball((s * 4.6, -2.0, 6.6), .14, P.b, n=10)
    moved(m, lambda: (bubble(m, 1.9, 1.3, .3, 0, P.trim, -1), Face(m, .15).line([(-.5, .95), (-.2, .65), (-.5, .35)], .12, P.a, .0).box(.25, .38, .6, .12, P.b, .0, .05)), 0, .3, 5.95, size=1.1)
    m = new('fountain', floor=False); drum(m, 0, 0, -.6, 1.7, .8, P.base, n=8, b=.05); drum(m, 0, 0, .2, 1.3, .2, P.trim, n=24); ring(m, 0, 0, .42, 1.1, .05, P.a, n=28); [tube(m, [(cos(a) * 1.0, sin(a) * 1.0, .3), (cos(a) * 1.35, sin(a) * 1.35, 1.2), (cos(a) * 1.0, sin(a) * 1.0, 2.0)], .07, P.metal, 6) for a in (0, tau / 3, 2 * tau / 3)]
    m = new('spin', ao=.1); m.ball((0, 0, 0), .95, '#cfc2c8', n=24, top='#efe6e0'); ring(m, 0, 0, 0, 1.25, .05, P.a, (24, 0, 0), n=32); ring(m, 0, 0, 0, 1.42, .035, P.b, (-30, 20, 0), n=32)
    common('hoop', 'panel', 'mast', 'ball', ('#c8604a', '#d8a040', '#5fa89a'))

def php():   # memory: archives, drums of data and racks on stilts over the marsh
    palette('#8c9c8e', '#a89a7e', '#3c4a47', '#7e8880', '#64826f', '#8fdc72', '#ffb866', glass='#263c3a', green='#5a8a4a')
    stilts = lambda m, w, d, h: ([m.cone((x * (w / 2 - .3), y * (d / 2 - .3), -.3), .15, .13, h + .3, P.trim, n=8) for x in (-1, 1) for y in (-1, 1)], slab(m, 0, 0, h, w + .7, d + .7, .2, P.base, .2, b=.04), [m.box((0, -d / 2 - .5 - i * .3, h - .12 - i * .22), (1.4, .34, .12), P.base, bevel=.02) for i in range(4)], h + .2)[-1]
    m = new('house_a')   # a walk-in rack
    z = stilts(m, 4.0, 3.0, .7); m.box((0, 0, z + 1.6), (4.0, 3.0, 3.2), P.trim, bevel=.1, top=P.wall); F = Face(m, 1.5); [(F.box(.75, z + .4 + j * .46, 2.2, .36, P.wall if j % 2 else dark(P.wall, .2), 0, .1, bevel=.02), leds(F, 1.4, z + .4 + j * .46, 4), F.box(.2, z + .4 + j * .46, .7, .06, P.metal, .1, .02)) for j in range(6)]; F.door(-1.2, z, 1.0, 1.8); F.box(-1.2, z + 2.6, 1.0, .5, P.glass, 0, .06); [Face(m, 2.0, a).lamps(0, z + 1.7, 2.2, 2.0, 4, 4, on=.4) for a in (90, -90)]; [cooler(m, x, .3, z + 3.2, .9) for x in (-.9, .9)]
    m = new('house_b')   # a database
    z = stilts(m, 3.4, 3.4, .7); t = cylinder_stack(m, 0, 0, z, 1.75, 3, 1.35, P.wall); Face(m, 1.68).door(0, z, 1.0, 1.7); [Face(m, 1.75, a).glass(0, z + 2.2, .8, .7) for a in (-45, 45, 135, -135)]; [Face(m, 1.75, a).glass(0, z + 3.65, .8, .7) for a in (0, 90, 180, 270)]; drum(m, 0, 0, t, 1.2, .3, P.trim); dish(m, .3, 0, t + .3, .5, 20)
    m = new('house_c'); shop(m, P.wall2, ('#8fae5a', '#d8a050', '#a8788a'), 'bars', r=.15); [m.box((-1.6 + i * .52, .2, 3.75), (.44, 2.0, 1.0 + .2 * (i % 3)), (P.wall, P.trim, '#a0704f', '#5a7a88')[i % 4], bevel=.04, rot=(0, (6 if i == 6 else 0), 0)) for i in range(7)]   # files on the roof
    m = new('hall'); slab(m, 0, 0, 0, 11, 7.4, .5, P.base, .4, b=.08); steps(m, 4.0, -3.9)
    for x, y, r, n, c in ((0, .4, 2.6, 4, P.wall), (-3.9, .5, 1.6, 3, P.wall2), (3.9, .5, 1.6, 3, P.wall2)): t = cylinder_stack(m, x, y, .5, r, n, 1.45 if x == 0 else 1.3, c); drum(m, x, y, t, r * .7, .3, P.trim); (antenna(m, x, y, t + .3, 1.6) if x == 0 else dish(m, x, y, t + .3, .7, x * 8))
    tube(m, [(-2.6, .5, 3.0), (-1.6, .5, 3.0)], .45, P.glass, 14); tube(m, [(2.6, .5, 3.0), (1.6, .5, 3.0)], .45, P.glass, 14); Face(m, 2.15).door(0, .5, 1.7, 2.3); F = Face(m, 2.35); F.screen(0, 4.2, 2.6, 1.0, 'code'); [Face(m, 1.56, 0, x, .5).glass(0, 1.6, .9, .8) for x in (-3.9, 3.9)]
    m = new('fountain'); drum(m, 0, 0, 0, 2.4, .3, P.base, n=28); t = cylinder_stack(m, 0, 0, .3, 1.2, 2, .55, P.trim); [tube(m, [(cos(a) * 2.0, sin(a) * 2.0, .3), (cos(a) * 1.7, sin(a) * 1.7, .8), (cos(a) * 1.2, sin(a) * 1.2, .8)], .08, P.metal, 6) for a in np.arange(.4, tau, tau / 6)]
    m = new('spin', ao=.1); [(drum(m, 0, 0, -.9 + i * .62, .85, .4, P.wall if i % 2 else P.metal, n=22), ring(m, 0, 0, -.42 + i * .62, .74, .06, P.a if i % 2 else P.b, n=24) if i < 2 else None) for i in range(3)]
    common('pylon', 'rack', 'tank', 'post', ('#8fae5a', '#d8a050', '#a8788a'))

def java():   # cost and speed: a power plant that runs on coffee
    palette('#9c7864', '#b09a80', '#42343a', '#7c6a66', '#7e544a', '#ff9448', '#ffd27a', glass='#3a2c30', green='#6f7a3c')
    def mug(m, x, y, z, r, h, c, handle=1, n=28): drum(m, x, y, z, r * .86, h, c, r2=r, b=.12, n=n); drum(m, x, y, z + h - .1, r * .86, .14, '#4a2c1c', b=0, n=n, top='#7a4a2c'); (ring(m, x + handle * r * 1.02, y, z + h * .52, h * .27, r * .11, c, (90, 0, 0), n=20) if handle else None)
    steam = lambda m, x, y, z, k=1.: [m.ball((x + sin(i * 1.4) * .22 * k, y, z + i * .42 * k), (.2 + .07 * i) * k, '#cfc4bc', n=8) for i in range(3)]
    m = new('house_a'); z = plinth(m, 4.0, 3.8, r=1.9); mug(m, 0, 0, z, 1.85, 2.9, P.wall); F = Face(m, 1.66); F.door(-.0, z, 1.05, 1.75); ring(m, 0, 0, z + 2.05, 1.8, .06, P.a, n=32); [Face(m, 1.72, a).glass(0, z + 1.2, .8, .8) for a in (-60, 60, 180, 125)]; steam(m, .2, .1, z + 3.2)
    m = new('house_b')   # a battery
    z = plinth(m, 3.4, 3.4, r=.6); slab(m, 0, 0, z, 3.4, 3.2, 4.4, P.wall2, .6); slab(m, 0, 0, z + 4.4, 1.5, 1.4, .5, P.metal, .3); F = Face(m, 1.6); F.door(-.85, z, .95, 1.75); F.box(.75, z + 2.3, 1.3, 3.4, '#201a20', 0, .06, bevel=.04); [F.box(.75, z + .98 + i * .62, 1.05, .46, P.a if i < 3 else '#40323a', .05, .05) for i in range(5)]; F.glass(-.85, z + 3.3, 1.0, .9); [Face(m, 1.7, a).lamps(0, z + 2.6, 1.8, 2.4, 3, 4) for a in (90, -90)]
    m = new('house_c'); shop(m, P.wall, ('#7a4a2c', '#b0603c', '#d8b07a'), 'gauge'); mug(m, -.9, .3, 3.3, .9, 1.2, P.wall2); steam(m, -.9, .3, 4.6, .7); cooler(m, 1.3, .4, 3.3, .9)
    m = new('hall')   # the plant: two cooling cups and a furnace
    slab(m, 0, 0, 0, 11, 7.4, .5, P.base, 1.4, b=.08); steps(m, 4.0, -3.9); slab(m, 0, .2, .5, 5.4, 5.4, 4.0, P.wall, .8); drum(m, 0, .3, 4.5, 1.9, 2.4, P.trim, r2=1.5, n=28); drum(m, 0, .3, 6.7, 1.3, .3, P.a, b=0, n=28); [ring(m, 0, .3, zz, r, .09, P.a, n=32) for zz, r in ((5.0, 1.86), (5.8, 1.7))]; steam(m, 0, .3, 7.3, 1.5)
    for s in (1, -1): x = s * 4.0; loft(m, [[(x + cos(i * tau / 24) * r, .4 + sin(i * tau / 24) * r, zz) for i in range(24)] for r, zz in ((1.65, .5), (1.35, 1.8), (1.15, 3.2), (1.2, 4.2), (1.4, 5.2))], P.wall2, '#4a2c1c'); ring(m, x, .4, 5.2, 1.36, .12, P.trim, n=26); ring(m, x, .4, 3.3, 1.2, .07, P.b, n=26); steam(m, x, .4, 5.6, 1.1); tube(m, [(x - s * 1.0, .4, 1.4), (s * 2.6, .4, 1.4)], .3, P.metal, 10)
    F = Face(m, 2.5); F.door(0, .5, 1.7, 2.2); F.screen(0, 3.6, 3.4, 1.1, 'gauge'); [F.box(s * 2.1, 2.2, .16, 2.8, P.a, 0, .06) for s in (1, -1)]
    m = new('fountain'); drum(m, 0, 0, 0, 2.4, .35, P.base, n=8, b=.06); drum(m, 0, 0, .3, 1.7, .4, P.trim, n=8, b=.06); drum(m, 0, 0, .66, 1.45, .06, P.a, b=0, n=8); drum(m, 0, 0, .5, .7, 1.0, P.metal, r2=.5); [tube(m, [(cos(a) * 1.6, sin(a) * 1.6, .5), (cos(a) * 1.5, sin(a) * 1.5, 1.5), (cos(a) * .5, sin(a) * .5, 1.5)], .1, P.wall2, 8) for a in np.arange(.785, tau, tau / 4)]
    m = new('spin', ao=.1); [(drum(m, sin(i * 1.7) * .1, cos(i * 1.7) * .1, -.9 + i * .3, .72, .24, '#c08a3c', n=24, top='#e0b45c')) for i in range(5)]; ring(m, 0, 0, -.2, 1.2, .06, P.a, (16, 0, 0), n=30)
    common('arch', 'pipe', 'chimney', 'fork', ('#7a4a2c', '#b0603c', '#d8b07a'))

def swift():   # voice: a long street of speakers, bars and masts
    palette('#bda483', '#8c9aa6', '#38434f', '#8f8474', '#a86f48', '#ffb35a', '#74c4ec', glass='#2c3e50', green='#87964a')
    def speaker(F, u, z, r): F.disc(u, z, r, P.trim, 0, .16); F.disc(u, z, r * .82, dark(P.trim, .4), .12, .06, r2=r * .8); F.disc(u, z, r * .34, P.metal, .16, .1, r2=r * .2); F.hoop(u, z, r * .92, .035, P.a, .16)
    m = new('house_a'); z = plinth(m, 4.0, 3.4); slab(m, 0, 0, z, 4.0, 3.4, 3.6, P.wall, .4); F = Face(m, 1.7); speaker(F, .8, z + 1.25, .85); speaker(F, .8, z + 2.75, .52); F.door(-1.05, z, 1.0, 1.8); F.glass(-1.05, z + 2.8, 1.1, .8); [Face(m, 2.0, a).lamps(0, z + 1.9, 2.0, 1.8, 3, 3) for a in (90, -90)]; antenna(m, -1.2, .8, z + 3.6, 1.6); solar(m, .6, .3, z + 3.6, 1.8, 1.2)
    m = new('house_b')   # an equaliser
    z = plinth(m, 4.0, 3.2, r=.2)
    for i, h in enumerate((2.6, 3.8, 5.2, 4.4, 3.0)): x = -1.6 + i * .8; slab(m, x, 0, z, .74, 3.0 - .3 * (i % 2), h, (P.wall, P.wall2)[i % 2], .15); F = Face(m, 1.5 - .15 * (i % 2)); [F.box(x, z + 2.2 + j * .34, .5, .2, P.a if j % 4 else P.b, .0, .06) for j in range(int((h - 2.3) / .34))]
    Face(m, 1.5).door(0, z, 1.2, 1.8); [Face(m, 2.0, a).glass(0, z + 1.5, 1.4, .9) for a in (90, -90)]
    m = new('house_c'); shop(m, P.wall, ('#d8803c', '#d8b04a', '#8fae5a'), 'wave'); ring(m, .2, .2, 3.3, 1.3, .16, P.trim, (90, 0, 0), part=.5); [slab(m, .2 + s * 1.3, .2, 3.2, .5, .9, 1.0, P.roof, .2) for s in (1, -1)]   # headphones on the roof
    m = new('hall')   # the station
    slab(m, 0, 0, 0, 11, 7.4, .5, P.base, .8, b=.08); steps(m, 4.2, -3.9); slab(m, 0, .3, .5, 9.6, 5.4, 3.0, P.wall, .8); slab(m, 0, .3, 3.5, 7.4, 4.4, .4, P.trim, .7); F = Face(m, 2.4); F.door(0, .5, 1.8, 2.2); [speaker(F, s * 3.4, 2.0, 1.05) for s in (1, -1)]; F.screen(0, 3.25, 3.8, .7, 'wave')
    for s, t in ((1, 1), (-1, 1), (1, -1), (-1, -1)): tube(m, [(s * 1.5, .3 + t * 1.5, 3.8), (s * .3, .3 + t * .3, 11.0)], .11, P.roof, 8)
    [(m.box((0, .3 + t * q, zz), (2 * q, .09, .09), P.roof, bevel=0), m.box((t * q, .3, zz), (.09, 2 * q, .09), P.roof, bevel=0)) for zz, q in ((5.4, 1.22), (7.0, .95), (8.6, .69), (10.0, .46)) for t in (1, -1)]; antenna(m, 0, .3, 11.0, 1.6); [ring(m, 0, .3, zz, r, .06, P.a if i % 2 else P.b, n=32) for i, (zz, r) in enumerate(((9.2, 1.5), (10.2, 1.1), (11.2, .7)))]; [dish(m, s * 2.8, .6, 3.9, .75, s * 40) for s in (1, -1)]
    m = new('fountain'); drum(m, 0, 0, 0, 2.3, .3, P.base, n=32); [ring(m, 0, 0, .32, r, .05, c, n=32) for r, c in ((2.0, P.a), (1.5, P.b))]; drum(m, 0, 0, .3, .8, .3, P.trim); m.cone((0, 0, .5), .16, .14, 1.4, P.metal, n=12); ring(m, 0, 0, 2.6, .95, .1, P.trim, (90, 0, 0), part=.5, start=.5)
    m = new('spin', ao=.1); slab(m, 0, 0, -.9, 1.0, 1.0, 1.0, P.trim, .5, b=0); dome(m, 0, 0, .1, .55, P.metal, 1.0); drum(m, 0, 0, -1.0, .52, .2, P.a, b=0); [ring(m, 0, 0, -.1 + i * .16, .53 - .03 * i, .03, P.trim, n=22) for i in range(4)]; [Face(m, .5, a).box(0, -.5, .16, .5, P.b, 0, .05) for a in range(0, 360, 60)]
    common('screen', 'panel', 'turbine', 'arm', ('#d8803c', '#d8b04a', '#8fae5a'))

def kotlin():   # small models: phones, laptops and containers along the canals
    palette('#807cb0', '#9682b2', '#38355c', '#706d94', '#6c66a0', '#b88cf0', '#74dcec', glass='#22284a', green='#4f7a78'); BOX = ('#8870ac', '#6a88ae', '#a87292', '#629aa0')
    def phone(m, x, y, z, w, h, d, kind='face', c=None):
        slab(m, x, y, z, w, d, h, c or P.wall, min(w, d) * .22, b=.1); F = Face(m, d / 2, 0, x, y); F.box(0, z + h / 2, w * .86, h * .9, '#141a30', 0, .06, top='#2a3260'); [F.box(-w * .27 + i * w * .27, z + h * .84 - j * w * .3, w * .19, w * .19, (P.a, P.b, '#e0a070', '#8fb0f0', '#7ac0a0')[(i + j * 2) % 5], .05, .05, bevel=.02) for i in range(3) for j in range(int(h * .45 / (w * .3)))]; F.box(0, z + h * .93, w * .22, .05, P.metal, .05, .03); return F
    m = new('house_a'); z = plinth(m, 3.4, 2.8); F = phone(m, 0, 0, z, 3.0, 5.2, 2.2); F.door(0, z, 1.1, 1.7); [Face(m, 1.5, a).lamps(0, z + 2.8, 1.2, 3.2, 2, 5, P.b) for a in (90, -90)]; Face(m, 1.1, 180).disc(-.7, z + 4.4, .3, P.glass).disc(.05, z + 4.4, .3, P.glass)
    m = new('house_b')   # containers
    z = plinth(m, 4.2, 3.2, r=.1)
    for i, (x, y, zz, r) in enumerate(((0, 0, z, 0), (.2, .1, z + 1.75, 6), (-.3, 0, z + 3.5, -8))):
        def f(i=i): m.box((0, 0, .86), (4.0, 2.4, 1.68), BOX[i], bevel=.05); [Face(m, 1.2, a).box(-1.7 + j * .42, .86, .12, 1.4, dark(BOX[i], .25), 0, .04) for a in (0, 180) for j in range(9)]; Face(m, 1.2).box(.9, .9, 1.5, 1.0, P.glass, .03, .06).box(.9, .34, 1.5, .07, P.a if i % 2 else P.b, .05, .05); Face(m, 2.0, 90).lamps(0, .9, 1.6, 1.0, 3, 2)
        moved(m, f, x, y, zz, r)
    Face(m, 1.24).door(-1.0, z, 1.0, 1.5); dish(m, .8, .2, z + 5.2, .5, -30); cooler(m, -1.0, .2, z + 5.2, .7)
    m = new('house_c'); shop(m, P.wall, ('#8c5a78', '#4f8a90', '#b08a5a'), 'chat'); moved(m, lambda: (m.box((0, 0, .06), (2.8, 1.7, .12), P.metal, bevel=.04), m.box((0, .95, .95), (2.8, .1, 1.8), P.trim, rot=(-14, 0, 0), bevel=.04), [m.box((-1.1 + i * .31, -.4 + j * .3, .13), (.24, .22, .04), P.trim, bevel=0) for i in range(8) for j in range(3)], moved(m, lambda: Face(m, 0).screen(0, .9, 2.5, 1.4, 'code'), 0, .86, 0, 0, -14)), 0, .0, 3.35)
    m = new('hall'); slab(m, 0, 0, 0, 11, 7.4, .5, P.base, .6, b=.08); steps(m, 4.2, -3.9); slab(m, 0, .4, .5, 8.6, 5.2, 3.2, P.wall, .9); F = Face(m, 2.2); F.door(0, .5, 1.8, 2.2); [F.lamps(s * 2.6, 2.2, 2.0, 1.8, 4, 3, P.b) for s in (1, -1)]; F.box(0, 3.4, 7.8, .1, P.a, 0, .06)
    phone(m, 0, .6, 3.6, 3.4, 6.0, 1.3, c=P.wall2); phone(m, -3.6, .4, 3.2, 1.8, 3.4, .9); phone(m, 3.6, .4, 3.2, 1.8, 3.4, .9); ring(m, 0, .6, 5.6, 2.9, .07, P.b, (10, 0, 0), n=40)
    m = new('fountain'); slab(m, 0, 0, 0, 4.4, 4.4, .3, P.base, .5, b=.05); slab(m, 0, 0, .3, 2.6, 2.6, .5, P.trim, .15, b=.06, top='#3a3866'); [Face(m, 1.3, a).box(-.95 + i * .38, .5, .16, .24, P.metal, 0, .5) for a in (0, 90, 180, 270) for i in range(6)]; [Face(m, 1.3, a).box(0, .74, 2.2, .05, P.a, 0, .04) for a in (0, 90, 180, 270)]; drum(m, 0, 0, .7, .5, .5, P.metal, r2=.3)
    m = new('spin', ao=0); m.box((0, 0, 0), (1.2, 1.2, 1.2), '#3c4680', bevel=.12, rot=(45, 35, 0), top='#6a80c0'); [ring(m, 0, 0, 0, 1.15, .045, c, t, n=30) for c, t in ((P.a, (0, 0, 0)), (P.b, (62, 0, 0)))]
    common('pylon', 'glass', 'mast', 'post', ('#8c5a78', '#4f8a90', '#b08a5a'))

def python():   # machine learning: pods and networks grown into the jungle
    palette('#87957a', '#6d8a80', '#2a3a32', '#737c68', '#4a7a5c', '#86e89a', '#ffdc7c', glass='#25433f', green='#4f8a42')
    vine = lambda m, x, y, z, n=4: [m.rock((x + sin(i * 2.1) * .18, y + cos(i * 1.7) * .12, z - i * .34), .2 - .02 * i, P.green, seed=i, rough=.15, top=pale(P.green, .2)) for i in range(n)]
    m = new('house_a')   # a pod on legs
    [tube(m, [(cos(a) * 1.7, sin(a) * 1.4, 0), (cos(a) * 1.3, sin(a) * 1.1, 1.2)], .12, P.trim, 8) for a in (.7, 2.44, 3.84, 5.58)]; drum(m, 0, 0, 0, 2.0, .2, P.base)
    loft(m, [[(cos(i * tau / 24) * 2.0 * q, sin(i * tau / 24) * 1.75 * q, .7 + zz) for i in range(24)] for q, zz in ((.45, 0), (.8, .3), (.98, .9), (1, 1.5), (.93, 2.2), (.75, 2.8), (.45, 3.2), (.1, 3.35))], P.wall); ring(m, 0, 0, 2.0, 1.88, .07, P.a, n=32); F = Face(m, 1.66); F.door(0, .72, 1.0, 1.6); [m.box((0, -2.0 - i * .3, .58 - i * .2), (1.2, .34, .12), P.base, bevel=.02) for i in range(3)]; [Face(m, 1.82, a).disc(0, 2.5, .42, P.trim).disc(0, 2.5, .34, P.b, .07, .04) for a in (52, -52, 128, -128)]; vine(m, -1.3, -.8, 3.3); vine(m, 1.2, .9, 3.4, 5); antenna(m, 0, 0, 4.0, .9)
    m = new('house_b')   # a hexagonal lab
    drum(m, 0, 0, 0, 2.2, .3, P.base, n=6, b=.05); drum(m, 0, 0, .3, 1.95, 2.2, P.wall2, n=6, b=.05); drum(m, 0, 0, 2.5, 1.7, .4, P.trim, n=6, b=0); drum(m, 0, 0, 2.9, 1.95, 1.9, P.glass, n=6, b=.05); drum(m, 0, 0, 4.8, 2.05, .3, P.roof, n=6, b=.05)
    ap = 1.95 * cos(pi / 6); Face(m, ap).door(0, .3, 1.0, 1.7); [Face(m, ap, a).screen(0, 3.85, 1.4, 1.2, k) for a, k in ((0, 'graph'), (60, 'bars'), (-60, 'heart'), (120, 'eye'), (-120, 'graph'))]; [m.rock((cos(i * 1.05) * 1.2, sin(i * 1.05) * 1.2, 5.2), .38, P.green, seed=i, rough=.14, top=pale(P.green, .22)) for i in range(6)]; vine(m, 1.7, -.9, 4.9, 5)
    m = new('house_c'); shop(m, P.wall, ('#c88a4a', '#a8584a', '#8fae4a'), 'graph', r=.8); [m.rock((-1.5 + i * .75, .3 + .3 * (i % 2), 3.45), .5, P.green, seed=i, rough=.14, top=pale(P.green, .2)) for i in range(5)]; vine(m, 2.1, -1.4, 3.3)
    m = new('hall')   # a greenhouse for networks
    slab(m, 0, 0, 0, 11, 7.4, .5, P.base, 2.4, b=.08); steps(m, 4.0, -3.9); slab(m, 0, .2, .5, 9.6, 5.8, 1.7, P.wall, 2.4); N = 28; loft(m, [[(cos(i * tau / N) * 4.4 * cos(j * pi / 14), .2 + sin(i * tau / N) * 2.7 * cos(j * pi / 14), 2.2 + sin(j * pi / 14) * 4.2) for i in range(N)] for j in range(7)] + [[(cos(i * tau / N) * .2, .2 + sin(i * tau / N) * .15, 6.45) for i in range(N)]], '#2f5a50', '#4a8a74', smooth=False)
    F = Face(m, 2.7); F.door(0, .5, 1.8, 2.2); nodes = [(-3.2, 3.2), (-3.0, 4.4), (-1.3, 3.6), (-1.1, 5.0), (1.1, 5.0), (1.3, 3.6), (3.0, 4.4), (3.2, 3.2)]
    at = lambda x, zz: (x, .2 - 2.78 * math.sqrt(max(.02, 1 - (x / 4.5) ** 2 - ((zz - 2.2) / 4.3) ** 2)) - .06, zz)
    [tube(m, [at(*nodes[a]), at((nodes[a][0] + nodes[b][0]) / 2, (nodes[a][1] + nodes[b][1]) / 2), at(*nodes[b])], .045, P.metal, 6) for a, b in ((0, 2), (0, 3), (1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (2, 5), (4, 6), (4, 7), (5, 6), (5, 7))]; [m.ball(at(*p), .22, P.a if i % 3 else P.b, n=12) for i, p in enumerate(nodes)]; [vine(m, s * 4.4, -1.6, 2.3, 4) for s in (1, -1)]; antenna(m, 0, .2, 6.4, 1.6, P.b)
    m = new('fountain')   # a tree of nodes
    drum(m, 0, 0, 0, 2.4, .3, P.base, n=28); drum(m, 0, 0, .25, 1.9, .2, P.trim, n=28, top='#2f6a5c'); tube(m, [(0, 0, .3), (0, 0, 1.8)], .22, P.metal, 10)
    for i in range(5): a = i * tau / 5; p = (cos(a) * 1.2, sin(a) * 1.2, 2.5); tube(m, [(0, 0, 1.7), p], .07, P.metal, 6); m.ball(p, .2, P.a if i % 2 else P.b, n=12); [(tube(m, [p, q], .04, P.metal, 5), m.ball(q, .12, P.a, n=10)) for q in ((cos(a + .3) * 1.8, sin(a + .3) * 1.8, 3.2), (cos(a - .3) * 1.7, sin(a - .3) * 1.7, 3.5))]
    m = new('spin', ao=0); m.ball((0, 0, 1.6), .42, P.b, n=16); [ring(m, 0, 0, 1.6, .8, .04, P.a, t, n=26) for t in ((20, 0, 0), (-50, 30, 0))]
    common('hoop', 'panel', 'mast', 'ball', ('#c88a4a', '#a8584a', '#8fae4a'))

def ruby():   # coding with AI: editors, brackets and a forge around a great stone
    palette('#a8695e', '#8e6068', '#42303a', '#86645f', '#6c4252', '#ff7c90', '#ffc488', glass='#38222e', green='#7a6a44'); RD, RD2 = '#a82848', '#f08898'
    m = new('house_a')   # a monitor
    z = plinth(m, 4.2, 3.4, r=.2); m.box((0, .1, z + .9), (4.0, 3.0, 1.8), P.wall, bevel=.1); m.box((0, -.1, z + 3.1), (4.6, 2.2, 2.7), P.trim, bevel=.12); F = Face(m, 1.2); F.screen(0, z + 3.1, 4.0, 2.2, 'code'); G = Face(m, 1.4); G.door(-1.0, z, 1.0, 1.55); G.glass(.9, z + 1.0, 1.6, .8); [Face(m, 2.0, a).glass(0, z + .95, 1.4, .7) for a in (90, -90)]; Face(m, 1.0, 180).lamps(0, z + 3.1, 3.4, 1.6, 6, 3)
    m = new('house_b')   # curly brackets around a tower
    z = plinth(m, 3.4, 3.2, r=.2); m.prism([(-1.2, z), (1.2, z), (1.2, z + 3.8), (.5, z + 5.0), (-1.2, z + 4.2)], -1.4, 1.4, P.wall2, top=P.wall); F = Face(m, 1.4); F.door(0, z, 1.0, 1.7); F.screen(0, z + 3.0, 1.7, 1.2, 'merge')
    for s in (1, -1): m.box((s * 1.6, 0, z + 2.1), (.42, 3.1, 4.0), P.roof, bevel=.06); [m.box((s * 1.4, 0, zz), (.8, 3.1, .4), P.roof, bevel=.06) for zz in (z + .2, z + 4.1)]; m.box((s * 1.85, 0, z + 2.1), (.42, 3.1, .42), P.roof, rot=(0, 45, 0), bevel=.04); F.off = 1.55; F.box(s * 1.6, z + 2.1, .1, 3.3, P.a, 0, .06)
    gem(m, 0, .2, z + 4.9, .5, 1.5, RD, RD2)
    m = new('house_c'); shop(m, P.wall, ('#c04860', '#d89a5a', '#8a78a8'), 'merge', r=.12); [gem(m, x, .3, 3.2, r, h, RD, RD2) for x, r, h in ((-1.2, .55, 1.6), (-.3, .4, 1.1), (1.1, .5, 1.4))]
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), P.base, bevel=.1); steps(m, 4.2, -3.9); m.prism([(-5, .5), (5, .5), (4.2, 4.2), (2.4, 5.2), (-2.4, 5.2), (-4.2, 4.2)], -2.4, 3.0, P.wall, top=P.wall2); F = Face(m, 2.4); F.door(0, .5, 1.8, 2.2); [F.screen(s * 2.9, 2.2, 1.9, 1.6, k) for s, k in ((1, 'code'), (-1, 'merge'))]; F.box(0, 3.5, 6.6, .1, P.a, 0, .06)
    gem(m, 0, .3, 4.9, 1.9, 5.0, RD, RD2, 8)
    for s in (1, -1): m.box((s * 3.3, .3, 6.8), (.5, 1.2, 3.6), P.roof, bevel=.08); [m.box((s * 2.9, .3, zz), (1.2, 1.2, .5), P.roof, bevel=.08) for zz in (5.2, 8.5)]; m.box((s * 3.62, .3, 6.8), (.6, 1.2, .6), P.roof, rot=(0, 45, 0), bevel=.06); Face(m, .3).box(s * 3.3, 6.8, .12, 3.0, P.a, .0, .06)
    m = new('fountain'); drum(m, 0, 0, 0, 2.4, .35, P.base, n=8, b=.05); drum(m, 0, 0, .3, 1.8, .3, P.trim, n=8, b=.05); ring(m, 0, 0, .62, 1.5, .05, P.a, n=8); [gem(m, cos(a) * 1.5, sin(a) * 1.5, .4, .24, .9 + .3 * (i % 2), RD, RD2) for i, a in enumerate(np.arange(.4, tau, tau / 6))]; drum(m, 0, 0, .5, .6, .7, P.wall, r2=.35, n=8, b=.03)
    m = new('spin', ao=.05); gem(m, 0, 0, -1.2, 1.0, 2.7, RD, RD2, 8); ring(m, 0, 0, -.1, 1.35, .05, P.b, (0, 0, 0), n=30)
    common('bracket', 'blade', 'spike', 'fork', ('#c04860', '#d89a5a', '#8a78a8'))

def vb():   # then and next: old machines and a polar station
    palette('#8a9aac', '#aaa28c', '#2a3646', '#77889a', '#5a728c', '#78ccf0', '#ffca86', glass='#263a52', green='#5f8a90'); SN = '#c9d6e2'
    snow = lambda m, x, y, z, w, d: slab(m, x, y, z, w, d, .2, SN, min(w, d) * .3, b=.12)
    m = new('house_a')   # a terminal of the old days
    z = plinth(m, 4.2, 3.6, r=.4); slab(m, 0, .1, z, 4.0, 3.2, 3.3, P.wall2, .35, taper=.95); F = Face(m, 1.5); F.screen(.0, z + 2.35, 2.9, 1.45, 'prompt', P.a, P.b, .04); F.door(-1.1, z, .95, 1.4); F.box(.75, z + .75, 1.9, .5, dark(P.wall2, .3), 0, .3, bevel=.05); [F.box(.0 + i * .3, z + .85 - j * .2, .2, .12, pale(P.wall2, .3), .26, .06) for i in range(6) for j in range(2)]; snow(m, 0, .1, z + 3.26, 3.8, 3.0); antenna(m, 1.2, .8, z + 3.4, 1.2); [Face(m, 1.95, a).lamps(0, z + 1.6, 1.8, 1.2, 3, 2) for a in (90, -90)]
    m = new('house_b')   # a dome of the station
    drum(m, 0, 0, 0, 2.2, .4, P.base, n=28); drum(m, 0, 0, .4, 1.95, .9, P.trim, n=28, b=.04); dome(m, 0, 0, 1.3, 1.95, P.wall, .95, n=28, k=7); ring(m, 0, 0, 1.32, 1.98, .07, P.a, n=34); [ring(m, 0, 0, 1.3, 1.96, .05, P.trim, (90, 0, a), n=32, part=.5) for a in (0, 45, 90, 135)]; dome(m, 0, 0, 2.62, 1.36, SN, .5, n=24, k=5); F = Face(m, 1.9); slab(m, 0, -1.7, .3, 1.7, 1.3, 1.9, P.wall2, .3); Face(m, 2.35).door(0, .3, .95, 1.55); [Face(m, 1.86, a).disc(0, 1.95, .34, P.trim).disc(0, 1.95, .26, P.b, .07, .04) for a in (55, -55, 125, -125, 180)]
    m = new('house_c'); shop(m, P.wall, ('#b8604a', '#5a90b8', '#c8a868'), 'bars'); snow(m, 0, 0, 3.26, 4.3, 3.3); moved(m, lambda: (m.box((0, 0, 1.0), (2.0, .2, 2.0), P.trim, bevel=.04), m.box((0, -.1, 1.65), (1.1, .06, .6), P.metal, bevel=.02), m.box((.2, -.14, 1.65), (.25, .04, .45), P.trim, bevel=0), m.box((0, -.1, .6), (1.5, .06, 1.0), SN, bevel=.02), m.box((0, -.14, .8), (1.2, .03, .06), P.a, bevel=0), m.box((0, -.14, .55), (1.2, .03, .06), P.b, bevel=0)), -.5, .4, 3.4)   # a floppy disk as a sign
    m = new('hall')   # the first computer below, what comes next above
    slab(m, 0, 0, 0, 11, 7.4, .5, P.base, .6, b=.08); steps(m, 4.0, -3.9); slab(m, 0, .3, .5, 9.4, 5.2, 3.6, P.wall2, .4); F = Face(m, 2.3); F.door(0, .5, 1.7, 2.2)
    for s in (1, -1): [(F.disc(s * (1.9 + i * 1.35), 3.0, .55, P.trim), F.disc(s * (1.9 + i * 1.35), 3.0, .44, P.metal, .06, .05), F.disc(s * (1.9 + i * 1.35), 3.0, .13, P.trim, .1, .05, n=12), [F.box(s * (1.9 + i * 1.35) + cos(a) * .28, 3.0 + sin(a) * .28, .12, .12, P.trim, .1, .03) for a in (0, 2.09, 4.19)]) for i in range(2)]; F.lamps(s * 2.6, 1.6, 2.4, .9, 7, 3, P.b, on=.5)
    snow(m, 0, .3, 4.05, 9.2, 5.0); drum(m, 0, .4, 4.1, 2.2, .5, P.trim, n=28); m.cone((0, .4, 4.6), 1.7, .5, 4.6, P.wall, n=28, top=P.glass); m.cone((0, .4, 9.2), .5, .05, 2.6, P.glass, n=20, top=P.metal); [ring(m, 0, .4, zz, r, .08, P.a if i % 2 == 0 else P.b, t, n=36) for i, (zz, r, t) in enumerate(((5.6, 2.3, (0, 0, 0)), (7.2, 1.8, (12, 0, 0)), (8.8, 1.3, (-12, 0, 0))))]; m.ball((0, .4, 11.8), .2, P.a, n=10)
    m = new('fountain'); drum(m, 0, 0, 0, 2.4, .35, P.base, n=6, b=.05); drum(m, 0, 0, .3, 1.7, .3, P.trim, n=6, b=.05); [m.box((cos(a) * 1.25, sin(a) * 1.25, .62), (1.0, .09, .05), P.a, rot=(0, 0, math.degrees(a)), bevel=0) for a in np.arange(0, tau, tau / 6)]; drum(m, 0, 0, .5, .6, .8, P.metal, r2=.4, n=12)
    m = new('spin', ao=0)
    for a in (0, 60, 120): m.box((0, 0, 0), (.1, .1, 2.2), P.a, rot=(0, a, 0), bevel=0); [m.box((sin(math.radians(a)) * k * .7 + sin(math.radians(a + t)) * .19 * np.sign(k), 0, cos(math.radians(a)) * k * .7 + cos(math.radians(a + t)) * .19 * np.sign(k)), (.08, .08, .44), P.b, rot=(0, a + t, 0), bevel=0) for k in (1, -1) for t in (50, -50)]
    common('arch', 'glass', 'spike', 'fork', ('#b8604a', '#5a90b8', '#c8a868'))

def city(which): objs.clear(); globals()[which](); return list(objs)


if __name__ == '__main__':   # a look at one town's buildings: city.py -- <town> <folder>
    which, folder = sys.argv[sys.argv.index('--') + 1:][:2]; reset(); Model.facet = .16
    built = {m.name: m.build(**{**dict(ao=.5, ao_len=1.1, jitter=.02), **m.kw}) for m in city(which)}
    g = bpy.data.materials.new('lamp'); g.use_nodes = True
    pos = dict(house_a=(-10, 0), house_b=(-4.5, 1), house_c=(1.5, 0), hall=(4, 13), wall=(-9, 12), turret=(-15, 11), gate=(-10, 20), fountain=(8.5, 1), spin=(8.5, 1, 3.4), lamp=(5.4, -3), stall_red=(-2, -5), stall_blue=(2, -5), crate=(4.6, -5.5), barrel=(5.6, -5.4), bench=(12, -3), fence=(12, -5.5), signpost=(7.6, -4.4), board=(-6, -4.6), portal=(14, 3), screen=(18.5, 1), rack=(17, -4), pad=(-10, -5), flyer=(-10, -5, 2), deck=(16, 12), rail=(20, -6), bridge=(14, 20), pillar=(-14, 4), pillar_broken=(-14.5, 0), arch=(-3, 21))
    for n, o in built.items(): p = pos.get(n, (-14, -6)); o.location = (p[0], p[1], p[2] if len(p) > 2 else 0)
    studio(1400, 820, (3, 4, 2), 47, yaw=-10, pitch=24, lens=50, ground='#7d8a70'); shot(f'{folder}/city-{which}.png')
