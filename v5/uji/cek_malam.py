"""kic_malam_scbd.py di scene Garuda-Jakarta atau scene sederhana, dua kali, tanpa render."""
import runpy
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector as V

D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
print("BLENDER", bpy.app.version_string)
if "kota" in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=D + "hasil/v5l/Garuda-v5l.blend", use_scripts=False)
    bpy.context.scene.frame_set(440)
else:                                                    # stadion baru, menara kotak satu bahan, dan partikel bara
    bpy.ops.wm.read_factory_settings(use_empty=True)
    runpy.run_path(D + "scripts/v5l/kic_tennis_indoor.py", run_name="__main__")
    s = bpy.context.scene
    k = bpy.data.collections.new("SCBD_Buildings")
    s.collection.children.link(k)
    for i in range(12):
        me = bpy.data.meshes.new("t")
        w, h = 16, 90 + 14 * i
        me.from_pydata([(x * w, y * w, z) for z in (0, h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        me.materials.append(bpy.data.materials.new("Gedung"))
        o = bpy.data.objects.new(f"Tower {i}", me)
        o.location = (-200 + 45 * (i % 9), 110 + 60 * (i // 9), 0)
        k.objects.link(o)
    h = bpy.data.objects.new("Hero_Garuda", bpy.data.meshes["Tennis pohon 1"])
    h.location = (0, 0, 21)
    s.collection.objects.link(h)
s = bpy.context.scene
for i in range(2):
    try:
        m = runpy.run_path(D + "scripts/v5l/kic_malam_scbd.py", run_name="__main__")
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    print("KE", i + 1, "objek", len(s.objects), "mesh", len(bpy.data.meshes), "bahan", len(bpy.data.materials), "lampu", len(bpy.data.lights))
rusak = [x.name for x in bpy.data.materials if x.use_nodes and any(not l.is_valid for l in x.node_tree.links)]
t = s.node_tree if bpy.app.version < (5, 0, 0) else s.compositing_node_group
print("RUSAK", rusak or "tidak ada", "| look", s.view_settings.look, "| compositor", [x.label or x.type for x in t.nodes], all(l.is_valid for l in t.links))
b = bpy.data.objects.get("Bara")
if b:
    x = np.empty(len(b.data.vertices), "f4"); b.data.attributes["besar"].data.foreach_get("value", x)
    y = np.empty(len(b.data.vertices), "f4"); b.data.attributes["besar_asal"].data.foreach_get("value", y)
    print("BARA tersisa", round(float((x > 0).mean()), 2), "ukuran relatif 10/50/90/99%", (np.percentile(x[x > 0], (10, 50, 90, 99)) / np.median(y)).round(2))
if "kota" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=D + "hasil/v5l/Garuda-malam.blend", compress=True)
