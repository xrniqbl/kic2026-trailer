import bpy, sys
for f in ("jalan", "orang"):
    with bpy.data.libraries.load(f"C:/Users/Iqbal/Documents/kic2026-trailer/v5/{f}.blend") as (a, b):
        b.collections = list(a.collections)
    for c in b.collections:
        print("KOL", f, c.name, c.get("laju"), [(o.name, [m.name for m in o.data.materials]) for o in c.objects if o.type == "MESH"])
for m in bpy.data.materials:
    if m.node_tree:
        p = m.node_tree.nodes.get("Principled BSDF")
        l = p and p.inputs["Base Color"].links
        print("MAT", m.name, l and l[0].from_node.type)
