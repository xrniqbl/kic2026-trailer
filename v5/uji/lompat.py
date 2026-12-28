"""Rincian lengan kanan di sekitar satu lompatan: siku, tekukan, dan puntiran per frame."""
import bpy, sys, math
f, a, b = sys.argv[sys.argv.index("--") + 1:][:3]
with bpy.data.libraries.load(f) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE"); P = None
for g in range(int(a), int(b)):
    bpy.context.scene.frame_set(g); m = {n: rig.pose.bones["Right" + n].matrix.copy() for n in ("Shoulder", "Arm", "ForeArm", "Hand")}
    A, E, W = (m[n].translation for n in ("Arm", "ForeArm", "Hand")); v = (W - A).normalized(); q = (E - A) - v * (E - A).dot(v); h = rig.pose.bones["Hips"].matrix.translation
    Q = {n: x.to_quaternion() for n, x in m.items()}
    print("LOMPAT", g, "siku-pinggul", [round(x * 100, 1) for x in E - h], "tangan-pinggul", [round(x * 100, 1) for x in W - h], "tekuk cm %.1f arah %s" % (q.length * 100, [round(x, 2) for x in q.normalized()]), "putar", {n: round(math.degrees(2 * math.acos(min(1, abs(Q[n].dot(P[n]))))), 1) for n in Q} if P else ""); P = Q
