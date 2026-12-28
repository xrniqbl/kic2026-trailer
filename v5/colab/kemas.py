"""Siapkan .blend untuk Colab: gambar dan font dikemas ke dalam file, cache jubah dilepas. File asli hanya dibaca.
Pakai: blender -b v3/hero_test.blend --python v5/colab/kemas.py -- <keluaran.blend>"""
import sys
import bpy
out = sys.argv[-1]
for o in list(bpy.data.objects):
    if o.name.startswith(("cape", "hood", "clasp")) or o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
sisa = [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file]
luar = [m.filepath for o in bpy.data.objects for m in o.modifiers if m.type == "MESH_CACHE"]
print("BELUM TERKEMAS", sisa, luar, [l.filepath for l in bpy.data.libraries])
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True)
print("KEMAS OK")
