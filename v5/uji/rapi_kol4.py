import json
D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
def ubah(nama, L):
    t = open(D + nama, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (nama, t.count(a), a[:80])
        t = t.replace(a, b)
    open(D + nama, "w", encoding="utf8").write(t)
ubah("kic_kolosal.py", [
('    kunci(burung, "location", F, np.stack([np.full(len(F), burung.location.x), np.full(len(F), burung.location.y), z], 1))\n',
'''    geser = []                                                       # Follow Curve ikut memutar lokasi objek, jadi kenaikan dihitung di ruang jalur
    for f, dz in zip(F, z):
        s.frame_set(int(f))
        C = (burung.matrix_world.to_quaternion().to_matrix() @ burung.matrix_basis.to_quaternion().to_matrix().transposed())
        geser.append(tuple(V((burung.location.x, burung.location.y, 0)) + C.transposed() @ V((0, 0, dz))))
    kunci(burung, "location", F, geser)
'''),
('        bpy.data.batch_remove(list(k.objects))\n', '        D_ = [o.data for o in k.objects if o.data]\n        bpy.data.batch_remove(list(k.objects))\n        bpy.data.batch_remove([d for d in D_ if d.users == 0])\n'),
])
ubah("kic_gbk.py", [
('''            i = len(m.materials)
            m.materials.append(atap)
            m.materials.append(plaza)
''', '''            for x in (atap, plaza):
                if x.name not in m.materials:
                    m.materials.append(x)
            ia, ip = m.materials.find(atap.name), m.materials.find(plaza.name)
'''),
("                        f.material_index = i\n", "                        f.material_index = ia\n"),
("                        f.material_index = i + 1\n", "                        f.material_index = ip\n"),
])
