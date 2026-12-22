"""Shared Blender helpers: scene reset, PBR preview materials, box/cubic UVs, bevels, Cycles preview render, and glTF export."""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

ROOT = "/home/antigravity/sanctum-arcanum"
TEX_DIR = os.path.join(ROOT, "public/textures")
MODEL_DIR = os.path.join(ROOT, "public/models")
RENDER_DIR = os.path.join(ROOT, "blender/renders")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# Master architectural constants (meters, Blender Z-up; glTF exports +Y -> -Z, +Z -> +Y)
N_BAYS = 10
BAY_ANGLE = 2.0 * math.pi / N_BAYS  # 36 deg
R_PILASTER = 6.80
R_WALL = 7.12
H_PILASTER = 3.65
H_APEX = 7.45
R_OCULUS = 0.62
WINDOW_Z = 2.88
WINDOW_R = 1.88
WINDOW_Y = 7.55  # recessed behind R_WALL along +Y


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def _load_img(filename, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    img = bpy.data.images.get(filename)
    if img is None:
        img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_mat(
    name,
    base_color=(0.3, 0.2, 0.12, 1.0),
    metallic=0.0,
    roughness=0.5,
    albedo_file=None,
    normal_file=None,
    rough_file=None,
    ao_file=None,
    uv_scale=(1.0, 1.0),
    normal_strength=1.0,
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
    transmission=0.0,
    ior=1.45,
    coat=0.0,
):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    if emission_color is not None and emission_strength > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    # Optional UV mapping node for preview fidelity (we tag image nodes with custom prop so export can strip cleanly)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    def add_tex(fname, cs="sRGB"):
        img = _load_img(fname, cs)
        if img is None:
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        node["preview_only"] = True
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    if albedo_file:
        t_alb = add_tex(albedo_file, "sRGB")
        if t_alb:
            if ao_file:
                t_ao = add_tex(ao_file, "Non-Color")
                if t_ao:
                    mix = nt.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 0.75
                    mix["preview_only"] = True
                    nt.links.new(t_alb.outputs["Color"], mix.inputs["A"])
                    nt.links.new(t_ao.outputs["Color"], mix.inputs["B"])
                    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
                else:
                    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
            else:
                nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_file:
        t_r = add_tex(rough_file, "Non-Color")
        if t_r:
            nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_file:
        t_n = add_tex(normal_file, "Non-Color")
        if t_n:
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_strength
            nmap["preview_only"] = True
            nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def get_materials():
    """Return dictionary of all standard named Sanctum materials."""
    return {
        "parquet": make_pbr_mat(
            "Mat_Parquet", (0.24, 0.14, 0.08, 1), 0.0, 0.36,
            "parquet_albedo.jpg", "parquet_normal.png", "parquet_roughness.jpg", "parquet_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.9, coat=0.25,
        ),
        "parquet_border": make_pbr_mat(
            "Mat_ParquetBorder", (0.14, 0.08, 0.045, 1), 0.0, 0.32,
            "walnut_albedo.jpg", "walnut_normal.png", "walnut_roughness.jpg", "walnut_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.7, coat=0.28,
        ),
        "planks": make_pbr_mat(
            "Mat_MahoganyPlanks", (0.16, 0.09, 0.055, 1), 0.0, 0.62,
            "mahogany_planks_albedo.jpg", "mahogany_planks_normal.png", "mahogany_planks_roughness.jpg", "mahogany_planks_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.95,
        ),
        "walnut": make_pbr_mat(
            "Mat_Walnut", (0.19, 0.105, 0.06, 1), 0.0, 0.44,
            "walnut_albedo.jpg", "walnut_normal.png", "walnut_roughness.jpg", "walnut_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.75, coat=0.12,
        ),
        "walnut_dark": make_pbr_mat(
            "Mat_WalnutDark", (0.11, 0.06, 0.035, 1), 0.0, 0.40,
            "walnut_albedo.jpg", "walnut_normal.png", "walnut_roughness.jpg", "walnut_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.65, coat=0.16,
        ),
        "brass": make_pbr_mat(
            "Mat_Brass", (0.68, 0.52, 0.25, 1), 0.90, 0.28,
            "brass_albedo.jpg", "brass_normal.png", "brass_roughness.jpg", "brass_ao.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.5,
        ),
        "brass_bright": make_pbr_mat(
            "Mat_BrassBright", (0.86, 0.68, 0.34, 1), 0.95, 0.18,
            "brass_albedo.jpg", "brass_normal.png", "brass_roughness.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.35,
        ),
        "iron": make_pbr_mat(
            "Mat_IronDark", (0.12, 0.12, 0.13, 1), 0.85, 0.46,
            "brass_albedo.jpg", "brass_normal.png", "brass_roughness.jpg",
            uv_scale=(1.0, 1.0), normal_strength=0.4,
        ),
        "stained_glass": make_pbr_mat(
            "Mat_StainedGlass", (1.0, 0.90, 0.68, 1), 0.0, 0.18,
            "stained_glass.jpg", "stained_glass_normal.png",
            normal_strength=0.4,
            emission_color=(1.0, 0.86, 0.56, 1), emission_strength=3.6,
        ),
        "glass": make_pbr_mat(
            "Mat_Glass", (0.94, 0.97, 0.99, 1), 0.0, 0.05,
            alpha=0.18, transmission=0.88, ior=1.5, coat=0.6,
        ),
        "book_spines": make_pbr_mat(
            "Mat_BookSpines", (0.35, 0.18, 0.12, 1), 0.05, 0.58,
            "book_spines_albedo.jpg", "book_spines_normal.png",
            normal_strength=0.8,
        ),
        "book_pages": make_pbr_mat(
            "Mat_BookPages", (0.76, 0.68, 0.52, 1), 0.0, 0.88,
        ),
        "grimoire_page": make_pbr_mat(
            "Mat_GrimoirePage", (0.85, 0.78, 0.62, 1), 0.0, 0.76,
            "grimoire_page.jpg",
            emission_color=(0.95, 0.72, 0.30, 1), emission_strength=0.22,
        ),
        "crimson_velvet": make_pbr_mat(
            "Mat_CrimsonVelvet", (0.48, 0.06, 0.07, 1), 0.06, 0.84,
            "crimson_velvet_albedo.jpg", "crimson_velvet_normal.png", "crimson_velvet_roughness.jpg",
            normal_strength=0.6,
        ),
        "obsidian": make_pbr_mat(
            "Mat_Obsidian", (0.04, 0.04, 0.06, 1), 0.15, 0.10, coat=0.85,
        ),
        "emerald": make_pbr_mat(
            "Mat_Emerald", (0.06, 0.78, 0.36, 1), 0.05, 0.08,
            emission_color=(0.10, 0.95, 0.45, 1), emission_strength=4.5,
        ),
        "amber_orb": make_pbr_mat(
            "Mat_AmberOrb", (1.0, 0.65, 0.18, 1), 0.0, 0.12,
            emission_color=(1.0, 0.62, 0.16, 1), emission_strength=5.5,
        ),
        "lapis": make_pbr_mat(
            "Mat_Lapis", (0.08, 0.16, 0.36, 1), 0.12, 0.28,
        ),
        "wax": make_pbr_mat(
            "Mat_Wax", (0.90, 0.84, 0.70, 1), 0.0, 0.48,
            emission_color=(1.0, 0.74, 0.36, 1), emission_strength=0.14,
        ),
        "parchment": make_pbr_mat(
            "Mat_Parchment", (0.80, 0.71, 0.54, 1), 0.0, 0.85,
        ),
    }


def link_stained_glass_emission():
    mat = bpy.data.materials.get("Mat_StainedGlass")
    if not mat:
        return
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "stained_glass.jpg" in n.image.name), None)
    if tex and "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])


