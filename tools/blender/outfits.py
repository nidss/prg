"""What people wear: plain clothes, five outfits and a cloak.

Skin that an outfit leaves bare sits in parts of its own (hands, bare_arms, bare_legs), so dyeing an outfit never dyes its wearer.
"""
from body import *

SP, HP = 'spine', 'hips'
P3 = lambda *p: Vector(p)

# --- pieces that several outfits share ------------------------------------------------------------------
def along(pts, t): t = min(max(t, 0), 1) * (len(pts) - 1); i = min(int(t), len(pts) - 2); return Vector(pts[i]).lerp(Vector(pts[i + 1]), t - i)
def armw(n, t):
    """Weights along the arm: 0 the shoulder, .5 the elbow, 1 the wrist."""
    if t < .15: return mixw({SP: .6, f'arm{n}': .4}, f'arm{n}', max(0, t) / .15)
    if t < .38: return f'arm{n}'
    if t < .62: return mixw(f'arm{n}', f'fore{n}', (t - .38) / .24)
    return f'fore{n}'
def armat(s, t):
    if t < 0: a, b = Vector(X(s, SHOULDER)), Vector(X(s, ELBOW)); return a + (b - a) * t * 2
    if t > 1: a, b = Vector(X(s, ELBOW)), Vector(X(s, WRIST)); return b + (b - a) * (t - 1) * 2
    return along([X(s, SHOULDER), X(s, ELBOW), X(s, WRIST)], t)
def sleeve(m, rows, n=12, sub=3, **k):
    """rows of (how far along the arm, radius, colour), on both arms."""
    for s, b in SIDES: loft(m, [(armat(s, t), r, c, armw(b, t)) for t, r, c in rows], n, sub, **k)
def cuff(m, t, r, thick, c, sides=SIDES, n=16):
    for s, b in sides:
        d = (armat(s, t + .02) - armat(s, t - .02)).normalized(); F = facing(d, (0, 1, 0)); pipe(m, [armat(s, t) + F @ Vector((cos(a) * r, 0, sin(a) * r)) for a in np.linspace(0, math.tau, n, endpoint=False)], thick, c, armw(b, t), True, 7)
def fists(m, c, r=1.):
    for s, n in SIDES:
        b, p = f'hand{n}', Vector(X(s, (.334, -.028, .438))); ball(m, p, .07 * r, c, b, (.86, 1, .98), 12, (0, s * -14, 0))
        for i in range(4): ball(m, p + Vector((s * (-.012 - .006 * i), -.043 + .029 * i, -.044 + .004 * abs(i - 1.5))), .0275 * r, c, b, (1.25, .62, 1.05), 8, (0, s * -14, 0))
        ball(m, p + Vector((s * -.03, -.058, .012)), .03 * r, c, b, (.8, 1.1, 1.35), 8, (24, s * 20, 0))
def legw(n, z):
    if z > .4: return mixw(f'leg{n}', HP, min(1, (z - .4) / .1) * .7)
    if z > .29: return f'leg{n}'
    if z > .19: return mixw(f'shin{n}', f'leg{n}', (z - .19) / .1)
    if z > .13: return f'shin{n}'
    return mixw(f'foot{n}', f'shin{n}', max(0, (z - .06) / .07))
def legx(z): return float(np.interp(z, (.07, .235, .42), (.145, .128, .1)))
def leg(m, rows, n=14, sub=3, **k):
    for s, b in SIDES: loft(m, [((s * legx(z), y, z), r, c, legw(b, z)) for z, y, r, c in rows], n, sub, **k)
def shoe(m, c, sole, high=.24, r=.098, toe=1., thick=.036, slim=1.):
    """A chunky round-toed boot, or a slipper when high is low."""
    for s, n in SIDES:
        f, x = f'foot{n}', s * .145
        loft(m, [((x, -.052, thick - .01), (.118 * slim, .178 * toe), c, f), ((x, -.055, .07), (.124 * slim, .186 * toe), c, f), ((x, -.042, .108), (.115 * slim, .16 * toe), c, f), ((x, -.008, .145), (r * 1.02, .115), c, mixw(f, f'shin{n}', .5)), ((s * legx(.2), .006, max(.18, min(.2, high))), (r, r * 1.05), c, f'shin{n}'), *([((s * legx(high), .006, high), (r * 1.04, r * 1.08), c, legw(n, high))] if high > .21 else [])], 18, 3, dome=.25, level=True)
        loft(m, [((x, -.055, 0), (.122 * slim, .186 * toe), sole, f), ((x, -.055, .008), (.132 * slim, .198 * toe), sole, f), ((x, -.055, thick - .008), (.132 * slim, .198 * toe), sole, f), ((x, -.055, thick), (.122 * slim, .186 * toe), sole, f)], 20, 1, dome=0, level=True)
def shaft(m, z, r, thick, c, flat=1., n=18):
    for s, b in SIDES: pipe(m, [(s * legx(z) + cos(a) * r, .006 + sin(a) * r * 1.05, z) for a in np.linspace(0, math.tau, n, endpoint=False)], thick, c, legw(b, z), True, 8, flat=flat)
def cufftop(m, z, h, r, c):
    for s, b in SIDES: loft(m, [((s * legx(z), .006, z + dz), (r * k, r * 1.05 * k), c, legw(b, z)) for dz, k in ((-h / 2, .93), (-h * .36, 1), (h * .36, 1.02), (h / 2, .95), (h * .4, .84))], 18, 2, cap=(0, 0))
