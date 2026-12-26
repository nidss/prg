"""Brings Raw into the project: models, patterns, materials and an empty level. Run by tools/import.sh inside the editor."""
import glob, os, re, shutil, unreal

PROJECT, TOWN = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())), 'golang'
RAW = '/tmp/prior-squad-raw'   # pictures remember where they came from: this way it is not somebody's home folder
if os.path.islink(RAW): os.remove(RAW)
os.symlink(os.path.join(PROJECT, 'Raw'), RAW)
tools, lib, mat = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def bring(files, folder, pipe=None):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = f, folder, True, True, True
        if pipe:
            o = unreal.InterchangePipelineStackOverride(); o.add_pipeline(pipe); t.options = o
        tasks.append(t)
    tools.import_asset_tasks(tasks); return [p for t in tasks for p in t.imported_object_paths]


def pipeline():
    p = unreal.InterchangeGenericAssetsPipeline(); p.use_source_name_for_asset = False
    c = p.common_meshes_properties; c.recompute_normals, c.recompute_tangents = False, True
    c.vertex_color_import_option = unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE; c.use_full_precision_u_vs = False
    m = p.mesh_pipeline; m.combine_static_meshes_behavior = unreal.InterchangeCombineStaticMeshesBehavior.DO_NOT_COMBINE; m.combine_skeletal_meshes_behavior = unreal.InterchangeCombineSkeletalMeshesBehavior.DO_NOT_COMBINE
    m.collision = False; m.build_nanite = True; m.create_physics_asset = False; m.generate_lightmap_u_vs = False
    p.material_pipeline.import_materials = False; p.material_pipeline.texture_pipeline.import_textures = False
    return p


def node(m, kind, x=-600, y=0, **settings):
    e = mat.create_material_expression(m, getattr(unreal, 'MaterialExpression' + kind), x, y)
    for k, v in settings.items(): e.set_editor_property(k, v)
    return e


def custom(m, code, inputs, outputs, first=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    """A node of our own code; outputs besides the first are out parameters."""
    e = node(m, 'Custom', -300, 0, include_file_paths=['/Project/Surface.ush'], code=code, output_type=first)
    ins = []
    for n in inputs: i = unreal.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    outs = []
    for n, t in outputs: o = unreal.CustomOutput(); o.set_editor_property('output_name', n); o.set_editor_property('output_type', t); outs.append(o)
    e.set_editor_property('inputs', ins); e.set_editor_property('additional_outputs', outs)
    for n, src in inputs.items():
        src, out = src if isinstance(src, tuple) else (src, '')
        if not mat.connect_material_expressions(src, out, e, n): unreal.log_error(f'IMPORT no link {n}')
    return e


def material(name):
    path = '/Game/Materials/' + name
    if lib.does_asset_exist(path):   # emptied and not deleted, or the models would lose it
        m = unreal.load_asset(path); mat.delete_all_material_expressions(m); return m
    return tools.create_asset(name, '/Game/Materials', unreal.Material, unreal.MaterialFactoryNew())


def link(e, out, prop):
    if not mat.connect_material_property(e, out, getattr(unreal.MaterialProperty, 'MP_' + prop)): unreal.log_error(f'IMPORT no link to {prop}')


F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3

# With ONLY=materials in the environment the models and pictures stay as they are; people,town,nature,slime bring those models too.
ONLY = os.environ.get('ONLY')
CUT = ('Leaves', 'Flowers', 'Bark_NormalTree')   # pictures with holes
DYES = dict(green='#5a7540', deep='#48663c', pine='#3b5e46', pink='#a87a84', autumn='#99683a', grass='#5c7638')


def pictures():
    # patterns and maps
    sheets = []
    for p in bring(sorted(glob.glob(RAW + '/surface_*.png')), '/Game/Patterns'):
        t = unreal.load_asset(p); t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP); t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP); sheets.append(t)
    sheets.sort(key=lambda t: t.get_name())
    arr = unreal.load_asset('/Game/Patterns/Surfaces') if lib.does_asset_exist('/Game/Patterns/Surfaces') else tools.create_asset('Surfaces', '/Game/Patterns', unreal.Texture2DArray, unreal.Texture2DArrayFactory())
    for k, v in dict(source_textures=sheets, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP, address_x=unreal.TextureAddress.TA_WRAP, address_y=unreal.TextureAddress.TA_WRAP, filter=unreal.TextureFilter.TF_TRILINEAR).items(): arr.set_editor_property(k, v)
    bring([RAW + '/soil.png', RAW + '/mask.png'], '/Game/Land')
    soil, mask = unreal.load_asset('/Game/Land/soil'), unreal.load_asset('/Game/Land/mask')
    for t in (soil, mask):
        for k in ('address_x', 'address_y'): t.set_editor_property(k, unreal.TextureAddress.TA_CLAMP)
    kit = [q for q in bring(sorted(glob.glob(RAW + '/kit/*.png')), '/Game/Kit')]
    for q in kit:
        t = unreal.load_asset(q); n = t.get_name()
        if n.endswith('_N'): t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('flip_green_channel', n.startswith('Bark'))
        elif n.endswith('_ORM'): t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
        elif n.startswith(CUT): t.set_editor_property('do_scale_mips_for_alpha_coverage', True); t.set_editor_property('alpha_coverage_thresholds', unreal.Vector4(0, 0, 0, .4))
        lib.save_loaded_asset(t)
    mask.set_editor_property('srgb', False); mask.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)


