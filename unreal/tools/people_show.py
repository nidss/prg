# Pictures of people.py's work: every person from the front and the side, and every movement of the first as a strip.
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'AgX'; sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .95, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.4; sun.rotation_euler = (.9, .1, -.5); sc.collection.objects.link(sun); g = bpy.data.meshes.new('g'); g.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new('g', g))
import re
for m in bpy.data.materials:
    if not m.name.startswith('kit_'): continue
    pic, _, dye = m.name[4:].partition('__'); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{RAW}/kit/{pic}.png', check_existing=True); out = i.outputs[0]; root = re.sub('_BaseColor.*', '', pic)
    if len(dye) == 6: x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(out, x.inputs[6]); x.inputs[7].default_value = (*((int(dye[k:k + 2], 16) / 255) ** 2.2 * 2.2 for k in (0, 2, 4)), 1); out = x.outputs[2]
    t.links.new(out, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .7
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
for r in rigs: r.rotation_mode = 'XYZ'
def shot(name, wide, size, eye, at): cam.data.ortho_scale = wide; cam.location = eye; cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = os.path.join(SHOW, name); bpy.ops.render.render(write_still=True)
def pose(r, clip, part):
    for t in r.animation_data.nla_tracks:
        t.mute = t.name != clip
        if not t.mute: s = t.strips[0]; return s.frame_start + part * (s.frame_end - s.frame_start)
for i, r in enumerate(rigs): r.location = (i * 1.15, 0, 0); f = pose(r, 'guard' if r.name == 'hero' else 'idle', .3)
sc.frame_set(10); n = len(rigs); mid = (n - 1) * 1.15 / 2; shot('people-front.png', 1.15 * n + .4, (1600, int(1600 * 2.2 / (1.15 * n + .4))), (mid, -20, 1.0), (mid, 0, .95))
for r in rigs: r.rotation_euler.z = 2.5
shot('people-back.png', 1.15 * n + .4, (1600, int(1600 * 2.2 / (1.15 * n + .4))), (mid, -20, 1.0), (mid, 0, .95))
for r in rigs: r.rotation_euler.z = .5; r.location.x = 100
for r in rigs:
    r.location.x = 0; shot(f'head-{r.name}.png', .62, (420, 420), (0, -10, 1.72), (0, 0, 1.62)); r.location.x = 100
r = next((r for r in rigs if r.name == 'hero'), rigs[0]); r.location.x = 0; r.rotation_euler.z = 0
for clip in r['moves'].split():
    for k in range(8):   # eight moments, seen from its right
        sc.frame_set(int(pose(r, clip, k / 8 if clip in ('walk', 'run', 'idle', 'guard') else k / 7.01))); shot(f'strip/{clip}-{k}.png', 2.7, (240, 270), (-9, -5, 1.1), (0, 0, .95))
