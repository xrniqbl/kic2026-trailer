"""Jakarta malam hari dari data peta asli (OpenStreetMap, ODbL): denah dan tinggi gedung, jalan, taman, air, Monas, dan stadion GBK.

Satuan: 1 = 10 meter. Titik nol = Tennis Indoor Senayan, X timur, Y utara.
Uji: blender -b --factory-startup --python v5/scripts/jakarta.py -- <folder_proyek> <folder_gambar> [nama,nama,...]
"""
import json
import math
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector as V

LA, LO, U = -6.21923, 106.80047, .1
KX, KY = 111320 * math.cos(math.radians(LA)) * U, 110574 * U
MONAS = ((106.82715 - LO) * KX, (-6.17539 - LA) * KY)
GBK = (24.0, 10.1)
LANTAI = 3.7 * U
UDARA = (.020, .027, .052)                # warna udara malam di kejauhan
LEWATI = ("Tennis Indoor Stadium", "Stadion Utama Gelora Bung Karno", "Monumen Nasional", "Lapangan Tenis Gelora Bung Karno (GBK)")


def titik(g):
    return np.array([((p["lon"] - LO) * KX, (p["lat"] - LA) * KY) for p in g if p], "f8").reshape(-1, 2)


def muat(root, n):
    return json.load(open(f"{root}/v5/dl/jakarta/{n}.json", encoding="utf8"))["elements"]


def tinggi(t):
    for k, f in (("height", 1.), ("building:levels", 3.7)):
        m = re.match(r"\s*([\d.]+)", t.get(k, ""))
        if m and 0 < float(m[1]) * f < 420:
            return float(m[1]) * f
    return 0.


def denah(root):
    """Semua denah bangunan (berlawanan arah jarum jam) dan tingginya dalam meter."""
    z = np.load(root + "/v5/dl/jakarta/denah.npz")
    P, awal, ident = z["p"], z["awal"], z["id"]
    XY = np.stack([(P[:, 1] - LO) * KX, (P[:, 0] - LA) * KY], 1)
    tahu, buang, tambah = {}, set(), []
    for n in ("senayan", "tinggi"):
        for e in muat(root, n):
            t = e["tags"]
            if t.get("name") in LEWATI:
                buang.add(e["id"])
            if e["type"] == "way":
                tahu[e["id"]] = max(tinggi(t), tahu.get(e["id"], 0))
            elif tinggi(t) > 25 and t.get("name") not in LEWATI:
                for m in e.get("members", []):
                    g = titik(m.get("geometry") or [])
                    if m.get("role") == "outer" and len(g) > 4 and np.allclose(g[0], g[-1]):
                        tambah.append((g[:-1], tinggi(t)))
    r = np.random.default_rng(8)
    S, H = [], []
    for k, n in enumerate(ident):
        if int(n) in buang or int(n) == 1159084257:  # tanah tugu sudah dimodelkan
            continue
        p = XY[awal[k]:awal[k + 1]]
        q = np.roll(p, -1, 0)
        a = float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()) / 2
        if abs(a) < .06:                                   # di bawah 6 meter persegi
            continue
        h = tahu.get(int(n), 0)
        if not h:                                          # tinggi tidak tercatat: ditaksir dari luas denahnya
            m2 = abs(a) / U ** 2
            h = 3.7 * (1 + r.integers(0, 2) if m2 < 160 else r.integers(1, 4) if m2 < 600 else r.integers(2, 6) if m2 < 2500 else r.integers(2, 5))
        S.append(p if a > 0 else p[::-1])
        H.append(h)
    for p, h in tambah:
        q = np.roll(p, -1, 0)
        S.append(p if (p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() > 0 else p[::-1])
        H.append(h)
    return S, np.array(H, "f8")


def jaring(nama, P, muka, uv, sifat, bahan, pilih):
    """Mesh besar tanpa putaran Python: P titik, muka = daftar (n x k) indeks, uv per sudut, sifat RGBA per titik."""
    me = bpy.data.meshes.new(nama)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, "f4").ravel())
    idx = np.concatenate([m.ravel() for m in muka])
    pj = np.concatenate([np.full(len(m), m.shape[1]) for m in muka])
    me.loops.add(len(idx))
    me.loops.foreach_set("vertex_index", idx.astype("i4"))
    me.polygons.add(len(pj))
    me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(pj)[:-1]].astype("i4"))
    me.polygons.foreach_set("material_index", np.asarray(pilih, "i4"))
    lay = me.uv_layers.new(name="uv")
    lay.data.foreach_set("uv", np.asarray(uv, "f4").ravel())
    if sifat is not None:
        me.attributes.new("sifat", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.asarray(sifat, "f4").ravel())
    for m in bahan:
        me.materials.append(m)
    me.update(calc_edges=True)
    o = bpy.data.objects.new(nama, me)
    bpy.context.collection.objects.link(o)
    return o


