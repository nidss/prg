"""The skeleton every person shares, the head with its face, and the hair styles.

Two heads and a bit tall: a big round head, short thick limbs. Hair, plain clothes, cloak and irises are painted
light, because the game multiplies them with the colours somebody picked.
"""
from sculpt import *

reset()
X = lambda s, p: (p[0] * s, p[1], p[2])
SIDES = ((1, 'L'), (-1, 'R'))
SHOULDER, ELBOW, WRIST, KNUCKLE = (.175, 0, .775), (.262, 0, .635), (.318, -.02, .505), (.335, -.03, .42)
HIPS, KNEES, ANKLES = (.1, 0, .42), (.128, 0, .235), (.145, .01, .07)
B = {'root': ((0, 0, 0), (0, 0, .2), None), 'hips': ((0, 0, .42), (0, 0, .55), 'root'), 'spine': ((0, 0, .55), (0, 0, .82), 'hips'),
     'head': ((0, 0, .87), (0, 0, 1.5), 'spine'), 'cape': ((0, .13, .8), (0, .22, .35), 'spine')}
for s, n in SIDES:
    B[f'arm{n}'] = (X(s, SHOULDER), X(s, ELBOW), 'spine'); B[f'fore{n}'] = (X(s, ELBOW), X(s, WRIST), f'arm{n}'); B[f'hand{n}'] = (X(s, WRIST), X(s, KNUCKLE), f'fore{n}')
    B[f'leg{n}'] = (X(s, HIPS), X(s, KNEES), 'hips'); B[f'shin{n}'] = (X(s, KNEES), X(s, ANKLES), f'leg{n}'); B[f'foot{n}'] = (X(s, ANKLES), X(s, (.15, -.15, .03)), f'shin{n}')
rig = skeleton('hero', B)

SKIN, SKIN2 = shiny(.12, '#ffd9bd', '#f4b99a')
GO, GO2 = shiny(.85, '#f0b43c', '#c98324')
objs = []
def part(name): m = Model(name); objs.append(m); return m

C = Vector((0, 0, 1.2))
def skull(d):
    """Surface of the head in a direction: wide low cheeks, a soft small chin, a flat front."""
    x, y, z = d; low = max(0, -z)
    w = 1 + .1 * math.exp(-((z + .4) / .32) ** 2) - .42 * low ** 2.6
    return Vector((.352 * x * w, (.335 if y > 0 else .318) * y * (1 - .13 * low ** 2.2), .335 * z * (1 if z > 0 else .96)))
def way(az, el): a, e = math.radians(az), math.radians(el); return Vector((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))   # 0 is the front, 90 their left

# --- the head ---------------------------------------------------------------------------------------
skin = m = part('skin')
def blush(p):
    c = rgb(SKIN)
    for s in (1, -1): c = c + (rgb('#ff8e7c') - c) * max(0, 1 - math.hypot((p.x - s * .222) / .095, (p.z - 1.045) / .055)) ** .8 * .6 * (p.y < 0)
    return c + (rgb('#f3b596') - c) * min(1, max(0, (.93 - p.z) / .06)) * .5
J, I = 44, 24
grid = [[(lambda p: vert(m, p, blush(p), 'head', shine=.12))(C + skull(way(j * 360 / J, -90 + (i + 1) * 180 / (I + 1)))) for j in range(J)] for i in range(I)]; ends = [vert(m, C + skull(Vector((0, 0, z))), SKIN, 'head') for z in (-1, 1)]
for a, b in zip(grid, grid[1:]):
    for j in range(J): face(m, (a[j], a[(j + 1) % J], b[(j + 1) % J], b[j]))
for j in range(J): face(m, (ends[0], grid[0][(j + 1) % J], grid[0][j])); face(m, (ends[1], grid[-1][j], grid[-1][(j + 1) % J]))
m.bm.normal_update(); tree = BVHTree.FromBMesh(m.bm)

def on(u, z, off):
    """A point drawn on the face at u across and z up, lifted off the skin."""
    a = u / .33; d = Vector((sin(a), -cos(a), 0)); h = tree.ray_cast(d * 1.2 + Vector((0, 0, z)), -d); return h[0] + h[1] * off
