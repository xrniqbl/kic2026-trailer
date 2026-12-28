import bpy
print("TULANG",[b.name for b in next(o for o in bpy.data.objects if o.type=="ARMATURE").data.bones])
print("OBJEK",[(o.name,o.type,len(o.data.vertices) if o.type=="MESH" else 0) for o in bpy.data.objects][:40])
o=bpy.data.objects.get("body_show"); print("KUNCI",[k.name for k in o.data.shape_keys.key_blocks] if o and o.data.shape_keys else None, bpy.context.scene.frame_start,bpy.context.scene.frame_end)
