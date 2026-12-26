"""Gathers one town for Unreal: its ground, where everything stands, and the models it needs.

    Blender -b --factory-startup -P unreal/tools/prepare.py -- golang [picture folder]

Writes unreal/PriorSquad/Raw. Reads the models and lands of the Unity version and changes nothing there.
Files hold the web version's numbers in metres: x east, z south. Unreal gets centimetres: X east, Y south, Z up,
and a turn is its yaw. Blender (x east, y north) sees the same land with y = -z.
"""
import json, math, os, random, re, shutil, sys, array
import bpy
from mathutils import Vector, noise

args = sys.argv[sys.argv.index('--') + 1:]
TOWN, SHOW = args[0], (args[1] if len(args) > 1 else None)
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '../../unity/game/Assets')
LAND = os.path.join(ASSETS, 'World', TOWN)
RAW = os.path.join(HERE, '../PriorSquad/Raw')
MODELS = ['slime']   # the buildings come from town.py, the plants from nature.py, the people from people.py
W = 1.6   # the web version's people are small: everything lies this much further apart, so that ours can be 1.8 m tall
PEOPLE = [(4.9, 22.5), (3.6, 63.5), (11.8, 42.6), (-7.4, 43), (5.4, -41.5)]
NX, NZ, X0, Z0, STEP, CHUNK = 461, 565, -115, -160, .5, 46

os.makedirs(RAW, exist_ok=True)
plan = json.load(open(os.path.join(LAND, 'world.json')))
high = array.array('h', open(os.path.join(LAND, 'height.bytes'), 'rb').read())
assert len(high) == NX * NZ
solid = open(os.path.join(LAND, 'solid.bytes'), 'rb').read()


def ground(x, z):
    u, v = min(max((x - X0) / STEP, 0), NX - 1.001), min(max((z - Z0) / STEP, 0), NZ - 1.001)
    i, j = int(u), int(v); u -= i; v -= j
    at = lambda a, b: high[b * NX + a] / 500
    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# the ground, in pieces, with one picture laid over all of it
mat = bpy.data.materials.new('ground')
pieces = []
for cj in range(0, NZ - 1, CHUNK):
    for ci in range(0, NX - 1, CHUNK):
        w, h = min(CHUNK, NX - 1 - ci), min(CHUNK, NZ - 1 - cj)
        verts = [((X0 + i * STEP) * W, -(Z0 + j * STEP) * W, high[j * NX + i] / 500 * W) for j in range(cj, cj + h + 1) for i in range(ci, ci + w + 1)]
        faces = [(k, k + w + 1, k + w + 2, k + 1) for j in range(h) for i in range(w) for k in [j * (w + 1) + i]]
        me = bpy.data.meshes.new(f'ground_{ci // CHUNK}_{cj // CHUNK}'); me.from_pydata(verts, [], faces); me.materials.append(mat)
        uv = me.uv_layers.new(name='uv')
        for loop in me.loops:
            p = me.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = ((p.x / W - X0) / 230, 1 - (-p.y / W - Z0) / 282)
        # normals from the whole land, so that the pieces meet without a seam
        g = lambda i, j: high[min(max(j, 0), NZ - 1) * NX + min(max(i, 0), NX - 1)] / 500
        me.normals_split_custom_set_from_vertices([Vector((g(i - 1, j) - g(i + 1, j), g(i, j + 1) - g(i, j - 1), 2 * STEP)).normalized() for j in range(cj, cj + h + 1) for i in range(ci, ci + w + 1)])
        ob = bpy.data.objects.new(me.name, me); scene.collection.objects.link(ob); ob.select_set(True); pieces.append(ob)
