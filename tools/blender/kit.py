"""Small modelling kit on top of Blender's Python API.

Everything is Z up and faces -Y, one unit is about one metre. Colours live on the vertices, so a
whole model is one material and one draw call. glTF turns -Y into +Z for the game.
"""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'public', 'models')


SHINE = {}   # colour -> 0 (matte) to 1 (metal); kept as what is missing from the alpha of a vertex
def lit(c):
    """Mark a colour as a lamp: the game shows it at full strength, even in shade."""
    SHINE[c] = 1.; return c


def rgb(c):
    """'#rrggbb' or a tuple, as linear colour."""
    if not isinstance(c, str): return np.array(c[:3], float)
    v = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# --- clay: blended blobs turned into a smooth mesh ----------------------------------------------

def surface_nets(f, lo, h):
    """Mesh the zero level of a sampled field. Returns points and quads."""
    s = f < 0
    cut = lambda a, d: a[tuple(slice(o, a.shape[i] - 1 + o) for i, o in enumerate(d))]
    corners = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    total = sum(cut(s, d).astype(int) for d in corners)
    active = (total > 0) & (total < 8)
    p, n = np.zeros(active.shape + (3,)), np.zeros(active.shape)
    for a in corners:
        for ax in range(3):
            if a[ax]: continue
            b = tuple(1 if i == ax else a[i] for i in range(3))
            fa, fb = cut(f, a), cut(f, b)
            m = (cut(s, a) != cut(s, b)) & active
            t = np.where(m, fa / np.where(m, fa - fb, 1), 0)
            for i in range(3): p[..., i] += np.where(m, a[i] + (t if i == ax else 0), 0)
            n += m
    idx = np.full(active.shape, -1); idx[active] = np.arange(active.sum())
    cells = np.argwhere(active)
    pts = np.array(lo) + h * (cells + p[active] / n[active][:, None])
    quads = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        sl = lambda o: tuple(slice(o, s.shape[i] - 1 + o) if i == ax else slice(1, s.shape[i] - 1) for i in range(3))
        a, b = s[sl(0)], s[sl(1)]
        for flip in (0, 1):
            e = np.argwhere((a & ~b) if not flip else (~a & b))
            if not len(e): continue
            e[:, u] += 1; e[:, v] += 1
            def at(du, dv):
                c = e.copy(); c[:, u] -= du; c[:, v] -= dv
                return idx[c[:, 0], c[:, 1], c[:, 2]]
            q = np.stack([at(1, 1), at(0, 1), at(0, 0), at(1, 0)], 1)
            quads.append(q if not flip else q[:, ::-1])
    q = np.vstack(quads)
    return pts, q[(q >= 0).all(1)]


def dab(c, color, inside, width=.03):
    """Paint where inside (a signed distance, positive within) with a soft edge."""
    return c + (rgb(color) - c) * np.clip(.5 + np.asarray(inside, float) / width, 0, 1)[:, None]


class Blob:
    """A capsule from a to b whose radius goes from ra to rb. squash flattens it along an axis."""
    def __init__(self, a, ra, b=None, rb=None, color='#ffffff', bone=None, squash=(1, 1, 1), cut=False):
        self.a, self.b = np.array(a, float), np.array(b if b is not None else a, float)
        self.ra, self.rb = ra, ra if rb is None else rb
        self.color, self.bone, self.q, self.cut = rgb(color), bone, np.array(squash, float), cut

    def dist(self, p):
        mid = (self.a + self.b) / 2
        p, a, b = (p - mid) / self.q, (self.a - mid) / self.q, (self.b - mid) / self.q
        d = b - a; l = (d @ d)
        t = np.clip(((p - a) @ d) / l, 0, 1) if l > 1e-9 else np.zeros(len(p))
        r = self.ra + (self.rb - self.ra) * t
        return (np.linalg.norm(p - a - t[:, None] * d, axis=1) - r) * self.q.min() ** .5

    def box(self):
        r = np.maximum(self.ra, self.rb) * np.maximum(self.q, 1) * 1.05
        return np.minimum(self.a, self.b) - r, np.maximum(self.a, self.b) + r


