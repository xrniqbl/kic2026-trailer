"""Tubuh laki-laki dengan wajah manusia: kulit, mata, alis, bulu mata, rambut (paket MakeHuman, CC0).

Uji wajah: blender -b --python man.py -- <folder_proyek> <keluaran.png> [rambut alis]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import hands
import locks
from mathutils import Vector

HAIR, BROW = "short04", "eyebrow009"
FACE = {  # bentuk wajah: rahang tegas, tulang pipi, hidung lurus, alis rendah
    "chin/chin-width-incr": .35, "chin/chin-bones-incr": .45, "chin/chin-prominent-incr": .30, "head/head-rectangular": .25,
    "cheek/l-cheek-bones-incr": .35, "cheek/r-cheek-bones-incr": .35, "cheek/l-cheek-volume-decr": .30, "cheek/r-cheek-volume-decr": .30,
    "eyebrows/eyebrows-trans-down": .35, "nose/nose-point-up": .10, "nose/nose-hump-incr": .15, "neck/neck-scale-horiz-incr": .35,
    "neck/neck-scale-depth-incr": .25, "neck/neck-scale-vert-incr": .35, "mouth/mouth-upperlip-volume-decr": .20, "mouth/mouth-scale-horiz-incr": .15,
    "hands/l-hand-scale-incr": .15, "hands/r-hand-scale-incr": .15}
BLINK = ("expression/units/asian/eye-left-closure", "expression/units/asian/eye-right-closure")


def skin_material(path):
    m = bpy.data.materials.new("h_skin")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    h = n.new("ShaderNodeHueSaturation")
    h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = 1.05, .80
    l.new(t.outputs["Color"], h.inputs["Color"])
    l.new(h.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .50
    b.inputs["Specular IOR Level"].default_value = .42
    b.inputs["Subsurface Weight"].default_value = .22
    b.inputs["Subsurface Radius"].default_value = (1, .35, .18)
    b.inputs["Subsurface Scale"].default_value = .006
    c = n.new("ShaderNodeTexCoord")
    v = n.new("ShaderNodeTexNoise")
    v.inputs["Scale"].default_value, v.inputs["Detail"].default_value = 520, 5
    l.new(c.outputs["Object"], v.inputs["Vector"])
    u = n.new("ShaderNodeBump")
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = .22, .0012
    l.new(v.outputs[0], u.inputs["Height"])
    l.new(u.outputs[0], b.inputs["Normal"])
    return m


def make_man(root, hair=HAIR, brow=BROW):
    """Mengembalikan body, rig, dan bagian kepala. Bentuk sudah dibakar ke mesh, hanya kedip yang tersisa sebagai shape key."""
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    A, T = f"{root}/v3/dl/mhassets/x", f"{root}/v3/blender_user/extensions/user_default/mpfb/data/targets"
    info = TargetService.get_default_macro_info_dict()
    info.update(gender=1.0, age=.5, muscle=.74, weight=.50, height=.66, proportions=.80)
    info["race"] = dict(asian=.80, caucasian=.20, african=0.)
    body = HumanService.create_human(macro_detail_dict=info)
    for k, w in FACE.items():
        TargetService.load_target(body, f"{T}/{k}.target.gz", weight=w, name=k.split("/")[-1])
    rig = HumanService.add_builtin_rig(body, "cmu_mb")
    parts = {}
    for key, kind, f in (("eyes", "Eyes", "eyes/high-poly/high-poly"), ("brow", "Eyebrows", f"eyebrows/{brow}/{brow}"), ("lash", "Eyelashes", "eyelashes/eyelashes02/eyelashes02"), ("hair", "Hair", f"hair/{hair}/{hair}"), ("shoes", "Clothes", "shoes03/shoes03")):
        parts[key] = HumanService.add_mhclo_asset(f"{A}/{f}.mhclo", body, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN")
        parts[key].name = "h_" + key
    TargetService.bake_targets(body)
    shapes = hands.curl(body, T.replace("/targets", ""))
    base = [v.co.copy() for v in body.data.vertices]
    for k in BLINK:
        TargetService.load_target(body, f"{T}/{k}.target.gz", weight=0., name=k.split("/")[-1])
    hands.add_shapes(body, shapes)
    # bulu mata mengikuti kelopak: ambil pergeseran titik kelopak terdekat
    from mathutils.kdtree import KDTree
    keys = [body.data.shape_keys.key_blocks[k.split("/")[-1]] for k in BLINK]
    move = [i for i in range(len(base)) if any((q.data[i].co - base[i]).length > 1e-4 for q in keys)]
    tree = KDTree(len(move))
    for i in move:
        tree.insert(base[i], i)
    tree.balance()
    o = parts["lash"]
    o.shape_key_add(name="Basis")
    for q in keys:
        s = o.shape_key_add(name=q.name)
        s.value = 0      # Blender memberi nilai awal 1
        for v in o.data.vertices:
            near = tree.find_n(v.co, 3)
            w = [1 / (d + 1e-4) for _, _, d in near]
            s.data[v.index].co = v.co + sum(((q.data[i].co - base[i]) * k for (_, i, _), k in zip(near, w)), Vector()) / sum(w)
    for m in parts["hair"].data.materials:      # alas gelap di bawah helai rambut
        for q in m.node_tree.nodes:
            if q.type == "BSDF_PRINCIPLED":
                for l in list(q.inputs["Base Color"].links):
                    h = m.node_tree.nodes.new("ShaderNodeHueSaturation")
                    h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .5, .38
                    m.node_tree.links.new(l.from_socket, h.inputs["Color"])
                    m.node_tree.links.new(h.outputs[0], q.inputs["Base Color"])
                q.inputs["Roughness"].default_value = .55
    parts["locks"] = o = locks.grow(body, parts["hair"])
    o.parent = rig
    m = o.modifiers.new("rig", "ARMATURE")
    m.object = rig
    skin = skin_material(f"{A}/skins/young_asian_male/young_lightskinned_male_diffuse3.png")
    return body, rig, parts, skin


def blink(parts_and_body, v, frame=None):
    for o in parts_and_body:
        for k in BLINK:
            q = o.data.shape_keys.key_blocks[k.split("/")[-1]]
            q.value = v
            if frame is not None:
                q.keyframe_insert("value", frame=frame)


if __name__ == "__main__":
    v = sys.argv[sys.argv.index("--") + 1:]
    root, out = v[:2]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    s = bpy.context.scene
    body, rig, parts, skin = make_man(root, *v[2:4])
    print("TINGGI", round(body.dimensions.z, 2), {k: (len(o.data.vertices), [m.name for m in o.data.materials], [m.type for m in o.modifiers]) for k, o in parts.items()}, [m.type for m in body.modifiers], skin.node_tree.nodes["Image Texture"].image.size[:])
    body.data.materials.clear()
    body.data.materials.append(skin)
    body.modifiers.new("ss", "SUBSURF").render_levels = 1
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples, s.eevee.use_raytracing = 32, True
    s.view_settings.view_transform = "AgX"
    s.render.resolution_x, s.render.resolution_y = 520, 600
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .12, .15, 1)
    hd = rig.matrix_world @ rig.data.bones["Head"].head_local
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera = c
    for p, col, e in (((-1.0, -1.4, .7), (1, .88, .74), 38), ((1.3, .9, .8), (.6, .75, 1), 60)):
        d = bpy.data.lights.new("l", "AREA")
        d.energy, d.color, d.size = e, col, .7
        o = bpy.data.objects.new("l", d)
        s.collection.objects.link(o)
        o.location = hd + Vector(p)
        o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()
    b, e = os.path.splitext(out)
    for i, (off, lens, z, bl) in enumerate((((0, -1.5, .06), 75, .08, 0), ((-.9, -1.2, .06), 75, .08, 0), ((1.4, -.2, .06), 75, .08, 1), ((.9, -4.2, -.3), 45, -.66, 0))):
        blink((body, parts["lash"]), bl)
        c.location, c.data.lens = hd + Vector(off), lens
        c.rotation_euler = (hd + Vector((0, 0, z)) - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{b}_{i}{e}"
        bpy.ops.render.render(write_still=True)
    print("DONE")
