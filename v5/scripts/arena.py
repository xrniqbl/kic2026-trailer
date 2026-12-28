"""Arena versi 5: Tennis Indoor Senayan malam hari. Kamera berjalan bersama pengunjung menuju pintu masuk yang terang.

Pakai: blender -b --python v5/scripts/arena.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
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

N, BEAT = 288, 9
FRONT = -17.0              # muka gedung
rnd = random.Random(21)


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lobby(A, VN):
    """Muka kaca yang bisa dilihat ke dalam: tiang jendela, plafon berlampu, dinding belakang, dan gerbang terang di tengah."""
    for o in [o for o in bpy.data.objects if o.name.startswith("glass")]:
        bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.name.startswith("col") and abs(o.location.x) < 3.6]:      # tiang lama menghalangi pintu
        bpy.data.objects.remove(o)
    frame, wall = A.mat("kusen", (.02, .02, .025), .7, .35), A.mat("dinding", (.040, .050, .078), .25, .42)
    wall_rib = A.mat("rib dinding", (.018, .022, .032), .65, .30)
    wall_led_b = VN.glow("led dinding biru", (.10, .48, 1.0), 2.2)
    wall_led_w = VN.glow("led dinding hangat", (1.0, .74, .44), 1.8)
    floor = A.mat("lantai dalam", (.20, .15, .11), 0, .18)
    lamp = VN.glow("lampu dalam", (1, .72, .42), 7)
    A.cube("lantai dalam", (44, 9, .06), (0, FRONT + 5.2, .03), floor, 0)
    A.cube("canopy", (11, 5, .22), (0, FRONT - 1.6, 3.41), A.mat("bawah kanopi", (.05, .045, .045), .2, .5), 0)      # menutup tepi bawah selubung gedung
    atap = A.mat("plafon", (.10, .08, .07), 0, .8)
    for sx in (-1, 1):
        A.cube("plafon", (18.4, 9, .1), (sx * 12.8, FRONT + 5.2, 3.45), atap, 0)
        A.cube("dinding", (17, .2, 3.4), (sx * 12.2, FRONT + 9.2, 1.7), wall, 0)
        for rx in range(5, 20):
            xx = sx * rx * 1.15
            if abs(xx) < 20.4:
                A.cube("rib dinding", (.08, .09, 3.4), (xx, FRONT + 9.08, 1.7), wall_rib, 0)
        A.cube("led dinding", (15.6, .035, .045), (sx * 12.2, FRONT + 9.04, 3.22), wall_led_w, 0)
        A.cube("led dinding", (15.6, .035, .035), (sx * 12.2, FRONT + 9.04, .22), wall_led_b, 0)
    for i in range(-9, 10):
        for y in (2.6, 5.0, 7.4) if abs(i) > 1 else ():
            A.cube("lampu", (.9, .10, .03), (i * 2.1, FRONT + y, 3.38), lamp, 0)
    for x in (-14, -7, 7, 14):
        A.light("AREA", (x, FRONT + 4.6, 3.3), (x, FRONT + 4.2, 0), (1, .70, .42), 260, 4).data.volume_factor = .2
    for i in range(-14, 15):                          # tiang jendela; tengah dibiarkan terbuka untuk pintu
        x = i * 1.45
        if abs(x) < 3.2:
            continue
        y = FRONT + .9 + 2.6 * (abs(x) / 21) ** 2
        A.cube("kusen", (.07, .12, 3.4), (x, y, 1.7), frame, 0)
    for sx in (-1, 1):
        A.cube("ambang", (17.5, .10, .10), (sx * 12, FRONT + 1.6, 2.55), frame, 0)
    kanopi(A, VN)
    lorong(A, VN, frame, floor)


AULA, SKALA = (0, 7., .86), .75        # letak dan ukuran stage di dalam gedung
UJUNG = FRONT + 10                      # ujung lorong, awal aula


def lorong(A, VN, frame, floor):
    """Lorong masuk: dinding layar LED di kedua sisi, plafon berbilah, garis cahaya di lantai, dan bingkai neon."""
    blue, gold, pink = VN.glow("neon biru", (.05, .45, 1), 5), VN.glow("neon emas", (1, .55, .14), 5), VN.glow("neon ungu", (.85, .08, .75), 4.5)
    gelap, putih = A.mat("lorong gelap", (.018, .019, .026), .5, .32), VN.glow("garis putih", (.80, .90, 1), 3.2)
    y0, y1, tinggi = FRONT + .45, UJUNG, 3.62
    L, my = y1 - y0, (y0 + y1) / 2
    A.cube("lantai lorong", (6.9, L, .02), (0, my, .062), A.mat("lantai kilap", (.022, .023, .030), .2, .10, bump=.02, scale=3), 0)
    A.cube("plafon lorong", (7.1, L, .10), (0, my, tinggi + .16), gelap, 0)
    for i in range(int(L / .30)):                      # bilah plafon
        A.cube("bilah", (6.7, .05, .13), (0, y0 + .15 + i * .30, tinggi + .04), gelap, 0)
    led, _, _ = VN.picture("led lorong", [ROOT + "/assets/stage/wall_bg.png", ROOT + "/assets/stage/wall_fg.png"], .95)
    for sx in (-1, 1):
        A.cube("dinding lorong", (.16, L, tinggi + .1), (sx * 3.50, my, tinggi / 2), gelap, 0)
        a, b = (y0 + .15, y1 - .15) if sx < 0 else (y1 - .15, y0 + .15)
        x, z0 = sx * 3.405, .74
        z1 = z0 + (L - .3) / 5
        VN.screen("led", led, [(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)])
        for z in (z0 - .06, z1 + .06):                 # bingkai logam layar
            A.cube("bingkai led", (.07, L - .2, .05), (sx * 3.40, my, z), frame, 0)
        for i in range(6):                             # sambungan modul layar
            A.cube("sambungan", (.012, .012, z1 - z0), (sx * 3.400, y0 + .15 + (L - .3) * (i + 1) / 7, (z0 + z1) / 2), gelap, 0)
        A.cube("garis lantai", (.035, L, .012), (sx * 3.05, my, .076), putih, 0)
        A.cube("garis plafon", (.05, L, .02), (sx * 2.2, my, tinggi - .035), putih, 0)
        A.cube("plint", (.05, L, .16), (sx * 3.40, my, .14), frame, 0)
    for i, m in enumerate((gold, blue, pink, blue, gold, blue)):
        y, w, h = y0 + .05 + (L - .1) * i / 5, 3.22, 3.36
        for sx in (-1, 1):
            A.cube("gerbang", (.055, .07, h), (sx * w, y, h / 2 + .06), m, .015)
            A.cube("gerbang luar", (.20, .24, h + .18), (sx * (w + .14), y, h / 2 + .06), frame, .02)
        A.cube("gerbang", (2 * w + .055, .07, .055), (0, y, h + .06), m, .015)
        A.cube("gerbang luar", (2 * w + .48, .24, .17), (0, y, h + .19), frame, .02)
    for y, c, e in ((y0 + 1.6, (.62, .78, 1), 46), (my, (.86, .62, 1), 46), (y1 - 1.6, (.60, .80, 1), 46)):
        d = A.light("AREA", (0, y, 3.3), (0, y + 1.2, 0), c, e * 2.2, 3).data
        d.volume_factor, d.specular_factor = .1, .15


def kanopi(A, VN):
    """Sisi bawah kanopi: panel logam dengan nat, lampu tanam, dan garis cahaya di tepinya."""
    z = 3.295
    panel, nat, lampu, garis = A.mat("panel kanopi", (.11, .11, .125), .6, .38), A.mat("nat", (.01, .01, .012), 0, .8), VN.glow("lampu tanam", (1, .80, .56), 9), VN.glow("garis kanopi", (.30, .62, 1), 4)
    A.cube("panel kanopi", (10.9, 4.9, .02), (0, FRONT - 1.6, z), panel, 0)
    for i in range(-4, 5):
        A.cube("nat", (.02, 4.9, .006), (i * 1.2, FRONT - 1.6, z - .012), nat, 0)
    for y in (-3.3, -2.0, -.7):
        A.cube("nat", (10.9, .02, .006), (0, FRONT + y + .65, z - .012), nat, 0)
        for i in range(-4, 4):
            A.cube("lampu tanam", (.17, .17, .012), ((i + .5) * 1.2, FRONT + y, z - .016), lampu, .03)
    A.cube("garis kanopi", (10.9, .05, .05), (0, FRONT - 4.08, z + .01), garis, 0)
    for x in (-3.4, 0, 3.4):
        d = A.light("AREA", (x, FRONT - 1.8, z - .05), (x, FRONT - 1.7, 0), (1, .84, .64), 60, 2.6).data
        d.volume_factor, d.specular_factor = .1, .3


def aula(VN, A):
    """Aula di ujung lorong: stage KIC yang sama dengan adegan berikutnya, dibangun utuh di dalam gedung, dengan penonton."""
    import penonton
    lama = set(bpy.data.objects)
    gerak, _ = VN.build_stage(ROOT, "stage")
    baru = [o for o in bpy.data.objects if o not in lama]
    akar = bpy.data.objects.new("stage", None)
    bpy.context.collection.objects.link(akar)
    akar.location, akar.scale = AULA, (SKALA,) * 3
    dalam = bpy.data.collections.new("dalam aula")     # lampu stage hanya menerangi isi aula
    for o in list(baru):
        if o.name.split(".")[0] in ("fog", "floor", "pit"):
            bpy.data.objects.remove(o)
            continue
        if not o.parent:
            o.parent = akar
        if o.type in ("MESH", "FONT"):
            dalam.objects.link(o)
        elif o.type == "LIGHT":
            o.data.volume_factor = 0
            o.light_linking.receiver_collection = dalam
    hitam, lt = A.mat("aula gelap", (.010, .011, .018), 0, .8), A.mat("lantai aula", (.014, .015, .020), .1, .22, bump=.03, scale=2.2)
    bibir = AULA[1] - 6.2 * SKALA
    K = [A.cube("lantai stage", (26, 14, .1), (0, bibir + 7, AULA[2] - .05), lt, 0), A.cube("lantai aula", (26, bibir - UJUNG, .06), (0, (bibir + UJUNG) / 2, .03), lt, 0),
         A.cube("aula belakang", (28, .2, 10), (0, 15.4, 5), hitam, 0), A.cube("aula atas", (28, 24, .2), (0, 4, 9.6), hitam, 0),
         A.cube("aula depan", (12, .2, 10), (-9.6, UJUNG + .1, 5), hitam, 0), A.cube("aula depan", (12, .2, 10), (9.6, UJUNG + .1, 5), hitam, 0),
         A.cube("aula depan", (7.3, .2, 5.9), (0, UJUNG + .1, 6.75), hitam, 0)]
    K += [A.cube("aula sisi", (.2, 24, 10), (sx * 13.5, 4, 5), hitam, 0) for sx in (-1, 1)]
    for o in K:
        dalam.objects.link(o)
    with bpy.data.libraries.load(ROOT + "/v5/orang.blend") as (a, b):
        b.collections = [c for c in sorted(a.collections) if c.startswith("org_")][::3]
    C, last, n = list(b.collections), None, 0
    penonton.sambung(C, True)
    q = random.Random(5)
    y, baris = bibir - .75, 0
    while y > UJUNG + 1.3:
        x = -7.5 + (baris % 2) * .36
        while x < 7.5:
            px, py = x + q.uniform(-.12, .12), y + q.uniform(-.12, .12)
            if abs(px) > .95 and q.random() < .93:
                c = q.choice([k for k in C if k is not last])
                last = c
                o = bpy.data.objects.new("fan", None)
                o.instance_type, o.instance_collection = "COLLECTION", c
                bpy.context.collection.objects.link(o)
                k = q.uniform(.95, 1.06)
                o.location, o.scale, o.rotation_euler.z = (px, py, .06), (k,) * 3, math.pi + q.uniform(-.2, .2)
                n += 1
            x += .72
        y -= .80
        baris += 1
    for x, c in ((-5, (.05, .75, 1)), (0, (1, .80, .64)), (5, (1, .10, .70))):      # cahaya stage mengenai penonton
        d = A.light("AREA", (x, bibir + .8, 4.2), (x, bibir - 5, 1), c, 420, 2.6).data
        d.volume_factor, d.specular_factor = .1, .12
    A.light("AREA", (0, UJUNG + .8, 5.6), (0, bibir - 1, .5), (.50, .58, 1), 420, 5).data.volume_factor = 0
    print("AULA penonton", n, "| benda stage", len(dalam.objects), flush=True)
    return gerak


def city():
    """Siluet gedung Jakarta di kejauhan dengan jendela menyala acak."""
    m = bpy.data.materials.new("gedung")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    c, b, w, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexBrick"), n.new("ShaderNodeTexWhiteNoise"), n.new("ShaderNodeMath")
    sn, mx = n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMath")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / 1.7, 1 / 1.7, 1 / 2.3)
    sn.operation, r.operation, r.inputs[1].default_value, mx.operation = "FLOOR", "GREATER_THAN", .70, "MULTIPLY"
    l.new(c.outputs["Object"], mp.inputs[0])
    l.new(mp.outputs[0], sn.inputs[0])
    l.new(sn.outputs[0], w.inputs[0])
    l.new(w.outputs["Value"], r.inputs[0])
    n.remove(b)
    p = n["Principled BSDF"]
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.012, .018, .035, 1), .5
    p.inputs["Emission Color"].default_value = (1, .74, .42, 1)
    mx.inputs[1].default_value = 1.1
    fr, sp, ge, sg, ab, pilih = (n.new("ShaderNode" + k) for k in ("VectorMath", "SeparateXYZ", "NewGeometry", "SeparateXYZ", "Math", "Mix"))
    fr.operation, ab.operation, pilih.data_type = "FRACTION", "ABSOLUTE", "FLOAT"
    l.new(mp.outputs[0], fr.inputs[0])
    l.new(fr.outputs[0], sp.inputs[0])
    l.new(ge.outputs["Normal"], sg.inputs[0])
    l.new(sg.outputs["X"], ab.inputs[0])
    l.new(ab.outputs[0], pilih.inputs[0])
    l.new(sp.outputs["X"], pilih.inputs[2])
    l.new(sp.outputs["Y"], pilih.inputs[3])
    nyala = r.outputs[0]
    for sumber, setengah in ((pilih.outputs[0], .30), (sp.outputs["Z"], .27)):      # kaca dibatasi kusen dan lantai
        k, kali = n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
        k.operation, k.inputs[1].default_value, k.inputs[2].default_value, kali.operation = "COMPARE", .5, setengah, "MULTIPLY"
        l.new(sumber, k.inputs[0])
        l.new(k.outputs[0], kali.inputs[0])
        l.new(nyala, kali.inputs[1])
        nyala = kali.outputs[0]
    ramp = n.new("ShaderNodeValToRGB")                    # sebagian lampu kantor putih, sebagian hangat
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1, .62, .30, 1), (.72, .86, 1, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .80, .95
    l.new(w.outputs["Value"], ramp.inputs[0])
    l.new(ramp.outputs[0], p.inputs["Emission Color"])
    l.new(nyala, mx.inputs[0])
    l.new(mx.outputs[0], p.inputs["Emission Strength"])
    red = bpy.data.materials.new("lampu puncak")
    red.use_nodes = True
    red.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .05, .03, 1)
    red.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 12
    import assets as A
    for i in range(34):
        x = -120 + 240 * i / 33 + rnd.uniform(-3, 3)
        h, w0 = rnd.uniform(18, 52), rnd.uniform(7, 13)
        if abs(x) < 34:
            h = min(h, 24)
        y = rnd.uniform(62, 95)
        A.cube("gedung", (w0, w0, h), (x, y, h / 2), m, 0)
        if h > 38:
            A.cube("puncak", (.5, .5, .5), (x, y, h + .3), red, 0)


def flags(A, VN):
    """Panji kain di kedua sisi jalan, bergelombang tertiup angin."""
    cloth = []
    for i in (0, 1):                                  # kain bergambar desain stage KIC, menyala tipis seperti kain berlampu belakang
        m = A.mat(f"panji kic{i}", (1, 1, 1), 0, .75)
        n, l = m.node_tree.nodes, m.node_tree.links
        t = n.new("ShaderNodeTexImage")
        t.image, t.extension = bpy.data.images.load(f"{ROOT}/v5/aset/panji/kic{i}.png", check_existing=True), "EXTEND"
        b = n["Principled BSDF"]
        l.new(t.outputs[0], b.inputs["Base Color"])
        l.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .38
        cloth.append(m)
    pole, out = A.mat("tiang panji", (.25, .25, .28), .9, .3), []
    U, W = 10, 20
    for i in range(12):
        sx, y = (-1 if i % 2 else 1), -21.5 - (i // 2) * 4.2
        x = sx * 5.6
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.035, depth=4.7, location=(x + sx * .62, y, 2.35))
        bpy.context.object.data.materials.append(pole)
        base = [((a / U - .5) * 1.1, 0, 1.0 + 3.5 * b / W) for b in range(W + 1) for a in range(U + 1)]
        me = bpy.data.meshes.new("panji")
        me.from_pydata(base, [], [(b * (U + 1) + a, b * (U + 1) + a + 1, (b + 1) * (U + 1) + a + 1, (b + 1) * (U + 1) + a) for b in range(W) for a in range(U)])
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(cloth[(i // 2) % 2])
        uv = me.uv_layers.new(name="uv")
        for q, p in zip(uv.data, me.loops):
            q.uv = (p.vertex_index % (U + 1) / U, p.vertex_index // (U + 1) / W)
        o = bpy.data.objects.new("panji", me)
        bpy.context.collection.objects.link(o)
        o.location = (x, y, 0)
        out.append((me, base, i * 1.7))
        spot = VN.spot((x - sx * .4, y - 1.5, .15), (x, y, 2.9), (1, .86, .66), 130, 42, .8, .1)
        spot.data.volume_factor = .2

    def wave(f):
        for me, base, ph in out:
            co = []
            for a, _, z in base:
                k = (.55 - a) * (1 - .25 * (z - 1) / 3.5)          # bebas di sisi jauh dari tiang
                co += [a, .09 * k * math.sin(f * .16 + ph + a * 3 + z * 1.3) + .04 * k * math.sin(f * .29 + z * 3.1), z]
            me.vertices.foreach_set("co", co)
            me.update()
    return wave


def kamera(f):
    """Letak kamera: mulai jauh supaya gedung terlihat utuh, lalu maju setenang orang berjalan dan berhenti di depan gerbang."""
    u = f / (N - 1)
    e = .30 * u + .70 * ss(u)
    return .30 * math.sin(u * 2.2) * (1 - e), -39.5 + 25.7 * e, 1.95 - .22 * ss(u, .2, .95)


def visitors():
    """Pengunjung berjalan ke pintu. Jalur tengah dikosongkan untuk kamera; laju tiap orang mengikuti langkahnya."""
    with bpy.data.libraries.load(ROOT + "/v5/jalan.blend") as (a, b):
        b.collections = [c for c in a.collections if c.startswith("jln_")]
    C = list(b.collections)
    P, last = [], None
    want = [(-1.55, -37.6), (1.75, -38.6), (-2.5, -35.2), (2.7, -35.4), (1.35, -33.0), (-1.45, -32.0)]      # yang dekat kamera
    tries = 0
    while len(want) < 125 and tries < 14000:
        tries += 1
        p = (rnd.uniform(-4.7, 4.7), rnd.uniform(-60, -16.5))
        if abs(p[0]) > .95 + .25 * (p[1] < -30) and all((p[0] - q[0]) ** 2 + ((p[1] - q[1]) * .8) ** 2 > .78 ** 2 for q in want):
            want.append(p)
    ke_pintu = lambda x, y: x * (1 - .46 * ss(y, -26, -17.5))        # jalur merapat saat mendekati pintu

    def lintasan(x, y, s):
        """Letak dan arah hadap tiap frame: jarak di sepanjang jalur sama dengan langkahnya, badan menghadap arah jalan."""
        T, b = [], y
        for _ in range(N + 3):
            m = (ke_pintu(x, b + .4) - ke_pintu(x, b - .4)) / .8
            T.append((ke_pintu(x, b), b, m))
            b += s / math.hypot(1, m)
        return T

    def tempat(x, y, s, f):
        k = (x, y, s)
        if k not in rute:
            rute[k] = lintasan(x, y, s)
        i = min(len(rute[k]) - 2, max(0, int(f)))
        w = min(1, max(0, f - i))
        return tuple(p * (1 - w) + q * w for p, q in zip(rute[k][i], rute[k][i + 1]))
    rute = {}

    def bebas(x, y, s):
        """Tidak menabrak pengunjung lain atau kamera, dan tidak sampai ke dinding belakang lobi, sepanjang adegan."""
        if y + s * N > FRONT + 10:
            return False
        for f in range(0, N + 1, 6):
            a, b = tempat(x, y, s, f)[:2]
            kx, ky = kamera(f)[:2]
            if (a - kx) ** 2 + (b - ky) ** 2 < .95 ** 2 or any((a - p) ** 2 + ((b - q) * .85) ** 2 < .50 ** 2 for p, q, _ in (tempat(*w, f) for w in jalur)):
                return False
        return True
    def polos_dekat(x, y, k):
        """Baju polos tidak dipakai orang yang lewat dekat di depan kamera; di sana dipilih yang berbaju HOK Bandung atau bermotif."""
        if not k.name.startswith("jln_4"):
            return False
        for f in range(0, N + 1, 12):
            (a, b), (kx, ky) = tempat(x, y, k["laju"], f)[:2], kamera(f)[:2]
            if 0 < b - ky < 5.5 and abs(a - kx) < 3:
                return True
        return False
    jalur = []
    for x, y in want:
        pilih = [k for k in C if k is not last]
        rnd.shuffle(pilih)
        c = next((k for k in pilih if bebas(x, y, k["laju"]) and not polos_dekat(x, y, k)), None)
        if c is None:
            continue
        last = c
        k = rnd.uniform(.97, 1.03)
        jalur.append((x, y, c["laju"] * k))              # orang yang lebih tinggi melangkah lebih jauh
        o = bpy.data.objects.new("pengunjung", None)
        o.instance_type, o.instance_collection = "COLLECTION", c
        bpy.context.collection.objects.link(o)
        o.scale, o.rotation_euler.z = (k,) * 3, math.pi
        P.append((o, x, y, c["laju"] * k))
    print("PENGUNJUNG", len(P), "dari", len(C), "langkah", flush=True)

    def step(f):
        for o, x, y, s in P:
            a, b, m = tempat(x, y, s, f)
            o.location, o.rotation_euler.z = (a, b, .07 * ss(b, FRONT + .2, FRONT + .8)), math.pi - math.atan(m)
    return step


def papers():
    """Kertas foto terbang melewati kamera lalu masuk ke gedung."""
    files, P = sorted(glob.glob(ROOT + "/assets/photos/*.jpg")), []
    for i in range(46):
        img = bpy.data.images.load(rnd.choice(files), check_existing=True)
        h = rnd.uniform(.16, .28)
        w, U = h * img.size[0] / img.size[1], 8
        me = bpy.data.meshes.new("kertas")
        me.from_pydata([((a / U - .5) * w, .10 * h * math.sin(a / U * 5 + i), (b / 4 - .5) * h) for b in range(5) for a in range(U + 1)], [],
                       [(b * (U + 1) + a, b * (U + 1) + a + 1, (b + 1) * (U + 1) + a + 1, (b + 1) * (U + 1) + a) for b in range(4) for a in range(U)])
        uv = me.uv_layers.new(name="uv")
        for q, l in zip(uv.data, me.loops):
            q.uv = (l.vertex_index % (U + 1) / U, l.vertex_index // (U + 1) / 4)
        m = bpy.data.materials.new("kertas")
        m.use_nodes = True
        t, b = m.node_tree.nodes.new("ShaderNodeTexImage"), m.node_tree.nodes["Principled BSDF"]
        t.image = img
        m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .22, .9
        me.materials.append(m)
        o = bpy.data.objects.new("kertas", me)
        bpy.context.collection.objects.link(o)
        o.rotation_mode = "QUATERNION"
        P.append((o, rnd.uniform(-5, 5), rnd.uniform(-52, -22), rnd.uniform(2.3, 6.0), rnd.uniform(.10, .17), V([rnd.gauss(0, 1) for _ in range(3)]).normalized(), rnd.uniform(.03, .08), rnd.uniform(0, 6)))

    def step(f):
        for o, x, y, z, s, ax, sp, ph in P:
            yy = y + s * f
            k = ss(yy, -30, -16)                    # tersedot ke tengah pintu
            o.location = (x * (1 - .72 * k) + .3 * math.sin(f * .05 + ph), yy, z * (1 - k) + 2.0 * k + .22 * math.sin(f * .07 + ph * 2))
            o.rotation_quaternion = Matrix.Rotation(ph + sp * f, 3, ax).to_quaternion()
    return step


def main():
    dst, width, samples, step = v[1], *(int(x) for x in v[2:5])
    q0, q1 = (int(v[5]), int(v[6])) if len(v) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    import venue3d as VN
    VN.crowd = lambda *a, **k: (lambda f: None)
    import assets as A, forest, kertas
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 130
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 2, 6
    kertas.gpu(s, samples)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 95
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .4
    VN.BEAT = 1e9                                   # tidak ada lampu yang berkedip mengikuti ketukan di adegan ini
    old, _ = VN.build_hall(ROOT)
    kam = s.camera
    stage = aula(VN, A)
    s.camera = kam
    import nyata
    import penonton
    nyata.langit(ROOT, V((-.5, -.6, .5)), .085, .16, (.62, .60, 1))      # awan memantulkan cahaya kota
    for o in bpy.data.objects:                      # huruf gedung dibuat lebih menonjol
        if o.type == "FONT" and not o.parent:
            o.location.z += .25
            o.data.size = 1.6
    cam = s.camera
    lobby(A, VN)
    city()
    wet = bpy.data.materials["road"].node_tree.nodes["Principled BSDF"]
    for l in list(wet.inputs["Roughness"].links):
        bpy.data.materials["road"].node_tree.links.remove(l)
    n, k = bpy.data.materials["road"].node_tree.nodes, bpy.data.materials["road"].node_tree.links
    c, t, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")      # genangan tidak merata setelah hujan
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .55, 5
    for a, b in (("From Min", .42), ("From Max", .60), ("To Min", .08), ("To Max", .44)):
        r.inputs[a].default_value = b
    k.new(c.outputs["Object"], t.inputs["Vector"])
    k.new(t.outputs[0], r.inputs["Value"])
    k.new(r.outputs[0], wet.inputs["Roughness"])
    mp = n.new("ShaderNodeMapping")                       # butiran aspal dari foto
    mp.inputs["Scale"].default_value = (.35,) * 3
    k.new(c.outputs["Object"], mp.inputs[0])
    A_ = {}
    for q in ("diff", "nor"):
        A_[q] = n.new("ShaderNodeTexImage")
        A_[q].image = bpy.data.images.load(f"{ROOT}/v5/dl/nyata/asphalt_02/{q}.jpg", check_existing=True)
        A_[q].projection, A_[q].projection_blend = "BOX", .2
        k.new(mp.outputs[0], A_[q].inputs[0])
    A_["nor"].image.colorspace_settings.name = "Non-Color"
    hs, nm = n.new("ShaderNodeHueSaturation"), n.new("ShaderNodeNormalMap")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value, nm.inputs["Strength"].default_value = .6, .28, .45
    k.new(A_["diff"].outputs[0], hs.inputs["Color"])
    k.new(A_["nor"].outputs[0], nm.inputs["Color"])
    k.new(hs.outputs[0], wet.inputs["Base Color"])
    k.new(nm.outputs[0], wet.inputs["Normal"])
    steps = [flags(A, VN), visitors(), stage]
    penonton.rambut()
    penonton.baju(ROOT)
    penonton.ringan()
    for x, y, e in ((-5.5, -47, 620), (5.5, -42, 620), (-5.5, -36, 620), (5.5, -31, 620), (-5.0, -25, 520)):      # isi lembut supaya pengunjung terbaca, bukan siluet
        A.light("AREA", (x, y, 4.6), (0, y + 3, .8), (.55, .68, 1), e, 3).data.volume_factor = 0
    rim = A.light("AREA", (0, FRONT - 1.2, 3.4), (0, -34, 1), (1, .74, .46), 420, 5)
    rim.data.volume_factor = .1

    isi = A.light("AREA", (0, -40, 3), (0, -30, 1), (.80, .84, 1), 150, 2.6)      # isi lembut dari belakang kamera: punggung pengunjung terbaca
    isi.data.volume_factor, isi.data.specular_factor = 0, .1

    fasad = []
    old(0)
    lampu = [o for o in bpy.data.objects if o.type == "LIGHT"]
    e0 = {o: o.data.energy for o in lampu}
    old(3)
    for i, o in enumerate(lampu):                     # yang berubah antara dua saat ini adalah lampu ketukan
        if abs(o.data.energy - e0[o]) > 1e-3:
            fasad.append((o, 8800., i * .9))
    muka = bpy.data.collections.new("muka gedung")   # lampu sorot hanya mengenai gedung, bukan pengunjung yang lewat di depannya
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT") and not o.parent and o.name.split(".")[0] in ("skin", "rib", "core", "txt", "col"):
            muka.objects.link(o)
    for o, *_ in fasad:
        o.light_linking.receiver_collection = muka
    print("LAMPU GEDUNG", len(fasad), "bagian gedung", len(muka.objects), flush=True)

    def frame(f):
        old(f)
        for g in steps:
            g(f)
        for o, dasar, ph in fasad:                    # lampu gedung bernapas pelan, tidak berkedip mengikuti ketukan
            o.data.energy = dasar * (1 + .10 * math.sin(f * .035 + ph))
        u = f / (N - 1)
        cam.location = kamera(f)
        isi.location = cam.location + V((0, -1.2, 1.15))
        isi.rotation_euler = V((0, 6, -1.1)).to_track_quat("-Z", "Y").to_euler()
        hi = V((0, FRONT, 6.4)).lerp(V((0, 6, 2.55)), ss(u, .20, .88))
        cam.rotation_euler = (hi - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 24 + 2 * ss(u, .3, 1)
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = max(4, (V((0, UJUNG, 2)) - cam.location).length * .8), 11.
    k = time.time()
    for x in kertas.urut(s, dst, q0, q1, step):
        kertas.ke(s, x + 1)
        kertas.buram(s, frame, x, x + 1, tuple(o for o in bpy.data.objects if o.name.startswith("pengunjung")))
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")


main()