class Model:
    """Collects painted, weighted geometry and turns it into one object."""
    def __init__(self, name):
        self.name, self.bm = name, bmesh.new()
        self.col = self.bm.verts.layers.float_color.new('Col')
        self.wgt = self.bm.verts.layers.deform.verify()
        self.bones = {}

    facet = 0   # share of the triangles that clay keeps when it is cut into flat facets; 0 leaves it smooth
    def _bone(self, name): return self.bones.setdefault(name, len(self.bones))

    def clay(self, blobs, h=.04, k=.08, paint=None, spread=.05):
        """Blend blobs into one skin. k is the softness of the joins, paint(points, colours) may repaint."""
        if self.facet:
            t = Model('facets'); t.facet = 0; t.bones = self.bones; t.clay(blobs, h, k, paint, spread); t._thin(self.facet)
            col, wgt = t.bm.verts.layers.float_color['Col'], t.bm.verts.layers.deform.verify(); vs = {}
            for v in t.bm.verts:
                n = vs[v] = self.bm.verts.new(v.co); n[self.col] = v[col]
                for i, x in v[wgt].items(): n[self.wgt][i] = x
            for f in t.bm.faces:
                q = [vs[v] for v in f.verts]
                if not self.bm.faces.get(q): self.bm.faces.new(q).smooth = False
            t.bm.free(); return self
        solid, holes = [b for b in blobs if not b.cut], [b for b in blobs if b.cut]
        lo = np.min([b.box()[0] for b in solid], 0) - 3 * h; hi = np.max([b.box()[1] for b in solid], 0) + 3 * h
        axes = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
        g = np.stack(np.meshgrid(*axes, indexing='ij'), -1); shape = g.shape[:3]; g = g.reshape(-1, 3)
        def field(p):
            f = np.full(len(p), 1e3)
            for b in solid:
                d = b.dist(p); m = np.clip(.5 + .5 * (f - d) / k, 0, 1)
                f = f + (d - f) * m - k * m * (1 - m)
            for b in holes:
                d = -b.dist(p); m = np.clip(.5 - .5 * (f - d) / (k * .4), 0, 1)
                f = f + (d - f) * m + k * .4 * m * (1 - m)
            return f
        pts, quads = surface_nets(field(g).reshape(shape), lo, h)
        d = np.stack([b.dist(pts) for b in solid], 1); d = d - d.min(1, keepdims=True)
        w = np.exp(-d / (h * .45)); w /= w.sum(1, keepdims=True)
        c = w @ np.array([b.color for b in solid])
        if paint: c = paint(pts, c)
        bw = np.exp(-d / spread); bw /= bw.sum(1, keepdims=True)
        vs = [self.bm.verts.new(p) for p in pts]
        for v, cc, ww in zip(vs, c, bw):
            v[self.col] = (*cc, 1)
            sums = {}
            for b, x in zip(solid, ww):
                if b.bone: sums[b.bone] = sums.get(b.bone, 0) + x
            for n, x in sorted(sums.items(), key=lambda i: -i[1])[:4]:
                if x > .02: v[self.wgt][self._bone(n)] = float(x)
        for q in quads:
            f = self.bm.faces.new([vs[i] for i in q]); f.smooth = True
        return self

    def _finish(self, verts, loc, rot, scale, color, bone, smooth, top):
        m = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)
        c, t = rgb(color), rgb(top) if top else None
        zs = [v.co.z for v in verts]; z0, z1 = min(zs), max(zs)
        for v in verts:
            cc = c if t is None else c + (t - c) * ((v.co.z - z0) / max(1e-6, z1 - z0))
            v[self.col] = (*cc, 1 - (SHINE.get(color, 0) if isinstance(color, str) else 0))
            if bone: v[self.wgt][self._bone(bone)] = 1.
        for f in {f for v in verts for f in v.link_faces}: f.smooth = smooth
        return verts

    def box(self, loc, size, color, rot=(0, 0, 0), bevel=.03, bone=None, top=None, taper=1.):
        vs = bmesh.ops.create_cube(self.bm, size=1)['verts']
        for v in vs:
            if v.co.z > 0: v.co.x *= taper; v.co.y *= taper
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if bevel:
            es = list({e for v in vs for e in v.link_edges})
            r = bmesh.ops.bevel(self.bm, geom=es, offset=min(bevel, min(size) * .45), segments=1, affect='EDGES', profile=.5)
            vs = list({v for f in r['faces'] for v in f.verts} | {v for v in vs if v.is_valid})
        return self._finish(vs, loc, rot, (1, 1, 1), color, bone, False, top)

    def cone(self, loc, r1, r2, h, color, rot=(0, 0, 0), n=10, bone=None, top=None, smooth=True, scale=(1, 1, 1)):
        """Cone, cylinder or prism standing on loc."""
        vs = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=n, radius1=r1, radius2=max(r2, 1e-4), depth=h)['verts']
        for v in vs: v.co.z += h / 2
        self._finish(vs, loc, rot, scale, color, bone, smooth, top)
        if smooth:
            for f in {f for v in vs for f in v.link_faces}:
                if len(f.verts) > 4: f.smooth = False
        return vs

    def ball(self, loc, r, color, scale=(1, 1, 1), rot=(0, 0, 0), bone=None, top=None, n=12):
        vs = bmesh.ops.create_uvsphere(self.bm, u_segments=n, v_segments=max(4, n * 2 // 3), radius=r)['verts']
        return self._finish(vs, loc, rot, scale, color, bone, True, top)

    def rock(self, loc, r, color, scale=(1, 1, 1), seed=0, detail=1, rough=.25, top=None, rot=(0, 0, 0), smooth=False):
        rng = np.random.default_rng(seed)
        vs = bmesh.ops.create_icosphere(self.bm, subdivisions=detail, radius=r)['verts']
        for v in vs: v.co *= 1 + rng.uniform(-rough, rough)
        return self._finish(vs, loc, rot, scale, color, None, smooth, top)

    def prism(self, pts, y0, y1, color, bone=None, top=None, axis='y'):
        """Extrude an outline given in x, z along y (or outline in y, z along x)."""
        def at(a, z, t): return (a, t, z) if axis == 'y' else (t, a, z)
        lo, hi = [self.bm.verts.new(at(a, z, y0)) for a, z in pts], [self.bm.verts.new(at(a, z, y1)) for a, z in pts]
        n = len(pts); self.bm.faces.new(lo); self.bm.faces.new(hi[::-1])
        for i in range(n): self.bm.faces.new((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]))
        vs = lo + hi
        bmesh.ops.recalc_face_normals(self.bm, faces=list({f for v in vs for f in v.link_faces}))
        return self._finish(vs, (0, 0, 0), (0, 0, 0), (1, 1, 1), color, bone, False, top)

    def _thin(self, keep):
        me = bpy.data.meshes.new('tmp'); self.bm.to_mesh(me); ob = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(ob)
        for n in self.bones: ob.vertex_groups.new(name=n)
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = keep
        bpy.context.view_layer.update()
        self.bm.free(); bm = self.bm = bmesh.new(); bm.from_mesh(bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())))
        bpy.data.objects.remove(ob)
        self.col = bm.verts.layers.float_color['Col']
        self.wgt = bm.verts.layers.deform.verify()

    def build(self, ao=.55, ao_len=.8, rig=None, floor=True, jitter=0., seed=0, keep=1.):
        """Make the object, darkening corners and undersides with baked ambient occlusion."""
        if keep < 1 and not self.facet: self._thin(keep)
        bm = self.bm
        bm.normal_update()
        if ao:
            # hard edges need their own corners, or the shade would bleed around them
            bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and not all(f.smooth for f in e.link_faces)])
            bm.normal_update(); bm.verts.ensure_lookup_table()
            tree = BVHTree.FromBMesh(bm)
            rng = np.random.default_rng(1); dirs = rng.normal(size=(20, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
            dirs = [Vector(d) for d in dirs]
            for v in bm.verts:
                n = v.normal; o = v.co + n * .012; hit = tot = 0.
                for d in dirs:
                    c = d.dot(n)
                    if c < 0: d, c = -d, -c
                    tot += c
                    r = tree.ray_cast(o, d, ao_len)
                    if r[0] is not None: hit += c * (1 - r[3] / ao_len)
                    elif floor and d.z < 0 and o.z / -d.z < ao_len: hit += c * (1 - max(0, o.z) / -d.z / ao_len) * .7
                k = 1 - ao * hit / tot
                c = v[self.col]; k = k if c[3] > .01 else 1; v[self.col] = (c[0] * k, c[1] * k * .985, c[2] * (k + (1 - k) * .12), c[3])
        if self.facet:   # one flat colour to a facet
            for f in bm.faces:
                if not f.smooth and len(f.verts) == 3:
                    c = sum((Vector(v[self.col]) for v in f.verts), Vector((0, 0, 0, 0))) / 3
                    for v in f.verts: v[self.col] = c
        if jitter:
            rng = np.random.default_rng(seed)
            for f in bm.faces:
                if f.smooth: continue
                j = 1 + rng.uniform(-jitter, jitter)
                for v in f.verts: c = v[self.col]; v[self.col] = (c[0] * j, c[1] * j, c[2] * j, c[3])
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        me.materials.append(material()); me.color_attributes.active_color_name = 'Col'; me.color_attributes.render_color_index = 0
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob)
        for n in self.bones: ob.vertex_groups.new(name=n)
        if rig:
            ob.parent = rig; m = ob.modifiers.new('rig', 'ARMATURE'); m.object = rig
        return ob


def material(name='paint', rough=.75, metal=0., glow=0.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
    m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
    return m


# --- skeletons and movement ----------------------------------------------------------------------

def skeleton(name, bones):
    """bones: name -> (head, tail, parent)."""
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bones.items():
        b = arm.edit_bones.new(n); b.head, b.tail = h, t
        if p: b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ob.pose.bones: pb.rotation_mode = 'QUATERNION'
    return ob


FPS = 30
# Parts that trail behind what carries them: bone name start -> (how much, swings per second)
SOFT = {'tail': (.5, 2.6), 't1': (.45, 2.6), 't2': (.55, 2.4), 't3': (.6, 2.2), 'ear': (.6, 3), 'cape': (.6, 2.4), 'cap': (.4, 3.2), 'head': (.22, 4), 'fore': (.3, 4.5), 'hand': (.35, 5), 'claw': (.35, 4), 'wb': (.4, 2.6), 'top': (.4, 3)}
LOOPS = ('idle', 'walk', 'run', 'guard', 'box')


def soften(rig, frames, loop):
    """Let loose parts lag and swing past, each on a spring that follows the bones it hangs from."""
    zero = (0, 0, 0); out = [dict(f) for f in frames]
    for b in rig.data.bones:
        k = next((v for n, v in SOFT.items() if b.name.startswith(n)), None)
        up = [q.name for q in b.parent_recursive if q.name != 'root']
        if not k or not up or not any(n in f for f in frames for n in up): continue
        amount, w = k[0], k[1] * math.tau
        for ax in range(3):
            goal = [f.get(b.name, zero)[ax] + sum(f.get(n, zero)[ax] for n in up) for f in frames]
            x, v, run = goal[0], 0, frames[:-1] * 4 + frames if loop else frames
            for i in range(len(run)):
                g = goal[i % (len(frames) - 1) if loop and i < len(run) - 1 else i if not loop else -1]
                for _ in range(6): v += ((g - x) * w * w - v * w * 1.05) / FPS / 6; x += v / FPS / 6
                n = i - (len(run) - len(frames))
                if n >= 0: own = list(out[n].get(b.name, zero)); own[ax] += max(-20, min(20, (x - g) * amount)); out[n][b.name] = tuple(own)
    return out


def animate(rig, name, seconds, pose, keys=12):
    """pose(t) for t from 0 to 1 gives bone -> (x, y, z) degrees about the world axes, plus optional 'bone@' -> (dx, dy, dz)."""
    bpy.context.scene.render.fps = FPS; count = round(seconds * FPS)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    rig.animation_data_create(); rig.animation_data.action = act
    frames = soften(rig, [pose(i / count) for i in range(count + 1)], name in LOOPS); used = set().union(*frames)
    for frame, p in enumerate(frames):
        for pb in rig.pose.bones:
            rest = pb.bone.matrix_local.to_3x3()
            if pb.name in used:
                a = p.get(pb.name, (0, 0, 0))
                if pb.name == 'jaw': a = (max(0, a[0]), *a[1:])
                q = Euler([math.radians(x) for x in a]).to_matrix()
                pb.rotation_quaternion = (rest.inverted() @ q @ rest).to_quaternion()
                pb.keyframe_insert('rotation_quaternion', frame=frame)
            if pb.name + '@' in used:
                pb.location = rest.inverted() @ Vector(p.get(pb.name + '@', (0, 0, 0)))
                pb.keyframe_insert('location', frame=frame)
    slot = rig.animation_data.action_slot
    rig.animation_data.action = None
    tr = rig.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, 0, act); st.name = name
    if slot: st.action_slot = slot
    tr.mute = True
    for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)