if not ONLY: pictures()
arr, soil, mask = (unreal.load_asset(p) for p in ('/Game/Patterns/Surfaces', '/Game/Land/soil', '/Game/Land/mask'))

# materials of things and people
for name, living, leaves, glows in (('Thing', 0, 0, 1.7), ("Plant", 0, 1, 1.7), ("Being", 1, 0, 1.7)):
    m = material(name); m.set_editor_property('tangent_space_normal', False)
    if not living: m.set_editor_property('two_sided', True)
    if leaves: m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    e = custom(m, 'return Surface(T, TSampler, WS, VN, TN, BN, Col, UV, Made, %d, %d, Glows, Normal, Rough, Metal, AO, Glow, Through);' % (living, leaves), {
        'T': node(m, 'TextureObject', -900, 0, texture=arr, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), 'WS': node(m, 'WorldPosition', -900, 100), 'VN': node(m, 'VertexNormalWS', -900, 200),
        'TN': node(m, 'VertexTangentWS', -900, 300), 'BN': node(m, 'Transform', -900, 400, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD), 'Col': node(m, 'VertexColor', -900, 500),
        'UV': node(m, 'TextureCoordinate', -900, 600, coordinate_index=0), 'Made': node(m, 'TextureCoordinate', -900, 700, coordinate_index=1), 'Glows': node(m, 'ScalarParameter', -900, 800, parameter_name='Glows', default_value=glows)},
        [('Normal', F3), ('Rough', F1), ('Metal', F1), ('AO', F1), ('Glow', F3), ('Through', F3)])
    for x in mat.get_material_expressions(m):
        if isinstance(x, unreal.MaterialExpressionTransform): mat.connect_material_expressions(node(m, 'Constant3Vector', -1100, 400, constant=unreal.LinearColor(0, 1, 0)), '', x, '')
    link(e, 'return', 'BASE_COLOR'); link(e, 'Normal', 'NORMAL'); link(e, 'Rough', 'ROUGHNESS'); link(e, 'Metal', 'METALLIC'); link(e, 'AO', 'AMBIENT_OCCLUSION')
    if living:   # a hit makes the whole body flash
        add = node(m, 'Add', -100, 300); mat.connect_material_expressions(e, 'Glow', add, 'A'); mat.connect_material_expressions(node(m, 'VectorParameter', -300, 400, parameter_name='Flash', default_value=unreal.LinearColor(0, 0, 0, 0)), '', add, 'B'); link(add, '', 'EMISSIVE_COLOR')
        mat.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    else:
        link(e, 'Glow', 'EMISSIVE_COLOR')
        for u in ('INSTANCED_STATIC_MESHES', 'NANITE'): mat.set_base_material_usage(m, getattr(unreal.MaterialUsage, 'MATUSAGE_' + u), True)
    if leaves:
        link(e, 'Through', 'SUBSURFACE_COLOR')
        sway = custom(m, 'float t = View.GameTime, k = floor(Made.x); if (k != 10 && k != 16) return 0; float3 p = At(WS) / 100; float2 d = float2(sin(t * 1.3 + p.x * .35 + p.z * .2) + .4 * sin(t * 3.1 + p.x * 1.3), cos(t * 1.1 + p.z * .4) + .4 * sin(t * 2.7 + p.z * 1.1)); return float3(d.x, -d.y, 0) * 5 * saturate(Up / 400);', {
            'WS': node(m, 'WorldPosition', -900, 1000), 'Made': node(m, 'TextureCoordinate', -900, 1100, coordinate_index=1), 'Up': (node(m, 'LocalPosition', -900, 1200), 'Z')}, [])
        link(sway, '', 'WORLD_POSITION_OFFSET')
    print('IMPORT material', name, mat.recompile_material(m)); lib.save_loaded_asset(m)

