import bpy
import bmesh
import math
import os
from mathutils import Vector

# ==============================================================================
# Direct Front/Back Photo-Atlas UV Projection for Hunyuan3D-2 Sculpts -> UE5
#   - Zero Cycles bake artifacts, zero black blotches, razor-sharp photo detail!
#   - Recalculates outward normals cleanly
#   - Maps front-facing polygons to Left half of atlas (Front photo)
#     and back-facing polygons to Right half of atlas (Back photo)
#   - Exact body-centerline X alignment for both Hero and Darkkhan Boss
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
HERO_RAW = os.path.join(REPO_ROOT, "characters", "raw", "hero_hunyuan_raw.glb")
BOSS_RAW = os.path.join(REPO_ROOT, "characters", "raw", "darkkhan_hunyuan_raw.glb")
TEX_DIR = os.path.join(REPO_ROOT, "characters", "textures")

HERO_ATLAS = os.path.join(TEX_DIR, "T_SteppeHero_Atlas.png")
BOSS_ATLAS = os.path.join(TEX_DIR, "T_DarkkhanBoss_Atlas.png")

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

    # Normalize height & feet to Z=0
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in bbox], [v.y for v in bbox], [v.z for v in bbox]
    cur_h = max(zs) - min(zs)
    cx, cy, min_z = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    obj.location = Vector((-cx, -cy, -min_z))
    bpy.ops.object.transform_apply(location=True)
    s = target_height / cur_h
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(scale=True)

    # Clean floor disc on Darkkhan
    if trim_ground:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_del = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.z < 0.042 and abs(f.normal.z) > 0.72:
                to_del.append(f)
            elif c.z < 0.065 and (c.x ** 2 + c.y ** 2) > (0.34 ** 2):
                to_del.append(f)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context='FACES')
        loose = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        bbox2 = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        obj.location.z -= min(v.z for v in bbox2)
        bpy.ops.object.transform_apply(location=True)

    # Decimate to game-ready budget
    cur_faces = len(obj.data.polygons)
    if cur_faces > target_faces:
        dec = obj.modifiers.new("DecimateUE5", 'DECIMATE')
        dec.ratio = max(0.05, min(1.0, target_faces / float(cur_faces)))
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="DecimateUE5")

    # Clear corrupted custom split normals from imported GLB + recalculate outward normals!
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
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
    return obj


