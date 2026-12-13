import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# Wrath of Tengri (Тәңірдің қаһары) - UE5 Game-Ready 3D Asset Builder
# Target: Blender 5.2 -> UE5 FBX & GLB
# Scale: 1 Blender unit = 1 meter (UE5 imports 1m = 100cm cleanly)
# Pivot: (0, 0, 0) at upper hand grip center, Z-up
# ==============================================================================

REPO_ROOT = r"D:\MODELS_GAME"
BLEND_OUT = os.path.join(REPO_ROOT, "weapons", "wrath_of_tengri.blend")
FBX_OUT = os.path.join(REPO_ROOT, "exports", "SM_WrathOfTengri.fbx")
GLB_OUT = os.path.join(REPO_ROOT, "exports", "SM_WrathOfTengri.glb")
RENDER_OUT = os.path.join(REPO_ROOT, "renders", "wrath_of_tengri_preview.png")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth_with_sharp_edges(obj, angle_deg=35.0):
    mesh = obj.data
    if not isinstance(mesh, bpy.types.Mesh):
        return
    for poly in mesh.polygons:
        poly.use_smooth = True
    # Add WeightedNormal or EdgeSplit only if needed; in Blender 4.1+/5.x smooth by angle modifier works cleanly
    try:
        mod = obj.modifiers.new(name="SmoothByAngle", type='NODES')
        # Fallback: just use bmesh sharp edge marking if node group isn't linked
        obj.modifiers.remove(mod)
    except Exception:
        pass
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) > thresh:
                e.smooth = False
            else:
                e.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def make_material_dark_iron():
    mat = bpy.data.materials.new("M_DarkForgedIron")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.052, 0.062, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.38

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.28, 0.28, 0.28, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.52, 0.52, 0.52, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_material_antique_gold():
    mat = bpy.data.materials.new("M_AntiqueGold")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.46, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.30

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 35.0
    noise.inputs["Detail"].default_value = 6.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (0.22, 0.22, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.003

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_material_cracked_iron_core():
    """Dark forged iron with subtle glowing cyan lightning cracks (Voronoi Distance to Edge)."""
    mat = bpy.data.materials.new("M_CrackedTengriIron")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.032, 0.038, 0.048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.42

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 6.0

    # Distort coordinates for jagged lightning cracks
    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = 'VECTOR'
    mix_vec.inputs["Factor"].default_value = 0.22

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 14.0

    # Thin glowing crack mask
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.18, 0.72, 1.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.055
    ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], mix_vec.inputs["A"])
    nt.links.new(noise.outputs["Color"], mix_vec.inputs["B"])
    nt.links.new(mix_vec.outputs["Result"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.5

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_material_tengri_glow():
    mat = bpy.data.materials.new("M_TengriGlowCyan")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.35, 0.88, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.28, 0.82, 1.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 9.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_material_leather():
    mat = bpy.data.materials.new("M_WrappedLeather")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.075, 0.048, 0.036, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 90.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_material_crimson_banner():
    mat = bpy.data.materials.new("M_CrimsonBanner")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.24, 0.035, 0.035, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.85

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 45.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_mesh_object(name, bm, mat, collection):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    set_smooth_with_sharp_edges(obj, 32.0)
    return obj


def build_lathe_profile(name, profile_rz, segments, mat, collection, z_offset=0.0):
    """Build a closed revolved mesh from a list of (radius, z) tuples."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r < 1e-5:
            v = bm.verts.new((0.0, 0.0, z + z_offset))
            rings.append([v])
        else:
            ring = []
            for i in range(segments):
                ang = (2.0 * math.pi * i) / segments
                v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z + z_offset))
                ring.append(v)
            rings.append(ring)

    for idx in range(len(rings) - 1):
        r1 = rings[idx]
        r2 = rings[idx + 1]
        if len(r1) == 1 and len(r2) > 1:
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((r1[0], r2[j], r2[i]))
        elif len(r1) > 1 and len(r2) == 1:
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((r1[i], r1[j], r2[0]))
        elif len(r1) > 1 and len(r2) > 1:
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((r1[i], r1[j], r2[j], r2[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat, collection)


def build_flange(name, angle_rad, mat_iron, mat_gold, collection):
    """Build one sculpted steppe-gothic mace flange with beveled gold outer rim."""
    # Profile in (radial_x, z) plane, extruded in thickness y with taper
    # Head runs from Z=0.52 to Z=0.88
    outer_pts = [
        (0.052, 0.525),
        (0.078, 0.542),
        (0.102, 0.570),
        (0.122, 0.608),
        (0.138, 0.652),
        (0.156, 0.695),  # Main sweeping shoulder horn
        (0.146, 0.728),
        (0.130, 0.758),  # Curved notch
        (0.142, 0.798),  # Upper crown barb
        (0.124, 0.828),
        (0.095, 0.852),
        (0.064, 0.866),
        (0.044, 0.870),
    ]
    inner_pts = [
        (0.040, 0.525),
        (0.042, 0.870),
    ]

    bm = bmesh.new()
    # Build main dark iron flange blade with tapered cross-section (thick at base, sharp at outer edge)
    rings_front = []
    rings_back = []
    rings_outer = []
    for rx, rz in outer_pts:
        # Outer sharp ridge
        vo = bm.verts.new((rx, 0.0, rz))
        # Mid-body thick flanks (inset radially)
        mx = max(0.036, rx - 0.022)
        vf = bm.verts.new((mx, 0.015, rz))
        vb = bm.verts.new((mx, -0.015, rz))
        rings_outer.append(vo)
        rings_front.append(vf)
        rings_back.append(vb)

    # Inner spine
    inner_f = []
    inner_b = []
    for idx, (rx, rz) in enumerate(outer_pts):
        ix = 0.034
        vf = bm.verts.new((ix, 0.017, rz))
        vb = bm.verts.new((ix, -0.017, rz))
        inner_f.append(vf)
        inner_b.append(vb)

    n = len(outer_pts)
    for i in range(n - 1):
        # Outer bevel front & back
        bm.faces.new((rings_front[i], rings_outer[i], rings_outer[i + 1], rings_front[i + 1]))
        bm.faces.new((rings_outer[i], rings_back[i], rings_back[i + 1], rings_outer[i + 1]))
        # Side flats front & back
        bm.faces.new((inner_f[i], rings_front[i], rings_front[i + 1], inner_f[i + 1]))
        bm.faces.new((rings_back[i], inner_b[i], inner_b[i + 1], rings_back[i + 1]))
        # Inner cap
        bm.faces.new((inner_b[i], inner_f[i], inner_f[i + 1], inner_b[i + 1]))

    # Bottom & top end caps
    bm.faces.new((inner_b[0], rings_back[0], rings_outer[0], rings_front[0], inner_f[0]))
    bm.faces.new((inner_f[-1], rings_front[-1], rings_outer[-1], rings_back[-1], inner_b[-1]))

    rot_mat = Matrix.Rotation(angle_rad, 4, 'Z')
    bmesh.ops.transform(bm, matrix=rot_mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    iron_obj = create_mesh_object(name + "_Iron", bm, mat_iron, collection)

    # Gold outer trim rib hugging the flange edge
    bm_g = bmesh.new()
    prev_ring = None
    for idx, (rx, rz) in enumerate(outer_pts):
        # Create small diamond profile along the outer edge
        r_out = rx + 0.0055
        r_in = rx - 0.011
        w = 0.0075
        ring = [
            bm_g.verts.new((r_out, 0.0, rz)),
            bm_g.verts.new((r_in, w, rz)),
            bm_g.verts.new((r_in - 0.004, 0.0, rz)),
            bm_g.verts.new((r_in, -w, rz)),
        ]
        if prev_ring is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm_g.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
        prev_ring = ring

    bmesh.ops.transform(bm_g, matrix=rot_mat, verts=bm_g.verts)
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    gold_obj = create_mesh_object(name + "_GoldTrim", bm_g, mat_gold, collection)
    return iron_obj, gold_obj


def build_tamga_emblem(name, angle_rad, radius_x, z_center, mat_glow, mat_gold, collection):
    """Build the Darkkhan Tamga (crescent + Tengri 4-point star + vertical rune spear) on mace face."""
    objs = []
    rot = Matrix.Rotation(angle_rad, 4, 'Z')

    def add_bar(bm, p1, p2, half_w, depth):
        v1 = Vector(p1)
        v2 = Vector(p2)
        d = (v2 - v1).normalized()
        perp = Vector((0.0, -d.z, d.y)).normalized() * half_w
        pts = [
            v1 + perp, v1 - perp, v2 - perp, v2 + perp,
            v1 + perp + Vector((depth, 0, 0)),
            v1 - perp + Vector((depth, 0, 0)),
            v2 - perp + Vector((depth, 0, 0)),
            v2 + perp + Vector((depth, 0, 0)),
        ]
        vs = [bm.verts.new(p) for p in pts]
        bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
        bm.faces.new((vs[7], vs[6], vs[5], vs[4]))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vs[i], vs[j], vs[j + 4], vs[i + 4]))

    bm = bmesh.new()
    # Vertical spear spine
    add_bar(bm, (radius_x, 0.0, z_center - 0.052), (radius_x, 0.0, z_center + 0.032), 0.0032, 0.007)
    # Crossbars on lower spear (Билік symbol)
    add_bar(bm, (radius_x, -0.013, z_center - 0.022), (radius_x, 0.013, z_center - 0.022), 0.0024, 0.007)
    add_bar(bm, (radius_x, -0.009, z_center - 0.034), (radius_x, 0.009, z_center - 0.034), 0.0020, 0.007)
    # Crescent arc (Дала)
    arc_steps = 12
    arc_r = 0.024
    arc_cz = z_center + 0.012
    prev_p = None
    for i in range(arc_steps + 1):
        t = -math.pi * 0.88 + (math.pi * 0.76) * (i / arc_steps)
        py = arc_r * math.cos(t)
        pz = arc_cz + arc_r * math.sin(t)
        p = (radius_x, py, pz)
        if prev_p is not None:
            add_bar(bm, prev_p, p, 0.0030, 0.007)
        prev_p = p

    # 4-point Tengri Star above crescent (Тәңір)
    star_z = z_center + 0.026
    add_bar(bm, (radius_x, 0.0, star_z - 0.011), (radius_x, 0.0, star_z + 0.011), 0.0024, 0.0075)
    add_bar(bm, (radius_x, -0.010, star_z), (radius_x, 0.010, star_z), 0.0024, 0.0075)

    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objs.append(create_mesh_object(name + "_Glow", bm, mat_glow, collection))

    # Gold diamond frame around tamga
    bm_f = bmesh.new()
    frame_pts = [
        (radius_x - 0.001, 0.0, z_center + 0.072),
        (radius_x - 0.001, 0.034, z_center + 0.006),
        (radius_x - 0.001, 0.0, z_center - 0.064),
        (radius_x - 0.001, -0.034, z_center + 0.006),
    ]
    for i in range(4):
        add_bar(bm_f, frame_pts[i], frame_pts[(i + 1) % 4], 0.0038, 0.005)
    bmesh.ops.transform(bm_f, matrix=rot, verts=bm_f.verts)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    objs.append(create_mesh_object(name + "_Frame", bm_f, mat_gold, collection))
    return objs


def build_rune_ring(name, z_center, radius, mat_glow, collection):
    """Create 8 glowing Orkhon-style Turkic rune glyphs around the upper shaft collar."""
    bm = bmesh.new()
    num_runes = 8
    rune_h = 0.032

    def add_seg(p1, p2, half_w=0.0018, depth=0.0035):
        v1 = Vector(p1)
        v2 = Vector(p2)
        d = (v2 - v1).normalized()
        perp = Vector((0.0, -d.z, d.y)).normalized() * half_w
        pts = [
            v1 + perp, v1 - perp, v2 - perp, v2 + perp,
            v1 + perp + Vector((depth, 0, 0)),
            v1 - perp + Vector((depth, 0, 0)),
            v2 - perp + Vector((depth, 0, 0)),
            v2 + perp + Vector((depth, 0, 0)),
        ]
        vs = [bm.verts.new(p) for p in pts]
        bm.faces.new((vs[0], vs[1], vs[2], vs[3]))
        bm.faces.new((vs[7], vs[6], vs[5], vs[4]))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vs[i], vs[j], vs[j + 4], vs[i + 4]))

    for idx in range(num_runes):
        ang = (2.0 * math.pi * idx) / num_runes
        bm_local = bmesh.new()
        # Vertical stem + distinct diagonal strokes per glyph
        bm_s = bm  # draw in local coords then transform
        start_verts = len(bm.verts)
        add_seg((radius, 0.0, -rune_h * 0.5), (radius, 0.0, rune_h * 0.5))
        pattern = idx % 4
        if pattern == 0:
            add_seg((radius, 0.0, 0.002), (radius, 0.009, 0.013))
            add_seg((radius, 0.0, 0.002), (radius, -0.009, 0.013))
        elif pattern == 1:
            add_seg((radius, -0.008, 0.010), (radius, 0.008, -0.002))
            add_seg((radius, -0.008, -0.002), (radius, 0.008, -0.012))
        elif pattern == 2:
            add_seg((radius, 0.0, 0.014), (radius, 0.008, 0.004))
            add_seg((radius, 0.008, 0.004), (radius, 0.0, -0.006))
            add_seg((radius, 0.0, 0.014), (radius, -0.008, 0.004))
            add_seg((radius, -0.008, 0.004), (radius, 0.0, -0.006))
        else:
            add_seg((radius, -0.009, 0.006), (radius, 0.009, 0.006))
            add_seg((radius, 0.0, -0.003), (radius, 0.009, -0.012))

        new_verts = bm.verts[start_verts:]
        rot = Matrix.Translation((0.0, 0.0, z_center)) @ Matrix.Rotation(ang, 4, 'Z')
        bmesh.ops.transform(bm, matrix=rot, verts=new_verts)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_glow, collection)


def build_leather_wrap(name, z_start, z_end, radius, mat_leather, collection):
    """Build ribbed/criss-cross leather grip bands along the shaft."""
    bm = bmesh.new()
    rings = 22
    segs = 24
    dz = (z_end - z_start) / rings
    for r_idx in range(rings):
        z0 = z_start + r_idx * dz
        z1 = z0 + dz * 0.88
        r_mid = radius + 0.0032
        r_edge = radius + 0.0005
        ring_bot, ring_mid, ring_top = [], [], []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            # Subtle helical twist
            z_twist = 0.0035 * math.sin(ang * 2.0 + r_idx * 0.8)
            ring_bot.append(bm.verts.new((r_edge * math.cos(ang), r_edge * math.sin(ang), z0 + z_twist)))
            ring_mid.append(bm.verts.new((r_mid * math.cos(ang), r_mid * math.sin(ang), 0.5 * (z0 + z1) + z_twist)))
            ring_top.append(bm.verts.new((r_edge * math.cos(ang), r_edge * math.sin(ang), z1 + z_twist)))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_bot[s], ring_bot[sn], ring_mid[sn], ring_mid[s]))
            bm.faces.new((ring_mid[s], ring_mid[sn], ring_top[sn], ring_top[s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_object(name, bm, mat_leather, collection)


def build_tattered_banner(name, mat_crimson, mat_gold, collection):
    """Build the hanging tattered crimson cloth streamer near the upper collar."""
    bm = bmesh.new()
    rows = 14
    cols = 6
    z_top = 0.375
    length = 0.40
    base_x = 0.036

    grid = []
    for r in range(rows):
        t = r / (rows - 1)
        z = z_top - t * length
        width = 0.024 + 0.036 * math.sin(t * math.pi * 0.78)
        # Gentle organic drape & sway
        x_drape = base_x + 0.030 * t + 0.015 * math.sin(t * 4.2)
        row_v = []
        for c in range(cols):
            u = (c / (cols - 1)) - 0.5
            y = u * width * 2.0
            # Tattered bottom hem jaggedness
            z_jag = z
            if r >= rows - 2:
                z_jag -= 0.045 * abs(math.sin(c * 2.7 + 0.5)) * (1.0 if r == rows - 1 else 0.4)
            x_fold = x_drape + 0.008 * math.cos(u * math.pi * 3.0) * t
            row_v.append(bm.verts.new((x_fold, y, z_jag)))
        grid.append(row_v)

    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(name, bm, mat_crimson, collection)
    # Give cloth slight thickness so it renders double-sided cleanly in UE5
    sol = obj.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.0025
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Solidify")

    # Small gold mounting ring
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.011, minor_radius=0.0026,
        location=(base_x - 0.002, 0.0, z_top + 0.004),
        rotation=(0.0, math.radians(90), 0.0)
    )
    ring_obj = bpy.context.active_object
    ring_obj.name = name + "_MountRing"
    ring_obj.data.materials.append(mat_gold)
    set_smooth_with_sharp_edges(ring_obj, 35.0)
    # Move to collection
    for col in list(ring_obj.users_collection):
        col.objects.unlink(ring_obj)
    collection.objects.link(ring_obj)
    return obj, ring_obj


def build_pommel_flanges(name, mat_iron, mat_gold, collection):
    """6 mini fluted flanges on the counterweight pommel (Z = -0.34 to -0.22)."""
    objs = []
    pts = [
        (0.022, -0.225),
        (0.044, -0.255),
        (0.050, -0.285),
        (0.036, -0.320),
        (0.014, -0.345),
    ]
    for i in range(6):
        ang = (2.0 * math.pi * i) / 6.0
        bm = bmesh.new()
        prev = None
        for rx, rz in pts:
            ring = [
                bm.verts.new((rx, 0.0, rz)),
                bm.verts.new((rx - 0.010, 0.006, rz)),
                bm.verts.new((0.010, 0.0, rz)),
                bm.verts.new((rx - 0.010, -0.006, rz)),
            ]
            if prev is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    bm.faces.new((prev[k], prev[kn], ring[kn], ring[k]))
            prev = ring
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(ang, 4, 'Z'), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        objs.append(create_mesh_object(f"{name}_{i}", bm, mat_gold if i % 2 == 0 else mat_iron, collection))
    return objs


def setup_studio_and_render(target_col):
    scene = bpy.context.scene
    # Choose render engine cleanly for Blender 5.2
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    if 'CYCLES' in engines:
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 48
        scene.cycles.use_denoising = True
    elif 'BLENDER_EEVEE_NEXT' in engines:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    else:
        scene.render.engine = engines[0]

    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1400
    scene.render.film_transparent = False

    # Dark moody steppe studio world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
        bg.inputs["Strength"].default_value = 0.6

    # Color management (AgX / Filmic)
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.25

    # Studio Lights
    def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
        ldata = bpy.data.lights.new(name, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if ltype == 'AREA':
            ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lobj

    # Key warm light
    add_light("KeyLight", 'AREA', (1.8, -1.6, 1.3), (62, 0, 48), 220.0, (1.0, 0.90, 0.78), 1.2)
    # Cool rim light (Tengri sky blue)
    add_light("RimLight", 'AREA', (-1.6, 1.4, 1.1), (70, 0, -135), 260.0, (0.45, 0.78, 1.0), 1.4)
    # Soft fill
    add_light("FillLight", 'AREA', (-1.4, -1.2, 0.1), (95, 0, -45), 65.0, (0.75, 0.82, 0.95), 1.8)

    # Camera framed cleanly on full mace (Z = -0.395 to +0.988 -> center Z = 0.295)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 52.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.42, -2.25, 0.34)
    direction = Vector((0.0, 0.0, 0.295)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    scene.render.filepath = RENDER_OUT
    bpy.ops.render.render(write_still=True)


def export_ue5_assets(weapon_col):
    # Select only weapon meshes (exclude lights/camera)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in weapon_col.objects:
        if obj.type == 'MESH':
            obj.select_set(True)

    # Export UE5 FBX
    bpy.ops.export_scene.fbx(
        filepath=FBX_OUT,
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

    # Export GLB
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )


def main():
    clear_scene()
    weapon_col = bpy.data.collections.new("WrathOfTengri")
    bpy.context.scene.collection.children.link(weapon_col)

    mat_iron = make_material_dark_iron()
    mat_cracked = make_material_cracked_iron_core()
    mat_gold = make_material_antique_gold()
    mat_glow = make_material_tengri_glow()
    mat_leather = make_material_leather()
    mat_crimson = make_material_crimson_banner()

    # 1. Main Shaft Core (Z = -0.23 to +0.52)
    shaft_profile = [
        (0.0, -0.23),
        (0.023, -0.225),
        (0.022, -0.05),
        (0.023, 0.22),
        (0.026, 0.36),
        (0.032, 0.42),
        (0.035, 0.48),
        (0.042, 0.52),
        (0.0, 0.52),
    ]
    build_lathe_profile("ShaftCore", shaft_profile, 24, mat_iron, weapon_col)

    # 2. Wrapped Leather Grip (two segments separated by central gold ring)
    build_leather_wrap("GripLeather_Lower", -0.20, 0.05, 0.023, mat_leather, weapon_col)
    build_leather_wrap("GripLeather_Upper", 0.085, 0.34, 0.024, mat_leather, weapon_col)

    # 3. Decorative Gold Rings along Shaft
    ring_specs = [
        ("GoldRing_PommelGuard", -0.220, 0.032, 0.018),
        ("GoldRing_MidGrip", 0.068, 0.030, 0.022),
        ("GoldRing_UpperGrip", 0.355, 0.035, 0.020),
        ("GoldRing_RuneLower", 0.415, 0.039, 0.014),
        ("GoldRing_RuneUpper", 0.478, 0.043, 0.016),
        ("GoldRing_HeadBase", 0.520, 0.056, 0.020),
        ("GoldRing_CrownBase", 0.865, 0.046, 0.018),
    ]
    for rname, rz, rr, rh in ring_specs:
        prof = [
            (rr - 0.008, rz - rh * 0.5),
            (rr, rz - rh * 0.35),
            (rr + 0.003, rz),
            (rr, rz + rh * 0.35),
            (rr - 0.008, rz + rh * 0.5),
        ]
        build_lathe_profile(rname, prof, 24, mat_gold, weapon_col)

    # 4. Glowing Cyan Runes on Upper Collar (Z = 0.446)
    build_rune_ring("CollarRunes", 0.446, 0.035, mat_glow, weapon_col)

    # 5. Mace Head Inner Core (dark iron with glowing cyan lightning cracks)
    core_profile = [
        (0.0, 0.52),
        (0.056, 0.535),
        (0.088, 0.60),
        (0.102, 0.70),
        (0.088, 0.80),
        (0.058, 0.865),
        (0.0, 0.87),
    ]
    build_lathe_profile("HeadCore_CrackedIron", core_profile, 12, mat_cracked, weapon_col)

    # 6. Six Ornate Flanges with Gold Trim
    for i in range(6):
        ang = (2.0 * math.pi * i) / 6.0
        build_flange(f"HeadFlange_{i}", ang, mat_iron, mat_gold, weapon_col)

    # 7. Darkkhan Tamga Emblem on Front (-Y) and Back (+Y) faces between flanges
    build_tamga_emblem("Tamga_Front", math.radians(-90), 0.102, 0.705, mat_glow, mat_gold, weapon_col)
    build_tamga_emblem("Tamga_Back", math.radians(90), 0.102, 0.705, mat_glow, mat_gold, weapon_col)

    # 8. Crown Finial Spike (Z = 0.865 to 0.985)
    crown_profile = [
        (0.040, 0.865),
        (0.032, 0.890),
        (0.040, 0.910),
        (0.018, 0.945),
        (0.002, 0.985),
        (0.0, 0.988),
    ]
    build_lathe_profile("CrownSpike_Iron", crown_profile, 6, mat_iron, weapon_col)

    # 9. Counterweight Pommel Core + Flanges (Z = -0.39 to -0.22)
    pommel_profile = [
        (0.0, -0.395),
        (0.005, -0.375),
        (0.025, -0.335),
        (0.042, -0.285),
        (0.036, -0.245),
        (0.024, -0.220),
        (0.0, -0.220),
    ]
    build_lathe_profile("PommelCore", pommel_profile, 6, mat_iron, weapon_col)
    build_pommel_flanges("PommelFlange", mat_iron, mat_gold, weapon_col)

    # 10. Tattered Crimson Banner Tassel
    build_tattered_banner("CrimsonBanner", mat_crimson, mat_gold, weapon_col)

    # Save .blend before adding studio lights/camera? Or save full scene so user can open & render too
    export_ue5_assets(weapon_col)
    setup_studio_and_render(weapon_col)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SUCCESS: Built Wrath of Tengri ->", BLEND_OUT, FBX_OUT, GLB_OUT, RENDER_OUT)


if __name__ == "__main__":
    main()
