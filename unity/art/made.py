"""What modelled things are made of, for the Unity version. Runs the kit of the web version with rounder edges and more
detail, and keeps for every corner which material it belongs to and whether it glows."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'blender')]
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import kit
CLASS = dict(plain=0, skin=1, cloth=2, leather=3, metal=4, hair=5, plaster=6, stone=7, wood=8, roof=9, leaf=10, hide=11, glass=12, eye=13, jelly=14, bark=15, grass=16, soil=17, sand=18, paving=19)
KIND = {}   # colour -> material; colours mixed from it keep its material
key = lambda c: tuple(round(float(x), 5) for x in kit.rgb(c))
def is_(c, kind): KIND[key(c)] = kind; return c
def kind(c, or_='plain'): return KIND.get(key(c), or_)
def follow(f):
    """Shades of a colour are made of the same stuff."""
    def g(c, *a): r = f(c, *a); KIND.setdefault(key(r), kind(c)); return r
    return g

M = kit.Model; M.facet = 0; init, finish, clay = M.__init__, M._finish, M.clay
def _init(s, *a): init(s, *a); s.made = s.bm.verts.layers.float_vector.new('made'); s.detail = 1.
M.__init__ = _init
def stamp(m, vs, color, or_='plain'):
    k = CLASS[kind(color, or_)]; g = 1. if isinstance(color, str) and kit.SHINE.get(color) == 1. else 0.
    for v in vs:
        if v.is_valid: v[m.made] = (k + 1, g, 0)
def _finish(s, vs, loc, rot, scale, color, bone, smooth, top): vs = finish(s, vs, loc, rot, scale, color, bone, smooth, top); stamp(s, vs, color); return vs
M._finish = _finish
def box(s, loc, size, color, rot=(0, 0, 0), bevel=.03, bone=None, top=None, taper=1.):
    vs = bmesh.ops.create_cube(s.bm, size=1)['verts']
    for v in vs:
        if v.co.z > 0: v.co.x *= taper; v.co.y *= taper
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    b = min(bevel or min(.012, min(size) * .2), min(size) * .45)
    r = bmesh.ops.bevel(s.bm, geom=list({e for v in vs for e in v.link_edges}), offset=b, segments=2 if bevel >= .03 else 1, affect='EDGES', profile=.5); vs = list({v for f in r['faces'] for v in f.verts} | {v for v in vs if v.is_valid})
    return s._finish(vs, loc, rot, (1, 1, 1), color, bone, True, top)
M.box = box
cone, ball = M.cone, M.ball
M.cone = lambda s, loc, r1, r2, h, color, rot=(0, 0, 0), n=10, bone=None, top=None, smooth=True, scale=(1, 1, 1): cone(s, loc, r1, r2, h, color, rot, n if not smooth or n < 5 else min(48, max(12, n * 2)), bone, top, smooth, scale)
M.ball = lambda s, loc, r, color, scale=(1, 1, 1), rot=(0, 0, 0), bone=None, top=None, n=12: ball(s, loc, r, color, scale, rot, bone, top, min(32, max(10, int(n * 1.7))))
def _clay(s, blobs, h=.04, k=.08, paint=None, spread=.05, stuff=None):
    n = len(s.bm.verts); clay(s, blobs, h * s.fine, k, paint, spread); s.bm.verts.ensure_lookup_table(); c = CLASS[stuff or s.stuff]
    for v in list(s.bm.verts)[n:]: v[s.made] = (c + 1, 0, 0)
    return s
M.clay = _clay; M.fine = .7; M.stuff = 'plain'

def ao(me, reach, deep, rays=24, floor=True):
    """Shade for each corner, from how much stands around it."""
    t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons]); r = np.random.default_rng(1).normal(size=(rays, 3)); r /= np.linalg.norm(r, axis=1)[:, None]; R = [Vector(d) for d in r]; out = []
    for v in me.vertices:
        n = v.normal; q = v.co + n * .012; hit = tot = 0.
        for d in R:
            c = d.dot(n)
            if c < 0: d, c = -d, -c
            tot += c; h = t.ray_cast(q, d, reach)
            if h[0]: hit += c * (1 - h[3] / reach)
            elif floor and d.z < 0 and q.z / -d.z < reach: hit += c * (1 - max(0, q.z) / -d.z / reach) * .6
        out.append(1 - deep * hit / (tot or 1))
    return out

def build(m, sharp=38, deep=.55, reach=.9, rig=None, keep=1., floor=True, detail=None, jitter=.03, weighted=True):
    """The finished object: colours with shade, material numbers in the second coordinates, crisp but rounded edges."""
    if keep < 1: m._thin(keep); m.made = m.bm.verts.layers.float_vector['made']
    bm = m.bm; bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if False else None
    for f in bm.faces: f.smooth = True
    if detail:   # long edges get corners in between, so that shade can fall on the middle of a wall
        for _ in range(3):
            es = [e for e in bm.edges if e.calc_length() > detail]
            if not es: break
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.normal_update()
    col = bm.verts.layers.float_color['Col']; made = m.made; cs = [tuple(v[col])[:3] for v in bm.verts]; ms = [tuple(v[made]) for v in bm.verts]
    seed = np.random.default_rng(3); part = {}
    for v in bm.verts:   # pieces differ a little from each other
        if v in part: continue
        k = 1 + seed.uniform(-jitter, jitter); todo = [v]; part[v] = k
        while todo:
            for e in todo.pop().link_edges:
                for w in e.verts:
                    if w not in part: part[w] = k; todo.append(w)
    ks = [part[v] for v in bm.verts]
    me = bpy.data.meshes.new(m.name); bm.to_mesh(me); bm.free()
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    me.attributes.remove(me.attributes['made']); sh = ao(me, reach, deep, floor=floor)
    c = np.ones((len(me.vertices), 4)); c[:, :3] = [[x * k * (s if g < .5 else 1) for x in q] for q, k, s, (_, g, _) in zip(cs, ks, sh, ms)]
    me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel()); me.color_attributes.active_color_name = 'col'
    idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); u = np.array([(max(0, a - 1) + .5, g) for a, g, _ in ms])[idx]; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[idx]
    flat = np.empty((len(me.loops), 2))   # from the side each face looks to, in metres
    for p in me.polygons: a = max(range(3), key=lambda i: abs(p.normal[i])); b = ((1, 2), (0, 2), (0, 1))[a]; flat[list(p.loop_indices)] = co[list(p.loop_indices)][:, b]
    me.uv_layers.new(name='uv').data.foreach_set('uv', flat.ravel()); me.uv_layers.new(name='made').data.foreach_set('uv', u.ravel())
    ob = bpy.data.objects.new(m.name, me); bpy.context.scene.collection.objects.link(ob); me.set_sharp_from_angle(angle=math.radians(sharp))
    for n in m.bones: ob.vertex_groups.new(name=n)
    if weighted: w = ob.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='w')
    me.materials.append(bpy.data.materials.get('surface') or bpy.data.materials.new('surface'))
    if rig: ob.parent = rig; a = ob.modifiers.new('rig', 'ARMATURE'); a.object = rig
    return ob

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def fbx(name, obs, anim=False):
    out = os.path.join(HERE, '..', 'game', 'Assets', 'Models'); os.makedirs(out, exist_ok=True); path = os.path.join(out, name + '.fbx'); bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'}, colors_type='SRGB', add_leaf_bones=False, bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=True, bake_anim_simplify_factor=.2, mesh_smooth_type='OFF', axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS')
    print('SAVED', name, os.path.getsize(path) // 1024, 'kB', sum(tris(o) for o in obs if o.type == 'MESH'), 'triangles')
