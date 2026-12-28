"""Shot 3-4: hero di belakang podium, box terbuka, piala di samping.

Pakai: blender -b --python box_shot.py -- <folder_proyek> <keluaran> [frame,frame,...]
Frame 0 = detik 7,79 film. Tutup box terbuka di frame 108 (detik 12,29).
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

args = sys.argv[sys.argv.index("--") + 1:]
root, out = args[0], args[1]
N, OPEN = 180, 108
frames = [int(f) for f in args[2].split(",")] if len(args) > 2 else range(N)
s = A.reset()
s.eevee.taa_render_samples = 24


def card(name, path, w, h, loc, strength=1.0, alpha=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    if alpha:
        mix, tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs[0])
        m.surface_render_method = "BLENDED"
    else:
        nt.links.new(em.outputs[0], o.inputs[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    return ob, em


card("sky", f"{root}/assets/bg/gold.png", 20, 11.25, (0, 5.5, -4.7), 1.6, False)
s.world.node_tree.nodes["Background"].inputs[0].default_value = (.030, .014, .006, 1)
A.cube("floor", (40, 16, .1), (0, 0, -.05), A.mat("floor", (.03, .018, .010), .3, .22, bump=.10, scale=5), 0)
A.cube("podium", (3.0, 1.1, .55), (.1, 0, .275), A.mat("pod", (.022, .016, .014), .6, .28), .02)
A.cube("strip", (3.02, 1.12, .014), (.1, 0, .49), A.mat("strip", (0, 0, 0), 0, 1, (1, .50, .12), 5), 0)

b, lid = A.box(.92, .62, .40)
b.location = (-.12, -.05, .55)
b.rotation_euler.z = math.radians(9)
hero, hem = card("hero", f"{root}/assets/hero/hero_a.png", 2.15, 2.15, (-.10, .78, .30), .95)
tw = .86 * 460 / 740
trophy, tem = card("trophy", f"{root}/assets/trophy/trophy.png", tw, .86, (.98, -.06, .535), 1.0)

A.light("AREA", (-3.2, -3.0, 2.6), (0, 0, .8), (1, .72, .45), 330, 1.8)
A.light("AREA", (2.6, -3.4, 1.6), (0, 0, .7), (.62, .55, 1), 130, 1.4)
A.light("AREA", (3.0, 2.6, 3.0), (.3, 0, .8), (1, .55, .20), 420, 1.4)
A.light("AREA", (-3.0, 2.6, 2.4), (-.2, 0, .8), (1, .60, .28), 340, 1.4)
glow = A.light("POINT", (-.12, -.10, .93), (-.12, 0, 0), (.50, .34, 1), 0)
glow.data.shadow_soft_size = .22
core = bpy.data.materials["core"].node_tree.nodes["Principled BSDF"]
seam = bpy.data.materials["seam"].node_tree.nodes["Principled BSDF"]
bpy.data.objects["seam"].scale = (1, 1, 1)
cam = A.camera((0, -5, 1.4), (0, 0, 1.2), 50, 3.2)
track = {}


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


for f in frames:
    p = f / N
    e = smooth(f / OPEN)
    q = smooth((f - OPEN) / (N - OPEN))
    ang = -.42 + .50 * e + .10 * q
    dist = 5.6 - 1.45 * e - 1.1 * q
    focus = Vector((.22 - .20 * e - .10 * q, 0, 1.12 + .16 * e - .12 * q))
    cam.location = (focus.x + math.sin(ang) * dist, focus.y - math.cos(ang) * dist, 1.05 + .55 * e + .25 * q)
    cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = dist - .1
    yaw = math.atan2(cam.location.x, -cam.location.y)
    trophy.rotation_euler.z = yaw * .9
    hero.rotation_euler.z = yaw * .5
    hero.location.z = .30 + .012 * math.sin(f / 24 * 2.1)
    beat = ((f / 24 + 7.79 - .29) / .375) % 1
    tremble = smooth((f - 60) / 40) * (f < OPEN)
    pop = math.exp(-beat * 5) * tremble
    o = f - OPEN
    opened = 0 if o < 0 else 1 - math.exp(-o / 3.2) * math.cos(o / 3.4)
    lid.rotation_euler.x = math.radians(-3.5 * pop - 112 * opened)
    b.location.x = -.12 + .006 * pop * math.sin(f * 2.7)
    seam.inputs["Emission Strength"].default_value = 1.5 + 16 * tremble * (.4 + .6 * pop)
    bpy.data.objects["seam"].hide_render = o > 1
    core.inputs["Emission Strength"].default_value = 3 + 9 * min(1, opened)
    glow.data.energy = 42 * min(1.2, opened) * (.85 + .15 * math.exp(-beat * 4))
    bpy.context.view_layer.update()
    c = world_to_camera_view(s, cam, Vector((-.12, -.05, .97)))
    track[f] = (c.x * 1920, (1 - c.y) * 1080)
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 96
    s.render.filepath = f"{out}/{f:04d}.jpg"
    bpy.ops.render.render(write_still=True)
json.dump(track, open(f"{out}/track.json", "w"))
print("DONE", len(track))
