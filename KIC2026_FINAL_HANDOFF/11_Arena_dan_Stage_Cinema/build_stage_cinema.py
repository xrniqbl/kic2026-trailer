"""
KIC 2026 — Inside Stage Cinema Rebuild (Matches Super Spark Day Reference Photo!) + Flying Garuda VFX
Preserves user's exact existing banners: wall_bg.png, wall_fg.png, sign.png, desk.png, panel.png.
Rebuilds stage architecture to match reference photo:
  - Continuous white-blue LED pixel bar across top screen truss + sleek vertical edge accent bars
  - Sweeping cool blue-white & royal-violet concert fan beams rising behind screen
  - Central electric-blue backlit staircase + step edge LED dots + full-width electric-blue deck lip
  - Left & right pro player booths: luminous cyan-blue backwalls + 5 golden overhead player spotlights
  - Mirror-black liquid-glass floor (real Cycles raytraced reflections, no fake green disks!)
  - Angled hexagonal/trapezoidal front catwalk stage apron with electric-blue LED tubing,
    glowing KIC emblem badge (kic_mask.png), and warm center aisle step-lights
  - Hero Garuda (upgraded keratin beak, golden feather Sheen/SSS, wet cornea) with
    2 glowing molten-gold energy wingtip trails + ~180 swirling golden ember sparks!

Saves: Stage-KIC-Cinema.blend
Renders:
  - Sesudah-Stage-Wide-200.png (wide stage shot matching real photo!)
  - Sesudah-Stage-Garuda.png   (peak heroic Garuda flight over stage with wing trails!)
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

import bpy
import bmesh
from mathutils import Vector as V, Matrix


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


def make_emissive_mat(name, color, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def add_box_bm(bm, center, size_xyz, rot_z=0.0):
    mat = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_edge_tube_bm(bm, p0, p1, radius=0.032):
    d = p1 - p0
    length = d.length
    if length < 0.05:
        return
    mid = (p0 + p1) * 0.5
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=length, matrix=Matrix.Translation(mid) @ rot)


def upgrade_garuda_materials():
    """Apply film-grade beak keratin, feather golden Sheen/SSS, and glossy wet cornea."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        ml = m.name.lower()
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if "paruh" in ml:
            set_socket(bsdf, "Coat Weight", 0.35)
            set_socket(bsdf, "Coat Roughness", 0.18)
            set_socket(bsdf, "Subsurface Weight", 0.10)
            set_socket(bsdf, "Subsurface Scale", 0.03)
            if not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.32
        elif "bulu" in ml or "ekor" in ml:
            set_socket(bsdf, "Sheen Weight", 0.38)
            set_socket(bsdf, "Sheen Roughness", 0.45)
            set_socket(bsdf, "Sheen Tint", (1.0, 0.80, 0.52, 1.0))
            set_socket(bsdf, "Coat Weight", 0.22)
            set_socket(bsdf, "Coat Roughness", 0.26)
            set_socket(bsdf, "Subsurface Weight", 0.08)
            set_socket(bsdf, "Subsurface Scale", 0.02)
        elif "iris" in ml or "mata" in ml:
            if not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.02
            set_socket(bsdf, "Coat Weight", 1.0)
            set_socket(bsdf, "Coat Roughness", 0.01)
            set_socket(bsdf, "Coat IOR", 1.52)


