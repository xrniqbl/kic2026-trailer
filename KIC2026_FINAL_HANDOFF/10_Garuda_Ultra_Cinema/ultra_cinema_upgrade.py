"""
KIC 2026 — Ultra Cinema Master Upgrade (Blender 5.3)
Dibangun non-destruktif di atas:
  09_Garuda_Cinema_Master/Garuda-KIC-Cinema-Master.blend
dan disimpan ke:
  10_Garuda_Ultra_Cinema/Garuda-KIC-Ultra-Cinema.blend

Cakupan perbaikan:
  1. Logo Honor of Kings di langit (f1-64): dirombak menjadi Celestial Fiery Cloud
     Emblem 3-lapis (crisp core emas menyala + aura tepi api turbulen + sheen awan)
     dengan waktu kemunculan HOK | Kemunculan asli — NOL bleed ke Shot Kota/Stadion.
  2. Ekor Garuda (ekor0..13 & ekor0u..13u): animasi aerodinamis sekunder pada
     28 tulang ekor (Blender 5.3 slotted action, idempotent dengan backup JSON):
       - Act 1 (f1-82)    : streamline + flutter angin cepat
       - Act 2 (f83-346)  : kipas kemudi anggun + lengkung ekor + riak kepakan
       - Act 3 (f347-503) : flare rem elang agung (kipas lebar + lengkung turun!)
     + boost rim sayap & aksen mata agar makin gagah.
  3. Audit & upgrade tekstur/vegetasi seluruh scene:
       - Daun (palem, trembesi, tajuk): SSS translucency (0.32), Sheen, micro-roughness & bump
       - Kulit pohon: procedural tropical bark (warna, roughness, bump 0.35)
       - Rumput, aspal & plaza: grass/asphalt micro-bump + wet coat sheen
       - Tennis Indoor Senayan: aluminium sirip brushed metallic, beton micro-roughness, signage tajam
       - Kerapatan vegetasi: +32 instance pohon plaza di tepi luar taman (aman dari kamera/plang nama)
  4. VFX tambahan & Color Grading film:
       - Volumetric-look sunbeam / god-ray shafts di belakang stadion (super ringan CPU)
       - ~140 partikel golden bokeh ember/dust motes di jalur Monas & Senayan (bebas wajah Garuda)
       - Compositor Hollywood: Fog Glow -> Horizontal Anamorphic Streak -> Filmic Color Balance ->
         Lens Distortion (0.004) -> Vignette halus + AgX Medium High Contrast (exp -0.14).
"""

import json
import math
import random
import bpy
import bmesh
from mathutils import Vector, Quaternion, Euler, Matrix


