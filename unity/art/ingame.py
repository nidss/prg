"""Turns a person made for pictures into one for the game: fewer triangles, colours and shade on the corners, what it is
made of in the second set of coordinates, the movements of the web version fitted to these legs, and an .fbx for Unity.

blender -b --factory-startup -P ingame.py -- swordsman [folder for test pictures]"""
import sys, os, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
WHO, SHOTS = (sys.argv[sys.argv.index('--') + 1:] + [None, None])[:2]; sys.argv = sys.argv[:1]
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'blender')]
import swordsman as S
from form import *
import kit

# What the surface shader knows; the number travels in the x of the second coordinates, its glow in the y.
CLASS = dict(plain=0, skin=1, cloth=2, leather=3, metal=4, hair=5, plaster=6, stone=7, wood=8, roof=9, leaf=10, hide=11, glass=12, eye=13, jelly=14, bark=15)
MADE = {'skin': ('skin', None), 'hair': ('hair', '#cfa264'), 'tunic': ('cloth', '#2f4f88'), 'linen': ('cloth', '#e4dac8'), 'scarf': ('cloth', '#b3282c'), 'trousers': ('cloth', '#c6b492'), 'goldthread': ('cloth', '#c9963a'),
        'leather_tan': ('leather', '#855530'), 'leather': ('leather', '#55331f'), 'sole': ('leather', '#2e221b'), 'steel': ('metal', '#c3cad3'), 'gold': ('metal', '#d9a441'), 'blade': ('metal', '#e2e8ef'), 'eye': ('eye', None), 'dark': ('plain', None), 'gem': ('eye', None), 'glint': ('eye', None)}
KEEP = dict(hat=5200, band2=1500, mask=1100, quiver=1000, pack=1300, pack2=1000, pack3=600, roll=700, ear=700, head=15000, handL=4200, handR=4200, cap=2400, hair=25000, footL=2000, footR=2000, seat=1200, torso=7500, soleL=700, soleR=700, sword=3600, sleeveL=4600, sleeveR=4600, eyeL=3200, eyeR=3200, skirt0=3400, skirt1=3400, trouserL=2600, trouserR=2600,
            scarf=2400, pouch=900, flap=700, tail=1300, bootL=2200, bootR=2200, hem=1700, lame=1100, pauldron=1300, bracerL=1500, bracerR=1500, knot=700, cuffL=1300, cuffR=1300, welt=420, rivet=90, stud=90, band=420, rim=420, strap=700, anklet=360, fringe=40, buckle=150, belt=900, brow=500)

ARMS = WHO == 'arms'; LOOK = WHO.startswith('look_'); ONLY = None; HERO = WHO == 'swordsman'
if WHO != 'swordsman' and not ARMS:   # somebody else from town: the same body, dressed anew
    import people; people.both(*WHO.split('+')) if '+' in WHO else 0; HERO = WHO in people.HERO; ONLY = people.dress(S, WHO, MADE, KEEP, CLASS)