def draw(m, rows, off, shine=0.):
    vs = [[vert(m, on(*p, off), c, 'head', shine=shine) for p, c in r] for r in rows]
    for a, b in zip(vs, vs[1:]):
        for i in range(len(a) - 1):
            f = face(m, (a[i], a[i + 1], b[i + 1], b[i]))
            if f:
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - C) < 0: f.normal_flip()
def oval(m, u, z, w, h, off, col, pw=2., n=28, rings=5, shine=0.):
    """col is a colour or a function of the place in it, both from -1 to 1."""
    f = col if callable(col) else lambda x, y: col
    def pt(k, i): a = i * math.tau / n; x, y = cos(a), sin(a); x, y = math.copysign(abs(x) ** (2 / pw), x), math.copysign(abs(y) ** (2 / pw), y); return ((u + x * w * k, z + y * h * k), f(x * k, y * k))
    draw(m, [[pt(k / rings if k else .02, i) for i in range(n + 1)] for k in range(rings + 1)], off, shine)
def stroke(m, pts, off, color, sub=3):
    """pts: (across, up, thickness), as one brush line."""
    D = spline(pts, sub); draw(m, [[((u, z + t / 2), color) for u, z, t in D], [((u, z - t / 2), color) for u, z, t in D]], off)
def spark(m, u, z, w, h, off, c='#ffffff'):
    draw(m, [[((u + cos(a) * w * r, z + sin(a) * h * r), c) for i in range(17) for a, r in [(i * math.tau / 16, k * (1 if i % 4 == 0 else .42 if i % 2 == 0 else .55))]] for k in (.02, 1)], off)
def blend(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * min(1, max(0, t)))

EZ, LASH = 1.142, '#2a1716'
iris, lash = part('iris'), part('lashes')
for s in (1, -1):
    u = s * .157
    oval(skin, u, EZ, .098, .094, .003, lambda x, y: blend('#ffffff', '#c9b7c0', (y - .3) * 1.7), 2.5)
    def eye(x, y): r = math.hypot(x, y); return blend(blend('#ffffff', '#4a4454', (y + .45) * .95), '#2c2632', (r - .8) * 6)
    oval(iris, u - s * .012, EZ - .003, .068, .083, .0055, eye, 2.15, rings=9, shine=.0)
    oval(skin, u - s * .012, EZ + .008, .034, .048, .0075, '#1a1016', 2.1, rings=2)
    spark(skin, u - s * .012 - .004, EZ + .04, .025, .03, .0105); oval(skin, u - s * .012 + .026, EZ - .04, .011, .0125, .0105, '#ffffff', 2, 12, 1)
    top = [(-.102, .03, .006), (-.09, .063, .015), (-.055, .09, .024), (0, .102, .029), (.052, .094, .032), (.09, .068, .033), (.112, .036, .022), (.128, .03, .003)]
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in top], .009, LASH)
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in ((-.05, -.088, .002), (.0, -.097, .005), (.05, -.088, .007), (.085, -.056, .003))], .006, '#8a4c40')
    stroke(skin, [(u + s * a, EZ + b, t) for a, b, t in ((-.05, .124, .002), (.01, .136, .005), (.06, .126, .005), (.095, .1, .002))], .004, '#e2a184')
    for a, b, c, d in ((.095, .066, .15, .088), (.112, .045, .163, .05), (.07, .088, .118, .12)): stroke(lash, [(u + s * a, EZ + b, .02), (u + s * (a * .4 + c * .6), EZ + b * .55 + d * .4, .013), (u + s * c, EZ + d, .002)], .0095, LASH)
stroke(skin, [(x, .989 + abs(x) ** 1.7 * 1.5, .0095 - abs(x) * .12) for x in (-.06, -.04, -.02, 0, .02, .04, .06)], .004, '#9c3f37')
oval(skin, 0, 1.062, .017, .009, .006, '#f2a98c', 2, 12, 2)
for s in (1, -1):   # ears
    ball(m, (s * .372, .035, 1.055), .088, SKIN, 'head', (.42, .72, 1), 14, (0, s * 12, s * -18)); ball(m, (s * .392, .018, 1.055), .058, SKIN2, 'head', (.36, .62, 1), 10, (0, s * 12, s * -22))
