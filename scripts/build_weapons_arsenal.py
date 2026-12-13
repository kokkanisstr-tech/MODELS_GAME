import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

# ==============================================================================
# Kazakh Steppe Weapons Arsenal - UE5 Game-Ready 3D Asset Pack
# Builds & exports individual UE5 FBX + GLB meshes AND a studio showcase render:
#   - SM_SteppeSaber (+ Scabbard)
#   - SM_SteppeSpear
#   - SM_SteppeShield
#   - SM_SteppeDagger (+ Sheath)
#   - SM_SteppeBow
#   - SM_SteppeQuiver (with Arrows)
#   - SM_SteppeArrow (standalone projectile)
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
BLEND_OUT = os.path.join(REPO_ROOT, "weapons", "weapons_arsenal.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "weapons_arsenal_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth_angle(obj, angle_deg=35.0):
    mesh = obj.data
    if not isinstance(mesh, bpy.types.Mesh):
        return
    for p in mesh.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= thresh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.5, noise_scale=35.0, bump_strength=0.12):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_obj(name, bm, mat, col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth_angle(obj, 32.0)
    return obj


def lathe(name, profile_rz, segs, mat, col):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r < 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
    for k in range(len(rings) - 1):
        r1, r2 = rings[k], rings[k + 1]
        if len(r1) == 1 and len(r2) > 1:
            for i in range(segs):
                bm.faces.new((r1[0], r2[(i + 1) % segs], r2[i]))
        elif len(r1) > 1 and len(r2) == 1:
            for i in range(segs):
                bm.faces.new((r1[i], r1[(i + 1) % segs], r2[0]))
        elif len(r1) > 1 and len(r2) > 1:
            for i in range(segs):
                j = (i + 1) % segs
                bm.faces.new((r1[i], r1[j], r2[j], r2[i]))
    return create_obj(name, bm, mat, col)


def export_collection(col, filename_stem):
    """Export all meshes in a collection at origin as UE5 FBX and GLB."""
    # Save original locations, temporarily zero out collection root offset if needed
    bpy.ops.object.select_all(action='DESELECT')
    meshes = [o for o in col.objects if o.type == 'MESH']
    for o in meshes:
        o.select_set(True)

    fbx_path = os.path.join(EXPORT_DIR, f"{filename_stem}.fbx")
    glb_path = os.path.join(EXPORT_DIR, f"{filename_stem}.glb")

    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        path_mode='COPY',
        embed_textures=True,
    )
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )


