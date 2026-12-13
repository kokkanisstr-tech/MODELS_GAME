import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

# ==============================================================================
# Kazakh Game Characters - Stylized Game-Ready Base Models + UE5 Rig
#   1. SK_SteppeHero  (1.82m, A-pose, fur mantle, leather chapan, runic wraps)
#   2. SK_DarkkhanBoss (2.08m, A-pose, face-mask helmet + plume, lamellar armor)
# Exports UE5-ready FBX + GLB + studio showcase render.
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
HERO_BLEND = os.path.join(REPO_ROOT, "characters", "steppe_hero.blend")
BOSS_BLEND = os.path.join(REPO_ROOT, "characters", "darkkhan_boss.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "characters_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth_angle(obj, angle_deg=40.0):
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


def make_mat(name, color, metallic=0.0, roughness=0.6, noise_scale=40.0, bump_strength=0.14, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    else:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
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
    set_smooth_angle(obj, 42.0)
    return obj


def loft_ellipses(name, sections, segs, mat, col, cap_ends=True):
    """
    sections: list of (cx, cy, cz, rx, ry)
    Builds a smooth organic lofted limb/torso mesh.
    """
    bm = bmesh.new()
    rings = []
    for cx, cy, cz, rx, ry in sections:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((cx + rx * math.cos(a), cy + ry * math.sin(a), cz)))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r1, r2 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r1[i], r1[j], r2[j], r2[i]))

    if cap_ends:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))
    return create_obj(name, bm, mat, col)


def loft_limb(name, points_r, segs, mat, col):
    """
    points_r: list of (Vector(x,y,z), radius_x, radius_y)
    Lofts along an arbitrary 3D polyline (great for A-pose arms & legs).
    """
    bm = bmesh.new()
    rings = []
    n = len(points_r)
    for idx, (pt, rx, ry) in enumerate(points_r):
        p = Vector(pt)
        if idx == 0:
            tangent = (Vector(points_r[1][0]) - p).normalized()
        elif idx == n - 1:
            tangent = (p - Vector(points_r[n - 2][0])).normalized()
        else:
            tangent = (Vector(points_r[idx + 1][0]) - Vector(points_r[idx - 1][0])).normalized()

        up_ref = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
        u_axis = tangent.cross(up_ref).normalized()
        v_axis = tangent.cross(u_axis).normalized()

        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pos = p + u_axis * (rx * math.cos(a)) + v_axis * (ry * math.sin(a))
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r1, r2 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r1[i], r1[j], r2[j], r2[i]))

    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    return create_obj(name, bm, mat, col)


def add_cloak(name, z_top, z_bot, w_top, w_bot, y_back, mat, col, tattered=True):
    bm = bmesh.new()
    rows, cols = 14, 12
    grid = []
    for r in range(rows):
        t = r / (rows - 1)
        z = z_top - t * (z_top - z_bot)
        w = w_top + (w_bot - w_top) * (t ** 0.85)
        y_sweep = y_back + 0.14 * (t ** 1.3)
        row = []
        for c in range(cols):
            u = (c / (cols - 1)) * 2.0 - 1.0  # -1..1
            x = u * w
            # Wrap slightly around shoulders at top, billow at bottom
            y_wrap = y_sweep - 0.10 * (1.0 - t) * (u ** 2) + 0.025 * math.sin(u * math.pi * 3.0) * t
            z_cur = z
            if tattered and r >= rows - 2:
                z_cur -= 0.065 * abs(math.sin(c * 2.1 + 0.4)) * (1.0 if r == rows - 1 else 0.45)
            row.append(bm.verts.new((x, y_wrap, z_cur)))
        grid.append(row)

    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))

    obj = create_obj(name, bm, mat, col)
    sol = obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.010
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Solidify")
    return obj


def add_fur_mantle(name, z_center, rx, ry, thickness, mat, col):
    """Organic tufted wolf-fur collar around shoulders."""
    bm = bmesh.new()
    segs = 28
    rings = 8
    grid = []
    for r in range(rings):
        phi = (2.0 * math.pi * r) / rings
        row = []
        for s in range(segs):
            theta = (2.0 * math.pi * s) / segs
            # Slightly open at front (-Y) V-neck
            front_dip = 0.065 * max(0.0, -math.sin(theta))
            tuft = 1.0 + 0.16 * math.sin(theta * 11.0 + phi * 2.0) * math.cos(theta * 5.0)
            rad_x = rx + (thickness * tuft) * math.cos(phi)
            rad_y = ry + (thickness * tuft) * math.cos(phi)
            z = z_center - front_dip + (thickness * 1.15 * tuft) * math.sin(phi)
            row.append(bm.verts.new((rad_x * math.cos(theta), rad_y * math.sin(theta), z)))
        grid.append(row)
    for r in range(rings):
        rn = (r + 1) % rings
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((grid[r][s], grid[r][sn], grid[rn][sn], grid[rn][s]))
    return create_obj(name, bm, mat, col)