loft(m, [((0, .015, .78), (.085, .075), SKIN, 'spine'), ((0, .015, .84), (.078, .07), SKIN, 'spine'), ((0, .015, .93), (.08, .075), SKIN, 'head')], 12, 2)
for name, rows in (('hair_brow', ((.085, 1.292, .008), (.12, 1.307, .017), (.175, 1.315, .017), (.225, 1.303, .01), (.245, 1.292, .003))), ('hair_brow_bold', ((.058, 1.262, .02), (.09, 1.281, .036), (.15, 1.312, .036), (.215, 1.327, .022), (.25, 1.322, .003)))):
    m = part(name)
    for s in (1, -1): stroke(m, [(s * a, z, t) for a, z, t in rows], .011, '#c9c0c0')

# --- hair -----------------------------------------------------------------------------------------------
def ramp(az, *ks): return float(np.interp(abs(az), [k[0] for k in ks], [k[1] for k in ks]))
def slerp(a, b, t): w = math.acos(max(-1, min(1, a.dot(b)))); return a if w < 1e-4 else (a * sin((1 - t) * w) + b * sin(t * w)) / sin(w)
def cap(m, low, off, cols=30, rows=9, lines=.1, k=.8, seed=2):
    """The mass of hair under the locks: low(az) is how far down it comes, off(az, t) how far it stands off the skull."""
    rng = np.random.default_rng(seed); g = []; st = rng.uniform(-1, 1, cols)
    for i in range(rows + 1):
        t = i / rows; g.append([C + skull(way(a, 88 + (low(a) - 88) * t)) * (1 + off(a, t)) for j in range(cols) for a in [(j * 360 / cols + 180) % 360 - 180]])
    vs = [[vert(m, p, '#ffffff', 'head', k * (1 + lines * st[j]) * (1 - .22 * (i / rows) ** 2), .42) for j, p in enumerate(r)] for i, r in enumerate(g)]
    hid = [vert(m, C + (p - C) * .84, '#ffffff', 'head', .45, .2) for p in g[-1]]; mid = vert(m, C + skull(Vector((0, 0, 1))) * (1 + off(0, 0)), '#ffffff', 'head', k, .42)
    for a, b in zip(vs, vs[1:] + [hid]):
        for j in range(cols): q = (j + 1) % cols; face(m, (a[j], b[j], b[q], a[q]))
    for j in range(cols): face(m, (vs[0][j], vs[0][(j + 1) % cols], mid))
def hug(az, el, off, w, h): p = C + skull(way(az, el)) * (1 + off); return (*p, w, h)
def tuft(m, a, b, w, h, off=(.2, .3, .3), tip=None, k=1., n=7, sub=4, top=.55, curl=0, **kw):
    """A lock from direction a to b (azimuth, elevation), then out to tip: (azimuth, elevation, how far off). curl turns the end up."""
    A, E = way(*a), way(*b); pts = []
    for t, q, r in ((0, top, .7), (.35, 1, 1), (.72, .92, .9)): d = slerp(A, E, t); o = np.interp(t, (0, .4, .8), off); pts.append((*(C + skull(d) * (1 + o)), w * q, h * r))
    if tip and curl:
        T = way(*tip[:2]); o = off[2]; lo = slerp(E, T, .45); lo.z -= .05 * curl; pts.append((*(C + skull(E) * (1 + o)), w * .74, h * .72)); pts.append((*(C + skull(lo) * (1 + o + (tip[2] - o) * .6)), w * .4, h * .45)); pts.append((*(C + skull(T) * (1 + tip[2]) + Vector((0, 0, .035 * curl))), .003, .003))
    elif tip: d = E; o = off[2]; pts.append((*(C + skull(slerp(A, E, .96)) * (1 + o * 1.02)), w * .55, h * .6)); T = way(*tip[:2]); pts.append((*(C + skull(T) * (1 + tip[2])), .004, .004))
    else: pts.append((*(C + skull(E) * (1 + off[2] * .85)), .004, .004))
    lock(m, pts, C, k, n, sub, **kw)

