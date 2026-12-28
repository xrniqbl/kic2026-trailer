"""Adegan kunci versi 5: tokoh berjalan di reruntuhan malam, menangkap kertas foto yang terbang, lalu kamera masuk ke fotonya.

Tokohnya masih pengganti sampai file Kongming ada.
Pakai: blender -b v5/colab/tokoh.blend --python v5/scripts/tangkap.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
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

F0, N = 60, 168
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
    P, x = [], float(F0)
    frames = []
    for q in range(N + 6):
        frames.append(x)
        x += 1 - .93 * ss(q, CATCH - 30, CATCH + 8)
    for x in frames:
        i, w = int(x), x % 1
        a, b = src[min(total - 1, i - 1)], src[min(total - 1, i)]
        P.append(({n: a[0][n].slerp(b[0][n] if a[0][n].dot(b[0][n]) >= 0 else -b[0][n], w) for n in a[0]}, a[1].lerp(b[1], w)))
    H = [sk.fk(p)[1] for p in P]
    rest = [k.copy() for k in (sk.rest["RightHand"],)][0]
    b = rig.data.bones
    along = (b["RightHandFinger1"].tail_local - b["RightHand"].head_local).normalized()
    thumb = b["RThumb"].tail_local - b["RightHand"].head_local
    side = (thumb - along * thumb.dot(along)).normalized()
    # tangan: naik ke kertas, menutup, lalu membawa kertas ke depan wajah
    def target(q):
        h = H[q]["Neck"]
        up = V((-.40, -.46, .16)) + h
        near = V((-.13, -.47, .02)) + h
        k = ss(q, CATCH + 12, CATCH + 44)
        return up.lerp(near, k) + V((0, 0, .02 * math.sin(math.pi * k)))
    paper = []
    for q in range(N + 6):
        r = MO.reach_curve(q, CATCH - 24, CATCH)
        lk, dn = ss(q, CATCH - 40, CATCH - 16), ss(q, CATCH + 14, CATCH + 46)
        sk.fk(P[q], {"Spine": MO.rot("X", 2 * r + 2 * dn), "Spine1": MO.rot("Z", 7 * r * (1 - dn))})
        MO.gaze(sk, P[q], -34 * lk * (1 - dn) - 7 * dn, -9 * lk * (1 - dn) + 19 * dn, .92 * max(lk, dn))
        if r > 0:
            W, h = sk.fk(P[q])
            p = h["RightHand"].lerp(target(q), r) + V((-.05, .02, .03)) * math.sin(math.pi * r)
            d = V((-.12, -.62, .72)).lerp(V((.30, -.58, .62)), dn).normalized()       # arah jari
            u = V((.86, -.30, .10)).lerp(V((.62, .20, .72)), dn)                       # arah jempol
            u = (u - d * u.dot(d)).normalized()
            A = Matrix((along, side, along.cross(side))).transposed()
            hand = Matrix((d, u, d.cross(u))).transposed() @ A.inverted() @ rest
            q0 = W["RightHand"].to_quaternion()
            q1 = hand.to_quaternion()
            m = q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, MO.reach_curve(q, CATCH - 20, CATCH + 2)).to_matrix()
            sk.arm(P[q], "Right", p, m, V((-.70, .35, -1)), ss(q, CATCH - 26, CATCH - 14))
    P = MO.smooth(P, lambda n: .9)
    MO.lock_feet(sk, P)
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
    for o in bpy.data.objects:
        kb = o.type == "MESH" and o.data.shape_keys and o.data.shape_keys.key_blocks
        if kb and "grip_R" in kb:
            for q in range(N + 6):
                kb["open_R"].value = .15 + .85 * ss(q, CATCH - 20, CATCH - 6) * (1 - ss(q, CATCH - 4, CATCH + 3))
                kb["grip_R"].value = .72 * ss(q, CATCH - 4, CATCH + 3)
                kb["open_R"].keyframe_insert("value", frame=F0 + q)
                kb["grip_R"].keyframe_insert("value", frame=F0 + q)
    H, W = [], []
    for q in range(N + 6):
        s.frame_set(F0 + q)
        pb = {n: rig.matrix_world @ rig.pose.bones[n].matrix for n in ("Hips", "Neck", "Head", "RightHand", "RightHandFinger1")}
        H.append({n: m.translation.copy() for n, m in pb.items()} | {"tip": rig.matrix_world @ rig.pose.bones["RightHandFinger1"].tail})
    return H


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step = a[0], a[1], *(int(x) for x in a[2:5])
    q0, q1 = (int(a[5]), int(a[6])) if len(a) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") or o.name.startswith(("Plane", "cape", "hood", "clasp")):
            bpy.data.objects.remove(o)
    s = K.setup(width, samples)
    s.eevee.volumetric_end = 80
    s.view_settings.exposure = .55
    H = perform(rig, 296)
    y0, y1 = H[0]["Hips"].y + 7, H[N - 1]["Hips"].y - 36
    RU.world(root, y0, y1)

    files = {os.path.basename(f)[:-4]: f for f in glob.glob(root + "/assets/photos/*.jpg")}
    main_sheet, w = sheet(files[PHOTO], .30, "kertas_utama")
    grip = lambda q: H[q]["RightHand"].lerp(H[q]["tip"], .80)

    # posisi kertas di tangan: menghadap mata, bagian bawah kanan terjepit jari
    def held(q):
        g, eye = grip(q), H[q]["Head"] + V((0, -.09, .10))
        k = ss(q, CATCH + 8, CATCH + 44)
        c = g + V((.02, -.10, .12)).lerp(V((w * .40, -.03, .115)), k)
        d = (eye - c).normalized()                # sisi foto menghadap wajah
        free = V((.75, .25, .60)).normalized()
        d = free.lerp(d, k).normalized()
        z = V((0, 0, 1))
        x = z.cross(d).normalized()
        z = d.cross(x)
        return c, Matrix((x, -d, z)).transposed().to_quaternion()
    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    s.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.dof.use_dof = True
    for q in range(-1, N + 5):
        f, p = F0 + q, max(0, q)
        c, r = held(p)
        if q < CATCH:                              # terbang berputar dari depan kanan, lalu tepat masuk ke tangan
            u = 1 - q / CATCH
            e = u ** 1.35
            t = held(CATCH)[0]
            c = t + V((-2.9 * e - .5 * math.sin(u * 5.2) * u, -4.6 * e, 1.5 * e + .55 * math.sin(u * 7.5) * u))
            spin = Matrix.Rotation(7.5 * u ** 1.2, 3, V((.3, .4, 1)).normalized()) @ Matrix.Rotation(3.2 * u * math.sin(u * 4), 3, "X")
            r = (spin @ held(CATCH)[1].to_matrix()).to_quaternion()
        key(main_sheet, f, c, r)
        fl = math.sin(q * .55)
        hold = ss(q, CATCH - 2, CATCH + 14)
        flat = ss(q, CATCH + 34, CATCH + 58)
        curl(main_sheet, f, lengkung=(1 - hold) * .55 * fl + hold * (.35 + .12 * math.sin(q * .8)) * (1 - flat) + .06 * flat, gulung=(1 - hold) * .8 * math.sin(q * .38) + .10 * hold * math.sin(q * .9) * (1 - flat), lipat=.35 * (1 - flat) * hold)
        # kamera: mengikuti dari samping depan, memutar ke bahu, lalu masuk ke dalam foto
        h = H[p]
        body = h["Hips"].lerp(H[min(N + 5, p + 6)]["Hips"], .5)
        A_ = body + V((.45, 6.6, -.30)).lerp(V((-1.55, 2.75, -.12)), ss(q, 0, CATCH - 6))      # dari belakang, bulan dan balai di depan
        over = h["Head"] + V((-.36, .70, .16))
        k1 = ss(q, CATCH - 12, CATCH + 40)
        c, r = held(p)
        n = r.to_matrix() @ V((0, -1, 0))          # arah muka foto
        into = c + n * (.31 - .150 * ss(q, CATCH + 50, N - 6))
        k2 = ss(q, CATCH + 34, CATCH + 62)
        orbit = A_.lerp(over, k1)
        pos = orbit.lerp(into, k2) + V((-.26, .02, .12)) * math.sin(math.pi * k2)      # lewat samping kepala, tidak menembusnya
        look = (h["Neck"] + V((.10, -.60, .22))).lerp(c, max(k2, ss(q, CATCH - 20, CATCH + 26) * .9))
        z = (pos - look).normalized()
        up = V((0, 0, 1)).lerp(r.to_matrix() @ V((0, 0, 1)), k2)
        x = up.cross(z).normalized()
        key(cam, f, pos, Matrix((x, z.cross(x), z)).transposed())
        cam.data.lens = 28 + 8 * k1 - 2 * k2
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (pos - look).length
        cam.data.dof.aperture_fstop = 1.8 + 2.2 * k2
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    # cahaya untuk tokoh: tepi biru dari bulan, isi hangat pelan
    for off, col, e, sz in ((V((-1.9, -1.5, 1.6)), (.55, .70, 1), 60, 1.4), (V((2.0, 1.6, 1.5)), (.62, .78, 1), 190, 1.0), (V((1.5, -1.9, .5)), (1, .62, .34), 20, 1.2)):
        o = RU.lamp("AREA", off, (0, 0, .3), col, e, sz)
        for q in range(-1, N + 5, 4):
            o.location = H[max(0, q)]["Hips"] + off
            o.keyframe_insert("location", frame=F0 + q)
    # kertas foto lain dan daun beterbangan
    others = [n for n in sorted(files) if n.startswith("kis") and n != PHOTO]
    mid = H[CATCH]["Hips"]
    for i in range(16):
        o, _ = sheet(files[others[i * 3 % len(others)]], rnd.uniform(.20, .30), f"kertas{i}")
        p0 = mid + V((rnd.choice((-1, 1)) * rnd.uniform(1.0, 4.5), rnd.uniform(-11, 1.5), rnd.uniform(-.7, 2.6)))
        v, ax, sp, ph = V((rnd.uniform(.004, .014), rnd.uniform(.016, .034), rnd.uniform(-.003, .005))), V([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(.02, .05), rnd.uniform(0, 6)
        for q in range(-1, N + 5, 2):
            key(o, F0 + q, p0 + v * q + V((.25 * math.sin(q * .045 + ph), 0, .16 * math.sin(q * .07 + ph * 2))), Matrix.Rotation(ph + sp * q, 3, ax))
            curl(o, F0 + q, lengkung=.6 * math.sin(q * .16 + ph), gulung=.7 * math.sin(q * .11 + ph))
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
    k = time.time()
    for q in range(q0, q1, step):
        s.render.filepath = f"{dst}/{q:04d}.jpg"
        if not os.path.exists(s.render.filepath):
            s.frame_set(F0 + q)
            bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


if __name__ == "__main__":
    main()
