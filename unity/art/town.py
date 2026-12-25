"""Goldport for the Unity version: the town's buildings with real edges and materials. blender -b -P town.py -- golang"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from made import *
which = sys.argv[sys.argv.index('--') + 1]; kit.reset()
import city
mix0 = city.mix
def mix_(a, b, t):   # planks wherever stone was mixed with the second wall colour
    if a == city.P.base and b == city.P.wall2: r = tuple(kit.rgb(b) * (.62 + .5 * t)); KIND[key(r)] = 'wood'; return r
    return follow(mix0)(a, b, t)
city.mix = mix_; city.dark, city.pale = follow(city.dark), follow(city.pale)
loft, ring, palette = city.loft, city.ring, city.palette
def loft_(m, rings, color, top=None, smooth=True, cap=True): vs = loft(m, rings, color, top, smooth, cap); stamp(m, vs, color); return vs
def ring_(m, x, y, z, R, r, color, tilt=(0, 0, 0), n=28, k=6, part=1., start=0.): c = len(m.bm.verts); ring(m, x, y, z, R, r, color, tilt, int(n * 1.6), max(8, k), part, start); stamp(m, list(m.bm.verts)[c:], color)
outline, drum, dome = city.outline, city.drum, city.dome
city.loft, city.ring = loft_, ring_; city.outline = lambda w, d, r, n=5: outline(w, d, r, 9)
city.drum = lambda m, x, y, z, r, h, color, top=None, b=.1, r2=None, n=20: drum(m, x, y, z, r, h, color, top, b, r2, max(40, n))
city.dome = lambda m, x, y, z, r, color, sq=1., top=None, n=20, k=6: dome(m, x, y, z, r, color, sq, top, 48, 14)
WOOD = dict(golang='#a9774a')
def palette_(wall, wall2, trim, base, roof, a, b, glass='#2c4058', metal='#a9b3bf', green='#5f8f4c'):
    wall2 = WOOD.get(which, wall2)
    for c, k in ((wall, 'plaster'), (wall2, 'wood'), (trim, 'plain'), (base, 'stone'), (roof, 'roof'), (glass, 'glass'), (metal, 'metal'), (green, 'leaf'), ('#4a3a2e', 'soil'), ('#24385e', 'glass'), ('#141c2c', 'glass'), ('#58b8d8', 'jelly'), ('#3f86b8', 'glass')): is_(c, k)
    palette(wall, wall2, trim, base, roof, a, b, glass, metal, green)
city.palette = palette_
def sprout(m, spots, size=1.):
    """Leaves around each (place, reach): the shader lights them from above."""
    c, t = kit.rgb('#3f6b2c'), kit.rgb('#8fbf56'); r = np.random.default_rng(len(m.bm.verts))
    for p0, q in spots:
        for i in range(int(150 * q / .3)):
            d = Vector(r.normal(size=3)).normalized(); d.z = abs(d.z); p = Vector(p0) + d * q * r.uniform(.45, 1); w = (d + Vector(r.normal(size=3)) * .6).normalized(); l = r.uniform(.11, .17) * size; e = w.cross(Vector((0, 0, 1)) + d * .3).normalized() * l * .36; k = min(1, .25 + .75 * d.z * r.uniform(.6, 1.2))
            vs = [m.bm.verts.new(v) for v in (p, p + w * l * .5 + e, p + w * l, p + w * l * .5 - e)]; m.bm.faces.new(vs[:3]); m.bm.faces.new((vs[0], vs[2], vs[3]))
            for v in vs: v[m.col] = (*(c + (t - c) * k), 1); v[m.made] = (CLASS['leaf'] + 1, 0, 0)
def green(m, x, y, z, w, d, n=6):
    """A planter full of real leaves."""
    m.box((x, y, z + .1), (w, d, .22), city.P.wall2, bevel=.03); m.box((x, y, z + .19), (w - .08, d - .08, .06), '#4a3a2e', bevel=.01); r = np.random.default_rng(n); g = .42; a, b = max(1, round(w / g)), max(1, round(d / g))
    sprout(m, [((x - w / 2 + (i + .5) * w / a, y - d / 2 + (j + .5) * d / b, z + .2), r.uniform(.2, .34)) for i in range(a) for j in range(b)])
rock = kit.Model.rock
def rock_(s, loc, r, color, scale=(1, 1, 1), seed=0, detail=1, rough=.25, top=None, rot=(0, 0, 0), smooth=False):
    if color == city.P.green: sprout(s, [(tuple(Vector(loc) - Vector((0, 0, .1))), r * 1.15)]); return []
    return rock(s, loc, r, color, scale, seed, max(3, detail), rough * .3, top, rot, True)
kit.Model.rock = rock_
city.green = green
all_ = city.city(which); obs = []
for m in all_:
    small = m.name in ('lamp', 'crate', 'barrel', 'bench', 'fence', 'signpost', 'board', 'flyer', 'spin', 'rail', 'pad')
    obs.append(build(m, detail=None if small else 1.1, reach=.4 if small else 1.3, deep=0 if m.name == 'spin' else .6, floor=m.name not in ('flyer', 'spin')))
print(' '.join(f'{o.name}:{tris(o)}' for o in obs)); fbx('town-' + which, obs)