# Fluffy and layered, every end flicks outward
m = part('hair_short')
cap(m, lambda a: ramp(a, (0, 40), (40, 32), (62, 14), (95, 4), (120, -28), (180, -44)), lambda a, t: .26 + .06 * sin(t * pi) - .1 * t ** 3)
for a, e, tp, w in ((180, -46, (188, -58, .3), .12), (152, -46, (146, -60, .34), .12), (-152, -46, (-144, -60, .34), .12), (128, -36, (116, -46, .42), .11), (-128, -36, (-116, -46, .42), .11), (106, -20, (92, -28, .42), .09), (-106, -20, (-92, -28, .42), .09)): tuft(m, (a, 30), (a, e), w * 1.1, .07, (.28, .36, .26), tp, .86, curl=.6)
for a, b, tp, w in (((178, 62), (172, -14), (150, -22, .6), .16), ((150, 62), (130, -10), (106, -14, .74), .15), ((-150, 62), (-130, -10), (-106, -14, .74), .15), ((-172, 62), (-160, -14), (-140, -24, .66), .15), ((120, 60), (98, 4), (80, 2, .74), .13), ((-120, 60), (-98, 4), (-78, 2, .78), .13)): tuft(m, a, b, w * 1.1, .085, (.3, .46, .45), tp, .95, curl=1)
for s in (1, -1): tuft(m, (s * 74, 50), (s * 70, 0), .1, .06, (.28, .36, .3), (s * 58, -18, .28), .97)
for a, b, w, tp in (((170, 80), (182, 12), .2, (204, -2, .62)), ((-160, 80), (-150, 26), .17, (-128, 14, .82)), ((140, 80), (146, 26), .17, (124, 14, .82)), ((90, 80), (112, 32), .16, (90, 22, .86)), ((-90, 80), (-112, 32), .16, (-88, 22, .9)), ((50, 80), (82, 34), .16, (74, 14, .72)), ((-50, 80), (-84, 34), .16, (-76, 14, .76)), ((-60, 84), (-96, 52), .13, (-84, 46, .86)), ((60, 84), (92, 52), .12, (80, 46, .8))): tuft(m, a, b, w * 1.1, .085, (.34, .52, .52), tp, 1., curl=1)
for a, b, w, tp in (((30, 80), (-36, 24), .145, (-52, 4, .3)), ((20, 80), (-14, 27), .15, (-20, 9, .2)), ((24, 80), (16, 28), .125, (22, 9, .2)), ((34, 78), (42, 25), .145, (55, 3, .3)), ((-20, 80), (-60, 20), .135, (-76, 4, .5)), ((60, 76), (66, 16), .11, (80, 0, .52))): tuft(m, a, b, w, .062, (.32, .39, .29), tp, 1.03, curl=.5 if abs(tp[0]) > 60 else 0)
for s in (1, -1): tuft(m, (s * 64, 34), (s * 62, -6), .062, .04, (.26, .26, .16), (s * 52, -22, .12), .95)
lock(m, [(.0, .03, 1.66, .035, .03), (-.045, .03, 1.76, .05, .04), (-.03, .02, 1.86, .06, .05), (.06, .0, 1.905, .05, .04), (.15, -.02, 1.87, .026, .022), (.2, -.03, 1.8, .004, .004)], Vector((.08, .02, 1.78)), 1.04, 8, 4)

# Spiky, tied up in a knot that bursts open
m = part('hair_knot')
cap(m, lambda a: ramp(a, (0, 40), (40, 30), (62, 12), (95, 4), (120, -30), (180, -46)), lambda a, t: .2 + .1 * sin(t * pi) - .06 * t ** 3)
for a in (180, 156, 132, 110, -156, -132, -110): tuft(m, (a * .98, 70), (a, -34 if abs(a) > 120 else -14), .125, .06, (.2, .36, .24), (a * .985, -54 if abs(a) > 120 else -30, .16), .92, top=.4)
for s in (1, -1):
    for a, b, w, tp in (((s * 40, 72), (s * 78, 22), .14, (s * 90, 8, .5)), ((s * 60, 66), (s * 94, 2), .12, (s * 96, -12, .5)), ((s * 34, 76), (s * 68, 42), .11, (s * 80, 40, .66)), ((s * 56, 40), (s * 60, 0), .075, (s * 54, -18, .16))): tuft(m, a, b, w, .07, (.22, .36, .33), tp, .98, curl=1 if tp[2] > .45 else 0)