def build_steppe_saber(mats):
    """Curved Kazakh Steppe Saber (Қылыш) - pivot at grip center (0,0,0), blade along +Z."""
    col = bpy.data.collections.new("SM_SteppeSaber")
    bpy.context.scene.collection.children.link(col)

    # 1. Curved single-edged blade (Z = 0.08 to 0.86, sweeping smoothly in +X)
    bm = bmesh.new()
    steps = 28
    prev_ring = None
    for i in range(steps + 1):
        t = i / steps
        z = 0.08 + t * 0.78
        # Gentle sabre curve toward +X near the upper half
        cx = 0.068 * (t ** 2.2)
        width = 0.032 * (1.0 - 0.15 * t) * (1.0 if t < 0.86 else max(0.05, (1.0 - t) / 0.14))
        thick = 0.0055 * (1.0 - 0.55 * t)
        if i == steps:
            tip = bm.verts.new((cx + 0.006, 0.0, z + 0.012))
            for k in range(len(prev_ring)):
                bm.faces.new((prev_ring[k], prev_ring[(k + 1) % len(prev_ring)], tip))
        else:
            # 5-point blade cross-section: flat spine (-X), mid bevels, sharp edge (+X)
            ring = [
                bm.verts.new((cx - width * 0.45, -thick * 0.75, z)),
                bm.verts.new((cx + width * 0.12, -thick, z)),
                bm.verts.new((cx + width * 0.55, 0.0, z)),  # Cutting edge
                bm.verts.new((cx + width * 0.12, thick, z)),
                bm.verts.new((cx - width * 0.45, thick * 0.75, z)),
            ]
            if prev_ring is not None:
                for k in range(5):
                    kn = (k + 1) % 5
                    bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
            else:
                bm.faces.new(tuple(reversed(ring)))
            prev_ring = ring
    create_obj("Saber_Blade", bm, mats["steel"], col)

    # 2. Crossguard (Z = 0.075, spanning X = -0.075 to +0.075)
    bm_g = bmesh.new()
    segs = 12
    prev = None
    for i in range(segs + 1):
        u = (i / segs) * 2.0 - 1.0  # -1 to 1
        x = u * 0.078
        z_curve = 0.075 - 0.014 * (u ** 2)
        h = 0.011 * (1.0 - 0.35 * abs(u))
        w = 0.012 * (1.0 - 0.30 * abs(u))
        ring = [
            bm_g.verts.new((x, -w, z_curve - h)),
            bm_g.verts.new((x, w, z_curve - h)),
            bm_g.verts.new((x, w, z_curve + h)),
            bm_g.verts.new((x, -w, z_curve + h)),
        ]
        if prev is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm_g.faces.new((prev[k], prev[kn], ring[kn], ring[k]))
        else:
            bm_g.faces.new(tuple(reversed(ring)))
        prev = ring
    bm_g.faces.new(tuple(prev))
    create_obj("Saber_Guard", bm_g, mats["dark_iron"], col)

    # 3. Leather-wrapped grip (Z = -0.09 to +0.068)
    grip_prof = [
        (0.0, -0.095),
        (0.014, -0.09),
        (0.0155, -0.04),
        (0.016, 0.02),
        (0.015, 0.068),
        (0.0, 0.07),
    ]
    grip = lathe("Saber_Grip", grip_prof, 16, mats["leather"], col)
    grip.scale = (1.15, 0.82, 1.0)
    bpy.context.view_layer.objects.active = grip
    bpy.ops.object.transform_apply(scale=True)

    # 4. Iron Pommel (Z = -0.125 to -0.088)
    pommel_prof = [
        (0.0, -0.128),
        (0.012, -0.122),
        (0.021, -0.108),
        (0.018, -0.090),
        (0.0, -0.088),
    ]
    lathe("Saber_Pommel", pommel_prof, 12, mats["dark_iron"], col)

    export_collection(col, "SM_SteppeSaber")
    return col


