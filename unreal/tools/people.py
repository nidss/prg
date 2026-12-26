"""The people of Goldport, 1.8 m tall: outfits of Modular Character Outfits - Fantasy with heads and hair of the Universal
Base Characters, both by Quaternius (CC0). They walk and run by the angles that real hips, knees and ankles go through;
the other movements are carried over from the swordsman of the Unity version.

    Blender -b --factory-startup -P unreal/tools/people.py -- [picture folder] [names]

Writes unreal/PriorSquad/Raw/<name>.fbx and their pictures to Raw/kit. The kits lie in KIT, by default ~/Desktop/prg.
"""
import math, os, subprocess, sys
import bpy, bmesh, numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.abspath(os.path.join(HERE, '../PriorSquad/Raw')); KIT = os.environ.get('KIT', os.path.expanduser('~/Desktop/prg'))
OUT, BASE = (f'{KIT}/{n}/{n}' for n in ('Modular Character Outfits - Fantasy[Standard]', 'Universal Base Characters[Standard]'))
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; SHOW = ARGS[0] if ARGS else None; ONLY = ARGS[1:]
FPS = 30; X, Y, Z = (Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
rot = lambda axis, deg: Matrix.Rotation(math.radians(deg), 3, axis)

# outfit, its picture, a colour for its green cloth, hair, colour of the hair, what is left out, movements
WHO = dict(
    hero=('Male_Ranger', 'T_Ranger_BaseColor', '46709a', ('Hair_SimpleParted',), '6a4630', ('Hood',), ('idle', 'guard', 'walk', 'run', 'attack', 'attack2', 'hit', 'die', 'spin', 'cheer')),
    byte=('Male_Peasant', 'T_Peasant_BaseColor', '', ('Hair_Buzzed', 'Hair_Beard'), '4a3426', (), ('idle', 'look', 'wave', 'walk')),
    sage=('Female_Ranger', 'T_Ranger_BaseColor', '7a4b52', ('Hair_Long',), 'a5552f', ('Hood',), ('idle', 'look', 'wave', 'walk')),
    mira=('Female_Peasant', 'T_Peasant_BaseColor', '', ('Hair_Buns',), '3a2a22', (), ('idle', 'look', 'wave', 'walk')),
    repo=('Male_Peasant', 'T_Peasant_3_BaseColor', '', ('Hair_SimpleParted',), 'b48a4e', (), ('idle', 'look', 'wave', 'walk')),
    lin=('Female_Ranger', 'T_Ranger_BaseColor', '4f6b45', (), '5a3a26', (), ('idle', 'look', 'wave', 'walk')))


def load(path):
    """Brings a model of the kits: its rig and its meshes."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith('Icosphere')]: new.remove(o); bpy.data.objects.remove(o)
    return next(o for o in new if o.type == 'ARMATURE'), [o for o in new if o.type == 'MESH']
def surface(o, slot):
    m = bpy.data.materials.get(slot) or bpy.data.materials.new(slot); o.data.materials.clear(); o.data.materials.append(m)
def refit(o, old, new):
    """Moves a mesh from the rest pose of one rig to that of another."""
    if o.data.shape_keys: o.shape_key_clear()
    go = {b.name: new.data.bones[b.name].matrix_local @ b.matrix_local.inverted() for b in old.data.bones if b.name in new.data.bones}; names = [g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        w = [(names[g.group], g.weight) for g in v.groups if names[g.group] in go]; s = sum(k for _, k in w)
        if s: v.co = sum((go[n] @ v.co * (k / s) for n, k in w), Vector())
    o.parent = new
    for m in o.modifiers:
        if m.type == 'ARMATURE': m.object = new
def keep(o, test):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(f.calc_center_median())], context='FACES'); bm.to_mesh(o.data); bm.free()


def sword(rig):
    """An arming sword in the right fist; in the rest pose it points forwards. Its colours are spots on the outfit's own picture."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); h = rig.data.bones['hand_r'].head_local; at = Vector((h.x - .083, h.y - .012, h.z - .034)); STEEL, HIDE = (.535, .745), (.08, .46)
    def ring(y, w, t, n): return [bm.verts.new(at + Vector((w * math.cos(a), y, t * math.sin(a)))) for a in (2 * math.pi * i / n for i in range(n))]
    def tube(rows, spot, n=4, smooth=False):
        r = [ring(*q, n) for q in rows]; fs = [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for a, b in zip(r, r[1:]) for i in range(n)] + [bm.faces.new(r[0]), bm.faces.new(r[-1])]
        for f in fs:
            f.smooth = smooth
            for l in f.loops: q = l.vert.co - at; l[uv].uv = (spot[0] + q.x * .1, spot[1] + q.y * .012)
    tube([(-.075, .026, .005), (-.60, .021, .0042), (-.80, .016, .0035), (-.885, .002, .001)], STEEL)          # blade
    tube([(-.078, .012, .011), (-.058, .012, .011)], STEEL, 8); [tube([(-.079 + .004 * i, .015 + .0 * i, .0075) for i in range(1)] + [(-.057, .015, .0075)], STEEL) for _ in (0,)]
    for s in (-1, 1):   # guard
        vs = [bm.verts.new(at + Vector((s * x, y, z))) for x, y, z in ((0, -.080, -.009), (0, -.058, -.009), (0, -.058, .009), (0, -.080, .009), (.10, -.088, -.006), (.10, -.072, -.006), (.10, -.072, .006), (.10, -.088, .006))]
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            f = bm.faces.new([vs[i] for i in q])
            for l in f.loops: l[uv].uv = (STEEL[0] + (l.vert.co.x - at.x) * .1, STEEL[1])
    tube([(-.058, .014, .012), (-.02, .0155, .0135), (.02, .0145, .0125), (.062, .013, .0115)], HIDE, 10, True)      # grip
    tube([(.060, .010, .010), (.068, .022, .017), (.085, .025, .019), (.100, .017, .013), (.104, .006, .005)], STEEL, 10, True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('sword'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('sword', me); bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name='hand_r').add(range(len(me.vertices)), 1, 'REPLACE'); o.parent = rig; o.modifiers.new('a', 'ARMATURE').object = rig; return o


def person(name):
    outfit, pic, cloth, hair, dye, drop, moves = WHO[name]; sex = outfit.split('_')[0]
    rig, parts = load(f'{OUT}/Exports/glTF (Godot-Unreal)/Outfits/{outfit}.gltf'); slot = 'kit_' + pic + (f'__c{cloth}' if cloth else '')
    for o in list(parts):
        if any(d in o.name for d in drop): parts.remove(o); bpy.data.objects.remove(o); continue
        if o.data.shape_keys: o.shape_key_clear()
        surface(o, slot)
    base, bare = load(f'{BASE}/Base Characters/Godot - UE/Superhero_{sex}_FullBody.gltf'); H = rig.data.bones['Head'].head_local; hand = abs(rig.data.bones['hand_l'].head_local.x)
    for o in bare:
        refit(o, base, rig)
        if 'Eyes' in o.name: surface(o, 'kit_T_Eye_BaseColor')
        elif 'Eyebrows' in o.name: surface(o, f'kit_T_Hair_1_BaseColor__{dye}')
        else:   # a head and a neck, and for the farmer the hands his sleeves leave free
            surface(o, f'kit_T_{sex}_BaseColor'); keep(o, lambda p: p.z > H.z - (.112 if sex == 'Male' else .078) + (.55 if sex == 'Male' else .4) * max(0, p.y + .02) and abs(p.x) < (.105 if p.z > H.z - .01 else .066) and (hair or p.z < H.z + .12 or p.y < -.045) or outfit == 'Male_Peasant' and abs(p.x) > .47)
    parts += bare; olds = [base]
    for f in hair:
        r, ms = load(f'{BASE}/Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)/{f}.gltf'); olds.append(r)
        for o in ms: refit(o, r, rig); surface(o, f"kit_T_Hair_{2 if f in ('Hair_Long', 'Hair_Buns') else 1}_BaseColor__{dye}"); parts.append(o)
    if name == 'hero': o = sword(rig); surface(o, slot); parts.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers[0].name = 'UVMap'
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = 'body'
    for r in olds: bpy.data.objects.remove(r)
    rig.name = rig.data.name = name; return rig, o, moves


# --- movements ------------------------------------------------------------------------------------------------------
def curve(rows, t):
    """A closed smooth curve through (part of the cycle, value)."""
    t %= 1; x = [r[0] for r in rows]; y = [r[1] for r in rows]; n = len(rows); i = max(k for k in range(n) if x[k] <= t); q = lambda k: (x[k % n] + k // n, y[k % n]); a, b, c, d = q(i - 1), q(i), q(i + 1), q(i + 2)
    u = (t - b[0]) / (c[0] - b[0]); h = c[0] - b[0]; m0, m1 = (c[1] - a[1]) / (c[0] - a[0]) * h, (d[1] - b[1]) / (d[0] - b[0]) * h; return (2 * u ** 3 - 3 * u * u + 1) * b[1] + (u ** 3 - 2 * u * u + u) * m0 + (3 * u * u - 2 * u ** 3) * c[1] + (u ** 3 - u * u) * m1
GAIT = dict(   # degrees over one cycle, from the moment the heel lands: hip and knee bent, toes up
    walk=dict(hip=((0, 27), (.1, 25), (.2, 17), (.3, 8), (.4, -2), (.5, -10), (.58, -7), (.7, 12), (.8, 24), (.9, 29)), knee=((0, 4), (.07, 11), (.15, 17), (.25, 12), (.38, 5), (.5, 11), (.6, 36), (.7, 58), (.8, 45), (.9, 16), (.96, 4)), foot=((0, 1), (.07, -6), (.2, 3), (.4, 10), (.5, 5), (.6, -16), (.7, -8), (.8, 0), (.9, 3)), off=.62),
    run=dict(hip=((0, 36), (.08, 33), (.18, 13), (.28, -9), (.36, -21), (.45, -17), (.57, 10), (.7, 42), (.8, 52), (.9, 46)), knee=((0, 16), (.08, 32), (.15, 40), (.25, 30), (.36, 16), (.48, 54), (.6, 92), (.7, 96), (.8, 68), (.9, 30)), foot=((0, 6), (.08, 14), (.17, 22), (.28, 4), (.37, -22), (.5, -14), (.7, 0), (.9, 6)), off=.37))
def gait(kind, t, armed):
    """The turns of every bone against the rest pose, for one moment of walking or running."""
    g = GAIT[kind]; w = 2 * math.pi * t; run = kind == 'run'; D = {}; yaw, roll, lean = (9, 3, 9) if run else (5, 3, 2)
    c = math.cos(w); D['pelvis'] = rot('Z', yaw * -c) @ rot('Y', roll * math.sin(w)) @ rot('X', lean * .5); D['root'] = Matrix.Identity(3)   # t = 0: the left heel lands
    chest = rot('Z', yaw * 1.1 * c) @ rot('Y', -roll * .5 * math.sin(w)) @ rot('X', lean + (1.5 * math.cos(2 * w) if run else .8 * math.cos(2 * w)))
    for n, k in (('spine_01', .3), ('spine_02', .65), ('spine_03', 1)): D[n] = D['pelvis'].to_quaternion().slerp(chest.to_quaternion(), k).to_matrix()
    D['neck_01'] = rot('Z', yaw * .3 * c) @ rot('X', lean * .5); D['Head'] = rot('X', lean * .15)
    for s, at, d in (('l', t, 1), ('r', t + .5, -1)):
        hip, knee, foot = (curve(g[k], at) for k in ('hip', 'knee', 'foot')); toe = max(0, 26 * math.exp(-((at % 1 - g['off'] + .1) / .07) ** 2))
        leg = rot('Y', -d * 1.5) @ rot('X', -hip); D['thigh_' + s] = rot('Z', yaw * -.5 * c) @ leg; D['calf_' + s] = D['thigh_' + s] @ rot('X', knee); D['foot_' + s] = D['calf_' + s] @ rot('X', -foot) @ rot('Z', d * 5); D['ball_' + s] = D['foot_' + s] @ rot('X', -toe)
        swing = -math.cos(2 * math.pi * (at - .02)); hold = armed and s == 'r'   # the arm goes against the leg of its side
        a = swing * ((34 if run else 20) * (.75 if hold else 1)) - (6 if run else 0); bend = (88 + 12 * swing if run else 22 + 12 * swing) - (18 if hold and run else 0) + (12 if hold and not run else 0); out = 14 if run else 8 + 4 * hold
        D['clavicle_' + s] = D['spine_03'] @ rot('Z', -d * swing * (6 if run else 3)); up = D['spine_03'] @ rot('X', -a) @ rot('Y', d * (90 - out)); D['upperarm_' + s] = up @ rot('X', 12); D['lowerarm_' + s] = D['upperarm_' + s] @ rot('Z', -d * bend); D['hand_' + s] = D['lowerarm_' + s] @ (rot('Z', d * 28) @ rot('X', 14) if hold else rot('Y', d * 6))
    return D
def fingers(D, s, grip):
    d = 1 if s == 'l' else -1; H = D['hand_' + s]
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        a = (68, 150, 205) if grip else (12 + 4 * i, 34 + 6 * i, 50 + 8 * i)
        for j in range(3): D[f'{f}_0{j + 1}_{s}'] = H @ rot('Y', d * a[j])
    for j, (a, b) in enumerate(((38, 0), (58, 28), (70, 62)) if grip else ((14, 0), (20, 6), (26, 12))): D[f'thumb_0{j + 1}_{s}'] = H @ rot('X', a) @ rot('Z', d * b)
def solve(rig, D, hips):
    """Turns against the rest pose become what Blender wants to hear; hips: where the pelvis is."""
    P, B = {}, {}
    for b in rig.data.bones:
        rest = b.matrix_local; up = b.parent; d = D.get(b.name) or (P[up.name].to_3x3() @ up.matrix_local.to_3x3().inverted() if up else Matrix.Identity(3)); r = (d @ rest.to_3x3()).normalized().to_4x4()
        free = P[up.name] @ up.matrix_local.inverted() @ rest if up else rest; r.translation = hips if b.name == 'pelvis' else free.translation; P[b.name] = r; B[b.name] = free.inverted() @ r
    return P, B
def soles(rig, P):
    """The lowest the feet reach."""
    low = 9
    for s in 'lr':
        for n, q in (('foot_', (.0, .10, 0)), ('foot_', (.0, -.06, 0)), ('ball_', (0, -.09, 0))): b = rig.data.bones[n + s]; a = Vector((b.head_local.x, b.head_local.y + q[1], 0)); low = min(low, (P[n + s] @ b.matrix_local.inverted() @ a).z)
    return low
def write(rig, name, frames):
    """Keys for every bone in every frame."""
    act = bpy.data.actions.new(name); rig.animation_data_create(); rig.animation_data.action = act
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    last = {}
    for i, B in enumerate(frames):
        for b in rig.pose.bones:
            q = B[b.name].to_quaternion()
            if b.name in last and last[b.name].dot(q) < 0: q.negate()
            last[b.name] = q; b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=i + 1)
            if b.name == 'pelvis': b.location = B[b.name].translation; b.keyframe_insert('location', frame=i + 1)
    t = rig.animation_data.nla_tracks.new(); t.name = name; t.strips.new(name, 1, act).name = name; t.mute = True; rig.animation_data.action = None

MAP = dict(pelvis='hips', spine_02='spine', spine_03='chest', neck_01='neck', Head='head', **{f'{a}_{s.lower()}': b + s for s in 'LR' for a, b in dict(clavicle='shoulder', upperarm='arm', lowerarm='fore', hand='hand', thigh='leg', calf='shin', foot='foot').items()})
def source():
    """The swordsman of the Unity version: for each movement and frame, how each bone is turned and where the hips are."""
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '../../unity/game/Assets/Models/suit_knight.fbx')); new = [o for o in bpy.data.objects if o not in before]; rig = next(o for o in new if o.type == 'ARMATURE'); W = rig.matrix_world
    rest = {b.name: (W @ b.matrix_local) for b in rig.data.bones}; way = {b.name: ((W @ b.tail_local) - (W @ b.head_local)).normalized() for b in rig.data.bones}; blade = None
    for o in new:
        if o.type == 'MESH' and o.name.startswith('sword'): p = np.array([o.matrix_world @ v.co for v in o.data.vertices]); h = np.array(rest['handR'].translation); far = p[np.argmax(((p - h) ** 2).sum(1))]; c = p.mean(0); u, s, vt = np.linalg.svd(p - c, full_matrices=False); blade = Vector(vt[0]); blade *= 1 if blade.dot(Vector(far - h)) > 0 else -1; flat = Vector(vt[1])
    clips = {}; want = {m for w in WHO.values() for m in w[6]} - {'walk', 'run'}
    for a in list(bpy.data.actions):
        n = a.name.split('|')[-1]
        if n not in want: continue
        rig.animation_data.action = a
        if hasattr(rig.animation_data, 'action_slot') and a.slots: rig.animation_data.action_slot = a.slots[0]
        f0, f1 = (int(v) for v in a.frame_range); rows = []
        for f in range(f0, f1 + 1): bpy.context.scene.frame_set(f); M = {b.name: W @ b.matrix for b in rig.pose.bones}; rows.append(({k: (M[k].to_3x3() @ rest[k].to_3x3().inverted()).to_quaternion().to_matrix() for k in M}, M['hips'].translation.copy()))
        clips[n] = rows
    for o in new: bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    print('PEOPLE blade', [round(v, 2) for v in blade], 'flat', [round(v, 2) for v in flat]); return clips, way, blade, flat, rest['hips'].translation.copy()


