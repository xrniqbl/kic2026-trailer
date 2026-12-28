"""Hanya membaca: koleksi, objek, bahan, dan setelan render scene v5k."""
import bpy, collections
s = bpy.context.scene
print("VERSI", bpy.data.version, "MESIN", s.render.engine, "FRAME", s.frame_start, s.frame_end, s.render.fps, "VIEW", s.view_settings.view_transform, s.view_settings.look, "UNIT", s.unit_settings.scale_length)
def cetak(c, d=0):
    J = collections.Counter(o.type for o in c.objects)
    print("KOL", "  " * d + c.name, dict(J), "titik", sum(len(o.data.vertices) for o in c.objects if o.type == "MESH"))
    for x in c.children: cetak(x, d + 1)
cetak(s.collection)
print("SCBD_Buildings", "SCBD_Buildings" in bpy.data.collections)
print("INDUK", [(o.name, tuple(round(x, 1) for x in o.location)) for o in bpy.data.objects if o.type == "EMPTY"][:30])
print("BAHAN", [m.name for m in bpy.data.materials][:60])
print("GAMBAR", [i.name for i in bpy.data.images])
print("DUNIA", [n.bl_idname for n in s.world.node_tree.nodes] if s.world and s.world.node_tree else None)
