"""Shapes, surfaces and light for the Unity version: soft solids, cloth, locks of hair, and materials that look like what they are.

Everything is in metres, facing -y, standing on z = 0.
"""
import bpy, math, os, sys
import numpy as np
import openvdb
from mathutils import Vector, Matrix, Euler, Quaternion, noise
from mathutils.bvhtree import BVHTree

sin, cos, pi, tau, rad = math.sin, math.cos, math.pi, math.tau, math.radians
V = Vector
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def lin(c):
    if not isinstance(c, str): return np.array(c[:3], float)
    v = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def mix(a, b, t): return lin(a) + (lin(b) - lin(a)) * float(np.clip(t, 0, 1))
def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def ramp(x, *ks): return float(np.interp(x, [k[0] for k in ks], [k[1] for k in ks]))
def wob(*p, s=1.): p = (*p, 0, 0)[:3]; return noise.noise(V(p) * s)


# --- meshes --------------------------------------------------------------------------------------------
def mesh(name, verts, faces, mat, uvs=None, cols=None, smooth=True):
    """uvs and cols are given for each vertex."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces]); me.validate()
    idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx)
    if uvs is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uvs, float)[idx].ravel())
    a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(me.vertices), 4)); c[:, :3] = 1 if cols is None else np.asarray(cols)
    a.data.foreach_set('color', c.ravel()); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def join(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    obs[0].name = name; return obs[0]


def modify(ob, kind, **k):
    m = ob.modifiers.new(kind, kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=m.name); return ob


def tree(ob): me = ob.data; return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])


class Clay:
    """Soft solids melted together on a grid."""
    def __init__(s, lo, hi, h):
        s.h, s.lo = h, np.array(lo, float); n = np.ceil((np.array(hi) - s.lo) / h).astype(int) + 1
        g = np.meshgrid(*[np.arange(k, dtype=np.float32) * h + l for k, l in zip(n, s.lo)], indexing='ij'); s.x, s.y, s.z = g; s.d = np.full(n, 1., np.float32)
    def ell(s, c, r, rot=(0, 0, 0)):
        R = np.array(Euler([rad(a) for a in rot]).to_matrix()).T; p = np.stack([s.x - c[0], s.y - c[1], s.z - c[2]]); p = np.tensordot(R, p, 1).astype(np.float32)
        r = np.array(r if hasattr(r, '__len__') else (r,) * 3, np.float32)[:, None, None, None]; a = np.sqrt(((p / r) ** 2).sum(0)); b = np.sqrt(((p / r ** 2) ** 2).sum(0)); return a * (a - 1) / np.maximum(b, 1e-6)
    def rod(s, a, ra, b, rb):
        a, b = np.array(a, float), np.array(b, float); u = b - a; t = np.clip(((s.x - a[0]) * u[0] + (s.y - a[1]) * u[1] + (s.z - a[2]) * u[2]) / u.dot(u), 0, 1)
        return np.sqrt((s.x - a[0] - t * u[0]) ** 2 + (s.y - a[1] - t * u[1]) ** 2 + (s.z - a[2] - t * u[2]) ** 2) - (ra + (rb - ra) * t)
    def box(s, c, r, round=.01, rot=(0, 0, 0)):
        R = np.array(Euler([rad(a) for a in rot]).to_matrix()).T; p = np.abs(np.tensordot(R, np.stack([s.x - c[0], s.y - c[1], s.z - c[2]]), 1)) - (np.array(r) - round)[:, None, None, None]
        return np.sqrt((np.maximum(p, 0) ** 2).sum(0)) + np.minimum(p.max(0), 0) - round
    def add(s, d, k=.0):
        if k <= 0: s.d = np.minimum(s.d, d)
        else: h = np.maximum(k - np.abs(s.d - d), 0) / k; s.d = np.minimum(s.d, d) - h * h * k / 4
        return s
    def cut(s, d, k=.0):
        e = -d
        if k <= 0: s.d = np.maximum(s.d, e)
        else: h = np.maximum(k - np.abs(s.d - e), 0) / k; s.d = np.maximum(s.d, e) + h * h * k / 4
        return s
    def build(s, name, mat, paint=None, smooth=2, faces=None):
        g = openvdb.FloatGrid(1.); g.copyFromArray(s.d.astype(np.float32)); p, q = g.convertToQuads(0.); p = p * s.h + s.lo
        ob = mesh(name, p, [f[::-1] for f in q], mat)
        if smooth: modify(ob, 'SMOOTH', factor=.5, iterations=smooth)
        if faces and len(ob.data.polygons) > faces: modify(ob, 'DECIMATE', ratio=faces / len(ob.data.polygons) / 2)
        for f in ob.data.polygons: f.use_smooth = True
        if paint: colour(ob, paint)
        uv_box(ob); return ob


def colour(ob, paint):
    a = ob.data.color_attributes['col'].data
    for v, c in zip(ob.data.vertices, a): c.color = (*paint(v.co, v.normal), 1)


def uv_box(ob):
    """Size-true coordinates from the side each face looks to."""
    me = ob.data; u = me.uv_layers.get('uv') or me.uv_layers.new(name='uv')
    for p in me.polygons:
        k = max(range(3), key=lambda i: abs(p.normal[i])); a, b = ((1, 2), (0, 2), (0, 1))[k]
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; u.data[l].uv = (c[a], c[b])


def curve(rows, sub):
    """Smooth line through rows of numbers."""
    P = [np.asarray(r, float) for r in rows]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for q in range(sub): t = q / sub; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def grid(name, g, mat, closed=False, thick=0., cols=None, sub=0, flip=False, off=1., uv=None):
    """Cloth or plate over a grid of points g[i][j]; closed joins the ends of every row. Coordinates follow the cloth, in metres."""
    g = np.array([[tuple(p) for p in r] for r in g], float); I, J = g.shape[:2]
    if closed: g = np.concatenate([g, g[:, :1]], 1); J += 1
    du = np.linalg.norm(np.diff(g, axis=1), axis=2).mean(0); dv = np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1); us, vs = np.r_[0, np.cumsum(du)], np.r_[0, np.cumsum(dv)]
    uvs = [(us[j], vs[i]) for i in range(I) for j in range(J)] if uv is None else [uv(i / (I - 1), j / (J - 1)) for i in range(I) for j in range(J)]
    F = [(i * J + j, i * J + j + 1, (i + 1) * J + j + 1, (i + 1) * J + j) for i in range(I - 1) for j in range(J - 1)]
    if flip: F = [f[::-1] for f in F]
    c = None if cols is None else [cols(i / (I - 1), j / (J - 1)) for i in range(I) for j in range(J)]
    ob = mesh(name, g.reshape(-1, 3), F, mat, uvs, c)
    if closed: modify(ob, 'WELD', merge_threshold=1e-5)
    if thick: modify(ob, 'SOLIDIFY', thickness=thick, offset=off, use_even_offset=False)
    if sub: modify(ob, 'SUBSURF', levels=sub, render_levels=sub)
    for f in ob.data.polygons: f.use_smooth = True
    return ob


def tube(name, rows, mat, n=48, sub=6, fold=None, thick=0., a0=0., a1=360., x=(1, 0, 0), cap=False, cols=None, off=1., pw=2.):
    """Cloth around a line. rows: (point, rx, ry); fold(angle, along) moves it out, in metres; angle 0 is the front, 90 their left."""
    D = curve([[*p, rx, ry] for p, rx, ry in rows], sub); P = [V(d[:3]) for d in D]; closed = abs(a1 - a0) >= 360; g = []; last = None
    for i, d in enumerate(D):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); X = V(x); X = (X - t * X.dot(t)).normalized(); Y = X.cross(t); Y = -Y if (Y.dot(last) < 0 if last else Y.y > 1e-3) else Y; last = Y; r = []
        for j in range(n if closed else n + 1):
            a = rad(a0 + (a1 - a0) * j / n); s, c = sin(a), cos(a); s2, c2 = (s, c) if pw == 2 else (math.copysign(abs(s) ** (2 / pw), s), math.copysign(abs(c) ** (2 / pw), c)); q = X * s2 * d[3] + Y * c2 * d[4]
            r.append(P[i] + q + q.normalized() * (fold(math.degrees(a), i / (len(D) - 1)) if fold else 0))
        g.append(r)
    if cap: g = [[P[0]] * len(g[0])] + g + [[P[-1]] * len(g[0])]
    up = (P[-1] - P[0]).z > 0 or abs((P[-1] - P[0]).z) < 1e-6
    ob = grid(name, g, mat, closed, thick, cols, off=off, flip=not up); return ob


def cord(name, pts, r, mat, closed=False, n=10, sub=4, flat=1., up=None):
    """A round or flat cord through points; r may be a list."""
    rr = r if hasattr(r, '__len__') else [r] * len(pts); D = [[*p, q] for p, q in zip(pts, rr)]; D = curve(D + [D[0]] if closed else D, sub); D = D[:-1] if closed else D
    P = [V(d[:3]) for d in D]; L = len(P); g = []; ref = None
    for i, p in enumerate(P):
        t = (P[(i + 1) % L] - P[i - 1] if closed else P[min(i + 1, L - 1)] - P[max(i - 1, 0)]).normalized(); ref = V(up) if up else ref or t.orthogonal(); o = (ref - t * ref.dot(t)).normalized(); ref = o; s = t.cross(o)
        g.append([p + (o * cos(a) * flat + s * sin(a)) * D[i][3] for a in (j * tau / n for j in range(n))])
    if closed: g.append(g[0])
    else: g = [[P[0]] * n] + g + [[P[-1]] * n]
    ob = grid(name, g, mat, True)
    if closed: modify(ob, 'WELD', merge_threshold=1e-5)
    ob.data.update(); bpy.context.view_layer.objects.active = ob; fix(ob); return ob


def fix(ob):
    import bmesh
    b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(ob.data); b.free()


def strap(name, pts, nor, w, thick, mat, sub=6, closed=False, edge=.0015):
    """A flat band along points lying on a surface with normals; slightly rounded over its width."""
    D = curve([[*p, *n] for p, n in zip(pts, nor)] + ([[*pts[0], *nor[0]]] if closed else []), sub); P = [V(d[:3]) for d in D]; L = len(P); g = []
    for i in range(L):
        t = (P[(i + 1) % (L - 1)] - P[(i - 1) % (L - 1)] if closed else P[min(i + 1, L - 1)] - P[max(i - 1, 0)]).normalized(); n = V(D[i][3:6]); n = (n - t * n.dot(t)).normalized(); s = t.cross(n); w2 = (w if not callable(w) else w(i / (L - 1))) / 2
        prof = [(-1, -.2), (-1, .72), (-.93, 1), (-.8, .92), (0, 1.04), (.8, .92), (.93, 1), (1, .72), (1, -.2)]; g.append([P[i] + s * w2 * a + n * thick * b for a, b in prof])
    ob = grid(name, g, mat); fix(ob)
    c = sum((v.co for v in ob.data.vertices), V()) / len(ob.data.vertices); return ob


def lock(name, pts, mat, C, n=9, sub=6, tint=1., seed=0):
    """A tapering lock of hair. pts: (x, y, z, width, thickness); its flat side faces C."""
    D = curve(pts, sub); P = [V(d[:3]) for d in D]; L = len(D); g = []; c = []; rng = np.random.default_rng(seed); ridge = rng.uniform(-.07, .07, 2 * n)
    for i, d in enumerate(D):
        t = (P[min(i + 1, L - 1)] - P[max(i - 1, 0)]).normalized(); o = P[i] - V(C); o = (o - t * o.dot(t)).normalized(); s = t.cross(o); a, b = max(d[3], .0004), max(d[4], .0004); r = []
        for j in range(2 * n): q = j * tau / (2 * n); x, y = cos(q), sin(q); r.append(P[i] + s * a * x + o * b * (y if y > 0 else y * .5) * (1 + (ridge[j] if y > .1 else 0)))
        g.append(r)
    u0 = rng.uniform(0, 9)
    ob = grid(name, g, mat, True, cols=lambda v, u: np.ones(3) * tint * ramp(v, (0, .72), (.35, 1), (1, 1.08)), uv=lambda v, u: (u0 + u * .5, u0 * 3 + v * .25)); fix(ob); return ob


# --- bones ---------------------------------------------------------------------------------------------
def skeleton(name, bones):
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in bones.items():
        b = arm.edit_bones.new(n); b.head, b.tail = h, t
        if p: b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); ob.hide_render = True; return ob


def bind(ob, rig, names, power=5):
    """Ties a part to the bones named, each vertex to those nearest."""
    B = [rig.data.bones[n] for n in names]; co = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); W = []
    for b in B: a, u = np.array(b.head_local), np.array(b.tail_local - b.head_local); t = np.clip(((co - a) @ u) / u.dot(u), 0, 1); W.append(1 / (np.linalg.norm(co - a - t[:, None] * u, axis=1) + .012) ** power)
    W = np.array(W); W /= W.sum(0)
    for b, w in zip(B, W):
        g = ob.vertex_groups.new(name=b.name)
        for i in np.nonzero(w > .015)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    ob.parent = rig; m = ob.modifiers.new('rig', 'ARMATURE'); m.object = rig; return ob


def pose(rig, turns):
    """Turns in degrees about the world's axes, bones named without a side go to both, mirrored."""
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    for n, a in turns.items():
        q = Euler([rad(x) for x in a]).to_matrix(); r = rig.data.bones[n].matrix_local.to_3x3(); rig.pose.bones[n].rotation_quaternion = (r.inverted() @ q @ r).to_quaternion()
    bpy.context.view_layer.update()


