"""Bandingkan kepala Musashi pada pose diam dan saat berjalan, dilihat lurus setinggi wajah."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
root, out = sys.argv[sys.argv.index("--") + 1:][:2]
rig, parts = M.build()
c = M.studio(600, 600)
s = bpy.context.scene; s.render.fps = 24
hb = rig.pose.bones["Head"]
def shot(n, a):
    bpy.context.view_layer.update()
    t = (rig.matrix_world @ hb.matrix).translation + V((0, 0, .06)); a = math.radians(a)
    c.location = t + V((math.sin(a) * 1.5, -math.cos(a) * 1.5, 0))
    c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{out}_{n}.png"; bpy.ops.render.render(write_still=True)
shot(0, 0); shot(1, 90)
rest = hb.bone.matrix_local.to_3x3().normalized()
M.stroll(rig, root, 96)
for f in (30, 48, 60):
    s.frame_set(f)
    for n in ("Hips", "Spine1", "Neck1", "Head"):
        b = rig.pose.bones[n]
        d = b.matrix.to_3x3().normalized() @ b.bone.matrix_local.to_3x3().normalized().inverted()
        w = d @ V((0, -1, 0))
        print("ARAH", f, n, "naik %.1f" % math.degrees(math.asin(w.z)), "samping %.1f" % math.degrees(math.atan2(w.x, -w.y)))
s.frame_set(30); shot(2, 0); s.frame_set(48); shot(3, 90)