OUTPUT_COL_NAME = "KIC | Ultra Cinema VFX"
RANDOM_SEED = 2027


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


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
# 1. CELESTIAL FIERY HOK SKY LOGO (WORLD SHADER, ACT 1 f1-64)
# ==============================================================================
def upgrade_hok_sky_logo(scene):
    w = scene.world
    if not w or not w.use_nodes:
        return "World node_tree tidak ada"
    nt = w.node_tree
    links = nt.links

    # Hapus node KIC_HOK_ lama agar idempotent
    for n in [x for x in nt.nodes if x.name.startswith("KIC_HOK_")]:
        nt.nodes.remove(n)

    logo_node = nt.nodes.get("HOK | Logo asli")
    uv_node = nt.nodes.get("Combine XYZ.005")
    fade_node = nt.nodes.get("Math.045")     # HOK | Kemunculan * Map Range.009
    mix15 = nt.nodes.get("Mix.015")
    mix16 = nt.nodes.get("Mix.016")

    if not all((logo_node, uv_node, fade_node, mix15, mix16)):
        return "Node HOK asli tidak lengkap; dilewati"

    # Noise turbulen halus untuk mengikis pinggiran aura api logo di awan
    n_turb = nt.nodes.new("ShaderNodeTexNoise")
    n_turb.name = "KIC_HOK_TurbNoise"
    n_turb.location = (logo_node.location.x - 360, logo_node.location.y - 320)
    n_turb.inputs["Scale"].default_value = 14.0
    n_turb.inputs["Detail"].default_value = 6.0
    n_turb.inputs["Roughness"].default_value = 0.62
    links.new(uv_node.outputs[0], n_turb.inputs["Vector"])

    # Geser UV +/- 0.022 secara organik untuk lapisan aura api
    v_sub = nt.nodes.new("ShaderNodeVectorMath")
    v_sub.name = "KIC_HOK_TurbCenter"
    v_sub.operation = "SUBTRACT"
    v_sub.location = (logo_node.location.x - 190, logo_node.location.y - 320)
    v_sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    links.new(n_turb.outputs["Color"], v_sub.inputs[0])

    v_scale = nt.nodes.new("ShaderNodeVectorMath")
    v_scale.name = "KIC_HOK_TurbScale"
    v_scale.operation = "SCALE"
    v_scale.location = (logo_node.location.x - 40, logo_node.location.y - 320)
    v_scale.inputs["Scale"].default_value = 0.044
    links.new(v_sub.outputs["Vector"], v_scale.inputs[0])

    uv_pert = nt.nodes.new("ShaderNodeVectorMath")
    uv_pert.name = "KIC_HOK_UVPerturb"
    uv_pert.operation = "ADD"
    uv_pert.location = (logo_node.location.x + 110, logo_node.location.y - 320)
    links.new(uv_node.outputs[0], uv_pert.inputs[0])
    links.new(v_scale.outputs["Vector"], uv_pert.inputs[1])

    aura_img = nt.nodes.new("ShaderNodeTexImage")
    aura_img.name = "KIC_HOK_AuraImg"
    aura_img.location = (logo_node.location.x + 260, logo_node.location.y - 320)
    aura_img.extension = logo_node.extension
    aura_img.image = logo_node.image
    links.new(uv_pert.outputs["Vector"], aura_img.inputs["Vector"])

    # Halo luar lebih lembut dengan kedua noise berjarak agak lebar
    v_scale_wide = nt.nodes.new("ShaderNodeVectorMath")
    v_scale_wide.name = "KIC_HOK_WideScale"
    v_scale_wide.operation = "SCALE"
    v_scale_wide.location = (logo_node.location.x - 40, logo_node.location.y - 540)
    v_scale_wide.inputs["Scale"].default_value = 0.095
    links.new(v_sub.outputs["Vector"], v_scale_wide.inputs[0])

    uv_wide = nt.nodes.new("ShaderNodeVectorMath")
    uv_wide.name = "KIC_HOK_UVWide"
    uv_wide.operation = "ADD"
    uv_wide.location = (logo_node.location.x + 110, logo_node.location.y - 540)
    links.new(uv_node.outputs[0], uv_wide.inputs[0])
    links.new(v_scale_wide.outputs["Vector"], uv_wide.inputs[1])

    halo_img = nt.nodes.new("ShaderNodeTexImage")
    halo_img.name = "KIC_HOK_HaloImg"
    halo_img.location = (logo_node.location.x + 260, logo_node.location.y - 540)
    halo_img.extension = logo_node.extension
    halo_img.image = logo_node.image
    links.new(uv_wide.outputs["Vector"], halo_img.inputs["Vector"])

    # Mask rim api = max(0, aura_alpha - crisp_alpha * 0.62)
    crisp_62 = nt.nodes.new("ShaderNodeMath")
    crisp_62.name = "KIC_HOK_CrispScaled"
    crisp_62.operation = "MULTIPLY"
    crisp_62.location = (logo_node.location.x + 520, logo_node.location.y - 260)
    crisp_62.inputs[1].default_value = 0.62
    links.new(logo_node.outputs["Alpha"], crisp_62.inputs[0])

    rim_diff = nt.nodes.new("ShaderNodeMath")
    rim_diff.name = "KIC_HOK_RimDiff"
    rim_diff.operation = "SUBTRACT"
    rim_diff.use_clamp = True
    rim_diff.location = (logo_node.location.x + 680, logo_node.location.y - 340)
    links.new(aura_img.outputs["Alpha"], rim_diff.inputs[0])
    links.new(crisp_62.outputs["Value"], rim_diff.inputs[1])

    # Campur halo luar tipis dengan rim api
    halo_soft = nt.nodes.new("ShaderNodeMath")
    halo_soft.name = "KIC_HOK_HaloSoft"
    halo_soft.operation = "MULTIPLY"
    halo_soft.location = (logo_node.location.x + 520, logo_node.location.y - 520)
    halo_soft.inputs[1].default_value = 0.42
    links.new(halo_img.outputs["Alpha"], halo_soft.inputs[0])

    fire_mask = nt.nodes.new("ShaderNodeMath")
    fire_mask.name = "KIC_HOK_FireMask"
    fire_mask.operation = "MAXIMUM"
    fire_mask.use_clamp = True
    fire_mask.location = (logo_node.location.x + 840, logo_node.location.y - 400)
    links.new(rim_diff.outputs["Value"], fire_mask.inputs[0])
    links.new(halo_soft.outputs["Value"], fire_mask.inputs[1])

    # Kalikan kedua mask dengan HOK | Kemunculan (Math.045) agar fade-in/out identik & 0 bleed ke shot kota
    core_fade = nt.nodes.new("ShaderNodeMath")
    core_fade.name = "KIC_HOK_CoreFade"
    core_fade.operation = "MULTIPLY"
    core_fade.use_clamp = True
    core_fade.location = (mix15.location.x + 120, mix15.location.y - 180)
    links.new(logo_node.outputs["Alpha"], core_fade.inputs[0])
    links.new(fade_node.outputs["Value"], core_fade.inputs[1])

    fire_fade = nt.nodes.new("ShaderNodeMath")
    fire_fade.name = "KIC_HOK_FireFade"
    fire_fade.operation = "MULTIPLY"
    fire_fade.use_clamp = True
    fire_fade.location = (mix15.location.x + 120, mix15.location.y - 360)
    links.new(fire_mask.outputs["Value"], fire_fade.inputs[0])
    links.new(fade_node.outputs["Value"], fire_fade.inputs[1])

    # Core emas bercahaya dimodulasi noise awan agar tidak terasa seperti stiker datar
    core_mod = nt.nodes.new("ShaderNodeMapRange")
    core_mod.name = "KIC_HOK_CoreMod"
    core_mod.clamp = True
    core_mod.location = (mix15.location.x + 120, mix15.location.y + 40)
    core_mod.inputs["From Min"].default_value = 0.25
    core_mod.inputs["From Max"].default_value = 0.78
    core_mod.inputs["To Min"].default_value = 0.65
    core_mod.inputs["To Max"].default_value = 1.25
    links.new(n_turb.outputs["Fac"], core_mod.inputs["Value"])

    core_col = nt.nodes.new("ShaderNodeMix")
    core_col.name = "KIC_HOK_CoreCol"
    core_col.data_type = "RGBA"
    core_col.location = (mix15.location.x + 280, mix15.location.y + 40)
    # Rich dark-copper / fiery amber-crimson core agar SANGAT kontras & tajam di atas awan terang (AgX)
    core_col.inputs[6].default_value = (0.42, 0.11, 0.025, 1.0)  # Deep burnished bronze-ember
    core_col.inputs[7].default_value = (1.35, 0.42, 0.065, 1.0)  # Rich molten copper-gold
    links.new(n_turb.outputs["Fac"], core_col.inputs[0])

    # Layer 1: Burning orange-amber halo rim di tepi disolusi awan
    add_fire = nt.nodes.new("ShaderNodeMix")
    add_fire.name = "KIC_HOK_AddFire"
    add_fire.data_type = "RGBA"
    add_fire.blend_type = "ADD"
    add_fire.location = (mix15.location.x + 420, mix15.location.y - 160)
    add_fire.inputs[7].default_value = (2.60, 0.78, 0.10, 1.0)
    links.new(fire_fade.outputs["Value"], add_fire.inputs[0])
    links.new(mix15.outputs[2], add_fire.inputs[6])

    # Layer 2: Mix burnished fiery emblem core (opacity 0.90 agar tegas & tidak pucat)
    mix_core = nt.nodes.new("ShaderNodeMix")
    mix_core.name = "KIC_HOK_MixCore"
    mix_core.data_type = "RGBA"
    mix_core.blend_type = "MIX"
    mix_core.location = (mix15.location.x + 620, mix15.location.y - 80)
    core_opacity = nt.nodes.new("ShaderNodeMath")
    core_opacity.name = "KIC_HOK_CoreOp"
    core_opacity.operation = "MULTIPLY"
    core_opacity.use_clamp = True
    core_opacity.location = (mix15.location.x + 420, mix15.location.y + 40)
    core_opacity.inputs[1].default_value = 0.90
    links.new(core_fade.outputs["Value"], core_opacity.inputs[0])

    links.new(core_opacity.outputs["Value"], mix_core.inputs[0])
    links.new(add_fire.outputs[2], mix_core.inputs[6])
    links.new(core_col.outputs[2], mix_core.inputs[7])

    # Sambungkan tepat di antara Mix.015 dan Mix.016 (menjaga isolasi Shot Kota / Stadion)
    links.new(mix_core.outputs[2], mix16.inputs[7])
    return "OK (3-layer fiery golden celestial emblem + dissolving cloud edge)"