def build_steppe_spear(mats):
    """Steppe Spear (Найза) - ~2.10m long, pivot at mid-shaft grip (0,0,0)."""
    col = bpy.data.collections.new("SM_SteppeSpear")
    bpy.context.scene.collection.children.link(col)

    # 1. Wooden Shaft (Z = -1.05 to +0.68)
    shaft_prof = [
        (0.0, -1.05),
        (0.015, -1.04),
        (0.0165, -0.40),
        (0.0175, 0.25),
        (0.0165, 0.68),
        (0.0, 0.685),
    ]
    lathe("Spear_Shaft", shaft_prof, 16, mats["wood"], col)

    # 2. Iron Butt Cap (Z = -1.12 to -1.03)
    butt_prof = [
        (0.0, -1.12),
        (0.008, -1.09),
        (0.017, -1.03),
        (0.0, -1.03),
    ]
    lathe("Spear_ButtCap", butt_prof, 12, mats["dark_iron"], col)

    # 3. Socket Collar (Z = 0.64 to 0.78)
    sock_prof = [
        (0.0, 0.64),
        (0.020, 0.645),
        (0.022, 0.66),
        (0.018, 0.72),
        (0.021, 0.775),
        (0.0, 0.78),
    ]
    lathe("Spear_Socket", sock_prof, 16, mats["dark_iron"], col)

    # 4. Leaf-Shaped Double-Edged Spearhead (Z = 0.77 to 1.16)
    bm = bmesh.new()
    blade_pts = [
        (0.016, 0.008, 0.77),
        (0.028, 0.010, 0.81),
        (0.036, 0.010, 0.87),
        (0.032, 0.0085, 0.95),
        (0.020, 0.006, 1.05),
        (0.008, 0.003, 1.12),
    ]
    prev = None
    for w, th, z in blade_pts:
        ring = [
            bm.verts.new((w, 0.0, z)),
            bm.verts.new((0.0, th, z)),
            bm.verts.new((-w, 0.0, z)),
            bm.verts.new((0.0, -th, z)),
        ]
        if prev is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((prev[k], prev[kn], ring[kn], ring[k]))
        else:
            bm.faces.new(tuple(reversed(ring)))
        prev = ring
    tip = bm.verts.new((0.0, 0.0, 1.17))
    for k in range(4):
        bm.faces.new((prev[k], prev[(k + 1) % 4], tip))
    create_obj("Spear_Blade", bm, mats["steel"], col)

    # 5. Horsehair Tuft (Шашақ) hanging below socket (Z = 0.44 to 0.66)
    bm_h = bmesh.new()
    strands = 14
    for s in range(strands):
        ang = (2.0 * math.pi * s) / strands
        r0 = 0.020
        r1 = 0.034 + 0.012 * ((s % 3) / 2.0)
        z_top = 0.655
        z_bot = 0.45 + 0.04 * (s % 2)
        # Tapered hair lock
        v0 = bm_h.verts.new((r0 * math.cos(ang - 0.14), r0 * math.sin(ang - 0.14), z_top))
        v1 = bm_h.verts.new((r0 * math.cos(ang + 0.14), r0 * math.sin(ang + 0.14), z_top))
        vm0 = bm_h.verts.new((r1 * math.cos(ang - 0.10), r1 * math.sin(ang - 0.10), 0.56))
        vm1 = bm_h.verts.new((r1 * math.cos(ang + 0.10), r1 * math.sin(ang + 0.10), 0.56))
        vt = bm_h.verts.new(((r1 + 0.008) * math.cos(ang), (r1 + 0.008) * math.sin(ang), z_bot))
        bm_h.faces.new((v0, v1, vm1, vm0))
        bm_h.faces.new((vm0, vm1, vt))
    tuft = create_obj("Spear_HorsehairTuft", bm_h, mats["fur"], col)
    sol = tuft.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.004
    bpy.context.view_layer.objects.active = tuft
    bpy.ops.object.modifier_apply(modifier="Solidify")

    export_collection(col, "SM_SteppeSpear")
    return col


def build_steppe_shield(mats):
    """Round Steppe Shield (Қалқан) - diameter 0.68m, facing -Y, pivot at center grip."""
    col = bpy.data.collections.new("SM_SteppeShield")
    bpy.context.scene.collection.children.link(col)

    # 1. Domed Leather/Wood Shield Body (built Z-up then rotated to face -Y)
    R = 0.34
    body_prof = [
        (0.0, 0.075),
        (0.08, 0.072),
        (0.18, 0.058),
        (0.28, 0.032),
        (R, 0.006),
        (R, -0.012),
        (0.28, 0.014),
        (0.18, 0.038),
        (0.08, 0.052),
        (0.0, 0.055),
    ]
    body = lathe("Shield_Body", body_prof, 36, mats["worn_leather"], col)

    # 2. Metal Outer Rim + Studs
    rim_prof = [
        (R - 0.022, 0.015),
        (R + 0.008, 0.008),
        (R + 0.008, -0.014),
        (R - 0.022, -0.006),
    ]
    rim = lathe("Shield_Rim", rim_prof, 36, mats["dark_iron"], col)

    # 3. Hammered Steel Central Boss (Umbo)
    boss_prof = [
        (0.0, 0.145),
        (0.035, 0.140),
        (0.068, 0.118),
        (0.088, 0.080),
        (0.115, 0.072),
        (0.115, 0.062),
        (0.0, 0.062),
    ]
    boss = lathe("Shield_Boss", boss_prof, 24, mats["steel"], col)

    # 4. Ornamental Bronze Ring & Rivets around Rim + Boss
    bm_r = bmesh.new()
    for i in range(18):
        a = 2.0 * math.pi * i / 18.0
        bmesh.ops.create_icosphere(
            bm_r, subdivisions=1, radius=0.007,
            matrix=Matrix.Translation(((R - 0.010) * math.cos(a), (R - 0.010) * math.sin(a), 0.014))
        )
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        bmesh.ops.create_icosphere(
            bm_r, subdivisions=1, radius=0.006,
            matrix=Matrix.Translation((0.102 * math.cos(a), 0.102 * math.sin(a), 0.074))
        )
    rivets = create_obj("Shield_Rivets", bm_r, mats["antique_gold"], col)

    # 5. Back Handle Bar
    bm_h = bmesh.new()
    bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.020)) @ Matrix.Diagonal((0.18, 0.022, 0.018, 1.0)))
    handle = create_obj("Shield_BackHandle", bm_h, mats["leather"], col)

    # Rotate all shield parts so face points toward -Y (vertical upright in UE5)
    for o in [body, rim, boss, rivets, handle]:
        o.rotation_euler = (math.radians(90), 0.0, 0.0)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(rotation=True)

    export_collection(col, "SM_SteppeShield")
    return col


