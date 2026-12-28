"""Dinding kenangan: setelah hero tersedot ke dalam foto, foto-foto komunitas berpusar keluar lalu tersusun di pelataran reruntuhan malam.

Susunannya mengikuti dinding foto versi 2, latarnya dunia yang sama dengan intro. Di akhir, foto tengah melesat ke kamera dan membuka adegan arena.
Pakai: blender -b --python v5/scripts/dinding.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
"""
import glob
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
from mathutils import Matrix, Vector as V

import kenangan as KN
import kertas as K
import reruntuhan as RU
import tangkap as TK

F0, N = 10, 144
Y0, Y1 = 0., -44.
PUSAT = V((0, -10.5, 1.80))                # tengah dinding, di antara dua pasang tiang batu
BALIK, BUBAR = 58, 120                     # gelombang foto berbalik; foto menyebar dan foto tengah melesat ke kamera
BESAR = ("kctcam2_30", "kis31_25", "bkcall_03", "kis8_28")
LEWATI = {"bkcall_03", "bkcall_08", "bkc2_07", "bkc_45", "kis31_25", "kis8_28", "kctcam2_30", "kctcam2_31", "kctwin_02"}
rnd = random.Random(26)
ss, out = KN.ss, KN.out


def urutan(files):
    """Foto tengah dulu, lalu selang-seling BKC, KIS, KCT; hanya foto mendatar."""
    P = {k: [n for n in files if n.startswith(k)] for k in ("bkc", "kis", "kct")}
    L = list(BESAR)
    for i in range(max(map(len, P.values()))):
        for k in ("bkc", "kis", "kct"):
            for n in P[k][i:i + 1]:
                w, h = bpy.data.images.load(files[n], check_existing=True).size
                if n not in LEWATI and w > h:
                    L.append(n)
    return L


def kamera(q):
    u = q / (N - 1)
    e = .4 * u + .6 * ss(u)
    p = PUSAT + V((.16 * math.sin(u * 2.4 - .8), 4.25 - .55 * e, -.10 + .06 * math.sin(u * 2)))
    return p, PUSAT + V((0, 0, .10))


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step = a[0], a[1], *(int(x) for x in a[2:5])
    q0, q1 = (int(a[5]), int(a[6])) if len(a) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    s = K.setup(width, samples)
    s.eevee.volumetric_end = 80
    s.view_settings.exposure = .55
    RU.world(root, Y0, Y1)
    files = {os.path.basename(f)[:-4]: f for f in sorted(glob.glob(root + "/assets/photos/*.jpg"))}
    slot = [(0, 0), (-1, 0), (1, 0), (0, -1)] + [(c, r) for r in (-1, 0, 1) for c in (-3, -2, -1, 1, 2, 3) if (abs(c), r) != (1, 0)] + [(0, 1)]
    kartu = []
    for i, ((c, r), n) in enumerate(zip(slot, urutan(files))):
        tengah = i == 0
        o = KN.photo(files[n], 1.02 if tengah else .69, f"dinding{i}")
        w, h = bpy.data.images.load(files[n], check_existing=True).size
        lebar = (1.02 if tengah else .69) * w / h
        batas = 1.54 if tengah else 1.04
        skala = min(1., batas / lebar)             # foto lebar dikecilkan supaya tidak menyentuh tetangganya
        x = c * 1.10 + (.27 * (c > 0) - .27 * (c < 0))
        rumah = PUSAT + V((x, .055 * c * c + (.10 if tengah else 0), r * -.755 - (.145 * r if c == 0 else 0)))
        kartu.append((o, c, r, rumah, skala, rnd.uniform(-1, 1), rnd.uniform(0, 6)))

    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat
    s.camera, cam.rotation_mode, cam.data.lens, cam.data.dof.use_dof, cam.data.dof.aperture_fstop = cam, "QUATERNION", 27, True, 8
    for q in range(-1, N + 1):
        f = F0 + q
        p, t = kamera(q)
        TK.key(cam, f, p, (t - p).to_track_quat("-Z", "Y"))
        cam.data.dof.focus_distance = (PUSAT - p).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        for i, (o, c, r, rumah, skala, acak, ph) in enumerate(kartu):
            tengah = i == 0
            x = min(1., max(0., (q - (2 if tengah else 3 + 1.1 * (i % 9) + 1.4 * abs(c))) / 36))
            e = out(x * x * 1.18 / (x + .18))       # berangkat dari diam, bukan langsung melesat
            d = rumah - PUSAT
            an = (1 - e) * 3.4                      # keluar dari ujung jalan sambil berpusar, melanjutkan pusaran sedotan
            R = Matrix.Rotation(an, 3, "Y")
            pos = PUSAT + R @ V((d.x, 0, d.z)) * (.25 + .75 * e) + V((0, d.y - 17 * (1 - e), 0))
            pos += V((0, .012 * math.sin(q * .06 + ph), .010 * math.sin(q * .075 + ph * 2))) * e
            turn = math.pi - .13 * c * 1.15 + acak * 4 * (1 - e)
            turn += math.pi * ss(q, BALIK + 3 * (c + 3), BALIK + 3 * (c + 3) + 20) * (0 if tengah else 1)      # berbalik berurutan dari kiri ke kanan
            roll = acak * 1.8 * (1 - e)
            k = ss(q, BUBAR + (0 if tengah else 1.2 * (3 - abs(c))), N + 1)
            if tengah:                             # foto tengah melesat sampai memenuhi layar
                pos = pos.lerp(p + (PUSAT - p).normalized() * .62, k ** 1.6)
            else:
                pos += V((d.x * 1.5 * k ** 1.3 + (.9 * k if c == 0 else 0) * (1 if r > 0 else -1), 1.9 * k ** 1.5, d.z * 1.6 * k ** 1.3))
                turn += acak * 1.6 * k
            pos.z = .45 + .10 * math.log(1 + math.exp(min(60, (pos.z - .45) / .10)))      # menjauh dari lantai dengan halus, tidak membentur batas
            TK.key(o, f, pos, Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(roll, 3, "Y") @ Matrix.Rotation(.015 * math.sin(q * .05 + ph), 3, "X"))
            o.scale = (max(.001, skala * min(1, .15 + e * 1.4)),) * 3
            o.keyframe_insert("scale", frame=f)
    # isi hangat lembut dari depan dan tepi biru dari bulan, supaya foto menyatu dengan malam
    for loc, col, e, z in (((-1.8, 3.6, 1.9), (1, .84, .66), 46, 2.4), ((2.2, 3.2, 1.2), (.62, .76, 1), 34, 2.2), ((0, -3.0, 2.6), (.55, .72, 1), 90, 3.0)):
        RU.lamp("AREA", PUSAT + V(loc), PUSAT, col, e, z)
    KN.bersihkan(s, [o for o, *_ in kartu], [], F0, N)
    k = time.time()
    for q in K.urut(s, dst, q0, q1, step):
        K.ke(s, F0 + q)
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


if __name__ == "__main__":
    main()
