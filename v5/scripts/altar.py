"""Sisakan altar, kotak, dan piala dari v3/intro.blend ke v5/altar.blend supaya ringan dikirim ke Colab. Berkas aslinya hanya dibaca.
Pakai: blender -b v3/intro.blend --python v5/scripts/altar.py -- <folder_proyek>"""
import sys
import bpy
root = sys.argv[sys.argv.index("--") + 1]
OUT = ("grass_", "fern_", "nettle_", "fir_tree", "boulder", "island_tree", "dead_tree", "ground", "fog", "sun", "cape", "hood", "clasp", "Plane")
old = next(o for o in bpy.data.objects if o.type == "ARMATURE")
drop = {old, *old.children_recursive, *(o for o in bpy.data.objects if o.name.startswith(OUT) or any(m.type == "ARMATURE" and m.object == old for m in o.modifiers))}
bpy.data.batch_remove(drop)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
print("ALTAR", len(bpy.data.objects), "objek; gambar belum terbungkus:", [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file])
bpy.ops.wm.save_as_mainfile(filepath=root + "/v5/altar.blend", copy=True, compress=True)
