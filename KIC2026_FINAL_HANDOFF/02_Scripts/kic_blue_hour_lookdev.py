"""
KIC 2026 - Cinematic Blue Hour / Twilight LookDev, Hero Lighting & SCBD Overhaul (v2)
Kompatibel: Blender 4.x & Blender 5.x (Cycles)

PERBAIKAN UTAMA v2 (dari audit visual preview v1):
  1. Parapet & HVAC dibangun dari POLYGON ATAP ASLI (bukan axis-aligned world_bbox),
     sehingga tidak ada lagi "topi datar" melayang di atas gedung miring/berotasi.
  2. 4 variasi material Curtain-Wall arsitektural (BlueGlass, WarmBronze, DarkCharcoal,
     SteelFins), skala jendela ~40% lebih halus, 17% jendela menyala (emisi 0.45-1.15),
     lantai mekanikal gelap, lobby hangat lantai dasar, & gradasi interior per kaca.
  3. Lampu Hero Garuda dikalibrasi ulang (~42-52% lebih lembut) agar bulu perunggu-emas
     berkontras dramatis tanpa memutih/overexposed.
  4. Tambahan aksen emas Monas (KIC_Monas_Gold_Accent) + Fill lembut sisi kanan stadion
     (KIC_Stadium_Right_Fill) + perbaikan awan hitam (Kolosal | Awan badai).
  5. Tambahan jejak cahaya lalu lintas tipis (KIC_City_Traffic_Trails) agar jalan hidup.

PENYESUAIAN NAMA OBJEK / KOLEKSI:
  Ubah konstanta pada blok "KONFIGURASI NAMA" di bawah jika nama objek/koleksi
  di file Blender Anda berbeda. Script aman dijalankan ulang (idempotent).
"""

import hashlib
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


# ==============================================================================
# KONFIGURASI NAMA (Sesuaikan jika nama di file Blender Anda berbeda)
# ==============================================================================
HERO_GARUDA_NAME = "Hero_Garuda"
HERO_GARUDA_FALLBACKS = ("Garuda", "Garuda_Rig")

STADIUM_NAME = "Tennis_Indoor_Senayan"
STADIUM_FALLBACKS = ("Tennis Indoor Senayan", "Tennis Indoor")

MONAS_FLAME_NAME = "Monas lidah api"
MONAS_FALLBACKS = ("Monas helai api", "Monas")

SCBD_COLLECTION_NAME = "SCBD_Buildings"

SIGNAGE_KEYWORDS = ("tennis indoor senayan", "papan nama", "senayan | huruf")
EMBER_KEYWORDS = ("bara", "ember", "spark", "percik")
CLOUD_MAT_KEYWORDS = ("awan badai", "cumulus")

OUTPUT_COLLECTION = "KIC | Blue Hour LookDev"

OLD_HAZE_PREFIXES = (
    "Malam haze",
    "KIC | Kabut",
    "GBK udara",
    "Kabut",
    "Look haze",
    "Atmosfer",
    "Gelombang debu tipis",
)
OLD_BEACON_PREFIXES = ("Malam lampu pesawat", "Lampu pesawat", "Blok lampu pesawat")

# ==============================================================================
# KONFIGURASI LOOKDEV & PARAMETER
# ==============================================================================
RANDOM_SEED = 42

# 1. World & Volumetric Haze (Blue Hour / Twilight)
SUN_ELEVATION_DEG = 1.0
WORLD_STRENGTH = 1.35
HAZE_DENSITY = 0.0007
HAZE_ANISOTROPY = 0.65
HAZE_COLOR = (0.48, 0.62, 0.88)

# 2. Hero Lighting Khusus Garuda (dikalibrasi ulang agar tidak overexposed)
USE_LIGHT_LINKING = True
RIM_COLOR = (1.0, 0.68, 0.34)     # ~3200K Golden Rim
KEY_COLOR = (1.0, 0.89, 0.76)     # Netral-hangat lembut
BOUNCE_COLOR = (1.0, 0.78, 0.48)  # Pantulan hangat stadion ke dada & cakar

# 3. Gedung SCBD (skala arsitektural halus, 4 variasi fasad)
FLOOR_HEIGHT_OVERRIDE = None      # None = otomatis (persentil ke-90 / 68 lantai)
TARGET_FLOORS_TALL = 68.0
MIN_BUILDING_HEIGHT = 12.0
LIT_WINDOW_RATIO = 0.17           # ~17% jendela menyala, ~83% gelap reflektif
ANTENNA_HEIGHT_PERCENTILE = 0.92  # Hanya ~8% gedung tertinggi yang dapat antena + lampu merah
PRESERVE_MAT_KEYWORDS = ("atap", "helipad", "roof", "logo", "sign", "huruf")

# 4. Tennis Indoor Signage & Embers (Bara)
SIGNAGE_EMISSION_STRENGTH = 1.5
EMBER_KEEP_RATIO = 0.42
EMBER_FACE_CLEARANCE_MULT = 0.55

# 5. Cycles, AgX & Compositor
TARGET_SAMPLES = 256
GLARE_THRESHOLD = 1.6
GLARE_SIZE_4X = 7
GLARE_SIZE_NORM = 0.42
GLARE_MIX = -0.68
COMP_LIFT = (0.955, 0.985, 1.040)
COMP_GAMMA = (1.000, 1.000, 1.000)
COMP_GAIN = (1.055, 1.015, 0.940)
LENS_DISPERSION = 0.005
VIGNETTE_STRENGTH = 0.22


# ==============================================================================
# UTILITAS KOMPATIBILITAS BLENDER 4.x & 5.x
# ==============================================================================
IS_BLENDER_4 = bpy.app.version < (5, 0, 0)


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
    target_attr = attr_name or socket_name.lower().replace(" ", "_")
    if hasattr(node, target_attr):
        try:
            setattr(node, target_attr, value)
            return True
        except (TypeError, ValueError):
            pass
    return False


def ensure_output_collection(name=OUTPUT_COLLECTION):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    else:
        old_objs = list(col.objects)
        old_data = [o.data for o in old_objs if o.data is not None]
        for obj in old_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for data in set(old_data):
            if data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
    return col


def find_object_with_fallbacks(primary_name, fallback_names=(), prefer_mesh=False):
    candidates = (primary_name,) + tuple(fallback_names)
    for name in candidates:
        obj = bpy.data.objects.get(name)
        if obj is not None and (not prefer_mesh or obj.type == "MESH"):
            return obj
    lower_map = {o.name.lower(): o for o in bpy.data.objects}
    for name in candidates:
        obj = lower_map.get(name.lower())
        if obj is not None and (not prefer_mesh or obj.type == "MESH"):
            return obj
    for name in candidates:
        key = name.lower()
        for obj in bpy.data.objects:
            if key in obj.name.lower() and (not prefer_mesh or obj.type == "MESH"):
                return obj
    return None