def create_humanoid_rig(name, scale_h, col):
    """Create a UE5-compatible humanoid armature matching our A-pose proportions."""
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head) * scale_h
        b.tail = Vector(tail) * scale_h
        if parent:
            b.parent = parent
        return b

    root = add_bone("root", (0, 0, 0), (0, 0, 0.15))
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


def build_steppe_hero():
    """Build Main Hero (03_hero_turnaround.jpg) - 1.82m tall, A-pose."""
    col = bpy.data.collections.new("SK_SteppeHero")
    bpy.context.scene.collection.children.link(col)
    H = 1.82

    m_skin = make_mat("M_HeroSkin", (0.42, 0.26, 0.18), 0.0, 0.52, 60, 0.05)
    m_hair = make_mat("M_HeroHair", (0.025, 0.022, 0.020), 0.0, 0.78, 90, 0.20)
    m_chapan = make_mat("M_HeroLeatherChapan", (0.055, 0.045, 0.038), 0.0, 0.70, 55, 0.18)
    m_gold = make_mat("M_HeroGoldTrim", (0.48, 0.34, 0.12), 0.85, 0.35, 35, 0.08)
    m_fur = make_mat("M_HeroWolfFur", (0.065, 0.055, 0.048), 0.0, 0.92, 110, 0.30)
    m_pants = make_mat("M_HeroPants", (0.042, 0.030, 0.022), 0.0, 0.76, 65, 0.18)
    m_boots = make_mat("M_HeroBoots", (0.028, 0.022, 0.018), 0.0, 0.62, 70, 0.16)
    m_wraps = make_mat("M_HeroBandageWraps", (0.24, 0.20, 0.16), 0.0, 0.86, 85, 0.22)
    m_glow = make_mat("M_HeroRuneGlow", (0.28, 0.82, 1.0), 0.0, 0.2, emission=(0.25, 0.80, 1.0), emission_strength=8.0)

    # Torso & Leather Chapan Tunic (Z = 0.72 to 1.44)
    loft_ellipses("Hero_Chapan", [
        (0, 0.0, 0.74, 0.23, 0.15),   # Flared tunic hem
        (0, 0.0, 0.92, 0.17, 0.12),   # Waist
        (0, 0.0, 1.12, 0.19, 0.13),   # Lower chest
        (0, 0.0, 1.32, 0.23, 0.145),  # Upper chest
        (0, 0.0, 1.44, 0.16, 0.11),   # Shoulders
    ], 24, m_chapan, col)

    # Gold embroidered trim at tunic hem & belt sash
    loft_ellipses("Hero_ChapanHemTrim", [
        (0, 0.0, 0.735, 0.236, 0.155),
        (0, 0.0, 0.765, 0.225, 0.148),
    ], 24, m_gold, col)
    loft_ellipses("Hero_BeltSash", [
        (0, 0.0, 0.91, 0.182, 0.130),
        (0, 0.0, 0.98, 0.180, 0.128),
    ], 24, m_boots, col)

    # Wolf-Fur Shoulder Mantle & Back Leather Long Coat
    add_fur_mantle("Hero_FurMantle", 1.41, 0.21, 0.15, 0.075, m_fur, col)
    add_cloak("Hero_BackCoat", 1.40, 0.34, 0.25, 0.38, 0.14, m_chapan, col, tattered=True)

    # Neck & Head (Z = 1.43 to 1.82)
    loft_ellipses("Hero_Neck", [
        (0, 0.0, 1.42, 0.068, 0.068),
        (0, 0.0, 1.54, 0.060, 0.062),
    ], 16, m_skin, col)
    loft_ellipses("Hero_Head", [
        (0, -0.01, 1.53, 0.062, 0.072),
        (0, -0.015, 1.61, 0.088, 0.105),
        (0, -0.005, 1.71, 0.092, 0.112),
        (0, 0.0, 1.79, 0.065, 0.078),
        (0, 0.0, 1.82, 0.015, 0.015),
    ], 20, m_skin, col)

    # Windswept Dark Steppe Hair Cap + Locks
    bm_hair = bmesh.new()
    bmesh.ops.create_icosphere(bm_hair, subdivisions=2, radius=0.112, matrix=Matrix.Translation((0, 0.015, 1.71)) @ Matrix.Diagonal((1.05, 1.12, 1.10, 1.0)))
    # Add layered locks framing sides & back of neck
    for i in range(12):
        ang = math.radians(-160 + i * (320 / 11))
        if abs(ang) < math.radians(48):  # Keep face clear (-Y is -90 deg)
            pass
        # Place hair strands mostly around back (+Y) and sides (+/-X)
        a_world = math.radians(-15 + i * (210 / 11))
        r = 0.102
        vx, vy = r * math.cos(a_world), r * math.sin(a_world)
        bmesh.ops.create_cone(
            bm_hair, cap_ends=True, cap_tris=False, segments=6,
            radius1=0.028, radius2=0.006, depth=0.22,
            matrix=Matrix.Translation((vx, vy, 1.58)) @ Matrix.Rotation(math.radians(180), 4, 'X')
        )
    create_obj("Hero_Hair", bm_hair, m_hair, col)

    # Arms (A-pose) + Forearm Bandage Wraps + Glowing Cyan Runes + Fists
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        # Upper sleeve
        loft_limb(f"Hero_UpperArm_{side}", [
            ((0.20 * sgn, 0.0, 1.38), 0.078, 0.078),
            ((0.36 * sgn, 0.0, 1.22), 0.066, 0.066),
            ((0.44 * sgn, 0.0, 1.14), 0.056, 0.056),
        ], 16, m_chapan, col)
        # Forearm bandage wrap
        loft_limb(f"Hero_ForearmWrap_{side}", [
            ((0.44 * sgn, 0.0, 1.14), 0.054, 0.054),
            ((0.55 * sgn, 0.0, 1.02), 0.046, 0.046),
            ((0.63 * sgn, 0.0, 0.93), 0.040, 0.040),
        ], 16, m_wraps, col)
        # Glowing cyan rune band on forearm
        loft_limb(f"Hero_ForearmRune_{side}", [
            ((0.51 * sgn, 0.0, 1.065), 0.050, 0.050),
            ((0.55 * sgn, 0.0, 1.020), 0.048, 0.048),
        ], 14, m_glow, col)
        # Hand / fist
        bm_h = bmesh.new()
        bmesh.ops.create_icosphere(bm_h, subdivisions=2, radius=0.048, matrix=Matrix.Translation((0.67 * sgn, -0.01, 0.89)) @ Matrix.Diagonal((0.95, 0.85, 1.15, 1.0)))
        create_obj(f"Hero_Hand_{side}", bm_h, m_skin, col)

    # Legs (Trousers + Tall Leather Boots)
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        # Thigh / Trousers
        loft_limb(f"Hero_Thigh_{side}", [
            ((0.11 * sgn, 0.0, 0.90), 0.102, 0.098),
            ((0.125 * sgn, 0.0, 0.68), 0.085, 0.085),
            ((0.135 * sgn, 0.0, 0.48), 0.072, 0.072),
        ], 16, m_pants, col)
        # Tall Boots (Z = 0.04 to 0.48)
        loft_limb(f"Hero_Boot_{side}", [
            ((0.135 * sgn, 0.0, 0.49), 0.076, 0.076),
            ((0.140 * sgn, 0.0, 0.28), 0.064, 0.066),
            ((0.145 * sgn, 0.0, 0.07), 0.055, 0.058),
        ], 16, m_boots, col)
        # Boot foot
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((0.145 * sgn, -0.055, 0.045)) @ Matrix.Diagonal((0.105, 0.24, 0.09, 1.0)))
        create_obj(f"Hero_Foot_{side}", bm_f, m_boots, col)

    # Hip Leather Satchel on Left hip
    bm_sat = bmesh.new()
    bmesh.ops.create_cube(bm_sat, size=1.0, matrix=Matrix.Translation((0.23, 0.02, 0.84)) @ Matrix.Diagonal((0.08, 0.16, 0.18, 1.0)))
    create_obj("Hero_Satchel", bm_sat, m_boots, col)

    # Create UE5 humanoid rig
    rig = create_humanoid_rig("Hero", H, col)
    for obj in col.objects:
        if obj.type == 'MESH':
            obj.parent = rig

    return col


