"""Petakan bagian terpisah model Musashi: titik yang berimpit dilas dulu, lalu tiap pulau dicatat letak dan warna rata-ratanya."""
import bpy, sys
from mathutils import Vector as V
img = {}
def tex(m):
    if m.name not in img:
        i = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and not n.image.name.endswith(".001"))
        img[m.name] = (i.size[0], i.size[1], i.pixels[:])
    return img[m.name]
for name in ("Part3", "Part3_1"):
    o = bpy.data.objects[name]; me = o.data
    key, p = {}, []
    ids = []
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
    G = {}
    for f in me.polygons: G.setdefault(root(ids[f.vertices[0]]), []).append(f)
    w, h, px = tex(me.materials[0]); uv = me.uv_layers[0].data
    for n, (r, F) in enumerate(sorted(G.items(), key=lambda q: -len(q[1]))):
        q = [o.matrix_world @ me.vertices[i].co for f in F for i in f.vertices]
        lo, hi = [min(c[i] for c in q) for i in range(3)], [max(c[i] for c in q) for i in range(3)]
        c = [0, 0, 0]
        for f in F:
            u = sum((uv[l].uv for l in f.loop_indices), V((0, 0))) / len(f.loop_indices)
            j = (int(u.y % 1 * h) * w + int(u.x % 1 * w)) * 4
            for k in range(3): c[k] += px[j + k] / len(F)
        print("PULAU", name, n, "muka", len(F), "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), "warna", [round(k, 2) for k in c], "wajah0", F[0].index)
print("UV", [(o.name, [u.name for u in o.data.uv_layers], len(o.data.color_attributes)) for o in bpy.data.objects if o.type == "MESH"])