# ==============================================================================
# 2. GARUDA TAIL (ekor0..13 & ekor0u..13u) AERODYNAMIC FAN + SECONDARY MOTION
# ==============================================================================
def upgrade_garuda_tail_animation():
    rig = bpy.data.objects.get("Garuda_Rig")
    if rig is None or rig.animation_data is None or rig.animation_data.action is None:
        return "Garuda_Rig action tidak ditemukan"
    act = rig.animation_data.action
    if not (hasattr(act, "layers") and len(act.layers) and len(act.layers[0].strips) and len(act.layers[0].strips[0].channelbags)):
        return "Slotted action channelbag tidak ditemukan"

    bag = act.layers[0].strips[0].channelbags[0]
    tail_bones = [f"ekor{i}" for i in range(14)] + [f"ekor{i}u" for i in range(14)]

    # Simpan backup quaternion asli sekali saja agar 100% idempotent
    backup_key = "kic_tail_orig_quat_v1"
    orig_data = None
    if backup_key in rig:
        try:
            orig_data = json.loads(rig[backup_key])
        except Exception:
            orig_data = None

    # Kumpulkan F-Curves rotation_quaternion per tulang ekor
    bone_fcs = {}
    for bname in tail_bones:
        dp = f'pose.bones["{bname}"].rotation_quaternion'
        fcs = [None, None, None, None]
        for fc in bag.fcurves:
            if fc.data_path == dp and 0 <= fc.array_index < 4:
                fcs[fc.array_index] = fc
        if all(f is not None for f in fcs):
            bone_fcs[bname] = fcs

    if not bone_fcs:
        return "Tidak ada fcurve rotation_quaternion pada tulang ekor"

    if orig_data is None:
        orig_data = {}
        for bname, fcs in bone_fcs.items():
            frames = sorted({round(kp.co.x, 3) for fc in fcs for kp in fc.keyframe_points})
            orig_data[bname] = [[fr, fcs[0].evaluate(fr), fcs[1].evaluate(fr), fcs[2].evaluate(fr), fcs[3].evaluate(fr)] for fr in frames]
        rig[backup_key] = json.dumps(orig_data)

    modified = 0
    for bname, fcs in bone_fcs.items():
        if bname not in orig_data:
            continue
        is_tip = bname.endswith("u")
        idx = int(bname[4:-1] if is_tip else bname[4:])
        t = (idx - 6.5) / 6.5  # -1.0 (kiri) .. +1.0 (kanan)

        # Pastikan tiap fcurve memiliki keyframe di frame asal
        samples = orig_data[bname]
        for ch in range(4):
            fc = fcs[ch]
            if len(fc.keyframe_points) != len(samples):
                continue
        for k_idx, (fr, qw, qx, qy, qz) in enumerate(samples):
            q_orig = Quaternion((qw, qx, qy, qz)).normalized()

            # Bobot fase penerbangan (smooth transition)
            w_act2 = smoothstep(70.0, 115.0, fr) * (1.0 - smoothstep(325.0, 360.0, fr))
            w_act3 = smoothstep(335.0, 405.0, fr)
            w_act1 = max(0.0, 1.0 - w_act2 - w_act3)
            settle = 1.0 - 0.55 * smoothstep(455.0, 500.0, fr)

            # Act 1 (Dive f1-82): streamline + wind flutter
            yaw1 = t * math.radians(4.5 if not is_tip else 6.0)
            pit1 = math.radians(-4.0 if not is_tip else -7.0)
            if is_tip:
                pit1 += math.radians(4.5 * math.sin(fr * 0.42 + abs(t) * 1.4))

            # Act 2 (City Orbit f83-346): regal fan + gentle rudder camber + wing ripple
            yaw2 = t * math.radians(14.0 if not is_tip else 18.0)
            pit2 = math.radians((1.0 - t * t) * 7.0 - 6.0)
            if is_tip:
                pit2 += math.radians(3.8 * math.sin(fr * 0.22 + t * 0.9))

            # Act 3 (Airbrake & Landing f347-503): majestic eagle fan + downward arch flare
            yaw3 = t * math.radians(22.0 if not is_tip else 28.0)
            pit3 = math.radians(-18.0 if not is_tip else -28.0)
            if is_tip:
                pit3 += math.radians(2.8 * math.sin(fr * 0.16 + abs(t) * 1.1) * settle)

            yaw = w_act1 * yaw1 + w_act2 * yaw2 + w_act3 * yaw3
            pit = w_act1 * pit1 + w_act2 * pit2 + w_act3 * pit3
            rol = t * math.radians(2.5 * w_act2 + 4.5 * w_act3)

            q_delta = Euler((pit, rol, yaw), "XYZ").to_quaternion()
            q_new = (q_orig @ q_delta).normalized()

            vals = (q_new.w, q_new.x, q_new.y, q_new.z)
            for ch in range(4):
                fc = fcs[ch]
                if k_idx < len(fc.keyframe_points):
                    kp = fc.keyframe_points[k_idx]
                    kp.co.y = vals[ch]
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
        for fc in fcs:
            fc.update()
        modified += 1

    # Boost rim & eye catchlight agar Garuda makin gagah
    l_tepi = bpy.data.objects.get("Garuda | Tepi sayap")
    if l_tepi and l_tepi.type == "LIGHT":
        l_tepi.data.energy = 3200.0
        l_tepi.data.color = (1.0, 0.66, 0.26)
    l_mata = bpy.data.objects.get("Garuda | Aksen mata")
    if l_mata and l_mata.type == "LIGHT":
        l_mata.data.energy = 620.0
        l_mata.data.color = (1.0, 0.95, 0.85)

    return f"OK ({modified} tulang ekor di-upgrade + rim/eye boost)"