def torso(m, rows, n=20, sub=3, w=None, **k): loft(m, [((0, y, z), r, c, w or (SP if z > .62 else mixw(HP, SP, max(0, (z - .52) / .1)))) for z, y, r, c in rows], n, sub, **k)
def band(m, z, r, h, c, w=HP, n=24, tilt=0): loft(m, [((0, 0, z + d * h), (r[0] + e, r[1] + e), c, w) for d, e in ((-.5, -.006), (-.38, .004), (.38, .004), (.5, -.006))], n, 1, cap=(0, 0))
def ring(m, z, r, thick, c, w, y=0, n=24, wave=None, flat=1.): pipe(m, [(sin(a) * r[0], y - cos(a) * r[1], z + (wave(a) if wave else 0)) for a in np.linspace(0, math.tau, n, endpoint=False)], thick, c, w, True, 8, flat=flat)
def skirtw(p):
    k = min(1, max(0, (.54 - p.z) / .2)) * .55; q = min(1, max(0, .5 + p.x / .14)); return {HP: 1 - k, 'legL': k * q, 'legR': k * (1 - q)}
def skirt(m, spans, z0, r0, z1, r1, c, trim=None, rows=6, cols=12, thick=.02, tr=.013, fold=0., folds=9, hem=None, w=skirtw, under=.55):
    """Cloth panels round the hips. A span is ((from, to) at the belt, (from, to) at the hem) in degrees, 0 at the front."""
    for (a0, a1), (b0, b1) in spans:
        g = []
        for i in range(rows + 1):
            t = i / rows; row = []
            for j in range(cols + 1):
                u = j / cols; a = math.radians((a0 + (b0 - a0) * t) * (1 - u) + (a1 + (b1 - a1) * t) * u); f = 1 + fold * t * cos(a * folds); e = t ** .8
                row.append((sin(a) * (r0[0] + (r1[0] - r0[0]) * e) * f, -cos(a) * (r0[1] + (r1[1] - r0[1]) * e) * f, z0 + (z1 + (hem(math.degrees(a), u) if hem else 0) - z0) * t))
            g.append(row)
        sheet(m, [r[::-1] for r in g], (lambda i, j: (c, 1. + .12 * (i / rows) + .1 * fold * 10 * (cos(j * 2.2) if fold else 0))), w, thick, under=under)
        if trim: pipe(m, [r[0] for r in g[1:]] + g[-1][1:-1] + [r[-1] for r in g[:0:-1]], tr, trim, w, n=6)
def pouch(m, p, d, size, c, c2, w=HP):
    F = facing(d); P = Vector(p); rot = [math.degrees(a) for a in F.to_euler()]
    m2 = m; before = len(m.bm.verts); m.box(P, (size, size * .5, size * 1.05), c, rot=rot, bevel=size * .2, bone=w); m.box(P + F @ Vector((0, -size * .06, size * .3)), (size * 1.08, size * .52, size * .5), c2, rot=rot, bevel=size * .18, bone=w); ball(m, P + F @ Vector((0, -size * .36, size * .1)), size * .11, GO, w, n=8)
    for f in m.bm.faces: f.smooth = True if all(v.index == -1 for v in f.verts) and False else f.smooth
def tail(m, pts, c, w='cape', cols=5, thick=.018, cutout=.0, curl=.02, k=1.):
    """A strip of cloth through (x, y, z, width, turn): scarf ends and ribbons."""
    D = spline(pts, 5); g = []
    for i, (x, y, z, wd, tn) in enumerate(D):
        a = math.radians(tn); s = Vector((cos(a), sin(a), 0)); t = i / (len(D) - 1); g.append([Vector((x, y, z)) + s * wd * (u - .5) + Vector((-s.y, s.x, 0)) * curl * sin(u * pi * 2 + t * 4) + Vector((0, 0, cutout * (1 - abs(u - .5) * 2) * max(0, t - .8) * 5)) for u in np.linspace(0, 1, cols)])
    sheet(m, g, lambda i, j: (c, k * (.9 + .14 * sin(j * 1.9 + i * .3))), w, thick, under=.75)
def scarf(m, c, c2, r=.2):
    for z, rx, ry, t, ph, tilt in ((.79, r * 1.12, r * 1.0, .052, 0, .02), (.835, r * .98, r * .9, .05, 1.4, -.02), (.875, r * .86, r * .82, .04, 2.6, .012)): ring(m, z, (rx, ry), t, c if ph != 1.4 else c2, SP, .005, 26, lambda a: tilt * sin(a + ph) - .018 * cos(a) + .007 * sin(a * 5 + ph))
def leaf(m, p, d, size, turn, c=GO, w=SP): F = facing(d); r = F.to_euler(); a = math.radians(turn); q = Vector(p); ball(m, q, size, c, w, (.34, .16, 1), 6, [math.degrees(v) for v in (F @ Matrix.Rotation(a, 3, 'Y')).to_euler()])
def sprig(m, p, d, size, turn=0, w=SP, n=5):
    """A little embroidered branch."""
    F = facing(d); a = math.radians(turn); u = F @ Vector((sin(a), 0, cos(a)))
    for i in range(n):
        q = Vector(p) + u * size * (i * .75 - n * .37); side = 0 if i == n - 1 else 1 if i % 2 else -1; leaf(m, q + F @ Vector((cos(a) * side * size * .5, 0, -sin(a) * side * size * .5)), d, size * .75, turn + side * 48, w=w)

