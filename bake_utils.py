import bpy
import os
import argparse
import sys

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

TMP_DIR = "/data/luontv/3dSceneGen/Hunyuan3D-2.1/tmp_normal"

def import_model(filepath, need_uv=False):
    """Imports a model and returns the primary imported object."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    # Get object names before importing
    objects_before = set(bpy.context.scene.objects)
    
    # Use the correct importer based on file extension
    file_ext = os.path.splitext(filepath)[1].lower()
    if file_ext in ['.glb', '.gltf']:
        bpy.ops.import_scene.gltf(filepath=filepath)
    elif file_ext == '.obj':
        bpy.ops.import_scene.obj(filepath=filepath)
    elif file_ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=filepath)
    else:
        raise TypeError(f"Unsupported file type: {file_ext}")

    # Find the newly added objects
    new_objects = set(bpy.context.scene.objects) - objects_before

    # Find the actual MESH object
    for obj in new_objects:
        if obj.type == 'MESH':
            print(f"Found MESH object '{obj.name}' in {os.path.basename(filepath)}")
            return obj

    raise Exception(f"No objects were imported from {filepath}")

def bake_normal(low_obj, high_obj, low_obj_with_mat=None, save_dir=TMP_DIR):
    # Create UV map if not exist
    if not low_obj.data.uv_layers:
        print("No UV map found on low-poly. Generating with Smart UV Project...")
        raise NotImplementedError("UV generation is not implemented in this demo. Please ensure the low-poly mesh has a UV map before baking.")
    else:
        print(f"UV map already exists for {low_obj.name}")

    # Ensure Cycles render engine
    bpy.context.scene.render.engine = 'CYCLES'

    # Create image
    image = bpy.data.images.new("BakedNormal", width=2048, height=2048)
    image.filepath_raw = save_dir + "/normal_map.png"
    image.file_format = 'PNG'   

    # Setup material
    if not low_obj.data.materials:
        mat = bpy.data.materials.new(name="BakeMat")
        low_obj.data.materials.append(mat)
    else:
        mat = low_obj.data.materials[0]

    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    for n in nodes:
        if n.type == 'TEX_IMAGE':
            nodes.remove(n)

    tex_node = nodes.new('ShaderNodeTexImage')
    tex_node.image = image
    tex_node.select = True
    nodes.active = tex_node

    # Bake setup
    print(bpy.app.version)

    bake_settings = bpy.context.scene.render.bake
    # bake_settings.target = 'IMAGE_TEXTURES'
    bake_settings.margin = 16
    bake_settings.cage_extrusion = 0.1
    bake_settings.use_selected_to_active = True
    bake_settings.use_cage = False
    bake_settings.normal_space = 'TANGENT'
    # bake_settings.pass_filter = {'NORMAL'}
    bake_settings.use_pass_direct = False
    bake_settings.use_pass_indirect = False
    bake_settings.use_pass_color = True

    bpy.ops.object.select_all(action='DESELECT')
    high_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj
    # Double-check it's a MESH
    assert low_obj.type == 'MESH', "Low-poly object must be a mesh"
    # Must have a material with a selected image texture node
    mat = low_obj.active_material
    if not mat:
        raise RuntimeError("Low-poly object must have a material")

    img_nodes = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    if not img_nodes:
        raise RuntimeError("Material must have an Image Texture node")

    # Set bake target (only 1 should be selected)
    for n in img_nodes:
        n.select = False
    img_nodes[0].select = True
    mat.node_tree.nodes.active = img_nodes[0]
    # Bake!
    print("Starting baking...")
    bpy.ops.object.bake('INVOKE_DEFAULT', type='NORMAL')
    print("Baking complete!")

    image.save()
    print(f"Baked normal map saved to: {image.filepath_raw}")

    if low_obj_with_mat is None:
        print("No low_obj_with_mat provided, using low_obj without material for normal assignment.")
        low_obj_with_mat = low_obj

    print("Add normal map to the material")

    # === Get the object and material ===
    mat = low_obj_with_mat.active_material

    if mat is None:
        raise Exception(f"Object {low_obj_with_mat.name} has no material.")

    # === Enable nodes if needed ===
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # === Load the normal map image ===
    # normal_img = bpy.data.images.load(image.filepath_raw)

    # === Create texture image node ===
    tex_node = nodes.new(type='ShaderNodeTexImage')
    tex_node.image = image
    tex_node.label = "NormalMap"
    tex_node.image.colorspace_settings.name = 'Non-Color'  # Important for normals

    # === Create normal map node ===
    normal_node = nodes.new(type='ShaderNodeNormalMap')
    normal_node.label = "NormalMapConverter"

    # === Link texture → normal → material ===
    links.new(tex_node.outputs['Color'], normal_node.inputs['Color'])

    # Find Principled BSDF node
    bsdf = None
    for node in nodes:
        if node.type == 'BSDF_PRINCIPLED':
            bsdf = node
            break

    if bsdf is None:
        raise Exception("Principled BSDF node not found in material.")

    links.new(normal_node.outputs['Normal'], bsdf.inputs['Normal'])

    print("✅ Normal map added to material.")

    # === Select the object to export ===
    bpy.ops.object.select_all(action='DESELECT')
    low_obj_with_mat.select_set(True)
    bpy.context.view_layer.objects.active = low_obj_with_mat

    # === Export to GLB ===
    output_glb_path = os.path.join(save_dir, "textured_mesh.glb")
    bpy.ops.export_scene.gltf(
        filepath=output_glb_path,
        export_format='GLB',
        use_selection=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_texcoords=True,
        export_normals=True,
        export_draco_mesh_compression_enable=False,
    )

    print(f"✅ Exported to {output_glb_path}")

    return output_glb_path

parser = argparse.ArgumentParser(description="Bake normal map from high-poly to low-poly mesh using Blender's Python API.")
parser.add_argument('--low', required=True, help='Path to low-poly model file')
parser.add_argument('--high', required=True, help='Path to high-poly model file')
parser.add_argument('--save_dir', default=TMP_DIR, help='Output directory path')
parser.add_argument('--export_mat', action='store_true', help='Export low-poly model with material')
args = parser.parse_args(args=sys.argv[sys.argv.index("--") + 1:])

low = import_model(args.low, need_uv=False)
high = import_model(args.high, need_uv=False)
low_with_mat = None
if args.export_mat:
    low_with_mat = import_model(args.low, need_uv=False)
bake_normal(low, high, low_obj_with_mat=low_with_mat, save_dir=args.save_dir)

# blender -b --python bake_utils.py -- \
# --low tmp_normal/head_low_tex.glb \
# --high tmp_normal/head_white_high.glb \
# --export_mat