def world_bbox(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(deps)
    corners = [eval_obj.matrix_world @ Vector(c) for c in eval_obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    lo = Vector((min(xs), min(ys), min(zs)))
    hi = Vector((max(xs), max(ys), max(zs)))
    return lo, hi, (lo + hi) * 0.5, hi - lo


def hierarchy_bbox(root_obj):
    stack = [root_obj]
    meshes = []
    seen = set()
    while stack:
        cur = stack.pop()
        if cur.name in seen:
            continue
        seen.add(cur.name)
        if cur.type == "MESH" and cur.bound_box:
            meshes.append(cur)
        stack.extend(cur.children)
    if not meshes:
        return world_bbox(root_obj)
    lows, highs = [], []
    for m in meshes:
        lo, hi, _, _ = world_bbox(m)
        lows.append(lo)
        highs.append(hi)
    lo = Vector((min(v.x for v in lows), min(v.y for v in lows), min(v.z for v in lows)))
    hi = Vector((max(v.x for v in highs), max(v.y for v in highs), max(v.z for v in highs)))
    return lo, hi, (lo + hi) * 0.5, hi - lo


def get_scbd_meshes(collection_name=SCBD_COLLECTION_NAME):
    col = bpy.data.collections.get(collection_name)
    if col is None:
        return []
    result = []
    seen = set()

    def walk(c):
        for o in c.objects:
            if o.type == "MESH" and o.name not in seen:
                seen.add(o.name)
                result.append(o)
        for child in c.children:
            walk(child)

    walk(col)
    return result


def get_or_create_material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    return mat


def make_principled_material(name, base_color, metallic=0.0, roughness=0.5, emission_color=None, emission_strength=0.0):
    mat = get_or_create_material(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (350, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (50, 0)
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission_color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_hero_target_direction(scene, hero_center, stadium_center):
    cam = scene.camera
    if cam is not None:
        fwd = hero_center - cam.matrix_world.translation
        flat = Vector((fwd.x, fwd.y, 0.0))
        if flat.length > 1e-4:
            return flat.normalized()
    fallback = hero_center - stadium_center
    flat = Vector((fallback.x, fallback.y, 0.0))
    if flat.length > 1e-4:
        return flat.normalized()
    return Vector((0.0, 1.0, 0.0))


def hide_conflicting_suns_and_haze(scene, out_col):
    hidden_suns = 0
    hidden_haze = 0
    for obj in scene.objects:
        if obj.name in out_col.objects:
            continue
        if obj.type == "LIGHT" and obj.data.type == "SUN":
            obj.hide_render = True
            obj.hide_viewport = True
            hidden_suns += 1
        elif any(obj.name.startswith(prefix) for prefix in OLD_HAZE_PREFIXES):
            obj.hide_render = True
            obj.hide_viewport = True
            hidden_haze += 1
        elif any(obj.name.startswith(prefix) for prefix in OLD_BEACON_PREFIXES):
            obj.hide_render = True
            obj.hide_viewport = True
            hidden_haze += 1
    return hidden_suns, hidden_haze


# ==============================================================================
# 1. WORLD SHADER (BLUE HOUR / TWILIGHT), VOLUMETRIC HAZE & POLES AWAN
# ==============================================================================
def fix_dark_clouds():
    """Angkat warna & emission lembut material 'Kolosal | Awan badai' agar menyatu dengan Blue Hour."""
    fixed = []
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        if not any(k in mat.name.lower() for k in CLOUD_MAT_KEYWORDS):
            continue
        changed = False
        for node in mat.node_tree.nodes:
            if node.type in ("PRINCIPLED_VOLUME", "VOLUME_PRINCIPLED"):
                node.inputs["Color"].default_value = (0.55, 0.62, 0.78, 1.0)
                if "Absorption Color" in node.inputs:
                    node.inputs["Absorption Color"].default_value = (0.04, 0.05, 0.09, 1.0)
                if "Anisotropy" in node.inputs:
                    node.inputs["Anisotropy"].default_value = 0.60
                if "Emission Color" in node.inputs:
                    node.inputs["Emission Color"].default_value = (0.36, 0.44, 0.65, 1.0)
                # Kalikan Emission Strength dengan Density agar batas kotak volume tidak ikut menyala!
                if "Emission Strength" in node.inputs and "Density" in node.inputs:
                    em_in = node.inputs["Emission Strength"]
                    den_in = node.inputs["Density"]
                    if den_in.is_linked:
                        mul = mat.node_tree.nodes.new("ShaderNodeMath")
                        mul.operation = "MULTIPLY"
                        mul.inputs[1].default_value = 0.35
                        mat.node_tree.links.new(den_in.links[0].from_socket, mul.inputs[0])
                        mat.node_tree.links.new(mul.outputs["Value"], em_in)
                    else:
                        em_in.default_value = 0.0
                changed = True
            elif node.type == "BSDF_PRINCIPLED":
                node.inputs["Base Color"].default_value = (0.36, 0.42, 0.58, 1.0)
                if "Emission Color" in node.inputs:
                    node.inputs["Emission Color"].default_value = (0.28, 0.35, 0.52, 1.0)
                if "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = 0.06
                changed = True
        if changed:
            fixed.append(mat.name)
    return fixed


def setup_blue_hour_world(scene, out_col, hero_center, scbd_meshes, stadium_obj):
    world = bpy.data.worlds.get("KIC_BlueHour_World") or bpy.data.worlds.new("KIC_BlueHour_World")
    world.use_nodes = True
    scene.world = world

    nt = world.node_tree
    nt.nodes.clear()
    links = nt.links

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1100, 0)

    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-880, 180)
    links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-560, 260)
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.045, 0.032, 0.042, 1.0)
    cr.elements[1].position = 0.045
    cr.elements[1].color = (0.620, 0.260, 0.085, 1.0)
    e_mid = cr.elements.new(0.14)
    e_mid.color = (0.095, 0.120, 0.245, 1.0)
    e_hi = cr.elements.new(0.38)
    e_hi.color = (0.035, 0.068, 0.165, 1.0)
    e_top = cr.elements.new(0.75)
    e_top.color = (0.012, 0.022, 0.065, 1.0)

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.location = (-720, 240)
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = -0.03
    map_z.inputs["From Max"].default_value = 0.65
    map_z.inputs["To Min"].default_value = 0.0
    map_z.inputs["To Max"].default_value = 1.0
    links.new(sep_xyz.outputs["Z"], map_z.inputs["Value"])
    links.new(map_z.outputs["Result"], ramp.inputs["Fac"])

    cloud_noise = nt.nodes.new("ShaderNodeTexNoise")
    cloud_noise.location = (-880, -80)
    cloud_noise.inputs["Scale"].default_value = 3.2
    cloud_noise.inputs["Detail"].default_value = 6.0
    cloud_noise.inputs["Roughness"].default_value = 0.58
    links.new(tex_coord.outputs["Generated"], cloud_noise.inputs["Vector"])

    cloud_mask = nt.nodes.new("ShaderNodeMapRange")
    cloud_mask.location = (-660, -80)
    cloud_mask.interpolation_type = "SMOOTHSTEP"
    cloud_mask.inputs["From Min"].default_value = 0.50
    cloud_mask.inputs["From Max"].default_value = 0.78
    cloud_mask.inputs["To Min"].default_value = 0.0
    cloud_mask.inputs["To Max"].default_value = 0.35
    links.new(cloud_noise.outputs["Fac"], cloud_mask.inputs["Value"])

    cloud_band = nt.nodes.new("ShaderNodeMapRange")
    cloud_band.location = (-660, -280)
    cloud_band.interpolation_type = "SMOOTHSTEP"
    cloud_band.inputs["From Min"].default_value = 0.03
    cloud_band.inputs["From Max"].default_value = 0.45
    cloud_band.inputs["To Min"].default_value = 1.0
    cloud_band.inputs["To Max"].default_value = 0.15
    links.new(sep_xyz.outputs["Z"], cloud_band.inputs["Value"])

    cloud_fac = nt.nodes.new("ShaderNodeMath")
    cloud_fac.operation = "MULTIPLY"
    cloud_fac.use_clamp = True
    cloud_fac.location = (-440, -140)
    links.new(cloud_mask.outputs["Result"], cloud_fac.inputs[0])
    links.new(cloud_band.outputs["Result"], cloud_fac.inputs[1])

    mix_clouds = nt.nodes.new("ShaderNodeMix")
    mix_clouds.data_type = "RGBA"
    mix_clouds.location = (-260, 180)
    mix_clouds.inputs[7].default_value = (0.18, 0.14, 0.22, 1.0)
    links.new(cloud_fac.outputs["Value"], mix_clouds.inputs[0])
    links.new(ramp.outputs["Color"], mix_clouds.inputs[6])

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-560, -480)
    sky_types = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
    for candidate in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING"):
        if candidate in sky_types:
            sky.sky_type = candidate
            break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(SUN_ELEVATION_DEG)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.6
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.4
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 2.8

    if hasattr(sky, "sun_rotation"):
        view_dir = get_hero_target_direction(scene, hero_center, hero_center)
        sky.sun_rotation = math.atan2(view_dir.x, view_dir.y) + math.radians(18.0)

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.location = (0, 120)
    mix_sky.inputs[0].default_value = 0.24
    links.new(mix_clouds.outputs[2], mix_sky.inputs[6])
    links.new(sky.outputs["Color"], mix_sky.inputs[7])

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (220, 120)
    bg.inputs["Strength"].default_value = WORLD_STRENGTH
    links.new(mix_sky.outputs[2], bg.inputs["Color"])

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (430, 120)
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    hidden_suns, hidden_haze = hide_conflicting_suns_and_haze(scene, out_col)
    fixed_clouds = fix_dark_clouds()

    ref_pts = [hero_center]
    if stadium_obj is not None:
        s_lo, s_hi, _, _ = hierarchy_bbox(stadium_obj)
        ref_pts.extend([s_lo, s_hi])
    for m in scbd_meshes:
        m_lo, m_hi, _, _ = world_bbox(m)
        ref_pts.extend([m_lo, m_hi])

    min_x = min(p.x for p in ref_pts) - 120.0
    max_x = max(p.x for p in ref_pts) + 120.0
    min_y = min(p.y for p in ref_pts) - 120.0
    max_y = max(p.y for p in ref_pts) + 120.0
    min_z = min(p.z for p in ref_pts) - 10.0
    max_z = max(max(p.z for p in ref_pts) + 140.0, hero_center.z + 180.0)

    haze_mat = get_or_create_material("KIC_BlueHour_VolumetricHaze")
    hnt = haze_mat.node_tree
    hnt.nodes.clear()
    h_geom = hnt.nodes.new("ShaderNodeNewGeometry")
    h_geom.location = (-600, 0)
    h_sep = hnt.nodes.new("ShaderNodeSeparateXYZ")
    h_sep.location = (-400, 0)
    h_fade = hnt.nodes.new("ShaderNodeMapRange")
    h_fade.location = (-180, 0)
    h_fade.interpolation_type = "SMOOTHSTEP"
    h_fade.clamp = True
    h_fade.inputs["From Min"].default_value = min_z
    h_fade.inputs["From Max"].default_value = max_z
    h_fade.inputs["To Min"].default_value = HAZE_DENSITY
    h_fade.inputs["To Max"].default_value = 0.0
    hnt.links.new(h_geom.outputs["Position"], h_sep.inputs["Vector"])
    hnt.links.new(h_sep.outputs["Z"], h_fade.inputs["Value"])

    vol = hnt.nodes.new("ShaderNodeVolumePrincipled")
    vol.location = (80, 0)
    vol.inputs["Color"].default_value = (*HAZE_COLOR, 1.0)
    vol.inputs["Anisotropy"].default_value = HAZE_ANISOTROPY
    hnt.links.new(h_fade.outputs["Result"], vol.inputs["Density"])

    h_out = hnt.nodes.new("ShaderNodeOutputMaterial")
    h_out.location = (360, 0)
    hnt.links.new(vol.outputs["Volume"], h_out.inputs["Volume"])

    bm = bmesh.new()
    verts = [
        bm.verts.new((min_x, min_y, min_z)),
        bm.verts.new((max_x, min_y, min_z)),
        bm.verts.new((max_x, max_y, min_z)),
        bm.verts.new((min_x, max_y, min_z)),
        bm.verts.new((min_x, min_y, max_z)),
        bm.verts.new((max_x, min_y, max_z)),
        bm.verts.new((max_x, max_y, max_z)),
        bm.verts.new((min_x, max_y, max_z)),
    ]
    for f in (
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ):
        bm.faces.new([verts[i] for i in f])
    haze_mesh = bpy.data.meshes.new("KIC_BlueHour_HazeBox_Mesh")
    bm.to_mesh(haze_mesh)
    bm.free()
    haze_mesh.materials.append(haze_mat)

    haze_obj = bpy.data.objects.new("KIC_BlueHour_HazeBox", haze_mesh)
    out_col.objects.link(haze_obj)
    haze_obj.display_type = "WIRE"
    haze_obj.hide_select = True
    return hidden_suns, hidden_haze, sky.sky_type, fixed_clouds


