"""kic_tennis_indoor.py dua kali tanpa render: ukuran, arah normal, celah, rusuk terhadap atap, dan bingkai kamera."""
import runpy
import sys
import traceback

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector as V

F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_tennis_indoor.py"
bpy.ops.wm.read_factory_settings(use_empty=True)
print("BLENDER", bpy.app.version_string)
for i in range(2):
    try:
        m = runpy.run_path(F, run_name="__main__")
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    print("KE", i + 1, len(bpy.context.scene.objects), "mesh", len(bpy.data.meshes), "bahan", len(bpy.data.materials), "lampu", len(bpy.data.lights), "kurva", len(bpy.data.curves))
s = bpy.context.scene
bpy.context.view_layer.update()
for o in bpy.data.objects["Tennis_Indoor_Senayan"].children:
    if o.type == "MESH":
        P = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
        print("BAGIAN", o.name, "ukuran", np.ptp(P, axis=0).round(1), "z", P[:, 2].min().round(2), P[:, 2].max().round(2), "bidang", len(o.data.polygons))
a = bpy.data.objects["Tennis atap metal"]
nz = [(f.normal.z, f.area, f.center.z) for f in a.data.polygons if f.material_index == 0]
print("ATAP menghadap atas", all(n > 0 for n, *_ in nz), "luas", round(sum(q[1] for q in nz)), "| rusuk: jarak dasar ke atap", end=" ")
dg = bpy.context.evaluated_depsgraph_get()
r = bpy.data.objects["Tennis rusuk"]
J = []
for v in list(r.data.vertices)[::7]:
    ok, p, n, i = a.ray_cast(V((v.co.x, v.co.y, 60)), V((0, 0, -1)))
    J.append(v.co.z - p.z if ok else 9)
print("min", round(min(J), 3), "maks", round(max(J), 3), "di luar atap", sum(j == 9 for j in J))
tutup = {}
for x in np.arange(-43, 43.1, 1.7):
    for y in np.arange(-33, 33.1, 1.7):
        ok, p, _, _, o, _ = s.ray_cast(dg, V((x, y, 60)), V((0, 0, -1)))
        n_ = o.name.split(".")[0] if ok else "kosong"
        tutup[n_] = tutup.get(n_, 0) + 1
print("DARI ATAS terlihat", tutup)
f = bpy.data.objects["Tennis fasad bilah"]
n = np.array([tuple(q.normal) for q in f.data.polygons]); c = np.array([tuple(q.center) for q in f.data.polygons])
print("BILAH jumlah", len(f.data.vertices) // 12)
W = [wc(s, s.camera, V((x, y, z))) for x in (-45, 45) for y in (-35, 35) for z in (0, 22)]
print("BINGKAI x", round(min(w.x for w in W), 2), round(max(w.x for w in W), 2), "y", round(min(w.y for w in W), 2), round(max(w.y for w in W), 2), "| look", s.view_settings.look, "| rusak", [x.name for x in bpy.data.materials if x.use_nodes and any(not l.is_valid for l in x.node_tree.links)] or "tidak ada")
t = s.node_tree if bpy.app.version < (5, 0, 0) else s.compositing_node_group
print("COMPOSITOR", [x.label or x.type for x in t.nodes], all(l.is_valid for l in t.links))
ph = [o for o in s.objects if o.name.startswith("Tennis pohon")]
print("POHON terdekat ke dinding m", round(min(max(abs(o.location.x) - 45, abs(o.location.y) - 35) for o in ph), 1))
