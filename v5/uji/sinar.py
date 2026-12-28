"""Benda apa yang terlihat di satu titik gambar lihat_tembus.py: berkas tulang jarak frame sudut px py (gambar 480)."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
hero, tulang, d, f, g, px, py = sys.argv[sys.argv.index("--") + 1:]
d, g, px, py = float(d), math.radians(float(g)), float(px), float(py)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(hero) as (a, b): b.collections = ["hero"]
s = bpy.context.scene; s.collection.children.link(b.collections[0])
rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
s.frame_set(int(f)); p = rig.matrix_world @ rig.pose.bones[tulang].head
c = p + V((math.sin(g) * d, -math.cos(g) * d, d * .15)); q = (p - c).to_track_quat("-Z", "Y")
o3 = next(o for o in b.collections[0].objects if o.name.split(".")[0] == "Part3")
isl = M.islands(o3); siapa = {i: k for k, ids in enumerate(isl) for i in ids}; nama = {v.index: v.name for v in o3.vertex_groups}
for dx in (-8, 0, 8):
    r = q @ V(((px + dx - 240) / 480 * .72, -(py - 240) / 480 * .72, -1)).normalized(); x = c.copy()
    for _ in range(4):
        ok, h, n, i, o, m = s.ray_cast(bpy.context.evaluated_depsgraph_get(), x, r)
        if not ok: break
        v = o.data.polygons[i].vertices[0]; w = o.data.vertices[v]
        print("SINAR", dx, o.name, "bagian", siapa.get(v) if o == o3 else "-", "asli", tuple(round(t, 2) for t in w.co), "muka depan", n.dot(r) < 0, "jarak %.2f" % (h - c).length, {nama[t.group]: round(t.weight, 2) for t in w.groups if t.weight > .05} if o == o3 else "")
        x = h + r * .001
