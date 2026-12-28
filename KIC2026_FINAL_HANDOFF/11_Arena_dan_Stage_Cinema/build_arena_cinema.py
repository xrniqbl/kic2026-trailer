"""
KIC 2026 — Arena Entrance Cinema Overhaul (Cycles + AgX + Metallic Facade + Concert Beams)
Reuses exact builders from v5/scripts/arena.py & v3/scripts/venue3d.py (non-destructive).
Preserves all 6 KIC 2026 banners (kic0.png, kic1.png) and walking visitors (jalan.blend).
Saves: Arena-Entrance-Cinema.blend
Renders: Sesudah-Arena-080.png (frame 80, matching v5/hasil_final/arena/00080.jpg)
"""

import math
import os
import random
import sys
import time

ROOT = r"C:\Users\Iqbal\Documents\kic2026-trailer"
OUT_DIR = r"C:\Users\Iqbal\Documents\kic2026-trailer\KIC2026_FINAL_HANDOFF\11_Arena_dan_Stage_Cinema"
os.makedirs(OUT_DIR, exist_ok=True)

sys.path[:0] = [
    os.path.join(ROOT, "v5", "scripts"),
    os.path.join(ROOT, "v3", "scripts"),
    os.path.join(ROOT, "blender"),
]

# Stub sys.argv for arena.py module-level import if needed
import bpy
from mathutils import Vector as V


def set_socket(node, name, value, sock_type=None):
    for s in node.inputs:
        if s.name == name and (sock_type is None or s.type == sock_type):
            try:
                if s.type == "RGBA" and isinstance(value, (tuple, list)) and len(value) == 3:
                    s.default_value = (*value, 1.0)
                else:
                    s.default_value = value
                return True
            except Exception:
                pass
    return False


def add_hollywood_compositor(scene, fog_thr=1.2, fog_str=0.38, streak_thr=3.0, streak_str=0.14,
                             lift=(0.955, 0.985, 1.045), gamma=(1.005, 1.000, 0.992), gain=(1.060, 1.015, 0.950),
                             disp=0.004, vig=0.20):
    nt = bpy.data.node_groups.get("KIC_Arena_Cinema_Comp")
    if nt is None:
        nt = bpy.data.node_groups.new("KIC_Arena_Cinema_Comp", "CompositorNodeTree")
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
    set_socket(fg, "Type", "Fog Glow")
    set_socket(fg, "Quality", "High")
    set_socket(fg, "Threshold", fog_thr)
    set_socket(fg, "Size", 0.48)
    set_socket(fg, "Strength", fog_str)
    links.new(rl.outputs["Image"], fg.inputs["Image"])

    st = nt.nodes.new("CompositorNodeGlare")
    st.location = (-120, -180)
    set_socket(st, "Type", "Streaks")
    set_socket(st, "Quality", "High")
    set_socket(st, "Threshold", streak_thr)
    set_socket(st, "Streaks", 2)
    set_socket(st, "Angle Offset", 0.0)
    set_socket(st, "Fade", 0.88)
    set_socket(st, "Strength", streak_str)
    links.new(rl.outputs["Image"], st.inputs["Image"])

    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "ADD"
    mx.location = (160, 0)
    mx.inputs[0].default_value = 0.28
    links.new(fg.outputs["Image"], mx.inputs[6])
    links.new(st.outputs["Image"], mx.inputs[7])

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (380, 0)
    set_socket(cb, "Type", "Lift/Gamma/Gain")
    set_socket(cb, "Lift", lift, sock_type="RGBA")
    set_socket(cb, "Gamma", gamma, sock_type="RGBA")
    set_socket(cb, "Gain", gain, sock_type="RGBA")
    links.new(mx.outputs[2], cb.inputs["Image"])

    ld = nt.nodes.new("CompositorNodeLensdist")
    ld.location = (620, 0)
    set_socket(ld, "Dispersion", disp)
    set_socket(ld, "Fit", True)
    links.new(cb.outputs["Image"], ld.inputs["Image"])

    el = nt.nodes.new("CompositorNodeEllipseMask")
    el.location = (380, -300)
    rx, ry = max(1, scene.render.resolution_x), max(1, scene.render.resolution_y)
    set_socket(el, "Size", (0.90, 0.90 * (ry / rx) * 1.12))

    bl = nt.nodes.new("CompositorNodeBlur")
    bl.location = (620, -300)
    set_socket(bl, "Type", "Fast Gaussian")
    px = 260.0 * rx * scene.render.resolution_percentage / 192000.0
    if "Size" in bl.inputs and bl.inputs["Size"].type == "VECTOR":
        bl.inputs["Size"].default_value = (px, px)
    links.new(el.outputs[0], bl.inputs["Image"])

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.use_clamp = True
    inv.location = (820, -300)
    inv.inputs[0].default_value = 1.0
    links.new(bl.outputs["Image"], inv.inputs[1])

    vm = nt.nodes.new("ShaderNodeMath")
    vm.operation = "MULTIPLY"
    vm.use_clamp = True
    vm.location = (980, -300)
    vm.inputs[1].default_value = vig
    links.new(inv.outputs["Value"], vm.inputs[0])

    vg = nt.nodes.new("ShaderNodeMix")
    vg.data_type = "RGBA"
    vg.blend_type = "MULTIPLY"
    vg.location = (980, 0)
    links.new(vm.outputs["Value"], vg.inputs[0])
    links.new(ld.outputs["Image"], vg.inputs[6])
    vg.inputs[7].default_value = (0.03, 0.04, 0.08, 1.0)

    out_n = nt.nodes.new("NodeGroupOutput")
    out_n.location = (1220, 0)
    links.new(vg.outputs[2], out_n.inputs["Image"])


