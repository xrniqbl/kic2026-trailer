"""Putaran piala 3D berlatar transparan.

Pakai: blender -b --python trophy_turn.py -- <folder_proyek> <keluaran> <jumlah_frame> [frame,frame,...]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import assets as A
import trophy3d

args = sys.argv[sys.argv.index("--") + 1:]
root, out, n = args[0], args[1], int(args[2])
frames = [int(f) for f in args[3].split(",")] if len(args) > 3 else range(n)
s = A.reset()
s.render.resolution_x, s.render.resolution_y = 720, 1080
s.render.film_transparent = True
s.eevee.taa_render_samples = 32
nt = s.world.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(f"{root}/assets/bg/studio.hdr")
mp, tc = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value[2] = math.radians(90)
nt.links.new(tc.outputs["Generated"], mp.inputs[0])
nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
t = trophy3d.build(f"{root}/assets/logo/kic.json")

A.light("AREA", (-1.6, -2.2, 2.0), (0, 0, .6), (1, .90, .72), 30, .8)
A.light("AREA", (1.8, -1.6, 1.4), (0, 0, .5), (1, .95, .88), 12, .6)
A.light("AREA", (.4, 2.2, 1.9), (0, 0, .7), (1, .80, .50), 45, .8)
cam = A.camera((0, -4.0, .80), (0, 0, .505), 108, 11)
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
for f in frames:
    t.rotation_euler.z = 2 * math.pi * f / n
    s.render.filepath = f"{out}/{f:04d}.png"
    bpy.ops.render.render(write_still=True)
print("DONE")
