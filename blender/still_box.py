"""Still uji untuk shot 3 (tertutup) dan 4 (terbuka)."""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import assets as A

out = sys.argv[-1]
s = A.reset()
s.eevee.taa_render_samples = 48

floor = A.mat("floor", (.012, .012, .022), .2, .16, bump=.04, scale=6)
A.cube("floor", (40, 40, .1), (0, 0, -.05), floor, 0)
pod = A.mat("pod", (.015, .015, .025), .5, .3)
A.cube("podium", (2.9, 1.3, .55), (.25, 0, .275), pod, .02)
strip = A.mat("strip", (0, 0, 0), 0, 1, (.12, .45, 1), 10)
A.cube("strip", (2.92, 1.32, .018), (.25, 0, .47), strip, 0)

b, lid = A.box()
b.location = (-.30, 0, .55)
b.rotation_euler.z = math.radians(12)
t = A.trophy()
t.location = (.98, .05, .55)
t.scale = (1.12,) * 3

for i in range(-9, 10):
    col = (1, .55, .16) if i % 3 else (.75, .10, .9)
    A.cube("bar", (.07, .07, 3.6), (i * .85, 7 + abs(i) * -.12, 2.0), A.mat(f"bar{i}", (0, 0, 0), 0, 1, col, 5), 0)

A.light("AREA", (-3, -3.2, 3.2), (0, 0, .9), (1, .74, .45), 160, 1.6)
A.light("AREA", (3.4, -2.2, 2.2), (.9, 0, 1.1), (.55, .62, 1), 110, 1.2)
A.light("AREA", (1.6, 3.2, 3.4), (.6, 0, 1), (1, .58, .22), 420, 1.4)
A.light("AREA", (-2.4, 3.0, 2.6), (-.3, 0, .8), (.5, .3, 1), 320, 1.2)
glow = A.light("AREA", (-.30, 0, .86), (-.30, 0, 3), (.5, .36, 1), 0, .7)

A.camera((-.9, -4.3, 1.35), (.25, 0, 1.02), 46, 2.8, (.4, -.2, 1))
for name, ang, e in (("closed", 0, 0), ("open", -108, 260)):
    lid.rotation_euler.x = math.radians(ang)
    glow.data.energy = e
    s.render.filepath = f"{out}/box_{name}.png"
    k = time.time()
    bpy.ops.render.render(write_still=True)
    print("TIME", name, round(time.time() - k, 1))
