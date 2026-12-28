"""Wajah dan tubuh: file asli tanpa sentuhan (mode asli) melawan rangka saya (mode hero), kamera dan cahaya sama."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
mode, out = sys.argv[sys.argv.index("--") + 1:][:2]
import musashi as M
if mode == "asli":
    for o in bpy.data.objects:
        if o.type in ("LIGHT", "CAMERA"): o.hide_render = True
    for n in ("Part1", "Part2", "Part3"):
        o = bpy.data.objects[n]; me = o.data
        print("ASLI", n, "normal khusus", me.has_custom_normals, "halus", sum(p.use_smooth for p in me.polygons), "/", len(me.polygons), "skala", [round(x, 3) for x in o.matrix_world.to_scale()], "atribut", [a.name for a in me.attributes][:14])
else:
    rig, parts = M.build()
    o = bpy.data.objects["Part2"]; print("HERO normal khusus", o.data.has_custom_normals)
q = [bpy.data.objects["Part2"].matrix_world @ v.co for v in bpy.data.objects["Part2"].data.vertices]
print(mode, "kepala lebar %.3f dalam %.3f tinggi %.3f" % tuple(max(p[i] for p in q) - min(p[i] for p in q) for i in range(3)))
c = M.studio(600, 700)
for i, (a, z, d, l) in enumerate(((0, 1.60, 1.3, 85), (-25, 1.60, 1.3, 85), (90, 1.60, 1.3, 85), (0, 1.0, 5.2, 70))):
    t = V((0, 0, z)); a = math.radians(a)
    c.location, c.data.lens = t + V((math.sin(a) * d, -math.cos(a) * d, 0)), l
    c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