def tris(ob): return sum(len(p.vertices) - 2 for p in ob.data.polygons)
def ready(ob):
    """Thin a part out and write its colour and stuff onto it."""
    name = ob.name.split('.')[0]; ob.modifiers.clear(); n = tris(ob); goal = KEEP.get(name, n)
    if n > goal * 1.05: modify(ob, 'DECIMATE', ratio=goal / n)
    me = ob.data; me.update(); mid = sum((v.co for v in me.vertices), V()) / len(me.vertices)
    if sum(p.area * (p.center - mid).dot(p.normal) for p in me.polygons) < 0: me.flip_normals()
    uv = me.uv_layers.new(name='made'); col = me.color_attributes['col'].data; mats = [m.name.split('.')[0] for m in me.materials] or ['dark']; done = set()
    for p in me.polygons:
        kind, base = MADE[mats[p.material_index]]
        for l, v in zip(p.loop_indices, p.vertices):
            uv.data[l].uv = (CLASS[kind] + .5, 1. if mats[p.material_index] == 'glint' else 0.)
            if v not in done and base: c = lin(base) * np.array(col[v].color[:3]); col[v].color = (*c, 1)
            done.add(v)
    if WHO != 'swordsman' and not ARMS and name in ('eyeL', 'eyeR'): people.iris(me, WHO)
    me.uv_layers[0].name = 'uv'; me.materials.clear(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return ob

def shade(obs, reach=.16, deep=.62, rays=28):
    """Darken what lies close under something else."""
    vs, fs = [], []
    for o in obs: k = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [[i + k for i in p.vertices] for p in o.data.polygons]
    t = BVHTree.FromPolygons(vs, fs); r = np.random.default_rng(2).normal(size=(rays, 3)); r /= np.linalg.norm(r, axis=1)[:, None]; R = [V(d) for d in r]
    for o in obs:
        c = o.data.color_attributes['col'].data; soft = .5 if o.name.startswith(('eye', 'glint')) else 1.
        for v, a in zip(o.data.vertices, c):
            n = v.normal; q = v.co + n * .003; hit = tot = 0.
            for d in R:
                k = d.dot(n)
                if k < 0: d, k = -d, -k
                tot += k; h = t.ray_cast(q, d, reach)
                if h[0]: hit += k * (1 - h[3] / reach)
            k = 1 - deep * soft * hit / tot; x = a.color; a.color = (x[0] * k ** .9, x[1] * k, x[2] * k, 1)

def weapons():
    """All that the hero can hold, each a mesh of its own in the right hand; the game shows one of them."""
    import gear; from made import build; side, inn = S.side, S.inn; hold = Matrix.Translation(S.grip) @ side.to_track_quat('Z', 'X').to_matrix().to_4x4(); out = []
    far = S.X(-1, S.HD); fist = Matrix.Translation(S.X(-1, S.PALM)) @ (-far).to_track_quat('Z', 'X').to_matrix().to_4x4()
    for n, m in gear.models(ARMS).items():
        if n.split('_')[0] not in ('sword', 'axe', 'bow', 'staff', 'dagger', 'fist') or n == 'sword_iron': continue
        o = build(m, sharp=40, reach=.12, deep=.5, floor=False, jitter=0); k = .62 if n[:3] in ('bow', 'sta', 'fis') else .74; o.matrix_world = (fist if n == 'fist' else hold) @ Matrix.Scale(k, 4); bpy.context.view_layer.update()
        o.data.transform(o.matrix_world); o.matrix_world = Matrix(); o.data.materials.clear(); o.vertex_groups.clear(); o.vertex_groups.new(name='handR').add(range(len(o.data.vertices)), 1, 'REPLACE'); out.append(o)
    return out

rig = S.rig; face = next(o for o, *_ in S.PARTS if o.name == 'head'); was = tree(face)
for o, *_ in S.PARTS: ready(o)
now = tree(face)
for o, *_ in S.PARTS:   # what is drawn on the face follows it as it loses detail
    if o.name.split('.')[0] in ('brow', 'lash', 'mouth'):
        for v in o.data.vertices:
            d = (v.co - S.HC).normalized(); a, b = (t.ray_cast(S.HC + d * .6, -d)[0] for t in (was, now))
            if a and b: v.co += d * (float(np.clip((b - S.HC).length - (a - S.HC).length, -.0022, .0022)) + .0007)
def weigh(o, v, ws):
    for g in list(v.groups): o.vertex_groups[g.group].remove([v.index])
    for n, w in ws.items(): (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([v.index], w, 'REPLACE')
for v in face.data.vertices:   # the skull is stiff, or the eyes would come out as it turns
    k = ease((v.co.z - .775) / .035)
    if k > 0: ws = {face.vertex_groups[g.group].name: g.weight * (1 - k) for g in v.groups}; ws['head'] = ws.get('head', 0) + k; weigh(face, v, ws)
ends = [(v.co.copy(), {o.vertex_groups[g.group].name: g.weight for g in v.groups}) for o, *_ in S.PARTS if o.name.startswith('tail') for v in o.data.vertices]
for o, *_ in S.PARTS:   # each fringe hangs from the cloth it is sewn to
    if o.name.startswith('fringe'):
        top = max((v.co for v in o.data.vertices), key=lambda c: c.z); ws = min(ends, key=lambda e: (e[0] - top).length)[1]
        for v in o.data.vertices: weigh(o, v, ws)
shade([o for o, *_ in S.PARTS])
if LOOK or HERO and '+' not in WHO:   # a hero's hair, brows and eyes are a file of their own, and the rest goes without
    import people
    for q in list(S.PARTS):
        if (q[0].name.split('.')[0] in people.FACE) != LOOK: S.PARTS.remove(q); bpy.data.objects.remove(q[0])
mat = bpy.data.materials.new('surface'); held = {'sword', 'staff'}; body = [o for o, *_ in S.PARTS if o.name.split('.')[0] not in held]; tools = [o for o, *_ in S.PARTS if o.name.split('.')[0] in held]
skin_ = [join('look' if LOOK else 'body', body)] + ([join('tool', tools)] if not HERO and tools else tools)
if HERO: skin_ += weapons()
if ARMS: [bpy.data.objects.remove(o) for o in skin_]; skin_ = weapons()   # what only the other nine towns forge
for o in skin_: o.data.materials.append(mat); o.parent = rig; o.modifiers.clear(); m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.data.color_attributes.active_color_name = 'col'; print('PART', o.name, tris(o))

# --- the movements, written for the web version's skeleton ----------------------------------------------
src = open(os.path.join(ROOT, 'tools', 'blender', 'hero.py')).read(); src = src[src.index('# --- movement'):src.index("export('hero')")]
src = src.replace('HIP, KNEE, ANKLE, BALL, HEEL = (0, .42), (0, .235), (.01, .07), (-.13, 0), (.1, 0)', 'HIP, KNEE, ANKLE, BALL, HEEL = (0, .36), (-.006, .215), (.01, .065), (-.11, 0), (.07, 0)').replace('LEG = .8', 'LEG = .68')
kit.SOFT.update(scarf=(.6, 2.2))
OLD, NEW = 24., math.degrees(math.atan2((S.WR - S.SH).x, (S.SH - S.WR).z))   # how far the arms stand out at rest, there and here
def fitted(pose):
    def f(t):
        p = dict(pose(t)); s = p.pop('spine', (0, 0, 0)); p['spine'] = tuple(x * .5 for x in s); p['chest'] = tuple(x * .5 for x in s)
        if 'cape' in p: c = p.pop('cape'); p['scarf'] = (c[0] * .8, c[1], c[2])
        return p
    return f
def animate(r, name, seconds, pose, keys=12):
    if ONLY is None or name in ONLY: kit.animate(rig, name, seconds, fitted(pose))
sin, cos, pi, math = math.sin, math.cos, math.pi, math; reach_leg, stride = kit.reach_leg, kit.stride
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
exec(compile(src, 'hero.py', 'exec'))

if SHOTS:
    from form import studio, shoot
    m = Nodes('test'); m.set(Base_Color=m.col, Roughness=.7); mat2 = m.mat
    for o in skin_: o.data.materials[0] = mat2
    cam = studio(420, 520, 12); bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .8; k = 0
    if '+' in WHO:
        kit.play(rig, 'idle', 0)
        for j, y in enumerate((-28, 150, 90)): shoot(cam, f'{SHOTS}/{WHO}{j}.png', (0, 0, .72), 4.4, y, 8, 75, turn=None)
        sys.exit()
    for n, t in (('idle', 0), ('guard', 0), ('walk', 0), ('walk', .25), ('run', 0), ('run', .3), ('attack', .19), ('attack', .34), ('attack2', .19), ('attack2', .34), ('spin', .4), ('cast', .4), ('hit', .25), ('die', 1), ('cheer', .27), ('wave', .3), ('look', .2), ('stretch', .4)):
        kit.play(rig, n, t); shoot(cam, f'{SHOTS}/m{k:02d}.png', (0, 0, .62), 4.6, -28, 8, 75, turn=None); k += 1
    for tr in rig.animation_data.nla_tracks: tr.mute = True
    for o in skin_: o.data.materials[0] = mat
else:
    out = os.path.join(HERE, '..', 'game', 'Assets', 'Models'); os.makedirs(out, exist_ok=True)
    for tr in rig.animation_data.nla_tracks if rig.animation_data else (): tr.mute = False
    bpy.ops.object.select_all(action='DESELECT')
    for o in [rig, *skin_]: o.hide_render = False; o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, WHO + '.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH'}, colors_type='SRGB', add_leaf_bones=False, bake_anim=not LOOK and not ARMS, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=.2, mesh_smooth_type='OFF', use_tspace=False, axis_forward='-Z', axis_up='Y', bake_space_transform=False, apply_scale_options='FBX_SCALE_UNITS')
    print('SAVED', os.path.getsize(os.path.join(out, WHO + '.fbx')) // 1024, 'kB')