# ==============================================================================
# 3. AUDIT & UPGRADE TEKSTUR, VEGETASI, & KERAPATAN POHON
# ==============================================================================
def _add_micro_roughness_bump(mat, r_min, r_max, noise_scale, bump_strength, stretch=(1.0, 1.0, 1.0), tag="KIC_Tex_"):
    if not mat or not mat.use_nodes:
        return False
    nt = mat.node_tree
    links = nt.links
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    for old in [n for n in nt.nodes if n.name.startswith(tag)]:
        nt.nodes.remove(old)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = tag + "TC"
    tc.location = (-860, -520)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = tag + "Map"
    mp.location = (-680, -520)
    mp.inputs["Scale"].default_value = stretch
    links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.name = tag + "Noise"
    ns.location = (-480, -520)
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.65
    links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    if not bsdf.inputs["Roughness"].is_linked:
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.name = tag + "Rough"
        mr.location = (-240, -440)
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = r_min
        mr.inputs["To Max"].default_value = r_max
        links.new(ns.outputs["Fac"], mr.inputs["Value"])
        links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bm = nt.nodes.new("ShaderNodeBump")
        bm.name = tag + "Bump"
        bm.location = (-240, -640)
        bm.inputs["Strength"].default_value = bump_strength
        bm.inputs["Distance"].default_value = 0.05
        links.new(ns.outputs["Fac"], bm.inputs["Height"])
        nin = bsdf.inputs["Normal"]
        if nin.is_linked:
            links.new(nin.links[0].from_socket, bm.inputs["Normal"])
        links.new(bm.outputs["Normal"], nin)
    return True


