"""Cari potongan 6 detik di rekaman asli yang paling cocok untuk penonton: tangan tinggi dan terus bergerak, kaki hampir diam."""
import bpy, sys, os
import numpy as np
root = sys.argv[sys.argv.index("--") + 1]
for c in ("15_05", "15_11", "56_02", "49_02", "120_04"):
    old = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=f"{root}/v5/dl/mocap_sorak/{c}.bvh", global_scale=.056444, use_fps_scale=False, axis_forward="-Z", axis_up="Y")
    o = (set(bpy.data.objects) - old).pop(); n = int(o.animation_data.action.frame_range[1])
    A = {b: [] for b in ("LeftHand", "RightHand", "Head", "Hips", "LeftFoot", "RightFoot")}
    for k in range(5, n, 5):
        bpy.context.scene.frame_set(k)
        for b in A: A[b].append((o.matrix_world @ o.pose.bones[b].matrix).translation[:])
    A = {b: np.array(v) for b, v in A.items()}
    S, R = 144, []
    for i in range(0, len(A["Head"]) - S, 12):
        w = slice(i, i + S)
        hi = {b: float((A[b][w, 2] > A["Head"][w, 2] - .12).mean()) for b in ("LeftHand", "RightHand")}
        sp = {b: float(np.linalg.norm(np.diff(A[b][w], axis=0), axis=1).mean()) * 24 for b in ("LeftHand", "RightHand")}
        ft = float(max(np.ptp(A[b][w, :2], axis=0).max() for b in ("LeftFoot", "RightFoot")))
        R.append((5 + i * 5, hi["LeftHand"], hi["RightHand"], sp["LeftHand"], sp["RightHand"], ft))
    for name, key in (("DUA", lambda r: min(r[1], r[2]) + .15 * min(1.5, (r[3] + r[4]) / 2) - .3 * r[5]), ("KANAN", lambda r: r[2] - .4 * r[1] + .15 * min(1.5, r[4]) - .3 * r[5]), ("KIRI", lambda r: r[1] - .4 * r[2] + .15 * min(1.5, r[3]) - .3 * r[5])):
        for r in sorted(R, key=key, reverse=True)[:2]:
            print("SORAK", c, name, "mulai", r[0], "tinggi kiri %.0f%% kanan %.0f%% laju %.2f %.2f m/dtk kaki geser %.2f m" % (r[1] * 100, r[2] * 100, *r[3:]))
    bpy.data.objects.remove(o)