def new_mesh_obj(name, bm, mat=None, smooth=False, auto_smooth_deg=35.0, parent=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(auto_smooth_deg)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        if isinstance(mat, list):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def box_uv_bm(bm, scale=0.5):
    """Clean tri-planar world/local box UV projection directly inside bmesh (meters * scale)."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay and ax >= az:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def add_box(bm, center, size, rot=None, mat_idx=0, bevel_w=0.0, bevel_seg=1):
    """Add a box centered at `center` with dimensions `(sx, sy, sz)`."""
    sx, sy, sz = size
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    if bevel_w > 0:
        edges = list({e for f in faces for e in f.edges})
        b_ret = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel_w, segments=bevel_seg,
            profile=0.5, affect="EDGES", clamp_overlap=True,
        )
        for f in b_ret.get("faces", []):
            f.material_index = mat_idx
    return verts


def add_cyl(bm, center, r1, r2, height, segs=24, rot=None, mat_idx=0, cap=True):
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=height, matrix=mat,
    )
    vset = set(ret["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    return ret["verts"]


def add_lathe(bm, profile_rz, segs=32, center=(0, 0, 0), rot=None, mat_idx=0):
    """Revolve a list of (r, z) points around local Z axis."""
    xform = Matrix.Translation(center)
    if rot is not None:
        xform = xform @ rot.to_matrix().to_4x4()
    rings = []
    for r, z in profile_rz:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            p = xform @ Vector((r * math.cos(a), r * math.sin(a), z))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_idx
            except ValueError:
                pass
    # Cap ends if open
    if profile_rz[0][0] > 1e-4:
        try:
            f = bm.faces.new(list(reversed(rings[0])))
            f.material_index = mat_idx
        except ValueError:
            pass
    if profile_rz[-1][0] > 1e-4:
        try:
            f = bm.faces.new(rings[-1])
            f.material_index = mat_idx
        except ValueError:
            pass


def add_swept_profile(bm, points, profile_2d, closed_path=False, up_hint=Vector((0, 0, 1)), mat_idx=0):
    """Sweep a closed 2D cross-section [(u, v), ...] along a 3D polyline `points`."""
    n = len(points)
    m = len(profile_2d)
    rings = []
    for i, p in enumerate(points):
        if closed_path:
            t = (points[(i + 1) % n] - points[(i - 1) % n]).normalized()
        elif i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()
        side = t.cross(up_hint)
        if side.length < 1e-4:
            side = t.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(t).normalized()
        ring = [bm.verts.new(p + side * u + up * v) for (u, v) in profile_2d]
        rings.append(ring)

    seg_count = n if closed_path else n - 1
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for j in range(m):
            jn = (j + 1) % m
            try:
                f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mat_idx
            except ValueError:
                pass
    if not closed_path:
        try:
            f0 = bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mat_idx
            f1 = bm.faces.new(rings[-1])
            f1.material_index = mat_idx
        except ValueError:
            pass


def add_torus(bm, center, major_r, minor_r, maj_seg=48, min_seg=12, rot=None, mat_idx=0):
    xform = Matrix.Translation(center)
    if rot is not None:
        xform = xform @ rot.to_matrix().to_4x4()
    rings = []
    for i in range(maj_seg):
        theta = 2.0 * math.pi * i / maj_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_seg):
            phi = 2.0 * math.pi * j / min_seg
            cp, sp = math.cos(phi), math.sin(phi)
            rr = major_r + minor_r * cp
            p = xform @ Vector((rr * ct, rr * st, minor_r * sp))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(maj_seg):
        r0, r1 = rings[i], rings[(i + 1) % maj_seg]
        for j in range(min_seg):
            jn = (j + 1) % min_seg
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = mat_idx


def add_rect_ring(bm, center, r_in, r_out, thickness, segs=64, rot=None, mat_idx=0, bevel_inset=0.0):
    """Flat beveled annulus/ring in local XY plane centered at Z=0."""
    xform = Matrix.Translation(center)
    if rot is not None:
        xform = xform @ rot.to_matrix().to_4x4()
    hz = thickness * 0.5
    b = bevel_inset
    if b > 0:
        prof = [
            (r_in + b, -hz), (r_out - b, -hz),
            (r_out, -hz + b), (r_out, hz - b),
            (r_out - b, hz), (r_in + b, hz),
            (r_in, hz - b), (r_in, -hz + b),
        ]
    else:
        prof = [(r_in, -hz), (r_out, -hz), (r_out, hz), (r_in, hz)]
    m = len(prof)
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(xform @ Vector((rr * ca, rr * sa, zz))) for (rr, zz) in prof])
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(m):
            jn = (j + 1) % m
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = mat_idx


def bay_angle(bay_idx):
    """Angle in Blender XY where bay 0 is +Y (pi/2), increasing clockwise (-theta)."""
    return math.pi * 0.5 - bay_idx * BAY_ANGLE


def bay_transform(bay_idx, radius=0.0, z=0.0):
    """Matrix with local +Y pointing radially outward from room center and local +X tangent right (when facing outward)."""
    ang = bay_angle(bay_idx)
    pos = Vector((math.cos(ang) * radius, math.sin(ang) * radius, z))
    rot_z = ang - math.pi * 0.5
    return Matrix.Translation(pos) @ Matrix.Rotation(rot_z, 4, "Z")


def render_preview(filename, cam_pos, cam_target, res=(720, 405), samples=28, lens=28.0, add_studio_lights=True):
    """Quick CPU Cycles preview render with OpenImageDenoise (if available) for visual inspection."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = max(samples, 36)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    scene.render.filepath = os.path.join(RENDER_DIR, filename)
    scene.view_settings.view_transform = "AgX" if "AgX" in [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.35

    # World
    if not scene.world:
        scene.world = bpy.data.worlds.new("PreviewWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.04, 0.032, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.8 if add_studio_lights else 0.25

    temp_objs = []
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_pos)
    direction = Vector(cam_target) - Vector(cam_pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    temp_objs.append(cam_obj)

    if add_studio_lights:
        dist = max(1.5, direction.length)
        key_d = bpy.data.lights.new("Key", "AREA")
        key_d.energy = 85.0 * (dist * dist / 9.0)
        key_d.size = dist * 0.65
        key_d.color = (1.0, 0.88, 0.68)
        key_o = bpy.data.objects.new("Key", key_d)
        bpy.context.collection.objects.link(key_o)
        key_o.location = Vector(cam_target) + Vector((dist * 0.7, -dist * 0.7, dist * 0.8))
        key_o.rotation_euler = (Vector(cam_target) - key_o.location).to_track_quat("-Z", "Y").to_euler()
        temp_objs.append(key_o)

        fill_d = bpy.data.lights.new("Fill", "AREA")
        fill_d.energy = 32.0 * (dist * dist / 9.0)
        fill_d.size = dist * 0.9
        fill_d.color = (0.68, 0.78, 1.0)
        fill_o = bpy.data.objects.new("Fill", fill_d)
        bpy.context.collection.objects.link(fill_o)
        fill_o.location = Vector(cam_target) + Vector((-dist * 0.85, -dist * 0.3, dist * 0.4))
        fill_o.rotation_euler = (Vector(cam_target) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
        temp_objs.append(fill_o)

        rim_d = bpy.data.lights.new("Rim", "POINT")
        rim_d.energy = 55.0 * (dist * dist / 9.0)
        rim_d.color = (1.0, 0.72, 0.40)
        rim_o = bpy.data.objects.new("Rim", rim_d)
        bpy.context.collection.objects.link(rim_o)
        rim_o.location = Vector(cam_target) + Vector((0.0, dist * 0.9, dist * 0.65))
        temp_objs.append(rim_o)

    bpy.ops.render.render(write_still=True)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    print(f"Rendered preview -> {filename}")


def strip_preview_textures_and_export(glb_name, objects=None):
    """
    Strip heavy shared preview-only image nodes so each GLB stays tiny and shares
    a single GPU texture instance per named material in Three.js, while keeping
    clean base colors, PBR scalar roughness/metallic, normals, and UVs.
    """
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nt = mat.node_tree
        to_remove = [n for n in nt.nodes if n.get("preview_only")]
        for n in to_remove:
            nt.nodes.remove(n)

    out_path = os.path.join(MODEL_DIR, glb_name)
    if objects is not None:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
        use_sel = True
    else:
        use_sel = False

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=use_sel,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_lights=False,
        export_cameras=False,
    )
    sz_kb = os.path.getsize(out_path) / 1024.0
    print(f"Exported {glb_name} ({sz_kb:.1f} KB)")
