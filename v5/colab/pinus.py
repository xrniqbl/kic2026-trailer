"""Simpan hanya tiga pinus yang dipakai, tekstur dikecilkan dan dikemas, supaya kiriman ke Colab ringan."""
import os, sys, bpy
src, out = sys.argv[-2:]
with bpy.data.libraries.load(src) as (a, b):
    b.objects = [n for n in a.objects if n in ("pine_tree_01_a_LOD1", "pine_tree_01_b_LOD1", "pine_tree_01_c_LOD1")]
for i in bpy.data.images:
    if i.source == "FILE" and i.size[0] > 512:
        i.scale(512, max(1, 512 * i.size[1] // i.size[0]))
    if i.source == "FILE" and i.size[0]:
        i.pack()
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.data.libraries.write(out, set(b.objects), fake_user=True, compress=True)
print("PINUS OK", len(b.objects))