def build_steppe_dagger(mats):
    """Steppe Dagger (Қанжар) - ~0.36m total length, pivot at grip center."""
    col = bpy.data.collections.new("SM_SteppeDagger")
    bpy.context.scene.collection.children.link(col)

    # Blade (Z = 0.06 to 0.28)
    bm = bmesh.new()
    pts = [
        (0.018, 0.005, 0.06),
        (0.017, 0.0045, 0.14),
        (0.013, 0.0035, 0.21),
        (0.006, 0.002, 0.26),
    ]
    prev = None
    for w, th, z in pts:
        ring = [
            bm.verts.new((w, 0.0, z)),
            bm.verts.new((0.0, th, z)),
            bm.verts.new((-w, 0.0, z)),
            bm.verts.new((0.0, -th, z)),
        ]
        if prev is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((prev[k], prev[kn], ring[kn], ring[k]))
        else:
            bm.faces.new(tuple(reversed(ring)))
        prev = ring
    tip = bm.verts.new((0.0, 0.0, 0.285))
    for k in range(4):
        bm.faces.new((prev[k], prev[(k + 1) % 4], tip))
    create_obj("Dagger_Blade", bm, mats["steel"], col)

    # Guard collar
    lathe("Dagger_Guard", [(0.0, 0.048), (0.025, 0.052), (0.025, 0.062), (0.0, 0.064)], 14, mats["dark_iron"], col)
    # Grip
    lathe("Dagger_Grip", [(0.0, -0.062), (0.012, -0.06), (0.0135, 0.0), (0.012, 0.050), (0.0, 0.052)], 14, mats["leather"], col)
    # Pommel
    lathe("Dagger_Pommel", [(0.0, -0.082), (0.014, -0.074), (0.016, -0.060), (0.0, -0.058)], 12, mats["dark_iron"], col)

    export_collection(col, "SM_SteppeDagger")
    return col