def add_stage_compositor(scene):
    nt = bpy.data.node_groups.get("KIC_Stage_Cinema_Comp")
    if nt is None:
        nt = bpy.data.node_groups.new("KIC_Stage_Cinema_Comp", "CompositorNodeTree")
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
    set_socket(fg, "Threshold", 1.15)
    set_socket(fg, "Size", 0.50)
    set_socket(fg, "Strength", 0.42)
    links.new(rl.outputs["Image"], fg.inputs["Image"])

    st = nt.nodes.new("CompositorNodeGlare")
    st.location = (-120, -180)
    set_socket(st, "Type", "Streaks")
    set_socket(st, "Quality", "High")
    set_socket(st, "Threshold", 2.6)
    set_socket(st, "Streaks", 2)
    set_socket(st, "Angle Offset", 0.0)
    set_socket(st, "Fade", 0.88)
    set_socket(st, "Strength", 0.18)
    links.new(rl.outputs["Image"], st.inputs["Image"])

    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "ADD"
    mx.location = (160, 0)
    mx.inputs[0].default_value = 0.30
    links.new(fg.outputs["Image"], mx.inputs[6])
    links.new(st.outputs["Image"], mx.inputs[7])

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (380, 0)
    set_socket(cb, "Type", "Lift/Gamma/Gain")
    # Deep royal-blue shadows matching real photo, crisp mids, golden highlights
    set_socket(cb, "Lift", (0.945, 0.968, 1.055), sock_type="RGBA")
    set_socket(cb, "Gamma", (1.005, 0.998, 1.005), sock_type="RGBA")
    set_socket(cb, "Gain", (1.065, 1.018, 0.945), sock_type="RGBA")
    links.new(mx.outputs[2], cb.inputs["Image"])

    ld = nt.nodes.new("CompositorNodeLensdist")
    ld.location = (620, 0)
    set_socket(ld, "Dispersion", 0.004)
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
    vm.inputs[1].default_value = 0.22
    links.new(inv.outputs["Value"], vm.inputs[0])

    vg = nt.nodes.new("ShaderNodeMix")
    vg.data_type = "RGBA"
    vg.blend_type = "MULTIPLY"
    vg.location = (980, 0)
    links.new(vm.outputs["Value"], vg.inputs[0])
    links.new(ld.outputs["Image"], vg.inputs[6])
    vg.inputs[7].default_value = (0.02, 0.03, 0.08, 1.0)

    out_n = nt.nodes.new("NodeGroupOutput")
    out_n.location = (1220, 0)
    links.new(vg.outputs[2], out_n.inputs["Image"])


