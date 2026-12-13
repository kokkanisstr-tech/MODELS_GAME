import bpy
import bmesh
import math
import os
from mathutils import Vector

# ==============================================================================
# Process Hunyuan3D-2 Sculpted Characters -> UE5 Game-Ready Assets
#   - Imports high-detail Hunyuan3D .glb sculpts
#   - Normalizes scale (Hero = 1.82m, Darkkhan = 2.08m), feet at Z = 0, facing -Y
#   - Decimates to ~50k tris (game-ready for UE5 & fast Git sync)
#   - Applies rich multi-zone PBR + Ambient Occlusion shaders
#   - Adds UE5-compatible humanoid armature
#   - Exports .fbx, .glb, .blend, and renders side-by-side studio preview
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
HERO_RAW = os.path.join(REPO_ROOT, "characters", "raw", "hero_hunyuan_raw.glb")
BOSS_RAW = os.path.join(REPO_ROOT, "characters", "raw", "darkkhan_hunyuan_raw.glb")
HERO_BLEND = os.path.join(REPO_ROOT, "characters", "steppe_hero.blend")
BOSS_BLEND = os.path.join(REPO_ROOT, "characters", "darkkhan_boss.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "characters_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_and_normalize_glb(filepath, mesh_name, target_height, target_faces=48000, rotate_z_deg=0.0, trim_ground_disc=False):
    before_objs = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    new_objs = [o for o in bpy.context.scene.objects if o not in before_objs]
    meshes = [o for o in new_objs if o.type == 'MESH']
    if not meshes:
        raise RuntimeError(f"No meshes imported from {filepath}")

    # Clear parents while keeping world transforms, then join ONLY newly imported meshes
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if len(meshes) > 1:
        bpy.ops.object.join()

    obj = bpy.context.active_object
    obj.name = mesh_name

    # Delete leftover empties from this import
    for o in new_objs:
        if o != obj and o.type == 'EMPTY' and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    # Apply transforms first
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Optional Z rotation to face -Y
    if abs(rotate_z_deg) > 1e-3:
        obj.rotation_euler = (0.0, 0.0, math.radians(rotate_z_deg))
        bpy.ops.object.transform_apply(rotation=True)

    # Compute world bounding box
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x for v in bbox]
    ys = [v.y for v in bbox]
    zs = [v.z for v in bbox]
    min_z, max_z = min(zs), max(zs)
    cur_h = max_z - min_z
    if cur_h < 1e-4:
        raise RuntimeError(f"Degenerate mesh height for {mesh_name}")

    # Center X/Y and put feet at Z = 0
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    obj.location = Vector((-cx, -cy, -min_z))
    bpy.ops.object.transform_apply(location=True)

    # Scale uniformly to exact target_height
    s = target_height / cur_h
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)

    # Optionally trim flat ground slab artifact under Darkkhan's boots
    if trim_ground_disc:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_del = [v for v in bm.verts if v.co.z < 0.055 and (v.co.x ** 2 + v.co.y ** 2) > (0.38 ** 2)]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context='VERTS')
            bm.to_mesh(obj.data)
            obj.data.update()
        bm.free()

    # Decimate smoothly to UE5 game-ready polygon budget
    cur_faces = len(obj.data.polygons)
    if cur_faces > target_faces:
        ratio = max(0.05, min(1.0, target_faces / float(cur_faces)))
        dec = obj.modifiers.new("DecimateUE5", 'DECIMATE')
        dec.ratio = ratio
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="DecimateUE5")

    # Smooth shading
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.update()
    print(f"Normalized {mesh_name}: {cur_faces} -> {len(obj.data.polygons)} faces, height={target_height}m")
    return obj


