"""Data untuk meluruskan kaki pengunjung: sol sepatu tiap orang dan tapakan yang terdeteksi setelah laju dihitung."""
import sys
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy, numpy as np, kaki, motion as MO
with bpy.data.libraries.load(R + "/v5/jalan.blend") as (a, b): b.collections = [c for c in a.collections if c.startswith("jln_")]
for c in b.collections:
    bpy.context.scene.collection.children.link(c)
    rig = next(o for o in c.objects if o.type == "ARMATURE"); sh = next(o for o in c.objects if "shoes" in o.name)
    X = kaki.sepatu(sh); sk = MO.Skel(rig); P = MO.grab(rig, 300); H = [sk.fk(p)[1] for p in P]; v = c["laju"]
    ujung = int(rig.animation_data.action.frame_range[1])
    out = []
    for S in ("Left", "Right"):
        T = np.array([h[S + "ToeBase"][:] for h in H]); T[:, 1] -= v * np.arange(1, 301)
        out.append((S[0], "yaw sepatu", round(X[S][2], 1), "sol", len(X[S][0]), "tapakan", len(kaki.tapakan(T)), kaki.tapakan(T)[1:4]))
    print("O", c.name, "skala rig", tuple(round(x, 2) for x in rig.scale), "aksi sampai", ujung, "matriks sepatu", [round(x, 2) for x in sh.matrix_world.translation], *out)
