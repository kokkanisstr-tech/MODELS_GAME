import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

# ==============================================================================
# Kazakh Steppe Weapons Arsenal - Extras & Shield Upgrade
#   - SM_SteppeSaberScabbard (curved leather scabbard + silver/iron locket, band, chape)
#   - SM_SteppeDaggerSheath  (tapered leather sheath + iron collars & tip)
#   - SM_RunicClothWrap      (rolled + draped linen bandage with Orkhon Turkic runes)
#   - SM_SteppeShield        (upgraded with raised steppe ornamental border motifs)
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
BLEND_OUT = os.path.join(REPO_ROOT, "weapons", "weapons_extras.blend")
EXPORT_DIR = os.path.join(REPO_ROOT, "exports")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "weapons_extras_preview.png")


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


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.5, noise_scale=40.0, bump_strength=0.14, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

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
    set_smooth_angle(obj, 34.0)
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


def export_collection(col, stem):
    bpy.ops.object.select_all(action='DESELECT')
    for o in col.objects:
        if o.type == 'MESH':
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
        path_mode='COPY',
        embed_textures=True,
    )
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(EXPORT_DIR, f"{stem}.glb"),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )


def build_saber_scabbard(mats):
    """Curved leather scabbard matching SM_SteppeSaber (Z = 0.08 to 0.89)."""
    col = bpy.data.collections.new("SM_SteppeSaberScabbard")
    bpy.context.scene.collection.children.link(col)

    def build_curved_tube(name, t0, t1, steps, w_scale, th_scale, mat):
        bm = bmesh.new()
        segs = 14
        prev = None
        for i in range(steps + 1):
            t = t0 + (t1 - t0) * (i / steps)
            z = 0.08 + t * 0.80
            cx = 0.068 * (t ** 2.2)
            rx = (0.023 * (1.0 - 0.25 * t)) * w_scale
            ry = (0.011 * (1.0 - 0.25 * t)) * th_scale
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((cx + rx * math.cos(a), ry * math.sin(a), z)))
            if prev is not None:
                for s in range(segs):
                    sn = (s + 1) % segs
                    bm.faces.new((prev[s], prev[sn], ring[sn], ring[s]))
            else:
                bm.faces.new(tuple(reversed(ring)))
            prev = ring
        bm.faces.new(tuple(prev))
        return create_obj(name, bm, mat, col)

    # Main worn leather sheath
    build_curved_tube("Scabbard_LeatherBody", 0.0, 1.0, 26, 1.0, 1.0, mats["dark_leather"])
    # Silver/Iron locket (top mouth collar)
    build_curved_tube("Scabbard_Locket", 0.0, 0.13, 6, 1.12, 1.18, mats["steel"])
    # Mid suspension band
    build_curved_tube("Scabbard_MidBand", 0.36, 0.44, 5, 1.14, 1.22, mats["steel"])
    # Lower chape tip
    build_curved_tube("Scabbard_Chape", 0.84, 1.01, 6, 1.10, 1.15, mats["steel"])

    # Two suspension rings on spine side (-X)
    for idx, t_ring in enumerate([0.11, 0.40]):
        z = 0.08 + t_ring * 0.80
        cx = 0.068 * (t_ring ** 2.2) - 0.028
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.011, minor_radius=0.0025,
            location=(cx, 0.0, z), rotation=(math.radians(90), 0.0, 0.0)
        )
        r_obj = bpy.context.active_object
        r_obj.name = f"Scabbard_Ring_{idx}"
        r_obj.data.materials.append(mats["steel"])
        set_smooth_angle(r_obj, 35.0)
        for c in list(r_obj.users_collection):
            c.objects.unlink(r_obj)
        col.objects.link(r_obj)

    export_collection(col, "SM_SteppeSaberScabbard")
    return col


