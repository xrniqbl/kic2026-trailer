import bpy, os
b = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file and i.filepath and not os.path.exists(bpy.path.abspath(i.filepath))]
h = [o.name for o in bpy.data.objects if o.library]; print("CEK", os.path.basename(bpy.data.filepath), "gambar hilang", len(b), b[:3], "| kamera", bool(bpy.context.scene.camera), "| pustaka luar", len(bpy.data.libraries), "| render ke", bpy.context.scene.render.filepath)
