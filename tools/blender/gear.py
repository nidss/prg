"""Weapons, potions and everything that drops: models, plus the inventory icons rendered from them."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

PREVIEW = '--' in sys.argv
Model.facet = .3
reset()
M, G, W, W2 = '#dfe8f2', '#f3b93f', '#7b4a2b', '#5a3420'
objs = {}
def new(name): objs[name] = m = Model(name); return m

def blade(m, z0, z1, w, t, col, tip=.16, edge='#ffffff'):
    """A flat blade along z with a bright edge and a ridge down the middle."""
    r = [(-w, z0), (-w * .92, z1 - tip), (0, z1), (w * .92, z1 - tip), (w, z0)]
    for s in (1, -1):
        mid = [m.bm.verts.new((0, s * t, z)) for z in (z0, z1 - tip)]; out = [m.bm.verts.new((x, 0, z)) for x, z in r]
        for v in mid: v[m.col] = (*rgb(col), 1)
        for v in out: v[m.col] = (*rgb(edge), 1)
        for f in ((out[0], out[1], mid[1], mid[0]), (out[1], out[2], mid[1]), (out[2], out[3], mid[1]), (out[3], out[4], mid[0], mid[1])):
            f = m.bm.faces.new(f if s < 0 else f[::-1])
def grip(m, z0=-.1, z1=.1, r=.022, pommel=G):
    m.cone((0, 0, z0), r, r, z1 - z0, W2, n=8)
    for i in range(4): m.cone((0, 0, z0 + .02 + i * .045), r * 1.18, r * 1.18, .016, W, n=8)
    m.ball((0, 0, z0 - .02), r * 1.7, pommel, n=8)

m = new('sword_wood'); grip(m, pommel=W); m.box((0, 0, .11), (.2, .05, .04), W, bevel=.012); m.box((0, 0, .4), (.075, .03, .56), '#c08a52', bevel=.012, top='#dba86c', taper=.8)
m = new('sword_iron'); grip(m); m.box((0, 0, .115), (.24, .055, .045), G, bevel=.015); blade(m, .13, .82, .048, .016, '#a9bace')
m = new('sword_rune'); grip(m, pommel='#46d8ff'); m.box((0, 0, .12), (.3, .06, .05), G, bevel=.015, rot=(0, 0, 0)); [m.cone((s * .14, 0, .12), .03, .003, .13, G, rot=(0, s * 28, 0), n=6) for s in (1, -1)]
blade(m, .14, 1.0, .068, .02, '#2f7fd6', tip=.24, edge='#9ff0ff'); m.ball((0, -.02, .13), .034, '#46d8ff', n=8); m.ball((0, .02, .13), .034, '#46d8ff', n=8)
m = new('staff_oak'); m.clay([Blob((0, 0, -.55), .022, (0, 0, .55), .027, color=W), Blob((0, 0, .55), .027, (.09, 0, .68), .025, color=W), Blob((.09, 0, .68), .025, (.05, 0, .82), .018, color=W), Blob((0, 0, .55), .027, (-.08, 0, .7), .02, color=W)], h=.016, k=.03); m.ball((0, 0, .74), .062, '#63e08c', top='#d8ffe2', n=10)
m = new('staff_star'); m.cone((0, 0, -.55), .022, .026, 1.12, '#4a2f8c', n=8, top='#7a52d0'); m.cone((0, 0, .54), .05, .075, .08, G, n=8)
for i in range(5):
    a = i * 72 + 90; x, z = math.cos(math.radians(a)), math.sin(math.radians(a)); m.cone((x * .05, 0, .78 + z * .05), .062, .002, .15, '#ffd84d', rot=(0, 90 - a, 0), n=4, smooth=False, top='#fff6c4', scale=(1, .7, 1))
m.ball((0, 0, .78), .07, '#fff0a0', n=10)
m = new('axe'); m.cone((0, 0, -.2), .024, .028, 1.0, W, n=8)
for s in (1, -1): m.prism([(s * .02, .5), (s * .2, .42), (s * .27, .6), (s * .2, .8), (s * .02, .7)], -.022, .022, '#9fb0c4', top='#f0f5fa')
m.cone((0, 0, .78), .03, .004, .16, M, n=6); m.cone((0, 0, .5), .04, .04, .22, G, n=8)
m = new('bow')
for s in (1, -1): m.clay([Blob((0, .0, 0), .028, (0, -.1, s * .26), .024, color=W), Blob((0, -.1, s * .26), .024, (0, .02, s * .5), .012, color='#a4683e'), Blob((0, .02, s * .5), .012, (0, -.03, s * .56), .012, color=G)], h=.014, k=.015)
m.cone((0, .02, -.5), .004, .004, 1.0, '#ffffff', n=4)

def potion(name, liquid, glow, shape):
    m = new(name)
    if shape == 'round': m.ball((0, 0, .15), .145, liquid, top=glow, n=14); m.ball((-.05, -.115, .2), .03, '#ffffff', scale=(1, .4, 1.4), rot=(0, 20, 0), n=8); z = .28
    else: m.cone((0, 0, .02), .15, .045, .27, liquid, n=14, top=glow); m.cone((0, 0, 0), .145, .15, .025, liquid, n=14); m.ball((-.055, -.085, .15), .024, '#ffffff', scale=(.8, .4, 1.8), rot=(0, 18, 0), n=8); z = .27
    m.cone((0, 0, z), .045, .045, .08, '#d9ecf5', n=10); m.cone((0, 0, z + .065), .062, .062, .025, '#eef8fc', n=10); m.cone((0, 0, z + .085), .042, .048, .06, '#b07a45', n=8, top='#d29a5e')
potion('potion_hp', '#d81f34', '#ff7d7d', 'round'); potion('potion_mp', '#2456d8', '#7db6ff', 'cone')
m = new('elixir'); potion('elixir', '#e0a11c', '#fff0a0', 'round')
m = new('coins')
for x, y, z, r in ((0, 0, 0, 0), (.01, 0, .03, 8), (-.01, .01, .06, 0), (.16, -.03, 0, 0), (.15, -.02, .03, 6), (-.11, -.12, .0, 0)): m.cone((x, y, z + .005), .085, .085, .026, '#e29a1e', n=16, rot=(r, 0, 0), top='#ffe07a'); m.cone((x, y, z + .03), .058, .058, .004, '#ffd152', n=16, rot=(r, 0, 0))
m = new('chip')  # a crafting material: a small processor
m.box((0, 0, .1), (.26, .26, .05), '#24506b', bevel=.012, top='#2f6f8f'); m.box((0, 0, .135), (.15, .15, .03), '#1b2733', bevel=.012, top='#34495c'); m.box((0, 0, .153), (.08, .08, .01), '#48e0c0', bevel=.003)
for i in range(4):
    for s in (1, -1): m.box((-.09 + i * .06, s * .145, .09), (.022, .05, .016), G, bevel=.004); m.box((s * .145, -.09 + i * .06, .09), (.05, .022, .016), G, bevel=.004)
m = new('core'); [m.cone((0, 0, .2), .13, .002, .2 * s, '#a02be0', rot=(0, 0 if s > 0 else 0, 0), n=6, smooth=False, top='#ff9bf0') for s in (1,)]; m.cone((0, 0, .02), .002, .13, .18, '#6a1fb0', n=6, smooth=False, top='#c052ff')
for k, col, trim, gem in (('suit_ranger', '#3f7d4e', '#a8652f', G), ('suit_knight', '#c9d6e6', G, '#48b8ff'), ('suit_mage', '#6b46b8', G, '#48e0ff'), ('suit_cloth', '#c98a9e', '#e8b7c6', '#ffffff')):
    m = new(k)
    ring = lambda z, rx, ry: [m.bm.verts.new((math.cos(a) * rx, math.sin(a) * ry, z)) for a in ((q + .5) * math.tau / 8 for q in range(8))]
    def band(z0, r0, z1, r1, c):
        a, b = ring(z0, *r0), ring(z1, *r1)
        for v in a + b: v[m.col] = (*rgb(c), 1)
        for q in range(8): m.bm.faces.new((a[q], a[(q + 1) % 8], b[(q + 1) % 8], b[q]))
        m.bm.faces.new(a[::-1]); m.bm.faces.new(b)
    band(0, (.215, .15), .05, (.205, .145), trim); band(.05, (.2, .14), .2, (.175, .115), col); band(.2, (.175, .115), .4, (.195, .125), col); band(.4, (.195, .125), .455, (.1, .08), col); band(.44, (.105, .085), .475, (.09, .07), trim)
    for s in (1, -1): m.box((s * .235, 0, .33), (.13, .15, .2), col, rot=(0, s * -38, 0), bevel=.02, taper=.8); m.box((s * .305, 0, .24), (.15, .17, .045), trim, rot=(0, s * -38, 0), bevel=.012)
    m.rock((0, -.13, .32), .045, gem, scale=(1, .6, 1.2), rough=0)
m = new('chest'); m.facet = 0; m.box((0, 0, .17), (.62, .42, .32), '#8a5230', bevel=.03, top='#a4683e'); m.clay([Blob((-.29, 0, .32), .21, (.29, 0, .32), .21, squash=(1, 1, .85), color='#a4683e'), Blob((0, 0, .1), .23, (0, 0, .1), .23, squash=(2, 2, .95), cut=True)], h=.03, k=.02)
for x in (-.22, .22): m.box((x, 0, .17), (.07, .45, .34), G, bevel=.012); m.clay([Blob((x - .02, 0, .32), .228, (x + .02, 0, .32), .228, squash=(1, 1, .85), color=G), Blob((x, 0, .1), .23, squash=(2, 2, .95), cut=True)], h=.028, k=.01)
m.box((0, -.225, .3), (.12, .04, .14), G, bevel=.02); m.box((0, -.25, .29), (.03, .02, .05), W2, bevel=.005)

built = {n: m.build(ao=.4, ao_len=.2, floor=False, keep=.4 if n.startswith(('staff_oak', 'bow')) else 1) for n, m in objs.items()}
export('gear'); save_blend('gear')
if PREVIEW:
    d = os.path.join(ROOT, 'public', 'assets', 'rpg'); os.makedirs(d, exist_ok=True)
    made = []
    for n, o in built.items():
        for p in built.values(): p.hide_render = p is not o
        for x in made: bpy.data.objects.remove(x)
        lo, hi = [Vector([f(v.co[i] for v in o.data.vertices) for i in range(3)]) for f in (min, max)]; long = (hi - lo).z > .75
        o.rotation_euler = (0, math.radians(42), 0) if long else (0, 0, 0)
        c = (lo + hi) / 2; c = Matrix.Rotation(math.radians(42), 3, 'Y') @ c if long else c
        made = studio(160, 160, c, 5, yaw=-18 if not long else 0, pitch=22 if not long else 6, clear=True, ortho=max((hi - lo).z * .8 if long else max(hi - lo) * 1.12, .3))
        shot(f'{sys.argv[-1]}/icon_{n}.png')
