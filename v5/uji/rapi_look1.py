R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/"
U = {
"v5l/kic_look_garuda.py": [
('            me.materials.append(bpy.data.materials.new("Garuda bulu"))\n', '            me.materials.append(bpy.data.materials.new("Look " + o.name))      # namanya mengikuti objek, jadi "Mata_kiri" tetap dikenali sebagai mata\n'),
('''        W = np.array([tuple(o.matrix_world @ V(b)) for o in keluarga(stadion) if any(k in o.name.lower() for k in ("atap", "roof")) or len(keluarga(stadion)) == 1 for b in o.bound_box])
        S = float(np.ptp(W[:, :2], axis=0).min()) / 66 if len(W) else 1.0
''', '''        A = keluarga(stadion)
        A = [o for o in A if any(k in o.name.lower() for k in ("membran", "roof"))] or [o for o in A if "atap" in o.name.lower()] or A
        o = max(A, key=lambda x: x.dimensions.x * x.dimensions.y)       # diukur di sumbu atapnya sendiri, jadi tetap benar bila stadion diputar
        S = min(o.dimensions.x, o.dimensions.y) / 66
'''),
('SUDUT_KAMERA = 9.0           # kamera digeser dari lurus depan wajah, derajat\n', '''SUDUT_KAMERA = None          # kamera digeser dari lurus depan wajah, derajat; None = dicari supaya LANDMARK terlihat di samping burung
LANDMARK = ("LOC_Monas", "Monas")
'''),
('    putar = Matrix.Rotation(math.radians(SUDUT_KAMERA), 3, "Z") @ V(depan)\n', '''    sudut = SUDUT_KAMERA if SUDUT_KAMERA is not None else cari_sudut(X, V(depan), s)
    putar = Matrix.Rotation(math.radians(sudut), 3, "Z") @ V(depan)
'''),
('def kamera(s, X, kepala, mata, depan, S):', '''def cari_sudut(X, depan, s):
    """Sudut terkecil dari depan wajah yang menaruh landmark di celah antara burung dan tepi gambar."""
    m = cari(LANDMARK, False)
    if not m or isinstance(m, bpy.types.Collection):
        return 9.0
    c, a = X.mean(0), np.array(m.matrix_world.translation) - X.mean(0)
    a = math.degrees(math.atan2(a[1], a[0]))
    fov, hasil = math.degrees(math.atan(18 / LENSA)), []
    for q in np.arange(-34, 34.1, 1.0):
        d = Matrix.Rotation(math.radians(q), 3, "Z") @ depan
        k = np.array([-d.y, d.x, 0])
        lebar = np.percentile(np.abs((X - c) @ k), 99)
        jauh = max(2 * lebar * LENSA / 36, np.ptp(X[:, 2]) * LENSA / 20.25) / ISI
        ke = math.degrees(math.atan2(-d.y, -d.x))
        beda = (a - ke + 180) % 360 - 180                            # posisi landmark di layar, derajat dari tengah
        burung = math.degrees(math.atan(lebar / jauh))
        if burung + 2.5 < abs(beda) < fov - 3:
            hasil.append((abs(q), q))
    return min(hasil)[1] if hasil else 9.0


def kamera(s, X, kepala, mata, depan, S):'''),
('    print(f"KAMERA {LENSA:.0f} mm, jarak', '    print(f"KAMERA {LENSA:.0f} mm, {sudut:.0f} derajat dari depan wajah, jarak'),
],
"penonton.py": [
('''                            awal, akhir = ([fc.evaluate(x) for fc in F] for x in (1, LONG))
''', '''                            haluskan(F, path)
                            awal, akhir = ([fc.evaluate(x) for fc in F] for x in (1, LONG))
'''),
('def sambung(cols, ulang=False):', '''def haluskan(F, path, lebar=7, sigma=2.2):
    """Ratakan sentakan kecil di sekitar sambungan putaran; gerak di luar beberapa frame itu tidak berubah."""
    import numpy as np
    x = np.arange(1, LONG + 1)
    A = np.array([[fc.evaluate(f) for f in x] for fc in F])
    tanda = -1 if path.endswith("rotation_quaternion") and A[:, 0] @ A[:, -1] < 0 else 1
    r = int(3 * sigma)
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    B = np.concatenate([tanda * A[:, -r:], A, tanda * A[:, :r]], 1)
    B = np.stack([np.convolve(b, w / w.sum(), "valid") for b in B])
    k = np.clip(1 - np.minimum(x - 1, LONG + 1 - x) / lebar, 0, 1)
    k = k * k * (3 - 2 * k)
    A = A * (1 - k) + B * k
    if path.endswith("rotation_quaternion"):
        A /= np.maximum(1e-9, np.linalg.norm(A, axis=0))
    for fc, a in zip(F, A):
        for f in np.flatnonzero(k > 0):
            fc.keyframe_points.insert(int(x[f]), float(a[f]), options={"REPLACE", "FAST"})
        fc.update()


def sambung(cols, ulang=False):'''),
],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", list(T))
