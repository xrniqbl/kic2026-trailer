"""Seberapa jauh lengan hero dari badan saat berjalan, dibanding pose asli model. Sudut diukur dari garis tegak."""
import bpy, sys, math, numpy as np
f, a, b = sys.argv[sys.argv.index("--") + 1:][:3]
with bpy.data.libraries.load(f) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
def ukur():
    H = {n: (rig.matrix_world @ rig.pose.bones[n].matrix).translation.copy() for n in ("Hips", "LeftUpLeg", "RightUpLeg", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")}
    x = (H["LeftUpLeg"] - H["RightUpLeg"]).to_2d().normalized(); r = {}
    for S, sx in (("Left", 1), ("Right", -1)):
        p, e, w = (H[S + n] for n in ("Arm", "ForeArm", "Hand")); sisi = lambda v: v.to_2d().dot(x) * sx
        r[S] = (math.degrees(math.atan2(sisi(e - p), p.z - e.z)), sisi(w - H["Hips"]) * 100, sisi(e - H["Hips"]) * 100, 180 - math.degrees((e - p).angle(w - e)), (w - H["Hips"]).z * 100)
    return r
rig.data.pose_position = "REST"; bpy.context.view_layer.update(); print("LENGAN asli", {k: [round(q) for q in v] for k, v in ukur().items()}); rig.data.pose_position = "POSE"
R = {"Left": [], "Right": []}
for g in range(int(a), int(b), 3):
    bpy.context.scene.frame_set(g)
    for k, v in ukur().items(): R[k].append(v)
for k, v in R.items():
    v = np.array(v); print("LENGAN", f.split("hero_")[-1], k, "lengan atas ke samping (der) med %.0f maks %.0f | tangan dari tengah pinggul (cm) med %.0f maks %.0f | siku (cm) med %.0f | tekuk siku med %.0f" % (np.median(v[:, 0]), v[:, 0].max(), np.median(v[:, 1]), v[:, 1].max(), np.median(v[:, 2]), np.median(v[:, 3])))
