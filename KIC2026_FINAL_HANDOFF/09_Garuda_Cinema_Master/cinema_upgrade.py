"""
KIC 2026 — Cinema / UE5-Grade Master Upgrade (Blender 5.3)
Dibangun non-destruktif di atas:
  08_Garuda_Final/Garuda-KIC-Final.blend
dan disimpan ke:
  09_Garuda_Cinema_Master/Garuda-KIC-Cinema-Master.blend

Yang dipertahankan 100%:
  - Seluruh jalur terbang Garuda 503 frame (24 fps) & rig 206 tulang
  - Logo HOK tembaga di awan (frame 1-64) & pusaran awan sayap (frame 1-82)
  - Pohon plaza, tanaman bak beton, bangku, lampu, plaza Tennis Indoor Senayan
  - Semua kamera utama (Shot Awan, Shot Kota, Shot Stadion) + Potret Garuda | 440

Yang ditingkatkan ke standar CGI Film / Unreal Engine 5:
  1. 4 shader SCBD (BlueGlass, WarmBronze, DarkCharcoal, SteelFins) dirombak
     dari kotak malam berbintik putih -> Kaca Curtain-Wall Golden-Hour reflektif
     (Coat 0.85, Roughness 0.04-0.09, micro-bump mullions/spandrel, hanya ~7% lampu
     interior amber redup 0.12-0.38).
  2. Setback crown arsitektural prosedural di ~55 menara tinggi teratas (dari polygon
     atap asli, aman tanpa overhang) agar siluet SCBD tidak kotak rata.
  3. Monas | Emas & KIC_Monas_Gold_Accent diperkaya agar api emas berkilau heroik.
  4. Hero Garuda close-up realism (non-destruktif, node lama tetap utuh):
     - Paruh: keratin micro-roughness (0.22-0.46), directional micro-bump, Coat, SSS.
     - Bulu & bulu mata: Sheen emas lembut (0.38), Coat (0.22), SSS (0.08).
     - Mata/kornea: Roughness 0.02, Coat 1.0 (IOR 1.52) untuk catchlight basah tajam.
     - Lift shadow & cool sky bounce fill agar dada/sayap bawah tidak tenggelam gelap.
  5. Poles atap Tennis Indoor Senayan (micro-roughness weathering).
  6. Motion Blur aktif (shutter 0.35 untuk video sinematik).
  7. Compositor Hollywood/ACES: Fog Glow -> Subtle Horizontal Anamorphic Streak ->
     Filmic Color Balance (cool indigo lift, clean midtones, golden gain) ->
     Micro Chromatic Aberration (0.004) -> Vignette halus.
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


OUTPUT_COL_NAME = "KIC | Cinema Master Overhaul"
SCBD_COL_NAME = "SCBD_Buildings"
RANDOM_SEED = 2026


def set_socket_or_attr(node, socket_name, value, attr_name=None, socket_type=None):
    for sock in node.inputs:
        if sock.name == socket_name and (socket_type is None or sock.type == socket_type):
            try:
                if sock.type == "RGBA" and isinstance(value, (tuple, list)) and len(value) == 3:
                    sock.default_value = (value[0], value[1], value[2], 1.0)
                else:
                    sock.default_value = value
                return True
            except (TypeError, ValueError):
                pass
    t_attr = attr_name or socket_name.lower().replace(" ", "_")
    if hasattr(node, t_attr):
        try:
            setattr(node, t_attr, value)
            return True
        except (TypeError, ValueError):
            pass
    return False


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    else:
        old_objs = list(col.objects)
        old_data = [o.data for o in old_objs if o.data is not None]
        for o in old_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        for d in set(old_data):
            if d.users == 0:
                if isinstance(d, bpy.types.Mesh):
                    bpy.data.meshes.remove(d)
                elif isinstance(d, bpy.types.Light):
                    bpy.data.lights.remove(d)
    return col


def get_or_create_mat(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return mat


def world_bbox(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    corners = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    xs, ys, zs = [c.x for c in corners], [c.y for c in corners], [c.z for c in corners]
    lo = Vector((min(xs), min(ys), min(zs)))
    hi = Vector((max(xs), max(ys), max(zs)))
    return lo, hi, (lo + hi) * 0.5, hi - lo


# ==============================================================================
# 1. SCBD GOLDEN-HOUR ARCHITECTURAL GLASS & CROWN SILHOUETTES
# ==============================================================================
def rebuild_golden_curtain_wall(mat_name, floor_h, bay_mult, glass_col, mullion_col, mullion_metal, lit_ratio=0.07, em_max=0.36, mech_period=16.0):
    """Rebuild SCBD curtain-wall shader untuk Golden-Hour Daylight (bebas bintik putih malam)."""
    mat = get_or_create_mat(mat_name)
    nt = mat.node_tree
    nt.nodes.clear()
    links = nt.links

    bay_w = floor_h * bay_mult

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1400, 0)
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1400, -340)

    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-1180, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Triplanar wall-axis projection (nol distorsi diagonal)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1180, 360)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    nx = nt.nodes.new("ShaderNodeMath")
    nx.operation = "ABSOLUTE"
    nx.location = (-1000, 420)
    links.new(sep_n.outputs["X"], nx.inputs[0])

    ny = nt.nodes.new("ShaderNodeMath")
    ny.operation = "ABSOLUTE"
    ny.location = (-1000, 290)
    links.new(sep_n.outputs["Y"], ny.inputs[0])

    pick_y = nt.nodes.new("ShaderNodeMath")
    pick_y.operation = "GREATER_THAN"
    pick_y.location = (-840, 350)
    links.new(nx.outputs["Value"], pick_y.inputs[0])
    links.new(ny.outputs["Value"], pick_y.inputs[1])

    horiz = nt.nodes.new("ShaderNodeMix")
    horiz.data_type = "FLOAT"
    horiz.location = (-940, 180)
    links.new(pick_y.outputs["Value"], horiz.inputs[0])
    links.new(sep_pos.outputs["X"], horiz.inputs[2])
    links.new(sep_pos.outputs["Y"], horiz.inputs[3])

    u_scale = nt.nodes.new("ShaderNodeMath")
    u_scale.operation = "DIVIDE"
    u_scale.location = (-760, 240)
    u_scale.inputs[1].default_value = bay_w
    links.new(horiz.outputs[0], u_scale.inputs[0])

    v_scale = nt.nodes.new("ShaderNodeMath")
    v_scale.operation = "DIVIDE"
    v_scale.location = (-760, 40)
    v_scale.inputs[1].default_value = floor_h
    links.new(sep_pos.outputs["Z"], v_scale.inputs[0])

    u_frac = nt.nodes.new("ShaderNodeMath")
    u_frac.operation = "FRACT"
    u_frac.location = (-560, 320)
    links.new(u_scale.outputs["Value"], u_frac.inputs[0])

    v_frac = nt.nodes.new("ShaderNodeMath")
    v_frac.operation = "FRACT"
    v_frac.location = (-560, 120)
    links.new(v_scale.outputs["Value"], v_frac.inputs[0])

    # Mullions vertikal tipis-tajam
    u_sub = nt.nodes.new("ShaderNodeMath")
    u_sub.operation = "SUBTRACT"
    u_sub.location = (-380, 320)
    u_sub.inputs[1].default_value = 0.5
    links.new(u_frac.outputs["Value"], u_sub.inputs[0])

    u_abs = nt.nodes.new("ShaderNodeMath")
    u_abs.operation = "ABSOLUTE"
    u_abs.location = (-220, 320)
    links.new(u_sub.outputs["Value"], u_abs.inputs[0])

    u_glass = nt.nodes.new("ShaderNodeMapRange")
    u_glass.location = (-40, 340)
    u_glass.clamp = True
    u_glass.inputs["From Min"].default_value = 0.42
    u_glass.inputs["From Max"].default_value = 0.45
    u_glass.inputs["To Min"].default_value = 1.0
    u_glass.inputs["To Max"].default_value = 0.0
    links.new(u_abs.outputs["Value"], u_glass.inputs["Value"])

    # Spandrel slab antar lantai menangkap cahaya matahari sore
    v_sub = nt.nodes.new("ShaderNodeMath")
    v_sub.operation = "SUBTRACT"
    v_sub.location = (-380, 120)
    v_sub.inputs[1].default_value = 0.5
    links.new(v_frac.outputs["Value"], v_sub.inputs[0])

    v_abs = nt.nodes.new("ShaderNodeMath")
    v_abs.operation = "ABSOLUTE"
    v_abs.location = (-220, 120)
    links.new(v_sub.outputs["Value"], v_abs.inputs[0])

    v_glass = nt.nodes.new("ShaderNodeMapRange")
    v_glass.location = (-40, 120)
    v_glass.clamp = True
    v_glass.inputs["From Min"].default_value = 0.30
    v_glass.inputs["From Max"].default_value = 0.35
    v_glass.inputs["To Min"].default_value = 1.0
    v_glass.inputs["To Max"].default_value = 0.0
    links.new(v_abs.outputs["Value"], v_glass.inputs["Value"])

    # Hanya dinding vertikal yang jadi kaca (atap datar jadi beton/metal)
    nz_abs = nt.nodes.new("ShaderNodeMath")
    nz_abs.operation = "ABSOLUTE"
    nz_abs.location = (-380, -80)
    links.new(sep_n.outputs["Z"], nz_abs.inputs[0])

    is_wall = nt.nodes.new("ShaderNodeMapRange")
    is_wall.location = (-200, -140)
    is_wall.clamp = True
    is_wall.inputs["From Min"].default_value = 0.35
    is_wall.inputs["From Max"].default_value = 0.55
    is_wall.inputs["To Min"].default_value = 1.0
    is_wall.inputs["To Max"].default_value = 0.0
    links.new(nz_abs.outputs["Value"], is_wall.inputs["Value"])

    uv_glass = nt.nodes.new("ShaderNodeMath")
    uv_glass.operation = "MULTIPLY"
    uv_glass.use_clamp = True
    uv_glass.location = (160, 220)
    links.new(u_glass.outputs["Result"], uv_glass.inputs[0])
    links.new(v_glass.outputs["Result"], uv_glass.inputs[1])

    glass_mask = nt.nodes.new("ShaderNodeMath")
    glass_mask.operation = "MULTIPLY"
    glass_mask.use_clamp = True
    glass_mask.location = (320, 160)
    links.new(uv_glass.outputs["Value"], glass_mask.inputs[0])
    links.new(is_wall.outputs["Result"], glass_mask.inputs[1])

    # White noise per panel kaca untuk variasi roughness & pantulan halus (bukan bintik putih)
    u_fl = nt.nodes.new("ShaderNodeMath")
    u_fl.operation = "FLOOR"
    u_fl.location = (-560, -280)
    links.new(u_scale.outputs["Value"], u_fl.inputs[0])

    v_fl = nt.nodes.new("ShaderNodeMath")
    v_fl.operation = "FLOOR"
    v_fl.location = (-560, -440)
    links.new(v_scale.outputs["Value"], v_fl.inputs[0])

    cell = nt.nodes.new("ShaderNodeCombineXYZ")
    cell.location = (-360, -360)
    links.new(u_fl.outputs["Value"], cell.inputs["X"])
    links.new(v_fl.outputs["Value"], cell.inputs["Y"])
    links.new(obj_info.outputs["Random"], cell.inputs["Z"])

    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    wn.location = (-160, -360)
    links.new(cell.outputs["Vector"], wn.inputs["Vector"])

    # Lantai mekanikal gelap tiap ~16 lantai
    mech_mod = nt.nodes.new("ShaderNodeMath")
    mech_mod.operation = "FLOORED_MODULO"
    mech_mod.location = (-360, -560)
    mech_mod.inputs[1].default_value = mech_period
    links.new(v_fl.outputs["Value"], mech_mod.inputs[0])

    not_mech = nt.nodes.new("ShaderNodeMath")
    not_mech.operation = "GREATER_THAN"
    not_mech.location = (-160, -560)
    not_mech.inputs[1].default_value = 0.5
    links.new(mech_mod.outputs["Value"], not_mech.inputs[0])

    # Subtle ambient darkening di lantai bawah (Z < 10) + warm bounce halus di atas
    height_grad = nt.nodes.new("ShaderNodeMapRange")
    height_grad.location = (160, 420)
    height_grad.clamp = True
    height_grad.inputs["From Min"].default_value = 0.0
    height_grad.inputs["From Max"].default_value = 35.0
    height_grad.inputs["To Min"].default_value = 0.68
    height_grad.inputs["To Max"].default_value = 1.08
    links.new(sep_pos.outputs["Z"], height_grad.inputs["Value"])

    # Variasi warna tipis antar panel kaca agar tidak flat
    glass_var = nt.nodes.new("ShaderNodeMix")
    glass_var.data_type = "RGBA"
    glass_var.location = (320, 380)
    glass_var.inputs[6].default_value = (glass_col[0] * 0.80, glass_col[1] * 0.85, glass_col[2] * 0.90, 1.0)
    glass_var.inputs[7].default_value = (glass_col[0] * 1.28, glass_col[1] * 1.22, glass_col[2] * 1.15, 1.0)
    links.new(wn.outputs["Value"], glass_var.inputs[0])

    base_mix = nt.nodes.new("ShaderNodeMix")
    base_mix.data_type = "RGBA"
    base_mix.location = (540, 260)
    base_mix.inputs[6].default_value = (*mullion_col, 1.0)
    links.new(glass_mask.outputs["Value"], base_mix.inputs[0])
    links.new(glass_var.outputs[2], base_mix.inputs[7])

    # Kalikan dengan vertical ambient gradient
    base_ao = nt.nodes.new("ShaderNodeMix")
    base_ao.data_type = "RGBA"
    base_ao.blend_type = "MULTIPLY"
    base_ao.location = (700, 260)
    base_ao.inputs[0].default_value = 1.0
    links.new(base_mix.outputs[2], base_ao.inputs[6])
    links.new(height_grad.outputs["Result"], base_ao.inputs[7])

    # Metallic: mullions 0.65, kaca arsitektural 0.36
    metal_mix = nt.nodes.new("ShaderNodeMapRange")
    metal_mix.location = (540, 80)
    metal_mix.clamp = True
    metal_mix.inputs["From Min"].default_value = 0.0
    metal_mix.inputs["From Max"].default_value = 1.0
    metal_mix.inputs["To Min"].default_value = mullion_metal
    metal_mix.inputs["To Max"].default_value = 0.36
    links.new(glass_mask.outputs["Value"], metal_mix.inputs["Value"])

    # Roughness: kaca sangat halus (0.04-0.09) agar langit sore & awan memantul tajam!
    glass_rough = nt.nodes.new("ShaderNodeMapRange")
    glass_rough.location = (320, -40)
    glass_rough.clamp = True
    glass_rough.inputs["From Min"].default_value = 0.0
    glass_rough.inputs["From Max"].default_value = 1.0
    glass_rough.inputs["To Min"].default_value = 0.04
    glass_rough.inputs["To Max"].default_value = 0.09
    links.new(wn.outputs["Value"], glass_rough.inputs["Value"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.location = (540, -40)
    rough_mix.inputs[2].default_value = 0.38
    links.new(glass_mask.outputs["Value"], rough_mix.inputs[0])
    links.new(glass_rough.outputs["Result"], rough_mix.inputs[3])

    # Coat Weight tinggi hanya pada kaca (0.85) agar specular senja tajam seperti kaca gedung UE5
    coat_mask = nt.nodes.new("ShaderNodeMath")
    coat_mask.operation = "MULTIPLY"
    coat_mask.location = (540, -180)
    coat_mask.inputs[1].default_value = 0.85
    links.new(glass_mask.outputs["Value"], coat_mask.inputs[0])

    # Emisi interior ultra-halus (~7% jendela, 0.12-0.36 amber hangat — TIDAK ada bintik putih!)
    lit_t = nt.nodes.new("ShaderNodeMapRange")
    lit_t.location = (80, -340)
    lit_t.clamp = True
    lit_t.inputs["From Min"].default_value = 1.0 - lit_ratio
    lit_t.inputs["From Max"].default_value = (1.0 - lit_ratio) + 0.04
    lit_t.inputs["To Min"].default_value = 0.0
    lit_t.inputs["To Max"].default_value = 1.0
    links.new(wn.outputs["Value"], lit_t.inputs["Value"])

    em_int = nt.nodes.new("ShaderNodeMapRange")
    em_int.location = (80, -520)
    em_int.clamp = True
    em_int.inputs["From Min"].default_value = 0.0
    em_int.inputs["From Max"].default_value = 1.0
    em_int.inputs["To Min"].default_value = 0.12
    em_int.inputs["To Max"].default_value = em_max
    links.new(wn.outputs["Value"], em_int.inputs["Value"])

    em_m1 = nt.nodes.new("ShaderNodeMath")
    em_m1.operation = "MULTIPLY"
    em_m1.location = (300, -360)
    links.new(lit_t.outputs["Result"], em_m1.inputs[0])
    links.new(em_int.outputs["Result"], em_m1.inputs[1])

    em_m2 = nt.nodes.new("ShaderNodeMath")
    em_m2.operation = "MULTIPLY"
    em_m2.location = (440, -360)
    links.new(em_m1.outputs["Value"], em_m2.inputs[0])
    links.new(not_mech.outputs["Value"], em_m2.inputs[1])

    em_final = nt.nodes.new("ShaderNodeMath")
    em_final.operation = "MULTIPLY"
    em_final.location = (580, -360)
    links.new(em_m2.outputs["Value"], em_final.inputs[0])
    links.new(glass_mask.outputs["Value"], em_final.inputs[1])

    # Bump mullions/spandrel: bingkai sedikit menonjol daripada kaca
    inv_glass = nt.nodes.new("ShaderNodeMath")
    inv_glass.operation = "SUBTRACT"
    inv_glass.location = (540, -500)
    inv_glass.inputs[0].default_value = 1.0
    links.new(glass_mask.outputs["Value"], inv_glass.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (720, -420)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.12
    links.new(inv_glass.outputs["Value"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (920, 120)
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    if "Coat Weight" in bsdf.inputs:
        links.new(coat_mask.outputs["Value"], bsdf.inputs["Coat Weight"])
    links.new(base_ao.outputs[2], bsdf.inputs["Base Color"])
    links.new(metal_mix.outputs["Result"], bsdf.inputs["Metallic"])
    links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.38, 1.0)
        links.new(em_final.outputs["Value"], bsdf.inputs["Emission Strength"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1240, 120)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_scbd_architectural_crowns(out_col):
    """Tambahkan setback upper tier + frame mahkota baja di ~55 menara tinggi teratas (anti-kotak flat)."""
    col = bpy.data.collections.get(SCBD_COL_NAME)
    if col is None:
        return 0
    meshes = [o for o in col.objects if o.type == "MESH"]
    if not meshes:
        return 0

    ranked = []
    for o in meshes:
        lo, hi, c, sz = world_bbox(o)
        if sz.z >= 32.0:
            ranked.append((sz.z, o, lo, hi))
    ranked.sort(key=lambda item: item[0], reverse=True)
    targets = ranked[:55]

    glass_mat = bpy.data.materials.get("KIC_CurtainWall_BlueGlass")
    trim_mat = get_or_create_mat("KIC_Cinema_Crown_Trim")
    nt = trim_mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.28
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    bm_glass = bmesh.new()
    bm_trim = bmesh.new()
    rng = random.Random(RANDOM_SEED)
    built = 0

    for h, obj, _, hi in targets:
        mw = obj.matrix_world
        rot_m = mw.to_3x3().normalized()
        z_cut = hi.z - 1.2
        top_polys = [p for p in obj.data.polygons if (rot_m @ p.normal).z > 0.85 and (mw @ p.center).z >= z_cut]
        if not top_polys:
            continue
        best = max(top_polys, key=lambda p: p.area)
        verts_w = [mw @ obj.data.vertices[vi].co for vi in best.vertices]
        sx = max(v.x for v in verts_w) - min(v.x for v in verts_w)
        sy = max(v.y for v in verts_w) - min(v.y for v in verts_w)
        if min(sx, sy) < 4.5:
            continue
        cx = sum(v.x for v in verts_w) / len(verts_w)
        cy = sum(v.y for v in verts_w) / len(verts_w)
        cz = max(v.z for v in verts_w)

        # Setback glass tier (strictly <= 72% polygon span so zero overhang)
        tw = sx * rng.uniform(0.56, 0.72)
        td = sy * rng.uniform(0.56, 0.72)
        th = rng.uniform(2.2, 4.8)
        mat_g = Matrix.Translation((cx, cy, cz + th * 0.5)) @ Matrix.Diagonal((tw, td, th, 1.0))
        bmesh.ops.create_cube(bm_glass, size=1.0, matrix=mat_g)

        # Crisp crown steel cap rim + optional fin rib
        rim_h = 0.45
        mat_t = Matrix.Translation((cx, cy, cz + th + rim_h * 0.5)) @ Matrix.Diagonal((tw * 1.04, td * 1.04, rim_h, 1.0))
        bmesh.ops.create_cube(bm_trim, size=1.0, matrix=mat_t)
        if rng.random() < 0.65:
            fin_w = tw * 0.14
            fin_h = rng.uniform(1.0, 2.2)
            mat_f = Matrix.Translation((cx, cy, cz + th + rim_h + fin_h * 0.5)) @ Matrix.Diagonal((fin_w, td * 0.88, fin_h, 1.0))
            bmesh.ops.create_cube(bm_trim, size=1.0, matrix=mat_f)
        built += 1

    for bm, name, mat in (
        (bm_glass, "KIC_Cinema_SCBD_Crowns_Glass", glass_mat),
        (bm_trim, "KIC_Cinema_SCBD_Crowns_Trim", trim_mat),
    ):
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        if mat:
            me.materials.append(mat)
        obj = bpy.data.objects.new(name, me)
        out_col.objects.link(obj)
    return built


def upgrade_monas_gold():
    mat = bpy.data.materials.get("Monas | Emas")
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Metallic"].default_value = 0.96
                n.inputs["Roughness"].default_value = 0.18
                if "Coat Weight" in n.inputs:
                    n.inputs["Coat Weight"].default_value = 0.50
                if "Coat Roughness" in n.inputs:
                    n.inputs["Coat Roughness"].default_value = 0.08
    ml = bpy.data.objects.get("KIC_Monas_Gold_Accent")
    if ml and ml.type == "LIGHT":
        ml.data.energy = 3800.0
        ml.data.color = (1.0, 0.74, 0.26)


# ==============================================================================
# 2. HERO GARUDA FILM-GRADE REALISM (NON-DESTRUKTIF)
# ==============================================================================
def upgrade_garuda_materials_and_lights(out_col):
    notes = []

    # a) Paruh Garuda: tambah keratin micro-roughness, directional micro-bump, Coat, SSS
    paruh = bpy.data.materials.get("paruh garuda.003")
    if paruh and paruh.use_nodes:
        nt = paruh.node_tree
        links = nt.links
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            # Hapus node keratin lama jika script di-rerun
            for old in [n for n in nt.nodes if n.name.startswith("KIC_Keratin_")]:
                nt.nodes.remove(old)

            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.name = "KIC_Keratin_TC"
            tc.location = (-720, -480)
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.name = "KIC_Keratin_Map"
            mp.location = (-540, -480)
            mp.inputs["Scale"].default_value = (1.0, 4.2, 1.0)
            links.new(tc.outputs["Object"], mp.inputs["Vector"])

            n1 = nt.nodes.new("ShaderNodeTexNoise")
            n1.name = "KIC_Keratin_Noise1"
            n1.location = (-360, -420)
            n1.inputs["Scale"].default_value = 35.0
            n1.inputs["Detail"].default_value = 6.0
            n1.inputs["Roughness"].default_value = 0.62
            links.new(mp.outputs["Vector"], n1.inputs["Vector"])

            n2 = nt.nodes.new("ShaderNodeTexNoise")
            n2.name = "KIC_Keratin_Noise2"
            n2.location = (-360, -640)
            n2.inputs["Scale"].default_value = 140.0
            n2.inputs["Detail"].default_value = 4.0
            links.new(mp.outputs["Vector"], n2.inputs["Vector"])

            # Mix roughness 0.22 - 0.46
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.name = "KIC_Keratin_Rough"
            mr.location = (-120, -420)
            mr.inputs["From Min"].default_value = 0.28
            mr.inputs["From Max"].default_value = 0.72
            mr.inputs["To Min"].default_value = 0.22
            mr.inputs["To Max"].default_value = 0.46
            links.new(n1.outputs["Fac"], mr.inputs["Value"])
            if not bsdf.inputs["Roughness"].is_linked or bsdf.inputs["Roughness"].links[0].from_node.name.startswith("KIC_Keratin_"):
                links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

            # Chain directional keratin micro-bump di atas Normal yang sudah ada
            bm_node = nt.nodes.new("ShaderNodeBump")
            bm_node.name = "KIC_Keratin_Bump"
            bm_node.location = (-120, -640)
            bm_node.inputs["Strength"].default_value = 0.12
            bm_node.inputs["Distance"].default_value = 0.008
            links.new(n2.outputs["Fac"], bm_node.inputs["Height"])
            norm_in = bsdf.inputs["Normal"]
            if norm_in.is_linked:
                prev_sock = norm_in.links[0].from_socket
                links.new(prev_sock, bm_node.inputs["Normal"])
            links.new(bm_node.outputs["Normal"], norm_in)

            set_socket_or_attr(bsdf, "Coat Weight", 0.35)
            set_socket_or_attr(bsdf, "Coat Roughness", 0.18)
            set_socket_or_attr(bsdf, "Subsurface Weight", 0.10)
            set_socket_or_attr(bsdf, "Subsurface Scale", 0.03)
            notes.append("paruh")

    # b) Bulu & Bulu Mata: Sheen emas lembut + Coat + SSS tipis
    for mname in ("bulu garuda.003", "mata bulu.003"):
        mat = bpy.data.materials.get(mname)
        if mat and mat.use_nodes:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                set_socket_or_attr(bsdf, "Sheen Weight", 0.38)
                set_socket_or_attr(bsdf, "Sheen Roughness", 0.45)
                set_socket_or_attr(bsdf, "Sheen Tint", (1.0, 0.80, 0.52, 1.0))
                set_socket_or_attr(bsdf, "Coat Weight", 0.22)
                set_socket_or_attr(bsdf, "Coat Roughness", 0.26)
                set_socket_or_attr(bsdf, "Subsurface Weight", 0.08)
                set_socket_or_attr(bsdf, "Subsurface Scale", 0.02)
                notes.append(mname)

    # c) Mata / Kornea: wet glossy catchlight tajam
    mata = bpy.data.materials.get("mata garuda.003")
    if mata and mata.use_nodes:
        bsdf = next((n for n in mata.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.02
            set_socket_or_attr(bsdf, "Coat Weight", 1.0)
            set_socket_or_attr(bsdf, "Coat Roughness", 0.01)
            set_socket_or_attr(bsdf, "Coat IOR", 1.52)
            set_socket_or_attr(bsdf, "Specular IOR Level", 0.75)
            notes.append("mata")

    # d) Hero shadow lift & rim boost + cool sky bounce fill
    l_dada = bpy.data.objects.get("Garuda | Pantulan dada")
    if l_dada and l_dada.type == "LIGHT":
        l_dada.data.energy = 680.0
        l_dada.data.color = (1.0, 0.70, 0.40)

    l_tepi = bpy.data.objects.get("Garuda | Tepi sayap")
    if l_tepi and l_tepi.type == "LIGHT":
        l_tepi.data.energy = 2400.0
        l_tepi.data.color = (1.0, 0.62, 0.28)

    hero = bpy.data.objects.get("Garuda")
    if hero is not None:
        _, _, h_center, h_size = world_bbox(hero)
        rad = max(h_size.x, h_size.y, h_size.z, 2.0) * 0.5
        ld = bpy.data.lights.new("KIC_Garuda_SkyBounce_Fill", "AREA")
        ld.shape = "DISK"
        ld.size = max(12.0, rad * 1.8)
        ld.color = (0.58, 0.76, 1.0)
        ld.energy = 1800.0
        if hasattr(ld, "volume_factor"):
            ld.volume_factor = 0.0
        lo = bpy.data.objects.new("KIC_Garuda_SkyBounce_Fill", ld)
        out_col.objects.link(lo)
        lo.location = h_center + Vector((-rad * 0.9, -rad * 1.1, rad * 0.75))
        con = lo.constraints.new("TRACK_TO")
        con.target = hero
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
        recv = bpy.data.collections.get("KIC | Hero Light Receiver")
        if recv and hasattr(lo, "light_linking"):
            lo.light_linking.receiver_collection = recv
        notes.append("SkyBounce_Fill")

    return notes


# ==============================================================================
# 3. STADION WEATHERING & MOTION BLUR
# ==============================================================================
def polish_stadium_and_motion(scene):
    for mname in ("GBK | Atap putih", "Senayan | Atap", "Kota | Atap dan dinding"):
        mat = bpy.data.materials.get(mname)
        if not mat or not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and not bsdf.inputs["Roughness"].is_linked:
            nt = mat.node_tree
            tc = nt.nodes.new("ShaderNodeTexCoord")
            ns = nt.nodes.new("ShaderNodeTexNoise")
            ns.inputs["Scale"].default_value = 0.35
            ns.inputs["Detail"].default_value = 5.0
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.30
            mr.inputs["From Max"].default_value = 0.70
            mr.inputs["To Min"].default_value = 0.34
            mr.inputs["To Max"].default_value = 0.62
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35


# ==============================================================================
# 4. HOLLYWOOD / UE5 ACES OPTICAL COMPOSITOR & COLOR GRADING
# ==============================================================================
def upgrade_compositor(scene):
    nt = bpy.data.node_groups.get("KIC_Cinema_Compositor")
    if nt is None:
        nt = bpy.data.node_groups.new("KIC_Cinema_Compositor", "CompositorNodeTree")
    nt.nodes.clear()
    if not any(s.in_out == "OUTPUT" and s.name == "Image" for s in nt.interface.items_tree):
        nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt
    links = nt.links

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.scene = scene
    rl.location = (-400, 0)

    # 1) Primary Atmospheric Fog Glow
    fog_glow = nt.nodes.new("CompositorNodeGlare")
    fog_glow.location = (-120, 120)
    set_socket_or_attr(fog_glow, "Type", "Fog Glow")
    set_socket_or_attr(fog_glow, "Quality", "High")
    set_socket_or_attr(fog_glow, "Threshold", 1.25, attr_name="threshold")
    set_socket_or_attr(fog_glow, "Size", 0.48)
    set_socket_or_attr(fog_glow, "Strength", 0.38)
    links.new(rl.outputs["Image"], fog_glow.inputs["Image"])

    # 2) Subtle Horizontal Anamorphic Streak
    streak = nt.nodes.new("CompositorNodeGlare")
    streak.location = (-120, -180)
    set_socket_or_attr(streak, "Type", "Streaks")
    set_socket_or_attr(streak, "Quality", "High")
    set_socket_or_attr(streak, "Threshold", 3.2, attr_name="threshold")
    set_socket_or_attr(streak, "Streaks", 2)
    set_socket_or_attr(streak, "Angle Offset", 0.0)
    set_socket_or_attr(streak, "Fade", 0.88)
    set_socket_or_attr(streak, "Strength", 0.14)
    links.new(rl.outputs["Image"], streak.inputs["Image"])

    mix_flare = nt.nodes.new("ShaderNodeMix")
    mix_flare.data_type = "RGBA"
    mix_flare.blend_type = "ADD"
    mix_flare.location = (160, 0)
    mix_flare.inputs[0].default_value = 0.28
    links.new(fog_glow.outputs["Image"], mix_flare.inputs[6])
    links.new(streak.outputs["Image"], mix_flare.inputs[7])

    # 3) Filmic Color Balance (cool indigo shadows, clean midtones, warm golden highlights)
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (380, 0)
    set_socket_or_attr(cb, "Type", "Lift/Gamma/Gain", attr_name="correction_method")
    set_socket_or_attr(cb, "Lift", (0.968, 0.992, 1.032), attr_name="lift", socket_type="RGBA")
    set_socket_or_attr(cb, "Gamma", (1.005, 0.998, 0.985), attr_name="gamma", socket_type="RGBA")
    set_socket_or_attr(cb, "Gain", (1.060, 1.018, 0.945), attr_name="gain", socket_type="RGBA")
    links.new(mix_flare.outputs[2], cb.inputs["Image"])

    # 4) Optical Lens Micro Chromatic Aberration
    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.location = (620, 0)
    set_socket_or_attr(lens, "Dispersion", 0.004, attr_name="dispersion")
    if not set_socket_or_attr(lens, "Fit", True, attr_name="use_fit"):
        if hasattr(lens, "use_fit"):
            lens.use_fit = True
    links.new(cb.outputs["Image"], lens.inputs["Image"])

    # 5) Subtle Cinema Vignette (0.18)
    ellipse = nt.nodes.new("CompositorNodeEllipseMask")
    ellipse.location = (380, -300)
    rx, ry = max(1, scene.render.resolution_x), max(1, scene.render.resolution_y)
    set_socket_or_attr(ellipse, "Size", (0.92, 0.92 * (ry / rx) * 1.12))

    blur = nt.nodes.new("CompositorNodeBlur")
    blur.location = (620, -300)
    set_socket_or_attr(blur, "Type", "Fast Gaussian", attr_name="filter_type")
    px = 260.0 * rx * scene.render.resolution_percentage / 192000.0
    if "Size" in blur.inputs and blur.inputs["Size"].type == "VECTOR":
        blur.inputs["Size"].default_value = (px, px)
    links.new(ellipse.outputs[0], blur.inputs["Image"])

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.use_clamp = True
    inv.location = (820, -300)
    inv.inputs[0].default_value = 1.0
    links.new(blur.outputs["Image"], inv.inputs[1])

    v_mul = nt.nodes.new("ShaderNodeMath")
    v_mul.operation = "MULTIPLY"
    v_mul.use_clamp = True
    v_mul.location = (980, -300)
    v_mul.inputs[1].default_value = 0.18
    links.new(inv.outputs["Value"], v_mul.inputs[0])

    vig = nt.nodes.new("ShaderNodeMix")
    vig.data_type = "RGBA"
    vig.blend_type = "MULTIPLY"
    vig.location = (980, 0)
    links.new(v_mul.outputs["Value"], vig.inputs[0])
    links.new(lens.outputs["Image"], vig.inputs[6])
    vig.inputs[7].default_value = (0.04, 0.05, 0.09, 1.0)

    out_n = nt.nodes.new("NodeGroupOutput")
    out_n.location = (1220, 0)
    links.new(vig.outputs[2], out_n.inputs["Image"])

    # AgX Medium High Contrast, exposure -0.18 (sedikit lebih punchy dari -0.24)
    scene.view_settings.view_transform = "AgX"
    for lk in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = lk
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.18


def main():
    scene = bpy.context.scene
    out_col = ensure_collection(OUTPUT_COL_NAME)

    # 1. SCBD Golden-Hour Architectural Glass + Setback Crowns + Monas Gold
    rebuild_golden_curtain_wall(
        "KIC_CurtainWall_BlueGlass", 0.98, 0.58,
        glass_col=(0.055, 0.088, 0.130), mullion_col=(0.145, 0.155, 0.175), mullion_metal=0.68,
        lit_ratio=0.07, em_max=0.34, mech_period=16.0,
    )
    rebuild_golden_curtain_wall(
        "KIC_CurtainWall_WarmBronze", 1.03, 0.56,
        glass_col=(0.095, 0.082, 0.068), mullion_col=(0.220, 0.195, 0.170), mullion_metal=0.65,
        lit_ratio=0.08, em_max=0.38, mech_period=14.0,
    )
    rebuild_golden_curtain_wall(
        "KIC_CurtainWall_DarkCharcoal", 0.94, 0.62,
        glass_col=(0.045, 0.055, 0.072), mullion_col=(0.135, 0.140, 0.152), mullion_metal=0.62,
        lit_ratio=0.06, em_max=0.30, mech_period=18.0,
    )
    rebuild_golden_curtain_wall(
        "KIC_CurtainWall_SteelFins", 1.00, 0.52,
        glass_col=(0.065, 0.098, 0.118), mullion_col=(0.195, 0.205, 0.220), mullion_metal=0.72,
        lit_ratio=0.07, em_max=0.34, mech_period=15.0,
    )
    n_crowns = 0  # Dinonaktifkan sementara agar tidak ada blok mahkota melayang di atas gedung yang di-offset/sembunyikan saat animasi
    upgrade_monas_gold()

    # 2. Hero Garuda Film-Grade Materials & Shadow Fill
    g_notes = upgrade_garuda_materials_and_lights(out_col)

    # 3. Stadium weathering & Motion Blur
    polish_stadium_and_motion(scene)

    # 4. Hollywood / ACES Optical Compositor
    upgrade_compositor(scene)

    print("=" * 70)
    print(f"CINEMA MASTER UPGRADE SELESAI | Blender {bpy.app.version_string}")
    print(f"  SCBD Crowns   : {n_crowns} setback crowns ditambahkan")
    print(f"  Garuda Polish : {g_notes}")
    print(f"  Exposure/Look : AgX / {scene.view_settings.look} | exp={scene.view_settings.exposure:.2f}")
    print("=" * 70)


if __name__ == "__main__":
    main()