# ==============================================================================
# 2. HERO LIGHTING GARUDA + MONAS ACCENT + STADIUM RIGHT FILL
# ==============================================================================
def _attach_track_to(light_obj, target_obj):
    con = light_obj.constraints.new(type="TRACK_TO")
    con.name = "KIC_Track_Target"
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"


def _create_area_light(name, out_col, loc, color, energy, size_x, size_y=None, spread_deg=None, volume_factor=0.0):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.color = color
    ldata.energy = energy
    if size_y is not None:
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
    else:
        ldata.shape = "DISK"
        ldata.size = size_x
    if spread_deg is not None and hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    if hasattr(ldata, "volume_factor"):
        ldata.volume_factor = volume_factor
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    out_col.objects.link(lobj)
    lobj.location = loc
    return lobj


def setup_hero_garuda_lighting(scene, out_col, hero_obj, stadium_obj):
    """3 lampu hero Garuda (dikoreksi agar bulu perunggu-emas tidak overexposed) + fill stadion + Monas."""
    count = 0
    if hero_obj is not None:
        h_lo, h_hi, h_center, h_size = hierarchy_bbox(hero_obj)
        radius = max(h_size.x, h_size.y, h_size.z, 2.0) * 0.5

        if stadium_obj is not None:
            s_lo, s_hi, s_center, s_size = hierarchy_bbox(stadium_obj)
            stadium_top_z = min(s_hi.z, h_lo.z - 0.5)
        else:
            s_center = h_center - Vector((0.0, 0.0, radius * 0.8))
            s_size = Vector((20.0, 20.0, 8.0))
            stadium_top_z = h_lo.z - max(2.0, radius * 0.35)

        fwd = get_hero_target_direction(scene, h_center, s_center)
        right = Vector((fwd.y, -fwd.x, 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))

        # a) Strong Golden Rim Light (diturunkan ~42% dari 18000 -> 10500 base)
        rim_dist = max(14.0, radius * 1.9)
        rim_loc = h_center + fwd * rim_dist - right * (radius * 0.55) + up * (radius * 1.15)
        rim_energy = 10500.0 * ((rim_dist / 10.0) ** 2)
        rim = _create_area_light(
            "KIC_Hero_Golden_Rim", out_col, rim_loc,
            color=RIM_COLOR, energy=rim_energy,
            size_x=max(6.0, radius * 1.2), size_y=max(3.5, radius * 0.7),
            spread_deg=48.0, volume_factor=0.04,
        )
        _attach_track_to(rim, hero_obj)

        # b) Soft Key Light (diturunkan ~52% dari 7500 -> 3600 base)
        key_dist = max(16.0, radius * 2.1)
        key_loc = h_center - fwd * (key_dist * 0.78) + right * (key_dist * 0.68) + up * (radius * 1.10)
        key_energy = 3600.0 * ((key_dist / 10.0) ** 2)
        key = _create_area_light(
            "KIC_Hero_Soft_Key", out_col, key_loc,
            color=KEY_COLOR, energy=key_energy,
            size_x=max(10.0, radius * 1.55), size_y=max(8.0, radius * 1.15),
            spread_deg=72.0, volume_factor=0.0,
        )
        _attach_track_to(key, hero_obj)

        # c) Stadium Up-Bounce Light (3400 base)
        bounce_z = max(stadium_top_z, h_center.z - max(18.0, radius * 1.8))
        bounce_loc = Vector((h_center.x, h_center.y, bounce_z)) - fwd * (radius * 0.25)
        bounce_dist = max(3.0, (h_center - bounce_loc).length)
        bounce_energy = 3400.0 * ((bounce_dist / 10.0) ** 2)
        bounce = _create_area_light(
            "KIC_Hero_Stadium_Bounce", out_col, bounce_loc,
            color=BOUNCE_COLOR, energy=bounce_energy,
            size_x=max(12.0, radius * 2.0), size_y=max(10.0, radius * 1.6),
            spread_deg=95.0, volume_factor=0.0,
        )
        _attach_track_to(bounce, hero_obj)
        count += 3

        if USE_LIGHT_LINKING and hasattr(rim, "light_linking"):
            link_col = bpy.data.collections.get("KIC | Hero Light Receiver")
            if link_col is None:
                link_col = bpy.data.collections.new("KIC | Hero Light Receiver")
                bpy.context.scene.collection.children.link(link_col)
            for o in list(link_col.objects):
                link_col.objects.unlink(o)
            stack = [hero_obj]
            seen = set()
            while stack:
                cur = stack.pop()
                if cur.name in seen:
                    continue
                seen.add(cur.name)
                if cur.type == "MESH":
                    link_col.objects.link(cur)
                stack.extend(cur.children)
            if len(link_col.objects) > 0:
                for lobj in (rim, key, bounce):
                    lobj.light_linking.receiver_collection = link_col

        # d) Stadium Front-Right Fill (mengangkat sisi kanan dinding kisi-kisi stadion yang gelap)
        if stadium_obj is not None:
            fill_loc = s_center - fwd * max(16.0, s_size.y * 0.95) - right * max(14.0, s_size.x * 0.85) + up * (s_size.z * 0.35)
            st_fill = _create_area_light(
                "KIC_Stadium_Right_Fill", out_col, fill_loc,
                color=(1.0, 0.72, 0.44), energy=9500.0,
                size_x=18.0, size_y=10.0,
                spread_deg=85.0, volume_factor=0.0,
            )
            _attach_track_to(st_fill, stadium_obj)
            count += 1
    else:
        print("[PERINGATAN] Objek Garuda tidak ditemukan; hero lighting dilewati.")

    # e) Monas Gold Accent Light (agar lidah api emas Monas berkilau hangat di Shot Kota)
    monas_flame = find_object_with_fallbacks(MONAS_FLAME_NAME, MONAS_FALLBACKS, prefer_mesh=False)
    if monas_flame is not None:
        _, _, m_center, _ = hierarchy_bbox(monas_flame)
        m_loc = m_center + Vector((6.0, -7.0, 4.5))
        m_light = _create_area_light(
            "KIC_Monas_Gold_Accent", out_col, m_loc,
            color=(1.0, 0.76, 0.32), energy=2200.0,
            size_x=4.5, size_y=4.5,
            spread_deg=55.0, volume_factor=0.02,
        )
        _attach_track_to(m_light, monas_flame)
        count += 1

    return count