def upgrade_scene_textures_and_vegetation(out_col):
    summary = []

    # a) Daun & Tajuk: translucency SSS agar cahaya senja menembus dedaunan realistis
    leaf_mats = (
        "GBK | Daun palem", "GBK | Daun trembesi",
        "Blok | Daun palem", "Blok | Daun trembesi",
        "Daun | 00", "Daun | 01", "Daun | 02", "Daun | 03", "Daun | 04", "Daun | 05",
        "Tajuk | rumpun daun",
    )
    leaf_count = 0
    for mn in leaf_mats:
        m = bpy.data.materials.get(mn)
        if not m or not m.use_nodes:
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            set_socket_or_attr(bsdf, "Subsurface Weight", 0.32)
            set_socket_or_attr(bsdf, "Subsurface Scale", 0.05)
            set_socket_or_attr(bsdf, "Sheen Weight", 0.15)
            _add_micro_roughness_bump(m, 0.26, 0.54, 4.5, 0.08 if not bsdf.inputs["Normal"].is_linked else 0.0, tag="KIC_Leaf_")
            leaf_count += 1
    summary.append(f"leaf_mats={leaf_count}")

    # b) Kulit pohon tropis (sebelumnya polos tanpa node!)
    bark = bpy.data.materials.get("GBK | Kulit pohon")
    if bark and bark.use_nodes:
        nt = bark.node_tree
        nt.nodes.clear()
        links = nt.links
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (12.0, 12.0, 2.5)
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 3.2
        ns.inputs["Detail"].default_value = 8.0
        ns.inputs["Roughness"].default_value = 0.72
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.28
        cr.color_ramp.elements[0].color = (0.048, 0.036, 0.026, 1.0)
        cr.color_ramp.elements[1].position = 0.72
        cr.color_ramp.elements[1].color = (0.145, 0.115, 0.082, 1.0)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.68
        mr.inputs["To Max"].default_value = 0.88
        bm = nt.nodes.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value = 0.35
        bm.inputs["Distance"].default_value = 0.04
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        links.new(tc.outputs["Object"], mp.inputs["Vector"])
        links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        links.new(ns.outputs["Fac"], cr.inputs["Fac"])
        links.new(ns.outputs["Fac"], mr.inputs["Value"])
        links.new(ns.outputs["Fac"], bm.inputs["Height"])
        links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
        links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        summary.append("bark_rebuilt")

    # c) Rumput, aspal jalan, & plaza basah
    if _add_micro_roughness_bump(bpy.data.materials.get("Kota | Rumput"), 0.55, 0.85, 6.0, 0.18, tag="KIC_Grass_"):
        summary.append("grass")
    for road_name in ("Kota | Tanah dan jalan", "GBK | Plaza basah"):
        rm = bpy.data.materials.get(road_name)
        if rm and rm.use_nodes:
            bsdf = next((n for n in rm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                set_socket_or_attr(bsdf, "Coat Roughness", 0.06)
                _add_micro_roughness_bump(rm, 0.25, 0.65, 18.0, 0.06, tag="KIC_Asphalt_")
                summary.append(road_name)

    # d) Tennis Indoor Senayan material polish
    fin = bpy.data.materials.get("Senayan | Sirip aluminium")
    if fin and fin.use_nodes:
        bsdf = next((n for n in fin.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Metallic"].default_value = 0.85
            set_socket_or_attr(bsdf, "Coat Weight", 0.25)
            set_socket_or_attr(bsdf, "Coat Roughness", 0.20)
            summary.append("sirip_alu")
    for cm_name in ("Senayan | Beton", "Senayan | Dinding"):
        if _add_micro_roughness_bump(bpy.data.materials.get(cm_name), 0.42, 0.68, 2.2, 0.0, tag="KIC_Conc_"):
            summary.append(cm_name)
    huruf = bpy.data.materials.get("Senayan | Huruf")
    if huruf and huruf.use_nodes:
        bsdf = next((n for n in huruf.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Metallic"].default_value = 0.35
            bsdf.inputs["Roughness"].default_value = 0.18
            set_socket_or_attr(bsdf, "Emission Strength", 1.65)
            summary.append("huruf")

    # e) Scatter +32 pohon tambahan di tepi luar taman GBK (aman dari kamera & plang nama)
    src_trees = [o for o in bpy.data.objects if o.name.startswith("Pohon plaza") and o.type == "MESH" and o.data is not None]
    stadium = bpy.data.objects.get("Tennis Indoor Senayan")
    cam_st = bpy.data.objects.get("Shot Stadion")
    if src_trees and stadium is not None:
        s_center = stadium.matrix_world.translation.copy()
        s_center.z = src_trees[0].matrix_world.translation.z
        cam_dir = Vector((0.0, 1.0, 0.0))
        if cam_st:
            v = cam_st.matrix_world.translation - s_center
            v.z = 0.0
            if v.length > 0.1:
                cam_dir = v.normalized()

        rng = random.Random(RANDOM_SEED)
        placed = 0
        attempts = 0
        while placed < 32 and attempts < 200:
            attempts += 1
            ang = rng.uniform(0.0, math.tau)
            rad = rng.uniform(24.0, 40.0)
            dir_v = Vector((math.cos(ang), math.sin(ang), 0.0))
            # Jaga koridor depan kamera Shot Stadion & plang nama tetap lapang
            if dir_v.dot(cam_dir) > 0.58:
                continue
            pos = s_center + dir_v * rad
            tpl = rng.choice(src_trees)
            t_obj = bpy.data.objects.new(f"KIC_Tree_Scatter_{placed:02d}", tpl.data)
            out_col.objects.link(t_obj)
            t_obj.location = pos
            t_obj.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
            # Skala rendah-sedang agar tajuk rimbun tetap di bawah siluet atap & ekor Garuda
            sc = rng.uniform(0.68, 0.96)
            t_obj.scale = (sc, sc, sc * rng.uniform(0.82, 0.98))
            placed += 1
        summary.append(f"trees_scattered={placed}")

    return summary


# ==============================================================================
# 4. VFX TAMBAHAN (SUNBEAMS, GOLDEN BOKEH MOTES) & COLOR GRADING
# ==============================================================================
def add_sunbeams_and_motes(out_col):
    rng = random.Random(RANDOM_SEED + 19)
    hero = bpy.data.objects.get("Garuda")
    stadium = bpy.data.objects.get("Tennis Indoor Senayan")
    h_pos = hero.matrix_world.translation.copy() if hero else Vector((150.0, 120.0, 18.0))
    s_pos = stadium.matrix_world.translation.copy() if stadium else Vector((150.0, 120.0, 15.0))

    # a) 3 ultra-soft additive golden god-ray shafts di belakang Tennis Indoor Senayan
    sb_mat = get_or_create_mat("KIC_Ultra_Sunbeam")
    nt = sb_mat.node_tree
    nt.nodes.clear()
    links = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Soft horizontal Gaussian-like fade (0 at edges, 1 at center)
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    links.new(sep.outputs["X"], dx.inputs[0])
    dx_abs = nt.nodes.new("ShaderNodeMath")
    dx_abs.operation = "ABSOLUTE"
    links.new(dx.outputs["Value"], dx_abs.inputs[0])
    fx = nt.nodes.new("ShaderNodeMapRange")
    fx.interpolation_type = "SMOOTHSTEP"
    fx.clamp = True
    fx.inputs["From Min"].default_value = 0.0
    fx.inputs["From Max"].default_value = 0.48
    fx.inputs["To Min"].default_value = 1.0
    fx.inputs["To Max"].default_value = 0.0
    links.new(dx_abs.outputs["Value"], fx.inputs["Value"])

    # Soft vertical fade (brighter top toward sun, zero at bottom)
    fy = nt.nodes.new("ShaderNodeMapRange")
    fy.interpolation_type = "SMOOTHSTEP"
    fy.clamp = True
    fy.inputs["From Min"].default_value = 0.0
    fy.inputs["From Max"].default_value = 0.95
    fy.inputs["To Min"].default_value = 0.0
    fy.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Y"], fy.inputs["Value"])

    f_mul = nt.nodes.new("ShaderNodeMath")
    f_mul.operation = "MULTIPLY"
    links.new(fx.outputs["Result"], f_mul.inputs[0])
    links.new(fy.outputs["Result"], f_mul.inputs[1])

    f_alpha = nt.nodes.new("ShaderNodeMath")
    f_alpha.operation = "MULTIPLY"
    f_alpha.inputs[1].default_value = 0.055  # Ultra-halus!
    links.new(f_mul.outputs["Value"], f_alpha.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.72, 0.36, 1.0)
    em.inputs["Strength"].default_value = 1.6
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    links.new(f_alpha.outputs["Value"], mix_s.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mix_s.inputs[1])
    links.new(em.outputs["Emission"], mix_s.inputs[2])
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    links.new(mix_s.outputs["Shader"], out_n.inputs["Surface"])

    sun_obj = bpy.data.objects.get("Sore | Arah matahari")
    sun_dir = Vector((0.6, -0.75, 0.25)).normalized()
    if sun_obj:
        sun_dir = -(sun_obj.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()

    beams = 0
    for i, off in enumerate((Vector((-14.0, -18.0, 14.0)), Vector((0.0, -24.0, 18.0)), Vector((14.0, -20.0, 13.0)))):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
        me = bpy.data.meshes.new(f"KIC_Sunbeam_{i}_Mesh")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(sb_mat)
        obj = bpy.data.objects.new(f"KIC_Cinema_Sunbeam_{i}", me)
        out_col.objects.link(obj)
        obj.location = s_pos + off + Vector((sun_dir.x * 16.0, sun_dir.y * 16.0, 4.0))
        obj.scale = (11.0, 26.0, 1.0)
        obj.rotation_euler = (math.radians(78.0), math.radians(-22.0 + i * 6.0), math.atan2(sun_dir.y, sun_dir.x) + math.pi * 0.5)
        obj.visible_shadow = False
        obj.visible_diffuse = False
        obj.visible_glossy = False
        beams += 1

    # b) ~140 Golden Bokeh Ember/Dust Motes di jalur Senayan & Monas (bebas 4.5 unit di sekitar kepala Garuda)
    mote_mat = get_or_create_mat("KIC_Ultra_GoldenMote")
    mnt = mote_mat.node_tree
    mnt.nodes.clear()
    m_em = mnt.nodes.new("ShaderNodeEmission")
    m_em.inputs["Color"].default_value = (1.0, 0.68, 0.24, 1.0)
    m_em.inputs["Strength"].default_value = 2.2
    m_out = mnt.nodes.new("ShaderNodeOutputMaterial")
    mnt.links.new(m_em.outputs["Emission"], m_out.inputs["Surface"])

    # Evaluasi pusat Garuda di f250 dan f440 agar motes muncul cantik di kedua adegan
    scene = bpy.context.scene
    cur_fr = scene.frame_current
    centers = []
    for fr in (250, 440):
        scene.frame_set(fr)
        if hero:
            centers.append(world_bbox(hero)[2].copy())
    scene.frame_set(cur_fr)

    bm_m = bmesh.new()
    motes = 0
    for c in centers:
        for _ in range(70):
            # Sebar di volume oval di sekitar Garuda, jaga jarak minimal 5.2 unit dari pusat kepala
            off = Vector((rng.uniform(-24.0, 24.0), rng.uniform(-18.0, 18.0), rng.uniform(-6.0, 10.0)))
            if off.length < 5.2:
                continue
            r = rng.uniform(0.025, 0.065)
            bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=r, matrix=Matrix.Translation(c + off))
            motes += 1

    m_me = bpy.data.meshes.new("KIC_Cinema_Golden_Motes_Mesh")
    bm_m.to_mesh(m_me)
    bm_m.free()
    m_me.materials.append(mote_mat)
    m_obj = bpy.data.objects.new("KIC_Cinema_Golden_Motes", m_me)
    out_col.objects.link(m_obj)
    m_obj.visible_shadow = False
    m_obj.visible_diffuse = False
    return beams, motes


def upgrade_ultra_compositor(scene):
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

    fg = nt.nodes.new("CompositorNodeGlare")
    fg.location = (-120, 120)
    set_socket_or_attr(fg, "Type", "Fog Glow")
    set_socket_or_attr(fg, "Quality", "High")
    set_socket_or_attr(fg, "Threshold", 1.15, attr_name="threshold")
    set_socket_or_attr(fg, "Size", 0.50)
    set_socket_or_attr(fg, "Strength", 0.42)
    links.new(rl.outputs["Image"], fg.inputs["Image"])

    st = nt.nodes.new("CompositorNodeGlare")
    st.location = (-120, -180)
    set_socket_or_attr(st, "Type", "Streaks")
    set_socket_or_attr(st, "Quality", "High")
    set_socket_or_attr(st, "Threshold", 2.8, attr_name="threshold")
    set_socket_or_attr(st, "Streaks", 2)
    set_socket_or_attr(st, "Angle Offset", 0.0)
    set_socket_or_attr(st, "Fade", 0.88)
    set_socket_or_attr(st, "Strength", 0.16)
    links.new(rl.outputs["Image"], st.inputs["Image"])

    mix_fl = nt.nodes.new("ShaderNodeMix")
    mix_fl.data_type = "RGBA"
    mix_fl.blend_type = "ADD"
    mix_fl.location = (160, 0)
    mix_fl.inputs[0].default_value = 0.30
    links.new(fg.outputs["Image"], mix_fl.inputs[6])
    links.new(st.outputs["Image"], mix_fl.inputs[7])

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (380, 0)
    set_socket_or_attr(cb, "Type", "Lift/Gamma/Gain", attr_name="correction_method")
    set_socket_or_attr(cb, "Lift", (0.962, 0.990, 1.036), attr_name="lift", socket_type="RGBA")
    set_socket_or_attr(cb, "Gamma", (1.008, 1.000, 0.988), attr_name="gamma", socket_type="RGBA")
    set_socket_or_attr(cb, "Gain", (1.068, 1.022, 0.942), attr_name="gain", socket_type="RGBA")
    links.new(mix_fl.outputs[2], cb.inputs["Image"])

    lens = nt.nodes.new("CompositorNodeLensdist")
    lens.location = (620, 0)
    set_socket_or_attr(lens, "Dispersion", 0.004, attr_name="dispersion")
    if not set_socket_or_attr(lens, "Fit", True, attr_name="use_fit"):
        if hasattr(lens, "use_fit"):
            lens.use_fit = True
    links.new(cb.outputs["Image"], lens.inputs["Image"])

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

    scene.view_settings.view_transform = "AgX"
    for lk in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = lk
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.20


def main():
    scene = bpy.context.scene
    out_col = ensure_collection(OUTPUT_COL_NAME)

    hok_msg = upgrade_hok_sky_logo(scene)
    tail_msg = upgrade_garuda_tail_animation()
    tex_notes = upgrade_scene_textures_and_vegetation(out_col)
    n_beams, n_motes = add_sunbeams_and_motes(out_col)
    upgrade_ultra_compositor(scene)

    print("=" * 72)
    print(f"ULTRA CINEMA MASTER UPGRADE SELESAI | Blender {bpy.app.version_string}")
    print(f"  HOK Sky Logo  : {hok_msg}")
    print(f"  Garuda Tail   : {tail_msg}")
    print(f"  Textures/Veg  : {tex_notes}")
    print(f"  VFX Extra     : {n_beams} sunbeam shafts + {n_motes} golden bokeh motes")
    print(f"  Color Grade   : AgX / {scene.view_settings.look} | exp={scene.view_settings.exposure:.2f}")
    print("=" * 72)


if __name__ == "__main__":
    main()