# --- bare skin ------------------------------------------------------------------------------------------
fists(part('hands'), SKIN)
sleeve(part('bare_arms'), [(-.02, .06, SKIN), (.12, .074, SKIN), (.35, .07, SKIN), (.6, .062, SKIN), (.85, .054, SKIN), (1.02, .048, SKIN)])
leg(part('bare_legs'), [(.47, 0, .1, SKIN), (.38, 0, .1, SKIN), (.27, 0, .088, SKIN), (.2, .004, .082, SKIN), (.12, .008, .078, SKIN)])

# --- plain clothes ---------------------------------------------------------------------------------------
T, T2, BR, BR2, BR3 = '#ffffff', '#cfc6cd', '#7a4a30', '#4a2c20', '#96623c'
m = part('top')
torso(m, [(.83, 0, (.1, .09), T), (.795, 0, (.16, .125), T), (.7, 0, (.188, .152), T), (.57, 0, (.212, .175), T), (.47, 0, (.215, .18), T)], cap=(1, 0)); ring(m, .465, (.21, .176), .026, T2, HP)
ring(m, .815, (.15, .14), .05, T2, SP, .02, wave=lambda a: -.03 * cos(a)); ball(m, (0, .19, .76), .1, T2, SP, (1.25, .6, .95), 12)
sleeve(m, [(-.05, .06, T), (.12, .085, T), (.45, .08, T), (.75, .082, T), (.93, .078, T)]); cuff(m, .95, .062, .022, T2)
for s in (1, -1): pipe(m, [(s * .05, -.165, .79), (s * .056, -.172, .72), (s * .054, -.176, .665)], .008, T, SP, n=6); ball(m, (s * .054, -.178, .655), .014, T, SP, n=8)
sheet(m, [[(x * .13 * k, -.186 * math.sqrt(1 - (x * .13 * k / .218) ** 2) - .004, .64 - .036 * i) for x in np.linspace(1, -1, 7)] for i, k in enumerate((.68, .84, 1, 1))], T2, mixw(HP, SP, .5), .016)
m = part('legs'); torso(m, [(.5, 0, (.18, .15), T), (.42, 0, (.19, .155), T), (.37, 0, (.13, .13), T)], w=HP)
leg(m, [(.46, 0, (.104, .115), T), (.38, 0, (.11, .118), T), (.27, 0, .105, T), (.19, .004, .104, T)], cap=(1, 0)); shaft(m, .2, .098, .018, T2)
m = part('boots'); shoe(m, BR, BR2, .17); cufftop(m, .175, .06, .112, BR3)

# --- knight: blue tunic, red scarf, silver shoulders --------------------------------------------------
SI, SI2 = shiny(.8, '#c3c9d6', '#8b93a8'); BL, BL2, RE, RE2, CR, CR2 = '#2c4aa8', '#223a8a', '#c8202e', '#a81824', '#e9dcc6', '#c9b89c'
m = part('knight')
torso(m, [(.84, 0, (.09, .08), BL), (.8, 0, (.155, .12), BL), (.71, 0, (.182, .148), BL), (.62, 0, (.182, .15), BL), (.54, 0, (.19, .16), BL)])
skirt(m, [((4, 176), (24, 158)), ((184, 356), (202, 336))], .55, (.188, .158), .375, (.262, .222), BL, GO, tr=.015, cols=14)
torso(m, [(.5, 0, (.17, .14), CR), (.42, 0, (.19, .155), CR), (.37, 0, (.13, .13), CR)], w=HP); leg(m, [(.46, 0, (.104, .112), CR), (.36, 0, (.112, .118), CR), (.27, 0, .108, CR), (.2, .004, .1, CR)], cap=(1, 0))
band(m, .555, (.205, .172), .062, BR); buckle(m, (0, -.186, .555), .1, .086, .012, GO, HP)
g = [[(-.17 + .27 * t + o * .62, -.115 - .055 * sin(t * pi * .8) - .012, .575 + .235 * t - o * .78 * .8) for o in (-.026, 0, .026)] for t in np.linspace(0, 1, 9)]; sheet(m, g, BR, SP, .018)
star(m, (.098, -.178, .722), .064, GO, SP, (.3, -1, .1))
scarf(m, RE, RE2)
tail(m, [(.13, .16, .83, .1, 30), (.25, .24, .8, .13, 40), (.36, .29, .71, .15, 45), (.45, .32, .6, .1, 45)], RE, cutout=.02); tail(m, [(.1, .19, .83, .1, 10), (.2, .29, .74, .14, 25), (.25, .33, .62, .16, 30), (.3, .34, .52, .1, 30)], RE2, cutout=.03)
sleeve(m, [(-.05, .06, BL), (.15, .088, BL), (.36, .092, BL), (.44, .084, BL)]); sleeve(m, [(.36, .074, CR), (.52, .08, CR), (.68, .074, CR)])
sleeve(m, [(.6, .076, BR), (.68, .082, BR), (.86, .076, BR), (.94, .07, BR)]); cuff(m, .62, .074, .014, BR3); cuff(m, .93, .064, .013, BR3)
for s, n in SIDES:
    A = f'arm{n}'; loft(m, [((s * .135, 0, .835), .05, SI, A), ((s * .185, 0, .81), .1, SI, A), ((s * .232, 0, .765), .117, SI, A), ((s * .262, 0, .715), .119, SI2, A)], 16, 3, cap=(1, 0))
    F = facing((s * .5, 0, -.86), (0, 1, 0)); pipe(m, [Vector((s * .263, 0, .713)) + F @ Vector((cos(a) * .118, 0, sin(a) * .118)) for a in np.linspace(0, math.tau, 20, endpoint=False)], .016, GO, A, True, 8); ball(m, (s * .2, -.09, .8), .012, GO, A, n=6)
