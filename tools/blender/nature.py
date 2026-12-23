"""Trees, rocks, flowers, clouds."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

PREVIEW = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else None
Model.facet = .13
reset()
objs = []
def new(name, **k): m = Model(name); m.kw = k; objs.append(m); return m
BARK = '#7a4e30'
def crown(light, dark, z0, z1):
    def f(p, c):
        t = np.clip((p[:, 2] - z0) / (z1 - z0), 0, 1); n = np.sin(p[:, 0] * 7 + p[:, 2] * 4) * np.sin(p[:, 1] * 8 - p[:, 2] * 3) * .13
        t = np.clip(t + n, 0, 1)[:, None]; return rgb(dark) * (1 - t) + rgb(light) * t
    return f
def trunk(m, h, r=.17, bend=0):
    m.clay([Blob((0, 0, 0), r * 1.5, (0, 0, h * .3), r, color=BARK), Blob((0, 0, h * .3), r, (bend, 0, h), r * .7, color=BARK)] + [Blob((math.cos(a) * r, math.sin(a) * r, .1), r * .6, (math.cos(a) * r * 2.4, math.sin(a) * r * 2.4, 0), r * .3, color='#5f3b24') for a in (.4, 2.2, 3.7, 5.2)] + [Blob((bend * .6, 0, h * .62), r * .55, (bend * .6 + .4, .1, h * .95), r * .3, color=BARK)], h=.075, k=.06)
def leaves(m, seed, n, z, R, size, light, dark, flat=.8):
    rng = np.random.default_rng(seed); bl = [Blob((0, 0, z), R * .8, squash=(1, 1, flat), color=light)]
    for i in range(n):
        a = i * 2.4 + rng.uniform(-.3, .3); u = rng.uniform(-.75, .95); q = math.sqrt(max(0, 1 - u * u)); bl.append(Blob((math.cos(a) * q * R * .72, math.sin(a) * q * R * .72, z + u * R * .7 * flat), size * rng.uniform(.8, 1.2), color=light))
    m.clay(bl, h=.12, k=.1, paint=crown(light, dark, z - R * flat, z + R * flat))
m = new('tree_a', keep=.5); trunk(m, 1.9); leaves(m, 1, 13, 2.75, 1.35, .62, '#a6d84f', '#2f7d3c')
m = new('tree_b', keep=.5); trunk(m, 2.3, .2, .15); leaves(m, 7, 16, 3.3, 1.7, .74, '#8fcf55', '#2a7048', .72)
m = new('tree_c', keep=.5); trunk(m, 1.8, .15); leaves(m, 4, 11, 2.55, 1.15, .55, '#ffc1d8', '#d9608f')   # blossom
m = new('tree_d', keep=.5); trunk(m, 2.0, .17); leaves(m, 9, 13, 2.85, 1.35, .62, '#ffcf52', '#d9742a')   # autumn
m = new('pine'); m.cone((0, 0, 0), .24, .15, 1.2, BARK, n=8)
for i in range(4):
    r, z = 1.35 - i * .27, .75 + i * .82; vs = m.cone((0, 0, z), r, .04, 1.45 - i * .12, '#1f6350', n=11, smooth=False, top='#6cc07a', rot=(0, 0, i * 17))
    for v in vs:
        if v.co.z < z + .1: a = math.atan2(v.co.y, v.co.x); v.co.z -= .1 + .09 * math.sin(a * 5.5 + i)
for i, (s, c) in enumerate((((1.15, .95, .75), '#9d9a9c'), ((.9, 1.2, 1.2), '#8f8d96'), ((1.6, 1.2, .6), '#a8a29c'))):
    m = new(f'rock_{"abc"[i]}', jitter=.05); m.rock((0, 0, .35 * s[2]), .8, '#6f6d78', scale=s, seed=i + 3, detail=2, rough=.13, top=c); m.rock((.8, -.35, .16), .32, '#77757f', seed=i + 13, top=c)
    if i != 1: m.clay([Blob((-.1, .1, .35 * s[2] + .62 * s[2]), .4, squash=(1.1 * s[0], 1 * s[1], .28), color='#7fae4e')], h=.09, k=.03)
m = new('cliff', jitter=.06)
for i, (x, y, z, r, s) in enumerate(((0, 0, 2.2, 2.6, (1.2, 1, 1.35)), (2.6, .4, 1.4, 2.0, (1.1, 1, 1.2)), (-2.5, .3, 1.7, 2.1, (1.1, 1, 1.3)), (.8, -1.2, .8, 1.5, (1.4, 1, 1)))): m.rock((x, y, z), r, '#6d6470', scale=s, seed=i + 30, detail=2, rough=.12, top='#b9ada6')
m.clay([Blob((0, 0, 5.35), 1.5, squash=(1.25, 1.1, .24), color='#7fb24c'), Blob((-2.4, .3, 4.1), 1.2, squash=(1.1, 1, .24), color='#76a848'), Blob((2.6, .4, 3.5), 1.1, squash=(1.1, 1, .24), color='#86b852')], h=.2, k=.1)
m = new('bush', keep=.5); rng = np.random.default_rng(2)
m.clay([Blob((x, y, z), r, color='#6fbf4d') for x, y, z, r in ((0, 0, .36, .42), (.36, .1, .28, .32), (-.36, -.05, .3, .33), (.05, -.28, .24, .3), (.0, .28, .28, .3))], h=.08, k=.07, paint=crown('#a4dc58', '#2f7a3f', 0, .75))
m = new('berry', keep=.6); m.clay([Blob((x, y, z), r, color='#6fbf4d') for x, y, z, r in ((0, 0, .36, .42), (.34, .1, .28, .32), (-.34, -.05, .3, .33), (.05, -.28, .24, .3))], h=.085, k=.07, paint=crown('#86c95a', '#256b46', 0, .75))
for i in range(12): a, u = i * 2.4, rng.uniform(.1, .9); q = math.sqrt(1 - u * u); m.ball((math.cos(a) * q * .56, math.sin(a) * q * .46, .28 + u * .42), .06, '#ff4f5e', n=6, top='#ff9a8f')
for nm, c, c2 in (('flower_a', '#ffffff', '#ffcf3d'), ('flower_b', '#ff7fa8', '#fff0a8'), ('flower_c', '#8f9bff', '#fff0a8')):
    m = new(nm, ao=0)
    for i, (x, y, h) in enumerate(((0, 0, .34), (.17, .09, .25), (-.13, .14, .29), (.05, -.17, .22))):
        m.cone((x, y, 0), .012, .01, h, '#4c8f3a', n=4)
        for j in range(5): a = j * math.tau / 5 + i; m.ball((x + math.cos(a) * .052, y + math.sin(a) * .052, h), .042, c, scale=(1, 1, .4), n=6)
        m.ball((x, y, h + .012), .034, c2, scale=(1, 1, .6), n=6)
m = new('grass', ao=0); rng = np.random.default_rng(8)
for i in range(9):
    a, r = rng.uniform(0, math.tau), rng.uniform(0, .2); x, y, h, l = math.cos(a) * r, math.sin(a) * r, rng.uniform(.2, .4), rng.uniform(.03, .13); t = rng.uniform(0, math.pi); dx, dy = math.cos(t) * .026, math.sin(t) * .026
    vs = [m.bm.verts.new(q) for q in ((x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + math.cos(a) * l, y + math.sin(a) * l, h))]
    for v, c in zip(vs, ('#5fa03f', '#5fa03f', '#c0e76a')): v[m.col] = (*rgb(c), 1)
    m.bm.faces.new(vs).smooth = True
m = new('mushroom'); [(m.cone((x, y, 0), .05 * s, .04 * s, .2 * s, '#fff2da', n=8), m.ball((x, y, .2 * s), .15 * s, c, scale=(1, 1, .7), top=t, n=10), [m.ball((x + math.cos(a) * .09 * s, y + math.sin(a) * .09 * s, .27 * s), .025 * s, '#ffffff', n=5) for a in (0, 2, 4)]) for x, y, s, c, t in ((0, 0, 1.2, '#c42f35', '#ff6a57'), (.22, .1, .75, '#c42f35', '#ff6a57'), (-.15, .16, .6, '#c96b25', '#ffb457'))]
m = new('stump'); m.cone((0, 0, 0), .42, .34, .5, BARK, n=11, smooth=False); m.cone((0, 0, .49), .31, .31, .02, '#e0b67c', n=11); m.cone((0, 0, .505), .18, .18, .015, '#c9965a', n=11)
m = new('crystal'); [m.cone((x, y, -.1), r * .8, r, h * .7, '#7a3fe0', rot=(ry, rx, 0), n=6, smooth=False, top='#c08aff') and m.cone(tuple(Vector((x, y, -.1)) + Euler((math.radians(ry), math.radians(rx), 0)).to_matrix() @ Vector((0, 0, h * .7))), r, .002, h * .3, '#c08aff', rot=(ry, rx, 0), n=6, smooth=False, top='#f3e0ff') for x, y, r, h, rx, ry in ((0, 0, .26, 1.9, 4, 0), (.36, .1, .18, 1.2, 26, 4), (-.34, .05, .2, 1.35, -24, -6), (.05, -.3, .15, .85, 6, 28))]
m = new('cloud', keep=.5, ao=.25, floor=False); m.clay([Blob((x, y, z), r, squash=(1, .85, .8), color='#ffffff') for x, y, z, r in ((0, 0, .4, 1.5), (1.6, .1, .1, 1.1), (-1.7, 0, .1, 1.2), (2.7, 0, -.15, .7), (-2.8, .1, -.1, .75), (.7, -.4, 1.0, 1.0), (-.8, .2, 1.0, .95))], h=.24, k=.35, paint=crown('#ffffff', '#bcd3ee', -1.0, 1.4))
built = [m.build(**{**dict(ao=.5, ao_len=1.), **m.kw}) for m in objs]
export('nature'); save_blend('nature')
if PREVIEW:
    for i, o in enumerate(built): o.location = ((i % 7) * 4.6 - 14, (i // 7) * 6.5, 0 if o.name != 'cloud' else 3)
    studio(1500, 800, (0, 5.5, 1.2), 36, yaw=-8, pitch=26, lens=50); shot(PREVIEW + '/nature.png')