# ==============================================================================
# 3. PERBAIKAN GEDUNG SCBD (4 VARIASI SHADER + PARAPET DARI FACE ATAP ASLI)
# ==============================================================================
def _add_box_bm(bm, center, size_xyz, rot_z=0.0):
    mat = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_edge_strip_bm(bm, p0, p1, width, height):
    """Buat strip parapet mengikuti tepi polygon atap asli (p0 -> p1)."""
    diff = p1 - p0
    horiz = Vector((diff.x, diff.y, 0.0))
    length = horiz.length
    if length < 0.25:
        return
    mid = (p0 + p1) * 0.5 + Vector((0.0, 0.0, height * 0.5))
    angle = math.atan2(horiz.y, horiz.x)
    mat = Matrix.Translation(mid) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((length + width * 0.5, width, height, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def _add_cone_bm(bm, base_center, height, r_bottom, r_top, segments=6):
    mat = Matrix.Translation(base_center + Vector((0.0, 0.0, height * 0.5)))
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=r_bottom, radius2=r_top, depth=height, matrix=mat,
    )


def _add_sphere_bm(bm, center, radius, u_seg=6, v_seg=4):
    mat = Matrix.Translation(center)
    bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=radius, matrix=mat)


def create_curtain_wall_variant(name, floor_height, glass_col, frame_col, frame_metal, lit_ratio, em_range, bay_mult=0.58, mullion_from=0.415, mech_period=16.0):
    """Buat satu varian Procedural Curtain-Wall Skyscraper Shader realistis."""
    mat = get_or_create_material(name)
    nt = mat.node_tree
    nt.nodes.clear()
    links = nt.links

    bay_width = floor_height * bay_mult

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-1380, -340)

    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-1160, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Triplanar wall-axis projection (hindari garis jendela diagonal)
    sep_norm_tri = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_norm_tri.location = (-1160, 360)
    links.new(geom.outputs["Normal"], sep_norm_tri.inputs["Vector"])

    nx_abs = nt.nodes.new("ShaderNodeMath")
    nx_abs.operation = "ABSOLUTE"
    nx_abs.location = (-980, 420)
    links.new(sep_norm_tri.outputs["X"], nx_abs.inputs[0])

    ny_abs = nt.nodes.new("ShaderNodeMath")
    ny_abs.operation = "ABSOLUTE"
    ny_abs.location = (-980, 290)
    links.new(sep_norm_tri.outputs["Y"], ny_abs.inputs[0])

    pick_y = nt.nodes.new("ShaderNodeMath")
    pick_y.operation = "GREATER_THAN"
    pick_y.location = (-840, 350)
    links.new(nx_abs.outputs["Value"], pick_y.inputs[0])
    links.new(ny_abs.outputs["Value"], pick_y.inputs[1])

    horiz_pick = nt.nodes.new("ShaderNodeMix")
    horiz_pick.data_type = "FLOAT"
    horiz_pick.location = (-940, 180)
    links.new(pick_y.outputs["Value"], horiz_pick.inputs[0])
    links.new(sep_pos.outputs["X"], horiz_pick.inputs[2])
    links.new(sep_pos.outputs["Y"], horiz_pick.inputs[3])

    u_scale = nt.nodes.new("ShaderNodeMath")
    u_scale.operation = "DIVIDE"
    u_scale.location = (-760, 240)
    u_scale.inputs[1].default_value = bay_width
    links.new(horiz_pick.outputs[0], u_scale.inputs[0])

    v_scale = nt.nodes.new("ShaderNodeMath")
    v_scale.operation = "DIVIDE"
    v_scale.location = (-760, 40)
    v_scale.inputs[1].default_value = floor_height
    links.new(sep_pos.outputs["Z"], v_scale.inputs[0])

    u_frac = nt.nodes.new("ShaderNodeMath")
    u_frac.operation = "FRACT"
    u_frac.location = (-560, 320)
    links.new(u_scale.outputs["Value"], u_frac.inputs[0])

    v_frac = nt.nodes.new("ShaderNodeMath")
    v_frac.operation = "FRACT"
    v_frac.location = (-560, 120)
    links.new(v_scale.outputs["Value"], v_frac.inputs[0])

    # Mullions vertikal
    u_dist = nt.nodes.new("ShaderNodeMath")
    u_dist.operation = "SUBTRACT"
    u_dist.location = (-380, 320)
    u_dist.inputs[1].default_value = 0.5
    links.new(u_frac.outputs["Value"], u_dist.inputs[0])

    u_abs = nt.nodes.new("ShaderNodeMath")
    u_abs.operation = "ABSOLUTE"
    u_abs.location = (-220, 320)
    links.new(u_dist.outputs["Value"], u_abs.inputs[0])

    u_glass = nt.nodes.new("ShaderNodeMapRange")
    u_glass.location = (-40, 340)
    u_glass.clamp = True
    u_glass.inputs["From Min"].default_value = mullion_from
    u_glass.inputs["From Max"].default_value = mullion_from + 0.025
    u_glass.inputs["To Min"].default_value = 1.0
    u_glass.inputs["To Max"].default_value = 0.0
    links.new(u_abs.outputs["Value"], u_glass.inputs["Value"])

    # Spandrel horizontal
    v_dist = nt.nodes.new("ShaderNodeMath")
    v_dist.operation = "SUBTRACT"
    v_dist.location = (-380, 120)
    v_dist.inputs[1].default_value = 0.5
    links.new(v_frac.outputs["Value"], v_dist.inputs[0])

    v_abs = nt.nodes.new("ShaderNodeMath")
    v_abs.operation = "ABSOLUTE"
    v_abs.location = (-220, 120)
    links.new(v_dist.outputs["Value"], v_abs.inputs[0])

    v_glass = nt.nodes.new("ShaderNodeMapRange")
    v_glass.location = (-40, 120)
    v_glass.clamp = True
    v_glass.inputs["From Min"].default_value = 0.31
    v_glass.inputs["From Max"].default_value = 0.35
    v_glass.inputs["To Min"].default_value = 1.0
    v_glass.inputs["To Max"].default_value = 0.0
    links.new(v_abs.outputs["Value"], v_glass.inputs["Value"])

    # Gradasi vertikal dalam tiap panel (ilusi kedalaman plafon/tirai)
    pane_depth = nt.nodes.new("ShaderNodeMapRange")
    pane_depth.location = (-40, -20)
    pane_depth.clamp = True
    pane_depth.inputs["From Min"].default_value = 0.15
    pane_depth.inputs["From Max"].default_value = 0.85
    pane_depth.inputs["To Min"].default_value = 0.45
    pane_depth.inputs["To Max"].default_value = 1.0
    links.new(v_frac.outputs["Value"], pane_depth.inputs["Value"])

    # Hanya permukaan vertikal yang menjadi kaca
    n_abs_z = nt.nodes.new("ShaderNodeMath")
    n_abs_z.operation = "ABSOLUTE"
    n_abs_z.location = (-380, -80)
    links.new(sep_norm_tri.outputs["Z"], n_abs_z.inputs[0])

    is_wall = nt.nodes.new("ShaderNodeMapRange")
    is_wall.location = (-200, -140)
    is_wall.clamp = True
    is_wall.inputs["From Min"].default_value = 0.35
    is_wall.inputs["From Max"].default_value = 0.55
    is_wall.inputs["To Min"].default_value = 1.0
    is_wall.inputs["To Max"].default_value = 0.0
    links.new(n_abs_z.outputs["Value"], is_wall.inputs["Value"])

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

    # White noise diskrit per ruangan kantor
    u_floor = nt.nodes.new("ShaderNodeMath")
    u_floor.operation = "FLOOR"
    u_floor.location = (-560, -280)
    links.new(u_scale.outputs["Value"], u_floor.inputs[0])

    v_floor = nt.nodes.new("ShaderNodeMath")
    v_floor.operation = "FLOOR"
    v_floor.location = (-560, -440)
    links.new(v_scale.outputs["Value"], v_floor.inputs[0])

    comb_cell = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_cell.location = (-360, -360)
    links.new(u_floor.outputs["Value"], comb_cell.inputs["X"])
    links.new(v_floor.outputs["Value"], comb_cell.inputs["Y"])
    links.new(obj_info.outputs["Random"], comb_cell.inputs["Z"])

    wn_lit = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn_lit.noise_dimensions = "3D"
    wn_lit.location = (-160, -360)
    links.new(comb_cell.outputs["Vector"], wn_lit.inputs["Vector"])

    comb_col = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_col.location = (-360, -560)
    links.new(v_floor.outputs["Value"], comb_col.inputs["X"])
    links.new(u_floor.outputs["Value"], comb_col.inputs["Y"])
    links.new(obj_info.outputs["Random"], comb_col.inputs["Z"])

    wn_temp = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn_temp.noise_dimensions = "3D"
    wn_temp.location = (-160, -560)
    links.new(comb_col.outputs["Vector"], wn_temp.inputs["Vector"])

    lit_thresh = nt.nodes.new("ShaderNodeMapRange")
    lit_thresh.location = (60, -340)
    lit_thresh.clamp = True
    lit_thresh.inputs["From Min"].default_value = 1.0 - lit_ratio
    lit_thresh.inputs["From Max"].default_value = (1.0 - lit_ratio) + 0.05
    lit_thresh.inputs["To Min"].default_value = 0.0
    lit_thresh.inputs["To Max"].default_value = 1.0
    links.new(wn_lit.outputs["Value"], lit_thresh.inputs["Value"])

    room_int = nt.nodes.new("ShaderNodeMapRange")
    room_int.location = (60, -540)
    room_int.clamp = True
    room_int.inputs["From Min"].default_value = 0.0
    room_int.inputs["From Max"].default_value = 1.0
    room_int.inputs["To Min"].default_value = em_range[0]
    room_int.inputs["To Max"].default_value = em_range[1]
    links.new(wn_temp.outputs["Value"], room_int.inputs["Value"])

    # Lantai mekanikal gelap periodik
    mech_mod = nt.nodes.new("ShaderNodeMath")
    mech_mod.operation = "FLOORED_MODULO"
    mech_mod.location = (-360, -720)
    mech_mod.inputs[1].default_value = mech_period
    links.new(v_floor.outputs["Value"], mech_mod.inputs[0])

    not_mech = nt.nodes.new("ShaderNodeMath")
    not_mech.operation = "GREATER_THAN"
    not_mech.location = (-160, -720)
    not_mech.inputs[1].default_value = 0.5
    links.new(mech_mod.outputs["Value"], not_mech.inputs[0])

    # Lobby hangat halus di lantai dasar (Z < 4.5)
    lobby_mask = nt.nodes.new("ShaderNodeMapRange")
    lobby_mask.location = (-160, -900)
    lobby_mask.clamp = True
    lobby_mask.inputs["From Min"].default_value = 0.0
    lobby_mask.inputs["From Max"].default_value = 4.5
    lobby_mask.inputs["To Min"].default_value = 0.65
    lobby_mask.inputs["To Max"].default_value = 0.0
    links.new(sep_pos.outputs["Z"], lobby_mask.inputs["Value"])

    em_raw = nt.nodes.new("ShaderNodeMath")
    em_raw.operation = "MULTIPLY"
    em_raw.location = (240, -340)
    links.new(lit_thresh.outputs["Result"], em_raw.inputs[0])
    links.new(room_int.outputs["Result"], em_raw.inputs[1])

    em_depth = nt.nodes.new("ShaderNodeMath")
    em_depth.operation = "MULTIPLY"
    em_depth.location = (340, -260)
    links.new(em_raw.outputs["Value"], em_depth.inputs[0])
    links.new(pane_depth.outputs["Result"], em_depth.inputs[1])

    em_no_mech = nt.nodes.new("ShaderNodeMath")
    em_no_mech.operation = "MULTIPLY"
    em_no_mech.location = (440, -260)
    links.new(em_depth.outputs["Value"], em_no_mech.inputs[0])
    links.new(not_mech.outputs["Value"], em_no_mech.inputs[1])

    em_with_lobby = nt.nodes.new("ShaderNodeMath")
    em_with_lobby.operation = "MAXIMUM"
    em_with_lobby.location = (540, -260)
    links.new(em_no_mech.outputs["Value"], em_with_lobby.inputs[0])
    links.new(lobby_mask.outputs["Result"], em_with_lobby.inputs[1])

    em_strength = nt.nodes.new("ShaderNodeMath")
    em_strength.operation = "MULTIPLY"
    em_strength.location = (640, -180)
    links.new(em_with_lobby.outputs["Value"], em_strength.inputs[0])
    links.new(glass_mask.outputs["Value"], em_strength.inputs[1])

    # Palet suhu warna hangat (2900K amber -> 4300K warm-white -> sedikit 5800K cyan-white)
    temp_ramp = nt.nodes.new("ShaderNodeValToRGB")
    temp_ramp.location = (280, -560)
    tcr = temp_ramp.color_ramp
    tcr.elements[0].position = 0.00
    tcr.elements[0].color = (1.00, 0.66, 0.30, 1.0)
    tcr.elements[1].position = 0.72
    tcr.elements[1].color = (0.95, 0.90, 0.80, 1.0)
    te_cool = tcr.elements.new(0.95)
    te_cool.color = (0.70, 0.86, 1.00, 1.0)
    links.new(wn_temp.outputs["Value"], temp_ramp.inputs["Fac"])

    glass_rough = nt.nodes.new("ShaderNodeMapRange")
    glass_rough.location = (300, -80)
    glass_rough.clamp = True
    glass_rough.inputs["From Min"].default_value = 0.0
    glass_rough.inputs["From Max"].default_value = 1.0
    glass_rough.inputs["To Min"].default_value = 0.06
    glass_rough.inputs["To Max"].default_value = 0.12
    links.new(wn_temp.outputs["Value"], glass_rough.inputs["Value"])

    base_mix = nt.nodes.new("ShaderNodeMix")
    base_mix.data_type = "RGBA"
    base_mix.location = (560, 220)
    base_mix.inputs[6].default_value = (*frame_col, 1.0)
    base_mix.inputs[7].default_value = (*glass_col, 1.0)
    links.new(glass_mask.outputs["Value"], base_mix.inputs[0])

    metal_mix = nt.nodes.new("ShaderNodeMapRange")
    metal_mix.location = (560, 80)
    metal_mix.clamp = True
    metal_mix.inputs["From Min"].default_value = 0.0
    metal_mix.inputs["From Max"].default_value = 1.0
    metal_mix.inputs["To Min"].default_value = frame_metal
    metal_mix.inputs["To Max"].default_value = 0.06
    links.new(glass_mask.outputs["Value"], metal_mix.inputs["Value"])

    rough_mix = nt.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.location = (560, -40)
    rough_mix.inputs[2].default_value = 0.34
    links.new(glass_mask.outputs["Value"], rough_mix.inputs[0])
    links.new(glass_rough.outputs["Result"], rough_mix.inputs[3])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 100)
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    links.new(base_mix.outputs[2], bsdf.inputs["Base Color"])
    links.new(metal_mix.outputs["Result"], bsdf.inputs["Metallic"])
    links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])
    if "Emission Color" in bsdf.inputs:
        links.new(temp_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        links.new(em_strength.outputs["Value"], bsdf.inputs["Emission Strength"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1140, 100)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_roof_details_from_top_faces(obj, max_z, floor_h, rng, bm_parapet, bm_antenna, bm_beacon, add_antenna):
    """Bangun parapet, HVAC & antena mengikuti POLYGON ATAP ASLI (anti topi datar melayang)."""
    mw = obj.matrix_world
    rot_m = mw.to_3x3().normalized()
    mesh = obj.data
    z_cutoff = max_z - max(1.5, floor_h * 1.4)

    top_polys = []
    for poly in mesh.polygons:
        wn = rot_m @ poly.normal
        if wn.z > 0.85:
            wc = mw @ poly.center
            if wc.z >= z_cutoff:
                top_polys.append((poly, wc))

    if not top_polys:
        # Gedung beratap miring / mahkota runcing: jangan pasang parapet datar!
        if add_antenna:
            verts_w = [mw @ v.co for v in mesh.vertices]
            apex = max(verts_w, key=lambda p: p.z)
            ant_h = max(3.5, min(14.0, rng.uniform(5.0, 12.0)))
            _add_cone_bm(bm_antenna, apex, ant_h, 0.14, 0.03, segments=6)
            _add_sphere_bm(bm_beacon, apex + Vector((0.0, 0.0, ant_h + 0.15)), 0.18)
            return False, True
        return False, False

    # Cari tepi batas (boundary edge) dari kumpulan top_polys
    edge_count = {}
    edge_verts = {}
    roof_verts_w = []
    for poly, _ in top_polys:
        v_ids = list(poly.vertices)
        for i in range(len(v_ids)):
            a, b = v_ids[i], v_ids[(i + 1) % len(v_ids)]
            key = (min(a, b), max(a, b))
            edge_count[key] = edge_count.get(key, 0) + 1
            if key not in edge_verts:
                edge_verts[key] = (mw @ mesh.vertices[a].co, mw @ mesh.vertices[b].co)
        for vi in v_ids:
            roof_verts_w.append(mw @ mesh.vertices[vi].co)

    roof_center = sum(roof_verts_w, Vector((0.0, 0.0, 0.0))) / len(roof_verts_w)
    p_w = rng.uniform(0.22, 0.35)
    p_h = rng.uniform(0.42, 0.72)

    for key, cnt in edge_count.items():
        if cnt == 1:
            p0, p1 = edge_verts[key]
            # Geser sedikit ke dalam menuju centroid atap agar menempel rapi
            d0 = roof_center - p0
            d1 = roof_center - p1
            d0.z = d1.z = 0.0
            q0 = p0 + (d0.normalized() * (p_w * 0.65) if d0.length > 0.5 else Vector())
            q1 = p1 + (d1.normalized() * (p_w * 0.65) if d1.length > 0.5 else Vector())
            _add_edge_strip_bm(bm_parapet, q0, q1, p_w, p_h)

    # Pilih polygon atap terbesar untuk tempat HVAC (strictly inside polygon centroid)
    best_poly, best_center = max(top_polys, key=lambda item: item[0].area)
    bp_verts = [mw @ mesh.vertices[vi].co for vi in best_poly.vertices]
    span_x = max(v.x for v in bp_verts) - min(v.x for v in bp_verts)
    span_y = max(v.y for v in bp_verts) - min(v.y for v in bp_verts)
    min_span = min(span_x, span_y)

    if min_span >= 3.0:
        n_hvac = 1 if min_span < 9.0 else 2
        for idx in range(n_hvac):
            hw = rng.uniform(0.18, 0.28) * span_x
            hd = rng.uniform(0.18, 0.28) * span_y
            hh = rng.uniform(0.65, 1.55)
            ox = best_center.x + (0.0 if n_hvac == 1 else (-0.18 if idx == 0 else 0.18) * span_x)
            oy = best_center.y + (0.0 if n_hvac == 1 else rng.uniform(-0.10, 0.10) * span_y)
            _add_box_bm(bm_parapet, Vector((ox, oy, best_center.z + hh * 0.5)), (hw, hd, hh))

    did_ant = False
    if add_antenna:
        ant_h = max(3.5, min(14.0, rng.uniform(5.5, 13.0)))
        _add_cone_bm(bm_antenna, best_center, ant_h, 0.14, 0.03, segments=6)
        _add_sphere_bm(bm_beacon, best_center + Vector((0.0, 0.0, ant_h + 0.15)), 0.18)
        did_ant = True

    return True, did_ant


def overhaul_scbd_buildings(out_col, scbd_meshes):
    if not scbd_meshes:
        print(f"[PERINGATAN] Koleksi '{SCBD_COLLECTION_NAME}' kosong atau tidak ditemukan.")
        return 0, 0, 0, 0.0, 0

    rng = random.Random(RANDOM_SEED)
    heights = []
    footprints = []
    for obj in scbd_meshes:
        lo, hi, center, size = world_bbox(obj)
        heights.append(size.z)
        footprints.append((obj, lo, hi, center, size))

    sorted_h = sorted(heights)
    p90_h = sorted_h[min(len(sorted_h) - 1, int(len(sorted_h) * 0.90))]
    ant_cutoff = sorted_h[min(len(sorted_h) - 1, int(len(sorted_h) * ANTENNA_HEIGHT_PERCENTILE))]

    if FLOOR_HEIGHT_OVERRIDE is not None:
        floor_h = float(FLOOR_HEIGHT_OVERRIDE)
    else:
        floor_h = max(0.72, min(2.2, p90_h / TARGET_FLOORS_TALL))

    # 4 varian shader arsitektural berbeda agar 508 menara tidak seragam
    variants = [
        create_curtain_wall_variant(
            "KIC_CurtainWall_BlueGlass", floor_h,
            glass_col=(0.010, 0.022, 0.042), frame_col=(0.024, 0.030, 0.040),
            frame_metal=0.88, lit_ratio=LIT_WINDOW_RATIO, em_range=(0.45, 1.05),
            bay_mult=0.58, mullion_from=0.42, mech_period=16.0,
        ),
        create_curtain_wall_variant(
            "KIC_CurtainWall_WarmBronze", floor_h * 1.05,
            glass_col=(0.022, 0.018, 0.015), frame_col=(0.048, 0.036, 0.028),
            frame_metal=0.82, lit_ratio=LIT_WINDOW_RATIO + 0.02, em_range=(0.50, 1.15),
            bay_mult=0.56, mullion_from=0.40, mech_period=14.0,
        ),
        create_curtain_wall_variant(
            "KIC_CurtainWall_DarkCharcoal", floor_h * 0.96,
            glass_col=(0.008, 0.012, 0.020), frame_col=(0.018, 0.020, 0.025),
            frame_metal=0.75, lit_ratio=max(0.12, LIT_WINDOW_RATIO - 0.03), em_range=(0.45, 0.95),
            bay_mult=0.62, mullion_from=0.43, mech_period=18.0,
        ),
        create_curtain_wall_variant(
            "KIC_CurtainWall_SteelFins", floor_h * 1.02,
            glass_col=(0.014, 0.022, 0.032), frame_col=(0.055, 0.060, 0.068),
            frame_metal=0.92, lit_ratio=LIT_WINDOW_RATIO - 0.01, em_range=(0.45, 1.05),
            bay_mult=0.52, mullion_from=0.38, mech_period=15.0,
        ),
    ]

    parapet_mat = make_principled_material("KIC_SCBD_Parapet_HVAC", (0.042, 0.046, 0.054), metallic=0.35, roughness=0.58)
    antenna_mat = make_principled_material("KIC_SCBD_Antenna_Metal", (0.18, 0.19, 0.22), metallic=0.90, roughness=0.32)
    beacon_mat = make_principled_material(
        "KIC_SCBD_AviationBeacon_Red", (1.0, 0.06, 0.03),
        metallic=0.0, roughness=0.2, emission_color=(1.0, 0.05, 0.02), emission_strength=6.5,
    )

    bm_parapet = bmesh.new()
    bm_antenna = bmesh.new()
    bm_beacon = bmesh.new()

    beveled_count = 0
    roof_count = 0
    antenna_count = 0

    for obj, lo, hi, center, size in footprints:
        min_xy = max(0.5, min(size.x, size.y))

        mod = obj.modifiers.get("KIC_Bevel")
        if mod is None:
            mod = obj.modifiers.new(name="KIC_Bevel", type="BEVEL")
        mod.width = max(0.05, min(0.16, min_xy * 0.010))
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30.0)
        mod.use_clamp_overlap = True
        beveled_count += 1

        # Pilih varian shader deterministik berdasarkan nama gedung
        h_idx = int(hashlib.md5(obj.name.encode("utf-8")).hexdigest(), 16) % len(variants)
        facade_mat = variants[h_idx]
        if len(obj.data.materials) == 0:
            obj.data.materials.append(facade_mat)
        else:
            for idx, m in enumerate(obj.data.materials):
                m_name = m.name.lower() if m else ""
                if not any(kw in m_name for kw in PRESERVE_MAT_KEYWORDS):
                    obj.data.materials[idx] = facade_mat

        if size.z < MIN_BUILDING_HEIGHT:
            continue

        add_ant = (size.z >= ant_cutoff) and (rng.random() < 0.85)
        did_roof, did_ant = _build_roof_details_from_top_faces(
            obj, hi.z, floor_h, rng, bm_parapet, bm_antenna, bm_beacon, add_ant
        )
        if did_roof:
            roof_count += 1
        if did_ant:
            antenna_count += 1

    def _finalize_bm(bm, name, mat):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        out_col.objects.link(obj)
        return obj

    _finalize_bm(bm_parapet, "KIC_SCBD_Roof_Parapets_HVAC", parapet_mat)
    _finalize_bm(bm_antenna, "KIC_SCBD_Roof_Antennas", antenna_mat)
    _finalize_bm(bm_beacon, "KIC_SCBD_Roof_AviationBeacons", beacon_mat)

    return beveled_count, roof_count, antenna_count, floor_h, len(variants)


# ==============================================================================
# 4. JEJAK CAHAYA LALU LINTAS (TRAFFIC LIGHT TRAILS)
# ==============================================================================
def create_traffic_trails(out_col, stadium_obj):
    """Tambahkan garis tipis lampu depan putih-hangat & lampu rem merah di sekitar jalan GBK/SCBD."""
    rng = random.Random(RANDOM_SEED + 7)
    if stadium_obj is not None:
        s_lo, _, s_center, s_size = hierarchy_bbox(stadium_obj)
        ground_z = s_lo.z + 0.45
        cx, cy = s_center.x, s_center.y
        base_r = max(18.0, max(s_size.x, s_size.y) * 0.65)
    else:
        ground_z, cx, cy, base_r = 0.45, 0.0, 0.0, 25.0

    head_mat = make_principled_material(
        "KIC_Traffic_Headlight", (1.0, 0.90, 0.72),
        emission_color=(1.0, 0.88, 0.68), emission_strength=2.8,
    )
    tail_mat = make_principled_material(
        "KIC_Traffic_Taillight", (1.0, 0.14, 0.08),
        emission_color=(1.0, 0.12, 0.06), emission_strength=2.5,
    )

    bm_head = bmesh.new()
    bm_tail = bmesh.new()

    # Koridor lingkar sekitar plaza stadion + koridor lurus arah SCBD
    for i in range(44):
        ang = (i / 44.0) * math.tau + rng.uniform(-0.04, 0.04)
        rad = base_r + rng.uniform(1.5, 5.5)
        px = cx + math.cos(ang) * rad
        py = cy + math.sin(ang) * rad
        tan = ang + math.pi * 0.5
        length = rng.uniform(2.6, 6.2)
        target_bm = bm_head if (i % 2 == 0) else bm_tail
        _add_box_bm(target_bm, Vector((px, py, ground_z)), (length, 0.16, 0.06), rot_z=tan)

    for j in range(36):
        dist = rng.uniform(-220.0, 220.0)
        lane = rng.choice((-3.5, -1.8, 1.8, 3.5))
        length = rng.uniform(3.8, 9.5)
        px = cx + dist * 0.82 - lane * 0.57
        py = cy + 32.0 + dist * 0.57 + lane * 0.82
        rot = math.atan2(0.57, 0.82)
        target_bm = bm_head if lane > 0 else bm_tail
        _add_box_bm(target_bm, Vector((px, py, ground_z)), (length, 0.18, 0.06), rot_z=rot)

    def _finish(bm, name, mat):
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        obj = bpy.data.objects.new(name, me)
        out_col.objects.link(obj)
        return obj

    _finish(bm_head, "KIC_City_Traffic_Headlights", head_mat)
    _finish(bm_tail, "KIC_City_Traffic_Taillights", tail_mat)
    return 80


# ==============================================================================
# 5. POLES TENNIS INDOOR SENAYAN (TEKS) & PARTIKEL BARA API (EMBERS)
# ==============================================================================
def polish_signage_emission():
    adjusted = []
    seen_mats = set()

    def clamp_mat_emission(mat):
        if mat is None or not mat.use_nodes or mat.name in seen_mats:
            return False
        changed = False
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                cur = node.inputs["Emission Strength"].default_value
                if cur > SIGNAGE_EMISSION_STRENGTH:
                    node.inputs["Emission Strength"].default_value = SIGNAGE_EMISSION_STRENGTH
                    changed = True
            elif node.type == "EMISSION" and "Strength" in node.inputs:
                cur = node.inputs["Strength"].default_value
                if cur > SIGNAGE_EMISSION_STRENGTH:
                    node.inputs["Strength"].default_value = SIGNAGE_EMISSION_STRENGTH
                    changed = True
        if changed:
            seen_mats.add(mat.name)
        return changed

    for obj in bpy.data.objects:
        n_low = obj.name.lower()
        if any(k in n_low for k in SIGNAGE_KEYWORDS) and hasattr(obj.data, "materials"):
            for m in obj.data.materials:
                if clamp_mat_emission(m):
                    adjusted.append(m.name)
    for m in bpy.data.materials:
        if any(k in m.name.lower() for k in SIGNAGE_KEYWORDS):
            if clamp_mat_emission(m):
                adjusted.append(m.name)
    return adjusted


def polish_embers(hero_obj):
    import numpy as np

    rng = np.random.default_rng(RANDOM_SEED)
    touched = []

    if hero_obj is not None:
        _, _, h_center, h_size = hierarchy_bbox(hero_obj)
        clear_radius = max(h_size.x, h_size.y, h_size.z, 2.0) * EMBER_FACE_CLEARANCE_MULT
    else:
        h_center = None
        clear_radius = 0.0

    ember_objs = [
        o for o in bpy.data.objects
        if any(k in o.name.lower() for k in EMBER_KEYWORDS) and not o.name.startswith("KIC_")
    ]

    for obj in ember_objs:
        if obj.type == "MESH" and obj.data.attributes.get("besar") is not None:
            attr = obj.data.attributes["besar"]
            backup = obj.data.attributes.get("besar_backup_bh")
            n = len(attr.data)
            if n > 0:
                orig = np.empty(n, dtype=np.float32)
                if backup is None:
                    attr.data.foreach_get("value", orig)
                    backup = obj.data.attributes.new("besar_backup_bh", "FLOAT", "POINT")
                    backup.data.foreach_set("value", orig)
                    attr = obj.data.attributes["besar"]
                else:
                    backup.data.foreach_get("value", orig)

                med = float(np.median(orig)) if float(np.median(orig)) > 0 else 0.05
                scaled = med * np.clip(0.30 * np.exp(rng.normal(0.0, 0.55, n)), 0.08, 1.25)
                scaled[rng.random(n) > EMBER_KEEP_RATIO] = 0.0

                if h_center is not None and len(obj.data.vertices) == n:
                    mw = obj.matrix_world
                    for i, v in enumerate(obj.data.vertices):
                        if scaled[i] > 0.0 and ((mw @ v.co) - h_center).length < clear_radius:
                            scaled[i] = 0.0

                attr.data.foreach_set("value", scaled.astype(np.float32))
                obj.data.update()
                touched.append(f"{obj.name} (GN attr, {n} pts)")

        for ps in getattr(obj, "particle_systems", []):
            if any(k in (ps.name + " " + ps.settings.name + " " + obj.name).lower() for k in EMBER_KEYWORDS):
                st = ps.settings
                if "kic_bh_orig" not in st:
                    st["kic_bh_orig"] = [int(st.count), float(st.particle_size)]
                orig_count, orig_size = st["kic_bh_orig"]
                st.count = max(1, int(orig_count * EMBER_KEEP_RATIO))
                st.particle_size = orig_size * 0.45
                st.size_random = 0.90
                touched.append(f"{ps.name} (Particle)")

    loose = [o for o in ember_objs if o.type == "MESH" and not o.modifiers and not o.particle_systems]
    if len(loose) > 20:
        for obj in loose:
            s_val = float(np.clip(0.36 * math.exp(float(rng.normal(0.0, 0.55))), 0.12, 1.25))
            obj.delta_scale = (s_val, s_val, s_val)
            hide = rng.random() > EMBER_KEEP_RATIO
            if h_center is not None and (obj.matrix_world.translation - h_center).length < clear_radius:
                hide = True
            obj.hide_render = hide
            obj.hide_viewport = hide
        touched.append(f"{len(loose)} objek bara terpisah")

    return touched


# ==============================================================================
# 6. CYCLES, COLOR MANAGEMENT (AgX) & COMPOSITOR (FILM LOOK)
# ==============================================================================
def setup_cycles_and_color(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = TARGET_SAMPLES
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    if hasattr(scene.cycles, "denoising_input_passes"):
        try:
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        except TypeError:
            pass

    scene.view_settings.view_transform = "AgX"
    chosen_look = scene.view_settings.look
    for lk in ("AgX - Medium High Contrast", "AgX - High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = lk
            chosen_look = lk
            break
        except TypeError:
            continue
    return chosen_look


def setup_compositor(scene):
    if IS_BLENDER_4:
        scene.use_nodes = True
        nt = scene.node_tree
        nt.nodes.clear()
        out_node = nt.nodes.new("CompositorNodeComposite")
    else:
        nt = bpy.data.node_groups.get("KIC_BlueHour_Compositor")
        if nt is None:
            nt = bpy.data.node_groups.new("KIC_BlueHour_Compositor", "CompositorNodeTree")
        nt.nodes.clear()
        if not any(s.in_out == "OUTPUT" and s.name == "Image" for s in nt.interface.items_tree):
            nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = nt
        out_node = nt.nodes.new("NodeGroupOutput")
    out_node.location = (1180, 0)
    links = nt.links

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.scene = scene
    rl.location = (-200, 0)

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.location = (80, 0)
    if IS_BLENDER_4:
        glare.glare_type = "FOG_GLOW"
        glare.quality = "HIGH"
    else:
        set_socket_or_attr(glare, "Type", "Fog Glow")
        set_socket_or_attr(glare, "Quality", "High")
    set_socket_or_attr(glare, "Threshold", GLARE_THRESHOLD, attr_name="threshold")
    if "Size" in glare.inputs and glare.inputs["Size"].type == "VALUE":
        set_socket_or_attr(glare, "Size", GLARE_SIZE_NORM)
        set_socket_or_attr(glare, "Strength", max(0.0, 1.0 + GLARE_MIX))
    else:
        if hasattr(glare, "size"):
            glare.size = GLARE_SIZE_4X
        if hasattr(glare, "mix"):
            glare.mix = GLARE_MIX
    links.new(rl.outputs["Image"], glare.inputs["Image"])

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (320, 0)
    if IS_BLENDER_4:
        cb.correction_method = "LIFT_GAMMA_GAIN"
    else:
        set_socket_or_attr(cb, "Type", "Lift/Gamma/Gain", attr_name="correction_method")
    set_socket_or_attr(cb, "Lift", COMP_LIFT, attr_name="lift", socket_type="RGBA")
    set_socket_or_attr(cb, "Gamma", COMP_GAMMA, attr_name="gamma", socket_type="RGBA")
    set_socket_or_attr(cb, "Gain", COMP_GAIN, attr_name="gain", socket_type="RGBA")
    links.new(glare.outputs["Image"], cb.inputs["Image"])

    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.location = (560, 0)
    set_socket_or_attr(lens, "Dispersion", LENS_DISPERSION, attr_name="dispersion")
    if not set_socket_or_attr(lens, "Fit", True, attr_name="use_fit"):
        if hasattr(lens, "use_fit"):
            lens.use_fit = True
    links.new(cb.outputs["Image"], lens.inputs["Image"])

    ellipse = nt.nodes.new("CompositorNodeEllipseMask")
    ellipse.location = (320, -280)
    res_x = max(1, scene.render.resolution_x)
    res_y = max(1, scene.render.resolution_y)
    ew, eh = 0.90, 0.90 * (res_y / res_x) * 1.12
    if not set_socket_or_attr(ellipse, "Size", (ew, eh)):
        if hasattr(ellipse, "mask_width"):
            ellipse.mask_width, ellipse.mask_height = ew, eh
        elif hasattr(ellipse, "width"):
            ellipse.width, ellipse.height = ew, eh

    blur = nt.nodes.new("CompositorNodeBlur")
    blur.location = (560, -280)
    if IS_BLENDER_4:
        blur.filter_type = "FAST_GAUSS"
    else:
        set_socket_or_attr(blur, "Type", "Fast Gaussian", attr_name="filter_type")
    blur_px = 260.0 * res_x * scene.render.resolution_percentage / 192000.0
    if "Size" in blur.inputs and blur.inputs["Size"].type == "VECTOR":
        blur.inputs["Size"].default_value = (blur_px, blur_px)
    elif hasattr(blur, "size_x"):
        blur.size_x = blur.size_y = max(1, round(blur_px))
    links.new(ellipse.outputs[0], blur.inputs["Image"])

    vig_darken = nt.nodes.new("ShaderNodeMath") if not IS_BLENDER_4 else nt.nodes.new("CompositorNodeMath")
    vig_darken.operation = "SUBTRACT"
    vig_darken.use_clamp = True
    vig_darken.location = (760, -280)
    vig_darken.inputs[0].default_value = 1.0
    links.new(blur.outputs["Image"], vig_darken.inputs[1])

    vig_mul = nt.nodes.new("ShaderNodeMath") if not IS_BLENDER_4 else nt.nodes.new("CompositorNodeMath")
    vig_mul.operation = "MULTIPLY"
    vig_mul.use_clamp = True
    vig_mul.location = (920, -280)
    vig_mul.inputs[1].default_value = VIGNETTE_STRENGTH
    links.new(vig_darken.outputs["Value"], vig_mul.inputs[0])

    if IS_BLENDER_4:
        vig_mix = nt.nodes.new("CompositorNodeMixRGB")
        vig_mix.blend_type = "MULTIPLY"
        vig_mix.location = (960, 0)
        links.new(vig_mul.outputs["Value"], vig_mix.inputs[0])
        links.new(lens.outputs["Image"], vig_mix.inputs[1])
        vig_mix.inputs[2].default_value = (0.04, 0.05, 0.09, 1.0)
        final_socket = vig_mix.outputs["Image"]
    else:
        vig_mix = nt.nodes.new("ShaderNodeMix")
        vig_mix.data_type = "RGBA"
        vig_mix.blend_type = "MULTIPLY"
        vig_mix.location = (960, 0)
        links.new(vig_mul.outputs["Value"], vig_mix.inputs[0])
        links.new(lens.outputs["Image"], vig_mix.inputs[6])
        vig_mix.inputs[7].default_value = (0.04, 0.05, 0.09, 1.0)
        final_socket = vig_mix.outputs[2]

    links.new(final_socket, out_node.inputs["Image"])


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
def main():
    scene = bpy.context.scene
    out_col = ensure_output_collection(OUTPUT_COLLECTION)
    bpy.context.view_layer.update()

    hero_obj = find_object_with_fallbacks(HERO_GARUDA_NAME, HERO_GARUDA_FALLBACKS, prefer_mesh=True)
    if hero_obj is None:
        hero_obj = find_object_with_fallbacks(HERO_GARUDA_NAME, HERO_GARUDA_FALLBACKS, prefer_mesh=False)
    stadium_obj = find_object_with_fallbacks(STADIUM_NAME, STADIUM_FALLBACKS, prefer_mesh=False)
    scbd_meshes = get_scbd_meshes(SCBD_COLLECTION_NAME)

    hero_center = hierarchy_bbox(hero_obj)[2] if hero_obj else Vector((0.0, 0.0, 18.0))

    h_suns, h_haze, sky_type, fixed_clouds = setup_blue_hour_world(scene, out_col, hero_center, scbd_meshes, stadium_obj)
    n_lights = setup_hero_garuda_lighting(scene, out_col, hero_obj, stadium_obj)
    n_bevel, n_roof, n_ant, floor_h, n_vars = overhaul_scbd_buildings(out_col, scbd_meshes)
    n_trails = create_traffic_trails(out_col, stadium_obj)
    sign_mats = polish_signage_emission()
    ember_info = polish_embers(hero_obj)
    chosen_look = setup_cycles_and_color(scene)
    setup_compositor(scene)

    print("=" * 70)
    print(f"KIC BLUE HOUR LOOKDEV v2 SELESAI  |  Blender {bpy.app.version_string}")
    print(f"  Hero Garuda   : {hero_obj.name if hero_obj else 'TIDAK DITEMUKAN'}")
    print(f"  Stadion       : {stadium_obj.name if stadium_obj else 'TIDAK DITEMUKAN'}")
    print(f"  World Sky     : {sky_type} | Sun hidden={h_suns}, Haze/Beacon lama={h_haze}")
    print(f"  Awan dipoles  : {fixed_clouds if fixed_clouds else 'tidak ditemukan'}")
    print(f"  Hero/Fill Lts : {n_lights} lampu (TRACK_TO aktif, Light Linking={USE_LIGHT_LINKING})")
    print(f"  SCBD Towers   : {len(scbd_meshes)} | Bevel={n_bevel} | RoofPoly={n_roof} | Antena={n_ant} | FloorH={floor_h:.2f} | Variants={n_vars}")
    print(f"  Traffic Trail : {n_trails} strip cahaya jalan")
    print(f"  Signage Mats  : {sign_mats if sign_mats else 'tidak ada yang perlu dikurangi'}")
    print(f"  Embers (Bara) : {ember_info if ember_info else 'tidak ditemukan'}")
    print(f"  Color Mgmt    : Cycles + OIDN | AgX / '{chosen_look}'")
    print("=" * 70)


if __name__ == "__main__":
    main()
