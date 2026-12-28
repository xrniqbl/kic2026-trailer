"""Potret dada model asli, untuk dibandingkan dengan hero."""
import bpy, sys, math
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
c = M.studio(480, 480); p = V((0, 0, 1.25))
for n, g in enumerate((-25, 0, 25)):
    g = math.radians(g); c.data.clip_start = .05; c.data.lens = 50
    c.location = p + V((math.sin(g) * .85, -math.cos(g) * .85, .13)); c.rotation_euler = (p - c.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{out}_{n}.png"; bpy.ops.render.render(write_still=True)
