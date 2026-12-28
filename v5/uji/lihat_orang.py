"""Potret kepala dan badan tiap orang dari dekat: berkas (orang|jalan), depan dan belakang.
Pakai: blender -b --python v5/uji/lihat_orang.py -- <folder_proyek> <orang|jalan> <keluaran.jpg> [frame]"""
import sys
import bpy
from mathutils import Vector as V

root, f, out, *q = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
with bpy.data.libraries.load(f"{root}/v5/{f}.blend") as (a, b):
    names = {}
    for c in a.collections:
        if c.startswith(("org_", "jln_")):
            names.setdefault(c[4], c)
    b.collections = [names[k] for k in sorted(names)]
s = bpy.context.scene
for k, c in enumerate(b.collections):
    for r, z in ((0, 0), (1, 3.14159)):
        o = bpy.data.objects.new("i", None)
        o.instance_type, o.instance_collection = "COLLECTION", c
        o.location, o.rotation_euler.z = ((k - 3.5) * .62, 0, -1.15 * r), z
        s.collection.objects.link(o)
s.render.engine = "BLENDER_EEVEE"
s.eevee.taa_render_samples = 32
s.render.resolution_x, s.render.resolution_y = 1920, 900
s.view_settings.view_transform = "AgX"
s.world = s.world or bpy.data.worlds.new("w")
s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .38, .45, 1)
L = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
L.data.energy, L.rotation_euler = 2.5, (.8, .2, -.5)
s.collection.objects.link(L)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
s.collection.objects.link(c)
s.camera, c.data.type, c.data.ortho_scale = c, "ORTHO", 5.0
c.location, c.rotation_euler = (0, -8, .95), (1.5708, 0, 0)
s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 93
s.frame_set(int(q[0]) if q else 20)
s.render.filepath = out
bpy.ops.render.render(write_still=True)
