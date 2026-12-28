"""Arah sepatu pengunjung pada pose diam: seluruh mesh sepatu dibanding tulang kaki. + = ke +X."""
import bpy, math, numpy as np
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
with bpy.data.libraries.load(R + "/v5/cadangan13/jalan.blend") as (a, b): b.collections = [c for c in a.collections if c.startswith("jln_") and c.endswith("0")]
d2 = lambda d: round(math.degrees(math.atan2(d[0], -d[1])), 1)
for c in b.collections:
    rig = next(o for o in c.objects if o.type == "ARMATURE"); sh = next(o for o in c.objects if "shoes" in o.name)
    G = {g.index: g.name for g in sh.vertex_groups}; out = []
    for S in ("Left", "Right"):
        I = [v.index for v in sh.data.vertices if sum(g.weight for g in v.groups if G[g.group].startswith(S)) > .5]
        q = np.array([sh.data.vertices[i].co[:] for i in I]); xy = q[:, :2]
        d = np.linalg.eigh(np.cov((xy - xy.mean(0)).T))[1][:, 1]; d *= np.sign(-d[1])
        t = (xy - xy.mean(0)) @ d; lo, hi = np.percentile(t, 12), np.percentile(t, 88)
        g = xy[t > hi].mean(0) - xy[t < lo].mean(0)
        b_ = rig.data.bones; f, j = b_[S + "Foot"], b_[S + "ToeBase"]
        out.append((S[0], "n", len(I), "PCA", d2(d), "tumit-ujung", d2(g), "panjang", round(float(np.ptp(t)), 3), "lebar", round(float(np.ptp((xy - xy.mean(0)) @ [-d[1], d[0]])), 3), "tulang kaki", d2(j.head_local - f.head_local), "tulang jari", d2(j.tail_local - j.head_local), "tengah x", round(float(xy[:, 0].mean()), 3), "z", round(float(q[:, 2].min()), 3), round(float(q[:, 2].max()), 3)))
    print("A", c.name, *out)