shoe(m, BR, BR2, .24); cufftop(m, .245, .07, .118, BR); shaft(m, .213, .115, .01, GO); shaft(m, .285, .112, .01, GO2)
for s, n in SIDES: star(m, (s * .145, -.196, .148), .036, GO, f'foot{n}', (0, -.8, .75), n=4, r=.4)

# --- brawler: orange waistcoat, teal sash, wrapped fists -------------------------------------------------
OR, OR2, TE, TE2, DK, DK2, WH, WH2 = '#e2641c', '#b84a12', '#1f9490', '#157672', '#37303a', '#26212a', '#efe6de', '#c9bcb2'
m = part('brawler')
torso(m, [(.845, 0, (.088, .08), OR), (.81, 0, (.15, .118), OR), (.71, 0, (.184, .15), OR), (.62, 0, (.184, .152), OR), (.54, 0, (.19, .16), OR)])
sheet(m, [[(x, -.085 - .04 * t - .012, .86 - .13 * t) for x in np.linspace(-.05 * (1 - t) - .002, .05 * (1 - t) + .002, 3)] for t in np.linspace(0, 1, 5)], SKIN, SP, .02)
ring(m, .85, (.1, .09), .02, OR2, SP, .008, wave=lambda a: -.025 * cos(a))
for s in (1, -1): pipe(m, [(s * .085, -.05, .868), (s * .05, -.1, .845), (s * .018, -.128, .775), (s * .005, -.156, .73), (s * .005, -.166, .66), (s * .005, -.17, .59)], .0105, GO, SP, n=6, sub=2)
for s, n in SIDES: F = facing((s * .95, 0, -.15), (0, 0, 1)); pipe(m, [Vector((s * .163, 0, .755)) + F @ Vector((cos(a) * .088, 0, sin(a) * .095)) for a in np.linspace(0, math.tau, 18, endpoint=False)], .014, GO, SP, True, 7)
for z, y in ((.755, -.152), (.66, -.172)):
    for s in (1, -1): pipe(m, [(s * .012, y - .012, z), (s * .05, y - .006, z + .006), (s * .078, y + .006, z)], .011, GO, SP, n=6); pipe(m, [(s * .085 + cos(a) * .016, y + .006, z + sin(a) * .016) for a in np.linspace(0, math.tau, 8, endpoint=False)], .008, GO, SP, True, 6)
    ball(m, (0, y - .014, z), .019, GO, SP, n=10)
skirt(m, [((3, 86), (20, 80)), ((94, 176), (100, 168)), ((184, 266), (192, 260)), ((274, 357), (280, 340))], .55, (.188, .158), .385, (.27, .235), OR, GO, tr=.014, cols=8)
band(m, .56, (.208, .176), .085, TE); ring(m, .575, (.21, .178), .016, TE2, HP, wave=lambda a: .01 * sin(a * 3)); ring(m, .542, (.21, .178), .014, TE, HP, wave=lambda a: .01 * sin(a * 2 + 1))
ball(m, (0, .215, .565), .046, TE2, HP, (1, .8, 1.15), 12)
for s in (1, -1):
    lock(m, [(s * .02, .215, .57, .03, .03), (s * .1, .25, .625, .07, .045), (s * .19, .255, .6, .068, .05), (s * .205, .25, .555, .045, .04), (s * .1, .235, .54, .02, .02)], P3(s * .1, .16, .57), 1., 10, 4, HP, TE); tail(m, [(s * .03, .22, .55, .06, s * 8), (s * .09, .28, .45, .11, s * 14), (s * .14, .32, .33, .14, s * 18), (s * .17, .33, .24, .12, s * 18)], TE, 'cape', cutout=.03)
torso(m, [(.5, 0, (.18, .15), DK), (.41, 0, (.2, .165), DK), (.33, 0, (.12, .13), DK)], w=HP)
puff = lambda a, i: 1 + .035 * sin(a * 7) * (.3 + i)
leg(m, [(.47, 0, (.11, .125), DK), (.38, 0, (.135, .142), DK), (.27, 0, (.152, .156), DK), (.19, .002, (.146, .15), DK), (.145, .006, (.1, .104), DK2)], 20, 3, cap=(1, 0), fold=puff)
for z, r in ((.178, .088), (.155, .09)): shaft(m, z, r, .018, WH if z > .16 else WH2)
shoe(m, '#3a2622', GO, .13, .085, .98, .03)
for s, n in SIDES:
    for t in (1, -1): F = facing((t * .35, -.62, .7)); pipe(m, [P3(s * .145 + t * .05, -.168, .128) + F @ Vector((t * r * cos(a), 0, r * sin(a))) for a, r in ((-2.4, .05), (-1.4, .036), (-.3, .032), (.9, .028), (2.1, .021), (3.5, .014))], [.005, .008, .009, .008, .007, .005], GO, f'foot{n}', n=6, sub=2)
for i, t in enumerate(np.linspace(.6, 1.02, 7)): cuff(m, t, .054 - .002 * i, .0185, WH if i % 2 else WH2)
for s, n in SIDES:
    p = Vector(X(s, (.332, -.028, .447))); F = facing((s * .12, 0, -1), (0, 1, 0))
    for d, r in ((.02, .062), (-.004, .069)): pipe(m, [p + Vector((0, 0, d)) + F @ Vector((cos(a) * r * .92, 0, sin(a) * r * 1.04)) for a in np.linspace(0, math.tau, 16, endpoint=False)], .015, WH, f'hand{n}', True, 7)