for a, b, w, tp in (((-6, 80), (12, 24), .12, (16, 4, .18)), ((-8, 80), (-20, 26), .12, (-14, 12, .2)), ((-14, 78), (-44, 22), .12, (-52, 4, .28)), ((10, 80), (40, 24), .12, (54, 6, .28))): tuft(m, a, b, w * 1.18, .06, (.22, .32, .25), tp, 1.04)
tuft(m, (-20, 84), (-28, 58), .06, .05, (.3, .34, .42), (-40, 62, .62), 1.05)
m = part('tie_knot')
K = Vector((0, .17, 1.63)); up = Vector((0, .42, .9)).normalized(); sx = Vector((1, 0, 0)); sy = up.cross(sx)
for r0, z, rr in ((.1, -.02, .034), (.098, .03, .03)): pipe(m, [K + up * z + (sx * cos(a) + sy * sin(a)) * r0 for a in np.linspace(0, math.tau, 16, endpoint=False)], rr, '#d8261f', 'head', True, 7)
m = next(q for q in objs if q.name == 'hair_knot')
for i, (a, l, h, w) in enumerate([(0, .3, .24, .13), (42, .31, .22, .12), (88, .3, .2, .115), (135, .22, .2, .11), (180, .14, .22, .1), (225, .22, .2, .11), (272, .3, .2, .115), (318, .31, .22, .12), (20, .2, .33, .11), (340, .2, .33, .11), (100, .16, .3, .1), (260, .16, .3, .1)]):
    q = math.radians(a); o = Vector((sin(q) * 1.05, cos(q) * .9 + .32, 0)); p = K + up * .03
    lock(m, [(*(p + o * .05), w * .6, .045), (*(p + o * l * .38 + Vector((0, 0, h * .62))), w * 1.1, .07), (*(p + o * l * .8 + Vector((0, 0, h * .96))), w * 1.15, .07), (*(p + o * l * 1.2 + Vector((0, 0, h * .7))), w * .74, .05), (*(p + o * l * 1.36 + Vector((0, 0, h * .18 - .03 * (i % 3)))), .003, .003)], p + Vector((0, .05, -.12)), 1. - .05 * (i % 2), 8, 4)

# A round bob whose ends turn in, with a few that do not listen
def bob(m, top=True):
    lift = (lambda a, t: .24 + .16 * sin(min(1, t * 1.15) * pi * .55) - (0 if top else .12 * (1 - t) ** .5))
    cap(m, lambda a: ramp(a, (0, 40), (40, 30), (58, 4), (80, -30), (180, -50)), lift, k=.78)
    ro = lambda a, z: Vector((sin(math.radians(a)) * .47, -cos(math.radians(a)) * .44 + .03, z))
    for a in (180, 154, 128, 104, 82, -154, -128, -104, -82):
        f = 1 if a % 4 else .96; p, q, r = ro(a, 1.22) * f, ro(a, 1.0) * f * 1.06, ro(a, .9) * .93; p.z, q.z, r.z = 1.22, 1.02, .9 + .012 * (a % 5); st = [hug(a, 82, .28, .09, .035), hug(a, 52, .38, .15, .05)] if top else [hug(a, 56, .2, .06, .05)]
        lock(m, [*st, (*p, .15, .05), (*q, .15, .06), (*r, .09, .045), (r.x * .82, r.y * .82, r.z - .015, .004, .004)], C, .93, 8, 4)
    for s in (1, -1):
        lock(m, [hug(s * 46, 58, .24, .07, .05), hug(s * 62, 20, .34, .1, .06), (s * .4, -.17, 1.08, .085, .055), (s * .345, -.2, .96, .055, .04), (s * .26, -.21, .925, .004, .004)], C, 1., 8, 4)
        lock(m, [hug(s * 60, 30, .3, .06, .05), (s * .47, -.12, 1.16, .07, .05), (s * .5, -.1, 1.03, .045, .035), (s * .58, -.11, 1.02, .02, .02), (s * .6, -.12, 1.07, .004, .004)], C, .97, 7, 4)
    for a, b, w, tp in (((18, 78), (4, 26), .11, (0, 13, .2)), ((16, 78), (-22, 26), .125, (-28, 12, .22)), ((8, 78), (-46, 20), .115, (-58, -4, .26)), ((24, 78), (30, 26), .12, (34, 13, .22)), ((30, 76), (52, 18), .11, (60, -6, .26))): tuft(m, a if top else (a[0], 58), b, w, .055, (.25 if top else .16, .33 if top else .24, .25), tp, 1.03)
