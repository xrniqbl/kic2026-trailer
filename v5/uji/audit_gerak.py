"""Ukur kehalusan gerak: lompatan putaran sendi antar frame dan telapak yang meluncur saat menapak."""
import bpy, sys, math
f, a, b = sys.argv[sys.argv.index("--") + 1:][:3]; a, b = int(a), int(b)
with bpy.data.libraries.load(f) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
N = ("Hips", "Spine1", "Head", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg", "mantel2", "kuncir1")
Q, T = {n: [] for n in N}, {s: [] for s in ("Left", "Right")}
for g in range(a, b):
    bpy.context.scene.frame_set(g)
    for n in N: Q[n].append((rig.matrix_world @ rig.pose.bones[n].matrix).to_quaternion())
    for s in T: T[s].append((rig.matrix_world @ rig.pose.bones[s + "ToeBase"].matrix).translation.copy())
def ang(p, q): return math.degrees(2 * math.acos(min(1, abs(p.dot(q)))))
for n in N:
    v = [ang(p, q) for p, q in zip(Q[n], Q[n][1:])]
    j = [abs(y - x) for x, y in zip(v, v[1:])]
    k = max(range(len(j)), key=j.__getitem__)
    print("AUDIT %-13s putaran maks %.1f derajat/frame, sentakan maks %.1f di frame %d" % (n, max(v), j[k], a + k + 1))
for s, p in T.items():
    low = min(q.z for q in p)
    slip = [(y - x).to_2d().length * 100 for x, y in zip(p, p[1:]) if x.z < low + .015 and y.z < low + .015]
    print("AUDIT telapak", s, "menapak", len(slip), "frame, geser maks %.2f cm" % max(slip or [0]), "rata %.2f" % (sum(slip) / max(1, len(slip))), "lebih dari 1 cm:", sum(x > 1 for x in slip))