def build_dagger_sheath(mats):
    """Tapered leather sheath matching SM_SteppeDagger (Z = 0.05 to 0.30)."""
    col = bpy.data.collections.new("SM_SteppeDaggerSheath")
    bpy.context.scene.collection.children.link(col)

    def oval_loft(name, z_r_list, mat):
        bm = bmesh.new()
        segs = 14
        rings = []
        for z, rx, ry in z_r_list:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((rx * math.cos(a), ry * math.sin(a), z)))
            rings.append(ring)
        for k in range(len(rings) - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((rings[k][s], rings[k][sn], rings[k + 1][sn], rings[k + 1][s]))
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))
        return create_obj(name, bm, mat, col)

    oval_loft("DaggerSheath_Leather", [
        (0.055, 0.024, 0.011),
        (0.14, 0.021, 0.010),
        (0.24, 0.014, 0.008),
        (0.295, 0.005, 0.004),
    ], mats["dark_leather"])

    oval_loft("DaggerSheath_TopBand", [
        (0.054, 0.0265, 0.013),
        (0.088, 0.0255, 0.0125),
    ], mats["dark_iron"])

    oval_loft("DaggerSheath_MidBand", [
        (0.135, 0.0235, 0.012),
        (0.158, 0.0225, 0.0115),
    ], mats["dark_iron"])

    oval_loft("DaggerSheath_Tip", [
        (0.255, 0.014, 0.0085),
        (0.305, 0.003, 0.003),
    ], mats["steel"])

    export_collection(col, "SM_SteppeDaggerSheath")
    return col


def build_runic_cloth_wrap(mats):
    """Rolled & draped linen cloth wrap with embossed Orkhon Turkic runes."""
    col = bpy.data.collections.new("SM_RunicClothWrap")
    bpy.context.scene.collection.children.link(col)

    # 1. Rolled spiral cylinder on left end
    bm_roll = bmesh.new()
    turns = 3.2
    pts = 60
    width = 0.068
    prev_t, prev_b = None, None
    for i in range(pts):
        u = i / (pts - 1)
        ang = u * turns * 2.0 * math.pi
        rad = 0.014 + 0.032 * u
        x = -0.34 + rad * math.cos(ang)
        y = rad * math.sin(ang)
        vt = bm_roll.verts.new((x, y, width * 0.5))
        vb = bm_roll.verts.new((x, y, -width * 0.5))
        if prev_t is not None:
            bm_roll.faces.new((prev_b, vb, vt, prev_t))
        prev_t, prev_b = vt, vb
    roll_obj = create_obj("RunicWrap_Roll", bm_roll, mats["linen"], col)
    sol = roll_obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.003
    bpy.context.view_layer.objects.active = roll_obj
    bpy.ops.object.modifier_apply(modifier="Solidify")

    # 2. Flowing unrolled cloth ribbon extending to +X
    bm_rib = bmesh.new()
    steps = 36
    prev_t, prev_b = None, None
    ribbon_pts = []
    for i in range(steps):
        t = i / (steps - 1)
        x = -0.30 + t * 0.68
        y = 0.045 * math.sin(t * math.pi * 2.2) - 0.02 * t
        z_wave = 0.010 * math.sin(t * math.pi * 4.0)
        ribbon_pts.append((x, y, z_wave))
        vt = bm_rib.verts.new((x, y, z_wave + width * 0.5))
        vb = bm_rib.verts.new((x, y, z_wave - width * 0.5))
        if prev_t is not None:
            bm_rib.faces.new((prev_b, vb, vt, prev_t))
        prev_t, prev_b = vt, vb
    rib_obj = create_obj("RunicWrap_Ribbon", bm_rib, mats["linen"], col)
    sol2 = rib_obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol2.thickness = 0.003
    bpy.context.view_layer.objects.active = rib_obj
    bpy.ops.object.modifier_apply(modifier="Solidify")

    # 3. Embossed glowing/inked Orkhon Turkic rune glyphs along the front face of the ribbon
    bm_runes = bmesh.new()
    for idx in range(1, steps - 2, 2):
        x, y, zw = ribbon_pts[idx]
        # Vertical rune stem
        bmesh.ops.create_cube(
            bm_runes, size=1.0,
            matrix=Matrix.Translation((x, y - 0.004, zw)) @ Matrix.Diagonal((0.0035, 0.003, 0.036, 1.0))
        )
        # Diagonal stroke variation
        rot_y = math.radians(38 if idx % 4 == 1 else -38)
        bmesh.ops.create_cube(
            bm_runes, size=1.0,
            matrix=Matrix.Translation((x + 0.005, y - 0.004, zw + 0.006)) @ Matrix.Rotation(rot_y, 4, 'Y') @ Matrix.Diagonal((0.003, 0.003, 0.022, 1.0))
        )
    create_obj("RunicWrap_Runes", bm_runes, mats["rune_ink"], col)

    export_collection(col, "SM_RunicClothWrap")
    return col