def move(rig, moves, SRC, armed):
    clips, way, blade, flat, hips0 = SRC; bones = rig.data.bones; H0 = bones['pelvis'].head_local; big = H0.z / hips0.z; steps = {}
    aim = lambda n: ((bones[{'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot', 'clavicle': 'upperarm', 'hand': 'middle_01'}[n[:-2]] + n[-2:]].head_local) - bones[n].head_local).normalized()
    A = {}   # what turns our rest pose into that of the source: arms hang there and are stretched out here
    for n, k in MAP.items(): A[n] = aim(n).rotation_difference(way[k]).to_matrix() if n[:-2] in ('upperarm', 'lowerarm', 'thigh', 'calf') else Matrix.Identity(3)
    A['hand_l'] = A['lowerarm_l'].copy(); f3 = lambda a, b: Matrix((a, (b - a * a.dot(b)).normalized(), a.cross((b - a * a.dot(b)).normalized()))).transposed()
    A['hand_r'] = f3(blade, way['handR']) @ f3(-Y, aim('hand_r')).transposed() if armed else A['lowerarm_r'].copy()
    for name in moves:
        frames = []
        if name in GAIT:
            n = 33 if name == 'walk' else 21; g = GAIT[name]; poses = []
            for i in range(n):
                D = gait(name, i / (n - 1), armed); fingers(D, 'l', name == 'run'); fingers(D, 'r', armed or name == 'run'); P, _ = solve(rig, D, H0); poses.append((D, H0.z - soles(rig, P)))
            z = np.array([p[1] for p in poses[:-1]]); m = n - 1
            if name == 'run':   # both feet are off the ground for a moment: there the body flies in an arc
                ph = np.arange(m) / m * 2 % 1; stance = ph < g['off'] * 2 - .02; idx = np.arange(m); keep_ = np.concatenate([idx[stance] - m, idx[stance], idx[stance] + m]); z = np.interp(idx, keep_, np.tile(z[stance], 3)); fly = np.clip((ph - g['off'] * 2) / (1 - g['off'] * 2), 0, 1); z = z + .055 * np.sin(np.pi * fly)
            for _ in range(2): z = (np.roll(z, 1) + 2 * z + np.roll(z, -1)) / 4
            feet = []
            for i, (D, _) in enumerate(poses): w = 2 * math.pi * i / m; P, B = solve(rig, D, Vector((H0.x + (.018 if name == 'walk' else .01) * math.sin(w), H0.y, z[i % m]))); frames.append(B); feet.append(P['ball_l'].translation.y)
            k0, k1 = (int(round(m * q)) for q in ((.12, .5) if name == 'walk' else (.06, .32))); steps[name] = (feet[k1] - feet[k0]) / (k1 - k0) * m
        else:
            for R, hips in clips[name]:
                D = {n: R[k] @ A[n] for n, k in MAP.items()}; D['spine_01'] = R['hips'].to_quaternion().slerp(R['spine'].to_quaternion(), .5).to_matrix(); fingers(D, 'l', False); fingers(D, 'r', armed)
                at = H0 + (hips - hips0) * big * .8; at.z = H0.z; P, _ = solve(rig, D, at)
                at.z -= min([soles(rig, P)] + [P[n].translation.z - r for n, r in dict(pelvis=.12, spine_03=.13, Head=.06, calf_l=.06, calf_r=.06, lowerarm_l=.05, lowerarm_r=.05).items()])   # whatever is lowest lies on the ground
                if name in ('spin', 'cheer'): at.z += max(0, (hips.z - hips0.z) * big * .5)
                frames.append(solve(rig, D, at)[1])
        write(rig, name, frames)
    return steps


