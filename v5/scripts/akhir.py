"""Ending versi 5: foto-foto berjatuhan di stage, satu lembar mendekat ke kamera, berbalik, dan di baliknya ada ajakan nonton.

Pakai: blender -b --python v5/scripts/akhir.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
"""
import glob
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[sys.argv.index("--") + 1:]
ROOT = v[0]
sys.path[:0] = [HERE, os.path.join(ROOT, "v3", "scripts"), os.path.join(ROOT, "blender")]
import bpy
from mathutils import Matrix, Vector as V

N = 432
NEAR, FLIP0, FLIP1 = 62, 66, 98       # kertas sampai di depan kamera, lalu berbalik
PHOTO = "kis31_25"
rnd = random.Random(15)


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def sheet(front, w, h, back=None, glow=.2):
    """Kertas melengkung dua sisi. Muka menghadap -Y; sisi belakang dicerminkan supaya terbaca benar."""
    U, W = 24, 18
    base = [((a / U - .5) * w, 0, (b / W - .5) * h) for b in range(W + 1) for a in range(U + 1)]
    me = bpy.data.meshes.new("kertas")
    me.from_pydata(base, [], [(b * (U + 1) + a, b * (U + 1) + a + 1, (b + 1) * (U + 1) + a + 1, (b + 1) * (U + 1) + a) for b in range(W) for a in range(U)])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    img = bpy.data.images.load(front, check_existing=True)
    k = (w / h) / (img.size[0] / img.size[1])          # potong foto secukupnya agar tidak gepeng
    kx, ky = (1, 1 / k) if k > 1 else (k, 1)
    for name, flip, sx, sy in (("depan", 1, kx, ky), ("belakang", -1, 1, 1)):
        uv = me.uv_layers.new(name=name)
        for q, l in zip(uv.data, me.loops):
            i = l.vertex_index
            q.uv = (.5 + flip * (i % (U + 1) / U - .5) * sx, .5 + (i // (U + 1) / W - .5) * sy)
    m = bpy.data.materials.new("kertas")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p, g, mx = n["Principled BSDF"], n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[7].default_value = (.030, .075, .26, 1)
    for path, layer, slot in ((front, "depan", 6), (back, "belakang", 7)):
        if path:
            t, u = n.new("ShaderNodeTexImage"), n.new("ShaderNodeUVMap")
            t.image, u.uv_map = bpy.data.images.load(path, check_existing=True), layer
            l.new(u.outputs[0], t.inputs[0])
            l.new(t.outputs[0], mx.inputs[slot])
    l.new(g.outputs["Backfacing"], mx.inputs[0])
    l.new(mx.outputs[2], p.inputs["Base Color"])
    l.new(mx.outputs[2], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value, p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = glow, .85, .15
    me.materials.append(m)
    o = bpy.data.objects.new("kertas", me)
    bpy.context.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"

    def bend(c, wave, ph):
        co = []
        for x, _, z in base:
            co += [x, h * (c * (x / w * 2) ** 2 + wave * math.sin(x / w * 5 + z / h * 3 + ph)), z]
        me.vertices.foreach_set("co", co)
        me.update()
    return o, bend


def main():
    dst, width, samples, step = v[1], *(int(x) for x in v[2:5])
    q0, q1 = (int(v[5]), int(v[6])) if len(v) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    import venue3d as VN
    VN.crowd = lambda *a, **k: (lambda f: None)
    import assets as A, forest, kertas
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 40
    kertas.gpu(s, samples)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 95
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .4
    old, _ = VN.build_stage(ROOT, "stage")
    cam = s.camera
    files = sorted(glob.glob(ROOT + "/assets/photos/*.jpg"))
    card, bend = sheet(f"{ROOT}/v5/aset/poster_bus_biru_kic2026.png", .620, .490, ROOT + "/v5/aset/kartu.jpg", .48)
    def frame(f):
        old(f)
        u = f / N
        a = .10 - .26 * ss(u)                       # kamera bergeser pelan, piala tetap di sisi kanan
        cam.location = (3.75 * math.sin(a) - .55, -3.75 * math.cos(a) - .55 * (1 - ss(f, 0, 150)), 1.42)
        t = V((-.80, 0, 1.36))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 34
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = 3.4 - 2.0 * ss(f, 10, NEAR) + .9 * ss(f, FLIP1, FLIP1 + 40), 4 + 9 * ss(f, 20, FLIP1)
        C = Matrix.LocRotScale(cam.location, cam.rotation_euler, None)
        k = 1 - min(1, f / NEAR)                    # sisa perjalanan kertas menuju kamera
        e = k ** 1.6
        flip = ss(f, FLIP0, FLIP1)
        pos = V((-.232 + 1.5 * e + .16 * math.sin(k * 6) * k, .010 + 1.05 * e + .10 * math.sin(k * 9) * k + .05 * math.sin(math.pi * flip), -1.22 - 3.2 * e + .16 * math.sin(math.pi * flip)))
        pos += V((0, .0035 * math.sin(f * .045), 0))
        face = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))                # muka kertas (-Y) menghadap kamera (+Z)
        spin = Matrix.Rotation(5.2 * e, 3, V((.3, .9, .25)).normalized())
        turn = Matrix.Rotation(math.pi * flip + .05 * math.sin(f * .031) + .035, 3, "Y") @ Matrix.Rotation(.018 * math.sin(f * .038 + 1), 3, "X")
        m = C @ (Matrix.Translation(pos) @ (turn @ spin @ face).to_4x4())
        card.location, card.rotation_quaternion = m.translation, m.to_quaternion()
        still = ss(f, FLIP1 - 10, FLIP1 + 26)
        bend(.22 * math.sin(f * .21) * (1 - still) + (.035 + .010 * math.sin(f * .05)) * still, .10 * (1 - still) + .006, f * .13)
    k = time.time()
    for x in kertas.urut(s, dst, q0, q1, step):
        kertas.ke(s, x + 1)
        kertas.buram(s, frame, x, x + 1, (card, *(o for o in bpy.data.objects if o.name.startswith("trophy3d")),))
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")


main()
