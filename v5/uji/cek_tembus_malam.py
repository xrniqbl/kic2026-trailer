"""Scene rakitan: Garuda terhadap semua benda padat (termasuk instans), kamera terhadap benda, garis pandang, dan bingkai. Tanpa render."""
import collections, sys
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as wc
bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-malam.blend", use_scripts=True)
s = bpy.context.scene; h = bpy.data.objects["Hero_Bird"]; g = bpy.data.objects["Garuda"]
TIPIS = ("Malam haze", "Pita emas", "Bara", "Serpihan", "Gelombang debu", "Cumulus", "KIC | Kabut", "GBK udara")
for o in s.objects:
    if o.name.startswith(TIPIS): o.animation_data_clear(); o.hide_viewport = True
def mesh(o, M=None):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); q = np.empty(len(m.vertices) * 3, "f4"); m.vertices.foreach_get("co", q)
    A = np.array(M or e.matrix_world); q = q.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]; f = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return q, f
s.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); B = []
for i in dg.object_instances:
    o = i.object
    if o.type != "MESH" or o.name == "Garuda" or not len(o.data.polygons): continue
    M = i.matrix_world.copy(); K = np.array([tuple(M @ V(b)) for b in o.bound_box]); induk = i.parent.name if i.is_instance and i.parent else ""
    B.append([o.name, induk, K.min(0), K.max(0), M, o.original, None])
print("BENDA", len(B))
kena = collections.defaultdict(list)
for f in range(1, s.frame_end + 1, 3):
    s.frame_set(f); q, fc = mesh(g); a, b = q.min(0), q.max(0); T = None
    for x in B:
        if (a < x[3]).all() and (x[2] < b).all():
            if x[6] is None:
                m = x[5].data; p = np.empty(len(m.vertices) * 3, "f4"); m.vertices.foreach_get("co", p); A = np.array(x[4]); p = p.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]
                x[6] = BVHTree.FromPolygons([V(v) for v in p], [tuple(k.vertices) for k in m.polygons])
            T = T or BVHTree.FromPolygons([V(v) for v in q], fc)
            n = len(T.overlap(x[6]))
            if n: kena[x[0], x[1]].append((f, n))
print("SENTUH", {k: (v[0], v[-1], len(v)) for k, v in kena.items()} or "tidak ada")
mk = sorted((k.frame, k.camera) for k in s.timeline_markers if k.camera); halang = collections.defaultdict(list); dekat = {}
g.hide_viewport = True
for f in range(1, s.frame_end + 1, 4):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = [k for a, k in mk if a <= f][-1]; e = c.matrix_world.translation.copy()
    for n in ("badan", "kepala", "p9Ru", "p9Lu", "ekor6u"):
        r = bpy.data.objects["Garuda_Rig"]; p = r.matrix_world @ r.pose.bones[n].head; d = p - e
        ok, q, _, _, o, _ = s.ray_cast(dg, e, d.normalized(), distance=d.length - .8)
        if ok: halang[c.name, o.name, n].append(f)
    k = [(99, "")]
    for x, y, z in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,-1),(0,0,1),(.7,.7,0),(-.7,.7,0),(.7,-.7,0),(-.7,-.7,0)):
        ok, q, _, _, o, _ = s.ray_cast(dg, e, V((x, y, z)).normalized(), distance=30)
        if ok: k.append(((q - e).length, o.name))
    dekat[c.name] = min(dekat.get(c.name, (99, 0)), (round(min(k)[0], 1), f, min(k)[1]))
print("HALANG", {k: (v[0], v[-1], len(v)) for k, v in halang.items()} or "tidak ada"); print("BENDA TERDEKAT KE KAMERA", dekat)