def make_hero_pbr_material():
    """Height-aware dark steppe leather/fur/skin PBR shader with AO cavity darkening."""
    mat = bpy.data.materials.new("M_SteppeHero_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.68

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Normalize Z (0..1.82 -> 0..1)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = 0.0
    map_z.inputs["From Max"].default_value = 1.82
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    # Color palette by height: boots -> trousers -> leather chapan -> wolf fur -> face/hair
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.05
    elems[0].color = (0.042, 0.032, 0.025, 1.0)  # Dark boots
    elems[1].position = 0.92
    elems[1].color = (0.040, 0.035, 0.032, 1.0)  # Dark hair top

    e_pants = elems.new(0.28)
    e_pants.color = (0.070, 0.052, 0.038, 1.0)   # Worn brown leather trousers
    e_chapan = elems.new(0.54)
    e_chapan.color = (0.085, 0.072, 0.058, 1.0)  # Weathered olive-brown chapan
    e_fur = elems.new(0.75)
    e_fur.color = (0.055, 0.048, 0.042, 1.0)     # Dark grey-brown wolf fur mantle
    e_face = elems.new(0.85)
    e_face.color = (0.36, 0.22, 0.15, 1.0)       # Warm skin tone around face/neck

    nt.links.new(map_z.outputs["Result"], ramp.inputs["Fac"])

    # Ambient Occlusion cavity darkening so every sculpted fold & fur lock pops!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.18
    nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])

    # Fine grain leather/cloth bump
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 85.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_boss_pbr_material():
    """Dark forged lamellar armor + antique gold edge highlights + silver mask shader."""
    mat = bpy.data.materials.new("M_DarkkhanBoss_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Normalize Z (0..2.08 -> 0..1)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = 0.0
    map_z.inputs["From Max"].default_value = 2.08
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    # Height color ramp: dark armored greaves -> obsidian-gold lamellar -> dark fur -> silver steel mask -> dark plume
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.05
    elems[0].color = (0.055, 0.058, 0.065, 1.0)  # Dark iron boots
    elems[1].position = 0.96
    elems[1].color = (0.045, 0.025, 0.025, 1.0)  # Dark horsehair plume

    e_armor = elems.new(0.45)
    e_armor.color = (0.085, 0.075, 0.058, 1.0)   # Bronze-tinted dark lamellar iron
    e_fur = elems.new(0.72)
    e_fur.color = (0.040, 0.040, 0.045, 1.0)     # Dark wolf fur mantle
    e_mask = elems.new(0.84)
    e_mask.color = (0.34, 0.36, 0.40, 1.0)       # Forged silver steel face-mask & helm

    nt.links.new(map_z.outputs["Result"], ramp.inputs["Fac"])

    # Geometry Pointiness -> antique gold highlights on raised armor edges & engravings!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pt_ramp.color_ramp.elements[0].position = 0.515
    pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.565
    pt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

    mix_gold = nt.nodes.new("ShaderNodeMix")
    mix_gold.data_type = 'RGBA'
    mix_gold.inputs["B"].default_value = (0.58, 0.42, 0.14, 1.0)  # Antique gold trim
    nt.links.new(pt_ramp.outputs["Color"], mix_gold.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_gold.inputs["A"])

    # AO cavity darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.22
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.78
    nt.links.new(mix_gold.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])

    bsdf.inputs["Metallic"].default_value = 0.72
    bsdf.inputs["Roughness"].default_value = 0.36

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 70.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_ue5_rig(name, height):
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head) * height
        b.tail = Vector(tail) * height
        if parent:
            b.parent = parent
        return b

    root = add_bone("root", (0, 0, 0), (0, 0, 0.14))
    pelvis = add_bone("pelvis", (0, 0, 0.52), (0, 0, 0.58), root)
    spine1 = add_bone("spine_01", (0, 0, 0.58), (0, 0, 0.67), pelvis)
    spine2 = add_bone("spine_02", (0, 0, 0.67), (0, 0, 0.77), spine1)
    neck = add_bone("neck_01", (0, 0, 0.78), (0, 0, 0.84), spine2)
    add_bone("head", (0, 0, 0.84), (0, 0, 0.99), neck)

    for side, sgn in [("l", 1.0), ("r", -1.0)]:
        clav = add_bone(f"clavicle_{side}", (0.02 * sgn, 0, 0.76), (0.11 * sgn, 0, 0.76), spine2)
        uarm = add_bone(f"upperarm_{side}", (0.12 * sgn, 0, 0.76), (0.24 * sgn, 0, 0.63), clav)
        larm = add_bone(f"lowerarm_{side}", (0.24 * sgn, 0, 0.63), (0.35 * sgn, 0, 0.51), uarm)
        add_bone(f"hand_{side}", (0.35 * sgn, 0, 0.51), (0.40 * sgn, 0, 0.46), larm)

        thigh = add_bone(f"thigh_{side}", (0.065 * sgn, 0, 0.52), (0.075 * sgn, 0, 0.28), pelvis)
        calf = add_bone(f"calf_{side}", (0.075 * sgn, 0, 0.28), (0.08 * sgn, 0, 0.05), thigh)
        add_bone(f"foot_{side}", (0.08 * sgn, 0, 0.05), (0.08 * sgn, -0.10, 0.02), calf)

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def export_character(mesh_obj, rig_obj, stem):
    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    rig_obj.select_set(True)
    bpy.context.view_layer.objects.active = rig_obj

    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{stem}.fbx"),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        add_leaf_bones=False,
        path_mode='COPY',
        embed_textures=True,
    )
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(EXPORT_DIR, f"{stem}.glb"),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )


def render_both(hero_obj, boss_obj):
    hero_obj.location.x = -0.78
    boss_obj.location.x = 0.78

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100

    world = bpy.data.worlds.new("SculptWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.018, 0.020, 0.026, 1.0)
        bg.inputs["Strength"].default_value = 0.8

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.45

    def add_light(name, loc, rot_deg, energy, color, size=2.4):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("Key", (2.2, -3.4, 2.5), (56, 0, 34), 750.0, (1.0, 0.92, 0.82), 2.5)
    add_light("Rim", (-2.2, 2.8, 2.4), (62, 0, -142), 620.0, (0.50, 0.78, 1.0), 2.5)
    add_light("Fill", (-2.4, -2.6, 1.2), (82, 0, -40), 260.0, (0.85, 0.90, 1.0), 2.8)

    cam_d = bpy.data.cameras.new("CharCam")
    cam_d.lens = 48.0
    cam_o = bpy.data.objects.new("CharCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = (0.0, -4.35, 1.15)
    cam_o.rotation_euler = (Vector((0.0, 0.0, 1.02)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def main():
    # 1. Process & Export Hero
    clear_scene()
    hero = import_and_normalize_glb(HERO_RAW, "SteppeHero_Mesh", target_height=1.82, target_faces=45000, rotate_z_deg=0.0)
    hero.data.materials.clear()
    hero.data.materials.append(make_hero_pbr_material())
    hero_rig = create_ue5_rig("Hero", 1.82)
    hero.parent = hero_rig
    export_character(hero, hero_rig, "SK_SteppeHero")
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    # 2. Process & Export Darkkhan Boss
    clear_scene()
    boss = import_and_normalize_glb(BOSS_RAW, "DarkkhanBoss_Mesh", target_height=2.08, target_faces=50000, rotate_z_deg=0.0, trim_ground_disc=True)
    boss.data.materials.clear()
    boss.data.materials.append(make_boss_pbr_material())
    boss_rig = create_ue5_rig("Darkkhan", 2.08)
    boss.parent = boss_rig
    export_character(boss, boss_rig, "SK_DarkkhanBoss")
    bpy.ops.wm.save_as_mainfile(filepath=BOSS_BLEND)

    # 3. Render both side-by-side
    clear_scene()
    h2 = import_and_normalize_glb(HERO_RAW, "SteppeHero_Preview", target_height=1.82, target_faces=45000, rotate_z_deg=0.0)
    h2.data.materials.clear()
    h2.data.materials.append(make_hero_pbr_material())
    b2 = import_and_normalize_glb(BOSS_RAW, "DarkkhanBoss_Preview", target_height=2.08, target_faces=50000, rotate_z_deg=0.0, trim_ground_disc=True)
    b2.data.materials.clear()
    b2.data.materials.append(make_boss_pbr_material())
    render_both(h2, b2)
    print("SUCCESS: Processed Hunyuan3D sculpts ->", HERO_BLEND, BOSS_BLEND, RENDER_OUT)


if __name__ == "__main__":
    main()