def stride(u, duty, reach=.75):
    """One foot through a step: how far along (-1 ahead, 1 behind) and how far through the air (0 to 1, or None on the ground).
    On the ground it moves back evenly, as the ground does; in the air it carries on past both ends."""
    u %= 1
    if u < duty: return -1 + 2 * u / duty, None
    w = (u - duty) / (1 - duty); m = 2 / duty * (1 - duty) * reach
    return (2 * w ** 3 - 3 * w * w + 1) + (w ** 3 - 2 * w * w + w) * m - (3 * w * w - 2 * w ** 3) + (w ** 3 - w * w) * m, w


def post(n, u, duty, swing, lift):
    """A leg of one piece: it swings from the hip and is drawn up as it comes forward."""
    along, air = stride(u, duty); up = 0 if air is None else math.sin(math.pi * air) ** 1.2
    return {n: (along * swing - up * swing * .3, 0, 0), n + '@': (0, 0, up * lift)}


def reach_leg(hip, knee, ankle, y, z, side=-1):
    """Turns of thigh and shin, in degrees, that bring the ankle to (y, z). Points are (y, z) at rest; the knee bends to side."""
    a, b = math.dist(hip, knee), math.dist(knee, ankle); dy, dz = y - hip[0], z - hip[1]
    d = min(max(math.hypot(dy, dz), abs(a - b) + .01), (a + b) * .9995); ang = lambda p, q: math.atan2(q[0] - p[0], p[1] - q[1])
    line = math.atan2(dy, -dz); A = math.acos((a * a + d * d - b * b) / (2 * a * d)); B = math.acos((b * b + d * d - a * a) / (2 * b * d))
    thigh = line + side * A - ang(hip, knee); shin = line - side * B - ang(knee, ankle)
    return math.degrees(thigh), math.degrees(shin - thigh)


