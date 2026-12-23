"""Inventory pictures of the outfits, taken from the clothes people wear. Usage: icons.py -- <folder>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outfits import *

to = sys.argv[sys.argv.index('--') + 1]
def paintwork(c='#ffffff'):
    mt = bpy.data.materials.new('icon'); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes['Principled BSDF']; v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Col'; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1; x.inputs[7].default_value = (*rgb(c), 1)
    nt.links.new(v.outputs[0], x.inputs[6]); nt.links.new(x.outputs[2], b.inputs['Base Color'])
    for i, name in enumerate(('Roughness', 'Metallic')):
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .1; r.inputs[2].default_value = .5; r.inputs[3].default_value = (.3, .6)[i]; r.inputs[4].default_value = (.8, 0)[i]; nt.links.new(v.outputs['Alpha'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs[name])
    return mt
plain, pink, blue = paintwork(), paintwork('#e79ab4'), paintwork('#4f6fa8')
SETS = {'cloth': ('top', 'legs', 'boots'), 'knight': ('knight',), 'brawler': ('brawler',), 'mage': ('mage', 'mage_hat'), 'shadow': ('shadow', 'shadow_hat'), 'ranger': ('ranger',)}
for k, parts in SETS.items():
    for n, o in built.items(): o.hide_render = n not in parts; o.data.materials[0] = pink if n == 'top' else blue if n == 'legs' else plain
    for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT')]: bpy.data.objects.remove(o)
    built['mage_hat'].location.z = -.42; rig.location = (0, 0, 0)
    tall = len(parts) == 2; studio(160, 160, (0, 0, (.8 if k == 'mage' else 1.0) if tall else .46), 5, yaw=-22, pitch=8, clear=True, ortho=(1.66 if k == 'mage' else 2.1) if tall else 1.08)
    shot(f'{to}/icon_suit_{k}.png')
