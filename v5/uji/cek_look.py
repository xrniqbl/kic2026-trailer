"""kic_look_garuda.py di scene Garuda-Jakarta (4.5) dan di scene sederhana ala pengguna. Dua kali, tanpa render."""
import runpy
import sys
import traceback

import bpy
import bmesh
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector as V

R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
F = R + "scripts/v5l/kic_look_garuda.py"


def jalan(n=2):
    for i in range(n):
        try:
            m = runpy.run_path(F, run_name="__main__")
        except Exception:
            traceback.print_exc()
            sys.exit(1)
        print("KE", i + 1, "objek", len(bpy.context.scene.objects), "mesh", len(bpy.data.meshes), "bahan", len(bpy.data.materials), "lampu", len(bpy.data.lights))
    return m


def periksa(m):
    s = bpy.context.scene
    bpy.context.view_layer.update()
    c = s.camera
    L = m["keluarga"](m["cari"](m["BURUNG"]))
    X = np.concatenate([m["titik"](o) for o in L])[::50]
    W = np.array([tuple(wc(s, c, V(x))) for x in X])
    print("BINGKAI x", W[:, 0].min().round(2), W[:, 0].max().round(2), "y", W[:, 1].min().round(2), W[:, 1].max().round(2), "| mata", [round(v, 2) for v in wc(s, c, bpy.data.objects["Fokus mata"].matrix_world.translation)],
          "| kamera mendongak", round(90 - np.degrees((c.matrix_world.to_quaternion() @ V((0, 0, -1))).angle(V((0, 0, 1)))), 1))
    k = next(n for n in s.world.node_tree.nodes if n.type == "TEX_SKY")
    a = V((np.sin(k.sun_rotation) * np.cos(k.sun_elevation), np.cos(k.sun_rotation) * np.cos(k.sun_elevation), np.sin(k.sun_elevation)))
    print("MATAHARI di layar", [round(v, 2) for v in wc(s, c, c.matrix_world.translation + a * 1000)], k.sky_type)
    for n in ("Monas", "SCBD_Buildings"):
        o = bpy.data.objects.get("LOC_" + n.split("_")[0])
        if o:
            print("LATAR", o.name, [round(v, 2) for v in wc(s, c, o.matrix_world.translation + V((0, 0, 40)))])
    o = bpy.data.objects["Bara emas"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    print("BARA titik", len(o.data.vertices), "| rusak", [x.name for x in bpy.data.materials if x.use_nodes and any(not l.is_valid for l in x.node_tree.links)] or "tidak ada", "| lihat", s.view_settings.look, s.cycles.denoiser)


print("BLENDER", bpy.app.version_string)
if "kota" in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=R + "hasil/v5l/Garuda-v5l.blend", use_scripts=False)
    for f in (436, 444, 503):
        bpy.context.scene.frame_set(f)
        periksa(jalan(1))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene

    def ob(n, bm, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(n)
        bm.to_mesh(me)
        o = bpy.data.objects.new(n, me)
        o.location = loc
        s.collection.objects.link(o)
        return o
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V((v.co.x * 66, v.co.y * 68, v.co.z * 20 - 10))
    ob("Tennis_Indoor_Senayan", bm)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=6)
    for v in bm.verts:
        v.co = V((v.co.x * 1.6, v.co.y, v.co.z + 8))
    h = ob("Hero_Garuda", bm)
    for nama, r, x, y, z in (("Mata_kiri", .5, 1.4, -5.6, 12), ("Mata_kanan", .5, -1.4, -5.6, 12), ("Cakar", .8, 0, -2, .8)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
        ob(nama, bm, (x, y, z)).parent = h
    periksa(jalan())
