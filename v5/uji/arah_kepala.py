"""Arah wajah sebenarnya di tiap adegan. Model aslinya sudah menunduk; kemiringan itu diukur dari garis mata-dagu lalu ikut dihitung."""
import bpy, sys, math
from mathutils import Vector as V
f, a, b, step = sys.argv[sys.argv.index("--") + 1:][:4]
with bpy.data.libraries.load(f) as (s, d): d.collections = ["hero"]
bpy.context.scene.collection.children.link(d.collections[0])
rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
def naik(n):
    pb = rig.pose.bones[n]
    r = (rig.matrix_world @ pb.matrix).to_3x3().normalized() @ pb.bone.matrix_local.to_3x3().normalized().inverted()
    w = r @ V((0, -1, 0)); return math.degrees(math.asin(max(-1, min(1, w.z)))) - (19 if n == "Head" else 0), math.degrees(math.atan2(w.x, -w.y))
for g in range(int(a), int(b), int(step)):
    bpy.context.scene.frame_set(g)
    h, n, c, p = naik("Head"), naik("Neck1"), naik("Spine1"), naik("Hips")
    print("ARAH %4d kepala naik %6.1f samping %6.1f | leher %6.1f | dada %6.1f | pinggul %6.1f" % (g, *h, n[0], c[0], p[0]))
