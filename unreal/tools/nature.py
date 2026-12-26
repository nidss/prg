"""Trees, plants and stones for Goldport from the Stylized Nature MegaKit by Quaternius (CC0), and the cliffs, stumps and
crystals of the Unity version at the size of real people.

    Blender -b --factory-startup -P unreal/tools/nature.py

Writes unreal/PriorSquad/Raw/nature-golang.fbx and the pictures it needs to Raw/kit. The kit lies in KIT, by default ~/Desktop/prg.
A material's name says which picture it takes and, after two underscores, how it is dyed; tools/import.py reads both.
"""
import glob, os, subprocess
import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.abspath(os.path.join(HERE, '../PriorSquad/Raw')); W = 1.6
KIT = os.path.join(os.environ.get('KIT', os.path.expanduser('~/Desktop/prg')), 'Stylized Nature MegaKit[Standard]/glTF')
bpy.ops.wm.read_factory_settings(use_empty=True); out = []


def bring(name, file, size=1., dye=None):
    """A model of the kit under our own name; dye names the colour of its leaves."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{KIT}/{file}.gltf'); new = [o for o in bpy.data.objects if o not in before]; o = next(o for o in new if o.type == 'MESH')
    o.data.transform(Matrix.Scale(size, 4) @ o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for x in new:
        if x is not o: bpy.data.objects.remove(x)
    for i, m in enumerate(o.data.materials):
        base = m.name.split('.')[0]; full = f'{base}__{dye}' if dye and base.startswith(('Leaves_', 'Grass')) else base
        o.data.materials[i] = bpy.data.materials.get('kit_' + full) or bpy.data.materials.new('kit_' + full)
    if not o.data.color_attributes: o.data.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER').data.foreach_set('color', [1.] * 4 * len(o.data.loops))
    o.name = o.data.name = name; out.append(o)


for i in range(1, 6): bring(f'tree_a{i}', f'CommonTree_{i}', 1., 'green'); bring(f'tree_b{i}', f'CommonTree_{i}', 1.12, 'deep'); bring(f'pine{i}', f'Pine_{i}', 1.35, 'pine')
for i in range(1, 4): bring(f'tree_c{i}', f'TwistedTree_{i}', .56, 'pink'); bring(f'tree_d{i}', f'TwistedTree_{i + 2}', .62, 'autumn'); bring(f'tree_d{i + 3}', f'CommonTree_{i}', 1.05, 'autumn'); bring(f'rock{i}', f'Rock_Medium_{i}')
bring('bush', 'Bush_Common', 1., 'green'); bring('berry', 'Bush_Common_Flowers', 1., 'deep'); bring('fern', 'Fern_1', .8); bring('plant', 'Plant_1', .6); bring('clover1', 'Clover_1', .4); bring('clover2', 'Clover_2', .4)
bring('flower_a', 'Flower_3_Group', .3); bring('flower_b', 'Flower_4_Group', .28); bring('flower_c', 'Flower_3_Single', .3); bring('mushroom', 'Mushroom_Common', .7)
bring('grass', 'Grass_Common_Short', .36, 'grass'); bring('grass2', 'Grass_Wispy_Short', .5, 'grass'); bring('grass3', 'Grass_Common_Tall', .34, 'grass')
for i in range(1, 6): bring(f'pebble{i}', f'Pebble_Round_{i}')

before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '../../unity/game/Assets/Models/nature-golang.fbx'))
for o in [o for o in bpy.data.objects if o not in before]:
    if o.name not in ('cliff', 'stump', 'crystal'): bpy.data.objects.remove(o); continue
    k = 1. if o.name == 'stump' else W; o.data.transform(Matrix.Scale(k, 4) @ o.matrix_world); o.matrix_world = Matrix.Identity(4); out.append(o)
    for i in range(len(o.data.materials)): o.data.materials[i] = bpy.data.materials.get('pattern') or bpy.data.materials.new('pattern')

bpy.ops.object.select_all(action='DESELECT')
for o in out: o.select_set(True)
bpy.context.view_layer.objects.active = out[0]
bpy.ops.export_scene.fbx(filepath=RAW + '/nature-golang.fbx', use_selection=True, object_types={'MESH'}, colors_type='SRGB', bake_anim=False, mesh_smooth_type='OFF', axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS')
os.makedirs(RAW + '/kit', exist_ok=True)
for new, old, size in (('Leaves_NormalTree', 'Leaves_NormalTree_C', 512), ('Leaves_TwistedTree', 'Leaves_TwistedTree_C', 512), ('Leaves_Pine', 'Leaf_Pine_C', 512), ('Leaves', 'Leaves', 1024), ('Grass', 'Grass', 512), ('Flowers', 'Flowers', 1024), ('Mushrooms', 'Mushrooms', 512), ('PathRocks', 'PathRocks_Diffuse', 1024), ('Rocks', 'Rocks_Diffuse', 1024),
        ('Bark_NormalTree', 'Bark_NormalTree', 1024), ('Bark_NormalTree_N', 'Bark_NormalTree_Normal', 1024), ('Bark_TwistedTree', 'Bark_TwistedTree', 1024), ('Bark_TwistedTree_N', 'Bark_TwistedTree_Normal', 1024)):
    subprocess.run(['sips', '-Z', str(size), f'{KIT}/{old}.png', '--out', f'{RAW}/kit/{new}.png'], check=True, capture_output=True)
print('SAVED nature', ' '.join(f'{o.name}:{sum(len(p.vertices) - 2 for p in o.data.polygons)}' for o in out), os.path.getsize(RAW + '/nature-golang.fbx') // 1024, 'kB')
