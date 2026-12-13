import bpy
import bmesh
import math
import os
import numpy as np
from mathutils import Vector

# ==============================================================================
# HD Main Hero Upgrade (SK_SteppeHero) - High-Detail 130k-Tri + 4-Map 2K PBR
#   - Keeps 130,000 triangles of the Hunyuan3D-2 sculpt (3x sharper detail!)
#   - Generates 4 real 2K PBR texture maps via numpy from Front+Back concept art:
#       1. T_SteppeHero_BaseColor.png  (rich color grading, warm skin, gold trim, dark leather)
#       2. T_SteppeHero_Normal.png     (crisp tangent-space micro-detail normal map)
#       3. T_SteppeHero_Roughness.png  (leather sheen vs matte fur/cloth)
#       4. T_SteppeHero_Emission.png   (glowing electric cyan Orkhon runes on forearms)
#   - Packs all textures into .blend, .fbx, and .glb (UE5-ready)
#   - Sets Blender 3D Viewport to MATERIAL preview by default
#   - Renders 3-view showcase (Front, Back, and Face/Torso Close-Up)
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
HERO_RAW = os.path.join(REPO_ROOT, "characters", "raw", "hero_hunyuan_raw.glb")
TEX_DIR = os.path.join(REPO_ROOT, "characters", "textures")
HERO_ATLAS_SRC = os.path.join(TEX_DIR, "T_SteppeHero_Atlas.png")

TEX_BASECOLOR = os.path.join(TEX_DIR, "T_SteppeHero_BaseColor_HD.png")
TEX_NORMAL = os.path.join(TEX_DIR, "T_SteppeHero_Normal_HD.png")
TEX_ROUGHNESS = os.path.join(TEX_DIR, "T_SteppeHero_Roughness_HD.png")
TEX_EMISSION = os.path.join(TEX_DIR, "T_SteppeHero_Emission_HD.png")