class Simpul:
    """Penulisan simpul bahan yang ringkas."""

    def __init__(self, nama):
        self.m = bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.n, self.l = self.m.node_tree.nodes, self.m.node_tree.links
        self.p = self.n["Principled BSDF"]

    def buat(self, jenis, *masuk, **kw):
        x = self.n.new("ShaderNode" + jenis)
        for k, v in kw.items():
            setattr(x, k, v)
        for i, v in enumerate(masuk):
            self.isi(x.inputs[i], v)
        return x

    def isi(self, s, v):
        if v is None:
            return
        if hasattr(v, "is_output"):
            self.l.new(v, s)
        else:
            s.default_value = v

    def h(self, op, *a, jepit=False):
        return self.buat("Math", *a, operation=op, use_clamp=jepit).outputs[0]

    def halus(self, x, a, b, c=0., d=1.):
        r = self.buat("MapRange", x, interpolation_type="SMOOTHSTEP")
        for k, v in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            r.inputs[k].default_value = v
        return r.outputs[0]

    def acak(self, *a):
        """Bilangan acak 0..1 dari sampai tiga angka."""
        c = self.buat("CombineXYZ", *a)
        w = self.buat("TexWhiteNoise", noise_dimensions="3D")
        self.l.new(c.outputs[0], w.inputs["Vector"])
        return w.outputs["Value"]

    def campur(self, f, a, b):
        x = self.buat("Mix", data_type="RGBA")
        for i, v in ((0, f), (6, a), (7, b)):
            self.isi(x.inputs[i], (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v)
        return x.outputs[2]

    def jarak(self):
        return self.buat("CameraData").outputs["View Distance"]

    def udara(self, tebal=1.):
        """Benda jauh melebur ke warna udara malam, lebih kuat di dekat tanah."""
        g = self.buat("SeparateXYZ", self.buat("NewGeometry").outputs["Position"]).outputs[2]
        d = self.h("MULTIPLY", self.jarak(), self.h("MULTIPLY_ADD", self.h("EXPONENT", self.h("MULTIPLY", g, -.045)), tebal * .0042, tebal * .0031))
        f = self.h("SUBTRACT", 1., self.h("EXPONENT", self.h("MULTIPLY", d, -1.)))
        e = self.buat("Emission", (*UDARA, 1), 1.)
        o = next(x for x in self.n if x.type == "OUTPUT_MATERIAL")
        asal = o.inputs[0].links[0].from_socket
        mx = self.buat("MixShader")
        self.l.new(self.h("MULTIPLY", f, self.buat("LightPath").outputs["Is Camera Ray"]), mx.inputs[0])
        self.l.new(asal, mx.inputs[1])
        self.l.new(e.outputs[0], mx.inputs[2])
        self.l.new(mx.outputs[0], o.inputs[0])
        return self.m


def bahan_gedung():
    """Muka gedung: petak jendela menurut lantai asli, sebagian menyala; dari jauh menjadi rata supaya tidak berkedip."""
    s = Simpul("gedung jakarta")
    uv = s.buat("SeparateXYZ", s.buat("UVMap", uv_map="uv").outputs[0])
    at = s.buat("Attribute", attribute_name="sifat")
    c = s.buat("SeparateColor", at.outputs["Color"])
    acak, tg, jenis, nyala = c.outputs[0], c.outputs[1], c.outputs[2], at.outputs["Alpha"]
    x, y = uv.outputs[0], uv.outputs[1]
    fx, fy = s.h("ABSOLUTE", s.h("SUBTRACT", s.h("FRACT", x), .5)), s.h("ABSOLUTE", s.h("SUBTRACT", s.h("FRACT", y), .52))
    lx = s.halus(jenis, .45, .55, .30, .455)                      # perkantoran berkaca lebar, hunian berjendela kecil
    kaca = s.h("MULTIPLY", s.h("LESS_THAN", fx, lx), s.h("LESS_THAN", fy, s.halus(jenis, .45, .55, .27, .36)))
    ix, iy, ac = s.h("FLOOR", x), s.h("FLOOR", y), s.h("MULTIPLY", acak, 91.7)
    a1, a2, lt = s.acak(ix, iy, ac), s.acak(iy, ix, s.h("ADD", ac, 7.3)), s.acak(iy, ac, 3.1)
    ruang = s.acak(s.h("FLOOR", s.h("DIVIDE", x, 5.)), iy, s.h("ADD", ac, 1.7))        # satu ruang besar menyala bersama
    hidup = s.h("MAXIMUM", s.h("LESS_THAN", a1, s.h("MULTIPLY", nyala, .55)), s.h("MULTIPLY", s.h("LESS_THAN", ruang, s.h("MULTIPLY", nyala, .75)), s.h("GREATER_THAN", jenis, .5)))
    hidup = s.h("MAXIMUM", hidup, s.h("MULTIPLY", s.h("LESS_THAN", lt, s.h("MULTIPLY", nyala, .10)), s.h("GREATER_THAN", jenis, .5)))
    terang = s.h("MULTIPLY", s.h("MULTIPLY", hidup, kaca), s.h("MULTIPLY_ADD", s.h("POWER", a2, 2.), 1.5, .35))
    jauh = s.halus(s.jarak(), 90., 520., 0., .80)
    rata = s.h("MULTIPLY", nyala, .30)
    isi = s.h("ADD", s.h("MULTIPLY", terang, s.h("SUBTRACT", 1., jauh)), s.h("MULTIPLY", rata, jauh))
    warna = s.campur(s.h("MULTIPLY_ADD", s.acak(iy, ix, ac), .35, s.h("MULTIPLY", s.halus(acak, .35, .75), .75)), (1., .52, .20), (.62, .80, 1.))
    # tepi puncak menara menyala, warnanya berbeda tiap gedung
    puncak = s.h("MULTIPLY", s.h("GREATER_THAN", tg, .45), s.halus(s.h("SUBTRACT", s.h("MULTIPLY", tg, 100. / 3.7 * 3), y), 0., 3.2, 1., 0.))
    led = s.campur(s.halus(s.acak(ac, 2., 5.), .3, .7), (.10, .45, 1.), (1., .42, .10))
    e = s.campur(s.h("MULTIPLY", puncak, .85), warna, led)
    s.isi(s.p.inputs["Emission Color"], e)
    s.isi(s.p.inputs["Emission Strength"], s.h("ADD", s.h("MULTIPLY", isi, 1.25), s.h("MULTIPLY", puncak, 1.1)))
    s.isi(s.p.inputs["Base Color"], s.campur(kaca, s.campur(acak, (.10, .10, .11), (.22, .20, .18)), (.012, .018, .028)))
    s.isi(s.p.inputs["Roughness"], s.h("SUBTRACT", .72, s.h("MULTIPLY", kaca, .60)))
    s.isi(s.p.inputs["Metallic"], s.h("MULTIPLY", kaca, .35))
    return s.udara()


def bahan_atap():
    s = Simpul("atap jakarta")
    at = s.buat("Attribute", attribute_name="sifat")
    c = s.buat("SeparateColor", at.outputs["Color"])
    n = s.buat("TexNoise")
    s.l.new(s.buat("TexCoord").outputs["Object"], n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 3.1, 4
    rendah = s.h("LESS_THAN", c.outputs[1], .05)
    s.isi(s.p.inputs["Base Color"], s.campur(rendah, (.055, .058, .066), s.campur(c.outputs[0], (.115, .040, .022), (.075, .062, .055))))
    s.isi(s.p.inputs["Emission Color"], (1., .46, .16, 1))         # pantulan lampu kampung di atap
    s.isi(s.p.inputs["Emission Strength"], s.h("MULTIPLY", rendah, s.h("MULTIPLY", s.h("POWER", n.outputs[0], 4.), .16)))
    s.p.inputs["Roughness"].default_value = .8
    return s.udara()


def gedung(root):
    S, H = denah(root)
    r = np.random.default_rng(3)
    n0 = len(S)
    dasar = np.zeros(n0)
    acak = r.random(n0)
    for k in np.flatnonzero(H > 90):                               # puncak menara menyempit, dengan ruang mesin di atasnya
        c = S[k].mean(0)
        for sk, a, b in ((.80, 1., 1.055), (.42, 1.055, 1.10)):
            S.append(c + (S[k] - c) * sk)
            dasar, H, acak = np.r_[dasar, H[k] * a], np.r_[H, H[k] * b], np.r_[acak, acak[k]]
    n = np.array([len(p) for p in S])
    P2 = np.concatenate(S)
    pem = np.repeat(np.arange(len(S)), n)
    awal = np.r_[0, np.cumsum(n)[:-1]]
    lanjut = np.arange(len(P2)) + 1
    lanjut[awal + n - 1] = awal
    zb, zt = dasar[pem] * U, H[pem] * U
    P = np.concatenate([np.c_[P2, zb], np.c_[P2, zt]])
    N = len(P2)
    i = np.arange(N)
    dinding = np.stack([i, lanjut, lanjut + N, i + N], 1)
    pj = np.linalg.norm(P2[lanjut] - P2, axis=1)
    sel = np.maximum(1, np.round(pj / (3.2 * U)))
    kum = np.cumsum(sel) - sel
    kum = kum - kum[awal][pem]
    lt = (np.round(H / 3.7))[pem]
    lb = (np.round(dasar / 3.7))[pem]
    uv = np.stack([kum, lb, kum + sel, lb, kum + sel, lt, kum, lt], 1).reshape(-1, 2)
    jenis = (r.random(len(S)) < np.where(H > 45, .62, .15)).astype("f4")
    nyala = np.clip(r.normal(.34, .16, len(S)), .06, .8) * np.where(H < 12, .55, 1.)
    sf = np.stack([acak, H / 300., jenis, nyala], 1)[pem]
    atap = [np.arange(a, a + k)[None] + N for a, k in zip(awal, n)]
    # atap dikelompokkan menurut jumlah sudut supaya bisa disusun sekaligus
    kel = {}
    for a, k in zip(awal, n):
        kel.setdefault(int(k), []).append(a)
    atap = [np.array(v)[:, None] + np.arange(k)[None] + N for k, v in kel.items()]
    nu = sum(m.size for m in atap)
    o = jaring("gedung jakarta", P, [dinding] + atap, np.concatenate([uv, np.zeros((nu, 2))]), np.concatenate([sf, sf]), [bahan_gedung(), bahan_atap()],
               np.r_[np.zeros(N), np.ones(sum(len(m) for m in atap))])
    print("GEDUNG", n0, "bangunan |", N * 2, "titik | tertinggi", round(float(H.max())), "m", flush=True)
    # lampu merah peringatan pesawat di puncak menara
    m = Simpul("lampu menara")
    m.isi(m.p.inputs["Emission Color"], (1, .03, .015, 1))
    m.p.inputs["Emission Strength"].default_value = 22
    k = np.flatnonzero((H > 120) & (dasar > 0))
    c = np.array([[*S[q].mean(0), H[q] * U + .12] for q in k])
    b = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]) * .16
    f = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    jaring("lampu menara", (c[:, None] + b).reshape(-1, 3), [(f[None] + 6 * np.arange(len(c))[:, None, None]).reshape(-1, 3)], np.zeros((len(c) * 24, 2)), None, [m.m], np.zeros(len(c) * 8))
    return o