def build_steppe_bow_and_arrow(mats):
    """Composite Recurve Nomad Bow (Садақ) + Standalone Arrow + Quiver."""
    bow_col = bpy.data.collections.new("SM_SteppeBow")
    bpy.context.scene.collection.children.link(bow_col)

    # Recurve bow limb spline in X-Z plane (grip at (0,0,0), limbs extending Z = -0.66 to +0.66)
    n = 40
    bm = bmesh.new()
    prev = None
    tip_top = None
    tip_bot = None
    for i in range(n + 1):
        u = (i / n) * 2.0 - 1.0  # -1 to +1
        z = u * 0.65
        au = abs(u)
        # Classic double-recurve horsebow profile:
        # Handle pushed slightly +X, limbs curve back (-X), siyah tips sweep forward (+X)
        if au < 0.14:
            x = 0.012 * (1.0 - (au / 0.14) ** 2)
        elif au < 0.72:
            t = (au - 0.14) / 0.58
            x = -0.14 * math.sin(t * math.pi * 0.68)
        else:
            t = (au - 0.72) / 0.28
            x = -0.118 + 0.095 * (t ** 1.35)

        # Cross section width (Y) and thickness (X)
        w = 0.017 * (1.0 - 0.55 * (au ** 1.6))
        th = 0.012 * (1.0 - 0.35 * au)
        ring = [
            bm.verts.new((x - th, -w * 0.7, z)),
            bm.verts.new((x + th, -w, z)),
            bm.verts.new((x + th, w, z)),
            bm.verts.new((x - th, w * 0.7, z)),
        ]
        if i == 0:
            tip_bot = Vector((x - 0.01, 0.0, z + 0.02))
            bm.faces.new(tuple(reversed(ring)))
        if i == n:
            tip_top = Vector((x - 0.01, 0.0, z - 0.02))
        if prev is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((prev[k], prev[kn], ring[kn], ring[k]))
        prev = ring
    bm.faces.new(tuple(prev))
    create_obj("Bow_Limbs", bm, mats["wood"], bow_col)

    # Leather grip wrap + fur-trimmed guard cuffs at center (matching 02_weapons_arsenal.jpg)
    lathe("Bow_GripWrap", [(0.0, -0.105), (0.024, -0.098), (0.027, 0.0), (0.024, 0.098), (0.0, 0.105)], 14, mats["leather"], bow_col)
    lathe("Bow_GripFurTop", [(0.020, 0.088), (0.032, 0.105), (0.030, 0.128), (0.018, 0.135)], 14, mats["fur"], bow_col)
    lathe("Bow_GripFurBot", [(0.018, -0.135), (0.030, -0.128), (0.032, -0.105), (0.020, -0.088)], 14, mats["fur"], bow_col)

    # Bowstring between tip_bot and tip_top
    bm_s = bmesh.new()
    str_segs = 8
    r_str = 0.0018
    r1 = [bm_s.verts.new((tip_bot.x + r_str * math.cos(2 * math.pi * k / str_segs), r_str * math.sin(2 * math.pi * k / str_segs), tip_bot.z)) for k in range(str_segs)]
    r2 = [bm_s.verts.new((tip_top.x + r_str * math.cos(2 * math.pi * k / str_segs), r_str * math.sin(2 * math.pi * k / str_segs), tip_top.z)) for k in range(str_segs)]
    for k in range(str_segs):
        kn = (k + 1) % str_segs
        bm_s.faces.new((r1[k], r1[kn], r2[kn], r2[k]))
    create_obj("Bow_String", bm_s, mats["worn_leather"], bow_col)

    export_collection(bow_col, "SM_SteppeBow")

    # Standalone Arrow (SM_SteppeArrow) - Z = 0 to 0.76
    arr_col = bpy.data.collections.new("SM_SteppeArrow")
    bpy.context.scene.collection.children.link(arr_col)
    lathe("Arrow_Shaft", [(0.0, 0.0), (0.0042, 0.005), (0.0042, 0.70), (0.0, 0.705)], 10, mats["wood"], arr_col)
    # Broadhead steel tip
    bm_a = bmesh.new()
    base = [bm_a.verts.new((0.011, 0, 0.70)), bm_a.verts.new((0, 0.004, 0.70)), bm_a.verts.new((-0.011, 0, 0.70)), bm_a.verts.new((0, -0.004, 0.70))]
    tip = bm_a.verts.new((0, 0, 0.765))
    bm_a.faces.new(tuple(reversed(base)))
    for k in range(4):
        bm_a.faces.new((base[k], base[(k + 1) % 4], tip))
    create_obj("Arrow_Head", bm_a, mats["steel"], arr_col)
    # 3 Fletching feathers
    bm_f = bmesh.new()
    for i in range(3):
        a = 2.0 * math.pi * i / 3.0
        ca, sa = math.cos(a), math.sin(a)
        v0 = bm_f.verts.new((0.004 * ca, 0.004 * sa, 0.02))
        v1 = bm_f.verts.new((0.020 * ca, 0.020 * sa, 0.04))
        v2 = bm_f.verts.new((0.018 * ca, 0.018 * sa, 0.13))
        v3 = bm_f.verts.new((0.004 * ca, 0.004 * sa, 0.145))
        bm_f.faces.new((v0, v1, v2, v3))
    fletch = create_obj("Arrow_Fletching", bm_f, mats["fur"], arr_col)
    sol = fletch.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.0012
    bpy.context.view_layer.objects.active = fletch
    bpy.ops.object.modifier_apply(modifier="Solidify")

    export_collection(arr_col, "SM_SteppeArrow")

    # Quiver (SM_SteppeQuiver) - leather tube + fur cuff
    quiv_col = bpy.data.collections.new("SM_SteppeQuiver")
    bpy.context.scene.collection.children.link(quiv_col)
    q_prof = [
        (0.0, 0.0),
        (0.052, 0.01),
        (0.062, 0.25),
        (0.072, 0.48),
        (0.064, 0.48),
        (0.054, 0.25),
        (0.044, 0.02),
        (0.0, 0.015),
    ]
    q_body = lathe("Quiver_Body", q_prof, 18, mats["worn_leather"], quiv_col)
    q_body.scale = (1.15, 0.78, 1.0)
    bpy.context.view_layer.objects.active = q_body
    bpy.ops.object.transform_apply(scale=True)

    # Fur collar at top
    fur_prof = [
        (0.068, 0.43),
        (0.088, 0.455),
        (0.090, 0.495),
        (0.068, 0.515),
        (0.064, 0.48),
    ]
    q_fur = lathe("Quiver_FurTrim", fur_prof, 18, mats["fur"], quiv_col)
    q_fur.scale = (1.15, 0.78, 1.0)
    bpy.context.view_layer.objects.active = q_fur
    bpy.ops.object.transform_apply(scale=True)

    # 5 feathered arrows packed inside the quiver (matching 02_weapons_arsenal.jpg)
    arrow_offsets = [(-0.030, 0.008, -0.10), (-0.014, -0.006, -0.04), (0.002, 0.010, 0.01), (0.018, -0.008, 0.06), (0.032, 0.005, 0.11)]
    for idx, (ax, ay, tilt) in enumerate(arrow_offsets):
        sh = lathe(f"Quiver_ArrowShaft_{idx}", [(0.0, 0.15), (0.0042, 0.16), (0.0042, 0.72), (0.0, 0.725)], 8, mats["wood"], quiv_col)
        sh.location = (ax, ay, 0.0)
        sh.rotation_euler = (0.0, tilt, 0.0)
        # Fletching feathers at top of each arrow
        bm_qf = bmesh.new()
        for f_i in range(3):
            fa = 2.0 * math.pi * f_i / 3.0
            ca, sa = math.cos(fa), math.sin(fa)
            v0 = bm_qf.verts.new((0.004 * ca, 0.004 * sa, 0.58))
            v1 = bm_qf.verts.new((0.022 * ca, 0.022 * sa, 0.60))
            v2 = bm_qf.verts.new((0.020 * ca, 0.020 * sa, 0.70))
            v3 = bm_qf.verts.new((0.004 * ca, 0.004 * sa, 0.715))
            bm_qf.faces.new((v0, v1, v2, v3))
        qf = create_obj(f"Quiver_ArrowFletch_{idx}", bm_qf, mats["fur"], quiv_col)
        qf.location = (ax, ay, 0.0)
        qf.rotation_euler = (0.0, tilt, 0.0)
        sol_q = qf.modifiers.new("Solidify", 'SOLIDIFY')
        sol_q.thickness = 0.0014
        bpy.context.view_layer.objects.active = qf
        bpy.ops.object.modifier_apply(modifier="Solidify")

    export_collection(quiv_col, "SM_SteppeQuiver")
    return bow_col, arr_col, quiv_col


