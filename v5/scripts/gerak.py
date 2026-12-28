"""Isi gerak Musashi untuk satu adegan, lalu simpan sebagai berkas hero siap pakai.

Pakai: blender -b --disable-autoexec v5/model/musashi_isi/Musashi.blend --python v5/scripts/gerak.py -- <folder_proyek> kotak
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts"), os.path.join(HERE, "..", "..", "blender")]
import bpy
from mathutils import Vector as V

import hands as HANDS
import hero_base as HB
import kain
import motion as MO
import musashi as M
import pisah
import tangan

TUNDUK = 19                    # derajat wajah menunduk pada pose asli model, diukur dari profilnya
PANDANG = MO.gaze
SOLE = M.J["Lball"].z          # tinggi bola kaki saat sol menapak


def adapt(total):
    """Rekaman disesuaikan dengan proporsi Musashi saat dibaca: leher lurus, sol menapak di lantai."""
    raw = MO.grab

    def grab(rig, n):
        P = raw(rig, n)
        if n == total:         # gerak yang sudah jadi, jangan diubah lagi
            return P
        for q, _ in P:
            for m in ("Neck", "Neck1", "Head"):
                q[m].identity()
        sk = MO.Skel(rig)
        for p in P:                      # wajah lurus sejak langkah pertama
            PANDANG(sk, p, 0, 2 - TUNDUK, .97)
        up = sk.rest["Hips"].inverted() @ V((0, 0, SOLE - MO.ball_low(sk, P)))
        return [(q, l + up) for q, l in P]
    MO.grab = grab


def fingers(total):
    """Terjemahkan nilai terbuka dan genggam dari motion.py ke pose jari per ruas."""
    for f in range(1, total + 1):
        v = MO.FINGERS.get(f, {})
        for s, S in (("L", "Left"), ("R", "Right")):
            a, g = min(1, max(0, v.get("open_" + s, .1))), min(1, max(0, v.get("grip_" + s, 0)))
            tangan.kunci(rig, S, {"santai": (1 - a) * (1 - g) + .001, "buka": a * (1 - g), "angkat": g}, f)


def kotak(rig):
    import forest
    import intro3d as I
    chest = V((forest.ALTAR.x + forest.CHEST_DX, forest.ALTAR.y + .02, forest.TOP))

    def lid(g):
        a = math.radians(I.lid_angle(min(g, I.OPEN)))
        y, z = .690 * math.cos(a) - .010 * math.sin(a), .690 * math.sin(a) + .010 * math.cos(a)
        return chest + V((.30, -.33 + y, .44 + z)), math.degrees(a)
    adapt(I.TOTAL)
    pandang = MO.gaze
    # berjalan: lurus ke depan; di depan kotak: menunduk secukupnya ke tutup kotak
    MO.gaze = lambda sk, p, yaw, down, k: pandang(sk, p, yaw, max(1.5, down - 5.5) if down > 0 else down, min(1, k * 1.12))
    n = HB.retarget(rig, f"{ROOT}/v3/dl/mocap/07_01.bvh", first=5)
    MO.stop_and_open(rig, n, I.TOTAL, I.PRE, I.STOP, I.REACH, I.OPEN, I.STAND, lid)
    return I.TOTAL


def tangkap(rig):
    """Berjalan, melambat, menangkap kertas dengan tangan kanan, lalu melihat fotonya."""
    import tangkap as T
    M.stroll(rig, ROOT, 296)
    P = T.perform(rig, 296)
    for q in range(T.N + 6):
        buka = T.ss(q, T.CATCH - 26, T.CATCH - 8) * (1 - T.ss(q, T.CATCH - 11, T.CATCH - 3))
        jepit = T.ss(q, T.CATCH - 11, T.CATCH - 3)
        tangan.kunci(rig, "Right", {"santai": (1 - buka) * (1 - jepit) + .001, "buka": buka, "pegang": jepit}, T.F0 + q)
        tangan.kunci(rig, "Left", {"santai": .97, "buka": .03 + .05 * MO.noise(q, 11, 1.6)}, T.F0 + q)
    pisah.celana(rig, MO.Skel(rig), P, T.F0)
    pisah.lengan(rig, MO.Skel(rig), P, T.F0, lambda S, f: MO.ss(f, T.CATCH - 30, T.CATCH - 8) if S == "Right" else 0)
    pisah.sarung(rig, MO.Skel(rig), P, T.F0)
    pisah.ayun_aman(rig, MO.Skel(rig), P, start=T.F0)
    return None


def kenangan(rig, ch):
    """Berjalan sambil menoleh ke foto di sisi jalan."""
    import kenangan as Q
    total = Q.F0 + Q.N + 8
    sk, P = M.stroll(rig, ROOT, total, "07_01", lambda f: Q.look(ch, f + 1 - Q.F0), .005)      # tinggi lantai = lantai adegan setelah rangka diturunkan
    for f in range(1, total + 1):
        for i, S in enumerate(("Left", "Right")):
            tangan.kunci(rig, S, {"santai": .97, "buka": .03 + .05 * MO.noise(f, 11 + i, 1.6)}, f)
    pisah.celana(rig, MO.Skel(rig), P)
    pisah.lengan(rig, MO.Skel(rig), P, step=1)
    pisah.sarung(rig, MO.Skel(rig), P)
    pisah.ayun_aman(rig, MO.Skel(rig), P)


if __name__ == "__main__":
    ROOT, act = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.context.scene.render.fps = 24
    rig, parts = M.build()
    tangan.pasang(rig, bpy.data.objects["Part3"])
    H = tangan.HAND["Right"]                    # titik jepit, arah jari, dan arah jempol untuk adegan memegang foto
    rig["pegang"] = [x for v in H["pegang"] for x in v]
    kain.pasang(rig, parts)
    M.axes()
    for S, s in (("Left", "L"), ("Right", "R")):
        HANDS.TIPS[S] = dict(grip=tangan.ujung(rig, bpy.data.objects["Part3"], S))
    lurus = MO.gaze
    MO.gaze = lambda sk, p, yaw, down, k: lurus(sk, p, yaw, down - TUNDUK, k)      # down = 0 berarti wajah benar-benar lurus ke depan
    total = dict(kotak=kotak, tangkap=tangkap, **{f"kenangan{c}": (lambda r, c=c: kenangan(r, c)) for c in range(3)})[act](rig)
    if total:
        sk = MO.Skel(rig)
        P = MO.grab(rig, total)
        import intro3d as I
        ujung = dict(Left=(I.OPEN - 34, I.OPEN - 8), Right=(I.REACH - 14, I.REACH + 4))      # sesudah ini lengan memakai gerak membuka peti
        M.ayun_lengan(sk, P, lambda S, f: 1 - MO.ss(f - I.PRE, *ujung[S]))
        P = MO.smooth(P, lambda n: 1.7 if any(k in n for k in ("Arm", "Hand", "Shoulder")) else 1.1)
        MO.lock_feet(sk, P)
        import kaki
        kaki.lurus(sk, P, -.034, naik=lambda f: 1 - MO.ss(f - I.PRE, I.STOP - 12, I.REACH - 14))      # sesudah berhenti tinggi badan tidak diubah: tangan harus tetap di tutup peti
        MO.write(rig, P)
        fingers(total)
        import intro3d as I
        pisah.celana(rig, sk, P)
        pisah.lengan(rig, sk, P, 1, lambda S, f: MO.ss(f - I.PRE, I.REACH + 4, I.REACH + 26) if S == "Right" else 0)

        def tarik(f, j):
            """Setelah kotak terbuka, kain tersedot ke arah kotak dan bergetar."""
            g = f - I.PRE
            k = MO.ss(g, I.OPEN + 4, I.OPEN + 50)
            return V((-.26, -.30, .16)) * k * (.75 + .30 * j) * (1 + .30 * math.sin(f * .9 + j * 1.4))
        pisah.sarung(rig, sk, P)
        pisah.ayun_aman(rig, sk, P, tarik=tarik)
        print("TELAPAK terendah", round(MO.ball_low(sk, P), 3), "sol diam", SOLE)
    col = bpy.data.collections.new("hero")
    for o in (rig, *parts):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    bpy.context.scene.collection.children.link(col)
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(f"{ROOT}/v5/hero_{act}.blend", {col}, fake_user=True, compress=True)
    print("DONE", act, total)