def build_darkkhan_boss():
    """Build Darkkhan Boss (01_darkkhan_boss.jpg) - 2.08m imposing armored warlord, A-pose."""
    col = bpy.data.collections.new("SK_DarkkhanBoss")
    bpy.context.scene.collection.children.link(col)
    H = 2.08

    m_armor = make_mat("M_BossDarkArmor", (0.042, 0.046, 0.054), 0.88, 0.36, 35, 0.16)
    m_gold = make_mat("M_BossAntiqueGold", (0.58, 0.42, 0.15), 0.92, 0.28, 35, 0.10)
    m_mask = make_mat("M_BossSilverMask", (0.38, 0.40, 0.44), 0.94, 0.24, 45, 0.08)
    m_fur = make_mat("M_BossDarkFur", (0.032, 0.030, 0.032), 0.0, 0.92, 110, 0.32)
    m_cloak = make_mat("M_BossTatteredCloak", (0.038, 0.040, 0.045), 0.0, 0.84, 60, 0.18)
    m_plume = make_mat("M_BossHorsePlume", (0.045, 0.020, 0.018), 0.0, 0.80, 95, 0.22)

    # Heavy Armored Cuirass & Lamellar Skirt (Z = 0.72 to 1.62)
    loft_ellipses("Boss_Cuirass", [
        (0, 0.0, 1.04, 0.21, 0.16),
        (0, 0.0, 1.24, 0.25, 0.18),
        (0, 0.0, 1.46, 0.31, 0.20),
        (0, 0.0, 1.60, 0.22, 0.15),
    ], 24, m_armor, col)

    # Gold-trimmed belt + large round central buckle
    loft_ellipses("Boss_Belt", [
        (0, 0.0, 1.03, 0.225, 0.172),
        (0, 0.0, 1.12, 0.225, 0.172),
    ], 24, m_gold, col)
    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.055, matrix=Matrix.Translation((0, -0.175, 1.075)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    create_obj("Boss_BeltBuckle", bm_b, m_gold, col)

    # Circular gold chest brooches
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=0.042, matrix=Matrix.Translation((0.15 * sgn, -0.185, 1.49)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
        create_obj(f"Boss_ChestBrooch_{side}", bm_c, m_gold, col)

    # Lamellar Armor Tasset Skirt (front + side plates)
    loft_ellipses("Boss_TassetSkirt", [
        (0, 0.0, 0.68, 0.28, 0.19),
        (0, 0.0, 0.88, 0.24, 0.17),
        (0, 0.0, 1.04, 0.22, 0.165),
    ], 16, m_armor, col)
    loft_ellipses("Boss_TassetGoldHem", [
        (0, 0.0, 0.675, 0.286, 0.195),
        (0, 0.0, 0.71, 0.278, 0.190),
    ], 16, m_gold, col)

    # Heavy Dark Fur Mantle + Massive Tattered Cloak
    add_fur_mantle("Boss_FurMantle", 1.59, 0.28, 0.19, 0.095, m_fur, col)
    add_cloak("Boss_TatteredCloak", 1.58, 0.28, 0.36, 0.62, 0.19, m_cloak, col, tattered=True)

    # Pointed Steppe Helmet + Metallic Face-Mask (Личина) + Flowing Horsehair Plume
    loft_ellipses("Boss_HelmetMask", [
        (0, -0.01, 1.66, 0.088, 0.100),
        (0, -0.015, 1.76, 0.105, 0.118),
        (0, 0.0, 1.88, 0.108, 0.120),
        (0, 0.0, 1.98, 0.068, 0.075),
        (0, 0.0, 2.07, 0.012, 0.012),
    ], 22, m_mask, col)
    # Gold helmet brow band
    loft_ellipses("Boss_HelmetBand", [
        (0, 0.0, 1.855, 0.114, 0.125),
        (0, 0.0, 1.885, 0.114, 0.125),
    ], 22, m_gold, col)
    # Flowing dark horsehair plume from helmet finial
    loft_limb("Boss_HelmetPlume", [
        ((0.0, 0.0, 2.06), 0.022, 0.022),
        ((0.05, 0.06, 2.13), 0.042, 0.036),
        ((0.18, 0.14, 2.10), 0.038, 0.028),
        ((0.34, 0.20, 1.98), 0.022, 0.016),
        ((0.46, 0.24, 1.88), 0.006, 0.006),
    ], 12, m_plume, col)

    # Heavy Pauldrons + Armored Arms + Gauntlets
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        # Layered shoulder pauldron
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=0.14, matrix=Matrix.Translation((0.30 * sgn, 0.0, 1.53)) @ Matrix.Diagonal((1.15, 0.95, 0.85, 1.0)))
        create_obj(f"Boss_Pauldron_{side}", bm_p, m_gold, col)
        # Upper arm
        loft_limb(f"Boss_UpperArm_{side}", [
            ((0.27 * sgn, 0.0, 1.52), 0.095, 0.095),
            ((0.44 * sgn, 0.0, 1.34), 0.082, 0.082),
            ((0.52 * sgn, 0.0, 1.25), 0.072, 0.072),
        ], 16, m_armor, col)
        # Vambrace / Gauntlet with gold trim
        loft_limb(f"Boss_Gauntlet_{side}", [
            ((0.52 * sgn, 0.0, 1.25), 0.075, 0.075),
            ((0.64 * sgn, 0.0, 1.12), 0.064, 0.064),
            ((0.72 * sgn, 0.0, 1.02), 0.056, 0.056),
        ], 16, m_gold, col)
        bm_h = bmesh.new()
        bmesh.ops.create_icosphere(bm_h, subdivisions=2, radius=0.058, matrix=Matrix.Translation((0.76 * sgn, -0.01, 0.98)) @ Matrix.Diagonal((0.95, 0.85, 1.15, 1.0)))
        create_obj(f"Boss_Hand_{side}", bm_h, m_armor, col)

    # Armored Legs & Greaves
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        loft_limb(f"Boss_Thigh_{side}", [
            ((0.14 * sgn, 0.0, 1.00), 0.125, 0.120),
            ((0.155 * sgn, 0.0, 0.74), 0.105, 0.105),
            ((0.165 * sgn, 0.0, 0.54), 0.088, 0.088),
        ], 16, m_armor, col)
        loft_limb(f"Boss_Greave_{side}", [
            ((0.165 * sgn, 0.0, 0.55), 0.092, 0.092),
            ((0.170 * sgn, 0.0, 0.30), 0.078, 0.080),
            ((0.175 * sgn, 0.0, 0.08), 0.068, 0.070),
        ], 16, m_gold, col)
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((0.175 * sgn, -0.065, 0.055)) @ Matrix.Diagonal((0.125, 0.28, 0.11, 1.0)))
        create_obj(f"Boss_Boot_{side}", bm_f, m_armor, col)

    rig = create_humanoid_rig("Darkkhan", H, col)
    for obj in col.objects:
        if obj.type == 'MESH':
            obj.parent = rig

    return col


