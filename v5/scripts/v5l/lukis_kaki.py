"""Uji kaki Musashi di GPU Colab (Blender 5.3, Cycles): badan penuh dari depan dan samping di studio polos.

blender -b --factory-startup --python lukis_kaki.py -- <folder_blend> <folder_hasil> <sampel>
Sampel 0 = hanya memeriksa scene, tanpa render.
"""
import math
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import bpy
from mathutils import Vector as V

masuk, keluar, sampel = sys.argv[sys.argv.index("--") + 1:][:3]
sampel = int(sampel)
if sampel and not os.path.isdir("/content"):
    raise SystemExit("Render hanya di runtime Google Colab")
os.makedirs(keluar, exist_ok=True)
KERJA = (("kenangan0", (90, 94, 98, 102, 106, 110), .005 - .040), ("kenangan1", (90, 95, 100, 105), .005 - .040), ("tangkap", (112, 124, 134, 142, 150, 200), .005 - .040), ("kotak", (70, 76, 82, 250), -.034))
no = 3000
for nama, F, lantai in KERJA:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    with bpy.data.libraries.load(f"{masuk}/hero_{nama}.blend") as (a, b):
        b.collections = ["hero"]
    s.collection.children.link(b.collections[0])
    rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
    if nama != "kotak":
        rig.location.z -= .040
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", max(1, sampel), True
    s.view_settings.view_transform = "AgX"
    s.render.resolution_x, s.render.resolution_y = 760, 1000
    s.render.image_settings.file_format = "PNG"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    n = next(x for x in s.world.node_tree.nodes if x.type == "BACKGROUND")
    n.inputs[0].default_value, n.inputs[1].default_value = (.55, .58, .64, 1), .8
    me = bpy.data.meshes.new("lantai")
    me.from_pydata([(-40, -40, lantai), (40, -40, lantai), (40, 40, lantai), (-40, 40, lantai)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("lantai")
    m.use_nodes = True
    p = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    t = m.node_tree.nodes.new("ShaderNodeTexChecker")              # kotak 25 cm supaya geseran telapak terlihat
    g = m.node_tree.nodes.new("ShaderNodeNewGeometry")
    t.inputs["Scale"].default_value = 4
    t.inputs["Color1"].default_value, t.inputs["Color2"].default_value = (.30, .30, .31, 1), (.42, .42, .43, 1)
    m.node_tree.links.new(g.outputs["Position"], t.inputs["Vector"])
    m.node_tree.links.new(t.outputs[0], p.inputs["Base Color"])
    me.materials.append(m)
    s.collection.objects.link(bpy.data.objects.new("lantai", me))
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    L.data.energy, L.data.angle, L.rotation_euler = 2.6, .08, (.75, .15, -.5)
    s.collection.objects.link(L)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera, c.data.lens = c, 50
    if sampel:
        import kic_lookdev as LD
        print("GPU", LD.gpu(), flush=True)
    for f in F:
        s.frame_set(f)
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        for sudut in (12, 88):                                      # hampir depan, lalu samping
            q = math.radians(sudut)
            t_ = V((h.x, h.y, h.z - .12))
            c.location = t_ + V((math.sin(q) * 3.9, -math.cos(q) * 3.9, .05))
            c.rotation_euler = (t_ - c.location).to_track_quat("-Z", "Y").to_euler()
            no += 1
            s.render.filepath = f"{keluar}/{no}.png"
            if sampel and not os.path.exists(s.render.filepath):
                bpy.ops.render.render(write_still=True)
            print("GAMBAR", no, nama, f, sudut, [round(x, 2) for x in h], flush=True)
