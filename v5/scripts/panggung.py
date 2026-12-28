"""Stage versi 5: bentuk stage KIC dari versi 4, ditambah penonton baru, asap, sorot mengikuti ketukan, dan kertas foto berjatuhan.
Pakai: blender -b --python v5/scripts/panggung.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]"""
import glob, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[sys.argv.index("--") + 1:]
ROOT = v[0]
sys.path[:0] = [HERE, os.path.join(ROOT, "v3", "scripts"), os.path.join(ROOT, "blender")]
import bpy
from mathutils import Matrix, Vector as V

import garuda as GA
N, BEAT = 324, 9          # 13,5 detik: Garuda terbang mengitari stage lalu berhenti di atasnya
rnd = random.Random(9)


def module():
    """Fungsi stage versi 4 dipakai apa adanya, tanpa menjalankan bagian utamanya dan tanpa penonton lamanya."""
    import venue3d
    venue3d.crowd = lambda *a, **k: (lambda f: None)
    return venue3d


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def fans(ok, xr, yr, z, gap=.62):
    with bpy.data.libraries.load(ROOT + "/v5/orang.blend") as (a, b):
        b.collections = [c for c in a.collections if c.startswith("org_")]
    import penonton
    penonton.rambut()
    penonton.baju(ROOT)
    penonton.ringan()
    C = list(b.collections)
    penonton.sambung(C, True)
    spots, y, row = [], yr[1], 0
    while y > yr[0]:
        x = xr[0] + (row % 2) * gap / 2
        while x < xr[1]:
            p = (x + rnd.uniform(-.14, .14), y + rnd.uniform(-.14, .14))
            if ok(*p) and rnd.random() < .95:
                spots.append(p)
            x += gap
        y -= gap * 1.12
        row += 1
    last = None
    for x, y in spots:
        c = rnd.choice([k for k in C if k is not last])
        last = c
        o = bpy.data.objects.new("fan", None)
        o.instance_type, o.instance_collection = "COLLECTION", c
        bpy.context.collection.objects.link(o)
        k = rnd.uniform(.94, 1.07)
        o.location, o.scale, o.rotation_euler.z = (x, y, z), (k,) * 3, math.pi + rnd.uniform(-.22, .22) - .035 * x
    print("PENONTON", len(spots), "dari", len(C), "gabungan", flush=True)


def main():
    dst, width, samples, step = v[1], *(int(x) for x in v[2:5])
    q0, q1 = (int(v[5]), int(v[6])) if len(v) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    VN = module()
    import assets as A, forest
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 45
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 2, 6
    import kertas
    kertas.gpu(s, samples)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 95
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .35
    old, _ = VN.build_stage(ROOT, "stage")
    cam = s.camera
    LIP, PIT = -6.2, -1.15
    path = lambda y: .30 * math.sin(y * .35)
    fans(lambda x, y: abs(x - path(y)) > .55, (-10.5, 10.5), (-16.5, LIP - .7), PIT)
    # cahaya stage mengenai penonton
    L = []
    for x, col in ((-6, (.05, .75, 1)), (0, (1, .80, .64)), (6, (1, .10, .70))):
        L.append((A.light("AREA", (x, LIP + 1.2, 4.2), (x * 1.1, LIP - 5, PIT + 1), col, 900, 3.5), x))
        L[-1][0].data.volume_factor = 0       # lampu penonton tidak menerangi kabut: itu kotak abu-abu di langit-langit
    back = A.light("AREA", (0, -19, 6), (0, -10, 0), (.30, .42, 1), 320, 7)
    back.data.volume_factor = 0
    lampu = [o for o in bpy.data.objects if o.type == "LIGHT"]
    _, burung, _, papan = GA.pasang(1)
    lain = bpy.data.collections.new("selain garuda")      # warna burung datang dari cahayanya sendiri, bukan dari sorot lampu stage
    lain.objects.link(burung)
    for c in lain.collection_objects:
        c.light_linking.link_state = "EXCLUDE"
    for o in lampu:
        if not o.light_linking.receiver_collection and o.data.type == "AREA":
            o.light_linking.receiver_collection = lain
    GA.hadap(papan, cam)
    sys.path.insert(0, os.path.join(HERE))
    import kertas as K
    def frame(f):
        old(f)                                    # sorot lampu, layar, dan piala dari versi 4
        k = math.exp(-((f % BEAT) / BEAT) * 3.2)
        for i, (o, x) in enumerate(L):
            o.data.energy = 420 + 900 * k * (1 if (f // BEAT + i) % 3 else .35)
        u = f / N
        e = 1 - (1 - min(1, u / .92)) ** 2.0     # maju di antara penonton, lalu melambat sampai diam
        y = -17.6 + 5.9 * e
        cam.location = (path(y) + .10 * math.sin(u * 5), y, .55 + .80 * ss(u, .02, .40))
        t = V((.35 * math.sin(u * 6.2) * (1 - ss(u, .5, .7)), 0, 1.75 + 1.25 * ss(u, .05, .40) + 1.85 * ss(u, .52, .72)))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 24 - 3 * ss(u, .1, .6)
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = (cam.location - V((0, 0, 3))).length, 9.
    k = time.time()
    for x in K.urut(s, dst, q0, q1, step):
        K.ke(s, x + 1)
        K.buram(s, frame, x, x + 1, tuple(o for o in bpy.data.objects if o.name.startswith("trophy3d")))
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")


main()
