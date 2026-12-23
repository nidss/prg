"""One weapon and one keepsake from each of the other nine towns, with their icons."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

PREVIEW = '--' in sys.argv
Model.facet = .3
reset()
SHINE.update({'#f3b93f': .85, '#dfe8f2': .8})
M, G, W, W2 = '#dfe8f2', '#f3b93f', '#7b4a2b', '#5a3420'
objs = {}
def new(name): objs[name] = m = Model(name); return m

def blade(m, z0, z1, w, t, col, tip=.16, edge='#ffffff'):
    """A flat blade along z with a bright edge and a ridge down the middle."""
    r = [(-w, z0), (-w * .92, z1 - tip), (0, z1), (w * .92, z1 - tip), (w, z0)]
    for s in (1, -1):
        mid = [m.bm.verts.new((0, s * t, z)) for z in (z0, z1 - tip)]; out = [m.bm.verts.new((x, 0, z)) for x, z in r]
        for v in mid: v[m.col] = (*rgb(col), .3)
        for v in out: v[m.col] = (*rgb(edge), .3)
        for f in ((out[0], out[1], mid[1], mid[0]), (out[1], out[2], mid[1]), (out[2], out[3], mid[1]), (out[3], out[4], mid[0], mid[1])):
            f = m.bm.faces.new(f if s < 0 else f[::-1])
def grip(m, z0=-.1, z1=.1, r=.022, pommel=G):
    m.cone((0, 0, z0), r, r, z1 - z0, W2, n=8)
    for i in range(4): m.cone((0, 0, z0 + .02 + i * .045), r * 1.18, r * 1.18, .016, W, n=8)
    m.ball((0, 0, z0 - .02), r * 1.7, pommel, n=8)


# weapons
m = new('staff_pencil'); m.cone((0, 0, -.55), .034, .034, 1.05, '#ff8ab4', n=6, smooth=False, top='#ffb0d0'); m.cone((0, 0, -.62), .036, .036, .08, '#ffd45c', n=6, smooth=False); m.cone((0, 0, .5), .034, .012, .13, '#ffe4c0', n=6, smooth=False); m.cone((0, 0, .62), .012, .001, .05, '#8a5fe0', n=6, smooth=False)
for i, c in enumerate(('#ff8ab4', '#ffd45c', '#7fe0c0', '#8fd0ff', '#b898ff')): a = i * math.tau / 5; m.rock((math.cos(a) * .12, math.sin(a) * .12, .72), .035, c, seed=i, rough=0)
m = new('sword_moon'); grip(m, pommel='#2fa8b0'); m.box((0, 0, .115), (.2, .055, .04), G, bevel=.015)
P = [(0, .13), (.02, .35), (.07, .58), (.17, .8), (.33, .95)]; Wd = [.05, .075, .1, .085, 0]
for s in (1, -1):
    for i in range(4):
        (x0, z0), (x1, z1) = P[i], P[i + 1]; q = [(x0 - Wd[i], 0, z0), (x0, s * .016, z0), (x1, s * .016 * (i < 3), z1), (x1 - Wd[i + 1] * .7, 0, z1)], [(x0, s * .016, z0), (x0 + Wd[i], 0, z0), (x1 + Wd[i + 1], 0, z1), (x1, s * .016 * (i < 3), z1)]
        for k, f in enumerate(q):
            vs = [m.bm.verts.new(p) for p in (f if s < 0 else f[::-1])]
            for v in vs: v[m.col] = (*rgb('#ffffff' if abs(v.co.y) < 1e-6 and k else '#c8b27a' if not k else '#e8eef6'), 1)
            m.bm.faces.new(vs)
m = new('bow_tusk')
for s in (1, -1): m.clay([Blob((0, 0, 0), .034, (0, -.12, s * .24), .034, color='#fff0d0'), Blob((0, -.12, s * .24), .034, (0, -.02, s * .5), .02, color='#fff6e4'), Blob((0, -.02, s * .5), .02, (0, -.14, s * .62), .006, color='#ffffff')], h=.016, k=.02); m.cone((0, -.06, s * .13), .05, .05, .035, '#4f66b8', n=8, smooth=False)
m.cone((0, 0, -.05), .042, .042, .1, '#c2483a', n=8); m.cone((0, -.02, -.5), .004, .004, 1.0, '#bfe0ff', n=4)
m = new('axe_brew'); m.cone((0, 0, -.2), .026, .03, .95, W, n=8); m.cone((-.2, 0, .66), .13, .13, .4, '#7a4326', rot=(0, 90, 0), n=8, smooth=False, top='#a8623a')
for x in (-.2, .17): m.cone((x, 0, .66), .15, .15, .05, G, rot=(0, 90, 0), n=8, smooth=False)
m.rock((0, -.13, .66), .05, '#ff9a3c', scale=(.7, .5, 1), rough=0); m.cone((0, 0, .78), .04, .01, .1, G, n=6)
m = new('staff_wing'); m.cone((0, 0, -.55), .022, .026, 1.12, '#a4683e', n=8, top='#d8945c'); m.ball((0, 0, .66), .055, '#ffd45c', n=8, top='#fff6c0')
for s in (1, -1): [m.box((s * (.08 + i * .045), 0, .66 + i * .05), (.17 - i * .015, .018, .045), ('#ee7a34', '#ffa95c', '#ffd89a')[i], rot=(0, -s * (18 + i * 16), 0), bevel=.006) for i in range(3)]
m = new('axe_anchor'); m.cone((0, 0, -.2), .026, .028, 1.05, '#54407a', n=8, top='#8a6ad2'); m.clay([Blob((-.3, 0, .52), .02, (-.2, 0, .74), .04, color='#c8d0e8'), Blob((-.2, 0, .74), .04, (0, 0, .82), .05, color='#c8d0e8'), Blob((0, 0, .82), .05, (.2, 0, .74), .04, color='#c8d0e8'), Blob((.2, 0, .74), .04, (.3, 0, .52), .02, color='#c8d0e8')], h=.022, k=.02)
for s in (1, -1): m.cone((s * .3, 0, .46), .085, .002, .16, '#f0f4ff', rot=(180 * 0, 0, 0), n=4, smooth=False, scale=(1, .35, 1))
m.box((0, 0, .5), (.24, .04, .04), G, bevel=.01); m.ball((0, 0, .9), .045, G, n=8)
m = new('staff_coil'); m.cone((0, 0, -.55), .024, .026, 1.1, '#6b4a2e', n=8); H = [(math.cos(a) * .05, math.sin(a) * .05, -.1 + a * .055) for a in [i * .6 for i in range(21)]] + [(.02, -.08, .68), (.0, -.15, .66)]
m.clay([Blob(H[i], .018 + .012 * i / 22, H[i + 1], .018 + .012 * (i + 1) / 22, color=('#4fb866', '#f2d24a')[i // 2 % 2]) for i in range(len(H) - 1)], h=.017, k=.008); m.rock((0, 0, .72), .055, '#7dffa8', rough=0, top='#e8ffe8'); [m.ball((s * .02, -.165, .685), .009, '#ff5a3c', n=6) for s in (1, -1)]
m = new('sword_ruby'); grip(m, pommel='#c8143c'); m.box((0, 0, .12), (.34, .065, .055), '#4a2a34', bevel=.015); [m.rock((s * .17, 0, .12), .04, '#ff6a80', rough=0) for s in (1, -1)]
blade(m, .14, 1.12, .085, .026, '#c8143c', tip=.2, edge='#ffc8d0')
m = new('sword_frost'); grip(m, pommel='#f0fcff'); [m.cone((s * .02, 0, .12), .035, .003, .2, '#9adcff', rot=(0, s * 62, 0), n=5, smooth=False) for s in (1, -1)]; blade(m, .13, 1.12, .07, .024, '#4aa8e8', tip=.3, edge='#ffffff')
for s, z in ((1, .4), (-1, .55), (1, .7)): m.cone((s * .05, 0, z), .03, .002, .14, '#d8f4ff', rot=(0, s * 38, 0), n=4, smooth=False)
# keepsakes
m = new('mat_css'); m.cone((0, 0, .02), .09, .075, .22, '#ff8ab4', n=8, smooth=False, scale=(1, .55, 1)); m.cone((0, 0, .24), .035, .03, .06, '#ffffff', n=8); m.rock((.12, -.05, .05), .07, '#8fd0ff', scale=(1.3, 1, .5), rough=.05); m.box((0, 0, .02), (.2, .05, .03), '#e06a98', bevel=.005)
m = new('mat_perl'); m.ball((0, 0, .13), .12, '#fff0f6', n=14, top='#ffffff'); m.ball((-.04, -.1, .18), .022, '#ffffff', n=6); m.clay([Blob((0, .03, .04), .16, squash=(1.1, 1, .3), color='#ffb8c8')], h=.03, k=.02)
m = new('mat_php'); [m.clay([Blob((-.08, 0, .1), .085, (.09, 0, .12), .075, color='#e2a83c'), Blob((0, 0, .11), .05, color='#e2a83c')], h=.025, k=.02)]; [m.box((x, -.075, .13), (.015, .01, .06), '#b87a1c', bevel=0) for x in (-.11, -.06, .06, .11)]
m = new('mat_java'); [(m.rock((x, y, .08), .09, '#6b3a1e', scale=(.75, 1.1, .7), seed=i, rough=.02, detail=2, top='#a8683a', rot=(0, 0, r)), m.box((x, y, .142), (.014, .14, .02), '#3a2012', rot=(0, 0, r), bevel=0)) for i, (x, y, r) in enumerate(((-.08, 0, 20), (.09, .03, -30), (.01, -.13, 60)))]
m = new('mat_swift'); m.cone((0, 0, .02), .008, .005, .36, '#fff0d0', n=5)
for i in range(7): z = .08 + i * .037; w = .09 * math.sin((i + 1.4) / 8.4 * math.pi); [m.box((s * w * .5, 0, z + .02), (w, .012, .036), ('#ffc94a', '#ee7a34')[i > 4], rot=(0, -s * 32, 0), bevel=.003) for s in (1, -1)]
m = new('mat_kotlin'); m.cone((0, 0, .02), .085, .085, .24, '#54407a', n=10, smooth=False); m.cone((0, 0, .08), .088, .088, .09, '#a0ff7a', n=10, smooth=False); m.cone((0, 0, .26), .035, .035, .035, '#e8e4f4', n=8)
m = new('mat_python'); m.box((0, 0, .06), (.2, .16, .1), '#8f9478', bevel=.02); m.box((0, 0, .19), (.15, .12, .17), '#f2c53d', bevel=.025, top='#ffe98a'); m.box((0, -.065, .22), (.1, .02, .03), '#6b4a1c', bevel=0); m.box((0, 0, .3), (.2, .14, .045), '#f2c53d', bevel=.01)
m = new('mat_ruby'); m.cone((0, 0, .02), .012, .13, .13, '#c8143c', n=8, smooth=False, top='#ff6a80'); m.cone((0, 0, .15), .13, .085, .05, '#ff6a80', n=8, smooth=False, top='#ffe0e6')
m = new('mat_vb'); [m.box((i * .012, i * .01, .03 + i * .018), (.32, .2, .012), ('#f0dcb0', '#e8f4ff', '#f8ecc8')[i], rot=(0, 0, i * 9 - 8), bevel=.002) for i in range(3)]; [m.box((-.11 + (i % 6) * .045, -.05 + (i // 6) * .05, .078), (.016, .03, .006), '#5a6a7a', rot=(0, 0, 10), bevel=0) for i in range(14) if i % 5 != 2]

built = {n: m.build(ao=.4, ao_len=.2, floor=False, keep=.4 if n.startswith(('staff_coil', 'bow')) else 1) for n, m in objs.items()}
export('gear2'); save_blend('gear2')
if PREVIEW:
    d = os.path.join(ROOT, 'public', 'assets', 'rpg'); os.makedirs(d, exist_ok=True)
    made = []
    for n, o in built.items():
        for p in built.values(): p.hide_render = p is not o
        for x in made: bpy.data.objects.remove(x)
        lo, hi = [Vector([f(v.co[i] for v in o.data.vertices) for i in range(3)]) for f in (min, max)]; long = (hi - lo).z > .75
        if n.startswith('bow'): o.data.transform(Matrix.Rotation(math.radians(-90), 4, 'Z')); o.data.update()   # seen from the side
        lo, hi = [Vector([f(v.co[i] for v in o.data.vertices) for i in range(3)]) for f in (min, max)]
        o.rotation_euler = (0, math.radians(42), 0) if long else (0, 0, 0)
        c = (lo + hi) / 2; c = Matrix.Rotation(math.radians(42), 3, 'Y') @ c if long else c
        made = studio(160, 160, c, 5, yaw=-18 if not long else 0, pitch=22 if not long else 6, clear=True, ortho=max((hi - lo).z * .95 if long else max(hi - lo) * 1.12, .3))
        shot(f'{sys.argv[-1]}/icon_{n}.png')
