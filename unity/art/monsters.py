"""The monsters for the Unity version: the web version's bodies, finely sculpted, in hide, jelly and steel.
blender -b -P monsters.py -- slime"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from made import *
which = sys.argv[sys.argv.index('--') + 1]; src = os.path.join(ROOT, 'tools', 'blender', 'monsters.py')
kit.export = kit.save_blend = lambda *a, **k: None; kit.Model.fine = .5; kit.Model.stuff = dict(slime='jelly', wisp='jelly', shroom='leather', mammoth='cloth', bug='plain', chat='plain', popup='plain', drone='metal', bot='metal').get(which, 'hide'); made_ = []
for c in ('#fff7e0', '#ffcf33', '#1d1016', '#10302c', '#ffffff', '#48d8f0'): is_(c, 'eye')
for c in ('#9aa8bc', '#a9b3bf'): is_(c, 'metal')
is_('#1b2336', 'glass'); is_('#ffd75a', 'metal')
DIGITAL, BEASTS = ('glitch', 'bug', 'chat', 'popup', 'virus', 'bot', 'server'), ('crab', 'wisp', 'shroom', 'serpent', 'drone', 'mammoth', 'dragon')
for w, k, cs in (('*', 'eye', '#2f2a4a #172042 #3ce0ff #c8fbff #12304a #2c1a2a #fffdf2 #173050'), ('mammoth', 'cloth', '#d2563f #ff8a5c'), ('mammoth', 'hair', '#4f5a84'), ('drone', 'metal', '#c4cede #eef2f6 #4a5470 #ffb93c #ffe08a'), ('dragon', 'glass', '#9fdcf4 #8ad0f0 #e4f6ff #e8f6ff'),
                 ('glitch', 'metal', '#7a86c8 #525c9c #a0aae0'), ('popup', 'plain', '#c3cede #dbe4f0'), ('popup', 'metal', '#5a68b0 #7c8ad0 #eef3f8'), ('virus', 'hide', '#8a5cb4 #b88ae0 #3c2c5c'), ('serpent', 'metal', '#f2d24a'), ('bot', 'metal', '#d0ac7c #b08a5c')):
    if w in ('*', which): [is_(c, k) for c in cs.split()]
def build_(m, ao=.5, ao_len=.8, rig=None, floor=True, jitter=0., seed=0, keep=1.): o = build(m, sharp=44, deep=ao * 1.1, reach=ao_len, rig=rig, floor=floor, jitter=.01, weighted=which in DIGITAL or which == 'drone', keep=.75 if which in ('raptor', 'tyrant', 'dragon', 'mammoth', 'serpent') else 1); made_.append(o); return o
kit.Model.build = build_; sys.argv = ['x', '--', which]; kit.reset()
if which in DIGITAL:
    for c in ('#68788e', '#333e54', '#4c5a74'): is_(c, 'metal')
    src = src.replace('monsters.py', 'digital.py'); space = {'__name__': 'digital', '__file__': src}; exec(compile(open(src).read().rsplit('\nrun(', 1)[0], src, 'exec'), space); rig, *_ = space[which]()
elif which in BEASTS:
    src = src.replace('monsters.py', 'beasts.py'); space = {'__name__': 'beasts', '__file__': src}; exec(compile(open(src).read(), src, 'exec'), space); rig, *_ = space[which]()
else:
    code = open(src).read().split('\nModel.facet = ')[0]; space = {'__name__': 'monsters', '__file__': src}; exec(compile(code, src, 'exec'), space); rig, *_ = space[which]()
def ride(o):
    """Eyes and coins move with the jelly they sit in, so nothing floats off when it is squashed."""
    import bmesh
    from mathutils.kdtree import KDTree
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); seen, parts = set(), []
    for v in b.verts:
        if v.index in seen: continue
        stack, part = [v], []; seen.add(v.index)
        while stack:
            x = stack.pop(); part.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); stack.append(y)
        parts.append(part)
    b.free(); parts.sort(key=len); jelly = parts.pop(); vs = o.data.vertices; tree = KDTree(len(jelly))
    for i in jelly: tree.insert(vs[i].co, i)
    tree.balance()
    for part in parts:
        mid = sum((vs[i].co for i in part), vs[part[0]].co * 0) / len(part); w = {}
        for _, i, _ in tree.find_n(mid, 12):
            for g in vs[i].groups: w[g.group] = w.get(g.group, 0) + g.weight / 12
        for g in o.vertex_groups: g.remove(part)
        for g, k in w.items(): o.vertex_groups[g].add(part, k, 'REPLACE')
    print('ride', len(parts), 'parts on', len(jelly))
if which == 'slime':
    for o in made_: ride(o)
for t in rig.animation_data.nla_tracks: t.mute = False
print(' '.join(f'{o.name}:{tris(o)}' for o in made_)); fbx(which, [rig, *made_], True)
