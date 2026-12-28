"""Kotak dan piala 3D di altar batu, latar transparan, untuk ditumpuk di depan sinematik hutan.

Pakai: blender -b --python altar_shot.py -- <folder_proyek> <keluaran> [frame,frame,...]
Frame 0 = detik 7,79 film. Tutup terbuka di frame 108 (detik 12,29).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import assets as A
import trophy3d

args = sys.argv[sys.argv.index("--") + 1:]
root, out = args[0], args[1]
N, OPEN = 180, 108
frames = [int(f) for f in args[2].split(",")] if len(args) > 2 else range(N)
s = A.reset()
s.eevee.taa_render_samples = 24
s.render.film_transparent = True
nt = s.world.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(f"{root}/assets/bg/studio.hdr")
mp, tc = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value[2] = math.radians(90)
nt.links.new(tc.outputs["Generated"], mp.inputs[0])
nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
nt.nodes["Background"].inputs[1].default_value = .32

stone = A.mat("stone", (.10, .115, .10), 0, .82, bump=.55, scale=9)
b = stone.node_tree
noise, ramp = b.nodes.new("ShaderNodeTexNoise"), b.nodes.new("ShaderNodeValToRGB")
noise.inputs["Scale"].default_value = 3.2
noise.inputs["Detail"].default_value = 9
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .44, .60
ramp.color_ramp.elements[0].color = (.050, .056, .054, 1)
ramp.color_ramp.elements[1].color = (.018, .042, .014, 1)
b.links.new(noise.outputs[0], ramp.inputs[0])
b.links.new(ramp.outputs[0], b.nodes["Principled BSDF"].inputs["Base Color"])
A.cube("slab", (3.2, 1.15, .13), (1.42, 0, .485), stone, .035)
A.cube("block", (2.95, .98, 1.2), (1.42, 0, -.18), stone, .03)
trim = A.mat("altar_trim", (.62, .40, .12), 1, .34)
A.cube("trim", (3.02, 1.05, .022), (1.42, 0, .405), trim, .006)

FAR = len(args) > 3 and args[3] == "far"
cx, cy = (1.02 if FAR else .50), -.02
bx, lid = A.box(.90, .60, .40)
bx.location = (cx, cy, .55)
bx.rotation_euler.z = math.radians(-9)
cup = trophy3d.build(f"{root}/assets/logo/kic.json")
cup.location = (1.86 if FAR else 1.20, .0, .55)
cup.scale = (.74,) * 3

A.light("AREA", (-3.0, -2.6, 2.4), (.5, 0, .8), (.85, 1, .90), 90, 1.8)
A.light("AREA", (1.6, 2.6, 3.0), (.7, 0, .9), (.80, 1, .86), 330, 1.6)
A.light("AREA", (3.4, -1.4, 2.0), (1.1, 0, .9), (1, .82, .55), 70, 1.0)
glow = A.light("POINT", (cx, cy - .05, .93), (cx, 0, 0), (.55, .40, 1), 0)
glow.data.shadow_soft_size = .22
core = bpy.data.materials["core"].node_tree.nodes["Principled BSDF"]
seam = bpy.data.materials["seam"].node_tree.nodes["Principled BSDF"]
cam = A.camera((0, -4.95, 1.50), (0, 0, .98), 50, 5.6, (cx, -.2, .9))
if FAR:
    cam = A.camera((.6, -9.5, 2.3), (1.42, 0, .25), 62, 11, (1.42, 0, .6))
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
s.render.image_settings.compression = 40


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


for f in frames:
    beat = ((f / 24 + 7.79 - .29) / .375) % 1
    tremble = smooth((f - 40) / 50) * (f < OPEN)
    pop = math.exp(-beat * 5) * tremble
    o = f - OPEN
    opened = 0 if o < 0 else 1 - math.exp(-o / 3.2) * math.cos(o / 3.4)
    lid.rotation_euler.x = math.radians(-4 * pop - 112 * opened)
    bx.location.x = cx + .006 * pop * math.sin(f * 2.7)
    cup.rotation_euler.z = math.radians(-26 + f * .36)
    seam.inputs["Emission Strength"].default_value = 1.5 + 16 * tremble * (.4 + .6 * pop)
    bpy.data.objects["seam"].hide_render = o > 1
    core.inputs["Emission Strength"].default_value = 3 + 9 * min(1, opened)
    glow.data.energy = 40 * min(1.2, opened) * (.85 + .15 * math.exp(-beat * 4))
    s.render.filepath = f"{out}/{f:04d}.png"
    bpy.ops.render.render(write_still=True)
bpy.context.view_layer.update()
c = world_to_camera_view(s, cam, Vector((cx, cy, .95)))
json.dump([c.x * 1920, (1 - c.y) * 1080], open(f"{out}/center.json", "w"))
print("DONE")
