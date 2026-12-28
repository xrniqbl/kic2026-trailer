"""Berapa derajat wajah model menunduk pada pose asli? Kepala diputar bertahap dan dipotret dari samping dan depan."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V, Matrix
import musashi as M
out = sys.argv[sys.argv.index("--") + 1]
rig, parts = M.build()
for n in ("Part1", "Part1_1"): bpy.data.objects[n].hide_render = True      # rambut disembunyikan supaya garis wajah terlihat
o = bpy.data.objects["Part2"]
F = sorted((v.co.copy() for v in o.data.vertices if abs(v.co.x) < .012 and v.co.y < 0), key=lambda p: -p.z)
for a, b in zip(F, F[1:]):
    if a.z - b.z > .0035 or a is F[0]: print("PROFIL z %.3f y %.3f" % (a.z, a.y))
c, s = M.studio(500, 600), bpy.context.scene
pb = rig.pose.bones["Head"]; pb.rotation_mode = "QUATERNION"; r = pb.bone.matrix_local.to_3x3()
n = 0
for up in (0, 10, 20, 30):
    pb.rotation_quaternion = (r.inverted() @ Matrix.Rotation(math.radians(-up), 3, "X") @ r).to_quaternion()
    for a in (90, 0):
        t = V((0, -.02, 1.60)); a = math.radians(a)
        c.location, c.data.lens = t + V((math.sin(a) * 1.2, -math.cos(a) * 1.2, 0)), 110
        c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{out}_{n}.png"; bpy.ops.render.render(write_still=True); n += 1
