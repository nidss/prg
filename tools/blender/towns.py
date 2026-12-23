"""One set to a file for each of the ten towns: the buildings from city.py, and the plants and rocks of the land around.
Names match nature.py, so the game can swap a set in. Goldport grows the plants of nature.py itself."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from city import city

ARGS = sys.argv[sys.argv.index('--') + 1:]; WHICH = ARGS[0]; PREVIEW = ARGS[1] if len(ARGS) > 1 else None
sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
rng = np.random.default_rng(7); objs = []
def new(name, **k): m = Model(name); m.kw = k; objs.append(m); return m
def vary(c, k=.07): return tuple(np.clip(rgb(c) * (1 + rng.uniform(-k, k)), 0, 1))
def mix(a, b, t): return tuple(rgb(a) + (rgb(b) - rgb(a)) * t)

# --- pieces ------------------------------------------------------------------------------------------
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


# --- the sets -------------------------------------------------------------------------------------------
def python():   # a temple town in the jungle
    LEAF, LEAF2, MOSS, G = '#4f9b46', '#a8d85a', '#6fae4c', '#f2c53d'
    moss = lambda m, pts: [m.rock(p, r, MOSS, scale=(1.2, 1, .35), seed=i, top='#a8d86a') for i, (p, r) in enumerate(pts)]
    tree('tree_a', 3, 3.6, 2.1, '#8fd04a', '#1f7046', .5, 13, '#6b5236'); palm('tree_b', 3.6, '#2f8a46', '#a8d85a'); tree('tree_c', 5, 2.4, 1.3, '#ff9a5c', '#c2483a', .8, 10); tree('tree_d', 9, 4.4, 1.7, '#5fb84f', '#1f6a4a', .8, 13, '#6b5236'); palm('pine', 5.0, '#2f7a4a', '#7fc85a', L=2.2, bend=.9)
    ferns('bush', '#2f8a46', '#a8e05a'); ferns('berry', '#2f7a5a', '#8fd86a', extra='#ff5a6a'); rocks('#7d8270', '#b4b898', MOSS)

def java():   # a coffee village on a volcano
    TH, TH2, CUP = '#b07a3f', '#e8bf74', '#fff6e8'
    palm('tree_a', 3.4, '#3f8f3f', '#b8d850'); tree('tree_b', 4, 1.7, 1.25, '#4f9b46', '#1f5a3a', .85, 11); [objs[-1].rock((cos(i * 2.4) * 1.15, sin(i * 2.4) * 1.15, 2.1 + .8 * ((i * 5) % 7) / 7), .1, '#e2323c', seed=i, rough=0) for i in range(14)]; tree('tree_c', 6, 2.0, 1.2, '#ffb84a', '#d2602e', .8, 10); palm('tree_d', 2.0, '#4f9b3f', '#d8e86a', bark='#8fa04f', nuts='#ffd84a', n=7, L=1.7, bend=.1); palm('pine', 4.8, '#3f7f3f', '#8fbf4a', L=2.1, bend=.7)
    bush('#4f9b46', '#1f5a3a', '#e2323c'); ferns('berry', '#3f8f3f', '#c8d850'); rocks('#4a424c', '#7d707a', None); crystals('crystal', '#ff5a1e', '#ffe08a', .8)

def kotlin():   # a violet harbour
    R1, R2, R3 = '#7a4fd0', '#c25ab8', '#4f6fd8'
    tree('tree_a', 2, 1.9, 1.35, '#d8a8ff', '#7a4fc2', .8, 12, '#6b5070'); tree('tree_b', 7, 2.3, 1.55, '#a8b8ff', '#4f5fc0', .8, 13, '#6b5070'); tree('tree_c', 5, 1.8, 1.2, '#ffb8e0', '#c25a9a', .8, 11); m = new('tree_d'); m.cone((0, 0, 0), .16, .12, .8, '#6b5070', n=6); [m.cone((0, 0, .6 + i * .95), .62 - i * .11, .34 - i * .1, 1.15, mix('#3f6f7a', '#8fd0b8', i / 4), n=8, smooth=False) for i in range(4)]
    m = new('pine'); m.cone((0, 0, 0), .2, .14, 1, '#6b5070', n=6); [m.cone((0, 0, .7 + i * .8), 1.15 - i * .24, .03, 1.4, '#4f4a9a', n=9, smooth=False, top='#a8a0f0', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#c8a0f0', '#5f4a9a'); bush('#8fb8f0', '#4a5a9a', '#ffd86a', 'berry'); rocks('#6f6a8a', '#b0a8c8', '#8f9ad0')
    m = new('boat', ao=.35); m.clay([Blob((-1.2, 0, .3), .42, (1.2, 0, .3), .42, squash=(1.1, 1.3, 1), color='#8a4a5a'), Blob((1.2, 0, .4), .4, (2.0, 0, .75), .1, color='#8a4a5a'), Blob((-1.2, 0, .8), .42, (1.4, 0, .85), .42, squash=(1.1, 1.05, 1), cut=True)], h=.12, k=.08); m.cone((0, 0, .3), .08, .05, 3.4, '#6b4a3a', n=6); m.prism([(.12, .9), (1.6, 1.1), (.12, 3.5)], -.02, .02, '#fff0f8', top='#ffffff'); m.prism([(-.12, .9), (-1.2, 1.1), (-.12, 3.1)], -.02, .02, '#d8a8f0', top='#f0d8ff')

def perl():   # an oasis with a pearl
    TQ, SAND, PEARL = '#2fa8b0', '#e8c890', '#fff4f8'
    palm('tree_a', 3.6, '#4f9b4a', '#c0d860', bark='#b08050'); palm('tree_b', 2.6, '#5fa84a', '#d8e070', bark='#b08050', L=1.7, bend=.9); palm('tree_c', 4.4, '#3f8f5a', '#a8d060', bark='#b08050', L=2.1, bend=.3)
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .32, (0, 0, 2.3), .28, color='#5fa85a'), Blob((.2, 0, .9), .18, (.8, 0, 1.0), .18, color='#5fa85a'), Blob((.8, 0, 1.0), .18, (.8, 0, 1.7), .16, color='#5fa85a'), Blob((-.2, 0, 1.3), .16, (-.7, 0, 1.4), .15, color='#5fa85a'), Blob((-.7, 0, 1.4), .15, (-.7, 0, 1.9), .14, color='#5fa85a')], h=.11, k=.06, paint=crown('#a8dc7a', '#3f7f4a', 0, 2.4)); m.rock((0, 0, 2.6), .18, '#ff7fa8', seed=1); m.rock((.8, 0, 1.92), .13, '#ff7fa8', seed=2)
    m = new('pine'); m.clay([Blob((0, 0, 0), .36, (0, 0, 3.0), .3, color='#5fa85a'), Blob((.2, 0, 1.4), .2, (1.0, 0, 1.6), .2, color='#5fa85a'), Blob((1.0, 0, 1.6), .2, (1.0, 0, 2.5), .18, color='#5fa85a')], h=.13, k=.06, paint=crown('#9fd07a', '#3f7f4a', 0, 3)); m.rock((0, 0, 3.3), .2, '#ffd24a', seed=1)
    ferns('bush', '#8fa84a', '#e0d880', 8, .6); m = new('berry'); [m.rock((x, y, z), r, '#5fa85a', scale=(1, .35, 1.15), seed=i, top='#a8dc7a', rot=(0, t, i * 70)) for i, (x, y, z, r, t) in enumerate(((0, 0, .3, .32, 0), (.25, .1, .62, .24, 30), (-.22, .05, .66, .24, -28), (.05, -.05, .95, .2, 5)))]; m.rock((.3, .1, .86), .08, '#ff5a7a', seed=1); m.rock((.06, -.05, 1.18), .08, '#ff5a7a', seed=2); rocks('#b88a5c', '#e8c490', None)
    m = new('tent'); hip(m, 3.0, 3.0, .1, 2.6, '#e2604f', over=.2, tiers=1, top='#ffd0a0'); m.box((0, -1.58, .7), (.8, .08, 1.3), '#6b3a2a', rot=(-24, 0, 0), bevel=.02)

def css():   # a pastel town drawn with giant pencils
    PK, MT, LM, LV, SK, PC = '#ff9ec0', '#8fe0c8', '#ffe27a', '#c0a8ff', '#8fd0ff', '#ffb890'; PAL = (PK, PC, LM, MT, SK, LV)
    def pencil(m, x, y, z, r, h, c, rot=(0, 0, 0)):
        M = Euler([math.radians(a) for a in rot]).to_matrix(); at = lambda k: tuple(Vector((x, y, z)) + M @ Vector((0, 0, k)))
        m.cone(at(0), r, r, h * .8, c, rot=rot, n=6, smooth=False, top=mix(c, '#ffffff', .25)); m.cone(at(h * .8), r, r * .28, h * .15, '#ffe4c0', rot=rot, n=6, smooth=False); m.cone(at(h * .95), r * .28, .01, h * .055, c, rot=rot, n=6, smooth=False)
    for nm, sd, c, c2 in (('tree_a', 1, '#ffc0d8', '#e07aa8'), ('tree_b', 2, '#b0f0d8', '#5ac0a8'), ('tree_c', 3, '#fff0a0', '#f0b860'), ('tree_d', 4, '#d8c8ff', '#9a80e0')): tree(nm, sd, 1.9 + sd * .1, 1.3 + .1 * (sd % 2), c, c2, .9, 9, '#c89a80')
    m = new('pine'); m.cone((0, 0, 0), .2, .15, 1, '#c89a80', n=6); [m.cone((0, 0, .7 + i * .8), 1.2 - i * .24, .03, 1.4, (MT, SK, LV, PK)[i], n=9, smooth=False, top='#ffffff', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#ffc8e0', '#d88ab8'); bush('#b8f0e0', '#6ac8b8', '#ff8ab0', 'berry'); rocks('#b8a8d0', '#f0e4f8', '#a8ecd0'); crystals('crystal', PK, '#fff4ff', .9)
    m = new('pencils'); pencil(m, 0, 0, -.3, .3, 3.0, PK, (6, 10, 0)); pencil(m, .7, .3, -.3, .26, 2.3, LM, (-10, 24, 0)); pencil(m, -.6, .2, -.3, .28, 2.6, SK, (8, -22, 0))

def php():   # a marsh town of elephants
    R, R2, EL = '#4f66b8', '#8fa8e8', '#8f9fd0'
    for nm, sd, h, c, c2 in (('tree_a', 1, 2.6, '#8fbf6a', '#3f7a5a'), ('tree_c', 5, 2.1, '#a8d0a0', '#4f8a7a')):
        m = tree(nm, sd, h, 1.45, c, c2, .62, 11, '#6b5a4a'); [frond(m, (cos(a) * 1.15, sin(a) * 1.15, h + .75), a, .45, .1, 2.0 + .5 * (i % 2), c, c2, .17) for i, a in enumerate(np.arange(0, tau, .48))]
    m = tree('tree_b', 7, 2.8, 1.7, '#6fae5a', '#2f6a5a', .55, 12, '#6b5a4a'); [m.clay([Blob((0, 0, 1.3), .13, (cos(a) * .95, sin(a) * .95, 0), .08, color='#6b5a4a')], h=.09, k=.03) for a in np.arange(0, tau, 1.05)]; tree('tree_d', 9, 2.0, 1.2, '#b8c8f0', '#5f74b0', .75, 11, '#6b5a4a')
    m = new('pine'); m.cone((0, 0, 0), .32, .16, 2.4, '#6b5a4a', n=7, smooth=False); [m.cone((0, 0, 1.4 + i * .85), 1.1 - i * .22, .1, 1.1, '#3f7a6a', n=8, smooth=False, top='#8fc0a0', rot=(0, 0, i * 22)) for i in range(4)]
    m = new('bush'); [m.cone((cos(i * 2.4) * .06 * i ** .8, sin(i * 2.4) * .06 * i ** .8, 0), .03, .015, .8 + .5 * ((i * 3) % 5) / 5, '#6f9a4a', n=4, top='#c8d878') for i in range(16)]; [(m.cone((x, y, z), .055, .055, .28, '#7a4a2c', n=6)) for x, y, z in ((.1, .1, 1.05), (-.15, 0, .95), (.05, -.2, 1.0))]; bush('#8fbf8a', '#3f7a6a', '#c8a0ff', 'berry'); rocks('#6f7470', '#a8aca0', '#7fae6a')
    m = new('lily', ao=.1); [(m.cone((x, y, 0), r, r, .05, '#5fae5a', n=9, smooth=False, top='#9fdc7a'), fl and (m.cone((x, y, .05), .05, .22, .16, '#ff9ec8', n=6, smooth=False, top='#ffe0f0'), m.rock((x, y, .18), .08, '#ffe27a', seed=1))) for x, y, r, fl in ((0, 0, .55, 1), (.95, .3, .42, 0), (-.5, .85, .36, 0), (.35, -.85, .4, 1))]

def swift():   # windmills on a high plain
    R, R2 = '#ee7a34', '#d8484a'
    tree('tree_a', 1, 1.9, 1.35, '#ffb84a', '#d8602e', .8, 12); tree('tree_b', 7, 2.3, 1.6, '#ffd86a', '#e08a34', .72, 13); tree('tree_c', 4, 1.8, 1.2, '#ff8a5a', '#b83a3a', .8, 11); tree('tree_d', 9, 2.0, 1.3, '#d8e07a', '#8a9a3f', .8, 12)
    m = new('pine'); m.cone((0, 0, 0), .2, .14, 1, '#7a4e30', n=6); [m.cone((0, 0, .7 + i * .85), 1.2 - i * .25, .03, 1.5, '#8a7a34', n=9, smooth=False, top='#e0c86a', rot=(0, 0, i * 20)) for i in range(4)]
    bush('#e8b04a', '#a8602e'); bush('#d8d070', '#8a8a3a', '#e2323c', 'berry'); rocks('#94877e', '#d0c0ae', '#c0c060')
    m = new('hay'); m.cone((0, 0, 0), .95, .9, 1.1, '#d8a83c', n=10, smooth=False, top='#f0cc6a'); m.cone((0, 0, 1.1), .95, .1, .7, '#e8bc4c', n=10, smooth=False, top='#ffe8a0')

def ruby():   # a mining town in a red canyon
    RB, RB2, RB3 = '#c8143c', '#ff6a80', '#ffd0d8'
    for nm, sd, h, c, c2 in (('tree_a', 1, 1.6, '#ff8a9a', '#b8204a'), ('tree_b', 2, 2.1, '#ffb070', '#c84a3a'), ('tree_c', 3, 1.5, '#ffb8d0', '#c83a7a')):
        m = new(nm); trunk(m, h, .16, .1, '#5a3438'); q = np.random.default_rng(sd)
        for i in range(11): a, e = i * 2.4, q.uniform(-.1, 1.4); d = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e))); L = q.uniform(.9, 1.5); m.cone(Vector((.1, 0, h)) + d * .1, .12, .3, L * .6, c2, rot=(0, 90 - math.degrees(e), math.degrees(a)), n=5, smooth=False, top=c); m.cone(Vector((.1, 0, h)) + d * (.1 + L * .6), .3, .01, L * .4, c, rot=(0, 90 - math.degrees(e), math.degrees(a)), n=5, smooth=False, top='#fff0f0')
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .2, (.1, 0, 1.2), .14, color='#5a3438'), Blob((.1, 0, 1.2), .13, (.8, .2, 2.2), .04, color='#5a3438'), Blob((.1, 0, 1.2), .13, (-.6, -.1, 2.5), .04, color='#5a3438'), Blob((.4, .1, 1.7), .07, (.3, .7, 2.4), .03, color='#5a3438'), Blob((-.25, 0, 1.8), .07, (-.9, .3, 2.1), .03, color='#5a3438')], h=.09, k=.04)
    m = new('pine'); [m.cone((cos(i * 2.1) * .3 * (i > 0), sin(i * 2.1) * .3 * (i > 0), 0), .55 - i * .1, .4 - i * .08, 2.6 - i * .5, '#8a3a4a', n=6, smooth=False, top='#d8788a', rot=(0, i * 7, 0)) for i in range(4)]; m.cone((0, 0, 2.6), .4, .02, 1.0, '#d8788a', n=6, smooth=False, top='#ffd0d8')
    m = new('bush'); [m.cone((cos(i * 2.4) * .22, sin(i * 2.4) * .22, 0), .09, .01, .55 + .1 * (i % 3), '#b0506a', n=4, smooth=False, rot=(sin(i * 2.4) * -26, cos(i * 2.4) * 26, 0), top='#ffb0a0') for i in range(9)]; ferns('berry', '#a85a4a', '#ffb880', 7, .6, '#ff4a6a'); rocks('#8a4640', '#d08468', None); crystals('crystal', RB, RB3, 1.0)
    m = new('cart', ao=.4); m.box((0, 0, .75), (1.3, .9, .7), '#6b4a3a', bevel=.05, taper=1.12, top='#8a6448'); [m.cone((x, s * .5, .25), .25, .25, .1, '#4a4450', rot=(90, 0, 0), n=10) for x in (-.4, .4) for s in (1, -.8)]; [m.rock((rng.uniform(-.45, .45), rng.uniform(-.3, .3), 1.15), .2, RB, seed=i, top=RB3) for i in range(7)]

def vb():   # a town of ice and cabins
    SN, ICE, ICE2, ICE3 = '#ffffff', '#6ab8e8', '#b8e8ff', '#f0fcff'; R = '#5a7fa8'
    snow = lambda m, pts: [m.rock(p, r, '#e4f0fa', scale=(1.3, 1.1, .4), seed=i, top=SN, rough=.08) for i, (p, r) in enumerate(pts)]
    def spine(name, h, r, n=4, c='#2f6a6a'):
        m = new(name); m.cone((0, 0, 0), .24, .15, 1.2, '#6b4a3a', n=7, smooth=False)
        for i in range(n): z = .75 + i * h / n * .82; q = r * (1 - i / n * .78); m.cone((0, 0, z), q, .04, h / n * 1.5, c, n=10, smooth=False, top='#5f9a94', rot=(0, 0, i * 17)); m.cone((0, 0, z + h / n * .34), q * .72, .03, h / n * 1.24, '#e4f2fa', n=10, smooth=False, top=SN, rot=(0, 0, i * 17 + 9))
    spine('tree_a', 3.8, 1.35); spine('tree_b', 5.0, 1.6, 5); spine('pine', 4.2, 1.4, 4, '#3f6f84'); tree('tree_c', 3, 1.9, 1.25, '#ffffff', '#a8c8e4', .8, 11, '#8a7a7a')
    m = new('tree_d'); m.clay([Blob((0, 0, 0), .17, (.1, 0, 1.4), .12, color='#e8e4e0'), Blob((.1, 0, 1.4), .11, (.7, .2, 2.7), .03, color='#e8e4e0'), Blob((.1, 0, 1.4), .11, (-.5, -.1, 2.9), .03, color='#e8e4e0'), Blob((.35, .1, 1.95), .06, (.2, .7, 2.7), .025, color='#e8e4e0'), Blob((-.2, 0, 2.1), .06, (-.8, .3, 2.5), .025, color='#e8e4e0')], h=.085, k=.04); snow(m, [((.65, .2, 2.65), .2), ((-.45, -.1, 2.8), .2), ((0, 0, .02), .35)])
    bush('#ffffff', '#8fb8d0'); bush('#f4faff', '#5f8a94', '#e2323c', 'berry'); rocks('#6f7f94', '#b8c8d8', '#f4faff'); crystals('crystal', '#4aa8e8', '#f0fcff', 1.0)
    m = new('snowman', ao=.3); [m.rock((0, 0, z), r, '#e4f0fa', seed=i, detail=2, rough=.03, top=SN) for i, (z, r) in enumerate(((.5, .62), (1.25, .45), (1.8, .32)))]; m.cone((0, -.3, 1.8), .07, .005, .4, '#ff8a2e', rot=(95, 0, 0), n=6); [m.ball((s * .12, -.28, 1.92), .04, '#2a2430', n=6) for s in (1, -1)]; [m.ball((0, -.43, z), .04, '#2a2430', n=6) for z in (1.15, 1.35)]; m.cone((0, 0, 2.05), .34, .34, .05, '#3a3048', n=8); m.cone((0, 0, 2.08), .23, .21, .36, '#3a3048', n=8, smooth=False); m.cone((0, 0, 1.55), .36, .34, .14, '#c2483a', n=8, smooth=False)


CALM = dict(css=(.5, .3), vb=(.62, .15), kotlin=(.6, .2), perl=(.68, .15), ruby=(.7, .2), swift=(.7, .15), python=(.75, .1), java=(.75, .1), php=(.75, .1))
def calm(m, top, grey):
    """Take the glare off a plant: soften everything lighter than `top` and mix in some grey."""
    for v in m.bm.verts:
        r, g, b, a = v[m.col]; l = r * .3 + g * .5 + b * .2; q = [c + (l - c) * grey for c in (r, g, b)]; t = max(q); k = (top + (t - top) * .42) / t if t > top else 1; v[m.col] = (q[0] * k, q[1] * k, q[2] * k, a)

Model.facet = .16
reset(); WHICH in globals() and globals()[WHICH](); [calm(m, *CALM[WHICH]) for m in objs]
objs += city(WHICH)
built = {m.name: m.build(**{**dict(ao=.5, ao_len=1.1, jitter=.02), **m.kw}) for m in objs}
export('town-' + WHICH); save_blend('town-' + WHICH)
if PREVIEW:
    for i, m in enumerate(o for o in objs if not o.name.startswith(('house', 'hall', 'wall'))): built[m.name].location = (-13 + (i % 9) * 3.6, 12 - (i // 9) * 5, 0)
    studio(1300, 760, (2, 4, 1.5), 47, yaw=-10, pitch=30, lens=50); shot(f'{PREVIEW}/town-{WHICH}.png')
