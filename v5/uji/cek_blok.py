"""Periksa kic_blok.py tanpa merender: jumlah, kedalaman fasad, UV dan atribut jendela, arah normal, tumpang tindih gedung, dan jalan ulang."""
import collections
import math
import runpy
import sys
import time

import bpy
import numpy as np

F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_blok.py"
bpy.ops.wm.read_factory_settings(use_empty=True)
t = time.time()
runpy.run_path(F, run_name="__main__")
s = bpy.context.scene
print("WAKTU", round(time.time() - t, 1), "dtk | objek", len(s.objects), "| mesh unik", len(bpy.data.meshes), "| bidang unik", sum(len(m.polygons) for m in bpy.data.meshes))
bpy.context.view_layer.update()
G = [o for o in s.objects if o.type == "EMPTY"]
for o in G:
    a = next(c for c in o.children if c.name.split(".")[0].endswith("fasad"))
    m = a.data
    mi = np.empty(len(m.polygons), "i4"); m.polygons.foreach_get("material_index", mi)
    n = np.empty(len(m.polygons) * 3, "f4"); m.polygons.foreach_get("normal", n); n = n.reshape(-1, 3)
    c = np.empty(len(m.polygons) * 3, "f4"); m.polygons.foreach_get("center", c); c = c.reshape(-1, 3)
    kc = mi == 1
    sel = np.empty(len(m.polygons) * 3, "f4"); m.attributes["sel"].data.foreach_get("vector", sel); sel = sel.reshape(-1, 3)
    uv = np.empty(len(m.loops) * 2, "f4"); m.uv_layers["sel_uv"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    ls = np.empty(len(m.polygons), "i4"); m.polygons.foreach_get("loop_start", ls)
    i = np.flatnonzero(kc)[:4000]
    baik = np.mean([sorted(map(tuple, uv[ls[k]:ls[k] + 4].round(2).tolist())) == [(0, 0), (0, 1), (1, 0), (1, 1)] for k in i])
    luar = np.mean((n[kc][:, :2] * c[kc][:, :2]).sum(1) > 0) if "kembar" not in o.name else -1
    print("G", o.name, "jendela", int(kc.sum()), "bidang", len(mi), "UV benar", round(float(baik), 3), "menghadap luar", round(float(luar), 2), "nyala", round(float((sel[kc][:, 1] > 0).mean()), 2), "atap", dict(collections.Counter(x.data.name.replace("Blok ", "") for x in o.children if x.data and not x.name.startswith("Gedung") and "pohon" not in x.data.name)))
K = []
for o in G:                                                   # kotak denah tiap gedung di dunia
    P = np.array([tuple(c.matrix_world @ V) for c in o.children if c.name.startswith("Gedung") for V in (__import__("mathutils").Vector(b) for b in c.bound_box)])
    K.append((o.name, P.min(0), P.max(0)))
tab = [(a[0], b[0]) for i, a in enumerate(K) for b in K[i + 1:] if (a[1][:2] < b[2][:2]).all() and (b[1][:2] < a[2][:2]).all()]
print("TUMPANG TINDIH", tab or "tidak ada")
print("MASUK JALAN RAYA", [(n, round(float(min(abs(a[0]), abs(b[0]))), 1)) for n, a, b in K if min(abs(a[0]), abs(b[0])) < 23 or a[0] * b[0] < 0] or "tidak ada")
print("TINGGI", sorted(round(float(b[2])) for _, a, b in K))
dg = bpy.context.evaluated_depsgraph_get()
print("BAHAN RUSAK", [m.name for m in bpy.data.materials if m.use_nodes and any(not l.is_valid for l in m.node_tree.links)] or "tidak ada")
s.frame_set(30)
e = next(n for n in bpy.data.materials["Blok | Lampu pesawat"].node_tree.nodes if n.type == "EMISSION")
print("KEDIP", round(e.inputs[1].default_value, 1), "| kamera", tuple(round(x) for x in s.camera.location), s.view_settings.look, s.world.node_tree.nodes[0].sky_type)
n0 = len(s.objects)
runpy.run_path(F, run_name="__main__")
print("ULANG", n0, "->", len(bpy.context.scene.objects), "bahan", len(bpy.data.materials))
if len(sys.argv) > 1:
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1], compress=True)