bob(part('hair_bob')); m = part('hair_hat'); bob(m, False)
HATF = Matrix.Rotation(math.radians(-13), 3, 'X') @ Matrix.Rotation(math.radians(5), 3, 'Y'); HATO = Vector((0, .05, 1.4))
for v in m.bm.verts:   # nothing may stand out of the hat
    p = HATF.inverted() @ (v.co - HATO); r = math.hypot(p.x, p.y); lim = float(np.interp(p.z, (-.12, -.03, .1, .3), (.6, .37, .34, .2)))
    if p.z > -.12 and r > lim: v.co = HATO + HATF @ Vector((p.x * lim / r, p.y * lim / r, p.z))

# Straight and long, parted in the middle
m = part('hair_long')
cap(m, lambda a: ramp(a, (0, 44), (40, 30), (58, 4), (80, -28), (180, -46)), lambda a, t: .2 + .12 * sin(min(1, t * 1.2) * pi * .55))
for x, y, z in ((-.34, .16, .62), (-.2, .3, .5), (-.02, .35, .44), (.17, .31, .49), (.33, .18, .6)): lock(m, [hug(math.degrees(math.atan2(x, -y - .12)), 60, .2, .06, .05), (x * 1.12, y + .1, 1.25, .135, .08), (x * 1.16, y + .08, .95, .14, .08), (x * 1.06, y + .02, .72, .11, .06), (x * .9, y - .04, z, .004, .004)], Vector((0, -.1, .9)), .94, 9, 5)
for s in (1, -1):
    lock(m, [hug(s * 70, 62, .22, .06, .05), (s * .44, -.02, 1.2, .1, .06), (s * .43, -.06, .95, .095, .055), (s * .37, -.09, .74, .06, .04), (s * .3, -.1, .6, .004, .004)], Vector((0, 0, 1)), .98, 8, 5)
    lock(m, [hug(s * 92, 76, .22, .07, .05), (s * .43, .06, 1.34, .12, .06), (s * .475, .06, 1.1, .115, .06), (s * .44, .02, .84, .08, .05), (s * .37, -.01, .66, .004, .004)], Vector((0, 0, 1)), .95, 8, 5); lock(m, [hug(s * 60, 78, .24, .07, .05), hug(s * 72, 36, .34, .12, .055), hug(s * 72, 2, .32, .09, .05), (s * .37, -.16, .98, .055, .035), (s * .32, -.17, .84, .004, .004)], C, 1., 8, 5)
    for b, w, tp in (((s * 26, 28), .15, (s * 42, 2, .24)), ((s * 46, 20), .13, (s * 58, -18, .22))): tuft(m, (s * 4, 80), b, w, .055, (.22, .32, .27), tp, 1.03)
tuft(m, (-4, 80), (9, 32), .085, .045, (.23, .32, .25), (5, 14, .2), 1.)

