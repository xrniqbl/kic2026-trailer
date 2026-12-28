"""Simpan satu adegan sebagai file .blend yang bisa dibuka dan diedit, tanpa merender.

Gerak yang di film dihitung skrip per gambar (kamera, lampu, pengunjung, panji) ditulis menjadi keyframe biasa.
Pakai: blender -b [v5/altar.blend] --python v5/scripts/simpan_scene.py -- <folder_proyek> <file_blend> <skrip> [argumen adegan]
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
root, keluar, skrip, *extra = sys.argv[sys.argv.index("--") + 1:]
sys.path[:0] = [HERE, os.path.join(root, "v3", "scripts"), os.path.join(root, "blender")]
import bpy
import numpy as np

import kertas

# skrip: (selisih frame Blender terhadap frame adegan, awal, akhir) pada 24 fps
WAKTU = dict(intro=(10, 0, 84), kotak=(41, 78, 367), kenangan=(30, 0, 252), tangkap=(60, 30, 178), dinding=(10, 0, 144), arena=(1, 0, 288), lorong=(1, 0, 108), panggung=(1, 0, 180), piala=(1, 0, 108), akhir=(1, 0, 436))
POTONG = dict(kotak=(79, 151, 187))


def angka(x):
    return tuple(x) if hasattr(x, "__len__") else (x,)


def sasaran():
    """Semua nilai yang mungkin digerakkan skrip: (pemilik, jalur, wadah, nama)."""
    T = []
    bebas = lambda i: not (i.animation_data and i.animation_data.action)
    for o in bpy.data.objects:
        if bebas(o):
            r = {"QUATERNION": "rotation_quaternion"}.get(o.rotation_mode, "rotation_euler")
            T += [(o, n, o, n) for n in ("location", r, "scale")]
    for l in bpy.data.lights:
        if bebas(l):
            T += [(l, "energy", l, "energy"), (l, "color", l, "color")]
    for c in bpy.data.cameras:
        if bebas(c):
            T += [(c, "lens", c, "lens"), (c, "dof.focus_distance", c.dof, "focus_distance"), (c, "dof.aperture_fstop", c.dof, "aperture_fstop")]
    for m in [*bpy.data.materials, *bpy.data.worlds]:
        t = m.node_tree
        if t and bebas(t):
            for n in t.nodes:
                for i, s in enumerate(n.inputs):
                    if not s.is_linked and s.type in ("VALUE", "RGBA", "VECTOR"):
                        T.append((t, f'nodes["{bpy.utils.escape_identifier(n.name)}"].inputs[{i}].default_value', s, "default_value"))
    return T


def titik(me):
    q = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", q)
    return q


def panggang(frame, geser, a, b, potong):
    """Jalankan frame(f) untuk seluruh adegan dan jadikan keyframe semua yang berubah."""
    T, R = sasaran(), []
    M = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) < 6000 and not o.data.shape_keys and o.data.users == 1]
    frame(a)
    awal = [titik(o.data) for o in M]
    frame(a + 7)
    M = [o for o, p in zip(M, awal) if np.abs(titik(o.data) - p).max() > 1e-5]
    bentuk = {o: {} for o in M}
    for f in range(a, b):
        frame(f)
        R.append([angka(getattr(w, n)) for _, _, w, n in T])
        if (f - a) % 3 == 0 or f == b - 1:
            for o in M:
                bentuk[o][f] = titik(o.data)
    jumlah = 0
    for k, (pemilik, jalur, wadah, nama) in enumerate(T):
        v = np.array([r[k] for r in R], "f8")
        if np.ptp(v, axis=0).max() < 1e-6:
            continue
        jumlah += 1
        for f, x in zip(range(a, b), v):
            setattr(wadah, nama, x[0] if len(x) == 1 and not hasattr(getattr(wadah, nama), "__len__") else tuple(x))
            pemilik.keyframe_insert(jalur, frame=f + geser)
    for o, B in bentuk.items():                      # kain dan kertas yang bergelombang: satu bentuk tiap 3 frame
        o.shape_key_add(name="Basis", from_mix=False)
        F = sorted(B)
        for i, f in enumerate(F):
            k = o.shape_key_add(name=f"f{f:03d}", from_mix=False)
            k.data.foreach_set("co", B[f])
            for g, x in ((F[i - 1] if i else None, 0), (f, 1), (F[i + 1] if i + 1 < len(F) else None, 0)):
                if g is not None:
                    k.value = x
                    k.keyframe_insert("value", frame=g + geser)
    for act in bpy.data.actions:                     # garis lurus antar-keyframe; tidak melintasi pergantian kamera
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if act.get("asli"):
                            continue
                        for p in fc.keyframe_points:
                            p.interpolation = "CONSTANT" if round(p.co.x) - geser + 1 in potong else "LINEAR"
    print("PANGGANG", jumlah, "nilai bergerak |", len(M), "mesh bergelombang", flush=True)


def ulang_penonton():
    """Gerak penonton 144 frame diulang terus supaya tidak berhenti di ujung adegan."""
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if len(fc.keyframe_points) > 2 and round(fc.range()[1]) == 145 and not fc.modifiers:
                            fc.modifiers.new("CYCLES")


def simpan(s, dst, q0, q1, step):
    lokal = sys._getframe(1).f_locals
    geser, a, b = WAKTU[skrip]
    if skrip in ("panggung", "arena"):
        ulang_penonton()
    for act in bpy.data.actions:
        act["asli"] = 1
    if "frame" in lokal and callable(lokal["frame"]):
        panggang(lokal["frame"], geser, a, b, POTONG.get(skrip, ()))
    s.frame_start, s.frame_end = a + geser, b - 1 + geser
    s.render.fps = 24
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, 100
    s.eevee.taa_render_samples = 32
    s.render.motion_blur_shutter = .5
    nama = os.path.splitext(os.path.basename(keluar))[0]
    s.render.filepath = f"//../render/{nama}/"
    s.frame_set(s.frame_start)
    for w in bpy.context.window_manager.windows:
        for ar in w.screen.areas:
            if ar.type == "VIEW_3D":
                ar.spaces[0].region_3d.view_perspective = "CAMERA"
    for _ in range(3):
        bpy.data.orphans_purge(do_recursive=True)
    os.makedirs(os.path.dirname(keluar), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=keluar, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=keluar, compress=True)
    luar = [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file and i.filepath]
    print("SCENE", nama, round(os.path.getsize(keluar) / 1e6, 1), "MB |", len(bpy.data.objects), "objek | gambar luar", len(luar), "| tidak relatif", [p for p in luar if not p.startswith("//")][:3], flush=True)
    return []


kertas.urut = simpan
sys.argv = [skrip, "--", root, os.path.join(root, "render", "sementara"), "1920", "32", "1", *extra]
runpy.run_path(os.path.join(HERE, skrip + ".py"), run_name="__main__")