LEBAR = dict(motorway=26, trunk=26, primary=20, secondary=13, tertiary=8)


def bahan_jalan():
    """Aspal basah bercahaya lampu jalan, dengan arus lampu depan putih dan lampu belakang merah yang berjalan."""
    s = Simpul("jalan jakarta")
    uv = s.buat("SeparateXYZ", s.buat("UVMap", uv_map="uv").outputs[0])
    at = s.buat("Attribute", attribute_name="sifat")
    c = s.buat("SeparateColor", at.outputs["Color"])
    acak, besar, ramai = c.outputs[0], c.outputs[1], c.outputs[2]
    x, y = uv.outputs[0], uv.outputs[1]                            # meter sepanjang jalan; 0..1 melintang
    w = s.buat("Value")
    w.name = "waktu"
    arah = s.h("MULTIPLY_ADD", s.h("GREATER_THAN", y, .5), 2., -1.)
    lajur = s.h("MULTIPLY", y, s.h("MULTIPLY", besar, 8.))
    il = s.h("FLOOR", lajur)
    fl = s.h("SUBTRACT", s.h("FRACT", lajur), .5)
    laju = s.h("MULTIPLY_ADD", s.acak(il, acak, 4.), 6., 9.)
    px = s.h("DIVIDE", s.h("ADD", x, s.h("MULTIPLY", s.h("MULTIPLY", arah, laju), w.outputs[0])), 17.)
    ada = s.h("LESS_THAN", s.acak(s.h("FLOOR", px), il, s.h("MULTIPLY", acak, 50.)), ramai)
    fx = s.h("SUBTRACT", s.h("FRACT", px), .5)
    mobil = s.h("EXPONENT", s.h("MULTIPLY", s.h("ADD", s.h("MULTIPLY", s.h("MULTIPLY", fx, fx), 90.), s.h("MULTIPLY", s.h("MULTIPLY", fl, fl), 22.)), -1.))
    mobil = s.h("MULTIPLY", s.h("MULTIPLY", mobil, ada), s.h("LESS_THAN", s.h("ABSOLUTE", s.h("SUBTRACT", y, .5)), .44))
    jauh = s.halus(s.jarak(), 120., 600., 0., .75)
    mobil = s.h("ADD", s.h("MULTIPLY", mobil, s.h("SUBTRACT", 1., jauh)), s.h("MULTIPLY", s.h("MULTIPLY", ramai, .16), jauh))
    lampu = s.h("POWER", s.h("MULTIPLY_ADD", s.h("COSINE", s.h("MULTIPLY", x, 2 * math.pi / 32.)), .5, .5), 2.5)
    lampu = s.h("MULTIPLY", s.h("ADD", s.h("MULTIPLY", lampu, .30), .12), s.halus(besar, .2, .8, .55, 1.))
    warna = s.campur(s.h("GREATER_THAN", y, .5), (1., .045, .02), (1., .86, .64))
    tot = s.h("ADD", s.h("MULTIPLY", mobil, 7.), lampu)
    s.isi(s.p.inputs["Emission Color"], s.campur(s.h("DIVIDE", s.h("MULTIPLY", mobil, 7.), s.h("MAXIMUM", tot, .001)), (1., .42, .11), warna))
    s.isi(s.p.inputs["Emission Strength"], tot)
    s.p.inputs["Base Color"].default_value, s.p.inputs["Roughness"].default_value = (.018, .018, .021, 1), .32
    return s.udara(), w


