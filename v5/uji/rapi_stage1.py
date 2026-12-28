D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
def ubah(nama, L):
    t = open(D + nama, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (nama, t.count(a), a[:80])
        t = t.replace(a, b)
    open(D + nama, "w", encoding="utf8").write(t)
ubah("kic_lookdev.py", [
('    e = n("CompositorNodeEllipseMask", width=1.12, height=1.02)\n    h = n("CompositorNodeBlur", filter_type="FAST_GAUSS", use_relative=True, factor_x=24, factor_y=24)\n',
'''    e = n("CompositorNodeEllipseMask")
    h = n("CompositorNodeBlur", filter_type="FAST_GAUSS")
    px = 250 * s.render.resolution_x * s.render.resolution_percentage / 192000
    if e.inputs.get("Size"):                              # 4.5 ke atas memakai soket
        e.inputs["Size"].default_value = (.92, .58)
    elif hasattr(e, "mask_width"):
        e.mask_width, e.mask_height = .92, .58
    else:
        e.width, e.height = .92, .58
    if h.inputs["Size"].type == "VECTOR":
        h.inputs["Size"].default_value = (px, px)
    else:
        h.size_x = h.size_y = round(px)
'''),
('    b = n("CompositorNodeBlur", filter_type="GAUSS", size_x=1, size_y=1)\n', '    b = n("CompositorNodeBlur", filter_type="GAUSS")\n    if b.inputs["Size"].type == "VECTOR":\n        b.inputs["Size"].default_value = (1, 1)\n    else:\n        b.size_x = b.size_y = 1\n'),
])
ubah("kic_stage.py", [
('from mathutils.geometry import interpolate_bezier\n', 'from mathutils.bvhtree import BVHTree\nfrom mathutils.geometry import interpolate_bezier\n'),
('ORBIT = (180.0, 7.0, .55, 1.25) ', 'ORBIT = (180.0, 6.3, .70, 1.25) '),
('GETAR = 1.0\n', 'GETAR = 1.0\nSELA = (.35, .70)                    # jarak aman ke benda lain: sayap, kamera (meter)\n'),
('def ukuran(s, burung, piala):', '''class Halangan:
    """Benda padat sebagai kotak; benda yang mengelilingi arena (cangkang gedung) sebagai permukaan mesh."""

    def __init__(self, dg, tengah):
        A, self.kulit = [], []
        for i in dg.object_instances:
            o = i.object
            if o.type not in ("MESH", "CURVE", "FONT"):
                continue
            W = np.array([tuple(i.matrix_world @ V(b)) for b in o.bound_box])
            lo, hi = W.min(0), W.max(0)
            if np.all(lo < tengah) and np.all(tengah < hi):
                if o.type == "MESH" and len(o.data.polygons) < 2000000:
                    M = i.matrix_world.copy()
                    self.kulit.append(BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]))
            elif (hi - lo).max() > .02 * METER:
                A.append((lo, hi))
        self.lo, self.hi = np.array([a[0] for a in A]), np.array([a[1] for a in A])

    def dorong(self, T, sela):
        """Geseran terkecil yang mengeluarkan titik T (n x 3) dari semua benda."""
        D = [np.zeros(3)]
        k = np.all(self.lo - sela < T.max(0), 1) & np.all(self.hi + sela > T.min(0), 1)
        for lo, hi in zip(self.lo[k] - sela, self.hi[k] + sela):
            q = T[np.all(T > lo, 1) & np.all(T < hi, 1)]
            if len(q):
                turun, naik = (q - lo).max(0), (hi - q).max(0)       # geser seluruh benda ke sisi terdekat
                g = np.minimum(turun, naik)
                j = int(g.argmin())
                d = np.zeros(3)
                d[j] = naik[j] if naik[j] < turun[j] else -turun[j]
                D.append(d)
        for b in self.kulit:
            for p in T[::3]:
                q, _, _, jauh = b.find_nearest(V(p), sela)
                if q and jauh > 1e-6:
                    D.append(np.array(V(p) - q) * (sela / jauh - 1))
        D = np.array(D)
        return D.max(0) + D.min(0)


def titik_burung(s, F, burung):
    """Contoh titik mesh burung tiap frame, relatif terhadap badan dan sudah berskala."""
    X = []
    for f in F:
        s.frame_set(int(f))
        dg = bpy.context.evaluated_depsgraph_get()
        M = burung.matrix_world
        balik, L = Matrix.LocRotScale(M.translation, M.to_quaternion(), None).inverted(), []
        for o in anak(burung):
            if o.type == "MESH":
                e = o.evaluated_get(dg)
                m = e.to_mesh()
                q = np.empty(len(m.vertices) * 3, "f4")
                m.vertices.foreach_get("co", q)
                e.to_mesh_clear()
                q = q.reshape(-1, 3)
                q = np.concatenate([q[::max(1, len(q) // 1200)], q[q.argmin(0)], q[q.argmax(0)]])
                N = np.array(balik @ e.matrix_world)
                L.append(q @ N[:3, :3].T + N[:3, 3])
        X.append(np.concatenate(L))
    return X


def ukuran(s, burung, piala):'''),
('def lintasan_kamera(R, F, P, D, K, pusat, lantai, puncak, tuju, bentang):', 'def lintasan_kamera(R, H, F, P, D, K, pusat, lantai, puncak, tuju, bentang):'),
('    # sasaran: burung, lalu titik tengah', '''    for _ in range(14):                                              # jauhkan dari meja, kursi, dan penonton
        g = np.array([H.dorong(c[None], SELA[1] * m) for c in C])
        if np.abs(g).max() < .02 * m:
            break
        C = C + lembut(g, 4 * K) * 1.35
        C[:, 2] = np.maximum(C[:, 2], lantai + .5 * m)
    C = lembut(C, 2.5 * K)
    # sasaran: burung, lalu titik tengah'''),
('    langkah = 6\n    n = np.unique(np.r_[np.arange(0, len(F), langkah), len(F) - 1])\n    V_ = np.gradient(C, axis=0)\n    jalan, Q, L = bezier("Cam_Path", C[n], V_[n] * langkah)\n    # frame -> parameter kurva -> panjang busur\n    u = np.interp(np.arange(len(F)), n, np.arange(len(n))) * RES\n    ikut(cam, jalan, F, np.interp(u, np.arange(len(Q)), L) / L[-1])\n',
 '    jalan, u, _ = lewat("Cam_Path", C)\n    ikut(cam, jalan, F, u)\n'),
('def ikut(o, jalan, F, u):', '''def lewat(nama, X, akhir=None):
    """Kurva Bezier melalui posisi per frame X. Mengembalikan objek kurva, posisi 0-1 tiap frame, dan panjangnya."""
    j, a = 6, (akhir or len(X) - 1)
    n = np.unique(np.r_[np.arange(0, a, j), a])
    G = np.gradient(X, axis=0)
    T = G[n] * np.gradient(n.astype("f8"))[:, None]
    if akhir:
        T[-1] = (X[n[-1]] - X[n[-2]]) * .5
    o, Q, L = bezier(nama, X[n], T)
    u = np.interp(np.arange(len(X)), n, np.arange(len(n))) * RES
    return o, np.interp(u, np.arange(len(Q)), L) / L[-1], L[-1]


def ikut(o, jalan, F, u):'''),
('''        jalan, Q, L = bezier("Stage_Flight_Path", X, T)
''', '''        jalan, Q, L = bezier("Stage_Flight_Path", X, T)
        H = Halangan(R.dg, np.array(tuju))
'''),
('''        C, Tj, lensa = lintasan_kamera(R, F, P, D, K, pusat, lantai, puncak, tuju, bentang)
''', '''        # geser jalur sampai sayap yang sedang mengepak dan miring tidak menyentuh apa pun
        n = np.arange(0, int(1 + (TIBA - 1) * K), 3)
        for _ in range(16):
            q, _m = arah_burung(F, P, D, K, P + [0, -8, 0])
            g = np.zeros((len(F), 3))
            for i, l in zip(n, Lb[::3]):
                g[i:i + 3] = H.dorong(l @ np.array(Quaternion(q[i]).to_matrix()).T + P[i], SELA[0] * METER)
            if np.abs(g).max() < .03 * METER:
                break
            P = P + lembut(g, 6 * K) * 1.3 * (1 - ss(F, 1 + 166 * K, 1 + (TIBA - 1) * K))[:, None]
            v = lembut(np.gradient(P, axis=0), 2 * K)
            laju = np.linalg.norm(v, axis=1)[:, None]
            D = np.where(laju > .02 * METER, v / np.maximum(laju, 1e-9), D)
        sisa = float(np.abs(g).max())
        P = lembut(P, 2 * K) * (F < 1 + (TIBA - 2) * K)[:, None] + np.array(tuju) * (F >= 1 + (TIBA - 2) * K)[:, None]
        jalan, u, panjang = lewat("Stage_Flight_Path", P, int(round((TIBA - 1) * K)))
        C, Tj, lensa = lintasan_kamera(R, H, F, P, D, K, pusat, lantai, puncak, tuju, bentang)
'''),
('    R = Ruang(s, burung, piala)\n    try:\n', '    Lb = titik_burung(s, F, burung)\n    R = Ruang(s, burung, piala)\n    try:\n'),
('jalur {L[-1] / METER:.0f} m,', 'jalur {panjang / MET
