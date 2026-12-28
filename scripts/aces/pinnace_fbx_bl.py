"""blender -b --python fbx_to_glb.py -- FBX TEXTURES_DIR OUT.glb

The motor pinnace's FBX has no textures linked, and its four maps come loose beside it: base colour, metallic, roughness and an
OpenGL normal map. This builds the one material of the hull the way a glTF exporter reads it, with the roughness and the metallic
in the G and B of one image, and writes a glb for scripts/aces/vehicle_glb.py. The glass pane, a quad, is left out.
"""
import sys
import bpy
import numpy as np

fbx, tex, out = sys.argv[sys.argv.index('--') + 1:][:3]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)

for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name == 'Glass':
        bpy.data.objects.remove(o, do_unlink=True)

hull = [o for o in bpy.data.objects if o.type == 'MESH']
assert len(hull) == 1, [o.name for o in hull]
hull = hull[0]
bpy.context.view_layer.objects.active = hull
hull.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def load(name, colour=True):
    im = bpy.data.images.load('%s/%s' % (tex, name))
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return im


base = load('Pinnace_Base_color.tga')
normal = load('Pinnace_Normal_OpenGL.tga', False)
rough = load('Pinnace_Roughness.tga', False)
metal = load('Pinnace_Metallic.tga', False)
w, h = rough.size
assert tuple(metal.size) == (w, h)
r = np.array(rough.pixels[:]).reshape(h, w, 4)[..., 0]
m = np.array(metal.pixels[:]).reshape(h, w, 4)[..., 0]
packed = np.ones((h, w, 4), np.float32)
packed[..., 0] = 1.0
packed[..., 1] = r
packed[..., 2] = m
mr = bpy.data.images.new('Pinnace_RoughMetal', w, h, alpha=False)
mr.colorspace_settings.name = 'Non-Color'
mr.pixels = packed.ravel().tolist()
mr.pack()

mat = bpy.data.materials['Pinnace']
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out_node = nt.nodes.new('ShaderNodeOutputMaterial')
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
nt.links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

t_base = nt.nodes.new('ShaderNodeTexImage')
t_base.image = base
nt.links.new(t_base.outputs['Color'], bsdf.inputs['Base Color'])

t_n = nt.nodes.new('ShaderNodeTexImage')
t_n.image = normal
nm = nt.nodes.new('ShaderNodeNormalMap')
nt.links.new(t_n.outputs['Color'], nm.inputs['Color'])
nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])

t_mr = nt.nodes.new('ShaderNodeTexImage')
t_mr.image = mr
sep = nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(t_mr.outputs['Color'], sep.inputs['Color'])
nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO',
                          use_selection=False)
print('PINNACE', len(hull.data.polygons), 'polygons', tuple(round(x, 3) for x in hull.dimensions))