# --- mage: lilac dress, violet cape, a hat with a mind of its own --------------------------------------
PU, PU2, PU3, LI, LI2, PK = '#6f2c90', '#521d6c', '#8f49b4', '#c39ae2', '#9d70c4', '#ee93c8'
def capew(front=.0):
    """Lower and further back hangs on the cape bone; the shoulders follow the arms a little."""
    def f(p):
        k = min(1, max(0, (.8 - p.z) / .16)) * min(1, max(0, (p.y - front) / .12)); a = min(.45, max(0, (abs(p.x) - .13) / .14)) * min(1, max(0, (p.z - .62) / .1)); n = 'armL' if p.x > 0 else 'armR'
        return {'cape': k, SP: (1 - k) * (1 - a), n: (1 - k) * a}
    return f
def cape(m, rows, c, trim, folds=9, fold=.05, cols=40, tr=.014, inner=None, split=None, thick=.016):
    """rows of (height, (rx, ry), y, opening at the front in degrees)."""
    D = spline([(z, *r, y, a) for z, r, y, a in rows], 4); g = []; w = capew()
    for i, (z, rx, ry, y, op) in enumerate(D):
        t = i / (len(D) - 1); row = []
        for j in range(cols + 1):
            a = math.radians(op + (360 - 2 * op) * j / cols); f = 1 + fold * t * cos(a * folds) + .02 * t * cos(a * 5 + 1); back = -cos(a); q = split(math.degrees(a)) * max(0, t - .55) / .45 if split else 0
            row.append((sin(a) * rx * f, y - cos(a) * ry * f, z + .012 * t * cos(a * folds + 1) + q))
        g.append(row)
    sheet(m, [r[::-1] for r in g], lambda i, j: (c, 1 + .13 * cos(math.radians(j * 360 / cols) * folds) * i / len(g)), w, thick, inner=inner, under=.8)
    pipe(m, [r[0] for r in g[1:]] + g[-1][1:-1] + [r[-1] for r in g[:0:-1]], tr, trim, w, n=6); return g
m = part('mage')
torso(m, [(.84, 0, (.09, .08), PU2), (.8, 0, (.155, .12), PU2), (.71, 0, (.178, .146), LI), (.62, 0, (.18, .15), LI), (.54, 0, (.188, .158), LI)])
for s in (1, -1): sheet(m, [[(s * x, y, z) for x, y in ((.045 + .01 * i, -.158 - .004 * i), (.1, -.145 - .004 * i), (.15, -.108))] for i, z in enumerate((.79, .72, .66, .6))], PU, SP, .02)
skirt(m, [((0, 360), (0, 360))], .55, (.186, .156), .375, (.272, .236), LI, None, cols=44, fold=.045, folds=8)
ring(m, .378, (.272, .236), .015, GO, skirtw, n=40)
for a in (-32, 32): pipe(m, [(sin(math.radians(a)) * r, -cos(math.radians(a)) * r * .87 - .012, z) for z, r in ((.52, .2), (.46, .235), (.39, .272))], .008, GO, skirtw, n=5)
for s in (1, -1): pipe(m, [(s * x, -.232 - z * 0 + dy, z) for x, z, dy in ((.0, .455, .012), (.03, .44, .008), (.045, .415, 0), (.025, .405, -.002), (.02, .42, .003))], [.004, .008, .009, .007, .004], GO, skirtw, n=5, sub=2)
band(m, .56, (.202, .17), .055, BR); buckle(m, (0, -.184, .56), .085, .075, .011, GO, HP)
leg(m, [(.48, 0, .09, PU2), (.44, 0, .1, PU2)], cap=(1, 1))
sleeve(m, [(-.05, .06, LI), (.12, .088, LI), (.4, .09, LI), (.7, .092, LI), (.94, .102, LI)], cap=(1, 0)); sleeve(m, [(.94, .096, LI2), (.8, .075, PU2)], cap=(0, 1), dome=.1); cuff(m, .94, .101, .013, GO)
cape(m, [(.86, (.12, .115), .01, 14), (.815, (.215, .175), .01, 17), (.755, (.3, .215), .01, 27), (.685, (.355, .24), .015, 50), (.6, (.385, .255), .035, 88), (.46, (.42, .29), .055, 96), (.32, (.5, .36), .075, 86)], PU, GO, 9, .055, inner=PU2)
ring(m, .85, (.125, .115), .032, PU3, SP, .01, wave=lambda a: -.03 * cos(a))
for s in (1, -1): lock(m, [(s * .01, -.17, .75, .012, .01), (s * .045, -.185, .74, .03, .012), (s * .06, -.18, .73, .01, .006)], P3(0, 0, .74), 1., 7, 3, SP, PK); tail(m, [(s * .012, -.172, .74, .028, 0), (s * .03, -.182, .69, .036, 0), (s * .035, -.186, .645, .034, 0)], PK, SP, 3, .008)
star(m, (0, -.175, .785), .066, GO, SP, (0, -1, .2))
shoe(m, PU, GO, .2, .094, .95, .028); cufftop(m, .225, .085, .118, PU3)
for s, n in SIDES: star(m, (s * .145, -.14, .2), .044, GO, f'shin{n}', (0, -1, .35))
m = part('mage_hat')
F, O = HATF, HATO; at = lambda x, y, z: O + F @ Vector((x, y, z))
def brim(r, a, i): return at(sin(a) * r * 1.02, -cos(a) * r, -.12 * max(0, r - .4) / .35 + .075 * (max(0, r - .42) / .35) ** 1.5 * cos(a * 2 + .35) + .03 * sin(a * 3) * max(0, r - .45))
g = [[brim(r, a, i) for a in np.linspace(0, math.tau, 40, endpoint=False)] for i, r in enumerate((.4, .48, .56, .64, .71, .745))]; sheet(m, g[::-1], PU, 'head', .026, closed=True, under=.7)
pipe(m, g[-1], .0155, PU2, 'head', True, 7)
crown = [((0, 0, -.03), .425), ((0, .0, .07), .41), ((0, .01, .17), .375), ((.0, .03, .27), .31), ((.02, .06, .36), .235), ((.05, .12, .43), .17), ((.1, .2, .455), .125), ((.16, .27, .42), .09), ((.21, .31, .36), .062), ((.25, .32, .34), .03)]
loft(m, [(at(*p), (r, r * (1 if i < 5 else .95)), PU, 'head') for i, (p, r) in enumerate(crown)], 26, 3, cap=(0, 1), dome=.8, fold=lambda a, t: 1 + (.035 * sin(a * 3 + t * 9) * max(0, t - .3)))
loft(m, [(at(0, 0, z), r, shiny(.35, PU3), 'head') for z, r in ((.012, .432), (.03, .436), (.12, .413), (.135, .403))], 30, 2, cap=(0, 0))
for z, r in ((.018, .436), (.135, .407)): pipe(m, [at(sin(a) * r, -cos(a) * r, z) for a in np.linspace(0, math.tau, 30, endpoint=False)], .013, GO, 'head', True, 7)
star(m, at(.19, -.41, .085), .11, GO, 'head', F @ P3(.42, -1, .12), turn=-10)

