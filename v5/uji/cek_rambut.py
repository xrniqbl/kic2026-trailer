import bpy, sys
for f in ("orang", "jalan"):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f"{sys.argv[sys.argv.index('--')+1]}/v5/{f}.blend") as (a, b): b.collections = a.collections[:]
    for c in b.collections[::4 if f == "orang" else 2]:
        print("KOL", f, c.name)
        for o in c.objects:
            if o.type != "MESH": continue
            m = o.data.materials[0] if o.data.materials else None
            t = [(k.image.name, tuple(k.image.size), k.image.packed_file is not None) for k in m.node_tree.nodes if k.type == "TEX_IMAGE" and k.image] if m else None
            print("   ", o.name, len(o.data.vertices), len(o.data.polygons), "sembunyi", o.hide_render, m and m.name, m and m.surface_render_method, t, [x.type for x in o.modifiers])
