import bpy
for i in bpy.data.images:
    if "pine" in i.filepath or "pine" in i.name: print("PINUS", i.name, "terbungkus", bool(i.packed_file), "ukuran", tuple(i.size), "pemakai", i.users, i.filepath)
for m in bpy.data.materials:
    if "pine" in m.name: print("BAHAN", m.name, [(n.image.name if n.image else None) for n in m.node_tree.nodes if n.type == "TEX_IMAGE"])