def export_char_collection(col, stem):
    bpy.ops.object.select_all(action='DESELECT')
    for o in col.objects:
        o.select_set(True)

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


def render_both(hero_col, boss_col):
    # Offset them side-by-side ONLY AFTER export so each exported FBX is centered at (0,0,0)
    for o in hero_col.objects:
        if o.parent is None:
            o.location.x -= 0.72
    for o in boss_col.objects:
        if o.parent is None:
            o.location.x += 0.72

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100

    world = bpy.data.worlds.new("CharWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.02, 0.022, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.35

    def add_light(name, loc, rot_deg, energy, color, size=2.4):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("Key", (2.2, -3.2, 2.4), (58, 0, 36), 650.0, (1.0, 0.92, 0.84), 2.5)
    add_light("Rim", (-2.0, 2.5, 2.2), (65, 0, -140), 500.0, (0.55, 0.80, 1.0), 2.5)
    add_light("Fill", (-2.2, -2.5, 1.2), (82, 0, -40), 220.0, (0.85, 0.88, 0.95), 2.8)

    cam_d = bpy.data.cameras.new("CharCam")
    cam_d.lens = 48.0
    cam_o = bpy.data.objects.new("CharCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = (0.0, -4.25, 1.18)
    cam_o.rotation_euler = (Vector((0.0, 0.0, 1.05)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def main():
    # 1. Build & Save Hero standalone .blend + exports
    clear_scene()
    hero_col = build_steppe_hero()
    export_char_collection(hero_col, "SK_SteppeHero")
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    # 2. Build & Save Boss standalone .blend + exports
    clear_scene()
    boss_col = build_darkkhan_boss()
    export_char_collection(boss_col, "SK_DarkkhanBoss")
    bpy.ops.wm.save_as_mainfile(filepath=BOSS_BLEND)

    # 3. Build both together for side-by-side showcase render
    clear_scene()
    h_col = build_steppe_hero()
    b_col = build_darkkhan_boss()
    render_both(h_col, b_col)
    print("SUCCESS: Built Hero & Darkkhan Boss ->", HERO_BLEND, BOSS_BLEND, RENDER_OUT)


if __name__ == "__main__":
    main()