# --- what things are made of ---------------------------------------------------------------------------
class Nodes:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.p = s.t.nodes['Principled BSDF']; s.uv = s.new('ShaderNodeUVMap', uv_map='uv').outputs[0]; s.col = s.new('ShaderNodeVertexColor', layer_name='col').outputs[0]
    def new(s, kind, inputs=None, **k):
        n = s.t.nodes.new(kind)
        for a, v in k.items(): setattr(n, a, v)
        for a, v in (inputs or {}).items(): s.put(n.inputs[a], v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, str): sock.default_value = (*lin(v), 1)
        elif sock.type == 'RGBA' and not isinstance(v, (int, float)): sock.default_value = (*v[:3], 1)
        else: sock.default_value = v
    def set(s, **k):
        for a, v in k.items(): s.put(s.p.inputs[a.replace('_', ' ')], v)
    def math(s, op, a, b=0., c=0.): return s.new('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def scale(s, v, k): return s.new('ShaderNodeMapping', {'Vector': v, 'Scale': k}).outputs[0]
    def noise(s, v, k, detail=3., rough=.55): return s.new('ShaderNodeTexNoise', {'Vector': v, 'Scale': k, 'Detail': detail, 'Roughness': rough}).outputs[0]
    def map(s, v, a, b, lo=0., hi=1.): return s.new('ShaderNodeMapRange', {0: v, 1: a, 2: b, 3: lo, 4: hi}).outputs[0]
    def mix(s, t, a, b, mode='MIX'):
        n = s.new('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.put(n.inputs[0], t); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def bump(s, h, k, d=.001, n=None):
        b = s.new('ShaderNodeBump', {'Height': h, 'Strength': k, 'Distance': d})
        if n: s.put(b.inputs['Normal'], n)
        return b.outputs[0]
    def pos(s): return s.new('ShaderNodeTexCoord').outputs['Object']
    def ao(s, d=.03): return s.new('ShaderNodeAmbientOcclusion', {'Distance': d}, samples=8).outputs['AO']
    def edge(s, r=.003):
        """1 where the surface bends sharply."""
        n = s.new('ShaderNodeBevel', {'Radius': r}, samples=6).outputs[0]; g = s.new('ShaderNodeNewGeometry').outputs['Normal']; d = s.new('ShaderNodeVectorMath', {0: n, 1: g}, operation='DOT_PRODUCT').outputs['Value']; return s.map(d, 1., .86)


def cloth(name, c, dark=.45, thread=900., rough=.88, weave=.35, sheen=.35, worn=.0):
    m = Nodes(name); a = m.new('ShaderNodeSeparateXYZ', {0: m.uv}); w1 = m.math('SINE', m.math('MULTIPLY', a.outputs[0], thread * 2)); w2 = m.math('SINE', m.math('MULTIPLY', a.outputs[1], thread * 2)); w = m.math('MULTIPLY', w1, w2)
    big = m.noise(m.pos(), 9., 4.); fine = m.noise(m.pos(), 90., 3.); base = m.mix(m.map(big, .3, .72), mix(c, '#000000', .09), mix(c, '#ffffff', .035)); base = m.mix(m.map(m.ao(.035), .1, .95), mix(c, '#000000', dark), base); base = m.mix(1., base, m.col, 'MULTIPLY')
    if worn: base = m.mix(m.math('MULTIPLY', m.edge(.006), worn), base, mix(c, '#ffffff', .4))
    m.set(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Normal=m.bump(w, weave, .0006, m.bump(fine, .25, .002))); return m.mat


def leather(name, c, rough=.55, grain=.5, worn=.55):
    m = Nodes(name); p = m.pos(); v = m.new('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': 420.}, feature='DISTANCE_TO_EDGE').outputs[0]; big = m.noise(p, 14., 5.); mid = m.noise(p, 70., 4.)
    base = m.mix(m.map(big, .3, .7), mix(c, '#000000', .35), mix(c, '#ffffff', .05)); base = m.mix(m.map(m.ao(.03), .1, .95), mix(c, '#000000', .7), base); base = m.mix(m.math('MULTIPLY', m.math('MULTIPLY', m.edge(.004), worn), m.map(mid, .35, .6)), base, mix(c, '#e8c9a0', .5)); base = m.mix(1., base, m.col, 'MULTIPLY')
    m.set(Base_Color=base, Roughness=m.map(mid, .3, .7, rough - .1, rough + .16), Normal=m.bump(m.map(v, 0., .12), grain, .0006, m.bump(mid, .3, .002))); return m.mat


def metal(name, c, rough=.3, dirt='#2a2420', scratch=.25):
    m = Nodes(name); p = m.pos(); n1 = m.noise(p, 24., 6.); n2 = m.noise(m.scale(p, (400, 60, 60)), 1., 3.); n3 = m.noise(p, 34., 2.)
    base = m.mix(m.map(n1, .3, .75), mix(c, '#000000', .16), c); base = m.mix(m.map(m.ao(.02), .15, .9), dirt, base); base = m.mix(m.math('MULTIPLY', m.edge(.003), .6), base, mix(c, '#ffffff', .5))
    m.set(Base_Color=base, Metallic=1., Roughness=m.map(n1, .25, .75, rough - .08, rough + .16), Normal=m.bump(n2, scratch * .3, .0005, m.bump(n3, .12, .003))); return m.mat


def skin(name='skin'):
    m = Nodes(name); p = m.pos(); pore = m.noise(p, 700., 2.); m.set(Base_Color=m.col, Roughness=m.map(m.noise(p, 40.), .3, .7, .42, .55), Subsurface_Weight=.22, Subsurface_Radius=(.9, .32, .18), Subsurface_Scale=.012, Specular_IOR_Level=.42, Normal=m.bump(pore, .06, .0008)); return m.mat


def hair(name, lo, mid, hi):
    m = Nodes(name); s = m.noise(m.scale(m.uv, (70, 2.2, 1)), 1., 4., .6); f = m.noise(m.scale(m.uv, (260, 3, 1)), 1., 2.); base = m.mix(m.map(s, .32, .52), lo, mid); base = m.mix(m.map(s, .52, .74), base, hi); base = m.mix(m.map(m.ao(.04), .05, .8), mix(lo, '#000000', .55), base); base = m.mix(1., base, m.col, 'MULTIPLY')
    m.set(Base_Color=base, Roughness=.46, Specular_IOR_Level=.45, Coat_Weight=.08, Coat_Roughness=.35, Normal=m.bump(m.math('ADD', s, m.math('MULTIPLY', f, .3)), .28, .003)); return m.mat


def plain(name, rough=.5, coat=0., metallic=0., emit=0., **k):
    m = Nodes(name); m.set(Base_Color=m.col, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.02, Metallic=metallic, **k)
    if emit: m.set(Emission_Color=m.col, Emission_Strength=emit)
    return m.mat


# --- pictures ------------------------------------------------------------------------------------------
def studio(w, h, samples=64, back='#cfc9e8'):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; r.resolution_x, r.resolution_y = w, h; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .1
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.78, .82, .9, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .4
    def area(loc, at, size, e, c):
        l = bpy.data.lights.new('l', 'AREA'); l.energy, l.color, l.size = e, c, size; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (V(at) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    area((-2.2, -2.8, 3.1), (0, 0, .8), 1.8, 105, (1, .93, .84)); area((2.8, -2., 1.6), (0, 0, .7), 2.4, 38, (.78, .88, 1)); area((1.7, 2.6, 2.6), (0, 0, .9), 1.2, 80, (1, .95, .88)); area((-2.2, 2.2, 1.8), (0, 0, 1.), 1., 60, (.72, .85, 1))
    g = [[(x * 14, y, z) for x in (-1, 1)] for y, z in ((-9, 0), (3, 0), (5, .3), (6.6, 1.4), (7.4, 3.4), (7.6, 9))]; m = Nodes('floor'); m.set(Base_Color=back, Roughness=.9); grid('floor', curve([np.ravel(r) for r in g], 6).reshape(-1, 2, 3), m.mat, flip=True)
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); sc.collection.objects.link(o); sc.camera = o; return o


def shoot(cam, path, target, dist, yaw=0, pitch=4, lens=75, turn=None):
    """turn is what gets turned instead of the camera, so that the light stays."""
    if turn: turn.rotation_euler = (0, 0, -rad(yaw)); target = Euler((0, 0, -rad(yaw))).to_matrix() @ V(target); yaw = 0
    t = V(target); y, p = rad(yaw), rad(pitch); cam.data.lens = lens; cam.location = t + V((sin(y) * cos(p), -cos(y) * cos(p), sin(p))) * dist; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
