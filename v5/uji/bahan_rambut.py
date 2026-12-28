import bpy, sys
R = sys.argv[sys.argv.index("--") + 1]
for f, c in (("orang", None), ("jalan", None)):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f"{R}/v5/{f}.blend") as (a, b): b.collections = a.collections[:]
    seen = set()
    for q in b.collections:
        for o in q.objects:
            if o.type == "MESH" and any(k in o.name for k in ("short", "long", "bob", "pony")) and o.name.split(".")[1] not in seen:
                seen.add(o.name.split(".")[1]); m = o.data.materials[0]
                p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                im = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
                px = im.pixels[:]; A = px[3::4]
                print("RAMBUT", f, o.name, "alpha terhubung", bool(p.inputs["Alpha"].links), "rough", round(p.inputs["Roughness"].default_value, 2), "alpha rata", round(sum(A) / len(A), 2), "warna rata", [round(sum(px[k::4]) / len(A), 2) for k in range(3)], "nodes", [n.type for n in m.node_tree.nodes])
