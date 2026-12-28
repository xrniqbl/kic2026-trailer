"""Daftar semua lampu di adegan kotak pada frame wajah, urut menurut perkiraan terangnya di kepala hero."""
import bpy, sys, math
R = sys.argv[sys.argv.index("--") + 1]
sys.path[:0] = [R + "/v5/scripts"]
sys.argv = ["x", "--", R, R + "/v5/uji/kosong", "320", "4", "1", "0", "0"]
exec(compile(open(R + "/v5/scripts/kotak.py", encoding="utf8").read().replace("__file__", repr(R + "/v5/scripts/kotak.py")), "kotak", "exec"))
s = bpy.context.scene
s.frame_set(I3.PRE + 171)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE" and "Head" in o.data.bones)
h = (rig.matrix_world @ rig.pose.bones["Head"].matrix).translation
for o in bpy.data.objects:
    if o.type == "LIGHT":
        d = (o.matrix_world.translation - h).length
        print("LAMPU", o.data.type, "energi %.1f" % o.data.energy, "jarak %.1f" % d, "terang %.2f" % (o.data.energy if o.data.type == "SUN" else o.data.energy / d ** 2), [round(c, 2) for c in o.data.color])
print("DUNIA", [(n.type, [round(i.default_value, 3) for i in n.inputs if i.type == "VALUE"]) for n in s.world.node_tree.nodes if n.type in ("BACKGROUND", "MAP_RANGE")], "paparan", s.view_settings.exposure)
