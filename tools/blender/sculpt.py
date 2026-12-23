"""Smooth shapes for people: lofts, sheets, pipes, stars and locks of hair, all painted and tied to bones.

The alpha of a colour says how shiny the surface is: 1 is cloth, 0 is polished metal.
"""
import math
from kit import *

sin, cos, pi = math.sin, math.cos, math.pi
def shiny(k, *colors):
    for c in colors: SHINE[c] = k
    return colors if len(colors) > 1 else colors[0]


def mixw(a, b, t):
    a, b = (({x: 1.} if isinstance(x, str) else x) for x in (a, b))
    return {n: a.get(n, 0) * (1 - t) + b.get(n, 0) * t for n in {*a, *b}}


def vert(m, p, c, w, k=1., shine=None):
    """c is a name of a colour or linear numbers; w a bone, a share for each bone, or a function of the place."""
    v = m.bm.verts.new(p); g = SHINE.get(c, 0) if isinstance(c, str) else 0
    v[m.col] = (*np.clip(rgb(c) * k, 0, 1), 1 - (g if shine is None else shine))
    if callable(w): w = w(Vector(p))
    for b, x in ({w: 1.} if isinstance(w, str) else w).items():
        if x > .01: v[m.wgt][m._bone(b)] = x
    return v


def face(m, q, smooth=True):
    if len({id(v) for v in q}) < 3 or m.bm.faces.get(q): return
    f = m.bm.faces.new(q); f.smooth = smooth; return f


