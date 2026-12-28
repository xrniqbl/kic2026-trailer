"""Pisahkan dua masalah: telapak bergeser selama menapak, dan kaki yang melangkah terlalu rendah di atas lantai."""
import bpy, sys
f, a, b = sys.argv[sys.argv.index("--") + 1:][:3]; a, b = int(a), int(b)
with bpy.data.libraries.load(f) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
T = {s: [] for s in ("Left", "Right")}
for g in range(a, b):
    bpy.context.scene.frame_set(g)
    for s in T: T[s].append((rig.matrix_world @ rig.pose.bones[s + "ToeBase"].matrix).translation.copy())
for s, p in T.items():
    low = min(q.z for q in p)
    v = [(y - x).to_2d().length * 100 for x, y in zip(p, p[1:])]
    on = [v[i] < 2.2 and p[i].z < low + .03 for i in range(len(v))]
    spans, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1]: j += 1
            if j - i >= 3: spans.append((i, j))
            i = j + 1
        else: i += 1
    drift = [(max((p[k] - p[i]).to_2d().length for k in range(i, j + 1)) * 100, a + i, a + j) for i, j in spans]
    print("KAKI", s, "tapakan", len(spans), "geser per tapakan maks %.1f cm (frame %d-%d)" % max(drift or [(0, 0, 0)]), "rata %.1f" % (sum(q[0] for q in drift) / max(1, len(drift))),
          "| naik saat menapak maks %.1f cm" % max([(max(p[k].z for k in range(i, j + 1)) - low) * 100 for i, j in spans] or [0]))
    fast = [(v[i], a + i, round((p[i].z - low) * 100, 1)) for i in range(len(v)) if v[i] >= 2.2 and p[i].z < low + .015]
    print("KAKI   melangkah terlalu rendah:", len(fast), "frame", [(round(x, 1), g, z) for x, g, z in sorted(fast, reverse=True)[:5]])
