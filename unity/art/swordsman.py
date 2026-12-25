"""The swordsman of the Unity version: two and a half heads tall and sturdy, a big round head with chunky hair,
in real cloth, leather and steel."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from form import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT, ONLY = (ARGS + [None, None])[:2]
reset(); SIDES = ((1, 'L'), (-1, 'R')); X = lambda s, p: V((p[0] * s, p[1], p[2])); rng = np.random.default_rng(7)
SH, EL, WR = V((.116, .004, .662)), V((.184, .008, .546)), V((.236, -.016, .432)); HIP, KN, AN = V((.066, 0, .36)), V((.073, -.006, .215)), V((.079, .010, .065))
B = {'root': ((0, 0, 0), (0, 0, .1), None), 'hips': ((0, 0, .37), (0, 0, .46), 'root'), 'spine': ((0, 0, .46), (0, .004, .56), 'hips'), 'chest': ((0, .004, .56), (0, .006, .70), 'spine'), 'neck': ((0, .006, .70), (0, .006, .77), 'chest'), 'head': ((0, .006, .77), (0, .006, 1.2), 'neck'), 'scarf': ((0, .1, .69), (.03, .16, .42), 'chest')}
HD = (WR - EL).normalized(); PALM = WR + HD * .055; GA, GQ = .043, -.0220   # where a grip passes through the fist: along the hand, and under it
for s, n in SIDES:
    B |= {f'shoulder{n}': (X(s, (.03, .006, .664)), X(s, SH), 'chest'), f'arm{n}': (X(s, SH), X(s, EL), f'shoulder{n}'), f'fore{n}': (X(s, EL), X(s, WR), f'arm{n}'), f'hand{n}': (X(s, WR), X(s, PALM), f'fore{n}'), f'leg{n}': (X(s, HIP), X(s, KN), 'hips'), f'shin{n}': (X(s, KN), X(s, AN), f'leg{n}'), f'foot{n}': (X(s, AN), X(s, (.084, -.1, .025)), f'shin{n}')}

# --- materials ------------------------------------------------------------------------------------------
SKIN = skin(); HAIR = hair('hair', '#c98f3c', '#dfa850', '#efc676'); BLUE = cloth('tunic', '#2f4f88', thread=1000, worn=.12); LINEN = cloth('linen', '#e9e0cf', dark=.35, thread=1300, weave=.25); RED = cloth('scarf', '#b3282c', thread=520, weave=.7, sheen=.5); CREAM = cloth('trousers', '#cdbb9a', thread=1100, weave=.3)
TAN, BROWN, SOLE = leather('leather_tan', '#8c5a32'), leather('leather', '#5b3620'), leather('sole', '#2e221b', .75); STEEL, GOLD, BLADE = metal('steel', '#c3cad3', .3), metal('gold', '#d9a441', .27, '#3a2410'), metal('blade', '#e6ebf2', .32, '#6b7480', .15); THREAD = cloth('goldthread', '#c9963a', thread=700, weave=.8, sheen=.6); EYE = plain('eye', .12, 1.); DARK = plain('dark', .6); GEM = plain('gem', .08, 1.)
PARTS = []
def part(ob, *bones, power=5): PARTS.append((ob, bones, power)); return ob

# --- head ----------------------------------------------------------------------------------------------
HC = V((0, .006, .985)); EX, EZ, ER, HW = .084, .938, .085, .0415; TURN = V((.27, -.963, 0)); EC = V((EX, -.1745, EZ)) - TURN * ER   # the eyeballs are wide and face a little outward, as the face does there
def lid_up(x): t = np.clip(np.abs(x) / HW, 0, 1); return .0438 * (1 - t ** 2.3) ** .62 + .002 * x / HW
def lid_lo(x): t = np.clip(np.abs(x) / HW, 0, 1); return -.0395 * (1 - t ** 2.3) ** .62 + .002 * x / HW
def ball_y(x, z, R=ER): return EC.y - math.sqrt(max(1e-6, R * R - (x + EX - EC.x) ** 2 - z * z))
c = Clay((-.25, -.25, .64), (.25, .22, 1.2), .0034)
c.add(c.ell(HC, (.204, .186, .196))); c.add(c.ell((0, -.010, .909), (.187, .170, .133)), .03); c.add(c.rod((0, .006, .66), .06, (0, .008, .82), .062), .03)
c.add(c.ell((0, -.184, .893), (.0185, .0195, .016)), .012)
for s in (1, -1):   # lids round the eyes
    x, z = (c.x - s * EX) * s, c.z - EZ; hole = np.maximum(np.maximum(z - lid_up(x), lid_lo(x) - z), np.abs(x) - HW); c.add(c.ell((s * EC.x, EC.y, EZ), ER + .0042), .02); c.cut(np.maximum(hole.astype(np.float32), c.y + .06), .004)
for s in (1, -1): c.add(c.ell((s * .212, .004, .914), (.026, .036, .047), (8, s * 8, s * -28)), .014); c.cut(c.ell((s * .236, -.016, .917), (.02, .022, .031), (8, s * 8, s * -28)), .012)
def tone(p, n):
    k = mix('#f0a878', '#f5b88c', (p.z - .8) / .25); x = abs(p.x); f = p.y < -.03
    k = mix(k, '#ee6d5c', .74 * math.exp(-((x - .124) / .04) ** 2 - ((p.z - .879) / .028) ** 2) * f); k = mix(k, '#ea8672', .75 * math.exp(-((x) / .02) ** 2 - ((p.z - .893) / .017) ** 2) * f)
    k = mix(k, '#e88a76', .35 * math.exp(-((x) / .022) ** 2 - ((p.z - .840) / .007) ** 2) * f)
    k = mix(k, '#ea8c74', .55 * (x > .2 and p.z < .97)); d = math.hypot((x - EX) / .046, (p.z - EZ) / .047); k = mix(k, '#c97b5f', .32 * math.exp(-((d - .86) / .14) ** 2) * f); return mix(k, '#d9987a', .5 * (p.z < .765))
head = c.build('head', SKIN, tone, 4); FACE = tree(head); part(head, 'head', 'neck', 'chest', power=4)
def on(x, z, off=0.): h = FACE.ray_cast(V((x, -.5, z)), V((0, 1, 0))); return h[0] + h[1] * off

MOUTH = [(-.0275, .8595, .0011), (-.018, .8535, .0021), (0, .8505, .0024), (.018, .8535, .0021), (.0275, .8595, .0011)]; b = cord('mouth', [on(x, z, .0002) for x, z, _ in MOUTH], [w for *_, w in MOUTH], DARK, n=10, sub=8, flat=.5, up=(0, -1, 0)); colour(b, lambda p, n: lin('#8e3b35')); part(b, 'head')
for s, n in SIDES:   # eyes
    g = []; C = V((s * EC.x, EC.y, EZ)); gaze = V((s * (EX - .0055 - EC.x), -1, 0)); gaze.y = -math.sqrt(ER ** 2 - gaze.x ** 2); gaze = gaze.normalized(); fx = gaze.cross(V((0, 0, 1))).normalized(); fz = fx.cross(gaze); st = rng.uniform(-1, 1, 96)
    for i in range(61):
        t = i / 60 * rad(75); g.append([C + (gaze * cos(t) + (fx * cos(a) + fz * sin(a)) * sin(t)) * ER for a in (j * tau / 96 for j in range(96))])
    def iris(v, u, R=.0345):
        r = sin(v * rad(75)) * ER; a = u * tau; up = sin(a); j = int(u * 96) % 96
        if r < .0185: return lin('#0c0a14')
        if r < R: q = (r - .0185) / (R - .0185); k = mix('#1b4596', '#57a9ee', .3 + .4 * q - .6 * up * (r / R)); k = k * (1 + .07 * st[j] * sin(q * pi)); return mix(k, '#122450', max(ease((q - .72) / .28), ease(1 - q * 5)))
        return mix('#f3eeec', '#a9a0aa', .75 * ease((up * r - .012) / .03))
    e = grid('eye' + n, g, EYE, True, cols=iris); fix(e); part(e, 'head')
    for x, z, r in ((-.0125, .0145, .0088), (.0125, -.0135, .0042)):
        P = [[V((s * EX - s * .0055 + x + cos(a) * r * k, 0, EZ + z + sin(a) * r * 1.12 * k)) for a in (j * tau / 24 for j in range(24))] for k in (1, .6, .01)]
        for w in P:
            for p in w: p.y = C.y - math.sqrt(ER ** 2 - (p.x - C.x) ** 2 - (p.z - C.z) ** 2) - .0008
        part(grid('glint', P, plain('glint', .3, emit=1.3), True), 'head')
    xs = np.linspace(-HW, HW + .001, 30); rows = []
    for q in (0, .35, .7, 1):   # lashes
        r = []
        for x in xs: t = (x + HW) / (2 * HW); z = float(lid_up(x)); L = ramp(t, (0, .002), (.3, .0055), (.7, .0075), (.9, .009), (1, .005)); r.append(V((s * (EX + x + q * L * ramp(t, (0, -.5), (.4, .0), (.75, .55), (1, 1))), ball_y(x, z, ER + .0052) - q * .003, EZ + z - .003 + q * L * ramp(t, (0, .4), (.5, 1), (.9, .7), (1, .3)))))
        for p in r: p.y = min(p.y, on(p.x, p.z)[1] - .0012 - q * .002)
        rows.append(r)
    part(grid('lash', rows, DARK, thick=.0022, cols=lambda v, u: lin('#33190f')), 'head')
    pts = [(.034, 1.0045, .0058), (.05, 1.013, .0102), (.075, 1.0195, .0105), (.1, 1.0165, .0092), (.124, 1.004, .0048)]; b = cord('brow', [on(s * x, z, .0012) for x, z, _ in pts], [w for *_, w in pts], HAIR, n=14, sub=6, flat=.55, up=(0, -1, 0)); colour(b, lambda p, n: np.ones(3) * .62); part(b, 'head')

# --- hair ----------------------------------------------------------------------------------------------
def way(az, el): a, e = rad(az), rad(el); return V((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
def skull(d, off): return HC + V((d.x * .206, d.y * .188, d.z * .198)) * (1 + off / .197)
def arc(a, b, t): w = math.acos(max(-1, min(1, a.dot(b)))); return a if w < 1e-4 else (a * sin((1 - t) * w) + b * sin(t * w)) / sin(w)
WH = way(150, 78); locks = []
c = Clay((-.26, -.26, .76), (.26, .26, 1.24), .006); c.add(c.ell(HC + V((0, .003, .004)), (.219, .202, .211))); az = np.abs(np.degrees(np.arctan2(c.x, -c.y))); c.cut((c.z - np.interp(az, (0, 45, 70, 102, 120, 145, 180), (1.115, 1.09, 1.02, .985, .925, .86, .835))).astype(np.float32), .02)
cap = c.build('cap', HAIR, lambda p, n: np.ones(3) * .72, 3); part(cap, 'head')
def strand(a, b, w, th, lift, tip, flick=0., root=None, seed=0, tint=1.):
    """From the whorl down to b = (azimuth, elevation); tip bends the end: (azimuth, elevation, off)."""
    A = way(*root) if root else arc(WH, way(*a), .22); E = way(*b); pts = []
    for t, k in ((0, .45), (.3, .9), (.62, 1.), (.9, .82)): pts.append((*skull(arc(A, E, t), lift * (.55 + .45 * sin(min(1, t * 1.25) * pi * .62)) + .006), w * k, th * (.7 + .5 * sin(t * pi))))
    T = way(*tip[:2]); pts.append((*skull(arc(E, T, .55), lift * .45 + tip[2] * .5), w * .5, th * .7)); pts.append((*skull(T, tip[2]), .0006, .0006)); locks.append(lock('lock', pts, HAIR, HC, tint=tint, seed=seed))
i = 0
def J(k): return float(rng.uniform(-k, k))
for a in np.arange(142, 222, 19.): q = a if a < 180 else a - 360; i += 1; strand((q, 40), (q + J(4), -30 + J(3)), .056, .022, .024, (q + J(10), -52 + J(4), .036 + abs(J(.014))), seed=i, tint=.9)
for a in np.arange(115, 250, 26.): q = a if a < 180 else a - 360; i += 1; sg = 1 if q > 0 else -1; strand((q, 45), (q + J(5), -6 + J(5)), .064, .028, .036, (q - sg * (10 if abs(q) > 125 else -8) + J(6), (-29 if abs(q) > 125 else -20) + J(4), .05 + abs(J(.014))), seed=i, tint=.97)
for a in np.arange(76, 300, 31.): q = a if a < 180 else a - 360; i += 1; sg = 1 if q > 0 else -1; strand((q, 55), (q + J(6), 26 + J(5)), .066, .03, .05, (q - sg * 14 + J(8), -1 + J(6), .07 + abs(J(.016))), seed=i, tint=1.02)
for s in (1, -1): i += 1; strand((s * 74, 30), (s * 72, 6), .034, .018, .026, (s * 64, -13, .01), seed=i, root=(s * 72, 55), tint=.96)
for r, a, e, tp, w in ((40, -64, 20, (-78, -6, .036), .05), (34, -46, 21, (-62, 2, .036), .056), (30, -24, 21, (-40, 9, .028), .056), (28, -4, 22, (-16, 11, .024), .052), (30, 18, 23, (31, 10, .028), .052), (38, 40, 22, (54, 5, .034), .056), (44, 60, 21, (75, -6, .036), .05)): i += 1; strand((a, 60), (a, e), w, .025, .046, tp, seed=i, root=(r, 70), tint=1.03 + J(.03))
for a, e, tp, w in ((-50, 48, (-74, 24, .078), .046), (-12, 52, (-34, 32, .08), .044), (32, 52, (54, 32, .08), .044), (66, 48, (90, 24, .078), .046)): i += 1; strand((a, 60), (a, e), w, .022, .064, tp, seed=i, root=(24, 80), tint=1.06)
locks.append(lock('lock', [(.012, .02, 1.185, .02, .015), (-.002, .018, 1.236, .027, .019), (-.034, .01, 1.272, .024, .017), (-.074, -.002, 1.272, .015, .011), (-.098, -.012, 1.25, .0006, .0006)], HAIR, (-.05, .01, 1.19), seed=99, tint=1.06))
part(join('hair', locks), 'head')

# --- clothes -------------------------------------------------------------------------------------------
def crease(a, t, amp, f=1., s=0.): return amp * (wob(cos(rad(a)) * 1.4 + s, sin(rad(a)) * 1.4, t * 5 * f, s=1.3) + .5 * wob(cos(rad(a)) * 3 + s, sin(rad(a)) * 3, t * 11 * f))
TOR = [(.742, .008, .066, .062), (.73, .008, .092, .078), (.70, .006, .122, .096), (.655, .002, .136, .11), (.59, 0, .134, .113), (.52, 0, .127, .108), (.475, 0, .125, .106), (.45, 0, .126, .107)]
def tuck(a, t): return crease(a, t, .012) + .013 * sin(t * 17 + 3.2 * wob(cos(rad(a)) * 1.5, sin(rad(a)) * 1.5, t * 2) + 2 * sin(rad(a))) * ease(t * 2.2) + .0045 * ease((t - .6) / .4) * sin(rad(a) * 9 + 2 * wob(cos(rad(a)), sin(rad(a)), 3)) + .003 * sin(t * 34 + 2.4 * cos(rad(a * 1.5))) * math.exp(-((t - .72) / .14) ** 2)
torso = tube('torso', [((0, y, z), rx, ry) for z, y, rx, ry in TOR], BLUE, 96, 8, tuck, .006); part(torso, 'hips', 'spine', 'chest', 'neck', 'shoulderL', 'shoulderR'); BODY = tree(torso)
def at(a, z, off=.0):
    """A place on the tunic at an angle from the front and a height."""
    d = V((sin(rad(a)), -cos(rad(a)), 0)); h = BODY.ray_cast(d * .5 + V((0, .002, z)), -d); return h[0] + d * off, d
def skirt(a, t): return ease(t * 1.4) * (.0165 * sin(rad(a) * 8 + 1.1 + 1.6 * wob(a * .012, 1.)) * t + .008 * wob(a * .05, t * 2, 5)) + .004 * wob(a * .1, t * 5)
SK = [((0, 0, .482), .121, .102), ((0, 0, .46), .132, .112), ((0, 0, .41), .159, .134), ((0, .002, .35), .18, .154), ((0, .004, .295), .194, .168)]
c = Clay((-.18, -.15, .24), (.18, .15, .5), .004); c.add(c.ell((0, .0, .42), (.114, .094, .07))); c.add(c.ell((0, .0, .355), (.09, .078, .045)), .04); part(c.build('seat', CREAM, None, 2), 'hips', 'legL', 'legR', power=3)
for k, (a0, a1) in enumerate(((5, 176), (184, 355))): sk = tube(f'skirt{k}', SK, BLUE, 80, 8, skirt, .006, a0, a1); part(sk, 'hips', 'legL', 'legR', power=3)
for k, (a0, a1) in enumerate(((5, 176), (184, 355))):   # gold hems
    D = curve([[*p, rx, ry] for p, rx, ry in SK], 8)
    def edge(a, i, o=.0075): d = D[i]; q = V((sin(rad(a)) * d[3], -cos(rad(a)) * d[4], 0)); f = q.normalized(); return V(d[:3]) + q + f * (skirt(a, i / (len(D) - 1)) + o), f
    I = len(D) - 1; line = [edge(a1, i) for i in range(2, I - 1, 3)] + [edge(a, I - 1) for a in np.linspace(a1, a0, 60)] + [edge(a0, i) for i in range(I - 2, 1, -3)]
    part(strap('hem', [p for p, _ in line], [n for _, n in line], .019, .0028, THREAD, 2), 'hips', 'legL', 'legR', power=3)
LEN = None   # how long the left hand's fingers are; the right hand's get the same length, however far that reaches round a grip
def length(P): return sum((q[0] - p[0]).length for p, q in zip(P, P[1:])) + P[-1][1]
def trim(P, l):
    """Shortens a finger to the length l, tip included."""
    o, run = [P[0]], 0
    for (p, u), (q, w) in zip(P, P[1:]):
        m = (q - p).length
        if run + m + w >= l: t = max(.05, (l - run - w) / m); return o + [(p + (q - p) * t, w)]
        o.append((q, w)); run += m
    return o
for s, n in SIDES:
    d = (EL - SH).normalized(); f = (WR - EL).normalized(); up = lambda t: SH + (EL - SH) * t; fo = lambda t: EL + (WR - EL) * t
    def rumple(a, t, s=s): return crease(a, t, .009, 1.4, s) + .0055 * sin(t * 46 + 2.2 * cos(rad(a) + .7)) * math.exp(-((t - .56) / .13) ** 2) + .004 * sin(t * 60 + 2 * sin(rad(a))) * math.exp(-((t - .87) / .08) ** 2) + .003 * sin(rad(a) * 11) * ease((t - .8) / .2)
    part(tube('sleeve' + n, [(X(s, p), r, r) for p, r in ((up(-.3), .046), (up(.02), .054), (up(.35), .055), (up(.7), .054), (up(1), .053), (fo(.12), .054), (fo(.24), .052), (fo(.36), .042), (fo(.48), .034))], LINEN, 56, 7, rumple, .004, x=(0, 1, 0)), 'chest', f'shoulder{n}', f'arm{n}', f'fore{n}')
    part(tube('bracer' + n, [(X(s, fo(t)), r, r * .95) for t, r in ((.3, .053), (.36, .0525), (.65, .0475), (.95, .0415), (1.0, .042))], TAN, 48, 6, lambda a, t: crease(a, t, .0016, 2), .005, x=(0, 1, 0)), f'fore{n}')
    for t, r in ((.315, .0555), (.995, .045)): q = [X(s, fo(t)) + (V((0, 1, 0)) * cos(a) + X(s, f).cross(V((0, 1, 0))) * sin(a)) * (r + .001) for a in np.linspace(0, tau, 17)[:-1]]; part(cord('welt', q, .0036, BROWN, True, 8), f'fore{n}')
    for t, r in ((.51, .0535), (.79, .048)):
        e2 = X(s, f).cross(V((0, 1, 0))); ring = [(V((0, 1, 0)) * cos(a) + e2 * sin(a)) for a in np.linspace(0, tau, 17)[:-1]]; part(strap('band', [X(s, fo(t)) + q * r for q in ring], ring, .013, .003, BROWN, 3, True), f'fore{n}')
        o = V((s * .72, -.55, .42)).normalized(); o = (o - X(s, f) * o.dot(X(s, f))).normalized(); y = X(s, f).cross(o); P = X(s, fo(t)) + o * (r + .0045); part(cord('buckle', [P + y * a * .0085 + X(s, f) * b * .0095 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0019, GOLD, True, 8, 3), f'fore{n}')

    # hands
    H = X(s, HD); side = V((0, -1, 0)); side = (side - H * side.dot(H)).normalized(); nor = H.cross(side) * s; W = X(s, WR); nor = nor if nor.x * s > 0 else -nor   # side: towards the thumb; nor: back of the hand
    c = Clay(W - V((.1, .1, .13)), W + V((.1, .1, .05)), .0015); K = lambda a, b, q: W + H * a + side * b + nor * q
    c.add(c.rod(W - H * .035, .033, K(.010, 0, 0), .029))
    for b in (-.0245, -.0085, .0085, .0245): c.add(c.rod(K(.012, b * .7, 0), .0185, K(.043, b, -.0005), .0132), .012)
    def digit(P, k):   # a chain of (point, radius), melted in itself but only creased against its neighbours
        if n == 'R': P = trim(P, LEN[len(DIG)])
        DIG.append(P); d = Clay.__new__(Clay); d.__dict__ = {**c.__dict__, 'd': np.full_like(c.d, 1.)}
        for (p, u), (q, w) in zip(P, P[1:]): d.add(d.rod(p, u, q, w), .003)
        c.add(d.d, k)
    DIG = []; fingers = ((.0262, .0110, .97), (.0088, .0113, 1.05), (-.0088, .0110, 1.), (-.0254, .0099, .85))
    if n == 'R':   # closed round the sword's grip, which runs along side through K(GA, 0, GQ)
        for b, w, l in fingers: digit([(K(GA + sin(rad(t)) * (.0102 + w) * m * l, b * (1 - .04 * i), GQ + cos(rad(t)) * (.0102 + w) * m), w * (1 - .025 * i)) for i, (t, m) in enumerate(((-6, 1.), (50, 1.13), (96, 1.05), (134, 1.05), (148 + 14 * l, 1.)))], .0008)
        thumb = [(K(.010, .016, -.008), .0165), (K(.015, .032, -.026), .0140), (K(.0255, .0355, -.0415), .0124), (K(.0345, .0340, -.0510), .0112)]
    else:   # at rest, half open
        for b, w, l in fingers:
            p, t, P = V((.043, b, -.0005)), 0, [(K(.043, b, -.0005), w * 1.04)]
            for i, (m, a) in enumerate(((.0240, 12 - b * 300), (.0180, 38 - b * 350), (.0140, 62 - b * 350))): p = p + V((cos(rad(a)), .10 * b / .0262, -sin(rad(a)))) * m * l; P.append((K(*p), w * (1 - .035 * i)))
            digit(P, .0008)
        thumb = [(K(.008, .018, -.006), .0165), (K(.021, .0335, -.015), .0140), (K(.034, .0390, -.0215), .0125), (K(.0425, .0375, -.0265), .0112)]
    digit(thumb, .006); LEN = LEN or [length(P) for P in DIG]; print('digits', n, [round(length(P) * 1000, 1) for P in DIG], '(thumb last)')
    part(c.build('hand' + n, SKIN, lambda p, q: mix('#f0a878', '#ea8068', .10 + .22 * ease(((p - W).dot(H) - .045) / .03)), 1), f'fore{n}', f'hand{n}', power=8)

    # shoulder plates
    U = V((s * .62, -.05, .78)).normalized(); O = X(s, SH) + V((s * .002, 0, -.008)); E1 = V((0, -1, 0)); E1 = (E1 - U * E1.dot(U)).normalized(); E2 = U.cross(E1); E2 = E2 if E2.x * s > 0 else -E2
    def plate(t0, t1, r0, r1, a0, a1, name, k=22):
        g = [[O + (U * cos(rad(t0 + (t1 - t0) * i / 12)) + (E2 * cos(rad(a)) + E1 * sin(rad(a))) * sin(rad(t0 + (t1 - t0) * i / 12)) * V((1, 1, 1)).length / 1.732) * (r0 + (r1 - r0) * (i / 12) ** 1.6 + .0035 * math.exp(-((i / 12 - .8) / .06) ** 2)) for a in np.linspace(a0, a1, 48)] for i in range(13)]
        o = grid(name, g, STEEL, abs(a1 - a0) >= 360, .0035); fix(o); part(o, f'shoulder{n}', f'arm{n}', power=2); e = g[-1]; part(cord('rim', e if abs(a1 - a0) < 360 else e[:-1], .0038, GOLD, abs(a1 - a0) >= 360, 8, 1), f'shoulder{n}', f'arm{n}', power=2); return g
    plate(1, 66, .074, .082, 0, 360, 'pauldron'); plate(58, 92, .075, .086, -92, 92, 'lame')
    for a in (-62, 0, 62): q = O + (U * cos(rad(50)) + (E2 * cos(rad(a)) + E1 * sin(rad(a))) * sin(rad(50))) * .0835; b = Clay(q - V((.009,) * 3), q + V((.009,) * 3), .0012); b.add(b.ell(q, .005)); part(b.build('rivet', GOLD, None, 1), f'shoulder{n}', f'arm{n}', power=2)

    # legs
    lg = lambda t: HIP + (KN - HIP) * t if t <= 1 else KN + (AN - KN) * (t - 1)
    def bag(a, t, s=s): return crease(a, t, .009, 1.3, s * 3) + .005 * sin(t * 44 + 2.4 * cos(rad(a) + 2.6)) * math.exp(-((t - .62) / .1) ** 2) + .005 * sin(t * 62 + 1.8 * sin(rad(a))) * math.exp(-((t - .86) / .07) ** 2)
    part(tube('trouser' + n, [(X(s, lg(t)), r, r * 1.05) for t, r in ((-.1, .066), (.2, .068), (.6, .066), (.95, .063), (1.1, .06), (1.25, .05))], CREAM, 60, 8, bag, .005), 'hips', f'leg{n}', f'shin{n}')
    part(tube('boot' + n, [(X(s, p), r, q) for p, r, q in (((.0745, -.003, .188), .061, .064), ((.076, 0, .165), .058, .062), ((.078, .005, .12), .054, .06), ((.079, .006, .085), .053, .062), ((.08, .004, .055), .052, .066))], BROWN, 56, 7, lambda a, t: crease(a, t, .003, 2, 7) + .003 * sin(t * 30 + 2 * cos(rad(a))) * math.exp(-((t - .6) / .14) ** 2), .006), f'shin{n}', f'foot{n}')
    part(tube('cuff' + n, [(X(s, (.0745, -.003, z)), r, r * 1.04) for z, r in ((.202, .064), (.196, .071), (.172, .0745), (.15, .0765))], TAN, 56, 6, lambda a, t: crease(a, t, .002, 1, 2) - .01 * t * math.exp(-(((a % 360) - 180) / 16) ** 2), .007), f'shin{n}')
    c = Clay((s * .085 - .09, -.17, -.005), (s * .085 + .09, .1, .13), .0032); fx = lambda x: s * (.083 + x)
    c.add(c.ell((fx(0), .024, .05), (.05, .052, .054))); c.add(c.ell((fx(.003), -.03, .052), (.053, .068, .046)), .05); c.add(c.ell((fx(.004), -.086, .042), (.058, .062, .042)), .05); c.add(c.rod((fx(-.004), .012, .085), .05, (fx(-.004), .006, .12), .05), .04); c.cut(c.ell((fx(0), 0, -.484), (.5, .9, .5)), .004)
    part(c.build('foot' + n, BROWN, None, 3), f'foot{n}', f'shin{n}')
    c = Clay((s * .085 - .09, -.17, -.004), (s * .085 + .09, .1, .05), .0028); o = np.minimum(np.minimum(c.ell((fx(.004), -.08, .02), (.0655, .072, .5)), c.ell((fx(0), .027, .02), (.055, .058, .5))), c.ell((fx(.002), -.025, .02), (.056, .095, .5))); c.add(np.maximum(np.maximum(o, c.z - .0245), -c.z).astype(np.float32)); part(c.build('sole' + n, SOLE, None, 2), f'foot{n}')
    ring = [V((sin(a), -cos(a), 0)) for a in np.linspace(0, tau, 21)[:-1]]; part(strap('anklet', [V((s * .0795 + q.x * .0585, .004 + q.y * .067, .098 + q.y * .01)) for q in ring], ring, .021, .004, TAN, 3, True), f'shin{n}', f'foot{n}'); o = V((s * .7, -.72, 0)); P = V((s * (.0795 + .0585 * .75), .004 - .067 * .72, .091)) + o * .001; part(cord('buckle', [P + V((-o.y * a, o.x * a, 0)) * .0125 + V((0, 0, b * .014)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .003, GOLD, True, 8, 3), f'shin{n}')

# belts, strap, star
Z0 = .468
ring = [at(a, Z0, .0025) for a in np.arange(0, 360, 12)]; part(strap('belt', [p for p, _ in ring], [n for _, n in ring], .036, .006, TAN, 3, True), 'hips', 'spine')
P = at(0, Z0, .0105)[0]; part(cord('buckle', [P + V((a * .025, 0, b * .024)) for a, b in ((-1, -.75), (-.75, -1), (.75, -1), (1, -.75), (1, .75), (.75, 1), (-.75, 1), (-1, .75))], .0044, GOLD, True, 10, 2), 'hips', 'spine'); part(cord('pin', [P + V((-.024, -.003, 0)), P + V((.0, -.006, 0)), P + V((.02, -.004, 0))], .0028, GOLD), 'hips', 'spine')
for a in (24, 34, 44, -34, -44): p = at(a, Z0, .0078)[0]; b = Clay(p - V((.007,) * 3), p + V((.007,) * 3), .001); b.add(b.ell(p, .0036)); part(b.build('stud', GOLD, None, 1), 'hips', 'spine')
pts = [(-40, .69), (-28, .662), (-10, .622), (8, .58), (26, .538), (44, .502)] + [(60, .482)]; back = [(142, .51), (160, .55), (180, .592), (200, .635), (216, .68)]
def over(q):
    t = np.linspace(0, len(q) - 1, 34); A, Z = (np.interp(t, range(len(q)), [p[i] for p in q]) for i in (0, 1)); C = V((0, .002, 0)); o = []
    R = [max(((at(a, z + dz)[0] - C) ).to_2d().length for dz in (-.014, 0, .014)) for a, z in zip(A, Z)]; R = [max(R[max(0, i - 3):i + 4]) for i in range(34)]; R = np.convolve(np.pad(R, 2, 'edge'), np.ones(5) / 5, 'valid')
    for a, z, k in zip(A, Z, R): d = V((sin(rad(a)), -cos(rad(a)), 0)); o.append((C + d * (float(k) + .003) + V((0, 0, float(z))), d))
    return o
for q in (pts, back): r = over(q); part(strap('strap', [p for p, _ in r], [n for _, n in r], .026, .004, BROWN, 2), 'spine', 'chest', 'hips')
def star(p, d, R, k=.42, deep=.3, mat=GOLD):
    y = -V(d).normalized(); x = y.cross(V((0, 0, 1))).normalized(); z = x.cross(y); rim = [p + (x * sin(i * pi / 5) + z * cos(i * pi / 5)) * R * (1 if i % 2 == 0 else k) for i in range(10)]; vs = rim + [q + y * .003 - (q - p) * -.02 for q in rim] + [p - y * R * deep]; F = [(i, (i + 1) % 10, 20) for i in range(10)] + [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)]
    o = mesh('star', vs, F, mat, smooth=False); fix(o); uv_box(o); modify(o, 'BEVEL', width=.0008, segments=2); return o
p, d = at(20, .638, .004); part(star(p, d, .027), 'chest')
c = Clay((.08, -.09, .36), (.22, .07, .5), .0025); c.add(c.box((.152, -.015, .43), (.024, .038, .036), .014, (0, 10, 14))); part(c.build('pouch', BROWN, None, 2), 'hips'); c = Clay((.08, -.1, .38), (.23, .07, .5), .0025); c.add(c.box((.153, -.015, .45), (.0285, .042, .021), .013, (0, 10, 14))); part(c.build('flap', TAN, None, 2), 'hips'); b = Clay((.16, -.045, .41), (.205, .005, .46), .0012); b.add(b.ell((.182, -.0225, .437), .0066)); part(b.build('stud', GOLD, None, 1), 'hips')

# scarf
def wrap(z, rx, ry, r, tilt, amp, sd, front=.0):
    n, k = 88, 26; g = []
    for i in range(n):
        a = i * tau / n; C = V((sin(a) * rx, .012 - cos(a) * (ry + front * max(0, cos(a))), z + tilt * -cos(a) + .006 * sin(2 * a + sd))); o = V((sin(a), -cos(a), 0)); row = []
        for j in range(k): b = j * tau / k; q = r * (1 + .1 * wob(cos(a) * 2 + sd, sin(a) * 2, 1)); row.append(C + (o * cos(b) * .82 + V((0, 0, 1)) * sin(b)) * (q + amp * sin(b * 4 + a * 2.2 + 2.5 * wob(cos(a) * 1.5, sin(a) * 1.5, sd)) + amp * .7 * wob(cos(a) * 5 + sd, sin(a) * 5, cos(b) * 2)))
        g.append(row)
    g.append(g[0]); o = grid('scarf', g, RED, True); fix(o); return o
part(wrap(.737, .096, .09, .031, -.006, .005, 1.), 'neck', 'chest'); part(wrap(.708, .115, .103, .036, -.016, .006, 4.2, .01), 'chest', 'neck')
c = Clay((.0, .06, .65), (.13, .22, .79), .003); c.add(c.ell((.058, .142, .724), (.034, .027, .036), (0, 25, 20))); part(c.build('knot', RED, None, 3), 'chest')
for k, (x0, L, sw) in enumerate(((.04, .33, .04), (.074, .25, .08))):
    g = [[V((x0 + sw * t + (u - .5) * (.05 + .075 * t), .15 + .085 * t + .02 * sin(t * 5 + k) + .013 * sin(u * 9 + t * 4 + k * 2) * (.4 + t), .722 - L * t - .012 * abs(u - .5))) for u in np.linspace(0, 1, 26)] for t in np.linspace(0, 1, 36)]; o = grid('tail', g, RED, thick=.0045); fix(o); part(o, 'chest', 'scarf', power=3)
    e = g[-1]
    for j in range(0, 26, 2): q = e[j]; part(cord('fringe', [q, q + V((.001, .003, -.012)), q + V((J(.004), .004, -.026))], [.0022, .002, .0012], RED, n=6, sub=2), 'scarf')

# --- sword, held in the right hand ---------------------------------------------------------------------
def sword():
    o = []; z = V((0, 0, 1)); L = .56
    pr = lambda w, t: [(-w, 0), (-w * .5, -t * .72), (-w * .28, -t * .45), (0, -t * .3), (w * .28, -t * .45), (w * .5, -t * .72), (w, 0), (w * .5, t * .72), (w * .28, t * .45), (0, t * .3), (-w * .28, t * .45), (-w * .5, t * .72)]
    rows = [[V((x, y, h)) for x, y in pr(w, t)] for h, w, t in ((.0, .034, .0105), (.03, .034, .0105), (.22, .036, .0105), (.4, .039, .01), (.45, .0375, .0092), (.505, .0225, .006), (L, .0005, .0004))]; b = grid('blade', rows, BLADE, True); fix(b); modify(b, 'EDGE_SPLIT', split_angle=rad(24)); o.append(b)
    o.append(cord('guard', [(-.088, 0, .02), (-.07, 0, .003), (-.035, 0, -.007), (0, 0, -.009), (.035, 0, -.007), (.07, 0, .003), (.088, 0, .02)], [.0088, .0068, .0076, .0105, .0076, .0068, .0088], GOLD, n=14, flat=1.))
    c = Clay((-.03, -.025, -.04), (.03, .025, .035), .0016); c.add(c.box((0, 0, -.002), (.017, .0125, .021), .006)); o.append(c.build('block', GOLD, None, 1)); c = Clay((-.02, -.03, -.02), (.02, .03, .02), .0011)
    for q in (1, -1): c.add(c.ell((0, q * .0125, -.001), (.0072, .0052, .0095)))
    o.append(c.build('gem', GEM, lambda p, n: lin('#c81f2e'), 1)); o.append(tube('grip', [((0, 0, -.132), .0104, .0094), ((0, 0, -.085), .0110, .0102), ((0, 0, -.04), .0106, .0098), ((0, 0, -.015), .0114, .0102)], BROWN, 28, 12, lambda a, t: .0011 * sin(rad(a) + t * 74)))
    c = Clay((-.03, -.03, -.175), (.03, .03, -.12), .0016); c.add(c.ell((0, 0, -.149), (.0185, .0165, .0185))); c.add(c.rod((0, 0, -.135), .012, (0, 0, -.125), .0135), .006); o.append(c.build('pommel', GOLD, None, 1)); return join('sword', o)
H = X(-1, HD); side = V((0, -1, 0)); side = (side - H * side.dot(H)).normalized(); inn = H.cross(side); inn = inn if inn.x > 0 else -inn; grip = X(-1, WR) + H * GA - inn * GQ   # inn: towards the palm
sw = sword(); sw.matrix_world = Matrix.Translation(grip) @ side.to_track_quat('Z', 'X').to_matrix().to_4x4() @ Matrix.Translation((0, 0, .080)); bpy.context.view_layer.objects.active = sw; bpy.ops.object.select_all(action='DESELECT'); sw.select_set(True); bpy.ops.object.transform_apply(); part(sw, 'handR')

rig = skeleton('swordsman', B)
for ob, bones, power in PARTS: bind(ob, rig, bones, power)
print('triangles', sum(len(p.vertices) - 2 for o, *_ in PARTS for p in o.data.polygons))
if __name__ == '__main__' and OUT:
    T = {'armL': (0, -3, 0), 'armR': (0, 5, 0), 'foreL': (-16, 8, 0), 'foreR': (-24, -4, 0), 'handR': (0, 0, 0), 'head': (2, 0, 5), 'chest': (0, 0, -3), 'legL': (0, -4, 0), 'legR': (0, 4, 0), 'footL': (0, 4, 8), 'footR': (0, -4, -8)}
    pose(rig, T); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/swordsman.blend', compress=True)
    cam = studio(int(os.environ.get('W', 700)), int(os.environ.get('W', 700)) * 10 // 7, int(os.environ.get('S', 48)))
    HAND, REST = [rig.matrix_world @ rig.pose.bones[f'hand{n}'].tail for n in 'RL']
    V4 = dict(front=((-.02, 0, .63), 3.3, 10, 4, 75), back=((0, 0, .63), 3.3, 155, 6, 75), face=((0, -.02, .97), 1.95, 16, 2, 85), kit=((0, 0, .55), 1.9, -24, 5, 75), zero=((0, -.02, .97), 1.95, 0, 0, 85), three=((0, -.02, .97), 1.95, 42, 2, 85), side=((0, 0, .63), 3.3, 80, 4, 75), hand=(HAND, .62, -30, 6, 85), hand2=(HAND, .62, -85, 6, 85), hand3=(HAND, .62, 40, 10, 85), hand4=(HAND, .62, -150, 6, 85), open=(REST, .62, 30, 6, 85), open2=(REST, .62, 100, 6, 85))
    for k in (ONLY.split(',') if ONLY else V4): shoot(cam, f'{OUT}/{k}.png', *V4[k], turn=rig)
