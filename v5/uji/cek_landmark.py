"""Periksa Monas dan Tennis Indoor tanpa merender: ukuran, bagian melayang, bidang cacat, dan tumpang tindih."""
import sys
sys.path.insert(0, "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l")
import bpy, bmesh
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import kic_landmark as K
K.monas(1.0); K.tennis(1.0, (200, 0, 0))
bpy.context.view_layer.update()
def titik(o):
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); m = np.array(o.matrix_world)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
for awal in ("Monas", "Senayan"):
    L = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(awal)]
    P = {o.name: titik(o) for o in L}; A = np.concatenate(list(P.values()))
    print("UKURAN", awal, "min", A.min(0).round(1), "maks", A.max(0).round(1), "titik", len(A), "bidang", sum(len(o.data.polygons) for o in L))
    kotak = {n: (p.min(0) - .12, p.max(0) + .12) for n, p in P.items()}
    aman = {n for n, (a, b) in kotak.items() if a[2] < .6}; ubah = True
    while ubah:
        ubah = False
        for n, (a, b) in kotak.items():
            if n not in aman and any((a <= kotak[k][1]).all() and (b >= kotak[k][0]).all() for k in aman): aman.add(n); ubah = True
    print("MELAYANG", awal, sorted(set(kotak) - aman))
    for o in L:
        b = bmesh.new(); b.from_mesh(o.data); nm = sum(not e.is_manifold for e in b.edges); nol = sum(f.calc_area() < 1e-8 for f in b.faces); b.free()
        if nm or nol: print("  ", o.name, "tepi terbuka", nm, "bidang nol", nol)
