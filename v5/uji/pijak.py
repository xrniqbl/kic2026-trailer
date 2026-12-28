"""Jarak telapak hero ke lantai di adegan kenangan: titik terendah sepatu dibanding tinggi lantai di bawahnya."""
import sys
sys.path[:0] = ["C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts", "C:/Users/Iqbal/Documents/kic2026-trailer/v3/scripts"]
import bpy
import numpy as np
from mathutils import Vector as V, noise
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
for ch in sys.argv[sys.argv.index("--") + 1:]:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f"{R}/v5/hero_{ch}.blend") as (a, b):
        b.collections = ["hero"]
    c = b.collections[0]
    bpy.context.scene.collection.children.link(c)
    H = []
    for q in range(0, 252, 6):
        bpy.context.scene.frame_set(30 + q)
        dg = bpy.context.evaluated_depsgraph_get()
        lo = []
        for o in c.objects:
            if o.type != "MESH":
                continue
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3, "f4")
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3) @ np.array(e.matrix_world.to_3x3()).T + np.array(e.matrix_world.translation)
            lo.append((float(co[:, 2].min()), o.name, *co[co[:, 2].argmin()][:2]))
            e.to_mesh_clear()
        z, n, x, y = min(lo)
        t = -.035 - {"kenangan0": -.040, "kenangan1": -.024, "kenangan2": -.040, "tangkap": -.040}.get(ch, 0)
        H.append(z - t)
        X = max(globals().get("X", 0), abs(x))
    print("PIJAK", ch, "celah cm min/median/maks", *(round(100 * float(f(H)), 1) for f in (np.min, np.median, np.max)), "terendah", n, "x maks", round(X, 2), flush=True)