# --- shadow: a hood with ears, a crimson scarf ----------------------------------------------------------
NA, NA2, NA3, CI, CI2, VI = '#2e2450', '#211a3a', '#40336a', '#b01f45', '#8c1636', '#4a3452'
m = part('shadow')
torso(m, [(.84, 0, (.09, .08), NA), (.8, 0, (.155, .12), NA), (.71, 0, (.182, .148), NA), (.62, 0, (.182, .15), NA), (.54, 0, (.19, .16), NA)])
for s in (1, -1): pipe(m, [(s * .1, -.135, .76), (s * .03, -.162, .67), (s * -.02, -.172, .6)], .012, NA3, SP, n=6)
skirt(m, [((-60, 8), (-52, 2)), ((62, 120), (64, 112)), ((240, 298), (248, 296))], .55, (.19, .16), .365, (.262, .225), NA3, None, cols=8, thick=.022)
skirt(m, [((-4, 58), (16, 56))], .55, (.194, .166), .37, (.268, .236), NA, GO, cols=8, tr=.013, hem=lambda a, u: -.03 * sin(u * pi * 2) + .02)
skirt(m, [((124, 236), (120, 240))], .55, (.192, .165), .37, (.27, .24), NA, GO, cols=12, tr=.013, hem=lambda a, u: .025 * cos(u * pi * 4))
star(m, (.1, -.232, .43), .032, GO, skirtw, (.4, -1, .3), n=4, r=.38); star(m, (0, .248, .43), .045, GO, skirtw, (0, 1, .3), n=4, r=.38)
torso(m, [(.5, 0, (.17, .14), NA2), (.42, 0, (.19, .155), NA2), (.37, 0, (.13, .13), NA2)], w=HP); leg(m, [(.46, 0, (.104, .112), NA2), (.36, 0, (.12, .125), NA2), (.27, 0, .12, NA2), (.2, .004, .1, NA2)], cap=(1, 0))
band(m, .56, (.206, .174), .056, BR); buckle(m, (-.03, -.186, .56), .092, .078, .0115, GO, HP); pouch(m, (-.165, -.155, .52), (-.75, -1, 0), .098, BR, BR2)
pipe(m, [(.1, -.175, .62), (.13, -.18, .53), (.165, -.17, .46)], [.012, .018, .008], BR, HP, n=8, sub=2); pipe(m, [(.092, -.176, .635), (.1, -.178, .61)], .017, GO, HP, n=8)
scarf(m, CI, CI2, .215)
for r in (.052,): pipe(m, [P3(.13 + cos(a) * r, -.232 + .3 * cos(a) * r, .815 + sin(a) * r) for a in np.linspace(0, math.tau, 18, endpoint=False)], .009, GO, SP, True, 7)
star(m, (.13, -.236, .815), .06, GO, SP, (.3, -1, .1))
tail(m, [(-.12, .19, .82, .11, -14), (-.2, .3, .74, .15, -20), (-.25, .35, .62, .18, -22), (-.29, .36, .48, .17, -22)], CI, cutout=.07); tail(m, [(-.02, .2, .82, .11, 0), (-.05, .31, .72, .15, -4), (-.06, .35, .6, .17, -5), (-.08, .36, .5, .15, -5)], CI2, cutout=.06)
sleeve(m, [(-.05, .06, NA), (.15, .086, NA), (.4, .084, NA), (.62, .074, NA)])
for a, b in ((.24, .42),): sleeve(m, [(a, .087, GO), (a + .02, .093, GO), (b - .04, .092, GO), (b, .084, GO)], sub=1, cap=(0, 0))
for i, t in enumerate((.62, .75, .88)): cuff(m, t, .06, .027, NA2 if i % 2 else NA3)
fists(m, NA2, 1.06)
shoe(m, VI, GO, .17, .092, .97, .032)
for z, r in ((.19, .1), (.235, .108)): shaft(m, z, r, .03, NA3 if z < .2 else '#54406a')
for s, n in SIDES: star(m, (s * .145, -.18, .152), .062, GO, f'foot{n}', (0, -.62, .8), n=4, r=.36)
# the mask follows the face
g = [[C + skull(way(a, (-62 + (float(np.interp(abs(a), (0, 25, 60, 92), (-26, -30, -19, 0))) + 62) * t))) * 1.035 for a in np.linspace(-92, 92, 25)] for t in np.linspace(0, 1, 9)]
MA = '#40314a'; sheet(m, g, MA, 'head', .012)
stroke(m, [(x, .999 + abs(x) ** 1.7 * 1.6, .008 - abs(x) * .09) for x in (-.05, -.03, 0, .03, .05)], .026, '#c9717a')