# what comes from the kits carries its own pictures: a material each for what has holes, for bark and stone, and for people
def picture(m, name, y, kind='COLOR'): return node(m, 'TextureSampleParameter2D', -900, y, parameter_name=name, texture=unreal.load_asset({'COLOR': '/Game/Kit/Rocks', 'NORMAL': '/Game/Kit/Bark_NormalTree_N', 'MASKS': '/Game/Kit/T_Ranger_ORM'}[kind]), sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + kind))
for name in ('KitLeaf', 'KitSolid', 'KitPerson'):
    m = material(name); person, leaf = name == 'KitPerson', name == 'KitLeaf'; m.set_editor_property('two_sided', not person); base = picture(m, 'Base', 0)
    if leaf: m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', .4); m.set_editor_property('tangent_space_normal', False)
    dye = node(m, 'VectorParameter', -900, 300, parameter_name='Dye', default_value=unreal.LinearColor(1, 1, 1, 0))
    if person:
        e = custom(m, 'float l = dot(Pic, float3(.3, .59, .11)), green = saturate((Pic.g - max(Pic.r, Pic.b) * 1.08) / max(Pic.g, .001) * 4); float3 c = lerp(Pic, l * Lin(Dye.rgb) * 2.4, Dye.a); c = lerp(c, (l * 3.4 + .05) * Lin(Cloth.rgb), green * Cloth.a); return saturate(lerp(dot(c, .333), c, .92));', {'Pic': (base, 'RGB'), 'Dye': (dye, 'RGBA'), 'Cloth': (node(m, 'VectorParameter', -900, 400, parameter_name='Cloth', default_value=unreal.LinearColor(1, 1, 1, 0)), 'RGBA')}, []); link(e, '', 'BASE_COLOR')
        orm = picture(m, 'ORM', 500, 'MASKS'); link(orm, 'R', 'AMBIENT_OCCLUSION'); link(orm, 'G', 'ROUGHNESS'); link(orm, 'B', 'METALLIC')
        link(node(m, 'VectorParameter', -300, 400, parameter_name='Flash', default_value=unreal.LinearColor(0, 0, 0, 0)), '', 'EMISSIVE_COLOR'); mat.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    else:
        e = custom(m, 'return Kit(Pic, Shade.rgb, Dye, WS, Centre, Through);', {'Pic': (base, 'RGBA'), 'Shade': node(m, 'VertexColor', -900, 400), 'Dye': (dye, 'RGBA'), 'WS': node(m, 'WorldPosition', -900, 500), 'Centre': node(m, 'ObjectPositionWS', -900, 600)}, [('Through', F3)]); link(e, 'return', 'BASE_COLOR')
        link(node(m, 'Constant', -300, 500, r=.85 if leaf else .88), '', 'ROUGHNESS'); link(node(m, 'Constant', -300, 560, r=.08 if leaf else .4), '', 'SPECULAR')
        for u in ('INSTANCED_STATIC_MESHES', 'NANITE'): mat.set_base_material_usage(m, getattr(unreal.MaterialUsage, 'MATUSAGE_' + u), True)
    if leaf:
        link(base, 'A', 'OPACITY_MASK'); link(e, 'Through', 'SUBSURFACE_COLOR'); link(node(m, 'VertexNormalWS', -300, 600), '', 'NORMAL')
        sway = custom(m, 'float t = View.GameTime; float3 p = At(WS) / 100; float2 d = float2(sin(t * 1.3 + p.x * .35 + p.z * .2) + .4 * sin(t * 3.1 + p.x * 1.3), cos(t * 1.1 + p.z * .4) + .4 * sin(t * 2.7 + p.z * 1.1)); return float3(d.x, -d.y, 0) * 5 * saturate(Up / 400);', {'WS': node(m, 'WorldPosition', -900, 1000), 'Up': (node(m, 'LocalPosition', -900, 1200), 'Z')}, []); link(sway, '', 'WORLD_POSITION_OFFSET')
    else: link(picture(m, 'Bump', 700, 'NORMAL'), 'RGB', 'NORMAL')
    print('IMPORT material', name, mat.recompile_material(m)); lib.save_loaded_asset(m)
