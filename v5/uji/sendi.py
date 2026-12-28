"""Hapus pedang, lalu ukur garis tengah lengan, tangan, kaki, dan kepala; potret tangan dari dekat."""
import bpy, sys, math
import numpy as np
from mathutils import Vector as V
out = sys.argv[sys.argv.index("--") + 1]
bpy.data.objects.remove(bpy.data.objects["Part3_1"])
o = bpy.data.objects["Part3"]; me = o.data
key, p, ids = {}, [], []
for v in me.vertices:
    k = tuple(round(x, 4) for x in o.matrix_world @ v.co)
    if k not in key: key[k] = len(p); p.append(len(p))
    ids.append(key[k])
def root(i):
    while p[i] != i: p[i] = p[p[i]]; i = p[i]
    return i
for f in me.polygons:
    a = root(ids[f.vertices[0]])
    for i in f.vertices[1:]:
        b = root(ids[i])
        if a != b: p[b] = a
def isle(face): 
    r = root(ids[me.polygons[face].vertices[0]])
    return np.array([(o.matrix_world @ v.co)[:] for v in me.vertices if root(ids[v.index]) == r])
for n, f in (("lengan_kanan", 6378), ("lengan_kiri", 7243), ("kaki_kiri", 5490), ("kaki_kanan", 5934)):
    q = isle(f)
    print("UKUR", n, len(q))
    zs = np.linspace(q[:, 2].max(), q[:, 2].min(), 15)
    for a, b in zip(zs, zs[1:]):
        w = q[(q[:, 2] <= a) & (q[:, 2] >= b)]
        if len(w): print("UKUR   z %.3f  tengah x %.3f y %.3f  lebar %.3f %.3f n %d" % ((a + b) / 2, *((w.min(0) + w.max(0)) / 2)[:2], *np.ptp(w, 0)[:2], len(w)))
body = isle(0)
for z in np.arange(.15, 1.6, .1):
    w = body[abs(body[:, 2] - z) < .03]
    if len(w): print("UKUR badan z %.2f x %.3f..%.3f y %.3f..%.3f" % (z, w[:, 0].min(), w[:, 0].max(), w[:, 1].min(), w[:, 1].max()))
s = bpy.context.scene
for q in bpy.data.objects:
    if q.type in ("LIGHT", "CAMERA"): q.hide_render = True
s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 24; s.view_settings.view_transform = "Standard"
s.render.resolution_x = s.render.resolution_y = 700
s.world = s.world or bpy.data.worlds.new("w"); s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (.5, .52, .55, 1)
d = bpy.data.lights.new("l", "SUN"); d.energy = 2.2; L = bpy.data.objects.new("l", d); s.collection.objects.link(L)
k = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(k); s.camera = k; k.data.type = "ORTHO"
for i, (c, a, e, w) in enumerate((((-.10, .15, .95), 0, .05, 2.0), ((-.37, -.10, .92), -20, .1, .34), ((-.37, -.10, .92), -110, .1, .34), ((-.02, 0, 1.68), 0, 0, .6), ((.30, .06, .88), 20, .1, .34), ((.30, .06, .88), 110, .1, .34))):
    a = math.radians(a); c = V(c)
    k.location = c + V((math.sin(a), -math.cos(a), e)) * (3 if i in (0, 3) else .5); k.data.clip_start = .3 if i not in (0, 3) else .1; k.data.ortho_scale = w
    k.rotation_euler = L.rotation_euler = (c - k.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
