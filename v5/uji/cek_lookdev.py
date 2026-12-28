"""Periksa benda besar atap di banyak gedung dan skrip LookDev, tanpa merender."""
import collections, sys
exec(open("C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/cek_scbd.py", encoding="utf8").read().split("for i, (w, h) in enumerate(")[0])
import kic_scbd as K, kic_lookdev as LD
for i in range(40):
    me = bpy.data.meshes.new("g"); a = 18
    me.from_pydata([(x * a, y * a, z) for z in (0, 120) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new(f"g{i}", me); o.location = (i % 8 * 60, i // 8 * 60, 0); c.objects.link(o)
K.pasang(list(c.objects), viewport=True)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
print("ATAP", dict(collections.Counter(i.object.name.split(".")[0] for i in dg.object_instances if i.is_instance)))
LD.utama(); s = bpy.context.scene
print("LOOK", s.view_settings.view_transform, s.view_settings.look, "| langit", s.world.node_tree.nodes[0].sky_type, round(s.world.node_tree.nodes[0].sun_elevation * 57.3, 1), "| blur", s.render.motion_blur_shutter, "| dof", s.camera.data.dof.use_dof)
print("KOMPOSIT", [(n.bl_idname[14:], sum(q.is_linked for q in n.inputs)) for n in s.node_tree.nodes])
g = next(n for n in s.node_tree.nodes if n.bl_idname.endswith("Glare")); print("GLARE", g.glare_type, [(q.name, q.default_value) for q in g.inputs if q.name in ("Threshold", "Size", "Strength")])