FLAT = '/Engine/EngineMaterials/FlatNormal'


def kit(slot):
    """The material for a slot kit_Picture or kit_Picture__dye. People's: their colour, then their normal and ORM."""
    path = '/Game/Kit/M_' + slot[4:]
    m = unreal.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_' + slot[4:], '/Game/Kit', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    pic, _, dye = slot[4:].partition('__'); person = pic.startswith('T_'); leaf = pic.startswith(('Leaves', 'Flowers', 'Grass'))
    mat.set_material_instance_parent(m, unreal.load_asset('/Game/Materials/' + ('KitPerson' if person else 'KitLeaf' if leaf else 'KitSolid')))
    root = re.sub('_BaseColor.*', '', pic); root = root if lib.does_asset_exist(f'/Game/Kit/{root}_N') else re.sub(r'_\d$', '', root)
    mat.set_material_instance_texture_parameter_value(m, 'Base', unreal.load_asset('/Game/Kit/' + pic))
    if not leaf: n = f'/Game/Kit/{root}_N'; mat.set_material_instance_texture_parameter_value(m, 'Bump', unreal.load_asset(n if lib.does_asset_exist(n) else FLAT))
    if person: mat.set_material_instance_texture_parameter_value(m, 'ORM', unreal.load_asset(f'/Game/Kit/{root}_ORM' if lib.does_asset_exist(f'/Game/Kit/{root}_ORM') else '/Game/Kit/T_Plain_ORM'))
    if dye: cloth = person and dye[0] == 'c' and len(dye) == 7; h = DYES.get(dye) or '#' + dye[cloth:]; mat.set_material_instance_vector_parameter_value(m, 'Cloth' if cloth else 'Dye', unreal.LinearColor(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)), 1. if dye in DYES or person else .85))
    mat.update_material_instance(m); lib.save_loaded_asset(m); return m


