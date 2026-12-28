"""Cek bahu mantel saat berjalan, lalu petakan jari: titik tangan kanan dalam sumbu tangan."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
root, out = sys.argv[sys.argv.index("--") + 1:][:2]
rig, parts = M.build()
o = bpy.data.objects["Part3"]
for n, ids in enumerate(M.islands(o)[2:6]):
    q = [o.data.vertices[i].co for i in ids]
    if not (500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9): continue
    s = "L" if sum(p.x for p in q) > 0 else "R"
    w = M.J[s + "wri"]; a = (M.J[s + "knu"] - w).normalized()
    f = V((0, -1, 0)); f = (f - a * f.dot(a)).normalized(); side = a.cross(f)
    H = sorted(((p - w).dot(a), (p - w).dot(f), (p - w).dot(side)) for p in q if (p - w).dot(a) > .01)
    print("JARI", s, len(H), "panjang %.3f" % H[-1][0])
    for k in range(int(H[-1][0] / .01) + 1):
        g = [h for h in H if k * .01 <= h[0] < (k + 1) * .01]
        if g: print("JARI  ", k, len(g), "depan %.3f..%.3f samping %.3f..%.3f" % (min(h[1] for h in g), max(h[1] for h in g), min(h[2] for h in g), max(h[2] for h in g)))
c = M.studio(600, 600); sc = bpy.context.scene; sc.render.fps = 24
M.stroll(rig, root, 96)
for i, (f, a) in enumerate(((30, -20), (43, 0), (36, 35), (50, 180))):
    sc.frame_set(f); t = (rig.matrix_world @ rig.pose.bones["Spine1"].matrix).translation + V((0, 0, .08)); a = math.radians(a)
    c.location = t + V((math.sin(a) * 2, -math.cos(a) * 2, .1)); c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
