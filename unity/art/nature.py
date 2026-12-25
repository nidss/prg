"""Trees with real leaves, boulders, cliffs, flowers, grass and the odd things that stand about in the land of each town,
for the Unity version. blender -b -P nature.py -- golang"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from made import *
from mathutils import noise
which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'golang'
kit.reset(); sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau; obs = []; rgb = kit.rgb; is_('#7a5a40', 'bark'); BARK = '#7a5a40'

used = {s['name'] for s in json.load(open(os.path.join(HERE, '..', 'game', 'Assets', 'World', which, 'world.json')))['spots']}

class Leaves:
    """Loose leaves with light that wraps around the whole crown."""
    def __init__(s): s.v, s.n, s.c, s.f, s.k = [], [], [], [], []
    def leaf(s, p, way, up, l, w, c, n, kind='leaf', tip=None, fold=.25):
        side = way.cross(up).normalized() * w; i = len(s.v); mid = p + way * l * .5 - up * w * fold
        s.v += [p, mid + side, p + way * l - up * l * .12, mid - side]; s.n += [n] * 4; s.c += [c, c, c if tip is None else tip, c]; s.k += [CLASS[kind]] * 4; s.f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    def add(s, verts, faces, cols, normals, kind): i = len(s.v); s.v += [Vector(v) for v in verts]; s.n += [Vector(n) for n in normals]; s.c += [np.array(c) for c in cols]; s.k += [CLASS[kind]] * len(verts); s.f += [tuple(a + i for a in f) for f in faces]
    def object(s, name, body=None):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); c = np.ones((len(s.v), 4)); c[:, :3] = np.array(s.c)
        me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.clip(c, 0, 1).ravel()); me.color_attributes.active_color_name = 'col'; idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx)
        me.uv_layers.new(name='uv'); me.uv_layers.new(name='made').data.foreach_set('uv', np.stack([np.array(s.k) + .5, np.zeros(len(s.k))], -1)[idx].ravel()); me.normals_split_custom_set_from_vertices([n.normalized() for n in s.n]); me.materials.append(bpy.data.materials.get('surface') or bpy.data.materials.new('surface'))
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        if body: bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); body.name = name; ob = body
        obs.append(ob); return ob

def tree(name, seed, H, R, flat, n, dark, mid, light, size=.21, bend=0., bark=BARK, root='#64482f', more=None):
    """A stout trunk that forks into clumps of leaves; the _far one has fewer and bigger leaves."""
    is_(bark, 'bark'); clumps = []; r = np.random.default_rng(seed); top = Vector((bend, 0, H))
    for i in range(9): a = i * 2.4 + r.uniform(-.3, .3); u = (i + .5) / 9 * 1.5 - .5; q = math.sqrt(max(0, 1 - u * u)) * .72; clumps.append((top + Vector((cos(a) * q * R, sin(a) * q * R, u * R * flat * .9)), R * r.uniform(.42, .56)))
    clumps.append((top + Vector((0, 0, R * .1)), R * .68)); lo, hi = H - R * flat, H + R * flat * 1.15
    for far in (0, 1):
        m = kit.Model('trunk'); m.stuff = 'bark'; m.fine = 1.; B = kit.Blob; fork = H - R * .45
        m.clay([B((0, 0, 0), .24, (0, 0, .5), .17, color=bark), B((0, 0, .5), .17, (bend * .8, 0, fork), .12, color=bark)] + [B((cos(a) * .14, sin(a) * .14, .16), .11, (cos(a) * .46, sin(a) * .46, -.03), .05, color=root) for a in (.4, 1.9, 3.4, 4.9)] + [B((bend * .8, 0, fork - .1), .09, tuple(c[0] - Vector((0, 0, .1))), .035, color=bark) for c in clumps[:7]], h=.05 if not far else .1, k=.07)
        body = build(m, sharp=80, deep=.5, reach=.6, weighted=False, keep=.6 if not far else .5); L = Leaves(); r = np.random.default_rng(seed + 5); cd, cm, cl = rgb(dark), rgb(mid), rgb(light); big = 2.05 if far else 1.
        for c, q in clumps:   # a dark heart, so that nothing shows through
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1 if far else 2, radius=q * .8); vs = [c + Vector((v.co.x, v.co.y, v.co.z * flat)) * (1 + .12 * noise.noise(v.co * 3)) for v in bm.verts]; bm.verts.ensure_lookup_table(); L.add(vs, [[v.index for v in f.verts] for f in bm.faces], [cd * .8] * len(vs), [(v - top + Vector((0, 0, .3))) for v in vs], 'leaf'); bm.free()
        total = sum(q * q for _, q in clumps)
        for c, q in clumps:
            for i in range(int(n / (4.6 if far else 1) * q * q / total)):
                d = Vector(r.normal(size=3)).normalized(); p = c + Vector((d.x, d.y, d.z * flat)) * q * r.uniform(.78, 1.04)
                if any((p - o).length < w * .74 for o, w in clumps if o is not c): continue
                out = (p - top).normalized(); hang = (d * .75 + Vector((0, 0, -.55)) + Vector(r.normal(size=3)) * .45).normalized(); t = (p.z - lo) / (hi - lo); t = t * .7 + .3 * r.uniform(0, 1); inner = min(1, (p - top).length / R); k = cd + (cm - cd) * min(1, t * 2) if t < .5 else cm + (cl - cm) * (t * 2 - 1); k = k * (.62 + .42 * inner) * r.uniform(.9, 1.1)
                l = size * big * r.uniform(.8, 1.25); L.leaf(p, hang, d, l, l * .34, k, out * .75 + d * .45 + Vector((0, 0, .18)), tip=k * 1.12)
        if more: more(L, far, clumps)
        L.object(name + ('_far' if far else ''), body)

def fir(name, H=1., W=1., dark='#17402f', mid='#2f6b45', light='#78a968', bark=BARK, snow=None, rows=11):
    """A fir with drooping boughs, or a cypress when it is narrow; snow lies on the ends."""
    is_(bark, 'bark')
    for far in (0, 1):
        m = kit.Model('trunk'); m.stuff = 'bark'; m.cone((0, 0, 0), .2, .03, 4.1 * H, bark, n=6 if not far else 4); body = build(m, sharp=80, weighted=False, reach=.5); L = Leaves(); r = np.random.default_rng(3); cd, cm, cl = rgb(dark), rgb(mid), rgb(light)
        rows_ = rows if not far else max(6, int(rows * .65))
        for j in range(rows_):
            u = j / (rows_ - 1); z = (.72 + 3.45 * u ** .95) * H; R = (1.32 * (1 - u) ** .85 + .08) * W; cnt = max(4, int((15 - 9 * u) / (1.4 if far else 1)))
            for i in range(cnt):
                a = i * tau / cnt + j * .7 + r.uniform(-.12, .12); d = Vector((cos(a), sin(a), 0)); ln = R * r.uniform(.85, 1.1); steps = 7 if not far else 3
                for s in range(steps):
                    v = (s + .5) / steps; p = d * ln * v + Vector((0, 0, z - .34 * ln * v * v)); q = d + Vector((0, 0, -.55 * v)); wide = .17 * (1.25 - v) * (1.7 if far else 1)
                    for w in (-1, 0, 1):
                        way = (Matrix.Rotation(w * .75, 3, 'Z') @ q).normalized(); t = min(1, v * .9 + u * .25); k = (cd + (cm - cd) * min(1, t * 1.6) if t < .62 else cm + (cl - cm) * (t - .62) / .38) * r.uniform(.88, 1.1); k = k + (rgb(snow) - k) * min(1, max(0, v * 1.7 - .42) + .15 * r.uniform(0, 1)) if snow else k; L.leaf(p, way, Vector((0, 0, 1)), ln / steps * 1.9 + .1, wide * .55, k, d * .55 + Vector((0, 0, .85)), tip=k * 1.15)
        L.object(name + ('_far' if far else ''), body)

def shrub(name, seed, blobs, n, dark, light, size=.12, more=None):
    L = Leaves(); r = np.random.default_rng(seed); cd, cl = rgb(dark), rgb(light); mid = Vector((0, 0, .2))
    for x, y, z, q in blobs:
        c = Vector((x, y, z)); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=q * .8); vs = [c + v.co for v in bm.verts]; bm.verts.ensure_lookup_table(); L.add(vs, [[v.index for v in f.verts] for f in bm.faces], [cd * .6] * len(vs), [v - mid for v in vs], 'leaf'); bm.free()
        for i in range(int(n * q)):
            d = Vector(r.normal(size=3)).normalized(); d.z = abs(d.z) * .9 + d.z * .1; p = c + d * q * r.uniform(.8, 1.03); t = min(1, max(0, p.z / .75)) * .75 + .25 * r.uniform(0, 1); k = (cd + (cl - cd) * t) * r.uniform(.88, 1.1); l = size * r.uniform(.8, 1.3); L.leaf(p, (d + Vector(r.normal(size=3)) * .5).normalized(), d, l, l * .36, k, (p - mid) * 1.5 + Vector((0, 0, .5)), tip=k * 1.12)
    if more: more(L, r)
    L.object(name)
def dots(L, r, paint='#c22a35'):
    for i in range(16):
        a, u = i * 2.4, r.uniform(.15, .95); q = math.sqrt(1 - u * u); c = Vector((cos(a) * q * .57, sin(a) * q * .48, .3 + u * .44)); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.045); vs = [c + v.co for v in bm.verts]; bm.verts.ensure_lookup_table(); L.add(vs, [[v.index for v in f.verts] for f in bm.faces], [rgb(paint)] * len(vs), [v.co for v in bm.verts], 'jelly'); bm.free()
heap = [(0, 0, .34, .42), (.36, .1, .27, .32), (-.36, -.05, .29, .33), (.05, -.28, .23, .3), (0, .28, .27, .3)]

def boulder(name, seed, parts, base, top, moss=None, cuts=11, sub=4, scale=.9, on='grass'):
    """Rock broken along flat faces, weathered, with moss where rain stays."""
    r = np.random.default_rng(seed); m = kit.Model(name)
    for (x, y, z), q, s in parts:
        vs = bmesh.ops.create_icosphere(m.bm, subdivisions=sub, radius=1)['verts']; planes = [(Vector(r.normal(size=3)).normalized(), r.uniform(.66, .92)) for _ in range(cuts)]; o = Vector(r.uniform(0, 50, 3))
        for v in vs:
            p = v.co.copy()
            for n, d in planes:
                k = p.dot(n) - d
                if k > 0: p -= n * k * .93
            p *= 1 + .07 * noise.fractal(p * 1.7 + o, 1., 2., 3) + .018 * noise.noise(p * 9 + o); v.co = Vector((p.x * s[0] * q + x, p.y * s[1] * q + y, p.z * s[2] * q + z))
        a, b = rgb(base), rgb(top)
        m.bm.normal_update()
        for v in vs:
            t = min(1, max(0, .5 + v.normal.z * .5 + .3 * noise.noise(v.co * 1.4 + o))); c = a + (b - a) * t; k = 0
            if moss and v.normal.z > .55 and noise.noise(v.co * scale + o) > -.12: c = rgb(moss) * (.85 + .3 * noise.noise(v.co * 5)); k = 1
            v[m.col] = (*c, 1); v[m.made] = (CLASS[on if k else 'stone'] + 1, 0, 0)
    obs.append(build(m, sharp=60, deep=.65, reach=.8 * max(q for _, q, _ in parts), weighted=False, jitter=0))

from mathutils import Euler
UP = Vector((0, 0, 1)); B = kit.Blob
def frond(L, o, a, ln, up, droop, dark, light, wide, pairs=16, thin=.13, r=None):
    """One bent stem with leaflets on both sides."""
    d = Vector((cos(a), sin(a), 0)); side = Vector((-sin(a), cos(a), 0)); o = Vector(o); at = lambda t: o + d * ln * t + UP * (up * t - droop * t * t); cd, cl = rgb(dark), rgb(light)
    for i in range(6): p, q = at(i / 6), at((i + 1) / 6); w = side * .022 * (1.1 - i / 6) * (wide / .5) ** .5; L.add([p - w, p + w, q + w * .8, q - w * .8], [(0, 1, 2), (0, 2, 3)], [cl * .8] * 4, [UP] * 4, 'leaf')
    for i in range(pairs):
        t = (i + .6) / pairs; p = at(t); g = (at(min(1, t + .04)) - at(t - .04)).normalized(); l = wide * max(.22, sin(pi * min(1, t * .88 + .1))) ** .7
        for s in (1, -1): k = (cd + (cl - cd) * min(1, .2 + .8 * t)) * (r.uniform(.88, 1.12) if r is not None else 1); w = (side * s + g * .75 - UP * (.3 + .3 * t)).normalized(); L.leaf(p, w, g.cross(w) * s if (g.cross(w) * s).z > 0 else -g.cross(w) * s, l, l * thin, k, UP * .8 + d * .35 + side * s * .25, tip=k * 1.12, fold=.12)
def palm(name, H, dark, light, bend=.5, n=10, ln=1.9, bark='#8a6a48', nuts=None, wide=.62, pairs=20, thin=.075):
    is_(bark, 'bark')
    for far in (0, 1):
        m = kit.Model('trunk'); m.stuff = 'bark'; r = np.random.default_rng(int(H * 100)); k = 10 if not far else 5
        for i in range(k): u = i / k; m.cone((bend * u * u, 0, H * u - .03), .19 - u * .07, .225 - u * .08, H / k * 1.1, bark, n=8 if not far else 4, rot=(0, math.degrees(math.atan(2 * bend * u / H)), 0))
        if nuts: is_(nuts, 'wood'); [m.ball((bend + cos(a) * .17, sin(a) * .17, H - .12), .12, nuts) for a in (0, 2.1, 4.2)]
        body = build(m, sharp=60, reach=.4, weighted=False); L = Leaves()
        for i in range(n): a = i * tau / n + r.uniform(-.15, .15); q = i % 3; frond(L, (bend + cos(a) * .07, sin(a) * .07, H), a, ln * (1.05 - .1 * q), (.5, .95, .2)[q] * ln * .5, ln * (.85, .75, .8)[q], dark, light, wide, pairs if not far else 7, thin if not far else thin * 2.6, r)
        L.object(name + ('_far' if far else ''), body)
def fern(name, dark, light, n=11, ln=.72, wide=.2, dots_=None):
    L = Leaves(); r = np.random.default_rng(len(name)); [frond(L, (0, 0, .04), i * tau / n + r.uniform(-.2, .2), ln * r.uniform(.75, 1.05), .7 * r.uniform(.7, 1.2), .55, dark, light, wide, 11, .2, r) for i in range(n)]
    if dots_: dots(L, r, dots_)
    L.object(name)
def blades(name, n, dark, light, hi=1.1, spread=.3, wide=.02, lean=.28, tails=None):
    """Reeds or sharp dry grass, with brown tails when they grow by water."""
    L = Leaves(); r = np.random.default_rng(n); cd, cl = rgb(dark), rgb(light)
    for i in range(n):
        a, q = r.uniform(0, tau), spread * math.sqrt(r.uniform(0, 1)); p = Vector((cos(a) * q, sin(a) * q, -.03)); h = hi * r.uniform(.55, 1.1); d = Vector((cos(a), sin(a), 0)) * h * lean * r.uniform(.4, 1.4); t = r.uniform(0, pi); s = Vector((cos(t), sin(t), 0)) * wide; vs, cs = [], []
        for j in range(4): u = j / 4; o = p + d * u * u + UP * h * u; vs += [o - s * (1 - u * .7), o + s * (1 - u * .7)]; cs += [cd + (cl - cd) * u] * 2
        vs.append(p + d + UP * h * .95); cs.append(cl * 1.1); L.add(vs, [f for j in range(3) for f in ((2 * j, 2 * j + 1, 2 * j + 3), (2 * j, 2 * j + 3, 2 * j + 2))] + [(6, 7, 8)], cs, [UP + d * .5] * 9, 'grass')
    if not tails: return L.object(name)
    is_(tails, 'cloth'); is_('#7a8a4a', 'leaf'); m = kit.Model(name)
    for x, y, z in ((.12, .1, 1.05), (-.17, .02, .92), (.06, -.2, .98), (-.05, .2, .82)): m.cone((x, y, 0), .012, .01, z, '#7a8a4a', n=5); m.cone((x, y, z - .02), .045, .045, .26, tails, n=10); m.cone((x, y, z + .24), .01, .004, .12, '#7a8a4a', n=5)
    L.object(name, build(m, sharp=60, reach=.2, weighted=False))
def cactus(name, parts, color, flower=None):
    """Ribbed columns with thorns."""
    is_(color, 'leather'); L = Leaves(); r = np.random.default_rng(5)
    for a, b, q in parts:   # each part runs from a to b and is q thick
        a, b = Vector(a), Vector(b); w = (b - a).normalized(); x = w.cross(Vector((.3, 1, .1))).normalized(); y = w.cross(x); h = (b - a).length; N, K = 36, max(5, int(h / .16)); vs, ns, cs, fs = [], [], [], []
        for j in range(K + 1):
            u = j / K; e = min(1, math.sqrt(max(0, 1 - max(0, 1 - (h - u * h) / q) ** 2))) if u * h > h - q else 1
            for i in range(N): t = i * tau / N; rib = cos(t * 12); d = x * cos(t) + y * sin(t); vs.append(a + w * h * u + d * q * e * (1 + .075 * rib)); ns.append((d + w * (1 - e)).normalized()); cs.append(rgb(color) * (.72 + .28 * (rib * .5 + .5)) * (.8 + .3 * u))
        fs = [f for j in range(K) for i in range(N) for f in ((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N), (j * N + i, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))]; L.add(vs, fs, cs, ns, 'leather')
        for j in range(1, K, 1):
            for i in range(0, 12): t = i * tau / 12; d = x * cos(t) + y * sin(t); p = a + w * h * j / K + d * q * 1.07; [L.leaf(p, (d + w * z + x * .3 * z).normalized(), w, .075, .004, rgb('#e8dcb8'), d, 'plain') for z in (-.5, .6)] if h * j / K < h - q else 0
        if flower: [L.leaf(b, (w * .8 + x * cos(k) + y * sin(k)).normalized(), w, .15, .05, rgb(flower) * .85, w, 'cloth', rgb(flower)) for k in np.arange(0, tau, .7)]
    L.object(name)
def shards(name, seed, H, dark, mid, light, bark, n=26, R=1.25):
    """A bare trunk that carries splinters of ruby where others have leaves."""
    [is_(c, 'glass') for c in (dark, mid, light)]; is_(bark, 'bark')
    for far in (0, 1):
        r = np.random.default_rng(seed); m = kit.Model('trunk'); m.stuff = 'bark'; top = Vector((.1, 0, H)); ways = []
        for i in range(n): a, e = i * 2.4, .1 + 1.35 * (i / n) ** .8; ways.append((Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e))), r.uniform(.72, 1.08) * R, r.uniform(.1, .17)))
        m.clay([B((0, 0, 0), .24, (.05, 0, H * .5), .15, color=bark), B((.05, 0, H * .5), .15, tuple(top), .12, color=bark)] + [B((cos(a) * .12, sin(a) * .12, .14), .1, (cos(a) * .42, sin(a) * .42, -.03), .04, color=bark) for a in (.4, 2.5, 4.6)] + [B(tuple(top - UP * .2), .08, tuple(top + d * l * .55), .03, color=bark) for d, l, _ in ways[::3]], h=.055 if not far else .1, k=.05)
        for d, l, q in ways[::1 if not far else 2]:
            e = d.to_track_quat('Z', 'X').to_euler(); rot = tuple(math.degrees(v) for v in e); p = top + d * l * .3; q *= 1 if not far else 1.4; m.cone(tuple(p), q * .5, q, l * .5, dark, rot=rot, n=6, smooth=False, top=mid); m.cone(tuple(p + d * l * .5), q, .004, l * .32, mid, rot=rot, n=6, smooth=False, top=light)
        o = build(m, sharp=25, deep=.45, reach=.6, weighted=False); o.name = name + ('_far' if far else ''); obs.append(o)
def bare(name, bark, snow=None):
    """A leafless tree, with snow along its boughs when there is any."""
    is_(bark, 'bark')
    for far in (0, 1):
        r = np.random.default_rng(12); m = kit.Model('trunk'); m.stuff = 'bark'; bl, tips = [B((0, 0, 0), .21, (.06, 0, 1.3), .13, color=bark)] + [B((cos(a) * .12, sin(a) * .12, .14), .1, (cos(a) * .42, sin(a) * .42, -.03), .04, color=bark) for a in (.4, 2.5, 4.6)], []
        def grow(p, d, l, q, k):
            e = p + d * l; bl.append(B(tuple(p), q, tuple(e), q * .62, color=bark)); tips.append((p, e, q))
            if k: [grow(e if j else p + d * l * .6, (d + Vector(r.normal(size=3)) * .55 + UP * .12).normalized(), l * r.uniform(.62, .8), q * .6, k - 1) for j in range(3 if not far else 2)]
        [grow(Vector((.06, 0, 1.2)), Vector((cos(a), sin(a), 1.25)).normalized(), .85, .1, 2) for a in (.3, 2.3, 4.4)]
        m.clay(bl, h=.04 if not far else .08, k=.03); body = build(m, sharp=80, deep=.4, reach=.4, weighted=False, keep=.5); L = Leaves()
        if snow:
            for p, e, q in tips: s = (e - p).cross(UP).normalized() * q * .8; h = UP * q * .75; L.add([p + s * .9 + h * .4, p + h * 1.35, p - s * .9 + h * .4, e + s * .5 + h * .2, e + h * .85, e - s * .5 + h * .2], [(0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2)], [rgb(snow) * .92, rgb(snow), rgb(snow) * .92] * 2, [s + UP, UP, UP - s] * 2, 'plain')
        L.object(name + ('_far' if far else ''), body) if snow else (setattr(body, 'name', name + ('_far' if far else '')), obs.append(body))
def strands(dark, light, n=26):
    """Leaves that hang in long threads from the rim of a crown."""
    def f(L, far, clumps):
        r = np.random.default_rng(3); cd, cl = rgb(dark), rgb(light)
        for i in range(n if not far else n // 2):
            c, q = clumps[i % 9]; a = r.uniform(0, tau); p = c + Vector((cos(a) * q * .85, sin(a) * q * .85, -q * .2)); ln = r.uniform(.6, 1.3); k = 14 if not far else 5
            for j in range(k): t = j / k; w = Vector((cos(j * 2.4), sin(j * 2.4), -1.1)).normalized(); L.leaf(p - UP * ln * t, w, Vector((w.x, w.y, .4)).normalized(), .15 * (1 if not far else 2), .03 * (1 if not far else 2), (cd + (cl - cd) * (.3 + .6 * t)) * r.uniform(.9, 1.1), Vector((cos(a), sin(a), .5)))
    return f
def fruit(c, n=34, size=.05):
    def f(L, far, clumps):
        if far: return
        r = np.random.default_rng(9); is_(c, 'jelly')
        for i in range(n):
            p, q = clumps[i % len(clumps)]; d = Vector(r.normal(size=3)).normalized(); d.z = abs(d.z) * .6 - .2; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size); o = p + d.normalized() * q * 1.0; vs = [o + v.co for v in bm.verts]; bm.verts.ensure_lookup_table(); L.add(vs, [[v.index for v in f_.verts] for f_ in bm.faces], [rgb(c)] * len(vs), [v.co for v in bm.verts], 'jelly'); bm.free()
    return f
def roots(bark):   # stands on stilts in the water
    def f(L, far, clumps):
        for a in np.arange(0, tau, .9):
            d = Vector((cos(a), sin(a), 0)); P = [UP * 1.25 + d * .1, UP * .95 + d * .5, UP * .45 + d * .85, UP * -.1 + d * .95]
            for p, q in zip(P, P[1:]):
                w = (q - p).normalized(); x = w.cross(UP).normalized(); y = w.cross(x); vs = [c + (x * cos(t) + y * sin(t)) * .055 for c in (p, q) for t in np.arange(0, tau, tau / 6)]; L.add(vs, [g for i in range(6) for g in ((i, (i + 1) % 6, 6 + (i + 1) % 6), (i, 6 + (i + 1) % 6, 6 + i))], [rgb(bark) * .9] * 12, [(x * cos(t) + y * sin(t)) for _ in (0, 1) for t in np.arange(0, tau, tau / 6)], 'bark')
    return f
def rocks(base, top, moss=None, cliff=None, on='grass'):
    boulder('rock_a', 3, [((0, 0, .28), .85, (1.15, .95, .75)), ((.85, -.35, .12), .33, (1, 1, .8))], base, top, moss, on=on); boulder('rock_b', 4, [((0, 0, .45), .85, (.9, 1.1, 1.15)), ((-.7, .45, .1), .3, (1, 1, .8))], base, top, moss if on != 'grass' else None, on=on); boulder('rock_c', 5, [((0, 0, .2), .85, (1.6, 1.2, .6)), ((1.0, -.6, .1), .28, (1, 1, .8))], base, top, moss, on=on)
    boulder('cliff', 30, [((0, 0, 2.2), 2.7, (1.2, 1, 1.4)), ((2.6, .4, 1.4), 2.1, (1.1, 1, 1.25)), ((-2.5, .3, 1.7), 2.2, (1.1, 1, 1.35)), ((.8, -1.3, .8), 1.6, (1.4, 1, 1))], *(cliff or (base, top)), moss, 14, 4, .35, on)
def thing(name, f, sharp=45, reach=.5): m = kit.Model(name); f(m); obs.append(build(m, sharp=sharp, reach=reach, weighted=False)); return m
extra = lambda: None

# --- the ten lands: their greens (or not), what grows there and what stands about ------------------------------------
LOOK = dict(golang=dict(grass=('#39591f', '#93b552'), gem=('#6a48b8', '#a88ae0', '#d8c8f4')),
    css=dict(grass=('#4f7a62', '#a0bfa0'), gem=('#a85c86', '#cf94b4', '#ecd2e0'), petals=dict(flower_a=('#e4dcc0', '#c89848'), flower_b=('#c47898', '#ecd8b0'), flower_c=('#7c9cc4', '#ece0b8'))),
    perl=dict(grass=('#847338', '#c8b67e'), gem=('#3f8c8a', '#86c4bc', '#dcefe8'), petals=dict(flower_a=('#ecdcb4', '#c88a3a'), flower_b=('#d0685a', '#f0d090'))),
    php=dict(grass=('#456634', '#a4b668'), gem=('#4c7a6c', '#88b8a0', '#d0e8d4')), java=dict(grass=('#5c5f2c', '#b8a350'), gem=('#a8341a', '#e87a34', '#ffd08a')),
    swift=dict(grass=('#84682c', '#cdb468'), gem=('#4a7a9c', '#88b4cc', '#d4e6ec'), petals=dict(flower_a=('#f0e4c8', '#c87a2c'), flower_b=('#d8803c', '#f0d8a0'), flower_c=('#c0564c', '#ecd098'))),
    kotlin=dict(grass=('#474a80', '#8f8bb8'), gem=('#5a48a0', '#948ad0', '#d4ccf0'), petals=dict(flower_a=('#d8d0ec', '#c8a050'), flower_b=('#b868a8', '#ecd4a8'), flower_c=('#6c84cc', '#e4dcb8'))),
    python=dict(grass=('#1f5a30', '#80b056'), gem=('#2f7c58', '#70b48c', '#c8ead0'), petals=dict(flower_b=('#d86a48', '#f4dc90'), flower_c=('#c8a83c', '#8a5a2c'))),
    ruby=dict(grass=('#844438', '#c8986e'), gem=('#8c1c38', '#cc4c64', '#f4b8c0'), petals=dict(flower_a=('#e8cdb0', '#b0603c'), flower_b=('#c04858', '#ecc890'), flower_c=('#c87848', '#f0dca8'))),
    vb=dict(grass=('#78909e', '#b8c6ce'), gem=('#4482ac', '#8cbcd8', '#dceef4')))[which]

def golang():
    tree('tree_a', 1, 2.95, 1.45, .86, 3300, '#35662b', '#5c9a38', '#a4cc58'); tree('tree_b', 7, 3.5, 1.8, .74, 4300, '#2c5c30', '#4a8a3e', '#8dbd58', .23, .15); tree('tree_c', 4, 2.7, 1.25, .84, 2700, '#a34a68', '#df8fa8', '#fbd3dc', .19); tree('tree_d', 9, 3.0, 1.45, .84, 3200, '#a34c20', '#d2802e', '#f0bf58'); fir('pine')
    shrub('bush', 2, heap, 330, '#2b5a28', '#93bd55'); shrub('berry', 6, heap[:4], 300, '#24502c', '#7aa850', .11, dots); rocks('#5d5a5c', '#a39e96', '#6d8c40', ('#57504c', '#a4978a'))
def css():   # a painter's box, in chalk
    P = dict(bark='#7c6660', root='#6a5650'); tree('tree_a', 1, 2.8, 1.4, .92, 3000, '#8a4868', '#ba7c98', '#dcb0c2', **P); tree('tree_b', 7, 3.1, 1.55, .9, 3500, '#3c7466', '#6ca28e', '#a8ccb8', **P); tree('tree_c', 4, 2.6, 1.25, .92, 2700, '#94743c', '#c0a266', '#dcca98', .19, **P); tree('tree_d', 9, 3.0, 1.45, .92, 3200, '#584a88', '#8678b0', '#b6acd2', **P); fir('pine', .95, 1.05, '#34605e', '#5c9088', '#9cc2b4', '#7c6660')
    shrub('bush', 2, heap, 320, '#7c4a68', '#c898b4'); shrub('berry', 6, heap[:4], 300, '#3c7060', '#98c4ae', .11, lambda L, r: dots(L, r, '#b85a80')); rocks('#686078', '#a69eb4', '#6c9c84')
    def pencils(m):
        [is_(c, 'wood') for c in ('#d8b48c', '#c27c94', '#c8a45c', '#6c94b8')]
        def pencil(x, y, r, h, c, rot): R = Euler([math.radians(a) for a in rot]).to_matrix(); at = lambda k: tuple(Vector((x, y, -.3)) + R @ Vector((0, 0, k))); m.cone(at(0), r, r, h * .8, c, rot=rot, n=6, smooth=False); m.cone(at(h * .8), r, r * .28, h * .15, '#d8b48c', rot=rot, n=18, smooth=False); m.cone(at(h * .95), r * .28, .01, h * .055, c, rot=rot, n=18, smooth=False)
        pencil(0, 0, .3, 3.0, '#c27c94', (6, 10, 0)); pencil(.7, .3, .26, 2.3, '#c8a45c', (-10, 24, 0)); pencil(-.6, .2, .28, 2.6, '#6c94b8', (8, -22, 0))
    global extra; extra = lambda: thing('pencils', pencils, 25)
def perl():   # an oasis
    palm('tree_a', 3.5, '#3c6a34', '#a4b45c', .5); palm('tree_b', 2.6, '#4a7236', '#bcc068', .9, 9, 1.65); palm('tree_c', 4.4, '#2f6640', '#8cac5c', .3, 11, 2.0, nuts='#8a4a2c')
    cactus('tree_d', [((0, 0, -.1), (0, 0, 2.6), .27), ((.15, 0, .95), (.78, 0, 1.05), .16), ((.75, 0, 1.0), (.8, 0, 1.95), .165), ((-.15, 0, 1.3), (-.66, .05, 1.4), .14), ((-.64, .05, 1.35), (-.7, .05, 2.15), .145)], '#5c8450', '#d8607c'); cactus('pine', [((0, 0, -.1), (0, 0, 3.3), .31), ((.2, 0, 1.4), (.95, 0, 1.6), .18), ((.92, 0, 1.5), (.96, 0, 2.7), .185)], '#587c50', '#e0b04c')
    blades('bush', 46, '#7a7038', '#ccbc80', .75, .16, .014, .75); cactus('berry', [((0, 0, -.05), (0, 0, .52), .24), ((.34, .1, -.05), (.36, .1, .34), .17), ((-.3, .14, -.05), (-.32, .16, .28), .15)], '#648a56', '#d8607c'); rocks('#94714e', '#cca97a')
    def tent(m):
        [is_(c, 'cloth') for c in ('#b8604c', '#e0cda4', '#5c3a34')]; is_('#8a6440', 'wood')
        for i in range(4):
            a = i * tau / 4 + tau / 8; b = a + tau / 4; P0, P1, T = Vector((cos(a) * 2.2, sin(a) * 2.2, .02)), Vector((cos(b) * 2.2, sin(b) * 2.2, .02)), Vector((0, 0, 2.75)); K = 12
            vs = [[m.bm.verts.new((P0 + (P1 - P0) * u / K) * (1 - t / 8) + T * (t / 8) + Vector((0, 0, -.34 * sin(pi * t / 8) - .05 * sin(pi * u / K * 1) * (1 - t / 8)))) for u in range(K + 1)] for t in range(8)]
            for t, row in enumerate(vs):
                for u, v in enumerate(row): c = '#b8604c' if u // 2 % 2 == 0 else '#e0cda4'; v[m.col] = (*rgb(c), 1); v[m.made] = (CLASS['cloth'] + 1, 0, 0)
            tip = m.bm.verts.new(T); tip[m.col] = (*rgb('#b8604c'), 1); tip[m.made] = (CLASS['cloth'] + 1, 0, 0)
            for t in range(7):
                for u in range(K):
                    if i == 2 and 4 <= u <= 7 and t < 4: continue   # the way in
                    m.bm.faces.new((vs[t][u], vs[t][u + 1], vs[t + 1][u + 1], vs[t + 1][u]))
            [m.bm.faces.new((vs[7][u], vs[7][u + 1], tip)) for u in range(K)]
        m.cone((0, 0, 0), .05, .04, 3.05, '#8a6440', n=8); m.ball((0, 0, 3.08), .08, '#8a6440'); m.box((0, 0, .02), (2.6, 2.6, .05), '#5c3a34', bevel=.02)
        for a in (0, 1.57, 3.14, 4.71): m.cone((cos(a + .785) * 2.5, sin(a + .785) * 2.5, 0), .035, .03, .3, '#8a6440', n=6)
    global extra; extra = lambda: thing('tent', tent, 60)
def php():   # a marsh
    P = dict(bark='#5c4c3e', root='#4c3e32'); tree('tree_a', 1, 3.1, 1.6, .62, 3300, '#40684a', '#6c9658', '#a0ba78', more=strands('#40684a', '#94b070'), **P); tree('tree_b', 7, 3.4, 1.75, .6, 3900, '#2c5844', '#4f8450', '#86ac62', more=roots('#5c4c3e'), **P); tree('tree_c', 4, 2.8, 1.4, .62, 2900, '#4c7c68', '#7ca488', '#aec8a4', .19, more=strands('#4c7c68', '#a4c09c'), **P); tree('tree_d', 9, 2.9, 1.35, .75, 3000, '#4c6484', '#7c94b0', '#acbccc', **P); fir('pine', 1.05, .85, '#2c5448', '#4a7a62', '#86a88a', '#5c4c3e')
    blades('bush', 60, '#50703c', '#b0ba70', 1.05, .28, .016, .24, '#6a4430'); shrub('berry', 6, heap[:4], 300, '#365e50', '#80a880', .11, lambda L, r: dots(L, r, '#8a6cb8')); rocks('#565c56', '#8c948a', '#6c8c50')
    def lily(m):
        is_('#4f8a4c', 'leaf'); is_('#cc7c9c', 'cloth'); is_('#d8b858', 'cloth')
        for x, y, q, fl in ((0, 0, .55, 1), (.95, .3, .42, 0), (-.5, .85, .36, 0), (.35, -.85, .4, 1)):
            mid = m.bm.verts.new((x, y, .03)); K = 26; rim = [m.bm.verts.new((x + cos(.25 + i * 5.8 / K) * q, y + sin(.25 + i * 5.8 / K) * q, .045 + .02 * sin(i * 1.3))) for i in range(K + 1)]
            for v in (mid, *rim): v[m.col] = (*(rgb('#4f8a4c') * (.8 if v is mid else 1.1)), 1); v[m.made] = (CLASS['leaf'] + 1, 0, 0)
            [m.bm.faces.new((mid, a, b)) for a, b in zip(rim, rim[1:])]
            if fl:
                for ring_, n, e in ((.17, 9, .5), (.12, 7, 1.1), (.07, 5, 1.9)): [m.ball((x + cos(a) * ring_, y + sin(a) * ring_, .1 + .05 * e), .085, '#cc7c9c', scale=(1, .45, .28), rot=(0, -28 * e, math.degrees(a)), n=8, top='#ecc8d4') for a in np.arange(0, tau, tau / n)]
                m.ball((x, y, .17), .05, '#d8b858')
    global extra; extra = lambda: thing('lily', lily, 60, .2)
def java():   # coffee on black ash
    palm('tree_a', 3.4, '#3c6a34', '#9cac4c', .5, bark='#6a4c38'); tree('tree_b', 7, 2.4, 1.3, .86, 3000, '#2c5230', '#4c7c3c', '#84a050', .2, bark='#5c4234', root='#4a3428', more=fruit('#b8302c')); tree('tree_c', 4, 2.7, 1.3, .84, 2900, '#8a3a1c', '#c0662c', '#e0a050', .19, bark='#4c3630', root='#3c2a26'); palm('tree_d', 2.0, '#4c7a34', '#b4bc58', .12, 8, 1.7, '#7c7a44', '#c8a03c', .5, 26, .26); palm('pine', 4.6, '#34623a', '#90a454', .7, 11, 2.1, bark='#6a4c38')
    shrub('bush', 2, heap, 330, '#345830', '#84964c', more=lambda L, r: dots(L, r, '#b8302c')); fern('berry', '#3c6634', '#b0a850'); rocks('#332e36', '#6c6068')
def swift():   # a high plain in autumn
    tree('tree_a', 1, 2.9, 1.45, .84, 3200, '#94481c', '#c47c30', '#e2b45c'); tree('tree_b', 7, 3.3, 1.75, .74, 4100, '#94681c', '#c29c3c', '#dcc470', .23, .12); tree('tree_c', 4, 2.7, 1.3, .84, 2800, '#7c2c24', '#b05038', '#d88c5c', .19); tree('tree_d', 9, 3.0, 1.45, .84, 3200, '#5c6428', '#8c9444', '#bcbc70'); fir('pine', .95, 1.05, '#4a4c22', '#7a7436', '#b4a058')
    shrub('bush', 2, heap, 330, '#8a5a24', '#ccA050'); shrub('berry', 6, heap[:4], 300, '#646a2c', '#b0ac5c', .11, dots); rocks('#746a62', '#b0a292', '#94944c')
    def hay(m):
        is_('#c09c4c', 'bark'); L = Leaves(); r = np.random.default_rng(4); cs = (rgb('#94742c'), rgb('#dcc070'))
        for i in range(2600):
            a = r.uniform(0, tau); z = 1.95 * r.uniform(0, 1) ** 1.1; q = .98 if z < 1 else .98 * math.sqrt(max(0, 1 - ((z - 1) / .97) ** 2)); n = Vector((cos(a), sin(a), 0 if z < 1 else (z - 1) * 1.2)).normalized(); p = Vector((cos(a) * q, sin(a) * q, z)); w = (Vector(r.normal(size=3)) * .5 - UP + n * .3).normalized(); L.leaf(p, w, n, r.uniform(.2, .38), .012, (cs[0] + (cs[1] - cs[0]) * r.uniform(0, 1)) * (.6 + .4 * min(1, z)), n * 1.3 + Vector(r.normal(size=3)) * .4, 'grass')
        m.cone((0, 0, 0), .97, .97, 1.0, '#c09c4c', n=20); m.ball((0, 0, 1.0), .96, '#c09c4c', n=20); body = build(m, sharp=70, weighted=False); L.object('hay', body)
    global extra; extra = lambda: hay(kit.Model('hay'))
def kotlin():   # a violet shore at dusk
    P = dict(bark='#5c4c5c', root='#4a3c4c'); tree('tree_a', 1, 2.9, 1.45, .84, 3200, '#503882', '#8062ac', '#b094d0', **P); tree('tree_b', 7, 3.3, 1.75, .76, 4100, '#38447c', '#6072a8', '#94a2cc', .23, .12, **P); tree('tree_c', 4, 2.7, 1.3, .84, 2800, '#783a64', '#a86c98', '#d0a4c0', .19, **P); fir('tree_d', 1.1, .5, '#2c5058', '#4a7678', '#80a8a0', '#5c4c5c', rows=15); fir('pine', 1., 1., '#302f5c', '#504f8e', '#8482b6', '#5c4c5c')
    shrub('bush', 2, heap, 330, '#4c3e78', '#a08cc4'); shrub('berry', 6, heap[:4], 300, '#3c4678', '#8494c0', .11, lambda L, r: dots(L, r, '#d0a84c')); rocks('#504c6a', '#8a84a4', '#6c74a4')
    def boat(m):
        m.stuff = 'wood'; is_('#7a4654', 'wood'); is_('#5c4238', 'wood'); is_('#d4ccd8', 'cloth'); is_('#8c80b8', 'cloth')
        m.clay([B((-1.2, 0, .3), .42, (1.2, 0, .3), .42, squash=(1.1, 1.3, 1), color='#7a4654'), B((1.2, 0, .4), .4, (2.0, 0, .75), .1, color='#7a4654'), B((-1.2, 0, .8), .42, (1.4, 0, .85), .42, squash=(1.1, 1.05, 1), cut=True)], h=.06, k=.06)
        m.cone((0, 0, .1), .07, .045, 3.6, '#5c4238', n=8); m.box((-.9, 0, .5), (.28, .86, .05), '#5c4238'); m.box((.75, 0, .52), (.28, .82, .05), '#5c4238')
        for c, x0, x1, z0, z1 in (('#d4ccd8', .1, 1.65, .95, 3.5), ('#8c80b8', -.1, -1.1, 1.0, 3.0)):
            K = 9; row = [[m.bm.verts.new((x0 + (x1 - x0) * u / K * (1 - t / K), .22 * sin(pi * min(1, u / K * (1 - t / K) * 1.2)) * sin(pi * (.12 + .8 * t / K)), z0 + (z1 - z0) * t / K + .12 * u / K)) for u in range(K + 1)] for t in range(K)]
            for q in row: [(v.__setitem__(m.col, (*rgb(c), 1)), v.__setitem__(m.made, (CLASS['cloth'] + 1, 0, 0))) for v in q]
            [m.bm.faces.new((row[t][u], row[t][u + 1], row[t + 1][u + 1], row[t + 1][u])) for t in range(K - 1) for u in range(K)]
    global extra; extra = lambda: thing('boat', boat, 50)
def python():   # deep jungle
    P = dict(bark='#5c4a36', root='#4a3a2a'); tree('tree_a', 1, 4.0, 2.1, .52, 4600, '#1f5636', '#48883a', '#88b84c', .24, more=strands('#24603a', '#74a850', 34), **P); palm('tree_b', 3.6, '#24603a', '#90b850', .6, 11, 2.0); tree('tree_c', 4, 2.8, 1.35, .84, 2900, '#7c3626', '#b8603c', '#e09c60', .2, **P); tree('tree_d', 9, 4.6, 1.75, .8, 4100, '#1c4c3a', '#3e7c40', '#72a64e', .23, **P); palm('pine', 5.0, '#24603c', '#74a850', .9, 12, 2.3)
    fern('bush', '#246238', '#8cbc52', 13, .85, .24); fern('berry', '#245c44', '#74aa58', 10, .7, .2, '#d04c50'); rocks('#50584a', '#8a9278', '#54863c')
def ruby():   # a red canyon
    shards('tree_a', 1, 1.7, '#7c1c38', '#c04c64', '#ecb4b8', '#5a3a38'); shards('tree_b', 2, 2.2, '#8c3428', '#c87050', '#ecc49c', '#5a3a38', 30, 1.35); shards('tree_c', 3, 1.6, '#742450', '#b45484', '#e4b4cc', '#5a3a38'); bare('tree_d', '#5c3e3a')
    boulder('pine', 8, [((0, 0, .9), 1.0, (.95, .9, 1.3)), ((.08, .05, 2.5), .75, (.9, .95, 1.5)), ((.02, 0, 3.75), .5, (1.1, 1, .9)), ((.7, -.4, .3), .5, (1, 1, 1))], '#7c4038', '#c08464')
    blades('bush', 40, '#844438', '#d0a074', .7, .2, .018, .8); fern('berry', '#8c4438', '#d0946c', 9, .62, .16, '#b82c48'); rocks('#6c3c36', '#b0785e')
    def cart(m):
        [is_(c, 'wood') for c in ('#6c4c38',)]; [is_(c, 'metal') for c in ('#5c5660', '#8c8690')]; [is_(c, 'glass') for c in ('#a42844', '#e08c98')]
        for i in range(4): m.box((0, 0, .5 + i * .17), (1.24 + i * .06, .84 + i * .05, .155), '#6c4c38', bevel=.02)
        [m.box((x, y, .77), (.09, .06, .78), '#5c5660', bevel=.012) for x in (-.6, .6) for y in (-.47, .47)]; m.box((0, 0, 1.1), (1.5, 1.08, .07), '#5c5660', bevel=.02); m.box((0, 0, .38), (1.3, .5, .08), '#5c5660')
        for x in (-.42, .42):
            m.cone((x, .52, .26), .03, .03, 1.04, '#8c8690', rot=(90, 0, 0), n=8)
            for s in (.5, -.42): m.cone((x, s, .26), .26, .26, .07, '#5c5660', rot=(90, 0, 0), n=16); m.cone((x, s + .015, .26), .19, .19, .1, '#8c8690', rot=(90, 0, 0), n=16)
        r = np.random.default_rng(2); [m.rock((r.uniform(-.45, .45), r.uniform(-.3, .3), 1.12 + r.uniform(0, .12)), .17, '#a42844', seed=i, top='#e08c98', rough=.25, detail=1) for i in range(12)]
    global extra; extra = lambda: thing('cart', cart, 28)
def vb():   # winter
    SN = '#d4dee8'; fir('tree_a', 1., 1.05, '#24484c', '#44706c', '#7c9c94', '#5c4a42', SN); fir('tree_b', 1.25, 1.15, '#20444a', '#3e6a68', '#749690', '#5c4a42', SN, 13); fir('pine', 1.08, 1., '#2c4c5c', '#4c7080', '#849ca4', '#5c4a42', SN); tree('tree_c', 4, 2.8, 1.35, .86, 2900, '#7490aa', '#a4bacc', '#ccd8e0', .19, bark='#6c625e', root='#5c5450'); bare('tree_d', '#a8a29c', SN)
    shrub('bush', 2, heap, 330, '#7c96a8', '#ccd8e0'); shrub('berry', 6, heap[:4], 300, '#54747c', '#b4c8d0', .11, lambda L, r: dots(L, r, '#b8323c')); rocks('#586674', '#94a4b2', '#ccd8e2', on='sand')
    def snowman(m):
        is_(SN, 'sand'); is_('#c8692c', 'wood'); is_('#22202a', 'eye'); is_('#34405c', 'cloth'); is_('#a03c40', 'cloth'); is_('#5c4a3c', 'bark')
        for z, q in ((.5, .62), (1.25, .45), (1.8, .32)): m.ball((0, 0, z), q, SN, n=18)
        m.cone((0, -.3, 1.8), .055, .006, .36, '#c8692c', rot=(95, 0, 0), n=8); [m.ball((s * .12, -.285, 1.9), .036, '#22202a') for s in (1, -1)]; [m.ball((0, -.44, z), .036, '#22202a') for z in (1.12, 1.34)]
        m.cone((0, 0, 2.05), .36, .35, .045, '#34405c', n=20); m.cone((0, 0, 2.08), .24, .22, .32, '#34405c', n=20); m.cone((0, 0, 2.1), .246, .243, .07, '#a03c40', n=20)
        for i in range(18): a = i * tau / 18; m.ball((cos(a) * .3, sin(a) * .3, 1.55), .085, '#a03c40', n=8)
        m.box((.2, -.38, 1.36), (.13, .06, .42), '#a03c40', rot=(-14, 6, 0), bevel=.025)
        for s in (1, -1): m.cone((s * .4, 0, 1.35), .025, .016, .75, '#5c4a3c', rot=(0, s * 62, 0), n=6); m.cone((s * .9, 0, 1.6), .014, .008, .2, '#5c4a3c', rot=(0, s * 20, 0), n=5)
    global extra; extra = lambda: thing('snowman', snowman, 55)
globals()[which]()

PETAL = {**dict(flower_a=('#f4f2ea', '#e8b83a'), flower_b=('#d9688c', '#f4e0a0'), flower_c=('#7f86d8', '#f4e8a8')), **LOOK.get('petals', {})}
for name, (c, c2) in PETAL.items():
    L = Leaves(); r = np.random.default_rng(len(name) + ord(name[-1])); up = Vector((0, 0, 1))
    for x, y, h in ((0, 0, .34), (.17, .09, .25), (-.13, .14, .29), (.05, -.17, .22), (-.16, -.1, .19), (.2, -.12, .3)):
        lean = Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), h)); p = Vector((x, y, 0)); o = p + lean
        for a in (0, 1.57): s = Vector((cos(a), sin(a), 0)) * .007; L.add([p - s, p + s, o + s * .7, o - s * .7], [(0, 1, 2), (0, 2, 3)], [rgb('#3f7030')] * 2 + [rgb('#6c9a48')] * 2, [up] * 4, 'leaf')
        for a in (r.uniform(0, 6), r.uniform(0, 6)): L.leaf(p + lean * .25, Vector((cos(a), sin(a), .7)).normalized(), up, .13, .022, rgb('#4f8038'), up, 'leaf')
        for i in range(7): a = i * tau / 7 + r.uniform(-.1, .1); w = Vector((cos(a), sin(a), r.uniform(.05, .3))).normalized(); L.leaf(o + w * .012, w, up, .075, .024, rgb(c) * .82, w * .35 + up, 'cloth', rgb(c), fold=-.2)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.022); L.add([o + v.co + up * .006 for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], [rgb(c2)] * len(bm.verts), [v.co + up * .01 for v in bm.verts], 'cloth'); bm.free()
    L.object(name)
for name, n, wide, seg in (('grass', 22, .3, 3), ('grass_far', 8, .3, 1)):
    L = Leaves(); r = np.random.default_rng(8); lo, hi = (rgb(c) for c in LOOK['grass'])
    for i in range(n):
        a, q = r.uniform(0, tau), wide * math.sqrt(r.uniform(0, 1)); p = Vector((cos(a) * q, sin(a) * q, -.02)); h = r.uniform(.16, .34); b = r.uniform(0, tau); lean = Vector((cos(b), sin(b), 0)) * h * r.uniform(.2, .7); t = r.uniform(0, pi); s = Vector((cos(t), sin(t), 0)) * (.011 if seg > 1 else .026); vs, cs, k = [], [], r.uniform(.85, 1.12)
        for j in range(seg): u = j / seg; o = p + lean * u * u + Vector((0, 0, h * u)); vs += [o - s * (1 - u * .6), o + s * (1 - u * .6)]; cs += [(lo + (hi - lo) * u) * k] * 2
        vs.append(p + lean + Vector((0, 0, h * .94))); cs.append(hi * k * 1.1); f = [q for j in range(seg - 1) for q in ((2 * j, 2 * j + 1, 2 * j + 3), (2 * j, 2 * j + 3, 2 * j + 2))] + [(2 * seg - 2, 2 * seg - 1, 2 * seg)]; L.add(vs, f, cs, [Vector((0, 0, 1)) + lean * .6] * len(vs), 'grass')
    L.object(name)
is_('#f2e6cf', 'skin'); is_('#b23a34', 'plain'); is_('#e0b67c', 'wood'); is_('#c9965a', 'wood')
m = kit.Model('mushroom'); [(m.cone((x, y, 0), .05 * s, .036 * s, .2 * s, '#f2e6cf'), m.ball((x, y, .19 * s), .15 * s, c, scale=(1, 1, .62), top=t, n=14), [m.ball((x + cos(a) * .09 * s, y + sin(a) * .09 * s, .255 * s), .02 * s, '#f2e6cf', n=6) for a in (0, 1.6, 2.7, 4.2)]) for x, y, s, c, t in ((0, 0, 1.2, '#b23a34', '#d8604e'), (.22, .1, .75, '#b23a34', '#d8604e'), (-.15, .16, .6, '#b06a30', '#dca055'))]; obs.append(build(m, sharp=70, reach=.25, weighted=False))
m = kit.Model('stump'); m.stuff = 'bark'; B = kit.Blob; m.clay([B((0, 0, 0), .4, (0, 0, .42), .34, color=BARK)] + [B((cos(a) * .25, sin(a) * .25, .12), .14, (cos(a) * .62, sin(a) * .62, -.02), .06, color='#64482f') for a in (.3, 1.7, 2.9, 4.6)] + [B((0, 0, .75), .28, squash=(3, 3, 1), cut=True)], h=.06, k=.06); [m.cone((0, 0, z), r_, r_, .012, c, n=14) for z, r_, c in ((.462, .32, '#e0b67c'), (.468, .22, '#c9965a'), (.474, .19, '#e0b67c'), (.48, .1, '#c9965a'), (.486, .075, '#e0b67c'))]; obs.append(build(m, sharp=50, reach=.4))
is_(LOOK['gem'][0], 'glass'); is_(LOOK['gem'][1], 'glass'); is_(LOOK['gem'][2], 'glass'); 
m = kit.Model('crystal')
for x, y, r_, h, rx, ry in ((0, 0, .26, 1.9, 4, 0), (.36, .1, .18, 1.2, 26, 4), (-.34, .05, .2, 1.35, -24, -6), (.05, -.3, .15, .85, 6, 28)): m.cone((x, y, -.1), r_ * .8, r_, h * .7, LOOK['gem'][0], rot=(ry, rx, 0), n=6, smooth=False, top=LOOK['gem'][1]); m.cone(tuple(Vector((x, y, -.1)) + Euler((math.radians(ry), math.radians(rx), 0)).to_matrix() @ Vector((0, 0, h * .7))), r_, .002, h * .3, LOOK['gem'][1], rot=(ry, rx, 0), n=6, smooth=False, top=LOOK['gem'][2])
obs.append(build(m, sharp=20, reach=.6)); 
extra()
obs = [o for o in obs if o.name in used or o.name.endswith('_far') and o.name[:-4] in used or o.name.startswith('grass')]; missing = {n for n in used if n.startswith(('tree', 'pine', 'rock', 'cliff', 'flower')) or n in ('bush', 'berry', 'mushroom', 'stump', 'crystal', 'hay', 'lily', 'boat', 'cart', 'snowman', 'pencils', 'tent')} - {o.name for o in obs}
print('MISSING', missing) if missing else 0; print(' '.join(f'{o.name}:{tris(o)}' for o in obs)); fbx('nature-' + which, obs)
