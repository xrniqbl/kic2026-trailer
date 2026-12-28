import bpy, collections, numpy as np
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
s = bpy.context.scene; g = bpy.data.objects["Garuda"]; h = bpy.data.objects["Hero_Bird"]
G = {q.index: q.name for q in g.vertex_groups}; me = g.data
C = collections.defaultdict(collections.Counter); I = collections.defaultdict(set)
for p in me.polygons:
    v = me.vertices[p.vertices[0]]; n = max(v.groups, key=lambda q: q.weight).group; m = me.materials[p.material_index].name
    C[m][G[n].rstrip("0123456789u")] += 1; I[m].update(p.vertices)
for m, c in C.items():
    q = np.array([me.vertices[i].co[:] for i in I[m]]); print("B", m, c.most_common(6), "kotak", q.min(0).round(2), q.max(0).round(2))
i = sorted(I["Iris"]); q = np.array([me.vertices[k].co[:] for k in i]); uv = me.uv_layers[0].data
for sx in (1, -1):
    r = q[q[:, 0] * sx > 0]; print("MATA", sx, len(r), "tengah", r.mean(0).round(3), "ukuran", np.ptp(r, axis=0).round(3))
s.frame_set(503); dg = bpy.context.evaluated_depsgraph_get(); e = g.evaluated_get(dg); m = e.to_mesh(); X = np.empty(len(m.vertices) * 3, "f4"); m.vertices.foreach_get("co", X); A = np.array(e.matrix_world); X = X.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]
print("AKHIR mata", X[i].mean(0).round(2), "badan", X.mean(0).round(2), "kotak", X.min(0).round(2), X.max(0).round(2), "kamera", s.camera.name, [round(x, 1) for x in s.camera.matrix_world.translation])
for n in ("Iris", "Paruh", "Kulit"): print("NODE", n, [(x.type, [round(v, 3) for v in x.inputs["Base Color"].default_value] if x.type == "BSDF_PRINCIPLED" else "") for x in bpy.data.materials[n].node_tree.nodes])
print("MATERI scene", [o.name for o in s.objects if "Monas" in o.name][:4], s.world.node_tree.nodes[0].sun_rotation)
