"""Weapons, potions and everything that drops: models, plus the inventory icons rendered from them."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import *

PREVIEW = '--' in sys.argv
Model.facet = .3
reset()
M, G, W, W2 = '#dfe8f2', '#f0b43c', '#7b4a2b', '#5a3420'
shiny(.85, M, G); shiny(.7, '#c4ccd8', '#a9bace', '#9fb0c4', '#f0f5fa')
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

def hilt(m, w=.15, gem='#d81f2c', c=G):
    """Grip, a guard with drooping round ends, and a stone in the middle."""
    loft(m, [((0, 0, z), .024 + .004 * (i % 2), W2 if i % 2 else W, '') for i, z in enumerate(np.linspace(-.1, .09, 9))], 10, 2); ball(m, (0, 0, -.125), .042, c, '', n=10)
    pipe(m, [(-w, 0, .145), (-w * .62, 0, .115), (0, 0, .125), (w * .62, 0, .115), (w, 0, .145)], [.032, .026, .036, .026, .032], c, '', n=8, sub=3)
    for s in (1, -1): ball(m, (s * w, 0, .15), .04, c, '', n=10)
    for y in (1, -1): star(m, (0, y * .03, .13), .062, c, '', (0, y, 0), n=2, r=.72, deep=.2); star(m, (0, y * .038, .13), .042, gem, '', (0, y, 0), n=2, r=.72, deep=.4)
m = new('sword_wood'); loft(m, [((0, 0, z), .026, W, '') for z in (-.12, 0, .1)], 10, 2); m.box((0, 0, .11), (.2, .06, .05), W, bevel=.02); m.box((0, 0, .38), (.1, .04, .5), '#c08a52', bevel=.018, top='#dba86c', taper=.8)
m = new('sword_iron'); hilt(m); blade(m, .15, .72, .098, .03, '#a9bace', tip=.17)
m = new('sword_rune'); grip(m, pommel='#46d8ff'); m.box((0, 0, .12), (.3, .06, .05), G, bevel=.015, rot=(0, 0, 0)); [m.cone((s * .14, 0, .12), .03, .003, .13, G, rot=(0, s * 28, 0), n=6) for s in (1, -1)]
blade(m, .14, 1.0, .068, .02, '#2f7fd6', tip=.24, edge='#9ff0ff'); m.ball((0, -.02, .13), .034, '#46d8ff', n=8); m.ball((0, .02, .13), .034, '#46d8ff', n=8)
m = new('staff_oak'); m.clay([Blob((0, 0, -.55), .022, (0, 0, .55), .027, color=W), Blob((0, 0, .55), .027, (.09, 0, .68), .025, color=W), Blob((.09, 0, .68), .025, (.05, 0, .82), .018, color=W), Blob((0, 0, .55), .027, (-.08, 0, .7), .02, color=W)], h=.016, k=.03); m.ball((0, 0, .74), .062, '#63e08c', top='#d8ffe2', n=10)
m = new('staff_star'); loft(m, [((0, 0, z), r, c, '') for z, r, c in ((-.2, .022, W), (0, .024, '#96602f'), (.36, .02, '#a86a30'))], 10, 2)
for z, r in ((-.2, .03), (.13, .03), (.17, .034), (.33, .036)): pipe(m, [(cos(a) * r * .7, sin(a) * r * .7, z) for a in np.linspace(0, math.tau, 10, endpoint=False)], .016, G, '', True, 6)
for y in (1, -1): star(m, (0, 0, .47), .165, shiny(.6, '#ffc531'), '', (0, y, 0), deep=.34, r=.52)
m = new('dagger'); loft(m, [((0, 0, z), .022, W2, '') for z in (-.07, 0, .07)], 8, 2); ball(m, (0, 0, -.09), .032, G, '', n=8)
pipe(m, [(-.1, 0, .13), (-.06, 0, .085), (0, 0, .09), (.06, 0, .085), (.1, 0, .13)], [.018, .022, .028, .022, .018], G, '', n=8, sub=3); blade(m, .1, .52, .055, .02, '#a9bace', tip=.3)
m = new('fist'); RD = '#c8202e'
for z, r, c in ((.03, .082, RD), (-.005, .09, RD)): pipe(m, [(cos(a) * r * .95, sin(a) * r * 1.05, z) for a in np.linspace(0, math.tau, 16, endpoint=False)], .021, c, '', True, 7)
loft(m, [((0, -.055, -.055), (.07, .026), G, ''), ((0, 0, -.072), (.082, .03), G, ''), ((0, .055, -.055), (.07, .026), G, '')], 12, 3)
for y in (-.055, 0, .055): m.cone((0, y, -.085), .026, .004, .05, G, rot=(180, 0, 0), n=8)
m = new('axe'); m.cone((0, 0, -.2), .024, .028, 1.0, W, n=8)
for s in (1, -1): m.prism([(s * .02, .5), (s * .2, .42), (s * .27, .6), (s * .2, .8), (s * .02, .7)], -.022, .022, '#9fb0c4', top='#f0f5fa')
m.cone((0, 0, .78), .03, .004, .16, M, n=6); m.cone((0, 0, .5), .04, .04, .22, G, n=8)
m = new('bow'); WD = shiny(.4, '#b8742c')
for s in (1, -1):
    pipe(m, [(0, -.015, s * .02), (0, -.06, s * .1), (0, -.1, s * .22), (0, -.075, s * .35), (0, -.015, s * .46), (0, -.005, s * .56), (0, -.05, s * .625), (0, -.1, s * .605), (0, -.095, s * .565)], [.03, .034, .037, .033, .026, .02, .018, .018, .02], WD, '', n=8, sub=3)
    for z, y, r in ((.115, -.066, .042), (.3, -.092, .04)): d = Vector((0, -.35 if z < .2 else .25, s)).normalized(); F = facing(d, (0, 1, 0)); [pipe(m, [P3_ + F @ Vector((cos(a) * r, 0, sin(a) * r)) for a in np.linspace(0, math.tau, 12, endpoint=False)], .013, G, '', True, 6) for P3_ in (Vector((0, y, s * z)), Vector((0, y - .01 * (z < .2), s * (z + .025))))]
loft(m, [((0, -.05, -.1), .042, W2, ''), ((0, -.018, -.04), .038, W, ''), ((0, -.018, .04), .038, W2, ''), ((0, -.05, .1), .042, W, '')], 10, 3); m.cone((0, .012, -.55), .005, .005, 1.1, '#f4ead8', n=4)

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
m = new('warp')  # a disc that opens the way home
C1, C2 = lit('#58e8ff'), lit('#c8fbff')
m.cone((0, 0, .0), .19, .2, .035, '#2b3350', n=6, smooth=False, top='#4a5680'); m.cone((0, 0, .035), .17, .13, .03, '#5b689c', n=6, smooth=False, top='#8a9ad0'); m.cone((0, 0, .062), .1, .1, .012, C1, n=20)
for i in range(6): a = i * math.tau / 6; m.box((math.cos(a) * .165, math.sin(a) * .165, .04), (.05, .035, .03), G, rot=(0, 0, math.degrees(a)), bevel=.006)
for i in range(20): a = i * math.tau / 20; m.box((math.cos(a) * .125, 0, .25 + math.sin(a) * .125), (.044, .026, .02), C1, rot=(0, 90 - math.degrees(a) + 90, 0), bevel=0)
m.prism([(-.062, .235), (0, .3), (.062, .235), (.04, .235), (.04, .185), (.014, .185), (.014, .222), (-.014, .222), (-.014, .185), (-.04, .185), (-.04, .235)], -.012, .012, C2)
m = new('core'); [m.cone((0, 0, .2), .13, .002, .2 * s, '#a02be0', rot=(0, 0 if s > 0 else 0, 0), n=6, smooth=False, top='#ff9bf0') for s in (1,)]; m.cone((0, 0, .02), .002, .13, .18, '#6a1fb0', n=6, smooth=False, top='#c052ff')
for k, col, trim, gem in (('suit_ranger', '#3c6e2c', G, G), ('suit_knight', '#2c4aa8', G, '#c8202e'), ('suit_mage', '#6f2c90', G, '#ee93c8'), ('suit_brawler', '#e2641c', G, '#1f9490'), ('suit_shadow', '#2e2450', G, '#b01f45'), ('suit_cloth', '#c98a9e', '#e8b7c6', '#ffffff')):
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

built = {n: m.build(ao=.4, ao_len=.2, floor=False, keep=.4 if n.startswith('staff_oak') else .6 if n == 'bow' else 1) for n, m in objs.items()}
export('gear'); save_blend('gear')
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
        made = studio(160, 160, c, 5, yaw=-18 if not long else 0, pitch=22 if not long else 6, clear=True, ortho=max((hi - lo).z * .8 if long else max(hi - lo) * 1.12, .3))
        shot(f'{sys.argv[-1]}/icon_{n}.png')
