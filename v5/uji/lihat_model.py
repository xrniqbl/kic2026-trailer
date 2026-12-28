import bpy, sys, math
from mathutils import Vector as V
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
M = [o for o in bpy.data.objects if o.type == "MESH"]
for o in bpy.data.objects:
    if o.type in ("LIGHT", "CAMERA"): o.hide_render = True
P = [o.matrix_world @ v.co for o in M for v in o.data.vertices]
lo, hi = V([min(p[i] for p in P) for i in range(3)]), V([max(p[i] for p in P) for i in range(3)])
print("ISI kotak", lo[:], hi[:])
for o in M:
    q = [o.matrix_world @ v.co for v in o.data.vertices]
    print("ISI", o.name, [round(min(p[i] for p in q), 2) for i in range(3)], [round(max(p[i] for p in q), 2) for i in range(3)])
for m in bpy.data.materials:
    if m.node_tree: print("ISI bahan", m.name, [(n.type, n.image.name if n.type == "TEX_IMAGE" and n.image else "") for n in m.node_tree.nodes])
c = (lo + hi) / 2; r = (hi - lo).length
s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 24
s.view_settings.view_transform = "Standard"
s.render.resolution_x = s.render.resolution_y = 700
s.world = s.world or bpy.data.worlds.new("w"); s.world.use_nodes = True
s.world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .57, .6, 1)
d = bpy.data.lights.new("l", "SUN"); d.energy = 2.2
L = bpy.data.objects.new("l", d); s.collection.objects.link(L)
k = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(k); s.camera = k
k.data.type, k.data.ortho_scale = "ORTHO", max(hi - lo) * 1.08
for i, a in enumerate((0, 45, 90, 180, 270, 315)):
    a = math.radians(a)
    k.location = c + V((math.sin(a), -math.cos(a), .12)) * r * 2
    k.rotation_euler = L.rotation_euler = (c - k.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