def assign_dual_atlas_uvs(obj, front_rect, back_rect, mirror_back=True, align_head_u=None, head_z_min=1.60, body_half_width=None, body_u_half=None):
    """
    Assign crisp planar front/back UVs directly onto a 2-panel side-by-side atlas:
      - Left half  [0.0 .. 0.5]: Front view photo (for face.normal.y <= 0.05)
      - Right half [0.5 .. 1.0]: Back view photo  (for face.normal.y >  0.05)
    """
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_x = min(v.x for v in bbox)
    max_x = max(v.x for v in bbox)
    min_z = min(v.z for v in bbox)
    max_z = max(v.z for v in bbox)
    dx = max(1e-5, max_x - min_x)
    dz = max(1e-5, max_z - min_z)

    # Optional exact head/helmet centerline X alignment (use torso/chest center at z=1.1..1.45 so plume doesn't skew X!)
    head_cx = 0.5 * (min_x + max_x)
    if align_head_u is not None:
        # Isolate the helmet/face column cleanly (exclude far-right plume where x > 0.05)
        head_xs = sorted([v.co.x for v in obj.data.vertices if 1.68 <= v.co.z <= 1.86 and v.co.x < 0.05])
        if head_xs:
            head_cx = head_xs[len(head_xs) // 2]
            print(f"{obj.name}: helmet_cx={head_cx:.3f}, min_x={min_x:.3f}, max_x={max_x:.3f}")

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()

    fu0, fu1, fv0, fv1 = front_rect
    bu0, bu1, bv0, bv1 = back_rect

    for f in bm.faces:
        is_front = f.normal.y <= 0.08
        for loop in f.loops:
            co = loop.vert.co
            nz = max(0.0, min(1.0, (co.z - min_z) / dz))
            if align_head_u is not None and body_half_width and body_u_half:
                u_local = align_head_u + ((co.x - head_cx) / body_half_width) * body_u_half
                u_local = max(0.02, min(0.98, u_local))
                v_local = fv0 + nz * (fv1 - fv0)
                if is_front:
                    u = 0.002 + u_local * 0.496
                else:
                    u = 0.502 + u_local * 0.496
            else:
                nx = max(0.0, min(1.0, (co.x - min_x) / dx))
                if is_front:
                    u_local = fu0 + nx * (fu1 - fu0)
                    v_local = fv0 + nz * (fv1 - fv0)
                    u = 0.002 + u_local * 0.496
                else:
                    nx_b = (1.0 - nx) if mirror_back else nx
                    u_local = bu0 + nx_b * (bu1 - bu0)
                    v_local = bv0 + nz * (bv1 - bv0)
                    u = 0.502 + u_local * 0.496
            loop[uv_layer].uv = (u, v_local)

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_atlas_pbr_material(name, atlas_path, metallic=0.08, roughness=0.62):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(atlas_path, check_existing=True)
    img.pack()
    tex.image = img
    tex.extension = 'EXTEND'

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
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
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(EXPORT_DIR, "SK_SteppeHero.glb"))
    for o in [x for x in bpy.context.scene.objects if x not in before and x.parent is None]:
        o.location.x -= 0.78

    before2 = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(EXPORT_DIR, "SK_DarkkhanBoss.glb"))
    for o in [x for x in bpy.context.scene.objects if x not in before2 and x.parent is None]:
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
    # 1. Main Hero with Front + Back photo atlas
    clear_scene()
    hero = import_clean_sculpt(HERO_RAW, "SteppeHero_Mesh", target_height=1.82, target_faces=45000, trim_ground=False)
    assign_dual_atlas_uvs(
        hero,
        front_rect=(0.115, 0.975, 0.025, 0.965),
        back_rect=(0.085, 0.925, 0.025, 0.960),
        mirror_back=True,
    )
    hero.data.materials.clear()
    hero.data.materials.append(make_atlas_pbr_material("M_SteppeHero", HERO_ATLAS, metallic=0.05, roughness=0.68))
    hero_rig = create_ue5_rig("Hero", 1.82)
    hero.parent = hero_rig
    export_ue5_char(hero, hero_rig, "SK_SteppeHero")
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    # 2. Darkkhan Boss with exact helmet centerline alignment (exclude flowing plume when finding helmet X!)
    clear_scene()
    boss = import_clean_sculpt(BOSS_RAW, "DarkkhanBoss_Mesh", target_height=2.08, target_faces=50000, trim_ground=True)
    assign_dual_atlas_uvs(
        boss,
        front_rect=(0.02, 0.98, -0.02, 0.96),
        back_rect=(0.02, 0.98, -0.02, 0.96),
        mirror_back=False,
        align_head_u=0.390,
        head_z_min=1.68,
        body_half_width=0.45,
        body_u_half=0.30,
    )
    boss.data.materials.clear()
    boss.data.materials.append(make_atlas_pbr_material("M_DarkkhanBoss", BOSS_ATLAS, metallic=0.45, roughness=0.44))
    boss_rig = create_ue5_rig("Darkkhan", 2.08)
    boss.parent = boss_rig
    export_ue5_char(boss, boss_rig, "SK_DarkkhanBoss")
    bpy.ops.wm.save_as_mainfile(filepath=BOSS_BLEND)

    # 3. Render both from exported GLBs
    render_both_final()
    print("SUCCESS: Direct photo-atlas UVs applied & exported ->", HERO_BLEND, BOSS_BLEND, RENDER_OUT)


if __name__ == "__main__":
    main()
