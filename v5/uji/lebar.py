"""Lebar badan, celana, mantel, dan sarung pedang di tiap ketinggian: ruang yang tersedia untuk lengan."""
import bpy, sys, numpy as np
sys.path[:0] = ["v5/scripts", "v3/scripts"]
with bpy.data.libraries.load(sys.argv[sys.argv.index("--") + 1]) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
import pisah
o = next(o for o in d.collections[0].objects if o.type == "MESH" and "Part3" in o.name); F = pisah.bagian(o)
X = np.array([v.co[:] for v in o.data.vertices])
for n, f in F.items():
    I = np.unique([i for t in f for i in t]); P = X[I]
    print("LEBAR", n, len(I), {round(z, 2): (round(P[k, 0].min(), 2), round(P[k, 0].max(), 2), round(P[k, 1].min(), 2), round(P[k, 1].max(), 2)) for z in np.arange(.7, 1.45, .1) if (k := np.abs(P[:, 2] - z) < .05).sum() > 3})
