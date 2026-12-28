import bpy
r = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for b in r.data.bones: print("TULANG", b.name, "<", b.parent.name if b.parent else None, [round(x, 3) for x in b.head_local], [round(x, 3) for x in b.tail_local])
