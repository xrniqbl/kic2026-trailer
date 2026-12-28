"""Periksa skrip SCBD tanpa merender: tiga gedung contoh, bahan, dan hasil Geometry Nodes."""
import sys
sys.path.insert(0, "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l")
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
c = bpy.data.collections.new("SCBD_Buildings"); bpy.context.scene.collection.children.link(c)
for i, (w, h) in enumerate(((40, 180), (30, 90), (55, 240))):
    me = bpy.data.meshes.new("g"); a = w / 2
    me.from_pydata([(x * a, y * a, z) for z in (0, h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new(f"gedung{i}", me); o.location.x = i * 90; c.objects.link(o)
import kic_scbd as K
K.ATAP_DI_VIEWPORT = True
L = list(c.objects); K.pasang(L, viewport=True); K.cycles_ringan(bpy.context.scene)
dg = bpy.context.evaluated_depsgraph_get()
import collections
for o in L:
    n = collections.Counter(i.object.data.name if i.object.data else "-" for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == o)
    e = o.evaluated_get(dg); print("GEDUNG", o.name, "titik", len(e.data.vertices), "instans", dict(n), "bahan", [m.name for m in e.data.materials if m])
z = [(round(i.matrix_world.translation.z, 1), i.object.name) for i in dg.object_instances if i.is_instance][:8]; print("TINGGI", z)
m = bpy.data.materials["SCBD | Kaca dan beton"]; print("SIMPUL", len(m.node_tree.nodes), "tautan rusak", sum(not l.is_valid for l in m.node_tree.links))
K.utama(); print("ULANG", len(bpy.data.node_groups), [x.name for x in L[0].modifiers])
