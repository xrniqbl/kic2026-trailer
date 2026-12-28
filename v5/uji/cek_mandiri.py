"""Jalankan ketiga skrip seperti pengguna: gedung polos di SCBD_Buildings, lalu landmark, gedung, LookDev, masing-masing dua kali."""
import runpy, bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
c = bpy.data.collections.new("SCBD_Buildings"); bpy.context.scene.collection.children.link(c)
for i in range(6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 70, 150, 80)); o = bpy.context.object; o.scale = (35, 35, 160)
    bpy.ops.object.transform_apply(location=False, scale=True)
    for k in o.users_collection: k.objects.unlink(o)
    c.objects.link(o)
for _ in range(2):
    for f in ("kic_landmark", "kic_scbd", "kic_lookdev"):
        runpy.run_path(f"C:/Users/Iqbal/Documents/kic2026-trailer/out/Jakarta-CGI-v5l/{f}.py", run_name="__main__")
    print("JUMLAH objek", len(bpy.context.scene.objects), "bahan", len(bpy.data.materials), "grup", len(bpy.data.node_groups))