def build_upgraded_shield(mats):
    """Upgraded SM_SteppeShield with embossed nomadic scrollwork border ring."""
    col = bpy.data.collections.new("SM_SteppeShield")
    bpy.context.scene.collection.children.link(col)

    R = 0.34
    body_prof = [
        (0.0, 0.075), (0.08, 0.072), (0.18, 0.058), (0.28, 0.032), (R, 0.006),
        (R, -0.012), (0.28, 0.014), (0.18, 0.038), (0.08, 0.052), (0.0, 0.055),
    ]
    body = lathe("Shield_Body", body_prof, 40, mats["worn_leather"], col)

    rim_prof = [
        (R - 0.022, 0.016), (R + 0.008, 0.008), (R + 0.008, -0.014), (R - 0.022, -0.006),
    ]
    rim = lathe("Shield_Rim", rim_prof, 40, mats["dark_iron"], col)

    boss_prof = [
        (0.0, 0.148), (0.035, 0.142), (0.068, 0.118), (0.088, 0.080),
        (0.116, 0.072), (0.116, 0.062), (0.0, 0.062),
    ]
    boss = lathe("Shield_Boss", boss_prof, 28, mats["steel"], col)

    # Raised steppe geometric ornament ring (8 symmetric Kazakh horn motifs around the shield face!)
    bm_orn = bmesh.new()
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        # Diamond-horn motif at radius 0.215
        r_mid = 0.215
        z_surf = 0.048
        # Radial diamond
        m = (
            Matrix.Translation((r_mid * math.cos(ang), r_mid * math.sin(ang), z_surf))
            @ Matrix.Rotation(ang, 4, 'Z')
            @ Matrix.Rotation(math.radians(12), 4, 'Y')
        )
        bmesh.ops.create_cube(bm_orn, size=1.0, matrix=m @ Matrix.Diagonal((0.065, 0.014, 0.008, 1.0)))
        # Two curved horn wings flanking each motif
        for sgn in (-1.0, 1.0):
            a2 = ang + sgn * 0.17
            m2 = (
                Matrix.Translation(((r_mid + 0.025) * math.cos(a2), (r_mid + 0.025) * math.sin(a2), z_surf - 0.005))
                @ Matrix.Rotation(a2 + sgn * 0.55, 4, 'Z')
                @ Matrix.Rotation(math.radians(14), 4, 'Y')
            )
            bmesh.ops.create_cube(bm_orn, size=1.0, matrix=m2 @ Matrix.Diagonal((0.052, 0.011, 0.007, 1.0)))
    orn = create_obj("Shield_SteppeOrnament", bm_orn, mats["dark_iron"], col)

    # Rivets
    bm_r = bmesh.new()
    for i in range(20):
        a = 2.0 * math.pi * i / 20.0
        bmesh.ops.create_icosphere(
            bm_r, subdivisions=1, radius=0.007,
            matrix=Matrix.Translation(((R - 0.010) * math.cos(a), (R - 0.010) * math.sin(a), 0.015))
        )
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        bmesh.ops.create_icosphere(
            bm_r, subdivisions=1, radius=0.006,
            matrix=Matrix.Translation((0.102 * math.cos(a), 0.102 * math.sin(a), 0.074))
        )
    rivets = create_obj("Shield_Rivets", bm_r, mats["antique_gold"], col)

    # Back handle
    bm_h = bmesh.new()
    bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.020)) @ Matrix.Diagonal((0.18, 0.022, 0.018, 1.0)))
    handle = create_obj("Shield_BackHandle", bm_h, mats["dark_leather"], col)

    for o in [body, rim, boss, orn, rivets, handle]:
        o.rotation_euler = (math.radians(90), 0.0, 0.0)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(rotation=True)

    export_collection(col, "SM_SteppeShield")
    return col


