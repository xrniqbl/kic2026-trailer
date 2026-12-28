F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/rakit.py"
t = open(F, encoding="utf8").read()
def g(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60])
    t = t.replace(a, b)
g("import kic_landmark as LM\n", "import kic_blok as BK\nimport kic_landmark as LM\n")
g("r.shuffle(menara)\ni = 0\n", '''r.shuffle(menara)
# 0. menara berdetail geometri penuh (empat siluet kic_blok) di baris terdekat; tiap model dipakai ulang sebagai instans koleksi
MODEL, rb = [], random.Random(41)
for k in range(16):
    kk = bpy.data.collections.new(f"Model menara {k + 1}")
    jenis = BK.JENIS[k % 4]
    _, jr, th = BK.gedung(jenis, rb, S_KOTA, round(18 + 32 * ((k * 7) % 16) / 15), None, kk)
    MODEL.append((kk, jenis, jr, th))
k, dipakai = 0, []
for jarak in (17, 24, 33, 47, 64):
    for u in np.arange(-88, 100, 11.0):
        for sg in (-1, 1):
            c = V((80, 60)) + kor * float(u + r.uniform(-2.5, 2.5)) + sisi * sg * (jarak + r.uniform(-1.5, 2.5))
            for coba in range(4):                                # bila satu model terlalu besar atau terlalu tinggi, coba siluet berikutnya
                kk, jenis, jr, th = MODEL[(k * 5 + coba) % 16]
                if tempat(c.x, c.y, jr / .82) and bebas(c.x, c.y, th, jr, 6.5):
                    o = bpy.data.objects.new(f"Menara {jenis} {k + 1}", None)
                    o.instance_type, o.instance_collection, o.location = "COLLECTION", kk, (c.x, c.y, 0)
                    o.rotation_euler.z = .715 + r.randrange(4) * math.pi / 2 + r.uniform(-.06, .06)
                    s.collection.objects.link(o)
                    BESAR.append((c.x, c.y, jr / .82))
                    dipakai.append(jenis)
                    k += 1
                    break
print("MENARA DETAIL", len(dipakai), {j: dipakai.count(j) for j in BK.JENIS}, flush=True)
i = 0
''')
g("dekat = len(BESAR)\n", "dekat = len(BESAR) - len(dipakai)\n")
g("len(BESAR) - dekat, \"latar\"", "len(BESAR) - dekat - len(dipakai), \"latar\"")
open(F, "w", encoding="utf8").write(t)
