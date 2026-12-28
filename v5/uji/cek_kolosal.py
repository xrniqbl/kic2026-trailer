"""Jalankan kic_kolosal.py di scene Garuda dua kali; ukur bentang, kontak cakar, tembus atap, dan isi efek. Tanpa render."""
import runpy, sys, time
import bpy, numpy as np
F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_kolosal.py"
bpy.ops.wm.open_mainfile(filepath=sys.argv[1] if len(sys.argv) > 1 else "C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
for n in range(2):
    t = time.time(); m = runpy.run_path(F, run_name="__main__"); s = bpy.context.scene
    print("JALAN", n + 1, round(time.time() - t), "dtk | objek", len(s.objects), "| rentang", s.frame_start, s.frame_end, "| skala", round(m["cari"](m["BURUNG"]).scale.x, 4))
for f in (30, 60, 200, 400, 413, 418, 430, 460, 504):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = []
    for n in ("Pita emas", "Bara", "Serpihan"):
        e = bpy.data.objects[n].evaluated_get(dg); me = e.to_mesh(); q = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3)
        r.append((n, len(q), [round(float(x)) for x in (*q.min(0), *q.max(0))] if len(q) else "", "umur" in me.attributes, len(me.materials))); e.to_mesh_clear()
    print("EFEK", f, r, "debu tampil", not bpy.data.objects["Gelombang debu"].hide_render)
    h = m["cari"](m["BURUNG"]); print("   burung", [round(x, 2) for x in h.matrix_world.translation], "bawah", round(float(m["ukur"](h)[:, 2].min()), 3), "kamera", [(k.name, k.frame) for k in s.timeline_markers if k.camera])
# tembus atap, isi bingkai, dan kamera
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as wc
import collections
def pohon(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]) if len(me.polygons) else None
    e.to_mesh_clear(); return t
st = {o.name: pohon(o) for o in m["keluarga"](m["cari"](m["STADION"]))}
g = max(m["keluarga"](h), key=lambda o: len(o.data.vertices)); vg = [v.name for v in g.vertex_groups]
for f in list(range(371, 420, 4)) + [430, 445, 460, 480, 503]:
    s.frame_set(f); T = pohon(g); K = collections.Counter()
    for n, t in st.items():
        for i, _ in (T.overlap(t) if t else []):
            v = g.data.vertices[g.data.polygons[i].vertices[0]]; K[vg[max(v.groups, key=lambda q: q.weight).group], n] += 1
    if K: print("SENTUH", f, K.most_common(5))
mk = sorted((k.frame, k.camera) for k in s.timeline_markers if k.camera)
for f in range(1, 504, 20):
    s.frame_set(f); c = [k for a, k in mk if a <= f][-1]
    q = m["ukur"](h)[::60]; W = np.array([tuple(wc(s, c, V(p))) for p in q]); d = W[:, 2] > 0
    print("BINGKAI", f, c.name[5:], "x", round(float(W[d, 0].min()), 2), round(float(W[d, 0].max()), 2), "y", round(float(W[d, 1].min()), 2), round(float(W[d, 1].max()), 2), "jarak", round((c.matrix_world.translation - h.matrix_world.translation).length, 1), "kamera di bawah burung", round(h.matrix_world.translation.z - c.matrix_world.translation.z, 1), "mata", [round(x, 1) for x in c.matrix_world.translation])
