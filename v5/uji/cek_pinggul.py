import bpy, numpy as np
R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
for nama, a, b in (("kenangan1", 1, 290), ("kenangan0", 1, 290), ("kotak", 41, 408)):
    Z = {}
    for v, d in (("asal", "cadangan13/"), ("baru", "")):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        with bpy.data.libraries.load(f"{R}{d}hero_{nama}.blend") as (s, q): q.collections = ["hero"]
        bpy.context.scene.collection.children.link(q.collections[0])
        rig = next(o for o in q.collections[0].objects if o.type == "ARMATURE")
        L = []
        for f in range(a, b):
            bpy.context.scene.frame_set(f); L.append([(rig.matrix_world @ rig.pose.bones[k].head).z for k in ("Hips", "Head")])
        Z[v] = 100 * np.array(L)
    d = Z["baru"][:, 0] - Z["asal"][:, 0]
    print("PINGGUL", nama, "beda cm min", d.min().round(1), "di", a + int(d.argmin()), "| frame beda < -5:", (a + np.flatnonzero(d < -5)).tolist()[:40], "| di bagian film (30-281) min", d[30 - a if a < 30 else 0:282 - a].min().round(1), "| naik-turun kepala baru cm", np.ptp(Z["baru"][29 if a < 30 else 0:281 - a, 1]).round(1), "asal", np.ptp(Z["asal"][29 if a < 30 else 0:281 - a, 1]).round(1))
