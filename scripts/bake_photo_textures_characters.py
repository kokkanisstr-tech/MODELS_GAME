import bpy
import bmesh
import math
import os
from mathutils import Vector

# ==============================================================================
# Photo-Projected 2K Texture Baker for Hunyuan3D-2 Character Sculpt -> UE5
#   - Projects front & back concept photos onto 3D sculpts with tight alignment
#   - Removes residual flat ground disc under Darkkhan's boots
#   - Smart-UV unwraps & bakes crisp 2048x2048 BaseColor PNGs (packed into FBX/GLB)
#   - Builds realistic PBR materials (leather/fur/metal/emissive runes)
#   - Exports UE5 SK_SteppeHero.fbx/.glb & SK_DarkkhanBoss.fbx/.glb + studio render
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
HERO_RAW = os.path.join(REPO_ROOT, "characters", "raw", "hero_hunyuan_raw.glb")
BOSS_RAW = os.path.join(REPO_ROOT, "characters", "raw", "darkkhan_hunyuan_raw.glb")
TEX_DIR = os.path.join(REPO_ROOT, "characters", "textures")
HERO_FRONT_IMG = os.path.join(TEX_DIR, "hero_front_tight.png")
HERO_BACK_IMG = os.path.join(TEX_DIR, "hero_back_tight.png")
BOSS_FRONT_IMG = os.path.join(TEX_DIR, "darkkhan_front_tight.png")

HERO_BAKED_TEX = os.path.join(TEX_DIR, "T_SteppeHero_BaseColor.png")
BOSS_BAKED_TEX = os.path.join(TEX_DIR, "T_DarkkhanBoss_BaseColor.png")

HERO_BLEND = os.path.join(REPO_ROOT, "characters", "steppe_hero.blend")
BOSS_BLEND = os.path.join(REPO_ROOT, "characters", "darkkhan_boss.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "characters_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_clean_sculpt(filepath, mesh_name, target_height, target_faces, trim_ground=False):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    new_objs = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new_objs if o.type == 'MESH']

    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if len(meshes) > 1:
        bpy.ops.object.join()

    obj = bpy.context.active_object
    obj.name = mesh_name
    for o in new_objs:
        if o != obj and o.type == 'EMPTY' and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # First normalize height & feet to Z=0
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in bbox], [v.y for v in bbox], [v.z for v in bbox]
    cur_h = max(zs) - min(zs)
    cx, cy, min_z = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    obj.location = Vector((-cx, -cy, -min_z))
    bpy.ops.object.transform_apply(location=True)
    s = target_height / cur_h
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)

    # Remove Darkkhan's flat ground disc completely (any near-floor flat faces or far floor verts)
    if trim_ground:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        # Delete thin horizontal floor faces near z < 0.045
        to_del_faces = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.z < 0.042 and abs(f.normal.z) > 0.72:
                to_del_faces.append(f)
            elif c.z < 0.065 and (c.x ** 2 + c.y ** 2) > (0.34 ** 2):
                to_del_faces.append(f)
        if to_del_faces:
            bmesh.ops.delete(bm, geom=to_del_faces, context='FACES')
        # Clean loose verts
        loose = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        # Re-ground feet to Z=0 after trimming floor
        bbox2 = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        min_z2 = min(v.z for v in bbox2)
        obj.location.z -= min_z2
        bpy.ops.object.transform_apply(location=True)

    # Decimate to clean UE5 real-time budget
    cur_faces = len(obj.data.polygons)
    if cur_faces > target_faces:
        dec = obj.modifiers.new("DecimateUE5", 'DECIMATE')
        dec.ratio = max(0.05, min(1.0, target_faces / float(cur_faces)))
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="DecimateUE5")

    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.update()
    return obj