HERO_BLEND = os.path.join(REPO_ROOT, "characters", "steppe_hero.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_FRONT = os.path.join(REPO_ROOT, "renders", "hero_hd_front.png")
RENDER_BACK = os.path.join(REPO_ROOT, "renders", "hero_hd_back.png")
RENDER_CLOSEUP = os.path.join(REPO_ROOT, "renders", "hero_hd_closeup.png")
RENDER_SHEET = os.path.join(REPO_ROOT, "renders", "hero_hd_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def save_np_as_png(arr_rgba, out_path, colorspace='sRGB'):
    """Save HxWx4 float32 [0..1] numpy array as PNG using Blender's image writer."""
    h, w, _ = arr_rgba.shape
    img = bpy.data.images.new(name=os.path.basename(out_path), width=w, height=h, alpha=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.clip(arr_rgba, 0.0, 1.0).astype(np.float32).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    return img


def generate_hd_pbr_maps():
    """
    Create vivid, high-contrast BaseColor + crisp Sobel Normal + Roughness + Cyan Rune Emission
    directly from the 2048x1024 front+back hero concept atlas.
    """
    src_img = bpy.data.images.load(HERO_ATLAS_SRC, check_existing=False)
    w, h = src_img.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    src_img.pixels.foreach_get(pixels)
    rgba = pixels.reshape((h, w, 4))
    rgb = rgba[:, :, :3].copy()

    # 1. Color & Contrast Enhancement (turn muddy desaturated concept into vivid UE5 game albedo!)
    # Remove baked dark shadows slightly and boost saturation + warm/cool contrast
    lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]

    # Rich cinematic color depth: deepen darks (jet-black hair, rich dark leather & wolf fur) + boost saturation
    rgb_enh = np.power(np.clip(rgb, 0.0, 1.0), 1.38)
    lum_e = 0.2126 * rgb_enh[:, :, 0] + 0.7152 * rgb_enh[:, :, 1] + 0.0722 * rgb_enh[:, :, 2]

    # Boost saturation (+65%) so skin, gold embroidery, warm leather, and cyan runes pop!
    sat = 1.65
    rgb_sat = np.clip(lum_e[:, :, None] + (rgb_enh - lum_e[:, :, None]) * sat, 0.0, 1.0)

    # Detect warm golden embroidery & skin tones -> enrich warmth
    warm_mask = np.clip((rgb_sat[:, :, 0] - rgb_sat[:, :, 2]) * 3.5, 0.0, 1.0)
    rgb_sat[:, :, 0] = np.clip(rgb_sat[:, :, 0] + 0.06 * warm_mask, 0.0, 1.0)
    rgb_sat[:, :, 1] = np.clip(rgb_sat[:, :, 1] + 0.025 * warm_mask, 0.0, 1.0)

    # Detect cyan-blue glowing runes on forearm wraps (blue channel clearly > red channel!)
    # Also restrict roughly to forearm height band (v in [0.40 .. 0.66]) so background doesn't trigger
    yy = np.linspace(0.0, 1.0, h)[:, None]
    forearm_band = ((yy > 0.42) & (yy < 0.66)).astype(np.float32)
    cyan_score = np.clip((rgb[:, :, 2] - rgb[:, :, 0] - 0.025) * 9.0, 0.0, 1.0) * forearm_band
    # Boost cyan runes in BaseColor too
    rgb_sat[:, :, 0] = rgb_sat[:, :, 0] * (1.0 - 0.5 * cyan_score) + 0.15 * cyan_score
    rgb_sat[:, :, 1] = np.clip(rgb_sat[:, :, 1] + 0.72 * cyan_score, 0.0, 1.0)
    rgb_sat[:, :, 2] = np.clip(rgb_sat[:, :, 2] + 0.95 * cyan_score, 0.0, 1.0)

    base_out = np.ones((h, w, 4), dtype=np.float32)
    base_out[:, :, :3] = rgb_sat
    save_np_as_png(base_out, TEX_BASECOLOR, 'sRGB')

    # 2. Crisp Sobel Tangent-Space Normal Map (captures fur strands, leather grain, embroidery & cloth folds!)
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    # Sobel X & Y gradients
    gx = (
        np.roll(gray, -1, axis=1) - np.roll(gray, 1, axis=1)
        + 0.5 * (np.roll(np.roll(gray, -1, axis=1), -1, axis=0) - np.roll(np.roll(gray, 1, axis=1), -1, axis=0))
        + 0.5 * (np.roll(np.roll(gray, -1, axis=1), 1, axis=0) - np.roll(np.roll(gray, 1, axis=1), 1, axis=0))
    )
    gy = (
        np.roll(gray, -1, axis=0) - np.roll(gray, 1, axis=0)
        + 0.5 * (np.roll(np.roll(gray, -1, axis=0), -1, axis=1) - np.roll(np.roll(gray, 1, axis=0), -1, axis=1))
        + 0.5 * (np.roll(np.roll(gray, -1, axis=0), 1, axis=1) - np.roll(np.roll(gray, 1, axis=0), 1, axis=1))
    )
    strength = 4.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(gray)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    norm_out = np.ones((h, w, 4), dtype=np.float32)
    norm_out[:, :, 0] = (nx / norm_len) * 0.5 + 0.5
    norm_out[:, :, 1] = (ny / norm_len) * 0.5 + 0.5
    norm_out[:, :, 2] = (nz / norm_len) * 0.5 + 0.5
    save_np_as_png(norm_out, TEX_NORMAL, 'Non-Color')

    # 3. Roughness Map (leather/skin/gold smoother, dark fur & cloth wraps rougher)
    # Brighter specular leather highlights & gold trim -> lower roughness (0.38..0.52); dark fur -> 0.85
    rough = np.clip(0.84 - 0.42 * lum_e - 0.14 * warm_mask, 0.30, 0.90)
    rough_out = np.ones((h, w, 4), dtype=np.float32)
    rough_out[:, :, 0] = rough
    rough_out[:, :, 1] = rough
    rough_out[:, :, 2] = rough
    save_np_as_png(rough_out, TEX_ROUGHNESS, 'Non-Color')

    # 4. Emissive Map (glowing electric cyan-blue runes on forearm bandages!)
    emit_out = np.zeros((h, w, 4), dtype=np.float32)
    emit_out[:, :, 0] = 0.18 * cyan_score
    emit_out[:, :, 1] = 0.82 * cyan_score
    emit_out[:, :, 2] = 1.00 * cyan_score
    emit_out[:, :, 3] = 1.0
    save_np_as_png(emit_out, TEX_EMISSION, 'sRGB')
    print("Generated 4 HD 2K PBR maps for Main Hero!")


def import_hd_hero(target_height=1.82, target_faces=130000):
    bpy.ops.import_scene.gltf(filepath=HERO_RAW)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if len(meshes) > 1:
        bpy.ops.object.join()

    obj = bpy.context.active_object
    obj.name = "SteppeHero_Mesh"
    for o in list(bpy.context.scene.objects):
        if o != obj and o.type == 'EMPTY':
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize feet to Z=0 and height to 1.82m
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in bbox], [v.y for v in bbox], [v.z for v in bbox]
    cur_h = max(zs) - min(zs)
    cx, cy, min_z = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    obj.location = Vector((-cx, -cy, -min_z))
    bpy.ops.object.transform_apply(location=True)
    s = target_height / cur_h
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)

    # Keep HIGH detail (130k triangles instead of 45k!)
    cur_faces = len(obj.data.polygons)
    if cur_faces > target_faces:
        dec = obj.modifiers.new("DecimateHD", 'DECIMATE')
        dec.ratio = target_faces / float(cur_faces)
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="DecimateHD")

    # Clear corrupted custom split normals + recalculate outward normals cleanly
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception:
        pass
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.update()
    print(f"HD Hero mesh ready: {cur_faces} -> {len(obj.data.polygons)} faces")
    return obj