def reshape_stage_to_reference(A, VN):
    """Reshape stage geometry & lighting to match real KIC Super Spark Day photo."""
    DECK, YD, YW, WW, WH = 1.95, 6.2, 9.0, 21.0, 4.2
    z0 = DECK + 0.10
    col = bpy.data.collections.new("KIC | Stage Redesign")
    bpy.context.scene.collection.children.link(col)

    def link_col(o):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        return o

    # 1) Remove old square amber blinder boxes & artificial green floor pools
    for o in list(bpy.data.objects):
        if o.name.startswith("blinder") or o.name.startswith("pool"):
            bpy.data.objects.remove(o, do_unlink=True)

    # 2) Top white-blue LED pixel bar across entire screen + 2 sleek angled vertical edge accent bars
    m_pix = make_emissive_mat("KIC_LED_WhiteBlue", (0.76, 0.90, 1.0), 7.5)
    m_e_blue = make_emissive_mat("KIC_LED_ElectricBlue", (0.08, 0.45, 1.0), 5.2)
    m_cyan = make_emissive_mat("KIC_Booth_CyanWall", (0.02, 0.56, 1.0), 1.65)
    m_gold_spot = make_emissive_mat("KIC_Player_GoldLamp", (1.0, 0.78, 0.34), 8.0)

    bm_pix = bmesh.new()
    n_dots = 78
    for i in range(n_dots):
        x = -WW * 0.505 + (WW * 1.01) * i / (n_dots - 1)
        add_box_bm(bm_pix, V((x, YW - 0.18, z0 + WH + 0.18)), (0.14, 0.06, 0.07))
    # Two sleek angled vertical edge light bars flanking the main screen
    for sx in (-1, 1):
        add_edge_tube_bm(bm_pix, V((sx * (WW * 0.5 + 0.38), YW - 0.14, z0 - 0.1)), V((sx * (WW * 0.5 + 0.72), YW - 0.14, z0 + WH + 0.45)), 0.045)
    me_pix = bpy.data.meshes.new("KIC_TopPixelBar_Mesh")
    bm_pix.to_mesh(me_pix)
    bm_pix.free()
    me_pix.materials.append(m_pix)
    link_col(bpy.data.objects.new("KIC_TopPixelBar", me_pix))

    # 3) Recolor staircase lights (steplight & zig) -> electric royal-blue + add step edge markers
    for mname in ("amber", "neon"):
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                set_socket(bsdf, "Emission Color", (0.08, 0.46, 1.0, 1.0))
                set_socket(bsdf, "Emission Strength", 4.8 if mname == "amber" else 4.2)

    bm_st = bmesh.new()
    IN_T, IN_B = 2.25, 3.05
    N_ST = 11
    for i in range(N_ST):
        t = i / N_ST
        z = DECK * (i + 1) / N_ST
        y = YD - 0.55 + (YW - YD + 0.2) * t
        w = IN_B - 0.12 + (IN_T - IN_B) * (i + 1) / N_ST
        for sx in (-1, 1):
            add_box_bm(bm_st, V((sx * (w - 0.34), y - 0.045, z - 0.025)), (0.11, 0.03, 0.04))
    # Full-width electric-blue deck lip bar
    add_edge_tube_bm(bm_st, V((-12.2, YD - 0.06, DECK + 0.02)), V((12.2, YD - 0.06, DECK + 0.02)), 0.036)
    me_st = bpy.data.meshes.new("KIC_BlueStairDots_Mesh")
    bm_st.to_mesh(me_st)
    bm_st.free()
    me_st.materials.append(m_pix)
    link_col(bpy.data.objects.new("KIC_BlueStairDots", me_st))

    # 4) Left & Right Pro Player Booths: luminous cyan backwalls + 5 golden overhead player spotlights
    bm_cyan = bmesh.new()
    bm_lamp = bmesh.new()
    for sx in (-1, 1):
        cx = sx * 6.55
        # Bright electric cyan backwall directly behind player seats
        add_box_bm(bm_cyan, V((cx, 6.12, 0.96)), (7.2, 0.08, 1.88))
        # 5 warm golden overhead player spotlights shining down onto the 5 gaming chairs
        for i in range(5):
            px = cx + (i - 2) * 0.95
            add_box_bm(bm_lamp, V((px, 5.28, DECK - 0.14)), (0.18, 0.14, 0.04))
            sp = VN.spot((px, 5.28, DECK - 0.18), (px, 5.22, 0.35), (1.0, 0.74, 0.30), 220.0, 38, 0.55, 0.10)
            sp.data.use_shadow = False
            sp.data.volume_factor = 0.06
            link_col(sp)
            VN.beam(sp, 1.75, (1.0, 0.76, 0.36), 0.18)

    me_cy = bpy.data.meshes.new("KIC_PlayerCyanBackwalls_Mesh")
    bm_cyan.to_mesh(me_cy)
    bm_cyan.free()
    me_cy.materials.append(m_cyan)
    link_col(bpy.data.objects.new("KIC_PlayerCyanBackwalls", me_cy))

    me_lp = bpy.data.meshes.new("KIC_PlayerOverheadLamps_Mesh")
    bm_lamp.to_mesh(me_lp)
    bm_lamp.free()
    me_lp.materials.append(m_gold_spot)
    link_col(bpy.data.objects.new("KIC_PlayerOverheadLamps", me_lp))

    # 5) Mirror-black liquid-glass floor (real Cycles raytraced reflections!)
    fl = bpy.data.materials.get("floor")
    if fl and fl.use_nodes:
        nt = fl.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            for l in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(l)
            bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.15
            bsdf.inputs["Roughness"].default_value = 0.03
            set_socket(bsdf, "Coat Weight", 1.0)
            set_socket(bsdf, "Coat Roughness", 0.012)

    # 6) Angled Hexagonal / Trapezoidal Front Catwalk Apron outlined in electric-blue neon + KIC Crest Badge
    bm_ap = bmesh.new()
    pts_top = [
        V((-11.8, 3.2, 0.015)),
        V((-7.2, -1.8, 0.015)),
        V((-2.5, -5.6, 0.015)),
        V((2.5, -5.6, 0.015)),
        V((7.2, -1.8, 0.015)),
        V((11.8, 3.2, 0.015)),
    ]
    for i in range(len(pts_top) - 1):
        add_edge_tube_bm(bm_ap, pts_top[i], pts_top[i + 1], 0.042)
    # Recessed lower outer perimeter neon strip
    for i in range(len(pts_top) - 1):
        a = pts_top[i] + V((0, -0.18, -0.14))
        b = pts_top[i + 1] + V((0, -0.18, -0.14))
        add_edge_tube_bm(bm_ap, a, b, 0.030)
    me_ap = bpy.data.meshes.new("KIC_HexCatwalk_LED_Mesh")
    bm_ap.to_mesh(me_ap)
    bm_ap.free()
    me_ap.materials.append(m_e_blue)
    link_col(bpy.data.objects.new("KIC_HexCatwalk_LED", me_ap))

    # Centered glowing KIC crest emblem on the front nose (kic_mask.png)
    kic_png = os.path.join(ROOT, "assets", "logo", "kic_mask.png")
    if os.path.exists(kic_png):
        m_kic = bpy.data.materials.new("KIC_FrontCrest_Emblem")
        m_kic.use_nodes = True
        nt = m_kic.node_tree
        nt.nodes.clear()
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bpy.data.images.load(kic_png, check_existing=True)
        ti.extension = "CLIP"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.85, 0.94, 1.0, 1.0)
        em.inputs["Strength"].default_value = 3.8
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(ti.outputs["Color"], mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(em.outputs["Emission"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
        badge = VN.screen("KIC_FrontCrest_Badge", m_kic, [
            (-0.62, -5.85, -0.78), (0.62, -5.85, -0.78),
            (0.62, -5.85, -0.02), (-0.62, -5.85, -0.02),
        ])
        link_col(badge)

    # Warm recessed aisle step-lights running down center audience aisle
    bm_aisle = bmesh.new()
    for iy in range(5):
        yy = -7.6 - iy * 1.9
        for sx in (-1, 1):
            add_box_bm(bm_aisle, V((sx * 0.72, yy, -1.13)), (0.14, 0.22, 0.03))
    me_ai = bpy.data.meshes.new("KIC_CenterAisle_Lights_Mesh")
    bm_aisle.to_mesh(me_ai)
    bm_aisle.free()
    me_ai.materials.append(make_emissive_mat("KIC_Aisle_Warm", (1.0, 0.76, 0.42), 5.0))
    link_col(bpy.data.objects.new("KIC_CenterAisle_Lights", me_ai))

    # 7) Dramatic upward blue-white & royal-violet fan concert beams behind screen
    for i in range(10):
        x = -10.5 + 21.0 * i / 9
        col_b = (0.55, 0.76, 1.0) if (i % 3 != 1) else (0.55, 0.16, 1.0)
        tx = x * 1.55
        sp = VN.spot((x, YW + 0.35, z0 + WH + 0.35), (tx, YW - 2.0, 14.5), col_b, 8500.0, 13, 0.55, 0.14)
        sp.data.use_shadow = False
        sp.data.volume_factor = 0.08
        link_col(sp)
        VN.beam(sp, 11.5, col_b, 0.20)
    # Two strong diagonal sweeping violet-blue arena side beams
    for sx in (-1, 1):
        sp = VN.spot((sx * 13.0, -3.5, 8.2), (sx * 4.5, 2.0, 0.2), (0.36, 0.18, 1.0), 14000.0, 22, 0.6, 0.2)
        sp.data.use_shadow = False
        sp.data.volume_factor = 0.08
        link_col(sp)
        VN.beam(sp, 12.5, (0.38, 0.20, 1.0), 0.18)

    return col


def add_garuda_wing_trails_and_embers(col, rig, hero_mesh, f_hero):
    """Build 2 glowing molten-gold energy wingtip trails + ~180 golden embers along Garuda's recent path."""
    import numpy as np
    s = bpy.context.scene

    def smooth_pts(pts, passes=3):
        out = list(pts)
        for _ in range(passes):
            nxt = [out[0]]
            for i in range(1, len(out) - 1):
                nxt.append(out[i - 1] * 0.25 + out[i] * 0.5 + out[i + 1] * 0.25)
            nxt.append(out[-1])
            out = nxt
        return out

    # Track true wingtip bones (fall back to smoothed lateral vertices if bone names differ)
    def pick_wing_bones(rig_obj):
        names = [b.name for b in rig_obj.data.bones]
        lw = [n for n in names if n.endswith("L") and ("ujung" in n.lower() or "primer" in n.lower() or "sayap" in n.lower())]
        rw = [n for n in names if n.endswith("R") and ("ujung" in n.lower() or "primer" in n.lower() or "sayap" in n.lower())]
        return (lw[-1] if lw else None), (rw[-1] if rw else None)

    bl_name, br_name = pick_wing_bones(rig)
    tip_l, tip_r, wake_pts = [], [], []
    hero_center = V((0, 0, 4))
    for f in range(max(1, f_hero - 24), f_hero + 1):
        s.frame_set(f)
        ev = hero_mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        n_v = len(ev.data.vertices)
        buf = np.empty(n_v * 3, dtype=np.float32)
        ev.data.vertices.foreach_get("co", buf)
        pts_l = buf.reshape((n_v, 3))[::24]
        mw = np.array(ev.matrix_world, dtype=np.float32)
        pts_w = pts_l @ mw[:3, :3].T + mw[:3, 3]
        c_np = pts_w.mean(axis=0)
        c = V((float(c_np[0]), float(c_np[1]), float(c_np[2])))
        if f == f_hero:
            hero_center = c
        if f % 3 == 0:
            wake_pts.append(c)
        if bl_name and br_name:
            pbl = rig.pose.bones[bl_name]
            pbr = rig.pose.bones[br_name]
            tip_l.append((rig.matrix_world @ pbl.tail).copy())
            tip_r.append((rig.matrix_world @ pbr.tail).copy())
        else:
            il = int(np.argmin(pts_w[:, 0]))
            ir = int(np.argmax(pts_w[:, 0]))
            tip_l.append(V((float(pts_w[il, 0]), float(pts_w[il, 1]), float(pts_w[il, 2]))))
            tip_r.append(V((float(pts_w[ir, 0]), float(pts_w[ir, 1]), float(pts_w[ir, 2]))))

    tip_l = smooth_pts(tip_l, 4)
    tip_r = smooth_pts(tip_r, 4)
    s.frame_set(f_hero)
    m_trail = make_emissive_mat("KIC_Stage_WingTrail_Gold", (1.0, 0.66, 0.16), 4.8)

    trail_objs = []
    for side_name, pts in (("L", tip_l), ("R", tip_r)):
        cu = bpy.data.curves.new(f"KIC_Stage_WingTrail_{side_name}", "CURVE")
        cu.dimensions = "3D"
        cu.resolution_u = 20
        cu.bevel_depth = 0.036
        cu.bevel_resolution = 6
        sp = cu.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            t = i / max(1, len(pts) - 1)
            sp.points[i].co = (p.x, p.y, p.z, 1.0)
            sp.points[i].radius = 0.10 + 0.90 * t
        sp.use_endpoint_u = True
        cu.materials.append(m_trail)
        obj = bpy.data.objects.new(f"KIC_Stage_WingTrail_{side_name}", cu)
        obj.visible_shadow = False
        col.objects.link(obj)
        trail_objs.append(obj)

    rng = random.Random(2028)
    m_em = make_emissive_mat("KIC_Stage_GoldenEmber", (1.0, 0.72, 0.24), 6.0)
    bm_e = bmesh.new()
    for _ in range(180):
        base = rng.choice(wake_pts) if wake_pts else hero_center
        off = V((rng.uniform(-2.6, 2.6), rng.uniform(-2.2, 2.2), rng.uniform(-1.2, 1.8)))
        r = rng.uniform(0.015, 0.048)
        bmesh.ops.create_icosphere(bm_e, subdivisions=1, radius=r, matrix=Matrix.Translation(base + off))
    me_e = bpy.data.meshes.new("KIC_Stage_GoldenEmbers_Mesh")
    bm_e.to_mesh(me_e)
    bm_e.free()
    me_e.materials.append(m_em)
    e_obj = bpy.data.objects.new("KIC_Stage_GoldenEmbers", me_e)
    e_obj.visible_shadow = False
    col.objects.link(e_obj)
    return hero_center


def main():
    import importlib.util
    pang_src = os.path.join(ROOT, "v5", "scripts", "panggung.py")
    with open(pang_src, "r", encoding="utf-8") as f:
        code = f.read()
    code = code.replace('main()\n', '').replace('main()\r\n', '').replace('\nmain()', '\npass')
    ns = {"__file__": pang_src, "__name__": "panggung_lib"}
    old_argv = sys.argv[:]
    sys.argv = ["panggung.py", "--", ROOT, OUT_DIR, "960", "24", "1", "0", "324"]
    exec(compile(code, pang_src, "exec"), ns)
    sys.argv = old_argv

    VN = ns["module"]()
    import assets as A, forest, garuda as GA
    A.reset()
    s = forest.setup(24, 960, 540)
    old, _ = VN.build_stage(ROOT, "stage")
    cam = s.camera

    LIP, PIT = -6.2, -1.15
    path = lambda y: 0.30 * math.sin(y * 0.35)
    ns["fans"](lambda x, y: abs(x - path(y)) > 0.55, (-10.5, 10.5), (-16.5, LIP - 0.7), PIT)

    # Reshape stage architecture & lighting to match real Super Spark Day reference photo!
    col = reshape_stage_to_reference(A, VN)

    # Mount Hero Garuda & inspect flight coordinates across f=120..300 to pick peak heroic frame
    rig, burung, _, papan = GA.pasang(1)
    if papan:
        GA.hadap(papan, cam)
    upgrade_garuda_materials()

    # Add dedicated Garuda Hero Stage Lights (warm golden rim + electric-blue rim + soft key)
    g_recv = bpy.data.collections.new("KIC | Stage Garuda Receiver")
    bpy.context.scene.collection.children.link(g_recv)
    g_recv.objects.link(burung)
    for nm, offset, color, energy, sz in (
        ("KIC_Stage_Garuda_GoldRim", V((3.2, 2.5, 4.2)), (1.0, 0.68, 0.24), 1600.0, 3.2),
        ("KIC_Stage_Garuda_BlueRim", V((-3.5, 2.2, 3.6)), (0.20, 0.62, 1.0), 1100.0, 3.0),
        ("KIC_Stage_Garuda_SoftKey", V((-1.5, -4.2, 2.6)), (1.0, 0.90, 0.78), 950.0, 3.5),
    ):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.color, ld.energy, ld.size = color, energy, sz
        ld.volume_factor = 0.0
        lo = bpy.data.objects.new(nm, ld)
        col.objects.link(lo)
        lo.parent = rig
        lo.location = offset
        con = lo.constraints.new("TRACK_TO")
        con.target = burung
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
        if hasattr(lo, "light_linking"):
            lo.light_linking.receiver_collection = g_recv

    # Sample deformed Garuda mesh center across timeline to choose best heroic frame
    import numpy as np
    best_f, best_score = 220, -1e9
    for fr in range(150, 315, 15):
        s.frame_set(fr)
        ev = burung.evaluated_get(bpy.context.evaluated_depsgraph_get())
        nv = len(ev.data.vertices)
        buf = np.empty(nv * 3, dtype=np.float32)
        ev.data.vertices.foreach_get("co", buf)
        pts = buf.reshape((nv, 3))[::64]
        mw = np.array(ev.matrix_world, dtype=np.float32)
        pw = pts @ mw[:3, :3].T + mw[:3, 3]
        c_np = pw.mean(axis=0)
        p = V((float(c_np[0]), float(c_np[1]), float(c_np[2])))
        score = -abs(p.x) * 0.7 - abs(p.z - 4.8) * 1.1 - abs(p.y - 1.5) * 0.6
        print(f"GARUDA_POS f{fr}: {tuple(round(v,2) for v in p)} score={score:.2f}", flush=True)
        if score > best_score:
            best_score, best_f = score, fr
    print(f"PICKED_HERO_FRAME={best_f}", flush=True)

    # Build molten-gold wingtip energy trails & swirling sparks behind Garuda at best_f
    hero_center = add_garuda_wing_trails_and_embers(col, rig, burung, best_f)

    # Configure Cycles + OIDN + AgX + Hollywood Compositor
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
    s.view_settings.exposure = -0.25
    add_stage_compositor(s)

    # Render 1: Wide Stage Overview (clean architecture match to Super Spark Day photo — hide Garuda/trails only for this render)
    s.frame_set(200)
    old(200)
    cam.location = V((0.0, -18.5, 4.1))
    cam.rotation_euler = (V((0.0, 4.5, 2.2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 24.0
    cam.data.dof.use_dof = False

    blend_out = os.path.join(OUT_DIR, "Stage-KIC-Cinema.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print("SAVED_STAGE:", blend_out, flush=True)

    hide_tmp = [o for o in bpy.data.objects if o.name.startswith("KIC_Stage_WingTrail") or o.name == "KIC_Stage_GoldenEmbers"] + [burung]
    for o in hide_tmp:
        o.hide_render = True
    t0 = time.time()
    s.render.filepath = os.path.join(OUT_DIR, "Sesudah-Stage-Wide-200.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED Sesudah-Stage-Wide-200.png in {time.time()-t0:.1f}s", flush=True)
    for o in hide_tmp:
        o.hide_render = False

    # Render 2: Heroic Flying Garuda over Stage with glowing golden wingtip trails!
    s.frame_set(best_f)
    old(best_f)
    gp = hero_center
    cam.location = V((gp.x * 0.25 - 1.5, gp.y - 12.5, max(1.8, gp.z - 1.1)))
    cam.rotation_euler = (V((gp.x * 0.65, gp.y + 1.5, max(2.4, gp.z - 0.2))) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 26.0
    t1 = time.time()
    s.render.filepath = os.path.join(OUT_DIR, "Sesudah-Stage-Garuda.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED Sesudah-Stage-Garuda.png (f={best_f}) in {time.time()-t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
