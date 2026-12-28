import bpy
for n in ("Part1_Mat", "Part2_Mat", "Part3_Mat"):
    m = bpy.data.materials[n]
    b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    print("BAHAN", n, {k: (round(b.inputs[k].default_value, 3), bool(b.inputs[k].links)) for k in ("Metallic", "Roughness", "Specular IOR Level", "Alpha", "Sheen Weight", "Coat Weight", "Emission Strength")})
    for l in m.node_tree.links: print("BAHAN   ", l.from_node.type, l.from_node.image.name if l.from_node.type == "TEX_IMAGE" else "", l.from_socket.name, "->", l.to_node.type, l.to_socket.name)
    for q in m.node_tree.nodes:
        if q.type == "TEX_IMAGE":
            i = q.image; k = len(i.pixels) // 4 // 2 * 4
            print("BAHAN   ", i.name, i.colorspace_settings.name, "contoh", [round(x, 2) for x in i.pixels[k:k + 4]])
        if q.type == "NORMAL_MAP": print("BAHAN    kekuatan normal", q.inputs["Strength"].default_value)