def pita(L, z0):
    """Susun garis-garis menjadi pita. L = [(titik Nx2, lebar m, sifat, naik m)]."""
    P, F, UVX, SF, k = [], [], [], [], 0
    for q, lebar, sf, naik in L:
        d = np.gradient(q, axis=0) if len(q) > 2 else np.repeat(q[1:] - q[:1], 2, 0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        nr = np.c_[-d[:, 1], d[:, 0]] * lebar * U / 2
        z = np.full((len(q), 1), z0 + naik * U)
        n = len(q)
        P += [np.c_[q - nr, z], np.c_[q + nr, z]]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] / U
        i = np.arange(n - 1)
        F.append(np.stack([i, i + 1, i + 1 + n, i + n], 1) + k)
        UVX.append(np.stack([s[:-1], 0 * i, s[1:], 0 * i, s[1:], 0 * i + 1, s[:-1], 0 * i + 1], 1).reshape(-1, 2))
        SF.append(np.tile(sf, (2 * n, 1)))
        k += 2 * n
    return np.concatenate(P), np.concatenate(F), np.concatenate(UVX), np.concatenate(SF)


def jalan(root):
    r, L = random.Random(4), []
    for e in muat(root, "jalan"):
        t = e["tags"]
        k = t["highway"].replace("_link", "")
        q = titik(e["geometry"])
        if len(q) < 2:
            continue
        lb = 7.5 if t["highway"].endswith("_link") else LEBAR[k]
        naik = {"motorway": 9.}.get(k, 0) if t.get("bridge") or k == "motorway" else 0
        L.append((q, lb, (r.random(), min(1., lb / 26), dict(motorway=.42, trunk=.46, primary=.40, secondary=.34, tertiary=.22)[k], 1.), naik + .15 + .02 * lb))
    m, w = bahan_jalan()
    P, F, uv, sf = pita(L, 0.)
    jaring("jalan jakarta", P, [F], uv, sf, [m], np.zeros(len(F)))
    print("JALAN", len(L), "ruas", flush=True)
    return w