def export(name, objects=None):
    os.makedirs(OUT, exist_ok=True)
    if objects:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objects: o.select_set(True)
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=bool(objects), export_apply=False, export_yup=True,
                              export_vertex_color='ACTIVE', export_animation_mode='NLA_TRACKS', export_texcoords=False, export_image_format='NONE')
    print(f'{name}.glb', os.path.getsize(path) // 1024, 'kB', sum(len(p.vertices) - 2 for o in (objects or bpy.data.objects) if o.type == 'MESH' for p in o.data.polygons), 'triangles')


def save_blend(name):
    d = os.path.join(ROOT, 'tools', 'blender', 'files'); os.makedirs(d, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, name + '.blend'), compress=True)


# --- pictures --------------------------------------------------------------------------------------

def studio(w, h, target, dist, yaw=-30, pitch=18, lens=60, clear=False, ortho=None, ground='#9fb98a'):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y, r.film_transparent = w, h, clear
    sc.view_settings.view_transform = 'Standard'
    sc.eevee.taa_render_samples = 24
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .68, .85, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .75
    def lamp(rot, e, c):
        l = bpy.data.lights.new('l', 'SUN'); l.energy, l.color, l.angle = e, c, .12
        o = bpy.data.objects.new('l', l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o); return o
    made = [lamp((48, 0, -38), 3.1, (1, .95, .86)), lamp((65, 0, 140), .7, (.7, .82, 1))]
    if not clear:
        me = bpy.data.meshes.new('g'); s = 60; me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb(ground), 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
        me.materials.append(m); g = bpy.data.objects.new('g', me); sc.collection.objects.link(g); made.append(g)
    cam = bpy.data.cameras.new('c'); cam.lens = lens
    if ortho: cam.type, cam.ortho_scale = 'ORTHO', ortho
    c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c; made.append(c)
    y, p = math.radians(yaw), math.radians(pitch); t = Vector(target)
    c.location = t + Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler()
    return made


def shot(path):
    r = bpy.context.scene.render; r.filepath = path; r.use_stamp_filename = False; bpy.ops.render.render(write_still=True)


def play(rig, name, t):
    """Put the rig at a moment of one of its movements, for pictures."""
    for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    for tr in rig.animation_data.nla_tracks:
        tr.mute = tr.name != name
        if tr.name == name: end = tr.strips[0].frame_end
    f = end * t; bpy.context.scene.frame_set(int(f), subframe=f % 1)