m = part('shadow_hat')
half = [(0, -.33, 1.735), (.13, -.325, 1.69), (.28, -.29, 1.58), (.41, -.22, 1.43), (.5, -.13, 1.27), (.525, -.04, 1.12), (.46, .02, .99), (.32, .08, .91), (.16, .13, .88)]
rim = spline(half, 4); rim = [Vector(p) for p in rim]; rim = rim + [P3(0, .14, .875)] + [P3(-p.x, p.y, p.z) for p in rim[:0:-1]]; N = len(rim); hub = P3(0, .56, 1.24); g = []
for i in range(16):
    t = i / 15; row = []
    for j, p in enumerate(rim):
        q = t * pi / 2; r = max(0, cos(q)) ** .74 * (1 + .1 * sin(min(1, t * 1.6) * pi)); f = Vector((p.x, 0, p.z - hub.z)); up_ = max(0, f.z) / .5; low = max(0, -f.z) / .4
        v = Vector((f.x * r, 0, f.z * r)); y = p.y + (hub.y - p.y) * sin(q) ** .92; row.append(Vector((v.x, y, hub.z + v.z + .02 * up_ * sin(q * 2) + .012 * sin(j * .9 + i) * low * sin(q * 2))))
    g.append(row)
sheet(m, g, lambda i, j: (NA3 if i > 0 else NA2, .92 + .05 * sin(j * .7 + i * .6)), 'head', .03, closed=True, inner=CI2, under=.45, pole=Vector((0, 1, 0)))
pipe(m, [p + (p - P3(0, p.y, 1.25)) * .015 for p in rim], .021, GO, 'head', True, 8)
star(m, (0, -.36, 1.755), .1, GO, 'head', (0, -1, .35), n=4, r=.36)
EAR = [(-.08, (.2, .14)), (.04, (.19, .13)), (.15, (.155, .105)), (.25, (.105, .072)), (.33, (.055, .04)), (.375, (.02, .016))]
for s in (1, -1):
    for i in (5, 12): p = rim[i] if s > 0 else rim[-i]; q = rim[i - 1] if s > 0 else rim[-i + 1]; u_ = (q - p).normalized(); o = (p - P3(0, p.y, 1.25)).normalized(); pipe(m, [p, p + u_ * .03 + o * .035, p + u_ * .075 + o * .05 + P3(0, .02, 0)], [.018, .015, .003], GO, 'head', n=6, sub=3)
    A0, A1 = P3(s * .3, .07, 1.6), P3(s * .46, .05, 1.95); ax = (A1 - A0).normalized()
    loft(m, [*[(A0 + ax * h, r, NA3, 'head') for h, r in EAR]], 18, 3)
    fr = Vector((0, -1, 0)); side = ax.cross(fr).normalized(); fr = (fr - ax * fr.dot(ax)).normalized(); er = lambda h: [float(np.interp(h, [e[0] for e in EAR], [e[1][q] for e in EAR])) for q in (0, 1)]
    sheet(m, [[A0 + ax * h + side * er(h)[0] * .72 * u * k + fr * (er(h)[1] * math.sqrt(1 - (.72 * u * k) ** 2) + .004) for u in np.linspace(-1, 1, 7)] for h, k in ((.03, 1), (.1, 1), (.17, 1), (.24, .95), (.3, .75), (.335, .1))], CI, 'head', .012)

# --- ranger: green cape with gold leaves, quiver, buckled boots -----------------------------------------
GR, GR2, GR3, LE = '#3c6e2c', '#2c5322', '#5d8a35', '#4a2c22'
m = part('ranger')
torso(m, [(.84, 0, (.09, .08), CR), (.8, 0, (.155, .12), CR), (.71, 0, (.178, .146), CR), (.62, 0, (.178, .148), CR), (.54, 0, (.186, .157), CR)])
skirt(m, [((0, 360), (0, 360))], .55, (.186, .156), .385, (.262, .226), GR3, None, cols=48, fold=.05, folds=11); ring(m, .388, (.262, .226), .013, GO, skirtw, n=40)
skirt(m, [((-20, 20), (-17, 17)), ((58, 98), (62, 96)), ((262, 302), (264, 298))], .55, (.196, .166), .4, (.282, .246), GR, GO, cols=6, tr=.011, hem=lambda a, u: -.04 * (1 - abs(u - .5) * 2))
sprig(m, (0, -.258, .43), (0, -1, .3), .026, 0, skirtw, 3); leg(m, [(.48, 0, .09, GR2), (.44, 0, .1, GR2)])
band(m, .56, (.204, .172), .06, LE); band(m, .625, (.19, .158), .05, LE, mixw(HP, SP, .7)); buckle(m, (0, -.186, .56), .095, .082, .012, GO, HP); pouch(m, (-.165, -.155, .5), (-.8, -1, 0), .115, LE, BR)
g = [[(-.16 + .26 * t + o * .62, -.118 - .05 * sin(t * pi * .8) - .012, .6 + .2 * t - o * .7) for o in (-.024, 0, .024)] for t in np.linspace(0, 1, 9)]; sheet(m, g, BR, SP, .018)
sleeve(m, [(-.05, .06, CR), (.14, .09, CR), (.36, .105, CR), (.56, .1, CR), (.68, .07, CR2)], 16, fold=lambda a, t: 1 + .03 * sin(a * 7) * t); sleeve(m, [(.64, .07, LE), (.7, .077, LE), (.88, .073, LE), (.95, .066, LE)]); cuff(m, .66, .068, .013, BR); cuff(m, .93, .062, .012, BR)
split = lambda a: .13 * max(0, 1 - abs(a - 180) / 22)
G = cape(m, [(.8, (.2, .165), .03, 60), (.7, (.3, .23), .035, 84), (.6, (.33, .25), .05, 100), (.46, (.38, .285), .065, 102), (.32, (.45, .335), .08, 96)], GR, GO, 7, .04, inner=GR2, split=split)
over = cape(m, [(.865, (.13, .125), .02, 14), (.82, (.235, .19), .015, 17), (.75, (.335, .24), .005, 24), (.66, (.4, .28), .005, 36)], GR, GO, 6, .02, inner=GR2)
for s in (1, -1):
    for d, tn in ((58, 62), (92, 70)): a = math.radians(s * d); sprig(m, (sin(a) * .392, .005 - cos(a) * .278, .7), (sin(a), -cos(a), .55), .03, s * tn, capew(), 4)
    a = math.radians(180 - s * 32); sprig(m, (sin(a) * .425, .08 - cos(a) * .332, .435), (sin(a), -cos(a), .25), .05, s * 38, 'cape', 5)
