"""A small picture of every town for the travel map, rendered from its own models."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

OUTDIR = sys.argv[sys.argv.index('--') + 1]
GROUND = dict(golang='#86b85a', css='#c8f0d0', perl='#ecd098', php='#7f9a6a', java='#8a6a4a', swift='#d8c070', kotlin='#8f9ac0', python='#5f9a4a', ruby='#c08068', vb='#eef6fc')
P = [('hall', 0, 0, 0), ('house_a', -9.5, -3.5, 22), ('house_b', 9.5, -2.5, -22), ('fountain', 0, -9.5, 0), ('tree_a', -14, 1, 0), ('tree_b', 14.5, 2.5, 0), ('tree_c', -6.5, -9, 0), ('tree_a', 6.8, -9.5, 40), ('pine', -11, 6, 0), ('pine', 10.5, 7, 0), ('cliff', -20, 13, 0), ('cliff', 19, 14, 60), ('bush', 4, -5.5, 0), ('bush', -4, -5.5, 0)]
for town, g in GROUND.items():
    reset()
    for f in (['town', 'nature'] if town == 'golang' else ['town-' + town]): bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, f + '.glb'))
    src = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    for o in src.values(): o.hide_render = True
    for n, x, y, r in P:
        if n not in src: continue
        o = src[n].copy(); o.hide_render = False; o.rotation_mode = 'XYZ'; o.location = (x, y, 0); o.rotation_euler = (o.rotation_euler.x, o.rotation_euler.y, math.radians(r)); bpy.context.scene.collection.objects.link(o)
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        b = m.node_tree.nodes.get('Principled BSDF')
        if b and not b.inputs['Base Color'].is_linked and m.name != 'g': a = m.node_tree.nodes.new('ShaderNodeVertexColor'); m.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
    studio(360, 220, (0, 0, 3.4), 44, yaw=-12, pitch=13, lens=62, ground=g)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (*rgb(dict(java='#f0b890', ruby='#f4b8a0', kotlin='#d0c0f4', vb='#d4e8f8', perl='#a8dcec').get(town, '#a8dcf0')), 1)
    bpy.context.scene.render.image_settings.file_format = 'WEBP'; bpy.context.scene.render.image_settings.quality = 84
    shot(f'{OUTDIR}/town-{town}.webp')
