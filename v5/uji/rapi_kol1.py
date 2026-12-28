F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_kolosal.py"
t = open(F, encoding="utf8").read()
def g(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:70])
    t = t.replace(a, b)
# stadion boleh berupa koleksi
g('''        o = bpy.data.objects.get(n)
        if o:''', '''        o = bpy.data.objects.get(n) or bpy.data.collections.get(n)
        if o:''')
g("    return [x for x in (o, *o.children_recursive) if x.type == \"MESH\"]", "    return [x for x in (o.all_objects if isinstance(o, bpy.types.Collection) else (o, *o.children_recursive)) if x.type == \"MESH\"]")
# offset asli disimpan; rem selalu dihitung dari yang asli
g('''def perlambat(s, burung):''', '''def lepas(burung, jalur):
    """Hapus kunci sebuah properti."""
    a = burung.animation_data and burung.animation_data.action
    for c in [c for c in semua_kurva(a) if c.data_path == jalur] if a else []:
        if hasattr(a, "fcurves"):
            a.fcurves.remove(c)
        else:
            for b in (b for l in a.layers for q in l.strips for b in q.channelbags):
                if c in list(b.fcurves):
                    b.fcurves.remove(c)
                    break


def simpan_asli(s, burung):
    """Catat posisi Follow Path yang asli sekali saja, supaya perhitungan ulang tidak menumpuk."""
    c = next((c for c in burung.constraints if c.type == "FOLLOW_PATH"), None)
    if not c or "kic_offset" in burung:
        return
    j = f'constraints["{c.name}"].offset_factor'
    F = np.arange(s.frame_start, s.frame_end + 1)
    if burung.animation_data and burung.animation_data.action and any(x.data_path == j for x in semua_kurva(burung.animation_data.action)):
        f = kurva(burung, j)
        o = [f.evaluate(x) for x in F]
    else:                                                            # Follow Path tanpa kunci: laju tetap sampai 85% durasi
        o = np.clip((F - F[0]) / (.85 * (F[-1] - F[0])), 0, 1).tolist()
    burung["kic_offset"], burung["kic_awal"] = [float(x) for x in o], int(F[0])


def perlambat(s, burung):''')
a, b = t.index("    if burung.animation_data and burung.animation_data.action and any(x.data_path == j for x in semua_kurva(burung.animation_data.action)):\n        f = kurva(burung, j)\n        o = np.array("), t.index("    akhir = o[-1]\n")
t = t[:a] + '''    asli = np.array(burung["kic_offset"])
    o = np.interp((F - 1) / LAMBAT + 1, burung["kic_awal"] + np.arange(len(asli)), asli)
''' + t[b:]
g("o >= akhir - 2e-4 * abs(akhir)", "o >= akhir - 1e-5 * abs(akhir)")
g("    perlambat(s, burung)\n", "    simpan_asli(s, burung)\n    perlambat(s, burung)\n")
# rekam: buang kunci lokasi lama, dan ikuti cakar, bukan titik terendah mana pun
g("    burung.location = (burung.location.x, burung.location.y, 0)\n", '''    lepas(burung, "location")
    burung.location = (burung.location.x, burung.location.y, 0)
    s.frame_set(int(F[-1]))
    q = ukur(burung)
    dekat = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < .22 * jari
    cakar = np.flatnonzero(dekat & (q[:, 2] < q[dekat, 2].min() + .012 * jari))
''')
g("    B, U, R, rendah = [], [], [], []\n", "    B, U, R, rendah, tapak = [], [], [], [], []\n")
g("        d = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < jari * 1.35\n", "        tapak.append(q[cakar, 2].min())\n        d = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < jari * 1.35\n")
g("    B, U, R, rendah = np.array(B), np.array(U), np.array(R), np.array(rendah)\n", "    B, U, R, rendah, tapak = np.array(B), np.array(U), np.array(R), np.array(rendah), np.array(tapak)\n")
g("    kontak = zp - .012 * jari / 2 - rendah[i]                       # cakar menancap tipis di punggung atap\n", "    kontak = zp - .004 * jari - tapak[i]                             # cakar menancap tipis di punggung atap\n")
g("    burung.rotation_mode = burung.rotation_mode\n", "    z[i:] = zp - .004 * jari - tapak[i:]                             # cakar tetap di atap selagi kaki menekuk menahan beban\n")
open(F, "w", encoding="utf8").write(t)