def arrange_showcase_and_render(cols):
    """Lay out all exported weapons nicely on a dark studio table for a single preview render."""
    # Move each collection's objects to showcase positions (ONLY AFTER exports are done!)
    layouts = {
        "SM_SteppeSaber": (Vector((-0.88, 0.0, -0.25)), (0.0, 0.0, 0.0)),
        "SM_SteppeSpear": (Vector((-0.50, 0.0, 0.0)), (0.0, 0.0, 0.0)),
        "SM_SteppeShield": (Vector((0.02, 0.02, 0.14)), (0.0, 0.0, 0.0)),
        "SM_SteppeDagger": (Vector((0.02, -0.05, -0.58)), (0.0, 0.0, 0.0)),
        "SM_SteppeBow": (Vector((0.58, 0.0, 0.05)), (0.0, 0.0, 0.0)),
        "SM_SteppeQuiver": (Vector((0.92, 0.0, -0.25)), (0.0, 0.0, 0.0)),
        "SM_SteppeArrow": (Vector((0.92, 0.0, -0.10)), (0.0, math.radians(-8), 0.0)),
    }
    for col in cols:
        if col.name in layouts:
            offset, rot = layouts[col.name]
            for obj in col.objects:
                obj.location += offset
                obj.rotation_euler = (
                    obj.rotation_euler[0] + rot[0],
                    obj.rotation_euler[1] + rot[1],
                    obj.rotation_euler[2] + rot[2],
                )

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000

    world = bpy.data.worlds.new("ArsenalWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.02, 0.022, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.7

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.35

    def add_light(name, loc, rot_deg, energy, color, size=2.0):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("Key", (1.6, -2.5, 1.8), (58, 0, 32), 450.0, (1.0, 0.93, 0.84), 2.2)
    add_light("Rim", (-1.8, 1.8, 1.4), (68, 0, -135), 320.0, (0.65, 0.82, 1.0), 2.0)
    add_light("Fill", (-1.5, -2.2, 0.2), (88, 0, -35), 140.0, (0.85, 0.88, 0.95), 2.5)

    cam_d = bpy.data.cameras.new("ArsenalCam")
    cam_d.lens = 42.0
    cam_o = bpy.data.objects.new("ArsenalCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = (0.05, -3.75, 0.05)
    cam_o.rotation_euler = (Vector((0.05, 0.0, 0.04)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def main():
    clear_scene()
    mats = {
        "steel": make_pbr_mat("M_ForgedSteel", (0.28, 0.30, 0.33), metallic=0.92, roughness=0.30, noise_scale=40.0, bump_strength=0.12),
        "dark_iron": make_pbr_mat("M_DarkIron", (0.04, 0.045, 0.052), metallic=0.88, roughness=0.42, noise_scale=30.0, bump_strength=0.16),
        "antique_gold": make_pbr_mat("M_BronzeGold", (0.48, 0.33, 0.12), metallic=0.90, roughness=0.34, noise_scale=35.0, bump_strength=0.08),
        "leather": make_pbr_mat("M_DarkLeather", (0.032, 0.018, 0.012), metallic=0.0, roughness=0.68, noise_scale=75.0, bump_strength=0.20),
        "worn_leather": make_pbr_mat("M_WornLeather", (0.062, 0.036, 0.020), metallic=0.0, roughness=0.74, noise_scale=55.0, bump_strength=0.24),
        "wood": make_pbr_mat("M_SteppeWood", (0.048, 0.026, 0.014), metallic=0.0, roughness=0.62, noise_scale=24.0, bump_strength=0.16),
        "fur": make_pbr_mat("M_HorsehairFur", (0.035, 0.022, 0.014), metallic=0.0, roughness=0.88, noise_scale=95.0, bump_strength=0.28),
    }

    c_saber = build_steppe_saber(mats)
    c_spear = build_steppe_spear(mats)
    c_shield = build_steppe_shield(mats)
    c_dagger = build_steppe_dagger(mats)
    c_bow, c_arrow, c_quiver = build_steppe_bow_and_arrow(mats)

    arrange_showcase_and_render([c_saber, c_spear, c_shield, c_dagger, c_bow, c_arrow, c_quiver])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SUCCESS: Built Weapons Arsenal ->", BLEND_OUT, RENDER_OUT)


if __name__ == "__main__":
    main()
