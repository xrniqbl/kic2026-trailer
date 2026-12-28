"""Potret hero dari dekat di frame tertentu, dari beberapa arah, dengan cahaya netral."""
import bpy, sys, math
from mathutils import Vector as V
sys.path[:0] = ["v5/scripts", "v3/scripts"]
import musashi as M
hero, out, tulang, jarak, *T = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(hero) as (a, b): b.collections = ["hero"]
s = bpy.context.scene; s.collection.children.link(b.collections[0])
rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
c = M.studio(480, 480); n = 0; d = float(jarak)
for t in T:
    f, *A = t.split(":")
    s.frame_set(int(f)); p = rig.matrix_world @ rig.pose.bones[tulang].head
    for g in A:
        g = math.radians(float(g)); c.data.clip_start = .05; c.data.lens = 50
        c.location = p + V((math.sin(g) * d, -math.cos(g) * d, d * .15)); c.rotation_euler = (p - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{out}_{n:02d}.png"; bpy.ops.render.render(write_still=True); n += 1