def alam(root):
    """Taman, air, dan pepohonan."""
    hijau, air = Simpul("taman"), Simpul("air")
    hijau.p.inputs["Base Color"].default_value, hijau.p.inputs["Roughness"].default_value = (.020, .040, .016, 1), .9
    air.p.inputs["Base Color"].default_value, air.p.inputs["Roughness"].default_value = (.004, .008, .014, 1), .06
    hijau.udara(), air.udara()
    r = np.random.default_rng(6)
    pohon, sungai = [], []
    for e in muat(root, "alam"):
        t = e["tags"]
        q = titik(e["geometry"])
        if t.get("waterway"):
            sungai.append((q, 14., (0, 0, 0, 1), .05))
            continue
        if len(q) < 4:
            continue
        q = q[:-1]
        a = t.get("natural") == "water"
        jaring("air" if a else "taman", np.c_[q, np.full(len(q), .012 if a else .008)], [np.arange(len(q))[None]], np.zeros((len(q), 2)), None, [air.m if a else hijau.m], [0])
        if not a:                                             # pohon di dalam batas taman
            lo, hi = q.min(0), q.max(0)
            n = int(min(2600, np.prod(hi - lo) / U ** 2 / 190))
            c = r.uniform(lo, hi, (n, 2))
            p2 = np.roll(q, -1, 0)
            silang = ((q[None, :, 1] > c[:, None, 1]) != (p2[None, :, 1] > c[:, None, 1])) & (c[:, None, 0] < (p2 - q)[None, :, 0] * (c[:, None, 1] - q[None, :, 1]) / ((p2 - q)[None, :, 1] + 1e-12) + q[None, :, 0])
            pohon.append(c[silang.sum(1) % 2 == 1])
    P, F, uv, sf = pita(sungai, 0.)
    jaring("sungai", P, [F], uv, sf, [air.m], np.zeros(len(F)))
    rr = random.Random(2)                                     # pohon rindang di kompleks GBK dan sepanjang Sudirman
    pohon.append(np.array([(rr.gauss(8, 30), rr.gauss(4, 34)) for _ in range(5200)]))
    c = np.concatenate(pohon)
    d = np.hypot((c[:, 0] - GBK[0]) / 17., (c[:, 1] - GBK[1]) / 19.5)
    c = c[(d > 1) & ((np.abs(c[:, 0]) > 5.2) | (np.abs(c[:, 1] + .7) > 5.8))]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    b = bpy.context.object
    v = np.array([x.co[:] for x in b.data.vertices])
    f = np.array([x.vertices[:] for x in b.data.polygons])
    bpy.data.objects.remove(b)
    m = Simpul("pohon jakarta")
    n = m.buat("TexNoise")
    m.l.new(m.buat("TexCoord").outputs["Object"], n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 7, 5
    m.isi(m.p.inputs["Base Color"], m.campur(n.outputs[0], (.006, .013, .005), (.050, .085, .026)))
    m.p.inputs["Roughness"].default_value = .9
    m.udara()
    besar = r.uniform(.42, .85, len(c))
    kerut = 1 + .28 * r.random((len(c), len(v)))
    P = v[None] * (besar[:, None] * kerut)[..., None] * np.array([1, 1, .82])
    P += np.c_[c, besar * .95][:, None]
    jaring("pohon jakarta", P.reshape(-1, 3), [(f[None] + len(v) * np.arange(len(c))[:, None, None]).reshape(-1, 3)], np.zeros((len(c) * f.size, 2)), None, [m.m], np.zeros(len(c) * len(f)))
    print("POHON", len(c), flush=True)


def tanah():
    s = Simpul("tanah jakarta")
    n, v = s.buat("TexNoise"), s.buat("TexVoronoi")
    c = s.buat("TexCoord").outputs["Object"]
    for x, k in ((n, .55), (v, .42)):
        s.l.new(c, x.inputs["Vector"])
        x.inputs["Scale"].default_value = k
    n.inputs["Detail"].default_value = 6
    s.p.inputs["Base Color"].default_value, s.p.inputs["Roughness"].default_value = (.022, .021, .021, 1), .75
    s.isi(s.p.inputs["Emission Color"], (1., .44, .14, 1))
    s.isi(s.p.inputs["Emission Strength"], s.h("MULTIPLY", s.h("EXPONENT", s.h("MULTIPLY", v.outputs["Distance"], -5.)), s.h("MULTIPLY", s.h("POWER", n.outputs[0], 3.), .55)))
    s.udara()
    me = bpy.data.meshes.new("tanah")
    q = 4000
    me.from_pydata([(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(s.m)
    bpy.context.collection.objects.link(bpy.data.objects.new("tanah jakarta", me))
    # kota tidak berakhir di tepi data: bidang lampu jauh sampai cakrawala
    r = np.random.default_rng(12)
    sd = r.uniform(0, 2 * math.pi, 52000)
    jr = 300 + 1500 * r.random(52000) ** 1.4
    c = np.stack([jr * np.cos(sd) + 100, jr * np.sin(sd) + 180], 1)
    dalam = (c[:, 0] > -205) & (c[:, 0] < 460) & (c[:, 1] > -208) & (c[:, 1] < 590)
    c = c[~dalam]
    h = np.where(r.random(len(c)) < .05, r.uniform(6, 17, len(c)), r.uniform(.5, 2.2, len(c)))
    w = np.where(h > 5, r.uniform(1.5, 2.6, len(c)), r.uniform(1., 3.4, len(c)))
    k = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    P2 = (c[:, None] + k * w[:, None, None]).reshape(-1, 2)
    P = np.concatenate([np.c_[P2, np.zeros(len(P2))], np.c_[P2, np.repeat(h, 4)]])
    N = len(P2)
    i = np.arange(N)
    j = np.where(i % 4 == 3, i - 3, i + 1)
    sel, lt = np.repeat(np.round(2 * w / .32), 4), np.repeat(np.round(h / LANTAI), 4)
    uv = np.stack([0 * sel, 0 * lt, sel, 0 * lt, sel, lt, 0 * sel, lt], 1).reshape(-1, 2)
    sf = np.repeat(np.stack([r.random(len(c)), h / 30, (h > 5) * 1., np.clip(r.normal(.4, .15, len(c)), .1, .8)], 1), 4, 0)
    jaring("kota jauh", P, [np.stack([i, j, j + N, i + N], 1), np.arange(N).reshape(-1, 4) + N], np.concatenate([uv, np.zeros((N, 2))]), np.concatenate([sf, sf]),
           [bpy.data.materials["gedung jakarta"], bpy.data.materials["atap jakarta"]], np.r_[np.zeros(N), np.ones(len(c))])


def putar(nama, profil, pusat, bahan, seg=64, lonjong=(1, 1), tutup=False):
    """Benda putar: profil = [(jari, tinggi)] dalam meter."""
    v = [(pusat[0] + a * U * lonjong[0] * math.cos(2 * math.pi * i / seg), pusat[1] + a * U * lonjong[1] * math.sin(2 * math.pi * i / seg), b * U) for a, b in profil for i in range(seg)]
    f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(len(profil) - 1) for i in range(seg)]
    if tutup:
        f.append(tuple(range((len(profil) - 1) * seg, len(profil) * seg)))
    me = bpy.data.meshes.new(nama)
    me.from_pydata(v, [], f)
    me.materials.append(bahan)
    o = bpy.data.objects.new(nama, me)
    bpy.context.collection.objects.link(o)
    return o


def polos(nama, warna, kasar=.6, logam=0., nyala=None, kuat=0.):
    s = Simpul(nama)
    s.p.inputs["Base Color"].default_value, s.p.inputs["Roughness"].default_value, s.p.inputs["Metallic"].default_value = (*warna, 1), kasar, logam
    if nyala:
        s.p.inputs["Emission Color"].default_value, s.p.inputs["Emission Strength"].default_value = (*nyala, 1), kuat
    return s.udara()


def lampu(jenis, loc, ke, warna, daya, ukuran=1., sudut=40):
    d = bpy.data.lights.new("lampu kota", jenis)
    d.energy, d.color, d.use_shadow, d.volume_factor = daya, warna, False, 0
    if jenis == "SPOT":
        d.spot_size, d.spot_blend, d.shadow_soft_size = math.radians(sudut), .7, ukuran
    elif jenis == "AREA":
        d.size = ukuran
    o = bpy.data.objects.new("lampu kota", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (V(ke) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def monas():
    """Monumen Nasional: cawan persegi, tugu marmer yang mengecil ke atas, dan lidah api emas. Tinggi 132 meter."""
    mar = polos("marmer monas", (.62, .60, .56), .45, 0, (.76, .82, 1.), .62)
    emas = polos("api monas", (.85, .52, .12), .25, 1., (1, .42, .025), 5.0)
    x, y = MONAS
    akar2 = math.sqrt(2)
    o = [putar("monas", [(p * akar2, q) for p, q in ((40, 0), (40, 3), (12, 4.5), (9, 6), (10, 9), (15, 13), (22.5, 17), (22.5, 19), (8, 19.3), (6.5, 24), (4.6, 45), (3.5, 80), (2.7, 113), (5.4, 115), (5.5, 117.5), (3, 118))], (0, 0), mar, 4, tutup=True)]
    o.append(putar("monas", [(2.0, 117.8), (3.4, 119.5), (4.1, 122), (3.7, 125), (2.6, 128), (1.2, 131), (.05, 133)], (0, 0), emas, 24))
    # Lidah api meruncing dengan rusuk berpilin di puncak tugu
    for vert in o[-1].data.vertices:
        p = vert.co
        z = max(0., (p.z-11.78)/1.52)
        a = math.atan2(p.y,p.x)
        r = 1 + .26*math.sin(7*a - z*6) + .12*math.sin(11*a-5*z)
        p.x,p.y = p.x*r+.16*z*z, p.y*r+.065*math.sin(z*5)
    for q in o:
        q.location, q.rotation_euler.z = (x, y, 0), math.pi / 4
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        lampu("SPOT", (x + 6 * math.cos(a), y + 6 * math.sin(a), .4), (x, y, 8), (.80, .86, 1) if i % 2 else (1, .80, .60), 2600, .3, 38)


def gbk():
    """Stadion Utama GBK: tribun lonjong, atap temu gelang yang menyala, dan lapangan hijau terang."""
    x, y = GBK
    beton, atap = polos("beton gbk", (.30, .30, .31), .7, 0, (1, .62, .30), .10), polos("atap gbk", (.42, .44, .48), .4, .2, (.55, .70, 1), .13)
    L = (1., 1.19)
    putar("gbk muka", [(127, 0), (129, 9), (131, 20), (134, 30)], (x, y), beton, 96, L)
    putar("gbk atap", [(138, 31), (136, 33.5), (110, 37), (84, 37.5), (63, 35.5), (62, 34.5)], (x, y), atap, 96, L)
    putar("gbk tribun", [(126, 28), (100, 18), (78, 9), (56, 2.5)], (x, y), polos("tribun gbk", (.35, .06, .05), .8, 0, (1, .30, .18), .28), 96, L)
    putar("gbk cincin", [(62.4, 34.2), (62.4, 35.4)], (x, y), polos("lampu gbk", (0, 0, 0), .5, 0, (.86, .93, 1), 14), 96, L)
    putar("gbk cincin", [(135, 29.4), (135, 30.6)], (x, y), polos("led gbk", (0, 0, 0), .5, 0, (1, .10, .06), 5), 96, L)
    me = bpy.data.meshes.new("lapangan")
    a, b = 3.4, 5.25
    me.from_pydata([(x - a, y - b, .20), (x + a, y - b, .20), (x + a, y + b, .20), (x - a, y + b, .20)], [], [(0, 1, 2, 3)])
    s = Simpul("rumput gbk")
    g = s.buat("SeparateXYZ", s.buat("TexCoord").outputs["Object"]).outputs[1]
    s.isi(s.p.inputs["Emission Color"], s.campur(s.h("GREATER_THAN", s.h("FRACT", s.h("DIVIDE", g, 1.1)), .5), (.045, .30, .045), (.075, .42, .065)))
    s.p.inputs["Emission Strength"].default_value = 1.1
    me.materials.append(s.udara())
    bpy.context.collection.objects.link(bpy.data.objects.new("lapangan", me))
    putar("lintasan", [(0.01, 1.2), (58, 1.2)], (x, y), polos("lintasan gbk", (.20, .05, .03), .9, 0, (1, .30, .15), .22), 64, L)


def bangun(root):
    """Seluruh kota. Mengembalikan simpul waktu arus kendaraan (detik)."""
    t = time.time()
    gedung(root)
    w = jalan(root)
    alam(root)
    tanah()
    monas()
    gbk()
    print("KOTA siap", round(time.time() - t), "dtk", flush=True)
    return w


def malam(root, arah=(-.55, .75, .42)):
    """Langit malam berawan dengan cahaya bulan."""
    import nyata
    nyata.langit(root, V(arah), .20, .10, (.44, .56, 1))
    d = bpy.data.lights.new("bulan", "SUN")
    d.energy, d.color, d.angle, d.use_shadow = .75, (.56, .70, 1), .02, True
    o = bpy.data.objects.new("bulan", d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (-V(arah)).to_track_quat("-Z", "Y").to_euler()


PANDANG = {"sudirman": ((60, 60, 62), (205, 215, 8), 30), "monas": ((330, 395, 26), (296, 485, 7), 34), "senayan": ((-34, -62, 34), (12, 8, 0), 28), "gbk": ((70, -52, 40), (10, 6, 0), 30), "tinggi": ((-60, -180, 210), (170, 240, 0), 26)}

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    import kertas as K
    for x in list(bpy.data.objects):
        bpy.data.objects.remove(x)
    s = K.setup(1280, 16)
    s.world = s.world or bpy.data.worlds.new("w")
    s.view_settings.exposure = .6
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 1, 4
    malam(a[0])
    bangun(a[0]).outputs[0].default_value = 12.
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    s.camera, cam.data.clip_start, cam.data.clip_end = cam, .5, 9000
    os.makedirs(a[1], exist_ok=True)
    for n in a[2].split(",") if len(a) > 2 else PANDANG:
        p, t, f = PANDANG[n]
        cam.location, cam.data.lens = p, f
        cam.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{a[1]}/{n}.jpg"
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print("GAMBAR", n, round(time.time() - t0, 1), "dtk", flush=True)
