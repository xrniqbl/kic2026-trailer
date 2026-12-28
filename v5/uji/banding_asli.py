"""Bandingkan hero di berkas adegan dengan file asli: titik, muka, UV, bahan, dan tekstur."""
import bpy, sys
import numpy as np
root, hero = sys.argv[sys.argv.index("--") + 1:][:2]
A = {}
for n in ("Part1", "Part1_1", "Part2", "Part3"):
    o = bpy.data.objects[n]; m = o.matrix_world
    A[n] = (np.array([(m @ v.co)[:] for v in o.data.vertices]), len(o.data.polygons), np.array([l.uv[:] for l in o.data.uv_layers[0].data]))
def mat(m):
    b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    return {i.name: tuple(round(x, 3) for x in i.default_value) if hasattr(i.default_value, "__len__") else round(i.default_value, 3) for i in b.inputs if hasattr(i, "default_value") and not i.links and i.type != "SHADER"}
MA = {m.name: mat(m) for m in bpy.data.materials if m.name.endswith("_Mat")}
IA = {i.name: hash(np.array(i.pixels[:], "f4").tobytes()) for i in bpy.data.images if i.size[0]}
with bpy.data.libraries.load(hero) as (s, d): d.collections = ["hero"]
for o in d.collections[0].objects:
    if o.type != "MESH": continue
    n = o.name.rsplit(".", 1)[0] if o.name not in A else o.name
    if n not in A: print("BANDING tambahan", o.name); continue
    P = np.array([v.co[:] for v in o.data.vertices]); a, f, uv = A[n]
    print("BANDING", n, "titik", len(a), "->", len(P), "| muka", f, "->", len(o.data.polygons), end=" ")
    if len(P) == len(a):
        e = np.linalg.norm(P - a, axis=1) * 1000
        print("| bergeser >0,1 mm:", int((e > .1).sum()), "maks %.1f mm" % e.max())
    else: print("| jumlah titik berbeda")
    for m in o.data.materials:
        k = m.name.rsplit(".", 1)[0] if m.name not in MA else m.name
        b = mat(m); print("BANDING   bahan", k, {q: (MA[k][q], b[q]) for q in b if b[q] != MA[k].get(q)} or "sama")
        for t in m.node_tree.nodes:
            if t.type == "TEX_IMAGE":
                h = hash(np.array(t.image.pixels[:], "f4").tobytes()); print("BANDING   tekstur", t.image.name, "sama" if h in IA.values() else "BEDA")
