"""Ukur tiap rekaman jalan: panjang, laju, ayunan tangan kiri/kanan, dan seberapa lurus jalurnya. Berkas hanya dibaca sebagai BVH."""
import bpy, glob, math, os, sys
from mathutils import Vector as V
R = sys.argv[sys.argv.index("--") + 1]
for f in sorted(glob.glob(R + "/v5/dl/mocap_jalan/*.bvh") + glob.glob(R + "/v3/dl/mocap/0*.bvh")):
    if not open(f, errors="ignore").read(9) == "HIERARCHY": print("JALAN bukan BVH", f); continue
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.import_anim.bvh(filepath=f, global_scale=.056444, axis_forward="-Z", axis_up="Y", update_scene_fps=False)
    o = bpy.context.object; n = int(o.animation_data.action.frame_range[1]); P = []
    for k in range(5, n, 5):
        bpy.context.scene.frame_set(k); m = lambda b: (o.matrix_world @ o.pose.bones[b].matrix).translation.copy()
        P.append({b: m(b) for b in ("Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot", "Head")})
    a, b = P[0]["Hips"], P[-1]["Hips"]; d = (b - a).to_2d(); L = d.length; d.normalize(); sm = V((-d.y, d.x))
    maju = lambda k: [(p[k] - p["Hips"]).to_2d().dot(d) for p in P]
    sisi = max(abs((p["Hips"] - a).to_2d().dot(sm)) for p in P)
    print("JALAN", os.path.basename(f), "detik %.1f laju %.2f m/dtk | ayun kiri %.0f cm kanan %.0f cm | kaki %.0f cm | menyimpang %.0f cm | naik-turun %.1f cm" % (n / 120, L / (n / 120), *(100 * (max(maju(k)) - min(maju(k))) for k in ("LeftHand", "RightHand", "LeftFoot")), sisi * 100, 100 * (max(p["Head"].z for p in P) - min(p["Head"].z for p in P))))