def render_showcase(cols):
    offsets = {
        "SM_SteppeSaberScabbard": Vector((-0.68, 0.0, -0.35)),
        "SM_SteppeShield": Vector((0.0, 0.0, 0.12)),
        "SM_SteppeDaggerSheath": Vector((0.56, 0.0, -0.05)),
        "SM_RunicClothWrap": Vector((0.0, -0.05, -0.45)),
    }
    for col in cols:
        if col.name in offsets:
            for o in col.objects:
                o.location += offsets[col.name]

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000

    world = bpy.data.worlds.new("ExtrasWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.018, 0.020, 0.026, 1.0)
        bg.inputs["Strength"].default_value = 0.75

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

    add_light("Key", (1.6, -2.5, 1.6), (58, 0, 32), 460.0, (1.0, 0.92, 0.84), 2.2)
    add_light("Rim", (-1.8, 1.8, 1.4), (68, 0, -135), 320.0, (0.60, 0.82, 1.0), 2.0)
    add_light("Fill", (-1.5, -2.2, 0.2), (88, 0, -35), 140.0, (0.85, 0.88, 0.95), 2.5)

    cam_d = bpy.data.cameras.new("ExtrasCam")
    cam_d.lens = 45.0
    cam_o = bpy.data.objects.new("ExtrasCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = (0.0, -2.55, 0.02)
    cam_o.rotation_euler = (Vector((0.0, 0.0, -0.02)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_o

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def main():
    clear_scene()
    mats = {
        "steel": make_pbr_mat("M_ForgedSteel", (0.28, 0.30, 0.33), 0.92, 0.30, 40, 0.12),
        "dark_iron": make_pbr_mat("M_DarkIron", (0.042, 0.046, 0.052), 0.88, 0.42, 35, 0.16),
        "antique_gold": make_pbr_mat("M_BronzeGold", (0.48, 0.34, 0.12), 0.90, 0.34, 35, 0.08),
        "dark_leather": make_pbr_mat("M_DarkLeather", (0.032, 0.020, 0.014), 0.0, 0.70, 70, 0.20),
        "worn_leather": make_pbr_mat("M_WornLeather", (0.068, 0.042, 0.024), 0.0, 0.74, 55, 0.24),
        "linen": make_pbr_mat("M_WeatheredLinen", (0.20, 0.17, 0.13), 0.0, 0.88, 95, 0.22),
        "rune_ink": make_pbr_mat("M_RunicInk", (0.03, 0.05, 0.07), 0.1, 0.45, 50, 0.05, emission=(0.18, 0.68, 0.95), emission_strength=3.5),
    }

    c_scab = build_saber_scabbard(mats)
    c_sheath = build_dagger_sheath(mats)
    c_wrap = build_runic_cloth_wrap(mats)
    c_shield = build_upgraded_shield(mats)

    render_showcase([c_scab, c_sheath, c_wrap, c_shield])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SUCCESS: Built Weapons Extras & Shield Upgrade ->", BLEND_OUT, RENDER_OUT)


if __name__ == "__main__":
    main()
