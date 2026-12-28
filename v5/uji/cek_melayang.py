"""Apakah ada saat kedua kaki hero lepas dari lantai? Diukur dari mesh sepatu tiap frame. Tanpa render."""
import bpy
import numpy as np

R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
for nama, a, b, lantai in (("kenangan0", 30, 282, .005), ("kenangan1", 30, 282, .005), ("kenangan2", 30, 282, .005), ("tangkap", 60, 246, .005), ("kotak", 41, 408, -.034)):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f"{R}hero_{nama}.blend") as (s, d):
        d.collections = ["hero"]
    bpy.context.scene.collection.children.link(d.collections[0])
    o = next(o for o in d.collections[0].objects if o.name.startswith("Part3"))
    G = {g.index: g.name for g in o.vertex_groups}
    I = {S: np.array([v.index for v in o.data.vertices if sum(g.weight for g in v.groups if G[g.group] in (S + "Foot", S + "ToeBase")) > .9]) for S in ("Left", "Right")}
    H = []
    for f in range(a, b):
        bpy.context.scene.frame_set(f)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        X = np.empty(len(m.vertices) * 3, "f4")
        m.vertices.foreach_get("co", X)
        M = np.array(e.matrix_world)
        z = X.reshape(-1, 3) @ M[2, :3] + M[2, 3]
        e.to_mesh_clear()
        H.append([100 * (z[I[S]].min() - lantai) for S in ("Left", "Right")])
    H = np.array(H)
    t = H.min(1)
    L = np.flatnonzero(t > .8)
    print("MELAYANG", nama, "| kaki terendah cm: median", round(float(np.median(t)), 2), "maks", round(float(t.max()), 2), "di", a + int(t.argmax()), "| menembus lantai maks", round(float(-H.min()), 2), "| frame > 0,8 cm:", len(L), "/", len(t), (a + L[:14]).tolist())