def spline(rows, sub):
    """Smooth curve through rows of numbers, with sub steps between neighbours."""
    P = [np.asarray(r, float) for r in rows]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for s in range(sub):
            t = s / sub; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def loft(m, secs, n=14, sub=3, cap=(1, 1), dome=.6, w=None, pw=2., fold=None, shine=None, level=False):
    """A skin over rings of (point, radius or (rx, ry), colour, weights). Ends are rounded by dome; fold(angle, i) scales the rings; level keeps them flat."""
    D = spline([[*p, *(r if isinstance(r, tuple) else (r, r)), *rgb(c)] for p, r, c, *_ in secs], sub)
    g = [SHINE.get(s[2], 0) if isinstance(s[2], str) else 0 for s in secs] if shine is None else [shine] * len(secs)
    rows = []
    for i, d in enumerate(D):
        j = min(i // sub, len(secs) - 2) if len(secs) > 1 else 0; t = i / sub - j
        rows.append([Vector(d[:3]), max(1e-4, d[3]), max(1e-4, d[4]), np.clip(d[5:8], 0, 1), w or mixw(secs[j][3], secs[j + 1][3], t), g[j] + (g[j + 1] - g[j]) * t])
    def end(k):
        a, b = (rows[0], rows[1]) if k == 0 else (rows[-1], rows[-2]); t = (a[0] - b[0]).normalized(); r = min(a[1], a[2]); t = Vector((0, 0, math.copysign(1, t.z))) if level else t; return [[a[0] + t * r * dome * sin(q), a[1] * cos(q), a[2] * cos(q), *a[3:]] for q in (.55, 1.05, 1.4)]
    if cap[0]: rows = end(0)[::-1] + rows
    if cap[1]: rows = rows + end(1)
    rings = []
    for i, (p, rx, ry, c, ww, gg) in enumerate(rows):
        t = (rows[min(i + 1, len(rows) - 1)][0] - rows[max(i - 1, 0)][0]).normalized(); x = Vector((1, 0, 0)); x = x - t * x.dot(t); x = x.normalized() if x.length > .2 else Vector((0, 1, 0)); y = t.cross(x); ring = []
        if level: x, y = Vector((1, 0, 0)), Vector((0, 1, 0))
        for j in range(n):
            a = j * math.tau / n; cx, sy = cos(a), sin(a)
            if pw != 2: cx, sy = math.copysign(abs(cx) ** (2 / pw), cx), math.copysign(abs(sy) ** (2 / pw), sy)
            k = fold(a, i / (len(rows) - 1)) if fold else 1
            ring.append(vert(m, p + x * rx * cx * k + y * ry * sy * k, c, ww, shine=gg))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(n): face(m, (a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    for k in (0, 1):
        if cap[k]: r = rings[-k]; face(m, r[::-1] if k == 0 else r)
    return rows


def ball(m, p, r, c, w, scale=(1, 1, 1), n=12, rot=(0, 0, 0), k=1.):
    R = Euler([math.radians(a) for a in rot]).to_matrix(); h = max(4, n * 2 // 3); rings = []
    for i in range(1, h):
        e = -pi / 2 + pi * i / h; rings.append([vert(m, Vector(p) + R @ Vector((cos(e) * cos(j * math.tau / n) * r * scale[0], cos(e) * sin(j * math.tau / n) * r * scale[1], sin(e) * r * scale[2])), c, w, k) for j in range(n)])
    lo, hi = (vert(m, Vector(p) + R @ Vector((0, 0, s * r * scale[2])), c, w, k) for s in (-1, 1))
    for a, b in zip(rings, rings[1:]):
        for j in range(n): face(m, (a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    for j in range(n): face(m, (lo, rings[0][(j + 1) % n], rings[0][j])); face(m, (hi, rings[-1][j], rings[-1][(j + 1) % n]))


def pipe(m, pts, r, c, w, closed=False, n=6, sub=1, flat=1.):
    """A cord along points; r may be a list. flat squeezes it towards the ground of whatever it lies on."""
    rr = r if isinstance(r, (list, tuple)) else [r] * len(pts); D = [[*p, q] for p, q in zip(pts, rr)]
    if sub > 1:
        D = spline(D + [D[0]] if closed else D, sub)
        if closed: D = D[:-1]
    P = [Vector(d[:3]) for d in D]; L = len(P); mid = sum(P, Vector()) / L; rings = []
    for i, p in enumerate(P):
        t = P[(i + 1) % L] - P[i - 1] if closed else P[min(i + 1, L - 1)] - P[max(i - 1, 0)]; t.normalize(); o = p - mid; o = o - t * o.dot(t)
        if o.length < 1e-5: o = t.orthogonal()
        o.normalize(); s = t.cross(o); q = D[i][3]; rings.append([vert(m, p + o * q * flat * cos(j * math.tau / n) + s * q * sin(j * math.tau / n), c, w) for j in range(n)])
    for i in range(L if closed else L - 1):
        a, b = rings[i], rings[(i + 1) % L]
        for j in range(n): face(m, (a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    if not closed: face(m, rings[0][::-1]); face(m, rings[-1])


def sheet(m, g, c, w, thick=.012, closed=False, under=.6, inner=None, pole=None):
    """Cloth over a grid of points g[i][j], with a lining. c is a colour or a function (i, j) giving colour and brightness."""
    I, J = len(g), len(g[0]); g = [[Vector(p) for p in r] for r in g]; at = lambda i, j: g[min(max(i, 0), I - 1)][j % J if closed else min(max(j, 0), J - 1)]
    out, back, F = [], [], []
    for i in range(I):
        a, b = [], []
        for j in range(J):
            du, dv = at(i + 1, j) - at(i - 1, j), at(i, j + 1) - at(i, j - 1); nn = dv.cross(du); nn = nn.normalized() if nn.length > 1e-7 else pole or Vector((0, 0, 1))
            cc, k = c(i, j) if callable(c) else (c, 1.)
            a.append(vert(m, g[i][j] + nn * thick / 2, cc, w, k)); b.append(vert(m, g[i][j] - nn * thick / 2, inner or cc, w, k * under))
        out.append(a); back.append(b)
    for i in range(I - 1):
        for j in range(J if closed else J - 1):
            q = (j + 1) % J; F += [face(m, (out[i][j], out[i][q], out[i + 1][q], out[i + 1][j])), face(m, (back[i][j], back[i][q], back[i + 1][q], back[i + 1][j])[::-1])]
    rim = [[(i, j) for j in range(J)] for i in (0, I - 1)] + ([] if closed else [[(i, j) for i in range(I)] for j in (0, J - 1)])
    for r in rim:
        for (i, j), (k, l) in zip(r, r[1:] + ([r[0]] if closed else [])): F.append(face(m, (out[i][j], out[k][l], back[k][l], back[i][j])))
    bmesh.ops.recalc_face_normals(m.bm, faces=[f for f in F if f])
    return g


def facing(d, up=(0, 0, 1)):
    """Turns a flat drawing (x across, z up, front towards -y) to look along d."""
    y = -Vector(d).normalized(); x = y.cross(Vector(up)).normalized(); z = x.cross(y).normalized(); return Matrix((x, y, z)).transposed()


def star(m, p, R, c, w, d=(0, -1, 0), up=(0, 0, 1), n=5, r=.48, deep=.32, turn=0):
    """A pointed star, raised in the middle."""
    F = facing(d, up); P = Vector(p); out = []
    for i in range(n * 2): a = pi / 2 + i * pi / n + math.radians(turn); q = R * (1 if i % 2 == 0 else r); out.append((cos(a) * q, sin(a) * q))
    for i in range(n * 2):
        a, b = out[i], out[(i + 1) % (n * 2)]; k = 1.12 if i % 2 else .86
        face(m, [vert(m, P + F @ Vector(v), c, w, k) for v in ((a[0], 0, a[1]), (0, -R * deep, 0), (b[0], 0, b[1]))][::-1], False)
        face(m, [vert(m, P + F @ Vector(v), c, w, .7) for v in ((a[0], 0, a[1]), (b[0], 0, b[1]), (b[0] * .9, R * deep * .6, b[1] * .9), (a[0] * .9, R * deep * .6, a[1] * .9))][::-1], False)


def buckle(m, p, w_, h, r, c, w, d=(0, -1, 0), pin=True):
    F = facing(d); P = Vector(p); k = min(w_, h) * .2; o = []
    for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        for t in ((0, 1) if sx * sz > 0 else (1, 0)): o.append(P + F @ Vector((sx * (w_ / 2 - k * t), 0, sz * (h / 2 - k * (1 - t)))))
    pipe(m, o, r, c, w, closed=True, n=6)
    if pin: pipe(m, [P + F @ Vector((-w_ * .45, -r, 0)), P + F @ Vector((w_ * .12, -r, 0))], r * .7, c, w)


def lock(m, pts, C, k=1., n=8, sub=4, w='head', c=None, under=.5, streak=.16, tip=0.):
    """A lock of hair through (x, y, z, width, thickness): flat to the head at C, ridged outside, and pointed at the end."""
    D = spline(pts, sub); P = [Vector(d[:3]) for d in D]; L = len(D); rings = []; rng = np.random.default_rng(int(abs(pts[0][0] * 7919 + pts[-1][2] * 104729)) % 99991); lines = rng.uniform(-1, 1, n)
    for i, d in enumerate(D):
        t = (P[min(i + 1, L - 1)] - P[max(i - 1, 0)]).normalized(); o = P[i] - C; o = o - t * o.dot(t); o = o.normalized() if o.length > 1e-4 else t.orthogonal().normalized(); s = o.cross(t); u = i / (L - 1); a, b = max(.0015, d[3]), max(.0015, d[4]); ring = []
        for j in range(n):
            q = j * math.tau / n; x, y = cos(q), sin(q); lit = .80 + .24 * max(0, y) ** 1.2 - (1 - under) * .55 * max(0, -y) + streak * lines[j] * (.4 + .6 * abs(x)); lit *= 1 + tip * u + .05 * sin(u * pi)
            ring.append(vert(m, P[i] + s * a * x + o * b * (y if y > 0 else y * .55), c or '#ffffff', w, k * lit * (.95 if c is None else 1.05), .42 if c is None else None))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(n): face(m, (a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    face(m, rings[0][::-1]); face(m, rings[-1])


def thin(m, keep):
    """Leave out the triangles that flat places do not need."""
    n = m.bones; m._thin(keep); m.bones = n
    for f in m.bm.faces: f.smooth = f.smooth


def shade(objs, amount=.5, length=.3, rays=22):
    """Darken where a surface is close to another. objs: (model, other models that stand in its light)."""
    trees = {}
    for m, others in objs:
        m.bm.normal_update()
        for q in (m, *others):
            if q.name not in trees: q.bm.normal_update(); trees[q.name] = BVHTree.FromBMesh(q.bm)
    rng = np.random.default_rng(1); dirs = rng.normal(size=(rays, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; dirs = [Vector(d) for d in dirs]
    for m, others in objs:
        ts = [trees[q.name] for q in (m, *others)]
        for v in m.bm.verts:
            n = v.normal; o = v.co + n * .006; hit = tot = 0.
            for d in dirs:
                c = d.dot(n)
                if c < 0: d, c = -d, -c
                tot += c; near = min((r[3] for r in (t.ray_cast(o, d, length) for t in ts) if r[0] is not None), default=None)
                if near is not None: hit += c * (1 - near / length)
            k = 1 - amount * min(1, hit / tot * 1.25); c = v[m.col]; v[m.col] = (c[0] * (k + (1 - k) * .1), c[1] * k, c[2] * (k + (1 - k) * .1), c[3])