# Swept up into a long wavy tail
m = part('hair_tail')
cap(m, lambda a: ramp(a, (0, 40), (40, 30), (62, 12), (95, 6), (125, -32), (180, -48)), lambda a, t: .17 + .1 * sin(t * pi) - .05 * t ** 3)
for a in (180, 158, 136, 114, -158, -136, -114): tuft(m, (a, 58), (a, -32 if abs(a) > 120 else -8), .11, .04, (.2, .31, .22), (a * .98, -48 if abs(a) > 120 else -16, .1), .93, top=.5)
for a, b, w, tp in (((30, 78), (-8, 32), .13, (-16, 14, .2)), ((26, 78), (-34, 28), .14, (-50, 6, .26)), ((14, 80), (-60, 22), .13, (-82, 2, .5)), ((34, 78), (24, 30), .11, (24, 14, .2)), ((36, 78), (50, 26), .14, (64, 6, .3)), ((44, 74), (70, 22), .11, (86, 6, .52))): tuft(m, a, b, w * 1.15, .055, (.2, .31, .26), tp, 1.04, curl=.8 if tp[2] > .45 else 0)
for s in (1, -1): lock(m, [hug(s * 60, 24, .24, .05, .035), (s * .36, -.2, 1.06, .055, .035), (s * .33, -.225, .95, .04, .03), (s * .37, -.23, .86, .022, .018), (s * .33, -.23, .8, .004, .004)], C, .98, 7, 5)
m = part('tie_tail')
Q = Vector((0, .2, 1.62)); dn = Vector((0, .7, .72)).normalized(); sy = dn.cross(sx)
for z, rr, c in ((0, .034, GO), (.035, .022, GO2)): pipe(m, [Q + dn * z + (sx * cos(a) + sy * sin(a)) * .095 for a in np.linspace(0, math.tau, 18, endpoint=False)], rr, c, 'head', True, 8)
for i, (x, y, w, z, ph) in enumerate(((0, .2, .13, .7, 0), (-.13, .16, .12, .8, 1.2), (.13, .15, .12, .86, 4), (-.07, .06, .11, .9, 3), (.08, .05, .1, .78, .6), (-.02, .27, .11, .96, 2.2))):
    b = lambda t: .085 * sin(t * 2.1 + ph) * min(1, t); H = next(q for q in objs if q.name == 'hair_tail'); lock(H, [(x * .2, .25, 1.66, .05, .05), (x * .55, .32 + y * .35, 1.8, w * .75, .08), (x * .95, .42 + y * .8, 1.81 - .02 * (i % 3), w, .1), (x * 1.25 + b(1) * .5, .5 + y, 1.62, w * 1.12, .1), (x * 1.4 + b(2), .44 + y, 1.4, w * 1.05, .09), (x * 1.5 + b(3), .38 + y * 1.1, 1.18, w * 1.05, .085), (x * 1.5 + b(4), .4 + y, .99, w * .85, .07), (x * 1.6 + b(4.7), .38 + y, z + .1, w * .62, .05), (x * 1.8 + b(5.2), .43 + y, z + .015, w * .32, .026), (x * 2 + b(5.6), .51 + y, z + .01, .003, .003)], Vector((0, .3, 1.3)), 1. - .04 * (i % 2), 8, 4)
for s in (1, -1):   # the bow
    p = Q + dn * .02 + Vector((s * .1, .02, .02)); lock(m, [(*p, .02, .02), (*(p + Vector((s * .08, .02, .05))), .06, .025), (*(p + Vector((s * .15, .04, .04))), .055, .02), (*(p + Vector((s * .18, .05, .03))), .035, .012)], C, 1., 8, 3, c='#3f7a35')
    lock(m, [(*p, .02, .015), (*(p + Vector((s * .06, .06, -.1))), .035, .012), (*(p + Vector((s * .09, .09, -.23))), .045, .01), (*(p + Vector((s * .08, .1, -.27))), .02, .006)], C, .9, 6, 3, c='#3f7a35')

# What shows under a hood
m = part('hair_hood')
cap(m, lambda a: ramp(a, (0, 40), (40, 30), (62, 6), (90, -10), (180, -20)), lambda a, t: .14 + .06 * t * (abs(a) < 90))
for a, b, w, tp in (((-10, 74), (8, 26), .115, (4, 6, .2)), ((-10, 74), (-24, 26), .12, (-32, 8, .24)), ((6, 74), (32, 26), .12, (44, 8, .26)), ((-24, 70), (-52, 22), .13, (-76, 6, .6)), ((24, 70), (56, 22), .12, (78, 8, .62))): tuft(m, a, b, w * 1.1, .055, (.16, .28, .26), tp, 1.03, curl=.7 if abs(tp[0]) > 60 else 0)
for s in (1, -1):
    tuft(m, (s * 50, 50), (s * 64, 2), .085, .05, (.16, .28, .28), (s * 80, -10, .54), .97)
    for a, z, w in ((62, .9, .075), (74, .93, .07)): lock(m, [hug(s * a, 30, .2, .05, .04), hug(s * a, -4, .3, w, .05), hug(s * (a - 2), -34, .28, w * .8, .045), hug(s * (a - 12), -56, .22, .004, .004)], C, .95, 7, 4)
