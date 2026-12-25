"""What people hold, drink and pick up, for the Unity version. blender -b -P gear.py  makes gear.fbx and gear2.fbx (what
the other nine towns have of their own), each thing upright at the origin; ingame.py asks for tools() to put the same weapons into the hero's hand."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from made import *
STUFF = {'metal': ('#dfe8f2', '#f0b43c', '#c4ccd8', '#a9bace', '#9fb0c4', '#f0f5fa', '#ffffff', '#ffc531', '#e29a1e', '#ffe07a', '#2f7fd6', '#9ff0ff'), 'wood': ('#7b4a2b', '#96602f', '#a86a30', '#c08a52', '#dba86c', '#b8742c', '#8a5230', '#a4683e', '#b07a45', '#d29a5e'), 'leather': ('#5a3420',),
         'cloth': ('#c8202e', '#3c6e2c', '#2c4aa8', '#6f2c90', '#e2641c', '#2e2450', '#f4ead8'), 'glass': ('#d81f34', '#ff7d7d', '#2456d8', '#7db6ff', '#e0a11c', '#fff0a0', '#d9ecf5', '#eef8fc', '#a02be0', '#ff9bf0', '#6a1fb0', '#c052ff', '#46d8ff', '#1b2733', '#34495c')}
MORE = {'metal': ('#c8b27a', '#e8eef6', '#f3b93f', '#c8d0e8', '#f0f4ff', '#ffd45c', '#4a2a34', '#5a6a7a', '#f2c53d', '#ffe98a', '#e2a83c', '#b87a1c', '#a8623a', '#7a4326', '#54407a', '#8a6ad2'), 'wood': ('#6b4a2e', '#ff8ab4', '#ffb0d0', '#ffd45c', '#e8c08a', '#6b3a1e', '#a8683a', '#3a2012', '#d8945c', '#6b4a1c', '#b87a1c'), 'hide': ('#4fb866', '#f2d24a', '#fff0d0', '#fff6e4', '#fff0f6'),
        'cloth': ('#c2483a', '#ee7a34', '#ffa95c', '#ffd89a', '#ffc94a', '#f0dcb0', '#f8ecc8', '#4f66b8'), 'stone': ('#8f9478',), 'glass': ('#7fe0c0', '#8fd0ff', '#b898ff', '#ff9a3c', '#7dffa8', '#c8143c', '#ff6a80', '#ffc8d0', '#ffe0e6', '#4aa8e8', '#9adcff', '#d8f4ff', '#a0ff7a', '#2fa8b0', '#bfe0ff', '#f0fcff')}
def models(more=False):
    src = os.path.join(ROOT, 'tools', 'blender', 'gear2.py' if more else 'gear.py'); code = open(src).read().split("built = {n:" if more else "m = new('chest')")[0]; argv = sys.argv; sys.argv = ['gear']; space = {'__name__': 'gear', '__file__': src}
    f, kit.reset = kit.reset, lambda *a, **k: None; exec(compile(code, src, 'exec'), space); kit.reset = f; sys.argv = argv; kit.Model.facet = 0; out = space['objs']
    names = [(CLASS[k], np.array(kit.rgb(c))) for t in ((MORE, STUFF) if more else (STUFF,)) for k, cs in t.items() for c in cs]
    for m in out.values():
        for v in m.bm.verts:   # the nearest colour in the table says what it is made of
            c = np.array(v[m.col][:3]); d = [(np.abs(c - q).sum(), k) for k, q in names]; k = min(d)[1]; v[m.made] = (k + 1, v[m.made][1], 0)
    return {n: m for n, m in out.items()}
if __name__ == '__main__':
    for file, more in (('gear', False), ('gear2', True)):
        kit.reset(); obs = [build(m, sharp=40, reach=.12, deep=.5, floor=False, jitter=0) for m in models(more).values()]
        print(' '.join(f'{o.name}:{tris(o)}' for o in obs)); fbx(file, obs)