# the land
m = material('Ground'); m.set_editor_property('tangent_space_normal', False)
wp = node(m, 'WorldPosition', -1200, 0); uv = custom(m, 'return OnLand(float2(WS.x, -WS.y) / 100);', {'WS': wp}, [], unreal.CustomMaterialOutputType.CMOT_FLOAT2)
pic = node(m, 'TextureSample', -900, 300, texture=soil); mat.connect_material_expressions(uv, '', pic, 'UVs')
e = custom(m, 'return Ground(T, TSampler, Mask, MaskSampler, WS, VN, Soil, Glows, Normal, Rough, AO, Glow);', {
    'T': node(m, 'TextureObject', -900, 0, texture=arr, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), 'Mask': node(m, 'TextureObject', -900, 100, texture=mask, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
    'WS': wp, 'VN': node(m, 'VertexNormalWS', -900, 200), 'Soil': (pic, 'RGB'), 'Glows': node(m, 'ScalarParameter', -900, 800, parameter_name='Glows', default_value=1.7)}, [('Normal', F3), ('Rough', F1), ('AO', F1), ('Glow', F3)])
for out, prop in (('return', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS'), ('AO', 'AMBIENT_OCCLUSION'), ('Glow', 'EMISSIVE_COLOR')): link(e, out, prop)
mat.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE, True); print('IMPORT material Ground', mat.recompile_material(m)); lib.save_loaded_asset(m)

# water
m = material('Water'); m.set_editor_property('tangent_space_normal', False); m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
e = custom(m, 'return Water(Mask, MaskSampler, WS, View.GameTime, Normal, Rough);', {'Mask': node(m, 'TextureObject', -900, 100, texture=mask, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), 'WS': node(m, 'WorldPosition', -900, 0)}, [('Normal', F3), ('Rough', F1)])
for out, prop in (('return', 'BASE_COLOR'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS')): link(e, out, prop)
print('IMPORT material Water', mat.recompile_material(m)); lib.save_loaded_asset(m)

# the sky: the light of the air, with clouds painted over it
m = material('Sky'); m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('is_sky', True); m.set_editor_property('two_sided', True)
sun = node(m, 'SkyAtmosphereLightDirection', -900, 200)
e = custom(m, 'float3 v = -normalize(View3); float4 c = Clouds(v, Sun, View.GameTime); return lerp(Air * float3(1.5, 1.6, 1.8) + Disk, c.rgb * Lit * .5, c.a);', {'View3': node(m, 'CameraVectorWS', -900, 0), 'Sun': sun, 'Air': node(m, 'SkyAtmosphereViewLuminance', -900, 300), 'Disk': node(m, 'SkyAtmosphereLightDiskLuminance', -900, 400), 'Lit': node(m, 'SkyAtmosphereLightIlluminance', -900, 500)}, [])
link(e, '', 'EMISSIVE_COLOR'); print('IMPORT material Sky', mat.recompile_material(m)); lib.save_loaded_asset(m)

# models; everything gets one of the materials above
for old in ('/Game/Knight', '/Game/Look'):   # the small knight of the first trial
    if lib.does_directory_exist(old): lib.delete_directory(old)
for f, folder, name in (q for q in ((f'town-{TOWN}', 'Town', 'Thing'), (f'nature-{TOWN}', 'Nature', 'Plant'), (f'ground-{TOWN}', 'Land', 'Ground'), *((n, n.capitalize(), 'KitPerson') for n in ('hero', 'byte', 'sage', 'mira', 'repo', 'lin')), ('slime', 'Slime', 'Being')) if not ONLY or q[2] in [{'people': 'KitPerson', 'town': 'Thing', 'nature': 'Plant', 'slime': 'Being'}.get(k) for k in ONLY.split(',')]):
    new = {p.split('.')[0] for p in bring([f'{RAW}/{f}.fbx'], '/Game/' + folder, pipeline())}
    for p in lib.list_assets('/Game/' + folder):   # what the last version had and this one has not
        if new and folder != 'Land' and p.split('.')[0] not in new: lib.delete_asset(p)
    skin = unreal.load_asset('/Game/Materials/' + name)
    for path in lib.list_assets('/Game/' + folder):
        a = unreal.load_asset(path)
        if isinstance(a, unreal.StaticMesh):
            if folder == 'Town':   # without Nanite, in a browser, the small parts of a house must not be simplified away
                s = a.get_editor_property('nanite_settings'); s.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES); s.set_editor_property('fallback_percent_triangles', 1.0); unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(a, s, True)
            for i, q in enumerate(a.static_materials): s = str(q.material_slot_name); a.set_material(i, kit(re.sub(r'\.\d+$|_\d{3}$', '', s)) if s.startswith('kit_') else skin)
            b = a.get_bounds().box_extent; print('IMPORT', f, a.get_name(), [round(v * 2) for v in (b.x, b.y, b.z)], a.get_num_triangles(0))
        elif isinstance(a, unreal.SkeletalMesh):
            a.materials = [unreal.SkeletalMaterial(material_interface=kit(re.sub(r'\.\d+$|_\d{3}$', '', str(q.material_slot_name))) if str(q.material_slot_name).startswith('kit_') else skin, material_slot_name=q.material_slot_name) for q in a.materials]; lib.save_loaded_asset(a, only_if_is_dirty=False); b = a.get_bounds().box_extent; print('IMPORT', f, a.get_name(), 'skinned', [round(v * 2) for v in (b.x, b.y, b.z)], a.skeleton.get_name())
        elif isinstance(a, unreal.AnimSequence): print('IMPORT', f, a.get_name(), 'moves', round(a.get_play_length(), 2))
        else: print('IMPORT', f, a.get_name(), type(a).__name__)

data = os.path.join(PROJECT, 'Content/Data'); os.makedirs(data, exist_ok=True)
for n in ('.json', '-height.bytes', '-solid.bytes'): shutil.copy(f'{RAW}/{TOWN}{n}', data)
if not lib.does_asset_exist('/Game/Start'): unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level('/Game/Start')
lib.save_directory('/Game', only_if_is_dirty=True, recursive=True); os.remove(RAW); print('IMPORT done')