def upgrade_arena_materials(FRONT=-17.0):
    # 1) Building facade: brushed dark architectural titanium-slate cladding
    facade_mats = set()
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.parent and o.name.split(".")[0] in ("skin", "rib", "core"):
            for m in o.data.materials:
                if m:
                    facade_mats.add(m)
    for m in facade_mats:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        bsdf.inputs["Base Color"].default_value = (0.065, 0.072, 0.095, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.48
        set_socket(bsdf, "Coat Weight", 0.30)
        set_socket(bsdf, "Coat Roughness", 0.18)
        if not bsdf.inputs["Roughness"].is_linked:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            ns = nt.nodes.new("ShaderNodeTexNoise")
            ns.inputs["Scale"].default_value = 0.9
            ns.inputs["Detail"].default_value = 5.0
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = 0.24
            mr.inputs["To Max"].default_value = 0.44
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # 2) Wet plaza asphalt: crisp mirror puddles + coat sheen
    road = bpy.data.materials.get("road")
    if road and road.use_nodes:
        bsdf = next((n for n in road.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            set_socket(bsdf, "Coat Weight", 0.90)
            set_socket(bsdf, "Coat Roughness", 0.04)

    # 3) Banner fabric sheen
    for name in ("panji kic0", "panji kic1"):
        pm = bpy.data.materials.get(name)
        if pm and pm.use_nodes:
            bsdf = next((n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                set_socket(bsdf, "Sheen Weight", 0.35)
                set_socket(bsdf, "Sheen Roughness", 0.45)
                set_socket(bsdf, "Emission Strength", 0.55)

    # 4) Crisp backlit signage TENNIS INDOOR SENAYAN
    for o in bpy.data.objects:
        if o.type == "FONT" and not o.parent:
            for m in o.data.materials:
                if m and m.use_nodes:
                    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf:
                        set_socket(bsdf, "Emission Color", (1.0, 0.90, 0.72, 1.0))
                        set_socket(bsdf, "Emission Strength", 2.8)
                        bsdf.inputs["Metallic"].default_value = 0.45
                        bsdf.inputs["Roughness"].default_value = 0.16


def add_concert_sky_beams_and_lighting(A, VN, FRONT=-17.0):
    # Retune facade uplights to rich KIC royal-blue / fiery gold-amber / royal-violet
    palette = [
        (0.06, 0.38, 1.0),
        (0.48, 0.08, 0.92),
        (1.00, 0.52, 0.14),
        (0.06, 0.42, 1.0),
    ]
    idx = 0
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type == "SPOT" and o.light_linking.receiver_collection and o.light_linking.receiver_collection.name == "muka gedung":
            o.data.color = palette[idx % len(palette)]
            o.data.energy = 68000.0
            idx += 1

    # Add 4 sweeping concert sky searchlight beams fanning up behind the roof
    for i, (bx, tx, col) in enumerate((
        (-13.5, -24.0, (0.14, 0.52, 1.0)),
        (-5.5, -10.5, (0.62, 0.20, 1.0)),
        (5.5, 10.5, (1.0, 0.62, 0.22)),
        (13.5, 24.0, (0.14, 0.52, 1.0)),
    )):
        sp = VN.spot((bx, FRONT + 14.0, 11.5), (tx, FRONT + 22.0, 42.0), col, 48000.0, 12, 0.4, 0.2)
        sp.name = f"KIC_Sky_Searchlight_{i}"
        sp.data.use_shadow = False
        sp.data.volume_factor = 0.15
        VN.beam(sp, 42.0, col, 0.22)

    # Soft warm-golden & cool-blue rim separation lights for walking crowd
    crowd_rim_w = A.light("AREA", (0, FRONT - 0.8, 4.2), (0, -34, 1.1), (1.0, 0.72, 0.36), 680, 6.0)
    crowd_rim_w.data.volume_factor = 0.08
    crowd_rim_b = A.light("AREA", (-7.5, -36.0, 5.2), (0, -30.0, 1.0), (0.28, 0.58, 1.0), 420, 5.0)
    crowd_rim_b.data.volume_factor = 0.0
    crowd_rim_r = A.light("AREA", (7.5, -34.0, 5.2), (0, -29.0, 1.0), (1.0, 0.46, 0.20), 360, 5.0)
    crowd_rim_r.data.volume_factor = 0.0


def main():
    # Temporarily patch sys.argv so arena.py parses cleanly without auto-running its main
    import importlib.util
    arena_src = os.path.join(ROOT, "v5", "scripts", "arena.py")
    with open(arena_src, "r", encoding="utf-8") as f:
        code = f.read()
    # Replace final main() call so we can reuse its exact helpers cleanly
    code = code.replace('main()\n', '').replace('main()\r\n', '').replace('\nmain()', '\npass')
    ns = {"__file__": arena_src, "__name__": "arena_lib"}
    old_argv = sys.argv[:]
    sys.argv = ["arena.py", "--", ROOT, OUT_DIR, "960", "24", "1", "80", "81"]
    exec(compile(code, arena_src, "exec"), ns)
    sys.argv = old_argv

    import venue3d as VN
    VN.crowd = lambda *a, **k: (lambda f: None)
    import assets as A, forest, penonton, nyata

    A.reset()
    s = forest.setup(24, 960, 540)
    VN.BEAT = 1e9
    old, _ = VN.build_hall(ROOT)
    kam = s.camera
    stage = ns["aula"](VN, A)
    s.camera = kam

    # Dramatic deep twilight sky with rich reflective cloud mass
    nyata.langit(ROOT, V((-0.45, -0.65, 0.38)), 0.095, 0.14, (0.48, 0.52, 1.0))

    for o in bpy.data.objects:
        if o.type == "FONT" and not o.parent:
            o.location.z += 0.25
            o.data.size = 1.6

    FRONT = ns["FRONT"]
    ns["lobby"](A, VN)
    ns["city"]()

    # Wet asphalt puddles & photo texture (exact same as arena.py)
    wet_m = bpy.data.materials.get("road")
    if wet_m and wet_m.use_nodes:
        wet = wet_m.node_tree.nodes["Principled BSDF"]
        for l in list(wet.inputs["Roughness"].links):
            wet_m.node_tree.links.remove(l)
        n, k = wet_m.node_tree.nodes, wet_m.node_tree.links
        c, t, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = 0.55, 5
        for a, b in (("From Min", 0.42), ("From Max", 0.60), ("To Min", 0.04), ("To Max", 0.36)):
            r.inputs[a].default_value = b
        k.new(c.outputs["Object"], t.inputs["Vector"])
        k.new(t.outputs[0], r.inputs["Value"])
        k.new(r.outputs[0], wet.inputs["Roughness"])
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.35,) * 3
        k.new(c.outputs["Object"], mp.inputs[0])
        for q in ("diff", "nor"):
            p = f"{ROOT}/v5/dl/nyata/asphalt_02/{q}.jpg"
            if os.path.exists(p):
                ti = n.new("ShaderNodeTexImage")
                ti.image = bpy.data.images.load(p, check_existing=True)
                ti.projection, ti.projection_blend = "BOX", 0.2
                k.new(mp.outputs[0], ti.inputs[0])
                if q == "diff":
                    hs = n.new("ShaderNodeHueSaturation")
                    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.65, 0.26
                    k.new(ti.outputs[0], hs.inputs["Color"])
                    k.new(hs.outputs[0], wet.inputs["Base Color"])
                else:
                    ti.image.colorspace_settings.name = "Non-Color"
                    nm = n.new("ShaderNodeNormalMap")
                    nm.inputs["Strength"].default_value = 0.55
                    k.new(ti.outputs[0], nm.inputs["Color"])
                    k.new(nm.outputs[0], wet.inputs["Normal"])

    steps = [ns["flags"](A, VN), ns["visitors"](), stage]
    penonton.rambut()
    penonton.baju(ROOT)
    penonton.ringan()

    for x, y, e in ((-5.5, -47, 520), (5.5, -42, 520), (-5.5, -36, 520), (5.5, -31, 520), (-5.0, -25, 460)):
        A.light("AREA", (x, y, 4.6), (0, y + 3, 0.8), (0.50, 0.65, 1.0), e, 3).data.volume_factor = 0
    isi = A.light("AREA", (0, -40, 3), (0, -30, 1), (0.85, 0.86, 1.0), 170, 2.6)
    isi.data.volume_factor, isi.data.specular_factor = 0, 0.1

    old(0)
    lampu = [o for o in bpy.data.objects if o.type == "LIGHT"]
    e0 = {o: o.data.energy for o in lampu}
    old(3)
    muka = bpy.data.collections.new("muka gedung")
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT") and not o.parent and o.name.split(".")[0] in ("skin", "rib", "core", "txt", "col"):
            muka.objects.link(o)
    for o in lampu:
        if abs(o.data.energy - e0[o]) > 1e-3:
            o.light_linking.receiver_collection = muka

    # Apply film-grade upgrades
    upgrade_arena_materials(FRONT)
    add_concert_sky_beams_and_lighting(A, VN, FRONT)

    # Evaluate frame 80 (exact match to v5/hasil_final/arena/00080.jpg)
    f = 80
    old(f)
    for g in steps:
        g(f)
    u = f / (ns["N"] - 1)
    kam.location = ns["kamera"](f)
    isi.location = kam.location + V((0, -1.2, 1.15))
    isi.rotation_euler = V((0, 6, -1.1)).to_track_quat("-Z", "Y").to_euler()
    hi = V((0, FRONT, 6.4)).lerp(V((0, 6, 2.55)), ns["ss"](u, 0.20, 0.88))
    kam.rotation_euler = (hi - kam.location).to_track_quat("-Z", "Y").to_euler()
    kam.data.lens = 24 + 2 * ns["ss"](u, 0.3, 1.0)
    kam.data.dof.use_dof = True
    kam.data.dof.focus_distance = max(4.0, (V((0, ns["UJUNG"], 2.0)) - kam.location).length * 0.8)
    kam.data.dof.aperture_fstop = 8.0

    # Switch to Cycles + OIDN + AgX + Hollywood Compositor
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 24
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.04
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.volume_bounces = 0
    s.cycles.volume_step_rate = 5.0
    s.render.resolution_x = 960
    s.render.resolution_y = 540
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.use_motion_blur = False
    s.view_settings.view_transform = "AgX"
    for lk in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            s.view_settings.look = lk
            break
        except TypeError:
            continue
    s.view_settings.exposure = -0.15
    add_hollywood_compositor(s)

    blend_out = os.path.join(OUT_DIR, "Arena-Entrance-Cinema.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("SAVED_ARENA:", blend_out, flush=True)

    t0 = time.time()
    s.render.filepath = os.path.join(OUT_DIR, "Sesudah-Arena-080.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED Sesudah-Arena-080.png in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
