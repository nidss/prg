"""Buildings and plants of the other nine towns, one set to a file. Names match town.py and nature.py,
so the game can swap a set in: python, java, kotlin, perl, css, php, swift, ruby, vb."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ARGS = sys.argv[sys.argv.index('--') + 1:]; WHICH = ARGS[0]; PREVIEW = ARGS[1] if len(ARGS) > 1 else None
sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
rng = np.random.default_rng(7); objs = []
def new(name, **k): m = Model(name); m.kw = k; objs.append(m); return m
def vary(c, k=.07): return tuple(np.clip(rgb(c) * (1 + rng.uniform(-k, k)), 0, 1))
def mix(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * t)
def ring(n, r, a0=0): return [(cos(a0 + i * tau / n) * r, sin(a0 + i * tau / n) * r, a0 + i * tau / n) for i in range(n)]

# --- pieces ------------------------------------------------------------------------------------------
class Look:
    wall, wall2, trim, base, roof, roof2, door, glow, metal, shut = '#f6e6c8', '#f6e6c8', '#7d4f30', '#8d8a90', '#d2603f', '#3f7fb5', '#8a4b2c', '#ffdf8a', '#f0b73c', '#4f8f8a'
def gable(m, w, d, z, h, color, over=.35, rows=4, turn=False, wall=None, cols=None, top=None):
    """Two slopes of overlapping slabs; the ridge runs along x, or y when turned."""
    if turn: w, d = d, w
    old = set(m.bm.verts); half = d / 2 + over; tan = h / (d / 2); a = math.atan(tan); L = half / cos(a); n = cols or max(3, round((w + 2 * over) / 1.0))
    for s in (1, -1):
        for r in range(rows):
            u = (r + .5) / rows; yy = s * half * (1 - u); zz = z + h - half * (1 - u) * tan + .07 / cos(a); tw = (w + 2 * over) / n
            for i in range(n): m.box((-w / 2 - over + tw * (i + .5), yy, zz), (tw * .985, L / rows * 1.24, .11), vary(mix(color, top or '#ffffff', (.12 if not top else .9 if r > rows - 2 else 0) + .06 * u), .07), rot=(-s * (math.degrees(a) - 5), 0, 0), bevel=.025)
    m.box((0, 0, z + h + .12), (w + 2 * over + .1, .24, .18), vary(top or color, .02), bevel=.05); m.prism([(-d / 2, z), (d / 2, z), (0, z + h - .05)], -w / 2 + .02, w / 2 - .02, wall or Look.wall, axis='x')
    vs = [v for v in m.bm.verts if v not in old]
    if turn: bmesh.ops.transform(m.bm, matrix=Matrix.Rotation(pi / 2, 4, 'Z'), verts=vs)
def hip(m, w, d, z, h, color, over=.4, tiers=2, top=None, curl=0):
    """Four slopes, in tiers that get smaller."""
    for t in range(tiers):
        k = 1 - t / tiers * .62; zz = z + h * t / tiers * .86; hh = h / tiers * 1.28; q = [(sx * (w / 2 + over) * k, sy * (d / 2 + over) * k) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; k2 = max(.02, k - .72) if t < tiers - 1 else .03
        lo = [m.bm.verts.new((x, y, zz + curl)) for x, y in q]; hi = [m.bm.verts.new((x * k2 / k, y * k2 / k, zz + hh)) for x, y in q]; md = [m.bm.verts.new(((q[i][0] + q[(i + 1) % 4][0]) / 2, (q[i][1] + q[(i + 1) % 4][1]) / 2, zz - .06)) for i in range(4)]; un = [m.bm.verts.new((x * .9, y * .9, zz + .02)) for x, y in q]
        c, c2 = vary(color, .05), vary(mix(color, top or '#ffffff', .8 if top else .22), .03)
        for v in lo + md + un: v[m.col] = (*c, 1)
        for v in hi: v[m.col] = (*c2, 1)
        for i in range(4): j = (i + 1) % 4; m.bm.faces.new((lo[i], md[i], hi[i])); m.bm.faces.new((md[i], lo[j], hi[j])); m.bm.faces.new((md[i], hi[j], hi[i])); m.bm.faces.new((lo[j], md[i], lo[i], un[i], un[j]))
        m.bm.faces.new(hi)
def cone(m, r, z, h, color, n=10, tiers=1, top=None, x=0, y=0, over=.35, tip=None):
    for t in range(tiers): k = 1 - t / tiers * .6; m.cone((x, y, z + h * t / tiers * .82), (r + over) * k, .03 if t == tiers - 1 else r * k * .35, h / tiers * (1.25 if t < tiers - 1 else 1.18), vary(color, .05), n=n, smooth=False, top=mix(color, top or '#ffffff', .85 if top else .22), rot=(0, 0, t * 180 / n))
    if tip: m.ball((x, y, z + h * 1.04), .14 + r * .03, tip, n=8)
def dome(m, r, z, color, x=0, y=0, sq=1., top=None, tip=None, n=12):
    vs = m.ball((x, y, z), r, color, scale=(1, 1, sq), top=top or mix(color, '#ffffff', .25), n=n)
    for f in {f for v in vs for f in v.link_faces}: f.smooth = False
    if tip: m.cone((x, y, z + r * sq * .96), .07, .02, r * .5, tip, n=6); m.ball((x, y, z + r * sq * 1.05), .1 + r * .04, tip, n=8)
def window(m, x, y, z, w=.6, h=.8, side='y', s=-1, kind='shut', flowers=False):
    def at(dx, dy, dz): return (x + dx, y + dy * s, z + dz) if side == 'y' else (x + dy * s, y + dx, z + dz)
    def sz(a, b, c): return (a, b, c) if side == 'y' else (b, a, c)
    m.box(at(0, .02, 0), sz(w, .06, h), Look.glow, bevel=0, top='#fff4c9'); m.box(at(0, .05, 0), sz(.05, .06, h), Look.trim, bevel=0); m.box(at(0, .05, 0), sz(w, .06, .05), Look.trim, bevel=0)
    for k in (1, -1): m.box(at(k * w / 2, .05, 0), sz(.09, .1, h + .1), Look.trim, bevel=.015); m.box(at(0, .05, k * h / 2), sz(w + .14, .12, .09), Look.trim, bevel=.015)
    if kind == 'shut': [m.box(at(k * (w / 2 + .19), .045, 0), sz(.24, .06, h), Look.shut, bevel=.015) for k in (1, -1)]
    if flowers: m.box(at(0, .16, -h / 2 - .14), sz(w + .1, .22, .16), Look.trim, bevel=.02); [m.rock(at((i - 1.5) * w / 4, .18, -h / 2 - .02), .1, ('#ff6f7d', '#ffd45c', '#ffffff', '#7fd86a')[i], seed=i) for i in range(4)]
def door(m, x, y, z=0, w=.9, h=1.6, color=None):
    m.box((x, y - .03, z + h / 2), (w, .12, h), color or Look.door, bevel=.02, top=mix(color or Look.door, '#ffffff', .12)); m.box((x, y - .05, z + h + .1), (w + .4, .22, .2), Look.trim, bevel=.03); m.box((x, y - .32, z + .05), (w + .5, .6, .14), Look.base, bevel=.04); m.ball((x + w * .3, y - .12, z + h * .5), .05, Look.metal, n=6)
    for s in (1, -1): m.box((x + s * (w / 2 + .08), y - .05, z + h / 2), (.16, .2, h + .06), Look.trim, bevel=.03)
def body(m, w, d, z0, z1, color=None, kind='plain', taper=1.):
    c = color or Look.wall; H = z1 - z0
    m.box((0, 0, (z0 + z1) / 2), (w, d, H), mix(c, Look.trim, .16), bevel=.05, top=c, taper=taper)
    if kind == 'timber':
        for x in (-1, 1):
            for y in (-1, 1): m.box((x * w / 2, y * d / 2, (z0 + z1) / 2), (.2, .2, H), Look.trim, bevel=.03)
        for z in (z0 + .09, z1 - .09): [m.box((0, y * d / 2, z), (w + .1, .16, .18), Look.trim, bevel=.03) for y in (-1, 1)]; [m.box((x * w / 2, 0, z), (.16, d + .1, .18), Look.trim, bevel=.03) for x in (-1, 1)]
    if kind == 'log':
        n = round(H / .3)
        for i in range(n):
            z = z0 + (i + .5) * H / n
            for s in (1, -1): m.cone((-w / 2 - .22, s * d / 2, z), .165, .165, w + .44, vary(c, .1), rot=(0, 90, 0), n=6, smooth=False); m.cone((s * w / 2, -d / 2 - .22, z + .1), .155, .155, d + .44, vary(c, .1), rot=(-90, 0, 0), n=6, smooth=False)
    if kind == 'stone': [m.box((rng.uniform(-w / 2 + .3, w / 2 - .3), s * d / 2, rng.uniform(z0 + .2, z1 - .2)), (rng.uniform(.4, .7), .1, .28), vary(Look.base, .14), bevel=.03) for s in (1, -1) for _ in range(5)]; [m.box((s * w / 2, rng.uniform(-d / 2 + .3, d / 2 - .3), rng.uniform(z0 + .2, z1 - .2)), (.1, rng.uniform(.4, .7), .28), vary(Look.base, .14), bevel=.03) for s in (1, -1) for _ in range(4)]
    if kind == 'adobe': [m.cone((-w / 2 + .4 + i * (w - .8) / 4, -d / 2 - .25, z1 - .32), .07, .07, d + .5, Look.trim, rot=(-90, 0, 0), n=6) for i in range(5)]
def base(m, w, d, h=.4): m.box((0, 0, h / 2), (w + .3, d + .3, h), Look.base, bevel=.07, top=mix(Look.base, '#ffffff', .2))
def awning(m, x, y, z, w, c1, c2='#fff4e4', drop=.9):
    n = round(w / .42)
    for i in range(n): m.box((x - w / 2 + (i + .5) * w / n, y - drop / 2, z), (w / n * .99, drop * 1.08, .07), (c1, c2)[i % 2], rot=(24, 0, 0), bevel=.01); m.box((x - w / 2 + (i + .5) * w / n, y - drop, z - .3), (w / n * .99, .05, .2), (c1, c2)[i % 2], bevel=.01)
def wares(m, x, y, z, w, cols):
    m.box((x, y, z - .08), (w, .62, .12), Look.trim, bevel=.03); [m.rock((x - w / 2 + (i + .5) * w / 7, y + rng.uniform(-.12, .12), z + .09), .13, vary(cols[i % len(cols)]), seed=i, rough=.08) for i in range(7)]
def shop(m, kind, roofc, cols, w=4.6, d=3.6, roof=None, z=2.9):
    base(m, w, d); body(m, w, d, .4, z, kind=kind); (roof or (lambda: gable(m, w, d, z, 1.7, roofc)))(); door(m, 1.45, -d / 2 - .02, .32); m.box((-.75, -d / 2 - .03, 1.55), (2.2, .08, 1.1), Look.glow, bevel=0, top='#fff4c9')
    for x in (-1.88, -.75, .38): m.box((x, -d / 2 - .08, 1.55), (.1, .1, 1.25), Look.trim, bevel=.02)
    wares(m, -.75, -d / 2 - .38, 1.0, 2.5, cols); awning(m, -.75, -d / 2 - .02, 2.42, 2.9, roofc)
def stall(name, c, cols):
    m = new(name); [m.box((x, y, 1.1), (.12, .12, 2.2), Look.trim, bevel=.02) for x in (-1.2, 1.2) for y in (-.7, .7)]; m.box((0, -.4, .5), (2.5, .8, 1.0), Look.trim, bevel=.04, top=mix(Look.trim, '#ffffff', .2))
    for k in range(3): m.box((-.8 + k * .8, -.42, 1.08), (.7, .7, .16), mix(Look.trim, '#ffffff', .15), bevel=.02); [m.rock((-.8 + k * .8 + rng.uniform(-.2, .2), -.42 + rng.uniform(-.2, .2), 1.22), .11, vary(cols[k % len(cols)]), seed=i, rough=.08) for i in range(5)]
    for i in range(6): [m.box((-1.25 + (i + .0) * .5, s * .48, 2.36), (.495, 1.1, .07), (c, '#fff4e4')[i % 2], rot=(-s * 24, 0, 0), bevel=.01) for s in (1, -1)]
def pillar_gate(c, c2, tall=5.2, w=2.0, cap=None, lintel=True, emblem=None):
    m = new('gate')
    for s in (1, -1): m.box((s * 3.6, 0, tall / 2), (w, w, tall), c, bevel=.1, top=c2, taper=.9); m.box((s * 3.6, 0, .3), (w + .4, w + .4, .6), Look.base, bevel=.07); cap and cap(m, s * 3.6, tall)
    if lintel: m.box((0, 0, tall - .5), (5.6, 1.1, .9), c2, bevel=.08); m.box((0, 0, tall - 1.05), (5.4, .8, .22), Look.trim, bevel=.04)
    if emblem: emblem(m, tall - .5)
    return m
def basin(m, water, water2, rim=None, r=2.3):
    m.cone((0, 0, 0), r + .25, r + .2, .2, Look.base, n=12, smooth=False); m.cone((0, 0, .1), r, r, .55, rim or Look.base, n=12, smooth=False, top=mix(rim or Look.base, '#ffffff', .25)); m.cone((0, 0, .66), r - .3, r - .3, .06, water, n=12, top=water2, smooth=False)
def smoke(m, x, y, z, k=1.): [m.rock((x + sin(i * 1.3) * .22 * k, y + cos(i) * .1, z + i * .5 * k), (.24 + i * .09) * k, '#ffffff', seed=i, top='#ffffff', rough=.12) for i in range(3)]

# --- plants -------------------------------------------------------------------------------------------
def crown(light, dark, z0, z1): return lambda p, c: rgb(dark) + (rgb(light) - rgb(dark)) * np.clip((p[:, 2] - z0) / (z1 - z0) + np.sin(p[:, 0] * 7 + p[:, 2] * 4) * np.sin(p[:, 1] * 8) * .13, 0, 1)[:, None]
def trunk(m, h, r=.17, bend=0, c='#7a4e30'): m.clay([Blob((0, 0, 0), r * 1.5, (0, 0, h * .3), r, color=c), Blob((0, 0, h * .3), r, (bend, 0, h), r * .7, color=c)] + [Blob((cos(a) * r, sin(a) * r, .1), r * .6, (cos(a) * r * 2.3, sin(a) * r * 2.3, 0), r * .3, color=c) for a in (.4, 2.5, 4.6)], h=.085, k=.06)
def leaves(m, seed, n, z, R, size, light, dark, flat=.8, x0=0):
    q = np.random.default_rng(seed); bl = [Blob((x0, 0, z), R * .8, squash=(1, 1, flat), color=light)]
    for i in range(n): a = i * 2.4 + q.uniform(-.3, .3); u = q.uniform(-.75, .95); k = math.sqrt(max(0, 1 - u * u)); bl.append(Blob((x0 + cos(a) * k * R * .72, sin(a) * k * R * .72, z + u * R * .7 * flat), size * q.uniform(.8, 1.2), color=light))
    m.clay(bl, h=.14, k=.1, paint=crown(light, dark, z - R * flat, z + R * flat))
def tree(name, seed, h, R, light, dark, flat=.8, n=12, bark='#7a4e30'): m = new(name); trunk(m, h, .13 + R * .04, c=bark); leaves(m, seed, n, h + R * .62, R, R * .46, light, dark, flat); return m
def frond(m, o, a, L, up, droop, c, c2, w=.26):
    """One bent leaf made of flat pieces."""
    P = []; k = 5
    for i in range(k + 1): t = i / k; P.append((Vector(o) + Vector((cos(a) * L * t, sin(a) * L * t, up * t - droop * t * t)), w * (sin(pi * min(1, t * .92 + .12)) ** .7)))
    side = Vector((-sin(a), cos(a), 0))
    for (p, u), (q, v), i in zip(P, P[1:], range(k)):
        for s in (1, -1):
            pts = [p, q, q + side * s * v + Vector((0, 0, -.1)), p + side * s * u + Vector((0, 0, -.1))]
            for fl in (1, -1):
                f = m.bm.faces.new([m.bm.verts.new(x + Vector((0, 0, .008 * fl))) for x in (pts if s * fl < 0 else pts[::-1])]); col = mix(c, c2, i / k + (.12 if s > 0 else 0))
                for x in f.verts: x[m.col] = (*col, 1)
def palm(name, h, c, c2, bark='#9a6a42', nuts='#6b4226', n=9, L=1.9, bend=.5):
    m = new(name, ao=.35)
    for i in range(7): t = i / 7; m.cone((bend * t * t, 0, h * t), .2 - t * .06, .24 - t * .07, h / 7 * 1.12, vary(bark, .08), n=7, smooth=False, rot=(0, math.degrees(math.atan(2 * bend * t / h)), 0))
    for i in range(n): frond(m, (bend, 0, h), i * tau / n + .2 * (i % 2), L * (1 - .12 * (i % 3)), .7 + .25 * (i % 2), 1.5, c, c2, .3)
    [m.rock((bend + cos(a) * .2, sin(a) * .2, h - .12), .13, nuts, seed=int(a * 3), rough=.05) for a in (0, 2.1, 4.2)] if nuts else 0
def ferns(name, c, c2, n=9, L=.75, extra=None):
    m = new(name, ao=.3); [frond(m, (0, 0, .05), i * tau / n, L * (.8 + .25 * (i % 2)), .75, .6, c, c2, .17) for i in range(n)]
    if extra: [m.rock((cos(a) * .16, sin(a) * .16, .4), .09, extra, seed=int(a)) for a in (0, 2, 4)]
def bush(c, c2, dots=None, name='bush'):
    m = new(name); m.clay([Blob((x, y, z), r, color=c) for x, y, z, r in ((0, 0, .36, .42), (.36, .1, .28, .32), (-.36, -.05, .3, .33), (.05, -.28, .24, .3), (0, .28, .28, .3))], h=.095, k=.07, paint=crown(c, c2, 0, .75))
    if dots: [m.rock((cos(i * 2.4) * .5, sin(i * 2.4) * .42, .34 + .3 * ((i * 7) % 5) / 5), .07, dots, seed=i) for i in range(9)]
def rocks(c, c2, moss=None):
    for i, s in enumerate(((1.15, .95, .75), (.9, 1.2, 1.2), (1.6, 1.2, .6))):
        m = new(f'rock_{"abc"[i]}', jitter=.05); m.rock((0, 0, .35 * s[2]), .8, c, scale=s, seed=i + 3, detail=2, rough=.13, top=c2); m.rock((.8, -.35, .16), .32, c, seed=i + 13, top=c2)
        if moss: m.rock((-.05, .05, .35 * s[2] + .62 * s[2]), .5, moss, scale=(1.1 * s[0], s[1], .22), seed=i + 40, detail=2, rough=.05, top=mix(moss, '#ffffff', .2))
    m = new('cliff', jitter=.06)
    for i, (x, y, z, r, s) in enumerate(((0, 0, 2.2, 2.6, (1.2, 1, 1.35)), (2.6, .4, 1.4, 2.0, (1.1, 1, 1.2)), (-2.5, .3, 1.7, 2.1, (1.1, 1, 1.3)), (.8, -1.2, .8, 1.5, (1.4, 1, 1)))): m.rock((x, y, z), r, c, scale=s, seed=i + 30, detail=2, rough=.12, top=c2)
    if moss: [m.rock((x, y, z), r, moss, scale=(1.2, 1.1, .22), seed=i + 50, detail=2, rough=.06, top=mix(moss, '#ffffff', .2)) for i, (x, y, z, r) in enumerate(((0, 0, 5.35, 1.7), (-2.4, .3, 4.1, 1.35), (2.6, .4, 3.5, 1.25)))]
def crystals(name, c, c2, k=1.):
    m = new(name)
    for x, y, r, h, rx, ry in ((0, 0, .26, 1.9, 4, 0), (.36, .1, .18, 1.2, 26, 4), (-.34, .05, .2, 1.35, -24, -6), (.05, -.3, .15, .85, 6, 28)):
        h *= k; m.cone((x, y, -.1), r * .8, r, h * .7, c, rot=(ry, rx, 0), n=6, smooth=False, top=mix(c, c2, .5)); tip = Vector((x, y, -.1)) + Euler((math.radians(ry), math.radians(rx), 0)).to_matrix() @ Vector((0, 0, h * .7)); m.cone(tuple(tip), r, .002, h * .3, mix(c, c2, .5), rot=(ry, rx, 0), n=6, smooth=False, top=c2)
def torch(c, glow, glow2, bowl): m = new('lamp', ao=.3); m.cone((0, 0, 0), .2, .14, .25, Look.base, n=8); m.cone((0, 0, .2), .08, .06, 2.0, c, n=6, smooth=False); m.cone((0, 0, 2.15), .1, .3, .28, bowl, n=8, smooth=False); m.cone((0, 0, 2.4), .24, .02, .55, glow, n=6, smooth=False, top=glow2)
def lantern(c, glow, glow2, hat): m = new('lamp', ao=.3); m.cone((0, 0, 0), .2, .14, .25, Look.base, n=8); m.cone((0, 0, .2), .07, .06, 2.5, c, n=6, smooth=False); m.box((.2, 0, 2.62), (.55, .07, .07), c, bevel=.01); m.rock((.42, 0, 2.22), .24, glow, scale=(1, 1, 1.15), seed=1, rough=0, top=glow2); m.cone((.42, 0, 2.44), .22, .05, .12, hat, n=6, smooth=False); m.cone((.42, 0, 1.92), .1, .13, .07, hat, n=6)


# --- the sets -------------------------------------------------------------------------------------------
def python():   # a temple town in the jungle
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#c9c2a4', '#6b4a2e', '#8f9478', '#7a4a2a', '#f2c53d', '#3f8f6a'; LEAF, LEAF2, MOSS, G = '#4f9b46', '#a8d85a', '#6fae4c', '#f2c53d'
    moss = lambda m, pts: [m.rock(p, r, MOSS, scale=(1.2, 1, .35), seed=i, top='#a8d86a') for i, (p, r) in enumerate(pts)]
    m = new('house_a'); base(m, 4, 3.4); body(m, 4, 3.4, .4, 2.6, kind='stone', taper=.94); hip(m, 4, 3.4, 2.6, 2.1, LEAF, tiers=3, top=LEAF2); door(m, -.8, -1.7, .32); window(m, .95, -1.68, 1.6); window(m, 1.95, 0, 1.6, side='x', s=1); window(m, -1.95, 0, 1.6, side='x', s=-1); moss(m, [((1.7, -1.5, .45), .35), ((-1.8, 1.4, .45), .4)])
    m = new('house_b'); m.cone((0, 0, 0), 2.05, 1.95, .4, Look.base, n=10, smooth=False); m.cone((0, 0, .4), 1.75, 1.6, 2.4, Look.wall, n=10, smooth=False, top='#e2dcc0'); cone(m, 1.75, 2.75, 2.7, LEAF, n=10, tiers=3, top=LEAF2, over=.55, tip=G); door(m, 0, -1.66, .32); [window(m, s * 1.68, 0, 1.7, side='x', s=s) for s in (1, -1)]; moss(m, [((1.3, -1.1, .45), .35)])
    m = new('house_c'); shop(m, 'stone', '#e08a3c', ('#f2b441', '#e2604f', '#8fd04f'), roof=lambda: hip(m, 4.6, 3.6, 2.9, 2.0, LEAF, tiers=3, top=LEAF2))
    m = new('hall')
    for i in range(5): m.box((0, .2, .55 + i * 1.1), (11 - i * 1.9, 7.4 - i * 1.15, 1.12), vary('#b9b596', .05), bevel=.08, top='#d8d4b4'); m.box((0, .2, 1.05 + i * 1.1), (11.15 - i * 1.9, 7.55 - i * 1.15, .16), '#8f9478', bevel=.04)
    for i in range(14): m.box((0, -4.0 + i * .28, .2 + i * .36), (2.6, .5, .4), vary('#d8d4b4', .04), bevel=.03)
    [m.box((s * 1.55, -2.3, 2.5), (.35, 4.6, .4), '#8f9478', rot=(52, 0, 0), bevel=.05) for s in (1, -1)]
    m.box((0, .2, 6.4), (3.0, 2.4, 1.6), Look.wall, bevel=.06); door(m, 0, -1.0, 5.6, 1.1, 1.3, '#3a2a4a'); hip(m, 3.0, 2.4, 7.2, 1.7, G, tiers=2, top='#fff0a0')
    for s in (1, -1): m.clay([Blob((s * 2.4, -3.6, .3), .42, (s * 2.4, -3.7, 1.7), .34, color='#4fb866'), Blob((s * 2.4, -3.7, 1.7), .34, (s * 2.4, -4.15, 2.3), .3, color='#4fb866'), Blob((s * 2.4, -4.15, 2.3), .3, (s * 2.4, -4.65, 2.2), .2, color='#7fd86a')], h=.14, k=.08); [m.ball((s * 2.4 + t * .24, -4.3, 2.5), .1, G, n=6) for t in (1, -1)]
    moss(m, [((4.2, -2.6, 1.15), .7), ((-3.6, -2.4, 2.25), .6), ((3.0, 2.0, 3.3), .6)])
    m = new('fountain'); basin(m, '#2fa8b8', '#8fe8e0', '#b9b596'); P = [(cos(a) * r, sin(a) * r, z) for a, r, z in ((0, 1.1, .8), (1.2, 1.1, .95), (2.4, 1.0, 1.1), (3.6, .9, 1.3), (4.8, .75, 1.6), (6.0, .5, 1.95), (7.0, .25, 2.5))] + [(0, -.1, 3.1), (0, -.5, 3.5)]
    m.clay([Blob(P[i], .3 - abs(i - 3) * .02, P[i + 1], .3 - abs(i - 2) * .02, color='#4fb866') for i in range(7)] + [Blob(P[7], .27, P[8], .2, color='#7fd86a')], h=.12, k=.06, paint=lambda p, c: dab(c, G, np.sin(p[:, 2] * 9 + np.arctan2(p[:, 1], p[:, 0]) * 2) * .1 - .05, .03)); [m.ball((s * .2, -.45, 3.62), .09, '#ff6a3c', n=6) for s in (1, -1)]
    m = new('wall'); m.box((0, 0, 1.4), (8, 1.2, 2.8), '#a9a888', bevel=.06, top='#c9c6a6'); m.box((0, 0, .25), (8.05, 1.5, .5), Look.base, bevel=.06); [m.box((-3.5 + i * 1.0, 0, 3.0), (.7, 1.0, .5), vary('#b9b596'), bevel=.06) for i in range(8)]; [m.box((rng.uniform(-3.6, 3.6), s * .62, rng.uniform(.6, 2.5)), (.7, .08, .35), vary(Look.base, .15), bevel=.03) for s in (1, -1) for _ in range(9)]; moss(m, [((-2, 0, 2.95), .5), ((2.7, .1, 2.95), .6)]); [frond(m, (x, -.65, 2.7), -pi / 2, .5, 0, 1.5, LEAF, LEAF2, .16) for x in (-3, -.6, 1.6)]
    pillar_gate('#a9a888', '#c9c6a6', cap=lambda m, x, z: (m.box((x, 0, z + .3), (2.3, 2.3, .6), '#c9c6a6', bevel=.07), m.clay([Blob((x, .3, z + .7), .5, (x, -.5, z + 1.4), .42, color='#4fb866'), Blob((x, -.5, z + 1.4), .42, (x, -1.2, z + 1.25), .26, color='#7fd86a')], h=.16, k=.1), [m.ball((x + s * .3, -.75, z + 1.65), .12, G, n=6) for s in (1, -1)]), emblem=lambda m, z: m.rock((0, -.6, z), .4, G, scale=(1, .4, 1), rough=0, top='#fff0a0'))
    m = new('turret'); [m.box((0, 0, .8 + i * 1.5), (3.3 - i * .5, 3.3 - i * .5, 1.55), vary('#a9a888', .04), bevel=.08, top='#c9c6a6') for i in range(4)]; hip(m, 2.0, 2.0, 6.0, 1.6, LEAF, tiers=2, top=LEAF2)
    torch('#6b4a2e', '#ff9a2e', '#fff0a0', '#8f9478'); stall('stall_red', '#e08a3c', ('#f2b441', '#e2604f', '#8fd04f')); stall('stall_blue', '#4f9b46', ('#e88fb4', '#8fd04f', '#f2d24a'))
    tree('tree_a', 3, 3.6, 2.1, '#8fd04a', '#1f7046', .5, 13, '#6b5236'); palm('tree_b', 3.6, '#2f8a46', '#a8d85a'); tree('tree_c', 5, 2.4, 1.3, '#ff9a5c', '#c2483a', .8, 10); tree('tree_d', 9, 4.4, 1.7, '#5fb84f', '#1f6a4a', .8, 13, '#6b5236'); palm('pine', 5.0, '#2f7a4a', '#7fc85a', L=2.2, bend=.9)
    ferns('bush', '#2f8a46', '#a8e05a'); ferns('berry', '#2f7a5a', '#8fd86a', extra='#ff5a6a'); rocks('#7d8270', '#b4b898', MOSS)

def java():   # a coffee village on a volcano
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#ead2ae', '#5a3722', '#57505a', '#a8482c', '#f2a93b', '#c2562e'; TH, TH2, CUP = '#b07a3f', '#e8bf74', '#fff6e8'
    m = new('house_a'); m.cone((0, 0, 0), 2.1, 2.0, .45, Look.base, n=10, smooth=False); m.cone((0, 0, .45), 1.8, 1.72, 2.1, Look.wall, n=10, smooth=False, top='#f8ead0'); cone(m, 1.8, 2.5, 2.5, TH, n=10, tiers=3, top=TH2, over=.6); door(m, 0, -1.76, .36); [window(m, s * 1.74, 0, 1.65, side='x', s=s) for s in (1, -1)]; [m.cone((x * 1.78, y * 1.78, .4), .1, .09, 2.2, Look.trim, n=6) for x, y, _ in ring(10, 1, .31)]
    def cup(m, r, h, z=.3, brew=True):
        m.cone((0, 0, z - .28), r * 1.55, r * 1.62, .22, '#e4d2b8', n=14, smooth=False, top=CUP); m.cone((0, 0, z), r * .8, r * 1.08, h, '#efe0c8', n=12, smooth=False, top='#ffffff'); m.cone((0, 0, z + h * .56), r * .975, r * 1.0, h * .13, '#d2562e', n=12, smooth=False); m.cone((0, 0, z + h), r * 1.12, r * 1.12, .14, '#ffffff', n=12, smooth=False); brew and m.cone((0, 0, z + h + .1), r * .98, r * .98, .07, '#6b3a1e', n=12, top='#a8703c', smooth=False)
        P = [(r * .95, 0, z + h * .8), (r * 1.5, 0, z + h * .78), (r * 1.62, 0, z + h * .5), (r * 1.4, 0, z + h * .24), (r * .85, 0, z + h * .24)]; m.clay([Blob(P[i], .15 * r / 1.7, P[i + 1], .15 * r / 1.7, color='#fff6e8') for i in range(4)], h=.09, k=.04)
    m = new('house_b'); cup(m, 1.75, 3.6); door(m, -.1, -1.52, .2); window(m, 0, -1.76, 2.9, .7, .7); smoke(m, .2, 0, 4.4)
    m = new('house_c'); shop(m, 'timber', '#e07a34', ('#6b3a1e', '#a8482c', '#e8c48a'), roof=lambda: hip(m, 4.6, 3.6, 2.9, 1.9, TH, tiers=2, top=TH2))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#7d7480'); m.cone((0, 0, .5), 3.3, 2.7, 4.6, '#c2562e', n=12, smooth=False, top='#ee8a4c'); m.cone((0, 0, .5), 3.45, 3.4, .6, '#5a3722', n=12, smooth=False); m.cone((0, 0, 5.0), 2.85, 2.75, .35, G2 := '#f2c06a', n=12, smooth=False); dome(m, 2.6, 5.2, '#d8683a', sq=.7, tip='#f2c06a'); m.ball((0, 0, 7.4), .42, G2, n=8)
    m.clay([Blob((-2.6, 0, 1.8), .75, (-4.0, 0, 3.2), .5, color='#c2562e'), Blob((-4.0, 0, 3.2), .5, (-4.7, 0, 4.7), .32, color='#ee8a4c')], h=.2, k=.1); P = [(2.6, 0, 4.3), (4.3, 0, 4.5), (4.8, 0, 3.4), (4.4, 0, 2.2), (3.0, 0, 1.6)]; m.clay([Blob(P[i], .3, P[i + 1], .3, color='#5a3722') for i in range(4)], h=.17, k=.08); door(m, 0, -3.25, .5, 1.6, 2.2, '#5a3722'); [window(m, s * 1.9, -2.5, 3.0, .8, 1.0) for s in (1, -1)]; m.cone((0, -2.85, 4.1), .5, .5, .12, G2, rot=(82, 0, 0), n=10); m.rock((0, -2.98, 4.12), .3, '#5a3722', scale=(.75, .4, 1), seed=2, rough=.03); smoke(m, -4.9, 0, 5.3, 1.3)
    [m.box((s * 4.4, -2.7, 1.0), (1.4, 1.2, 1.1), '#c9a070', bevel=.12, top='#e8c48a') for s in (1, -1)]
    m = new('fountain'); basin(m, '#5a2f18', '#a8683a', '#57505a'); g = set(m.bm.verts); cup(m, .95, 1.4, z=1.25); m.cone((0, 0, .6), .5, .35, .45, Look.base, n=8, smooth=False); [m.clay([Blob((cos(a) * 1.0, sin(a) * 1.0, 2.6), .09, (cos(a) * 1.35, sin(a) * 1.35, .8), .11, color='#8a4f28')], h=.08, k=.02) for a in (.8, 2.3, 3.9, 5.4)]; smoke(m, 0, 0, 3.1, .8)
    m = new('wall'); [m.cone((-3.8 + i * .5, 0, 0), .26, .24, 2.6 + .25 * (i % 3), vary('#8a5a36', .1), n=6, smooth=False) for i in range(16)]; [m.cone((-3.8 + i * .5, 0, 2.6 + .25 * (i % 3)), .24, .01, .4, '#c08a52', n=6, smooth=False) for i in range(16)]; [m.box((0, s * .27, z), (8, .12, .22), Look.trim, bevel=.03) for s in (1, -1) for z in (.8, 2.0)]
    pillar_gate('#7a4a2c', '#a8683c', 5.0, 1.7, cap=lambda m, x, z: (m.rock((x, 0, z + .55), .75, '#6b3a1e', scale=(.8, .75, 1), seed=1, rough=.02, detail=2, top='#a8683a'), m.box((x, -.55, z + .55), (.08, .1, 1.1), '#3a2012', bevel=.02)), emblem=lambda m, z: m.box((0, 0, z + .75), (7.8, 1.3, .3), '#c2562e', bevel=.08, top='#ee8a4c'))
    m = new('turret'); [m.cone((x, y, 0), .18, .15, 4.4, Look.trim, n=6, smooth=False, rot=(0, 0, 0)) for x, y, _ in ring(4, 1.55, .785)]; m.box((0, 0, 3.0), (2.6, 2.6, .2), '#a8683c', bevel=.03); m.box((0, 0, 4.6), (3.0, 3.0, .25), '#a8683c', bevel=.03); [m.box((x * .9, y * .9, 5.1), (1.9 if abs(y) > 1 else .12, .12 if abs(y) > 1 else 1.9, .7), Look.trim, bevel=.02) for x, y in ((0, 1.6), (0, -1.6), (1.6, 0), (-1.6, 0))]; [m.cone((x, y, 4.6), .09, .09, 1.7, Look.trim, n=6) for x, y, _ in ring(4, 1.75, .785)]; cone(m, 1.8, 6.2, 1.8, TH, n=8, tiers=2, top=TH2, over=.4); [m.box((0, s * 1.1, 1.6), (2.6, .1, .14), Look.trim, rot=(0, s * 40, 0), bevel=.02) for s in (1, -1)]
    lantern('#5a3722', '#ff9a3c', '#ffe69a', '#5a3722'); stall('stall_red', '#c2562e', ('#6b3a1e', '#e8c48a', '#a8482c')); stall('stall_blue', '#e0a23c', ('#6b3a1e', '#8fbf4f', '#e2604f'))
    palm('tree_a', 3.4, '#3f8f3f', '#b8d850'); tree('tree_b', 4, 1.7, 1.25, '#4f9b46', '#1f5a3a', .85, 11); [objs[-1].rock((cos(i * 2.4) * 1.15, sin(i * 2.4) * 1.15, 2.1 + .8 * ((i * 5) % 7) / 7), .1, '#e2323c', seed=i, rough=0) for i in range(14)]; tree('tree_c', 6, 2.0, 1.2, '#ffb84a', '#d2602e', .8, 10); palm('tree_d', 2.0, '#4f9b3f', '#d8e86a', bark='#8fa04f', nuts='#ffd84a', n=7, L=1.7, bend=.1); palm('pine', 4.8, '#3f7f3f', '#8fbf4a', L=2.1, bend=.7)
    bush('#4f9b46', '#1f5a3a', '#e2323c'); ferns('berry', '#3f8f3f', '#c8d850'); rocks('#4a424c', '#7d707a', None); crystals('crystal', '#ff5a1e', '#ffe08a', .8)

def kotlin():   # a violet harbour
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#f2e6f4', '#54407a', '#8f8aa8', '#7a4ac2', '#ffc94a', '#8a6ad2'; R1, R2, R3 = '#7a4fd0', '#c25ab8', '#4f6fd8'
    m = new('house_a'); base(m, 3.6, 3.4); body(m, 3.6, 3.4, .4, 3.6, '#f4dcea', 'timber'); gable(m, 3.6, 3.4, 3.6, 2.3, R1, turn=True); door(m, -.75, -1.72, .32); window(m, .75, -1.7, 1.5, flowers=True); [window(m, x, -1.7, 2.9, .55, .7) for x in (-.8, .8)]; m.cone((0, -1.72, 4.5), .32, .32, .1, Look.glow, rot=(90, 0, 0), n=10); [window(m, s * 1.8, 0, 2.6, side='x', s=s) for s in (1, -1)]
    m = new('house_b'); base(m, 3.2, 3.4); body(m, 3.2, 3.4, .4, 5.0, '#dfe0fa', 'timber'); gable(m, 3.2, 3.4, 5.0, 2.4, R2, turn=True); door(m, .6, -1.72, .32, color='#c25ab8'); window(m, -.7, -1.7, 1.55); [window(m, x, -1.7, z, .55, .8, flowers=z > 4) for x in (-.72, .72) for z in (3.0, 4.35)]; [window(m, s * 1.6, 0, 3.2, side='x', s=s) for s in (1, -1)]; m.box((.9, .8, 6.9), (.5, .5, 1.6), '#a898c8', bevel=.04)
    m = new('house_c'); shop(m, 'timber', R3, ('#6ad0e8', '#ff9a8a', '#ffe08a'))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#b4aecc'); old = set(m.bm.verts); body(m, 6.4, 5, .5, 4.0, '#f2e6f4', 'timber'); gable(m, 6.4, 5, 4.0, 2.6, R1); door(m, 0, -2.52, .5, 1.5, 2.1); [window(m, s * 2.1, -2.5, 2.4, .9, 1.3) for s in (1, -1)]; bmesh.ops.translate(m.bm, vec=(-1.9, 0, 0), verts=[v for v in m.bm.verts if v not in old])
    for i in range(5): m.cone((3.6, 0, .5 + i * 1.7), 1.65 - i * .16, 1.5 - i * .16, 1.72, ('#ffffff', '#a85ad2')[i % 2], n=12, smooth=False)
    m.cone((3.6, 0, 9.0), 1.45, 1.45, .25, Look.trim, n=12, smooth=False); m.cone((3.6, 0, 9.2), .8, .8, 1.2, '#ffe08a', n=8, smooth=False, top='#fffbe0'); [m.cone((3.6 + x, y, 9.2), .05, .05, 1.2, Look.trim, n=5) for x, y, _ in ring(8, .85)]; cone(m, .9, 10.4, 1.4, R1, n=8, x=3.6, over=.25, tip='#ffc94a')
    m = new('fountain'); basin(m, '#4a5ad0', '#a0b8ff', '#a8a2c4'); m.cone((0, 0, .6), .8, .5, .6, Look.base, n=8, smooth=False); m.clay([Blob((0, 0, 1.2), .17, (0, 0, 3.5), .15, color='#ffc94a'), Blob((0, 0, 1.35), .17, (.75, 0, 1.6), .16, color='#ffc94a'), Blob((.75, 0, 1.6), .16, (1.15, 0, 2.3), .1, color='#ffc94a'), Blob((0, 0, 1.35), .17, (-.75, 0, 1.6), .16, color='#ffc94a'), Blob((-.75, 0, 1.6), .16, (-1.15, 0, 2.3), .1, color='#ffc94a'), Blob((-.6, 0, 3.05), .11, (.6, 0, 3.05), .11, color='#ffc94a')], h=.1, k=.05); [m.cone((s * 1.15, 0, 2.2), .24, .01, .4, '#ffc94a', n=4, smooth=False, scale=(1, .5, 1)) for s in (1, -1)]; [m.clay([Blob((x * .28, y * .28, 3.8), .09, a and (x * .28, y * .28, 3.8) or None, .09, color='#ffc94a')], h=.07) for x, y, a in ()]; m.cone((0, 0, 3.55), .3, .3, .14, '#ffe08a', rot=(90, 0, 0), n=10)
    m = new('wall'); m.box((0, 0, .7), (8, .9, 1.4), '#a49ec0', bevel=.08, top='#cfc8e2'); m.box((0, 0, 1.5), (8.05, 1.15, .22), '#e4dcf0', bevel=.05); [(m.cone((x, 0, 1.6), .16, .14, .9, Look.trim, n=6, smooth=False), m.ball((x, 0, 2.55), .19, '#ffc94a', n=6)) for x in (-3.8, -1.3, 1.3, 3.8)]; [m.clay([Blob((x, 0, 2.3), .06, (x + 1.25, 0, 2.0), .06, color='#f0dcb0'), Blob((x + 1.25, 0, 2.0), .06, (x + 2.5, 0, 2.3), .06, color='#f0dcb0')], h=.06, k=.02) for x in (-3.8, -1.3, 1.3)]
    pillar_gate('#a49ec0', '#d8d0ea', 5.0, cap=lambda m, x, z: cone(m, 1.05, z, 2.0, R1, n=8, x=x, tip='#ffc94a'), emblem=lambda m, z: [m.prism([(x - .3, z - .6), (x + .3, z - .6), (x, z - 1.4)], -.4, -.34, (R2, R1, '#ffc94a')[i % 3]) for i, x in enumerate((-2, -1.2, -.4, .4, 1.2, 2))])
    m = new('turret'); [m.cone((0, 0, i * 1.4), 1.7 - i * .12, 1.6 - i * .12, 1.42, ('#ffffff', '#8f6ae0')[i % 2], n=10, smooth=False) for i in range(4)]; m.cone((0, 0, 5.6), 1.6, 1.6, .2, Look.trim, n=10); m.cone((0, 0, 5.8), .85, .85, .9, '#ffe08a', n=8, smooth=False, top='#fffbe0'); cone(m, 1.0, 6.7, 1.4, R1, n=8, tip='#ffc94a')
    lantern('#54407a', '#ffd86a', '#fffbe0', '#54407a'); stall('stall_red', '#c25ab8', ('#ff9a8a', '#6ad0e8', '#ffe08a')); stall('stall_blue', '#4f6fd8', ('#8ad8e8', '#ffb0a0', '#c8a0ff'))
    tree('tree_a', 2, 1.9, 1.35, '#d8a8ff', '#7a4fc2', .8, 12, '#6b5070'); tree('tree_b', 7, 2.3, 1.55, '#a8b8ff', '#4f5fc0', .8, 13, '#6b5070'); tree('tree_c', 5, 1.8, 1.2, '#ffb8e0', '#c25a9a', .8, 11); m = new('tree_d'); m.cone((0, 0, 0), .16, .12, .8, '#6b5070', n=6); [m.cone((0, 0, .6 + i * .95), .62 - i * .11, .34 - i * .1, 1.15, mix('#3f6f7a', '#8fd0b8', i / 4), n=8, smooth=False) for i in range(4)]
    m = new('pine'); m.cone((0, 0, 0), .2, .14, 1, '#6b5070', n=6); [m.cone((0, 0, .7 + i * .8), 1.15 - i * .24, .03, 1.4, '#4f4a9a', n=9, smooth=False, top='#a8a0f0', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#c8a0f0', '#5f4a9a'); bush('#8fb8f0', '#4a5a9a', '#ffd86a', 'berry'); rocks('#6f6a8a', '#b0a8c8', '#8f9ad0')
    m = new('boat', ao=.35); m.clay([Blob((-1.2, 0, .3), .42, (1.2, 0, .3), .42, squash=(1.1, 1.3, 1), color='#8a4a5a'), Blob((1.2, 0, .4), .4, (2.0, 0, .75), .1, color='#8a4a5a'), Blob((-1.2, 0, .8), .42, (1.4, 0, .85), .42, squash=(1.1, 1.05, 1), cut=True)], h=.12, k=.08); m.cone((0, 0, .3), .08, .05, 3.4, '#6b4a3a', n=6); m.prism([(.12, .9), (1.6, 1.1), (.12, 3.5)], -.02, .02, '#fff0f8', top='#ffffff'); m.prism([(-.12, .9), (-1.2, 1.1), (-.12, 3.1)], -.02, .02, '#d8a8f0', top='#f0d8ff')

def perl():   # an oasis with a pearl
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#f0d8a8', '#8a5a34', '#c9a878', '#2f8a9a', '#ffc94a', '#2f9aa8'; TQ, SAND, PEARL = '#2fa8b0', '#e8c890', '#fff4f8'
    def cren(m, w, d, z, n=5):
        for s in (1, -1): [m.cone((-w / 2 + (i + .5) * w / n, s * (d / 2 - .12), z), .2, .05, .42, vary(Look.wall, .04), n=4, smooth=False, rot=(0, 0, 45)) for i in range(n)]; [m.cone((s * (w / 2 - .12), -d / 2 + (i + .5) * d / 4, z), .2, .05, .42, vary(Look.wall, .04), n=4, smooth=False, rot=(0, 0, 45)) for i in range(4)]
    m = new('house_a'); base(m, 4, 3.6, .3); body(m, 4, 3.6, .3, 2.8, kind='adobe', taper=.95); cren(m, 3.8, 3.4, 2.8); dome(m, 1.15, 2.85, TQ, .2, .2, .85, tip='#ffc94a'); door(m, -.9, -1.8, .22); window(m, .85, -1.76, 1.6, kind=''); [window(m, s * 1.94, 0, 1.6, side='x', s=s, kind='') for s in (1, -1)]
    m = new('house_b'); base(m, 3.8, 3.8, .3); body(m, 3.8, 3.8, .3, 2.7, kind='adobe', taper=.96); cren(m, 3.6, 3.6, 2.7); old = set(m.bm.verts); body(m, 2.4, 2.6, 2.7, 4.9, '#f8e4bc', 'adobe', .95); cren(m, 2.3, 2.5, 4.9, 3); window(m, 0, -1.28, 3.8, kind=''); bmesh.ops.translate(m.bm, vec=(.55, .45, 0), verts=[v for v in m.bm.verts if v not in old]); door(m, .5, -1.9, .22); window(m, -.9, -1.86, 1.6, kind=''); [m.box((-1.2, y, 3.2), (.08, .08, 1.0), Look.trim, bevel=.01) for y in (-1.5, .8)]; m.box((-1.25, -.3, 3.75), (1.2, 2.8, .07), '#e2604f', rot=(0, -8, 0), bevel=.02, top='#ff9a7a')
    m = new('house_c'); shop(m, 'adobe', '#2fa8b0', ('#e2604f', '#f2b441', '#fff4f8'), roof=lambda: (cren(m, 4.5, 3.5, 2.9, 6), dome(m, .9, 2.95, '#ffc94a', 1.2, .4, .9)))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#e8d0a0'); m.box((0, 0, 2.6), (8, 5.4, 4.4), SAND, bevel=.08, top='#fff0d0', taper=.97); cren(m, 7.8, 5.2, 4.75, 9); m.cone((0, 0, 4.7), 2.2, 2.1, .9, '#fff0d0', n=12, smooth=False); dome(m, 2.35, 6.0, TQ, sq=.95, tip='#ffc94a', n=14); [dome(m, .85, 5.2, '#ffc94a', s * 2.9, -1.5, .95, tip='#ffc94a') for s in (1, -1)]
    for s in (1, -1): m.cone((s * 4.7, -2.7, .4), .75, .58, 6.4, '#f8e4bc', n=8, smooth=False); m.cone((s * 4.7, -2.7, 6.7), .85, .85, .22, TQ, n=8, smooth=False); m.cone((s * 4.7, -2.7, 6.9), .5, .46, .8, '#fff0d0', n=8, smooth=False); dome(m, .62, 7.8, TQ, s * 4.7, -2.7, 1.1, tip='#ffc94a')
    m.box((0, -2.72, 2.3), (3.0, .3, 3.6), '#fff0d0', bevel=.06); door(m, 0, -2.9, .5, 1.5, 2.4); m.cone((0, -2.98, 2.95), .8, .8, .2, TQ, rot=(90, 0, 0), n=12); [window(m, s * 2.7, -2.66, 2.4, .8, 1.3, kind='') for s in (1, -1)]
    m = new('fountain'); basin(m, '#28a8c0', '#a0f0f0', '#e8d0a0'); m.cone((0, 0, .6), .9, .6, .5, Look.base, n=8, smooth=False)
    for i in range(9): a = math.radians(-64 + i * 16); m.clay([Blob((0, .45, 1.15), .16, (sin(a) * 1.35, .75, 1.2 + cos(a) * 1.65), .24, squash=(1, .55, 1), color=('#ffb8c8', '#ffe0e4')[i % 2])], h=.11, k=.03); m.clay([Blob((0, .3, 1.05), .12, (sin(a) * 1.2, -.75, 1.0), .2, squash=(1, 1, .6), color=('#ffb8c8', '#ffe0e4')[i % 2])], h=.11, k=.03)
    m.ball((0, -.15, 1.62), .55, PEARL, n=12, top='#ffffff'); m.ball((-.16, -.6, 1.85), .1, '#ffffff', n=6)
    m = new('wall'); m.box((0, 0, 1.5), (8, 1.2, 3.0), SAND, bevel=.08, top='#f8e4bc', taper=.995); m.box((0, 0, .2), (8.05, 1.5, .4), Look.base, bevel=.06); m.box((0, 0, 2.5), (8.05, 1.28, .2), TQ, bevel=.03); [m.cone((-3.5 + i, 0, 3.0), .42, .1, .65, '#f8e4bc', n=4, smooth=False, rot=(0, 0, 45)) for i in range(8)]
    pillar_gate(SAND, '#fff0d0', 5.4, cap=lambda m, x, z: dome(m, 1.05, z, TQ, x, 0, 1.0, tip='#ffc94a'), emblem=lambda m, z: (m.ball((0, -.6, z), .36, PEARL, n=10), m.box((0, 0, z + .55), (5.4, 1.2, .16), TQ, bevel=.03)))
    m = new('turret'); m.cone((0, 0, 0), 1.75, 1.35, 5.2, SAND, n=10, smooth=False, top='#f8e4bc'); m.cone((0, 0, 5.0), 1.6, 1.7, .5, '#fff0d0', n=10, smooth=False); m.cone((0, 0, 3.4), 1.56, 1.52, .22, TQ, n=10, smooth=False); dome(m, 1.35, 5.5, TQ, tip='#ffc94a')
    lantern('#8a5a34', '#ffd86a', '#fff8d0', '#2fa8b0'); stall('stall_red', '#e2604f', ('#f2b441', '#e2604f', '#c89adf')); stall('stall_blue', '#2fa8b0', ('#fff4f8', '#ffc94a', '#8fd0e8'))
    palm('tree_a', 3.6, '#4f9b4a', '#c0d860', bark='#b08050'); palm('tree_b', 2.6, '#5fa84a', '#d8e070', bark='#b08050', L=1.7, bend=.9); palm('tree_c', 4.4, '#3f8f5a', '#a8d060', bark='#b08050', L=2.1, bend=.3)
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .32, (0, 0, 2.3), .28, color='#5fa85a'), Blob((.2, 0, .9), .18, (.8, 0, 1.0), .18, color='#5fa85a'), Blob((.8, 0, 1.0), .18, (.8, 0, 1.7), .16, color='#5fa85a'), Blob((-.2, 0, 1.3), .16, (-.7, 0, 1.4), .15, color='#5fa85a'), Blob((-.7, 0, 1.4), .15, (-.7, 0, 1.9), .14, color='#5fa85a')], h=.11, k=.06, paint=crown('#a8dc7a', '#3f7f4a', 0, 2.4)); m.rock((0, 0, 2.6), .18, '#ff7fa8', seed=1); m.rock((.8, 0, 1.92), .13, '#ff7fa8', seed=2)
    m = new('pine'); m.clay([Blob((0, 0, 0), .36, (0, 0, 3.0), .3, color='#5fa85a'), Blob((.2, 0, 1.4), .2, (1.0, 0, 1.6), .2, color='#5fa85a'), Blob((1.0, 0, 1.6), .2, (1.0, 0, 2.5), .18, color='#5fa85a')], h=.13, k=.06, paint=crown('#9fd07a', '#3f7f4a', 0, 3)); m.rock((0, 0, 3.3), .2, '#ffd24a', seed=1)
    ferns('bush', '#8fa84a', '#e0d880', 8, .6); m = new('berry'); [m.rock((x, y, z), r, '#5fa85a', scale=(1, .35, 1.15), seed=i, top='#a8dc7a', rot=(0, t, i * 70)) for i, (x, y, z, r, t) in enumerate(((0, 0, .3, .32, 0), (.25, .1, .62, .24, 30), (-.22, .05, .66, .24, -28), (.05, -.05, .95, .2, 5)))]; m.rock((.3, .1, .86), .08, '#ff5a7a', seed=1); m.rock((.06, -.05, 1.18), .08, '#ff5a7a', seed=2); rocks('#b88a5c', '#e8c490', None)
    m = new('tent'); hip(m, 3.0, 3.0, .1, 2.6, '#e2604f', over=.2, tiers=1, top='#ffd0a0'); m.box((0, -1.58, .7), (.8, .08, 1.3), '#6b3a2a', rot=(-24, 0, 0), bevel=.02)

def css():   # a pastel town drawn with giant pencils
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#fff4f0', '#c88aa8', '#d8c8e0', '#ff8ab0', '#ffd45c', '#8ad8d0'; PK, MT, LM, LV, SK, PC = '#ff9ec0', '#8fe0c8', '#ffe27a', '#c0a8ff', '#8fd0ff', '#ffb890'; PAL = (PK, PC, LM, MT, SK, LV)
    def cap(m, r, z, c, dots, sq=.7):
        m.clay([Blob((0, 0, z), r, squash=(1, 1, sq), color=c), Blob((0, 0, z - r * .55), r, squash=(1.6, 1.6, .5), cut=True)], h=.17, k=.05, paint=lambda p, cc: dab(cc, '#ffffff', z + .12 - p[:, 2], .1))
        for i, (a, e) in enumerate(((-1.57, 30), (-.6, 48), (.5, 30), (1.6, 45), (2.7, 32), (3.9, 50), (0, 88))): d = Vector((cos(a) * cos(math.radians(e)), sin(a) * cos(math.radians(e)), sin(math.radians(e)) * sq)); m.rock(Vector((0, 0, z)) + d * r * .99, .26, dots, scale=(1, 1, .5), seed=i, rough=0, rot=(0, 0, 0))
    m = new('house_a'); m.cone((0, 0, 0), 2.0, 1.95, .35, Look.base, n=10, smooth=False); m.cone((0, 0, .35), 1.65, 1.45, 2.5, Look.wall, n=10, smooth=False, top='#ffffff'); cap(m, 2.35, 2.75, PK, '#fff8f0'); door(m, 0, -1.62, .28, color='#ff8ab0'); [window(m, s * 1.55, 0, 1.6, side='x', s=s) for s in (1, -1)]
    m = new('house_b'); m.cone((0, 0, 0), 1.9, 1.85, .35, Look.base, n=10, smooth=False)
    for i in range(5): m.cone((0, 0, .35 + i * .82), 1.6, 1.6, .84, (Look.wall, SK)[i % 2], n=10, smooth=False)
    for i in range(4): m.cone((0, 0, 4.4 + i * .62), 2.1 - i * .52, 1.6 - i * .52, .64, (LV, '#fff4ff')[i % 2], n=10, smooth=False)
    m.ball((0, 0, 7.0), .3, LM, n=8); door(m, 0, -1.6, .28, color=LV); window(m, 0, -1.6, 3.2)
    m = new('house_c'); shop(m, 'plain', PC, PAL, roof=lambda: gable(m, 4.6, 3.6, 2.9, 1.8, MT))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.12, top='#f0e4f8'); m.box((0, 0, 2.7), (6.6, 5, 4.4), Look.wall, bevel=.12, top='#ffffff'); [m.cone((0, 0, 5.0 + i * .42), 2.6 - i * .4, 2.25 - i * .4, .44, PAL[i], n=12, smooth=False) for i in range(6)]; m.ball((0, 0, 7.75), .34, LM, n=8); door(m, 0, -2.55, .5, 1.6, 2.2, '#8a7ae0'); [window(m, s * 2.0, -2.5, 2.6, .9, 1.2) for s in (1, -1)]
    for i, (x, y) in enumerate(((-4.3, -2.3), (4.3, -2.3), (-4.3, 2.3), (4.3, 2.3))): m.cone((x, y, .4), 1.05, .95, 4.6 + (i > 1) * 1.2, ('#fff0f8', '#f0f8ff')[i % 2], n=8, smooth=False); cone(m, 1.0, 5.0 + (i > 1) * 1.2, 2.2, PAL[(i * 2) % 6], n=8, x=x, y=y, tip=LM)
    [m.clay([Blob((cos(a) * r, -2.75, 4.0 + sin(a) * r), .1, (cos(a + .4) * r, -2.75, 4.0 + sin(a + .4) * r), .1, color=PAL[j]) for a in np.arange(.0, 2.8, .4)], h=.1, k=.02) for j, r in enumerate((1.5, 1.28, 1.06))]
    def pencil(m, x, y, z, r, h, c, rot=(0, 0, 0)):
        M = Euler([math.radians(a) for a in rot]).to_matrix(); at = lambda k: tuple(Vector((x, y, z)) + M @ Vector((0, 0, k)))
        m.cone(at(0), r, r, h * .8, c, rot=rot, n=6, smooth=False, top=mix(c, '#ffffff', .25)); m.cone(at(h * .8), r, r * .28, h * .15, '#ffe4c0', rot=rot, n=6, smooth=False); m.cone(at(h * .95), r * .28, .01, h * .055, c, rot=rot, n=6, smooth=False)
    m = new('fountain'); basin(m, '#6ad0f0', '#d0f8ff', '#f0dcf0'); m.cone((0, 0, .6), .5, .35, .7, '#ffffff', n=8, smooth=False); m.clay([Blob((0, 0, 1.5), 1.35, squash=(1.1, .9, .16), color='#ffe4c0'), Blob((.75, -.45, 1.5), .24, squash=(1, 1, 3), cut=True)], h=.12, k=.03); [m.rock((x, y, 1.72), .24, PAL[i], scale=(1, 1, .6), seed=i, rough=.05) for i, (x, y) in enumerate(((-.9, -.3), (-.65, .45), (0, .7), (.7, .5), (0, -.7), (-.1, 0)))]; pencil(m, .3, .1, 1.5, .15, 2.4, '#ff7a9a', (14, 18, 0)); pencil(m, -.3, .2, 1.5, .13, 2.0, SK, (10, -20, 0))
    m = new('wall'); [pencil(m, -3.75 + i * .52, 0, 0, .27, 2.5 + .35 * ((i * 5) % 3), PAL[i % 6]) for i in range(16)]; [m.box((0, s * .3, z), (8, .12, .2), '#ffffff', bevel=.03) for s in (1, -1) for z in (.6, 1.6)]
    m = new('gate'); [pencil(m, s * 3.6, 0, 0, 1.05, 7.4, c) for s, c in ((1, PK), (-1, SK))]; [m.cone((s * 3.6, 0, 0), 1.25, 1.2, .5, Look.base, n=6, smooth=False) for s in (1, -1)]; [m.clay([Blob((cos(a) * r, 0, 4.3 + sin(a) * r * .62), .2, (cos(a + .32) * r, 0, 4.3 + sin(a + .32) * r * .62), .2, color=PAL[j]) for a in np.arange(0, 2.9, .32)], h=.17, k=.03) for j, r in enumerate((3.1, 2.72, 2.34))]
    m = new('turret'); pencil(m, 0, 0, 0, 1.6, 8, LV); m.cone((0, 0, 0), 1.8, 1.7, .5, Look.base, n=6, smooth=False); m.cone((0, 0, 4.8), 1.68, 1.68, .3, '#ffffff', n=6, smooth=False)
    lantern('#c88aa8', '#fff0a0', '#ffffff', '#ff9ec0'); stall('stall_red', PK, (PK, LM, SK)); stall('stall_blue', MT, (LV, PC, MT))
    for nm, sd, c, c2 in (('tree_a', 1, '#ffc0d8', '#e07aa8'), ('tree_b', 2, '#b0f0d8', '#5ac0a8'), ('tree_c', 3, '#fff0a0', '#f0b860'), ('tree_d', 4, '#d8c8ff', '#9a80e0')): tree(nm, sd, 1.9 + sd * .1, 1.3 + .1 * (sd % 2), c, c2, .9, 9, '#c89a80')
    m = new('pine'); m.cone((0, 0, 0), .2, .15, 1, '#c89a80', n=6); [m.cone((0, 0, .7 + i * .8), 1.2 - i * .24, .03, 1.4, (MT, SK, LV, PK)[i], n=9, smooth=False, top='#ffffff', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#ffc8e0', '#d88ab8'); bush('#b8f0e0', '#6ac8b8', '#ff8ab0', 'berry'); rocks('#b8a8d0', '#f0e4f8', '#a8ecd0'); crystals('crystal', PK, '#fff4ff', .9)
    m = new('pencils'); pencil(m, 0, 0, -.3, .3, 3.0, PK, (6, 10, 0)); pencil(m, .7, .3, -.3, .26, 2.3, LM, (-10, 24, 0)); pencil(m, -.6, .2, -.3, .28, 2.6, SK, (8, -22, 0))

def php():   # a marsh town of elephants
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#d8d4c0', '#5f4a3a', '#7a7a70', '#4f5fa8', '#ffc94a', '#5f7fd0'; R, R2, EL = '#4f66b8', '#8fa8e8', '#8f9fd0'
    def stilts(m, w, d, z=1.0): [m.cone((x * (w / 2 - .15), y * (d / 2 - .15), -.4), .15, .13, z + .5, Look.trim, n=6, smooth=False) for x in (-1, 1) for y in (-1, 1)]; m.box((0, -.3, z), (w + .7, d + 1.3, .18), '#a8805a', bevel=.03, top='#c8a078'); [m.box((x, -d / 2 - .9, z + .35), (.09, .09, .6), Look.trim, bevel=.01) for x in np.linspace(-w / 2, w / 2, 5) if abs(x) > .7]; m.box((0, -d / 2 - 1.15, z / 2), (1.3, .5, .12), '#a8805a', rot=(0, 0, 0), bevel=.02); m.box((0, -d / 2 - 1.5, z / 4), (1.3, .5, .12), '#a8805a', bevel=.02)
    m = new('house_a'); stilts(m, 3.8, 2.6); body(m, 3.6, 2.6, 1.1, 3.2, kind='timber'); gable(m, 3.6, 2.6, 3.2, 1.9, R, over=.5); door(m, -.7, -1.32, 1.1, .85, 1.45); window(m, .85, -1.3, 2.2); [window(m, s * 1.8, 0, 2.2, side='x', s=s) for s in (1, -1)]
    m = new('house_b'); stilts(m, 3.4, 2.7); m.cone((0, 0, 1.1), 1.6, 1.5, 2.4, Look.wall, n=8, smooth=False, top='#f0ecd8'); cone(m, 1.6, 3.5, 2.6, R, n=8, tiers=2, top=R2, over=.6, tip='#ffc94a'); door(m, 0, -1.5, 1.1, .85, 1.45); [window(m, s * 1.45, 0, 2.4, side='x', s=s) for s in (1, -1)]
    m = new('house_c'); shop(m, 'timber', R, ('#8fd04f', '#ffc94a', '#e88fb4'), roof=lambda: gable(m, 4.6, 3.6, 2.9, 1.9, R, over=.5))
    def elephant(m, k, z0, base_y=0, saddle=True):
        V = lambda x, y, z: (x * k, y * k + base_y, z * k + z0); C, P = EL, crown('#c8d2f4', '#5f6ea8', z0, z0 + 2.2 * k)
        m.clay([Blob(V(0, .5, 1.2), .72 * k, V(0, -.3, 1.3), .68 * k, color=C), Blob(V(0, -1.0, 1.65), .52 * k, V(0, -1.2, 1.5), .42 * k, color=C)] + [Blob(V(s * .42, y, .9), .27 * k, V(s * .44, y, .1), .25 * k, color=C) for s in (1, -1) for y in (-.45, .75)] + [Blob(V(0, -1.5, 1.35), .23 * k, V(0, -1.85, .85), .17 * k, color=C), Blob(V(0, -1.85, .85), .17 * k, V(0, -2.2, .9), .13 * k, color=C), Blob(V(0, -2.2, .9), .13 * k, V(0, -2.35, 1.35), .1 * k, color=C)], h=.13 * k ** .7, k=.14 * k, paint=P)
        for s in (1, -1): m.clay([Blob(V(s * .72, -.92, 1.65), .46 * k, squash=(1, .22, 1.1), color=C)], h=.11 * k ** .7, k=.03, paint=lambda p, c, s=s: dab(P(p, c), '#f0b0c0', .3 * k - np.hypot(p[:, 0] - s * .74 * k, p[:, 2] - z0 - 1.62 * k), .06)); m.clay([Blob(V(s * .27, -1.45, 1.25), .1 * k, V(s * .34, -1.95, 1.15), .07 * k, color='#fff4d8'), Blob(V(s * .34, -1.95, 1.15), .07 * k, V(s * .3, -2.2, 1.4), .02 * k, color='#fff4d8')], h=.08 * k ** .7, k=.03); m.ball(V(s * .36, -1.5, 1.78), .075 * k, '#231a30', n=8); m.ball(V(s * .37, -1.555, 1.81), .024 * k, '#ffffff', n=6)
        if saddle: m.box(V(0, .1, 1.98), (1.2 * k, 1.3 * k, .12 * k), '#c2483a', bevel=.03 * k, top='#ff8a5c'); [m.box(V(s * .66, .1, 1.6), (.1 * k, 1.3 * k, .7 * k), '#c2483a', rot=(0, s * 14, 0), bevel=.03, top='#ff8a5c') for s in (1, -1)]
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#a8a898'); elephant(m, 2.55, .4, 1.2); z = 5.6; [m.box((x * 1.2, y * 1.2 + 1.4, z + .7), (.16, .16, 1.5), Look.trim, bevel=.02) for x in (-1, 1) for y in (-1, 1)]; hip(m, 2.9, 2.9, z + 1.4, 1.9, R, tiers=2, top=R2, over=.3); m.ball((0, 1.4, z + 3.4), .2, '#ffc94a', n=8); door(m, 0, -.42, .5, 1.4, 1.9)
    m = new('fountain'); basin(m, '#3f9ab0', '#a0ecec', '#a8a898'); m.cone((0, 0, .6), 1.15, .95, .5, Look.base, n=10, smooth=False); elephant(m, .95, 1.05, .35); [m.clay([Blob((0, -1.9, 2.4), .06, (t, -1.95, 3.0), .08, color='#c8f6ff'), Blob((t, -1.95, 3.0), .08, (t * 2.6, -2.0, 1.2), .07, color='#a0ecf8')], h=.07, k=.02) for t in (-.25, .25)]
    m = new('wall'); [m.cone((-3.8 + i * .76, 0, -.2), .15, .13, 1.7 + .2 * (i % 2), vary('#8a6a4a', .1), n=6, smooth=False) for i in range(11)]; [m.box((0, s * .16, z), (8, .09, .18), '#a8805a', bevel=.02) for s in (1, -1) for z in (.6, 1.2)]; [m.cone((rng.uniform(-3.8, 3.8), rng.choice((-.45, .45)), 0), .035, .02, rng.uniform(1.0, 1.9), '#7fa04a', n=4, top='#c8d070') for _ in range(18)]
    m = new('gate')
    for s in (1, -1): m.box((s * 3.6, 0, .6), (2.0, 2.0, 1.2), Look.base, bevel=.1, top='#a8a898'); P = [(s * 3.7, 0, 1.0), (s * 4.0, 0, 2.6), (s * 3.6, 0, 4.4), (s * 2.4, 0, 5.8), (s * .7, 0, 6.5)]; m.clay([Blob(P[i], .62 - i * .13, P[i + 1], .5 - i * .13, color='#fff4d8') for i in range(4)], h=.17, k=.1, paint=crown('#ffffff', '#d8c49a', .5, 6.5)); [m.cone((s * 3.75, 0, z), .74 - z * .03, .74 - z * .03, .24, '#ffc94a', n=10, smooth=False) for z in (1.3, 1.8)]
    m = new('turret'); [m.cone((x, y, -.3), .17, .14, 4.7, Look.trim, n=6, smooth=False) for x, y, _ in ring(4, 1.5, .785)]; m.box((0, 0, 4.4), (3.0, 3.0, .22), '#a8805a', bevel=.03, top='#c8a078'); m.box((0, 0, 5.3), (2.1, 2.1, 1.6), Look.wall, bevel=.05); hip(m, 2.1, 2.1, 6.1, 2.0, R, tiers=2, top=R2, over=.5); window(m, 0, -1.05, 5.3, .6, .7, kind='')
    lantern('#5f4a3a', '#a8f0c0', '#f0ffe0', '#4f66b8'); stall('stall_red', '#c2483a', ('#ffc94a', '#8fd04f', '#e88fb4')); stall('stall_blue', R, ('#8fd04f', '#ffb070', '#a8c8ff'))
    for nm, sd, h, c, c2 in (('tree_a', 1, 2.6, '#8fbf6a', '#3f7a5a'), ('tree_c', 5, 2.1, '#a8d0a0', '#4f8a7a')):
        m = tree(nm, sd, h, 1.45, c, c2, .62, 11, '#6b5a4a'); [frond(m, (cos(a) * 1.15, sin(a) * 1.15, h + .75), a, .45, .1, 2.0 + .5 * (i % 2), c, c2, .17) for i, a in enumerate(np.arange(0, tau, .48))]
    m = tree('tree_b', 7, 2.8, 1.7, '#6fae5a', '#2f6a5a', .55, 12, '#6b5a4a'); [m.clay([Blob((0, 0, 1.3), .13, (cos(a) * .95, sin(a) * .95, 0), .08, color='#6b5a4a')], h=.09, k=.03) for a in np.arange(0, tau, 1.05)]; tree('tree_d', 9, 2.0, 1.2, '#b8c8f0', '#5f74b0', .75, 11, '#6b5a4a')
    m = new('pine'); m.cone((0, 0, 0), .32, .16, 2.4, '#6b5a4a', n=7, smooth=False); [m.cone((0, 0, 1.4 + i * .85), 1.1 - i * .22, .1, 1.1, '#3f7a6a', n=8, smooth=False, top='#8fc0a0', rot=(0, 0, i * 22)) for i in range(4)]
    m = new('bush'); [m.cone((cos(i * 2.4) * .06 * i ** .8, sin(i * 2.4) * .06 * i ** .8, 0), .03, .015, .8 + .5 * ((i * 3) % 5) / 5, '#6f9a4a', n=4, top='#c8d878') for i in range(16)]; [(m.cone((x, y, z), .055, .055, .28, '#7a4a2c', n=6)) for x, y, z in ((.1, .1, 1.05), (-.15, 0, .95), (.05, -.2, 1.0))]; bush('#8fbf8a', '#3f7a6a', '#c8a0ff', 'berry'); rocks('#6f7470', '#a8aca0', '#7fae6a')
    m = new('lily', ao=.1); [(m.cone((x, y, 0), r, r, .05, '#5fae5a', n=9, smooth=False, top='#9fdc7a'), fl and (m.cone((x, y, .05), .05, .22, .16, '#ff9ec8', n=6, smooth=False, top='#ffe0f0'), m.rock((x, y, .18), .08, '#ffe27a', seed=1))) for x, y, r, fl in ((0, 0, .55, 1), (.95, .3, .42, 0), (-.5, .85, .36, 0), (.35, -.85, .4, 1))]

def swift():   # windmills on a high plain
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#fff2dc', '#8a5634', '#a89a90', '#d2562e', '#ffc94a', '#e8923c'; R, R2 = '#ee7a34', '#d8484a'
    def sails(m, x, y, z, L):
        m.cone((x, y - .1, z), .22, .16, .5, Look.trim, rot=(90, 0, 0), n=8); m.ball((x, y - .65, z), .2, '#ffc94a', n=8)
        for i in range(4): a = i * 90 + 25; d = Vector((sin(math.radians(a)), 0, cos(math.radians(a)))); o = Vector((x, y - .5, z)); m.box(o + d * L / 2, (.12, .1, L), Look.trim, rot=(0, a, 0), bevel=.01); side = Vector((d.z, 0, -d.x)); m.box(o + d * L * .58 + side * .33, (.6, .04, L * .72), '#fff4e0', rot=(0, a, 0), bevel=.01, top='#ffd8a8'); [m.box(o + d * L * q + side * .33, (.62, .07, .06), Look.trim, rot=(0, a, 0), bevel=0) for q in (.3, .58, .86)]
    m = new('house_a'); base(m, 4, 3.4); body(m, 4, 3.4, .4, 2.6, kind='timber'); gable(m, 4, 3.4, 2.6, 2.4, R, over=.45); door(m, -.9, -1.72, .32); window(m, .85, -1.7, 1.6, flowers=True); [window(m, s * 2.0, 0, 1.6, side='x', s=s) for s in (1, -1)]; m.box((1.2, .7, 4.7), (.5, .5, 1.5), '#c8907a', bevel=.04)
    m = new('house_b'); m.cone((0, 0, 0), 1.95, 1.9, .4, Look.base, n=8, smooth=False); m.cone((0, 0, .4), 1.7, 1.15, 4.6, Look.wall, n=8, smooth=False, top='#ffffff'); cone(m, 1.2, 5.0, 1.8, R, n=8, over=.35); door(m, 0, -1.6, .32); window(m, 0, -1.42, 2.9, .6, .7); sails(m, 0, -1.25, 5.0, 2.6)
    m = new('house_c'); shop(m, 'timber', R2, ('#ffc94a', '#ee7a34', '#a8d060'), roof=lambda: gable(m, 4.6, 3.6, 2.9, 2.3, R2, over=.45))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#cfc2b4'); old = set(m.bm.verts); body(m, 9, 5, .5, 3.4, kind='timber'); gable(m, 9, 5, 3.4, 2.6, R); [window(m, s * 3.2, -2.52, 2.0, .9, 1.2, flowers=True) for s in (1, -1)]; m.cone((0, 0, .5), 2.6, 1.9, 8.0, Look.wall, n=10, smooth=False, top='#ffffff'); m.cone((0, 0, 6.0), 2.7, 2.7, .25, Look.trim, n=10, smooth=False); cone(m, 1.95, 8.4, 2.6, R, n=10, over=.4, tip='#ffc94a'); door(m, 0, -2.6, .5, 1.4, 2.1); window(m, 0, -2.25, 4.4, .9, 1.0); sails(m, 0, -2.1, 8.0, 4.4)
    m = new('fountain'); basin(m, '#4ab0e0', '#c0f0ff', '#d8ccc0'); m.cone((0, 0, .6), .55, .34, 2.0, '#fff2dc', n=8, smooth=False); m.cone((0, 0, 2.5), .55, .55, .16, '#ffc94a', n=8, smooth=False); m.clay([Blob((0, .35, 3.05), .22, (0, -.3, 3.25), .26, color='#ee7a34'), Blob((0, -.3, 3.3), .22, (0, -.62, 3.55), .16, color='#ee7a34'), Blob((0, .4, 3.0), .16, (0, 1.05, 3.05), .05, color='#d8484a')], h=.09, k=.08); m.cone((0, -.74, 3.56), .07, .005, .28, '#ffc94a', rot=(95, 0, 0), n=5)
    for s in (1, -1): [m.box((s * (.55 + i * .33), .12 + i * .1, 3.5 + i * .3), (.5, .72 - i * .13, .07), mix('#ee7a34', '#ffd08a', i / 3), rot=(8, -s * 42, s * 12), bevel=.02) for i in range(4)]; m.ball((s * .13, -.66, 3.64), .04, '#2a1a20', n=6)
    m = new('wall'); [m.box((-3.5 + i * 1.0, 0, .55 + .06 * (i % 2)), (.98, .8, 1.1 + .12 * (i % 2)), vary('#c0b0a4', .07), bevel=.08, top='#e4d8c8') for i in range(8)]; [(m.cone((x, 0, 1), .07, .05, 2.6, Look.trim, n=6), m.prism([(x + .05, 2.5), (x + 1.2, 2.9), (x + .05, 3.4)], -.02, .02, c, top=mix(c, '#ffffff', .3))) for x, c in ((-2.6, R), (1.2, '#ffc94a'))]
    pillar_gate('#c0b0a4', '#e4d8c8', 5.0, cap=lambda m, x, z: cone(m, 1.05, z, 2.1, R, n=8, x=x, tip='#ffc94a'), emblem=lambda m, z: [m.box((s * .75, -.6, z + .1), (1.3, .1, .3), '#ffc94a', rot=(0, -s * 22, 0), bevel=.04) for s in (1, -1)])
    m = new('turret'); m.cone((0, 0, 0), 1.7, 1.35, 4.8, '#c0b0a4', n=8, smooth=False, top='#f0e4d4'); m.cone((0, 0, 4.7), 1.6, 1.6, .3, Look.trim, n=8, smooth=False); cone(m, 1.4, 5.0, 2.4, R, n=8, over=.35, tip='#ffc94a'); m.box((.0, 0, 8.1), (1.3, .05, .3), '#ffc94a', bevel=.02)
    lantern('#8a5634', '#ffd06a', '#fff8d8', '#d8484a'); stall('stall_red', R2, ('#ee7a34', '#ffc94a', '#a8d060')); stall('stall_blue', '#4ab0e0', ('#ffc94a', '#e2604f', '#fff2dc'))
    tree('tree_a', 1, 1.9, 1.35, '#ffb84a', '#d8602e', .8, 12); tree('tree_b', 7, 2.3, 1.6, '#ffd86a', '#e08a34', .72, 13); tree('tree_c', 4, 1.8, 1.2, '#ff8a5a', '#b83a3a', .8, 11); tree('tree_d', 9, 2.0, 1.3, '#d8e07a', '#8a9a3f', .8, 12)
    m = new('pine'); m.cone((0, 0, 0), .2, .14, 1, '#7a4e30', n=6); [m.cone((0, 0, .7 + i * .85), 1.2 - i * .25, .03, 1.5, '#8a7a34', n=9, smooth=False, top='#e0c86a', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#e8b04a', '#a8602e'); bush('#d8d070', '#8a8a3a', '#e2323c', 'berry'); rocks('#94877e', '#d0c0ae', '#c0c060')
    m = new('hay'); m.cone((0, 0, 0), .95, .9, 1.1, '#d8a83c', n=10, smooth=False, top='#f0cc6a'); m.cone((0, 0, 1.1), .95, .1, .7, '#e8bc4c', n=10, smooth=False, top='#ffe8a0')

def ruby():   # a mining town in a red canyon
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#c87a64', '#4a2a34', '#6f4a50', '#7a1f3a', '#ffc070', '#8a2f4a'; RB, RB2, RB3 = '#c8143c', '#ff6a80', '#ffd0d8'
    def gemroof(m, w, d, z, h, x=0, y=0):
        k = .55; q = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; lo = [m.bm.verts.new((x + a, y + b, z)) for a, b in q]; md = [m.bm.verts.new((x + a * .82, y + b * .82, z + h * .5)) for a, b in q]; hi = m.bm.verts.new((x, y, z + h))
        for v in lo: v[m.col] = (*rgb(RB), 1)
        for v in md: v[m.col] = (*rgb(mix(RB, RB2, .6)), 1)
        hi[m.col] = (*rgb(RB3), 1)
        for i in range(4): j = (i + 1) % 4; m.bm.faces.new((lo[i], lo[j], md[j], md[i])); m.bm.faces.new((md[i], md[j], hi))
        m.bm.faces.new(lo[::-1]); m.box((x, y, z), (w + .3, d + .3, .2), Look.trim, bevel=.04)
    m = new('house_a'); base(m, 4, 3.4); body(m, 4, 3.4, .4, 2.7, kind='stone'); gemroof(m, 4.4, 3.8, 2.8, 2.0); door(m, -.9, -1.72, .32); window(m, .85, -1.7, 1.6); [window(m, s * 2.0, 0, 1.6, side='x', s=s) for s in (1, -1)]; m.box((1.3, .8, 3.9), (.5, .5, 1.8), '#6f4a50', bevel=.04)
    m = new('house_b'); base(m, 3.6, 3.6); body(m, 3.6, 3.6, .4, 4.4, '#b8685a', kind='stone', taper=.95); gemroof(m, 3.8, 3.8, 4.5, 2.8); door(m, .6, -1.78, .32); window(m, -.75, -1.76, 1.55); [window(m, x, -1.7, 3.4, .55, .8) for x in (-.75, .75)]; [window(m, s * 1.72, 0, 3.0, side='x', s=s) for s in (1, -1)]
    m = new('house_c'); shop(m, 'stone', '#e08a3c', ('#ff6a80', '#ffc070', '#8fd0ff'), roof=lambda: gemroof(m, 5.0, 4.0, 3.0, 1.9))
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), Look.base, bevel=.1, top='#94686c'); body(m, 8, 5.2, .5, 4.4, '#c87a64', 'stone'); gemroof(m, 8.4, 5.6, 4.5, 2.6); m.box((0, -.6, 5.0), (2.6, 2.6, 6), '#d88a70', bevel=.08); gemroof(m, 3.0, 3.0, 8.0, 3.4, 0, -.6); door(m, 0, -2.62, .5, 1.6, 2.3); m.cone((0, -1.95, 6.6), .75, .75, .1, RB2, rot=(90, 0, 0), n=8, smooth=False, top=RB3); [window(m, s * 2.5, -2.62, 2.5, .8, 1.5, kind='') for s in (1, -1)]
    for x, y in ((-4.5, -2.6), (4.5, -2.6)): m.box((x, y, 2.8), (1.5, 1.5, 4.8), '#a85a50', bevel=.07); gemroof(m, 1.7, 1.7, 5.2, 2.6, x, y)
    m = new('fountain'); m.cone((0, 0, 0), 2.5, 2.4, .3, Look.base, n=8, smooth=False); m.cone((0, 0, .3), 2.0, 1.8, .45, '#94686c', n=8, smooth=False, top='#c89a94')
    for x, y, r, h, rx, ry in ((0, 0, .62, 3.4, 0, 4), (.85, .1, .4, 2.0, 22, 0), (-.8, .2, .42, 2.3, -20, 4), (.1, -.85, .34, 1.5, 4, 26), (-.2, .8, .36, 1.8, -4, -20)):
        m.cone((x, y, .5), r * .8, r, h * .7, RB, rot=(ry, rx, 0), n=6, smooth=False, top=mix(RB, RB2, .7)); t = Vector((x, y, .5)) + Euler((math.radians(ry), math.radians(rx), 0)).to_matrix() @ Vector((0, 0, h * .7)); m.cone(tuple(t), r, .01, h * .3, RB2, rot=(ry, rx, 0), n=6, smooth=False, top=RB3)
    m = new('wall'); m.box((0, 0, 1.6), (8, 1.1, 3.2), '#a05a50', bevel=.06, top='#c87a64'); m.box((0, 0, .25), (8.05, 1.4, .5), Look.base, bevel=.06); [m.box((rng.uniform(-3.6, 3.6), s * .57, rng.uniform(.7, 2.9)), (.7, .08, .3), vary('#7a444a', .15), bevel=.03) for s in (1, -1) for _ in range(12)]; [m.box((-3 + i * 2, 0, 3.4), (1.1, 1.2, .5), '#c87a64', bevel=.06) for i in range(4)]; [m.cone((x, 0, 3.2), .2, .01, .9, RB, n=6, smooth=False, top=RB3) for x in (-2, 0, 2)]
    pillar_gate('#a05a50', '#d88a70', 5.6, cap=lambda m, x, z: gemroof(m, 2.2, 2.2, z, 2.6, x), emblem=lambda m, z: (m.cone((0, -.45, z - .3), .42, .42, .5, RB, rot=(90, 0, 0), n=6, smooth=False, top=RB2)))
    m = new('turret'); m.cone((0, 0, 0), 1.75, 1.5, 5.4, '#a05a50', n=8, smooth=False, top='#d88a70'); m.cone((0, 0, 5.3), 1.7, 1.8, .4, Look.trim, n=8, smooth=False); m.cone((0, 0, 5.7), 1.3, 1.5, 1.0, RB, n=6, smooth=False, top=RB2); m.cone((0, 0, 6.7), 1.5, .02, 2.2, RB2, n=6, smooth=False, top=RB3)
    lantern('#4a2a34', '#ff7a6a', '#ffe0c0', '#4a2a34'); stall('stall_red', RB, ('#ff6a80', '#ffc070', '#c8a0ff')); stall('stall_blue', '#e08a3c', ('#8fd0ff', '#ff6a80', '#fff0c0'))
    for nm, sd, h, c, c2 in (('tree_a', 1, 1.6, '#ff8a9a', '#b8204a'), ('tree_b', 2, 2.1, '#ffb070', '#c84a3a'), ('tree_c', 3, 1.5, '#ffb8d0', '#c83a7a')):
        m = new(nm); trunk(m, h, .16, .1, '#5a3438'); q = np.random.default_rng(sd)
        for i in range(11): a, e = i * 2.4, q.uniform(-.1, 1.4); d = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e))); L = q.uniform(.9, 1.5); m.cone(Vector((.1, 0, h)) + d * .1, .12, .3, L * .6, c2, rot=(0, 90 - math.degrees(e), math.degrees(a)), n=5, smooth=False, top=c); m.cone(Vector((.1, 0, h)) + d * (.1 + L * .6), .3, .01, L * .4, c, rot=(0, 90 - math.degrees(e), math.degrees(a)), n=5, smooth=False, top='#fff0f0')
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .2, (.1, 0, 1.2), .14, color='#5a3438'), Blob((.1, 0, 1.2), .13, (.8, .2, 2.2), .04, color='#5a3438'), Blob((.1, 0, 1.2), .13, (-.6, -.1, 2.5), .04, color='#5a3438'), Blob((.4, .1, 1.7), .07, (.3, .7, 2.4), .03, color='#5a3438'), Blob((-.25, 0, 1.8), .07, (-.9, .3, 2.1), .03, color='#5a3438')], h=.09, k=.04)
    m = new('pine'); [m.cone((cos(i * 2.1) * .3 * (i > 0), sin(i * 2.1) * .3 * (i > 0), 0), .55 - i * .1, .4 - i * .08, 2.6 - i * .5, '#8a3a4a', n=6, smooth=False, top='#d8788a', rot=(0, i * 7, 0)) for i in range(4)]; m.cone((0, 0, 2.6), .4, .02, 1.0, '#d8788a', n=6, smooth=False, top='#ffd0d8')
    m = new('bush'); [m.cone((cos(i * 2.4) * .22, sin(i * 2.4) * .22, 0), .09, .01, .55 + .1 * (i % 3), '#b0506a', n=4, smooth=False, rot=(sin(i * 2.4) * -26, cos(i * 2.4) * 26, 0), top='#ffb0a0') for i in range(9)]; ferns('berry', '#a85a4a', '#ffb880', 7, .6, '#ff4a6a'); rocks('#8a4640', '#d08468', None); crystals('crystal', RB, RB3, 1.0)
    m = new('cart', ao=.4); m.box((0, 0, .75), (1.3, .9, .7), '#6b4a3a', bevel=.05, taper=1.12, top='#8a6448'); [m.cone((x, s * .5, .25), .25, .25, .1, '#4a4450', rot=(90, 0, 0), n=10) for x in (-.4, .4) for s in (1, -.8)]; [m.rock((rng.uniform(-.45, .45), rng.uniform(-.3, .3), 1.15), .2, RB, seed=i, top=RB3) for i in range(7)]

def vb():   # a town of ice and cabins
    Look.wall, Look.trim, Look.base, Look.door, Look.metal, Look.shut = '#a8744c', '#5f3f2e', '#8fa0b4', '#c2483a', '#ffd070', '#3f6f9a'; SN, ICE, ICE2, ICE3 = '#ffffff', '#6ab8e8', '#b8e8ff', '#f0fcff'; R = '#5a7fa8'
    snow = lambda m, pts: [m.rock(p, r, '#e4f0fa', scale=(1.3, 1.1, .4), seed=i, top=SN, rough=.08) for i, (p, r) in enumerate(pts)]
    m = new('house_a'); base(m, 4, 3.4); body(m, 4, 3.4, .4, 2.6, kind='log'); gable(m, 4.2, 3.6, 2.6, 2.1, '#dcecf8', over=.45, top=SN, wall='#a8744c'); door(m, -.9, -1.86, .32); window(m, .85, -1.84, 1.6); [window(m, s * 2.12, 0, 1.6, side='x', s=s) for s in (1, -1)]; m.box((1.2, .7, 4.4), (.55, .55, 1.5), '#8f8a94', bevel=.05); smoke(m, 1.2, .7, 5.4, .8); snow(m, [((1.9, -1.9, .1), .5), ((-2.1, 1.5, .1), .55)])
    m = new('house_b'); dome(m, 2.0, .1, '#cfe8f8', sq=1.0, top=SN); [m.cone((0, 0, z), math.sqrt(4 - z * z) + .03, math.sqrt(max(.1, 4 - (z + .06) ** 2)) + .03, .06, '#a8d0ec', n=12, smooth=False) for z in (.6, 1.15)]; m.cone((0, -1.4, .75), .85, .85, 1.3, '#dcf0fc', rot=(90, 0, 0), n=10, smooth=False, top=SN); m.cone((0, -2.66, .75), .6, .6, .08, '#5f3f2e', rot=(90, 0, 0), n=10); window(m, 1.62, 0, 1.0, .6, .6, side='x', s=1, kind=''); m.cone((.7, .7, 1.7), .16, .16, .9, '#5f3f2e', n=6); smoke(m, .7, .7, 2.9, .7)
    m = new('house_c'); shop(m, 'log', '#c2483a', ('#ffd070', '#8fd0ff', '#e88fa0'), roof=lambda: gable(m, 4.8, 3.8, 2.9, 1.9, '#dcecf8', top=SN, wall='#a8744c'))
    def spire(m, x, y, z, r, h, n=6): m.cone((x, y, z), r, r * .72, h * .6, ICE, n=n, smooth=False, top=ICE2); m.cone((x, y, z + h * .6), r * .95, .02, h * .4, ICE2, n=n, smooth=False, top=ICE3)
    m = new('hall'); m.box((0, 0, .25), (11, 7.4, .5), '#a8c0d8', bevel=.12, top=SN); m.box((0, 0, 2.6), (7.2, 5, 4.2), ICE, bevel=.25, top='#e0f6ff', taper=.92); [spire(m, *p) for p in ((-3.9, -2.2, .4, 1.1, 8), (3.9, -2.2, .4, 1.1, 8), (-3.6, 2.2, .4, 1.0, 9.5), (3.6, 2.2, .4, 1.0, 9.5), (0, .4, 4.2, 1.7, 8), (-1.9, .2, 4.2, .8, 4.6), (1.9, .2, 4.2, .8, 4.6))]; door(m, 0, -2.5, .5, 1.7, 2.4, '#2f5f9a'); [window(m, s * 2.0, -2.42, 2.6, .8, 1.4, kind='') for s in (1, -1)]; [m.box((0, -2.75, 4.3), (.12, .1, 1.7), SN, rot=(0, a, 0), bevel=.02) for a in (0, 60, 120)]
    m = new('fountain'); basin(m, '#a8dcf4', '#ffffff', '#c0d4e8'); m.cone((0, 0, .6), .5, .3, 1.2, ICE, n=6, smooth=False, top=ICE2); m.cone((0, 0, 1.7), .3, 1.0, .3, ICE2, n=8, smooth=False, top=ICE3); [m.cone((cos(a) * .92, sin(a) * .92, 1.85), .11, .005, 1.1, ICE2, rot=(180, 0, 0), n=5, smooth=False) for a in np.arange(0, tau, .52)]
    for a in (0, 60, 120): m.box((0, 0, 3.2), (.16, .14, 2.3), ICE3, rot=(0, a, 0), bevel=.03); [m.box((sin(math.radians(a)) * k * .75 + sin(math.radians(a + t)) * .2 * np.sign(k), 0, 3.2 + cos(math.radians(a)) * k * .75 + cos(math.radians(a + t)) * .2 * np.sign(k)), (.1, .1, .5), ICE2, rot=(0, a + t, 0), bevel=.02) for k in (1, -1) for t in (50, -50)]
    m = new('wall'); [m.box((-3.0 + i * 2.0 + (.0 if j % 2 else .0), 0, .55 + j * 1.05), (1.97, 1.15, 1.03), vary(ICE2 if (i + j) % 2 else '#9fd4f2', .05), bevel=.1, top=ICE3) for i in range(4) for j in range(3)]; [m.rock((-3.2 + i * 1.6, 0, 3.2), .6, '#e4f0fa', scale=(1.5, 1, .45), seed=i, top=SN, rough=.08) for i in range(5)]
    pillar_gate('#8fccf0', ICE3, 5.2, cap=lambda m, x, z: spire(m, x, 0, z, .95, 3.0), emblem=lambda m, z: ([m.box((0, -.62, z), (.1, .1, 1.0), '#2f7fc0', rot=(0, a, 0), bevel=.02) for a in (0, 60, 120)], [m.cone((x, -.4, z - .6), .1, .005, .7, ICE3, rot=(180, 0, 0), n=5, smooth=False) for x in np.linspace(-2.3, 2.3, 9)]))
    m = new('turret'); m.cone((0, 0, 0), 1.75, 1.45, 5.0, '#8fccf0', n=8, smooth=False, top=ICE3); m.cone((0, 0, 4.9), 1.7, 1.7, .4, SN, n=8, smooth=False); spire(m, 0, 0, 5.2, 1.3, 3.6, 8)
    lantern('#5f3f2e', '#ffc45c', '#fff4c8', '#ffffff'); stall('stall_red', '#c2483a', ('#ffd070', '#e88fa0', '#8fd0ff')); stall('stall_blue', '#3f6f9a', ('#c8e8ff', '#ffb070', '#ffffff'))
    def spine(name, h, r, n=4, c='#2f6a6a'):
        m = new(name); m.cone((0, 0, 0), .24, .15, 1.2, '#6b4a3a', n=7, smooth=False)
        for i in range(n): z = .75 + i * h / n * .82; q = r * (1 - i / n * .78); m.cone((0, 0, z), q, .04, h / n * 1.5, c, n=10, smooth=False, top='#5f9a94', rot=(0, 0, i * 17)); m.cone((0, 0, z + h / n * .34), q * .72, .03, h / n * 1.24, '#e4f2fa', n=10, smooth=False, top=SN, rot=(0, 0, i * 17 + 9))
    spine('tree_a', 3.8, 1.35); spine('tree_b', 5.0, 1.6, 5); spine('pine', 4.2, 1.4, 4, '#3f6f84'); tree('tree_c', 3, 1.9, 1.25, '#ffffff', '#a8c8e4', .8, 11, '#8a7a7a')
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .17, (.1, 0, 1.4), .12, color='#e8e4e0'), Blob((.1, 0, 1.4), .11, (.7, .2, 2.7), .03, color='#e8e4e0'), Blob((.1, 0, 1.4), .11, (-.5, -.1, 2.9), .03, color='#e8e4e0'), Blob((.35, .1, 1.95), .06, (.2, .7, 2.7), .025, color='#e8e4e0'), Blob((-.2, 0, 2.1), .06, (-.8, .3, 2.5), .025, color='#e8e4e0')], h=.085, k=.04); snow(m, [((.65, .2, 2.65), .2), ((-.45, -.1, 2.8), .2), ((0, 0, .02), .35)])
    bush('#ffffff', '#8fb8d0'); bush('#f4faff', '#5f8a94', '#e2323c', 'berry'); rocks('#6f7f94', '#b8c8d8', '#f4faff'); crystals('crystal', '#4aa8e8', '#f0fcff', 1.0)
    m = new('snowman', ao=.3); [m.rock((0, 0, z), r, '#e4f0fa', seed=i, detail=2, rough=.03, top=SN) for i, (z, r) in enumerate(((.5, .62), (1.25, .45), (1.8, .32)))]; m.cone((0, -.3, 1.8), .07, .005, .4, '#ff8a2e', rot=(95, 0, 0), n=6); [m.ball((s * .12, -.28, 1.92), .04, '#2a2430', n=6) for s in (1, -1)]; [m.ball((0, -.43, z), .04, '#2a2430', n=6) for z in (1.15, 1.35)]; m.cone((0, 0, 2.05), .34, .34, .05, '#3a3048', n=8); m.cone((0, 0, 2.08), .23, .21, .36, '#3a3048', n=8, smooth=False); m.cone((0, 0, 1.55), .36, .34, .14, '#c2483a', n=8, smooth=False)


Model.facet = .16
reset(); globals()[WHICH]()
built = {m.name: m.build(**{**dict(ao=.5, ao_len=1.1, jitter=.02), **m.kw}) for m in objs}
export('town-' + WHICH); save_blend('town-' + WHICH)
if PREVIEW:
    pos = dict(house_a=(-9, 0), house_b=(-3.5, 1), house_c=(2.5, 0), hall=(3, 13), wall=(-9, 12), turret=(-14.5, 11), gate=(-9, 20), fountain=(9, 1), lamp=(6, -3), stall_red=(-2, -5), stall_blue=(2, -5), tree_a=(14, 1), tree_b=(18, 1), tree_c=(14, 6), tree_d=(18, 6), pine=(15, 12), bush=(8, -4), berry=(10, -4), rock_a=(12, -4), rock_b=(15, -4), rock_c=(18.5, -4), cliff=(22, 14), crystal=(-7, -5), tent=(-11, -5), pencils=(-11, -5), boat=(-11, -5), lily=(-11, -5), hay=(-11, -5), cart=(-11, -5), snowman=(-11, -5))
    for n, o in built.items(): o.location = (*pos.get(n, (0, 0)), 0)
    studio(1300, 760, (3, 4, 1.5), 47, yaw=-10, pitch=26, lens=50, ground=dict(python='#5f9a4a', java='#8a6a4a', kotlin='#8f9ac0', perl='#ecd098', css='#c8f0d0', php='#7f9a6a', swift='#d8c070', ruby='#c08068', vb='#eef6fc')[WHICH]); shot(f'{PREVIEW}/town-{WHICH}.png')