def assign_hero_front_back_uvs(obj):
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_x, max_x = min(v.x for v in bbox), max(v.x for v in bbox)
    min_z, max_z = min(v.z for v in bbox), max(v.z for v in bbox)
    dx = max(1e-5, max_x - min_x)
    dz = max(1e-5, max_z - min_z)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()

    fu0, fu1, fv0, fv1 = (0.115, 0.975, 0.025, 0.965)
    bu0, bu1, bv0, bv1 = (0.085, 0.925, 0.025, 0.960)

    for f in bm.faces:
        is_front = f.normal.y <= 0.05
        for loop in f.loops:
            co = loop.vert.co
            nx = max(0.0, min(1.0, (co.x - min_x) / dx))
            nz = max(0.0, min(1.0, (co.z - min_z) / dz))
            if is_front:
                u_loc = fu0 + nx * (fu1 - fu0)
                v_loc = fv0 + nz * (fv1 - fv0)
                u = 0.002 + u_loc * 0.496
            else:
                u_loc = bu0 + (1.0 - nx) * (bu1 - bu0)
                v_loc = bv0 + nz * (bv1 - bv0)
                u = 0.502 + u_loc * 0.496
            loop[uv_layer].uv = (u, v_loc)

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def build_hero_hd_material():
    mat = bpy.data.materials.new("M_SteppeHero_HD")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08

    # 1. BaseColor
    t_col = nt.nodes.new("ShaderNodeTexImage")
    img_col = bpy.data.images.load(TEX_BASECOLOR, check_existing=False)
    img_col.colorspace_settings.name = 'sRGB'
    img_col.pack()
    t_col.image = img_col
    t_col.extension = 'EXTEND'
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])

    # 2. Roughness
    t_rgh = nt.nodes.new("ShaderNodeTexImage")
    img_rgh = bpy.data.images.load(TEX_ROUGHNESS, check_existing=False)
    img_rgh.colorspace_settings.name = 'Non-Color'
    img_rgh.pack()
    t_rgh.image = img_rgh
    t_rgh.extension = 'EXTEND'
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    # 3. Normal Map
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    img_nrm = bpy.data.images.load(TEX_NORMAL, check_existing=False)
    img_nrm.colorspace_settings.name = 'Non-Color'
    img_nrm.pack()
    t_nrm.image = img_nrm
    t_nrm.extension = 'EXTEND'
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # 4. Emission (Glowing Cyan Runes on forearms!)
    if "Emission Color" in bsdf.inputs:
        t_em = nt.nodes.new("ShaderNodeTexImage")
        img_em = bpy.data.images.load(TEX_EMISSION, check_existing=False)
        img_em.colorspace_settings.name = 'sRGB'
        img_em.pack()
        t_em.image = img_em
        t_em.extension = 'EXTEND'
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 7.5

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_ue5_rig(height=1.82):
    arm_data = bpy.data.armatures.new("Hero_Armature")
    arm_obj = bpy.data.objects.new("Hero_Rig", arm_data)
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


def export_hero(mesh_obj, rig_obj):
    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    rig_obj.select_set(True)
    bpy.context.view_layer.objects.active = rig_obj

    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, "SK_SteppeHero.fbx"),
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
        filepath=os.path.join(EXPORT_DIR, "SK_SteppeHero.glb"),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )


def render_three_views():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1200

    world = bpy.data.worlds.new("HeroHDWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.022, 0.024, 0.030, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.35

    def add_light(name, loc, rot_deg, energy, color, size=2.2):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("KeyFront", (1.8, -2.6, 2.2), (58, 0, 34), 580.0, (1.0, 0.94, 0.86), 2.2)
    add_light("RimBack", (-1.8, 2.6, 2.2), (58, 0, -146), 560.0, (0.65, 0.84, 1.0), 2.2)
    add_light("FillFront", (-1.8, -2.2, 1.1), (82, 0, -38), 240.0, (0.90, 0.92, 1.0), 2.5)
    add_light("FillBack", (1.6, 2.2, 1.2), (82, 0, 142), 260.0, (0.95, 0.92, 0.88), 2.4)

    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = 55.0
    cam_o = bpy.data.objects.new("HeroCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def snap(loc, target, out_path, lens=55.0):
        cam_d.lens = lens
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)

    # 1. Front full body
    snap((0.15, -3.10, 1.02), (0.0, 0.0, 0.92), RENDER_FRONT, lens=55.0)
    # 2. Back full body
    snap((-0.15, 3.10, 1.02), (0.0, 0.0, 0.92), RENDER_BACK, lens=55.0)
    # 3. Close-up face + fur + chapan + runes
    snap((0.18, -1.35, 1.48), (0.0, 0.0, 1.38), RENDER_CLOSEUP, lens=65.0)


def main():
    clear_scene()
    generate_hd_pbr_maps()
    hero = import_hd_hero(target_height=1.82, target_faces=130000)
    assign_hero_front_back_uvs(hero)
    hero.data.materials.clear()
    hero.data.materials.append(build_hero_hd_material())
    rig = create_ue5_rig(1.82)
    hero.parent = rig

    export_hero(hero, rig)
    render_three_views()

    # Set default Blender viewport to MATERIAL preview so user immediately sees colors!
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'MATERIAL'

    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)
    print("SUCCESS: Built HD 130k-tri 4-map PBR Main Hero ->", HERO_BLEND, RENDER_FRONT, RENDER_BACK, RENDER_CLOSEUP)


if __name__ == "__main__":
    main()