def pictures():
    os.makedirs(RAW + '/kit', exist_ok=True); tex, glf = OUT + '/Textures', BASE + '/Base Characters/Textures'; gl = glf + '/Normals Unity - Godot'
    rows = [(f'T_{k}{v}_BaseColor', f'{tex}/{k}/T_{k}{v}_BaseColor.png', 2048) for k in ('Ranger', 'Peasant') for v in ('', '_3') if f'T_{k}{v}_BaseColor' in {w[1] for w in WHO.values()}] + [(f'T_{k}_{b}', f'{tex}/{k}/T_{k}_{a}.png', 2048 if a == 'Normal' else 1024) for k in ('Ranger', 'Peasant') for a, b in (('Normal', 'N'), ('ORM', 'ORM'))]
    rows += [('T_Male_BaseColor', f'{glf}/T_Superhero_Male_Ligh.png', 2048), ('T_Female_BaseColor', f'{glf}/T_Superhero_Female_Light_BaseColor.png', 2048), ('T_Eye_BaseColor', f'{glf}/T_Eye_Brown.png', 512)] + [(f'T_{s}_N', f'{gl}/T_Superhero_{s}_Normal.png', 1024) for s in ('Male', 'Female')]
    rows += [(f'T_Hair_{i}_BaseColor', f'{glf}/T_Hair_{i}_BaseColor.png', 1024) for i in (1, 2)] + [(f'T_Hair_{i}_N', f'{gl}/T_Hair_{i}_Normal.png', 1024) for i in (1, 2)]
    i = bpy.data.images.new('plain', 8, 8); i.colorspace_settings.name = 'Non-Color'; i.pixels = [1., .62, 0., 1.] * 64; i.filepath_raw = RAW + '/kit/T_Plain_ORM.png'; i.file_format = 'PNG'; i.save()
    for new, old, size in rows: subprocess.run(['sips', '-Z', str(size), old, '--out', f'{RAW}/kit/{new}.png'], check=True, capture_output=True)


if __name__ == '__main__':
    if not ONLY: pictures()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS; SRC = source()
    for name in ONLY or WHO:
        rig, body, moves = person(name); steps = move(rig, moves, SRC, name == 'hero')
        for t in rig.animation_data.nla_tracks: t.mute = False
        for b in rig.pose.bones: b.matrix_basis = Matrix.Identity(4)
        bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body.select_set(True)
        bpy.ops.export_scene.fbx(filepath=f'{RAW}/{name}.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS')
        print('PEOPLE', name, len(body.data.polygons), 'faces', [m.name for m in body.data.materials], 'metres in one cycle', {k: round(v, 2) for k, v in steps.items()}, os.path.getsize(f'{RAW}/{name}.fbx') // 1024, 'kB')
        for t in rig.animation_data.nla_tracks: t.mute = True
        body.name = body.data.name = name + '_body'; rig['moves'] = ' '.join(moves); rig.location.x = 60 + 3 * list(WHO).index(name)
    if SHOW: exec(open(os.path.join(HERE, 'people_show.py')).read())