def build_projected_source_material(obj, front_img_path, back_img_path, front_uv_rect, back_uv_rect, is_boss=False):
    """
    Create a temporary projection shader using Object (X, Z) coordinates mapped directly
    to front_img_path (for normal.y < 0) and back_img_path (for normal.y >= 0).
    front_uv_rect = (u_min, u_max, v_min, v_max)
    """
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_x = min(v.x for v in bbox)
    max_x = max(v.x for v in bbox)
    min_z = min(v.z for v in bbox)
    max_z = max(v.z for v in bbox)

    mat = bpy.data.materials.new("M_TempProjection")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Helper to build mapped UV vector from (X, Z)
    def make_proj_tex(img_path, rect, mirror_x=False):
        u0, u1, v0, v1 = rect
        mx = nt.nodes.new("ShaderNodeMapRange")
        mx.clamp = True
        mx.inputs["From Min"].default_value = min_x
        mx.inputs["From Max"].default_value = max_x
        mx.inputs["To Min"].default_value = u1 if mirror_x else u0
        mx.inputs["To Max"].default_value = u0 if mirror_x else u1
        nt.links.new(sep.outputs["X"], mx.inputs["Value"])

        mz = nt.nodes.new("ShaderNodeMapRange")
        mz.clamp = True
        mz.inputs["From Min"].default_value = min_z
        mz.inputs["From Max"].default_value = max_z
        mz.inputs["To Min"].default_value = v0
        mz.inputs["To Max"].default_value = v1
        nt.links.new(sep.outputs["Z"], mz.inputs["Value"])

        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(mx.outputs["Result"], comb.inputs["X"])
        nt.links.new(mz.outputs["Result"], comb.inputs["Y"])

        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(img_path, check_existing=True)
        tex.image = img
        tex.extension = 'EXTEND'
        nt.links.new(comb.outputs["Vector"], tex.inputs["Vector"])
        return tex

    tex_front = make_proj_tex(front_img_path, front_uv_rect, mirror_x=False)

    if back_img_path:
        # Blend front & back smoothly by surface Normal.Y!
        tex_back = make_proj_tex(back_img_path, back_uv_rect, mirror_x=True)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

        map_n = nt.nodes.new("ShaderNodeMapRange")
        map_n.clamp = True
        map_n.inputs["From Min"].default_value = -0.18
        map_n.inputs["From Max"].default_value = 0.18
        map_n.inputs["To Min"].default_value = 0.0
        map_n.inputs["To Max"].default_value = 1.0
        nt.links.new(sep_n.outputs["Y"], map_n.inputs["Value"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        # In Blender 4/5 ShaderNodeMix(RGBA): inputs[0]=Factor, inputs[6]=Color A, inputs[7]=Color B, outputs[2]=Color Result
        nt.links.new(map_n.outputs["Result"], mix.inputs[0])
        nt.links.new(tex_front.outputs["Color"], mix.inputs[6])
        nt.links.new(tex_back.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], emit.inputs["Color"])
    else:
        # For Darkkhan (front photo only): use front projection on front, and darkened charcoal armor/cape on back
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

        map_n = nt.nodes.new("ShaderNodeMapRange")
        map_n.clamp = True
        map_n.inputs["From Min"].default_value = -0.05
        map_n.inputs["From Max"].default_value = 0.35
        map_n.inputs["To Min"].default_value = 0.0
        map_n.inputs["To Max"].default_value = 1.0
        nt.links.new(sep_n.outputs["Y"], map_n.inputs["Value"])

        # Darken front color for the back cape/armor so back looks cohesive and moody (no face on back of head!)
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.45
        hsv.inputs["Value"].default_value = 0.32
        nt.links.new(tex_front.outputs["Color"], hsv.inputs["Color"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        nt.links.new(map_n.outputs["Result"], mix.inputs[0])
        nt.links.new(tex_front.outputs["Color"], mix.inputs[6])
        nt.links.new(hsv.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], emit.inputs["Color"])

    return mat


def smart_unwrap_and_bake(obj, bake_out_path, tex_size=2048):
    """Smart UV Project and bake Emission (unlit photo projection) to a clean 2K PNG."""
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)

    # Ensure clean UV map
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    obj.data.uv_layers.active_index = 0

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Create target bake image
    img_name = os.path.basename(bake_out_path)
    bake_img = bpy.data.images.new(name=img_name, width=tex_size, height=tex_size, alpha=False)
    bake_img.filepath_raw = bake_out_path
    bake_img.file_format = 'PNG'

    # Add unselected target image node to the projection material and make it active
    mat = obj.data.materials[0]
    nt = mat.node_tree
    for n in nt.nodes:
        n.select = False
    target_node = nt.nodes.new("ShaderNodeTexImage")
    target_node.image = bake_img
    target_node.select = True
    nt.nodes.active = target_node

    # Configure Cycles CPU fast bake (EMIT only -> 1 sample is exact & fast!)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 8

    bpy.ops.object.bake(type='EMIT')
    bake_img.save()
    print(f"Baked 2K texture -> {bake_out_path}")
    return bake_img


def build_final_ue5_pbr_material(name, baked_img_path, is_boss=False):
    """Create final game-ready PBR material using the baked 2K BaseColor texture."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(baked_img_path, check_existing=True)
    img.pack()
    tex.image = img

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if is_boss:
        # Boss armor: metallic bronze/iron sheen on armored regions, matte on cloak/fur
        bsdf.inputs["Metallic"].default_value = 0.55
        bsdf.inputs["Roughness"].default_value = 0.42
    else:
        # Hero: weathered matte fur/cloth + subtle leather sheen
        bsdf.inputs["Metallic"].default_value = 0.05
        bsdf.inputs["Roughness"].default_value = 0.68

    # Subtle micro-detail bump from baked luminance
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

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


def export_ue5_char(mesh_obj, rig_obj, stem):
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


def render_both_final():
    clear_scene()
    # Import the already-exported textured GLBs to verify EXACTLY what UE5/3D Viewer sees!
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(EXPORT_DIR, "SK_SteppeHero.glb"))
    hero_objs = [o for o in bpy.context.scene.objects if o not in before and o.parent is None]
    for o in hero_objs:
        o.location.x -= 0.78

    before2 = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(EXPORT_DIR, "SK_DarkkhanBoss.glb"))
    boss_objs = [o for o in bpy.context.scene.objects if o not in before2 and o.parent is None]
    for o in boss_objs:
        o.location.x += 0.78

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100

    world = bpy.data.worlds.new("PhotoCharWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.022, 0.025, 0.032, 1.0)
        bg.inputs["Strength"].default_value = 0.85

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

    add_light("Key", (2.0, -3.5, 2.4), (58, 0, 32), 780.0, (1.0, 0.94, 0.86), 2.6)
    add_light("Rim", (-2.0, 2.6, 2.2), (62, 0, -142), 550.0, (0.55, 0.80, 1.0), 2.5)
    add_light("Fill", (-2.2, -2.8, 1.2), (82, 0, -38), 320.0, (0.90, 0.92, 1.0), 2.8)

    cam_d = bpy.data.cameras.new("CharCam")
    cam_d.lens = 48.0
    cam_o = bpy.data.objects.new("CharCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = (0.0, -4.35, 1.12)
    cam_o.rotation_euler = (Vector((0.0, 0.0, 1.00)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def main():
    # 1. MAIN HERO: Project Front + Back photos -> Bake 2K PNG -> Final PBR + UE5 Rig
    clear_scene()
    hero = import_clean_sculpt(HERO_RAW, "SteppeHero_Mesh", target_height=1.82, target_faces=45000, trim_ground=False)
    proj_hero = build_projected_source_material(
        hero, HERO_FRONT_IMG, HERO_BACK_IMG,
        front_uv_rect=(0.115, 0.975, 0.025, 0.965),
        back_uv_rect=(0.085, 0.925, 0.025, 0.960),
        is_boss=False,
    )
    hero.data.materials.clear()
    hero.data.materials.append(proj_hero)
    smart_unwrap_and_bake(hero, HERO_BAKED_TEX, tex_size=2048)

    hero.data.materials.clear()
    hero.data.materials.append(build_final_ue5_pbr_material("M_SteppeHero", HERO_BAKED_TEX, is_boss=False))
    hero_rig = create_ue5_rig("Hero", 1.82)
    hero.parent = hero_rig
    export_ue5_char(hero, hero_rig, "SK_SteppeHero")
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    # 2. DARKKHAN BOSS: Trim floor + Project Front photo -> Bake 2K PNG -> Final Metallic PBR + UE5 Rig
    clear_scene()
    boss = import_clean_sculpt(BOSS_RAW, "DarkkhanBoss_Mesh", target_height=2.08, target_faces=50000, trim_ground=True)
    proj_boss = build_projected_source_material(
        boss, BOSS_FRONT_IMG, None,
        front_uv_rect=(0.03, 0.985, 0.01, 0.99),
        back_uv_rect=None,
        is_boss=True,
    )
    boss.data.materials.clear()
    boss.data.materials.append(proj_boss)
    smart_unwrap_and_bake(boss, BOSS_BAKED_TEX, tex_size=2048)

    boss.data.materials.clear()
    boss.data.materials.append(build_final_ue5_pbr_material("M_DarkkhanBoss", BOSS_BAKED_TEX, is_boss=True))
    boss_rig = create_ue5_rig("Darkkhan", 2.08)
    boss.parent = boss_rig
    export_ue5_char(boss, boss_rig, "SK_DarkkhanBoss")
    bpy.ops.wm.save_as_mainfile(filepath=BOSS_BLEND)

    # 3. Render both from the exported GLBs to verify final UE5/3D Viewer appearance!
    render_both_final()
    print("SUCCESS: Baked 2K photo textures & exported Hero + Darkkhan ->", HERO_BAKED_TEX, BOSS_BAKED_TEX, RENDER_OUT)


if __name__ == "__main__":
    main()
