import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M, jari
out = sys.argv[sys.argv.index("--") + 1]
rig, parts = M.build(); o = bpy.data.objects["Part3"]; jari.add(o)
c = M.studio(500, 500); s = bpy.context.scene; n = 0
for S, a0 in (("R", -20), ("L", 20)):
    t = M.J[S + "knu"].copy()
    for val, a in ((0, a0), (.5, a0), (1, a0), (1, a0 * 5.5)):
        for k in "LR": o.data.shape_keys.key_blocks["open_" + k].value = val
        a = math.radians(a); c.data.lens = 70; c.data.clip_start = .1
        c.location = t + V((math.sin(a), -math.cos(a), .1)) * .62
        c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{out}_{n}.png"; bpy.ops.render.render(write_still=True); n += 1