for z, r, t, c, ph in ((.835, .175, .05, GR, 0), (.875, .155, .042, GR2, 1.6), (.835, .21, .035, GR, 3)): ring(m, z, (r, r * .95), t, c, SP, .03, 24, lambda a, ph=ph: -.028 * cos(a) + .008 * sin(a * 4 + ph))
star(m, (0, -.215, .785), .068, GO, SP, (0, -1, .15))
u0, u1 = P3(-.08, .36, .5), P3(-.26, .35, .84); ax = (u1 - u0).normalized(); sh = SP
loft(m, [(u0, .062, LE, sh), (u0 + ax * .03, .07, LE, sh), (u0 + ax * .36, .084, LE, sh)], 14, 2, cap=(1, 1), dome=.05); F = facing(ax, (0, 1, 0))
for h, r in ((.05, .073), (.35, .086)): pipe(m, [u0 + ax * h + F @ Vector((cos(a) * r, 0, sin(a) * r)) for a in np.linspace(0, math.tau, 14, endpoint=False)], .012, GO, sh, True, 6)
star(m, u0 + ax * .2 + P3(0, .083, 0), .05, GO, sh, (0, 1, 0), n=4, r=.36)
for i, (a, b) in enumerate(((.03, .02), (-.035, .03), (0, -.035), (.045, -.03), (-.045, -.02))):
    p = u0 + ax * .34 + F @ Vector((a, 0, b)); d = (ax + F @ Vector((a, 0, b)) * 2.2).normalized(); e = p + d * (.13 + .02 * (i % 2)); pipe(m, [p, e], .008, BR3, sh, n=5)
    for k in range(3):
        q = facing(d.orthogonal(), d) if False else None; o = Matrix.Rotation(k * math.tau / 3 + i, 3, d) @ d.orthogonal().normalized(); vs = [vert(m, v, WH, sh, 1. if v is not e else .85) for v in (e - d * .035, e - d * .02 + o * .042, e + d * .075 + o * .042, e + d * .05)]; face(m, vs, False); face(m, [vert(m, v.co.copy(), WH2, sh) for v in vs[::-1]], False)
shoe(m, LE, BR2, .22, .096, .97); cufftop(m, .235, .09, .118, LE); shaft(m, .245, .118, .016, BR)
for s, n in SIDES: buckle(m, (s * .175, -.128, .245), .062, .056, .009, GO, f'shin{n}', (s * .3, -1, .05))

# --- a cloak in any colour -------------------------------------------------------------------------------
m = part('cloak')
g = [[(sin(a) * (.17 + .22 * t) * (1 + .04 * t * cos(a * 9)), .02 - cos(a) * (.16 + .19 * t) * (1 + .05 * t * cos(a * 9)), .83 - .52 * t - .0 * abs(sin(a))) for a in np.radians(np.linspace(104, 256, 23))] for t in np.linspace(0, 1, 9)]
sheet(m, [r[::-1] for r in g], lambda i, j: ('#ffffff', .92 + .1 * cos(j * 1.05) * i / 8), lambda p: {'cape': min(1, max(0, (.84 - p.z) / .1)), SP: 1 - min(1, max(0, (.84 - p.z) / .1))}, .016, under=.65)

named = {m.name: m for m in objs}
shade([(m, [] if m.name in ('iris', 'lashes', 'hair_brow', 'hair_brow_bold') else [skin] if m is not skin else []) for m in objs if m.name not in ('iris', 'lashes', 'hair_brow', 'hair_brow_bold')], .55, .26)
KEEP = {'skin': .55, 'iris': .8, 'knight': .5, 'brawler': .45, 'mage': .55, 'shadow': .5, 'ranger': .42, 'mage_hat': .5, 'shadow_hat': .5}
for m in objs:
    if m.name not in ('lashes', 'hair_brow', 'hair_brow_bold'): thin(m, KEEP.get(m.name, .7))
built = {m.name: m.build(ao=0, rig=rig) for m in objs}