bpy.context.view_layer.objects.active = pieces[0]
bpy.ops.export_scene.fbx(filepath=os.path.join(RAW, f'ground-{TOWN}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF', axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_anim=False)

# where everything stood, and what of it blocked the way: that is cleared first, for the new things are not the same size
rnd = random.Random(7); K = plan['cell']; GX, GZ = math.ceil(plan['x'] * 2 * W / K), math.ceil((plan['h'] * K) * W / K); OX, OZ = -plan['x'] * W, plan['z0'] * W
img = bpy.data.images.load(os.path.abspath(shutil.copy(os.path.join(LAND, 'mask.bytes'), os.path.join(RAW, 'mask.png')))); img.colorspace_settings.name = 'Non-Color'; img.alpha_mode = 'CHANNEL_PACKED'
iw, ih = img.size; px = array.array('f', [0]) * (iw * ih * 4); img.pixels.foreach_get(px)
def mask(x, z):
    """Path, way to the shore in metres, old paving, kerb; x and z in the numbers of the web version."""
    u, v = min(max(int((x - X0) / 230 * iw), 0), iw - 1), min(max(int((1 - (z - Z0) / 282) * ih), 0), ih - 1); r, g, b, a = px[(v * iw + u) * 4:(v * iw + u) * 4 + 4]; return r, (g - .5) * 8, b, (a - .5) * 2
old = {s['name']: [s['at'][i:i + 5] for i in range(0, len(s['at']), 5)] for s in plan['spots']}
REACH = dict(gate=5.6, wall=5.2, turret=2.6, hall=7.6, fountain=3.2, house_a=4.2, house_b=4.2, house_c=4.4, stall_red=2.3, stall_blue=2.3, portal=3, screen=2.4, pad=2, board=1.8, signpost=.9, lamp=.9, bench=1.6, crate=1.1, barrel=1, fence=1.7, bush=1.5, berry=1.5, rock_a=2.2, rock_b=2.2, rock_c=2.4, stump=1.5, tree_a=1.5, tree_b=1.5, tree_c=1.5, tree_d=1.5, pine=1.5)
wipe = {}
for n, rows in old.items():
    for x, z, *_ in rows if n in REACH else (): wipe.setdefault((int(x // 8), int(z // 8)), []).append((x, z, REACH[n]))
near = {}
for x, z, turn, k, y in old['cliff']: near.setdefault((int(x // 8), int(z // 8)), []).append((x, z, 4.4 * k))
def by(where, x, z): return any((x - a) ** 2 + (z - b) ** 2 < r * r for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, r in where.get((int(x // 8) + i, int(z // 8) + j), ()))
way = bytearray(GX * GZ)
for j in range(GZ):
    for i in range(GX):
        x, z = (OX + (i + .5) * K) / W, (OZ + (j + .5) * K) / W; c, r = int((x + plan['x']) / K), int((z - plan['z0']) / K)
        s = not (0 <= c < plan['w'] and 0 <= r < plan['h']) or solid[r * plan['w'] + c]
        if s and by(wipe, x, z) and mask(x, z)[1] > .6 and not by(near, x, z): s = 0
        way[j * GX + i] = 1 if s else 0
def stamp(x, z, w, d, turn=0., pad=.32):
    """Blocks a box, or a circle where d is 0; metres of the new land."""
    c, s, r = math.cos(turn), math.sin(turn), math.hypot(w, d) / 2 + pad + K
    for j in range(int((z - r - OZ) / K), int((z + r - OZ) / K) + 1):
        for i in range(int((x - r - OX) / K), int((x + r - OX) / K) + 1):
            if not (0 <= i < GX and 0 <= j < GZ): continue
            u, v = OX + (i + .5) * K - x, OZ + (j + .5) * K - z
            if math.hypot(u, v) < w / 2 + pad if not d else abs(u * c - v * s) < w / 2 + pad and abs(u * s + v * c) < d / 2 + pad: way[j * GX + i] = 1
def blocked(x, z): i, j = int((x - OX) / K), int((z - OZ) / K); return not (0 <= i < GX and 0 <= j < GZ) or way[j * GX + i]

# where everything stands now: x, y, z in centimetres, yaw in degrees, size along x, y and z
things = {}; homes = []; H = lambda x, z: ground(x / W, z / W) * W
def put(name, x, z, turn=0., k=1., size=None, y=None): things.setdefault(name, []).append([round(x * 100, 1), round(z * 100, 1), round((H(x, z) if y is None else y) * 100, 1), round(-math.degrees(turn), 2), *(size or (k, k, k))])
def inside(x, z, pad):
    """Whether a place lies in a building or within pad of one."""
    for a, b, w, d, t in homes:
        u, v = x - a, z - b
        if abs(u * math.cos(t) - v * math.sin(t)) < w / 2 + pad and abs(u * math.sin(t) + v * math.cos(t)) < d / 2 + pad: return True
    return False
SIZE = dict(house_a=(9.8, 10.6), house_b=(9.8, 11.4), house_c=(10.6, 10.6), hall=(28.2, 20))
for n in SIZE:
    for i, (x, z, turn, k, y) in enumerate(old.get(n, [])):
        x, z = x * W, z * W; w, d = SIZE[n]; put(n + ('2' if i % 2 and n != 'hall' else ''), x, z, turn); ox, oz = math.sin(turn) * .7, math.cos(turn) * .7
        homes.append((x + ox, z + oz, w, d, turn)); stamp(x + ox, z + oz, w, d, turn)
        if n == 'house_c':
            for s in (-1, 1):
                u, v = s * 3.2, 7.3; a, b = x + u * math.cos(turn) + v * math.sin(turn), z - u * math.sin(turn) + v * math.cos(turn)
                if abs(a) > 8 and not inside(a, b, 1): put('cafe', a, b, turn + .4 * s); stamp(a, b, 1.9, 0)
for n, (w, d) in dict(gate=(0, 0), wall=(8 * W, 1.9), turret=(4.6, 0), stall_red=(3.7, 2.4), stall_blue=(3.7, 2.4), fountain=(5 * W, 0), portal=(0, 0), pad=(0, 0), screen=(4.4, .9), board=(2.4, .5), signpost=(.3, 0), lamp=(.35, 0), bench=(2., .7), fence=(3.5, .2), arch=(0, 0), pillar=(1.7, 0), pillar_broken=(1.9, 0)).items():
    for x, z, turn, k, y in old.get(n, []):
        x, z = x * W, z * W
        if inside(x, z, .3): continue
        put(n, x, z, turn, 1. if n == 'wall' else k)
        if w: stamp(x, z, w, d, turn)
for s in (-1, 1): stamp(s * 6.1, old['gate'][0][1] * W, 4.7, 4.7)
for x, z, turn, k, y in old['bridge']: put('bridge', x * W, z * W, turn, size=(1, 1, 1.3), y=y * W)
for n in ('crate', 'barrel'):
    for x, z, turn, k, y in old[n]:
        x, z = x * W, z * W
        for _ in range(12):   # out of the walls of the larger houses
            if not inside(x, z, .5): break
            a, b, *_ = min(homes, key=lambda h: (h[0] - x) ** 2 + (h[1] - z) ** 2); r = math.hypot(x - a, z - b); x += (x - a) / r * .5; z += (z - b) / r * .5
        put(n, x, z, turn, k); stamp(x, z, .8, 0, pad=.25)
hx, hz = plan['hub'][0] * W, plan['hub'][1] * W
for i in range(8):
    a = (i + .5) * math.pi / 4; x, z = hx + math.cos(a) * 13.4, hz + math.sin(a) * 13.4
    if not blocked(x, z): put('tub', x, z, a); stamp(x, z, 1.6, 0)
for x in (-4.6, -2.3, 2.3, 4.6):
    for z in (20.6 * W, 34.6 * W): put('bollard', x, z)

# trees, stones and plants of the kit; the crowns stay clear of the walls
KINDS = dict(tree_a=5, tree_b=5, tree_c=3, tree_d=6, pine=5)
for n, rows in old.items():
    for x, z, turn, k, y in rows if re.match('tree|pine|rock|bush|berry|flower|mushroom|stump|cliff|crystal', n) else ():
        x, z = x * W, z * W; town = abs(x) < 37 * W and 17 * W < z < 83 * W
        if n in KINDS:
            i = rnd.randint(1, KINDS[n]); k *= rnd.uniform(.86, 1.12)
            if n in ('tree_c',) and town: n, i = 'tree_a', rnd.randint(1, 5)   # the great leaning ones need room
            if inside(x, z, 2.6): continue
            put(f'{n}{i}', x, z, turn, k); stamp(x, z, .7, 0)
            for _ in range(0 if town else 2): a, r = rnd.uniform(0, 6.28), rnd.uniform(1.2, 3.6); u, v = x + math.cos(a) * r, z + math.sin(a) * r; m = mask(u / W, v / W); (m[1] > 2.4 and m[0] < .2) and put(rnd.choice(('fern', 'fern', 'plant', 'clover1', 'clover2')), u, v, a, rnd.uniform(.7, 1.2))
        elif n.startswith('rock'): put(f'rock{rnd.randint(1, 3)}', x, z, turn, k * rnd.uniform(.8, 1.3)); stamp(x, z, 2., 0)
        elif n == 'cliff': put(n, x, z, turn, k)
        elif n == 'crystal': put(n, x, z, turn, k * .8); stamp(x, z, 1., 0)
        elif not inside(x, z, .6): put(n, x, z, turn, k * (1.1 if n in ('bush', 'berry') else 1)); n in ('bush', 'berry', 'stump') and stamp(x, z, 1.3, 0)
for _ in range(900):   # pebbles along the trodden ways
    x, z = rnd.uniform(-88, 88), rnd.uniform(-130, 20); m = mask(x, z)
    if .12 < m[0] < .75 and m[1] > 1: put(f'pebble{rnd.randint(1, 5)}', x * W, z * W, rnd.uniform(0, 6), rnd.uniform(.35, 1.1))

# grass, where there is neither road, ruin, paving, shore nor wall
data = json.load(open(os.path.join(ASSETS, 'Resources/Data/en.json'))); zone = next(z for z in data['zones'] if z['id'] == TOWN); count = 0
for _ in range(int(190000 * zone['look']['grass'])):
    x, z = rnd.uniform(-88, 88), rnd.uniform(-130, 90); r, g, b, a = mask(x, z)
    if r > .2 or b > .12 or g < 2.4 or a < .12 or noise.noise((x * .13, z * .13, 0)) < -.3 or inside(x * W, z * W, .35): continue
    q = noise.noise((x * .3, z * .3, 9)); put('grass3' if q > .28 else 'grass2' if rnd.random() < .22 else 'grass', x * W, z * W, rnd.uniform(0, 6.28), size=(k := round(rnd.uniform(1.3, 2.3), 2), k, round(rnd.uniform(.5, .95), 2))); count += 1

spot = lambda p, turn=0: [p[0] * W * 100, p[1] * W * 100, round(ground(*p[:2]) * W * 100, 1), round(-math.degrees(turn), 2)]
json.dump({'town': TOWN, 'scale': W, 'start': spot(plan['start']), 'hub': spot(plan['hub'][:2]), 'portal': spot(plan['portal'][:2], plan['portal'][2]), 'water': -75 * W, 'bridge': old['bridge'][0][1] * W * 100, 'arena': [v * W * 100 for v in plan['arena']], 'grid': [-OX, OZ, K, GX, GZ], 'things': things}, open(os.path.join(RAW, TOWN + '.json'), 'w'), separators=(',', ':'))
open(os.path.join(RAW, TOWN + '-solid.bytes'), 'wb').write(way); shutil.copy(os.path.join(LAND, 'height.bytes'), os.path.join(RAW, TOWN + '-height.bytes'))
sx, sz = plan['start'][0] * W, plan['start'][1] * W; seen = {(int((sx - OX) / K), int((sz - OZ) / K))}; todo = list(seen)   # everything one has to reach must be reachable
while todo:
    i, j = todo.pop()
    for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
        if q not in seen and 0 <= q[0] < GX and 0 <= q[1] < GZ and not way[q[1] * GX + q[0]]: seen.add(q); todo.append(q)
for n, (x, z) in dict(gate=(0, 16), meadow=(-26, 3), east=(27, 0), scout=(5.4, -40), arena=plan['arena'][:2], portal=(plan['portal'][0] + 3, plan['portal'][1]), hall=(0, 66), **{f'person{i}': p[:2] for i, p in enumerate(PEOPLE)}).items():
    if not any((int((x * W - OX) / K) + u, int((z * W - OZ) / K) + v) in seen for u in (-2, 0, 2) for v in (-2, 0, 2)): print('RAW cannot be reached:', n)
shutil.copy(os.path.join(LAND, 'soil.bytes'), os.path.join(RAW, 'soil.png'))

# the twenty patterns, one picture each, for a texture array
sheet = bpy.data.images.load(os.path.join(os.path.abspath(ASSETS), 'Art/surfaces.png')); sheet.colorspace_settings.name = 'Non-Color'; sheet.alpha_mode = 'CHANNEL_PACKED'
sw, sh = sheet.size; px = array.array('f', [0]) * (sw * sh * 4); sheet.pixels.foreach_get(px)
for k in range(20):
    x0, y0 = k % 5 * 512, sh - (k // 5 + 1) * 512; one = bpy.data.images.new(f's{k}', 512, 512, alpha=True); one.colorspace_settings.name = 'Non-Color'; one.alpha_mode = 'CHANNEL_PACKED'
    one.pixels.foreach_set(array.array('f', b''.join(px[((y0 + y) * sw + x0) * 4:((y0 + y) * sw + x0 + 512) * 4].tobytes() for y in range(512))))
    one.filepath_raw = os.path.join(os.path.abspath(RAW), f'surface_{k:02d}.png'); one.file_format = 'PNG'; one.save()
for m in MODELS: shutil.copy(os.path.join(ASSETS, 'Models', m + '.fbx'), RAW)
print('RAW', TOWN, len(pieces), 'pieces of ground,', sum(map(len, things.values())), 'things,', count, 'of them grass;', len(homes), 'buildings,', len(things.get('cafe', [])), 'tables')

# every name must have a shape
for m in (f'town-{TOWN}', f'nature-{TOWN}'): bpy.ops.import_scene.fbx(filepath=os.path.join(RAW, m + '.fbx'))
have = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and o not in pieces}
print('RAW without a shape:', [n for n in things if n not in have] or 'none')
if SHOW:   # a map: the land, what stands on it, and in red where nobody can walk
    plain = bpy.data.materials.new('plain'); plain.diffuse_color = (.8, .78, .7, 1); red = bpy.data.materials.new('red'); red.diffuse_color = (.9, .1, .1, 1); leafy = bpy.data.materials.new('leafy'); leafy.diffuse_color = (.2, .45, .15, 1)
    img = bpy.data.images.load(os.path.join(os.path.abspath(RAW), 'soil.png')); mat.use_nodes = True; c = mat.node_tree.nodes.new('ShaderNodeTexImage'); c.image = img; mat.node_tree.nodes.active = c
    for name, rows in things.items():
        if name.startswith(('grass', 'flower', 'pebble', 'fern', 'clover', 'plant')): continue
        me = have[name].data
        for i in range(len(me.materials)): me.materials[i] = leafy if name.startswith(('tree', 'pine', 'bush', 'berry')) else plain
        for x, y, z, yaw, a, b, c in rows: o = bpy.data.objects.new(name, me); o.location = (x / 100, -y / 100, z / 100); o.rotation_euler.z = -math.radians(yaw); o.scale = (a, b, c); scene.collection.objects.link(o)
    for o in have.values(): o.hide_render = True
    vs = []; fs = []
    for j in range(GZ):
        for i in range(GX):
            if way[j * GX + i]: x, y, q = OX + i * K, -(OZ + j * K), len(vs); vs += [(x, y, 60), (x + K, y, 60), (x + K, y - K, 60), (x, y - K, 60)]; fs.append((q + 3, q + 2, q + 1, q))
    me = bpy.data.meshes.new('way'); me.from_pydata(vs, [], fs); me.materials.append(red); block = bpy.data.objects.new('way', me); scene.collection.objects.link(block)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam; cam.data.clip_end = 900; cam.data.type = 'ORTHO'
    scene.render.engine = 'BLENDER_WORKBENCH'; scene.display.shading.light = 'STUDIO'; scene.display.shading.color_type = 'TEXTURE'; scene.display.shading.show_shadows = True
    for name, at, wide, size, walls in (('town.png', (0, -50 * W, 300), 122, (1300, 1130), 1), ('town-way.png', (0, -50 * W, 300), 122, (1300, 1130), 0), ('land.png', (0, 19 * W, 300), 282 * W, (920, 1128), 0)):
        block.hide_render = bool(walls); cam.location, cam.data.ortho_scale = at, wide; scene.render.resolution_x, scene.render.resolution_y = size; scene.render.filepath = os.path.join(SHOW, name); bpy.ops.render.render(write_still=True)
