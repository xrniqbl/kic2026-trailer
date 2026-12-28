"""Adegan kunci versi 5: tokoh berjalan di reruntuhan malam, menangkap kertas foto yang terbang, lalu kamera masuk ke fotonya.

Tokohnya Musashi dari v5/hero_tangkap.blend, dibuat oleh gerak.py.
Pakai: blender -b --python v5/scripts/tangkap.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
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

import kertas as K
import reruntuhan as RU

F0, N = 60, 186
SEDOT = 152                # kertas mulai menyedot; di antara CATCH + 38 dan SEDOT hero diam memandang foto
CATCH = 74                 # frame tangan menutup di kertas
PHOTO = "kis31_25"
rnd = random.Random(4)


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def sheet(path, h, name):
    """Kertas foto: dua sisi, serat halus, tepi putih tipis, bisa melengkung lewat shape key."""
    img = bpy.data.images.load(path, check_existing=True)
    w = h * img.size[0] / img.size[1]
    U, W = 18, 14
    b = .045 * h
    v = [((i / U - .5) * (w + 2 * b), 0, (j / W - .5) * (h + 2 * b)) for j in range(W + 1) for i in range(U + 1)]
    f = [(j * (U + 1) + i, j * (U + 1) + i + 1, (j + 1) * (U + 1) + i + 1, (j + 1) * (U + 1) + i) for j in range(W) for i in range(U)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    uv = me.uv_layers.new(name="uv")
    for q, l in zip(uv.data, me.loops):
        c = me.vertices[l.vertex_index].co
        q.uv = (c.x / w + .5, c.z / h + .5)
    logo = bpy.data.images.load(os.path.join(os.path.dirname(path), "..", "logo", "hokbdg_white.png"), check_existing=True)
    lh = .72 * h
    uv2 = me.uv_layers.new(name="belakang")      # dicerminkan supaya terbaca benar dari sisi belakang
    for q, l in zip(uv2.data, me.loops):
        c = me.vertices[l.vertex_index].co
        q.uv = (.5 - c.x / (lh * logo.size[0] / logo.size[1]), c.z / lh + .5)
    m = bpy.data.materials.new(name)
    n, l = m.node_tree.nodes, m.node_tree.links
    p = n["Principled BSDF"]
    t, back, mix, g, ed = n.new("ShaderNodeTexImage"), n.new("ShaderNodeRGB"), n.new("ShaderNodeMix"), n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMix")
    t.image, t.extension = img, "CLIP"
    back.outputs[0].default_value = (.62, .57, .48, 1)
    mix.data_type = ed.data_type = "RGBA"
    l.new(t.outputs["Alpha"], ed.inputs[0])       # di luar gambar = tepi kertas
    ed.inputs[6].default_value = (.78, .74, .66, 1)
    l.new(t.outputs[0], ed.inputs[7])
    l.new(g.outputs["Backfacing"], mix.inputs[0])
    l.new(ed.outputs[2], mix.inputs[6])
    u1, u2, lg, bk = n.new("ShaderNodeUVMap"), n.new("ShaderNodeUVMap"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
    u1.uv_map, u2.uv_map, lg.image, lg.extension, bk.data_type = "uv", "belakang", logo, "CLIP", "RGBA"
    bk.inputs[7].default_value = (.030, .085, .30, 1)
    l.new(u1.outputs[0], t.inputs[0])
    l.new(u2.outputs[0], lg.inputs[0])
    l.new(lg.outputs["Alpha"], bk.inputs[0])
    l.new(back.outputs[0], bk.inputs[6])
    l.new(bk.outputs[2], mix.inputs[7])
    l.new(mix.outputs[2], p.inputs["Base Color"])
    l.new(mix.outputs[2], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value, p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = .30, .9, .1
    me.materials.append(m)
    o = K.link(bpy.data.objects.new(name, me))
    o.shape_key_add(name="Basis")
    for k, fn in (("lengkung", lambda x, z: .30 * h * (x / (w / 2)) ** 2), ("gulung", lambda x, z: .22 * h * math.sin(x / w * 5 + z / h * 3)), ("lipat", lambda x, z: .20 * h * ((x / w + z / h) * 1.1) ** 2)):
        s = o.shape_key_add(name=k)
        for q, c in zip(s.data, v):
            q.co = (c[0], fn(c[0], c[2]), c[2])
    o.rotation_mode = "QUATERNION"
    return o, w


def key(o, f, loc, rot, last={}):
    q = rot.to_quaternion() if hasattr(rot, "to_quaternion") else rot
    if o.name in last and last[o.name].dot(q) < 0:
        q.negate()
    last[o.name] = q.copy()
    o.location, o.rotation_quaternion = loc, q
    o.keyframe_insert("location", frame=f)
    o.keyframe_insert("rotation_quaternion", frame=f)


def curl(o, f, **kw):
    for k, v in kw.items():
        q = o.data.shape_keys.key_blocks[k]
        q.slider_min, q.value = -1.5, v
        q.keyframe_insert("value", frame=f)


def perform(rig, total):
    """Melambat, melihat kertas, menangkapnya dengan tangan kanan, lalu mengangkatnya ke depan wajah."""
    import motion as MO
    s = bpy.context.scene
    src = MO.grab(rig, total)
    sk = MO.Skel(rig)
    # langkah melambat menjelang tangkapan, lalu berhenti
    import kaki
    import numpy as np
    P, x = [], float(F0)
    frames = []
    # berhenti tepat saat kaki depan baru mendarat, bukan di tengah ayunan
    HS = [sk.fk(p)[1] for p in src]
    mulai = CATCH - 30
    darat = [a + 2 for S in ("Left", "Right") for a, _ in kaki.tapakan(np.array([h[S + "ToeBase"][:] for h in HS])) if a > F0 + mulai + 8]
    henti = min(darat, key=lambda i: abs(i - (F0 + mulai + 19)))      # frame rekaman tempat ia berhenti
    selesai = mulai + 2 * (henti - F0 - mulai)
    for q in range(N + 6):
        frames.append(x)
        x += 1 - ss(q, mulai, selesai)
    for x in frames:
        i, w = int(x), x % 1
        a, b = src[min(total - 1, i - 1)], src[min(total - 1, i)]
        P.append(({n: a[0][n].slerp(b[0][n] if a[0][n].dot(b[0][n]) >= 0 else -b[0][n], w) for n in a[0]}, a[1].lerp(b[1], w)))
    # kaki belakang menyusul ke samping kaki depan, badan pindah ke atas keduanya, lalu bernapas dan berpindah berat pelan
    h = sk.fk(P[int(selesai) + 1])[1]
    depan, belakang = sorted(("Left", "Right"), key=lambda S: h[S + "ToeBase"].y)
    langkah = (h[depan + "ToeBase"].y + .10 - h[belakang + "ToeBase"].y)
    bola, tanah = h[depan + "ToeBase"].y + .10, min(x[S + "ToeBase"].z for x in HS for S in ("Left", "Right"))
    pindah = (h[depan + "Foot"].y + .05 - .07) - h["Hips"].y
    RI, s0 = sk.rest["Hips"].inverted(), int(selesai) - 5
    for q, p in enumerate(P):
        k, m = ss(q, s0, s0 + 17), ss(q, s0 - 5, s0 + 22)
        if m <= 0:
            continue
        A = sk.fk(p)[1]
        A = {S: A[S + "Foot"].copy() for S in ("Left", "Right")}
        hidup = ss(q, s0 + 16, s0 + 44)
        P[q] = p = (p[0], p[1] + RI @ V((.007 * math.sin(q * .052) * hidup, pindah * m, -.012 * m + .002 * math.sin(q * .10) * hidup)))
        # kaki yang menyusul mendarat rata: pergelangan setinggi pose berdiri dan tumit turun, tidak berjinjit
        rata = V((A[belakang].x, bola + sk.head[belakang + "Foot"].y - sk.head[belakang + "ToeBase"].y, tanah + sk.head[belakang + "Foot"].z - sk.head[belakang + "ToeBase"].z))
        A[belakang] = A[belakang].lerp(rata, k) + V((0, 0, .05 * math.sin(math.pi * k)))
        for S in A:
            sk.leg(p, S, A[S])
        for n in (belakang + "Foot", belakang + "ToeBase"):
            W = sk.fk(p)[0]
            a, b = W[n].to_quaternion(), sk.rest[n].to_quaternion()
            sk.set(p, W, n, a.slerp(b if a.dot(b) >= 0 else -b, k).to_matrix())
        sk.fk(p, {"Spine1": MO.rot("X", -1.1 * math.sin(q * .10) * hidup)})
    H = [sk.fk(p)[1] for p in P]
    rest = [k.copy() for k in (sk.rest["RightHand"],)][0]
    import hands as HANDS
    # tangan: naik ke kertas, menutup, lalu membawa kertas ke depan wajah
    pg = list(rig["pegang"])
    hold0, e0, n0 = V(pg[:3]), V(pg[3:6]).normalized(), V(pg[6:]).normalized()
    basis = lambda e, n: Matrix((e, n, e.cross(n))).transposed()

    def target(q):
        """Titik jepit dan arah tangan supaya muka foto menghadap mata."""
        k, kaget = ss(q, CATCH + 7, CATCH + 38), MO.reach_curve(q, SEDOT - 1, SEDOT + 9)
        sh = H[q]["RightArm"]
        p = (sh + V((-.15, -.34, .22))).lerp(sh + V((.03, -.415, -.03)), k)
        p += V((.003 * math.sin(q * .083) * k, -.045 * kaget, .03 * math.sin(math.pi * k) + .004 * math.sin(q * .11) * k + .03 * kaget))
        n = V((.45, .86, .10)).lerp(V((.02, .90, .44)), k).normalized()
        e = V((.18, 0, 1)).lerp(V((.52, 0, .86)), k)
        e = (e - n * e.dot(n)).normalized()
        return p, basis(e, n) @ basis(e0, (n0 - e0 * n0.dot(e0)).normalized()).inverted()
    paper = []
    for q in range(N + 6):
        r = MO.reach_curve(q, CATCH - 36, CATCH)
        lk, dn = ss(q, CATCH - 40, CATCH - 16), ss(q, CATCH + 6, CATCH + 34)
        kaget = MO.reach_curve(q, SEDOT, SEDOT + 8)
        sk.fk(P[q], {"Spine": MO.rot("X", 2 * r + 3 * dn - 7 * kaget), "Spine1": MO.rot("Z", 7 * r * (1 - dn))})
        MO.gaze(sk, P[q], -30 * lk * (1 - dn) + (2 + 1.6 * math.sin(q * .13)) * dn, (-7 * lk + 2) * (1 - dn) + (17 + 1.2 * math.sin(q * .09)) * dn * (1 - .45 * kaget), .97)
        if r > 0:
            W, h = sk.fk(P[q])
            goal, R = target(q)
            p = h["RightHand"].lerp(goal - R @ (hold0 - sk.head["RightHand"]), r) + V((-.05, .02, .03)) * math.sin(math.pi * r)
            hand = R @ rest
            q0 = W["RightHand"].to_quaternion()
            q1 = hand.to_quaternion()
            m = q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, MO.reach_curve(q, CATCH - 34, CATCH + 2)).to_matrix()
            sk.arm(P[q], "Right", p, m, V((-.70, .35, -1)), ss(q, CATCH - 40, CATCH - 12))
    P = MO.smooth(P, lambda n: 2.0 if "Arm" in n or "Hand" in n or "Shoulder" in n else .9)
    MO.lock_feet(sk, P)
    kaki.lurus(sk, P, .005)
    print("BERHENTI di", selesai, "kaki belakang", belakang, "menyusul cm", round(100 * langkah), flush=True)
    rig.animation_data_clear()
    last = {}
    for q, (rot, loc) in enumerate(P):
        for pb in rig.pose.bones:
            v = rot[pb.name].copy()
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_quaternion = v
            pb.keyframe_insert("rotation_quaternion", frame=F0 + q)
        rig.pose.bones["Hips"].location = loc
        rig.pose.bones["Hips"].keyframe_insert("location", frame=F0 + q)
    return P


def track(rig):
    """Letak pinggul, leher, kepala, dan tangan kanan di dunia untuk tiap frame."""
    s, H = bpy.context.scene, []
    for q in range(N + 6):
        s.frame_set(F0 + q)
        pb = {n: rig.matrix_world @ rig.pose.bones[n].matrix for n in ("Hips", "Neck", "Head", "RightHand", "RightHandFinger1")}
        a = pb["RightHand"] @ rig.data.bones["RightHand"].matrix_local.inverted()
        k = list(rig["pegang"])
        H.append({n: m.translation.copy() for n, m in pb.items()} | {"jepit": a @ V(k[:3]), "muka": (a.to_3x3() @ V(k[6:])).normalized()})
    return H


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step = a[0], a[1], *(int(x) for x in a[2:5])
    q0, q1 = (int(a[5]), int(a[6])) if len(a) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(root + "/v5/hero_tangkap.blend") as (src, new):
        new.collections = ["hero"]
    bpy.context.scene.collection.children.link(new.collections[0])
    rig = next(o for o in new.collections[0].objects if o.type == "ARMATURE")
    s = K.setup(width, samples)
    s.eevee.volumetric_end = 80
    s.view_settings.exposure = .55
    rig.location.z -= .040                           # telapak menyentuh lantai jalan yang rata
    H = track(rig)
    y0, y1 = H[0]["Hips"].y + 7, H[N - 1]["Hips"].y - 36
    RU.world(root, y0, y1)
    import kenangan as KN
    mid = V((0, (y0 + y1) / 2, 0))
    KN.around(RU, mid, mid.y - (y1 - 128) + 4)      # langit melingkar, karena kamera juga melihat ke samping

    files = {os.path.basename(f)[:-4]: f for f in glob.glob(root + "/assets/photos/*.jpg")}
    main_sheet, w = sheet(files[PHOTO], .26, "kertas_utama")
    h0 = .26

    def held(q):
        """Foto terjepit di pojok kanan bawah: jari di belakang, jempol di muka foto. Letaknya ikut tangan, jadi tidak bergeser dari jari."""
        d = H[q]["muka"]
        z = V((0, 0, 1))
        z = (z - d * z.dot(d)).normalized()
        x = z.cross(d)
        c = H[q]["jepit"] - x * (w * .5 - .016) + z * (h0 * .5 - .013)
        return c, Matrix((x, -d, z)).transposed().to_quaternion()
    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat
    s.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.dof.use_dof = True
    for q in range(-1, N + 5):
        f, p = F0 + q, max(0, q)
        c, r = held(p)
        if q < CATCH:                              # terbang berputar dari depan kanan, lalu tepat masuk ke tangan
            u = 1 - q / CATCH
            e = u ** 1.35
            t, r1 = held(CATCH)
            ikut = ss(q, CATCH - 14, CATCH - 5)          # di akhir, foto mengikuti tangan yang masih bergerak
            t, r1 = t.lerp(held(p)[0], ikut), r1.slerp(held(p)[1], ikut)
            t = t + r1.to_matrix() @ V((-.05, 0, .10)) * min(1, u * 9)      # geser masuk lewat celah jempol, searah bidang kertas
            c = t + V((-2.9 * e - .5 * math.sin(u * 5.2) * u, -4.6 * e, 1.5 * e + .55 * math.sin(u * 7.5) * u))
            spin = Matrix.Rotation(7.5 * max(0, u - .05) ** 1.2, 3, V((.3, .4, 1)).normalized()) @ Matrix.Rotation(3.2 * max(0, u - .05) * math.sin(u * 4), 3, "X")
            r = (spin @ r1.to_matrix()).to_quaternion()
        fl = math.sin(q * .55)
        hold = ss(q, CATCH - 18, CATCH - 3)      # kertas sudah rata sebelum jari menutup
        flat = ss(q, CATCH + 14, CATCH + 40)
        getar = ss(q, SEDOT - 5, SEDOT + 6)                  # kertas bergetar dan melengkung saat mulai menyedot
        bend = dict(lengkung=(1 - hold) * .55 * fl + hold * (.22 + .10 * math.sin(q * .5)) * (1 - flat) + (.03 + .012 * math.sin(q * .17)) * flat + getar * (.16 + .08 * math.sin(q * 1.15)),
                    gulung=(1 - hold) * .8 * math.sin(q * .38) + .08 * hold * math.sin(q * .6) * (1 - flat) + .10 * getar * math.sin(q * .95), lipat=.15 * (1 - flat) * hold)
        curl(main_sheet, f, **bend)
        px, pz = w * .5 - .016, -(h0 * .5 - .013)
        push = (bend["lengkung"] * .30 * h0 * (px / (w / 2)) ** 2 + bend["gulung"] * .22 * h0 * math.sin(px / w * 5 + pz / h0 * 3)
                + bend["lipat"] * .20 * h0 * ((px / w + pz / h0) * 1.1) ** 2)
        c = c - r.to_matrix() @ V((0, push, 0)) * (hold if q < CATCH else 1)
        key(main_sheet, f, c, r)
        # kamera: mengikuti dari samping depan, memutar ke bahu, lalu masuk ke dalam foto
        h = H[p]
        body = h["Hips"].lerp(H[min(N + 5, p + 6)]["Hips"], .5)
        A_ = body + V((.45, 6.6, -.30)).lerp(V((-1.55, 2.75, -.12)), ss(q, 0, CATCH - 6))      # dari belakang, bulan dan balai di depan
        hd = H[min(N + 5, max(p, CATCH + 40))]["Head"].lerp(h["Head"], .15) if q > CATCH + 40 else h["Head"]
        if q > SEDOT - 4:
            hd = H[SEDOT - 4]["Head"]                      # kamera tidak ikut terdorong saat tersedot
        k1 = ss(q, CATCH - 6, CATCH + 36)
        # maju di sisi kanan hero, sisi yang sama dengan tangannya, jadi foto tidak pernah lewat di belakang kepala; lalu kamera diam
        off = A_ - hd
        a0, a1 = math.atan2(off.y, off.x), math.atan2(.66, -.95)
        d0, d1 = off.to_2d().length, 1.18
        an, ds = a0 + (a1 - a0) * k1, d0 + (d1 - d0) * k1
        pos = hd + V((math.cos(an) * ds, math.sin(an) * ds, off.z * (1 - k1) + .20 * k1))
        pos += V((math.sin(q * .047), math.sin(q * .061 + 1), math.sin(q * .053 + 2))) * .006 * k1
        c = held(min(p, SEDOT - 4))[0]
        look = (h["Neck"] + V((.10, -.60, .22))).lerp(hd.lerp(c, .62) + V((0, 0, .03)), k1)
        z = (pos - look).normalized()
        x = V((0, 0, 1)).cross(z).normalized()
        key(cam, f, pos, Matrix((x, z.cross(x), z)).transposed())
        cam.data.lens = 28 + 10 * k1
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (pos - look).length
        cam.data.dof.aperture_fstop = 4. + 3. * k1
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    e = next(x for x in main_sheet.data.materials[0].node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    nyala = RU.lamp("AREA", (0, 0, 0), (0, 0, 1), (.72, .80, 1), 0, .3)
    nyala.rotation_mode = "QUATERNION"
    for q in range(CATCH, N + 5):
        k = ss(q, SEDOT - 5, SEDOT + 14)
        e.default_value = .30 + 2.6 * k ** 1.5
        e.keyframe_insert("default_value", frame=F0 + q)
        c, r = held(q)
        n = r.to_matrix() @ V((0, -1, 0))
        nyala.data.energy = 26 * k
        nyala.data.keyframe_insert("energy", frame=F0 + q)
        key(nyala, F0 + q, c + n * .02, n.to_track_quat("-Z", "Y"))
    # cahaya untuk tokoh: tepi biru dari bulan, isi hangat pelan
    for off, col, e, sz in ((V((-1.9, -1.5, 1.6)), (.55, .70, 1), 60, 1.4), (V((2.0, 1.6, 1.5)), (.62, .78, 1), 70, 2.4), (V((1.5, -1.9, .5)), (1, .62, .34), 20, 1.2)):
        o = RU.lamp("AREA", off, (0, 0, .3), col, e, sz)
        for q in range(-1, N + 5, 4):
            o.location = H[max(0, q)]["Hips"] + off
            o.keyframe_insert("location", frame=F0 + q)
    # kertas foto lain dan daun beterbangan
    others = [n for n in sorted(files) if n.startswith("kis") and n != PHOTO]
    mid = H[CATCH]["Hips"]
    kecil = []
    for i in range(16):
        o, _ = sheet(files[others[i * 3 % len(others)]], rnd.uniform(.20, .30), f"kertas{i}")
        kecil.append(o)
        p0 = mid + V((rnd.choice((-1, 1)) * rnd.uniform(1.0, 4.5), rnd.uniform(-11, 1.5), rnd.uniform(-.7, 2.6)))
        v, ax, sp, ph = V((rnd.uniform(.004, .014), rnd.uniform(.016, .034), rnd.uniform(-.003, .005))), V([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(.02, .05), rnd.uniform(0, 6)
        for q in range(-1, N + 5, 2):
            key(o, F0 + q, p0 + v * q + V((.25 * math.sin(q * .045 + ph), 0, .16 * math.sin(q * .07 + ph * 2))), Matrix.Rotation(ph + sp * q, 3, ax))
            curl(o, F0 + q, lengkung=.6 * math.sin(q * .16 + ph), gulung=.7 * math.sin(q * .11 + ph))
    KN.bersihkan(s, [], kecil, F0, N)               # kertas kecil yang menembus bangunan dibuang
    leaf = RU.plain("daun", (.42, .10, .035), .8)
    for i in range(60):
        me = bpy.data.meshes.new("daun")
        z = rnd.uniform(.015, .035)
        me.from_pydata([(-z, 0, 0), (0, -z * .45, z * .1), (z * 1.3, 0, 0), (0, z * .45, z * .1)], [], [(0, 1, 2, 3)])
        me.materials.append(leaf)
        o = K.link(bpy.data.objects.new("daun", me))
        o.rotation_mode = "QUATERNION"
        p0, ax, ph = mid + V((rnd.uniform(-4, 4), rnd.uniform(-8, 3), rnd.uniform(-1, 2.4))), V([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(0, 6)
        for q in range(-1, N + 5, 3):
            key(o, F0 + q, p0 + V((.012 * q + .15 * math.sin(q * .06 + ph), .020 * q, -.004 * q + .12 * math.sin(q * .09 + ph))), Matrix.Rotation(ph + .09 * q, 3, ax))
    if os.environ.get("LACAK"):                      # letak foto di layar untuk pusaran di film5.py
        import json
        from bpy_extras.object_utils import world_to_camera_view
        T = {}
        for q in range(N):
            s.frame_set(F0 + q)
            c = world_to_camera_view(s, cam, main_sheet.matrix_world.translation)
            T[q] = (c.x, 1 - c.y)
        json.dump(T, open(dst + "/../lacak_tangkap.json", "w"))
        return print("LACAK", T[0], T[N - 1])
    if os.environ.get("DEKAT"):                      # uji tangan dari dekat
        cam.animation_data_clear()
        cam.data.animation_data_clear()
        cam.data.dof.use_dof, cam.data.lens = False, 50
    k = time.time()
    for q in K.urut(s, dst, q0, q1, step):
        K.ke(s, F0 + q)
        if os.environ.get("DEKAT"):
            t = H[int(q)]["jepit"]
            cam.location = t + (V((-.12, .50, .10)) if q % 2 == 0 else V((.50, -.30, .10)))
            cam.rotation_quaternion = (t - cam.location).to_track_quat("-Z", "Y")
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


if __name__ == "__main__":
    main()
