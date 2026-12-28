import bpy
from collections import Counter
s = bpy.context.scene
print("ISI frame", s.frame_start, s.frame_end, "jumlah", len(bpy.data.objects))
print("ISI nama", Counter(o.name.split(".")[0] for o in bpy.data.objects).most_common(70))
for o in bpy.data.objects:
    if o.type in ("ARMATURE", "EMPTY", "LIGHT") or o.animation_data:
        print("ISI", o.type, o.name, [round(x, 2) for x in o.matrix_world.translation], "induk", o.parent.name if o.parent else None, "gerak" if o.animation_data and o.animation_data.action else "")
