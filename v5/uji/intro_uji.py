"""Intro versi 5: kamera terbang di antara puncak gunung dan kabut, lalu turun ke gapura reruntuhan di depan bulan.

Pakai: blender -b v5/colab/tokoh.blend --python v5/scripts/intro.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
"""
import math
import os
import random
import sys
import time

sys.path.insert(0, 'C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts')
import bpy
from mathutils import Vector as V

import kertas as K
import reruntuhan as RU

N = 84
Y0, Y1 = 0., -44.          # pelataran; gapura ada di Y0 - 5.2


def ridge(length, height, color, seed, loc, yaw):
    """Punggung gunung di samping jalur kamera."""
    o = RU.mountains(0, length, height, color, seed, -4)
    o.location, o.rotation_euler.z = loc, yaw
    return o


def mist(y, z, w, h, power, seed):
    """Selembar kabut: tepinya hilang perlahan, bentuknya dari derau, jadi kaki gunung melebur."""
    m = bpy.data.materials.new("lapis kabut")
    m.surface_render_method = "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    c, mp, t, r, s, g, a, b, e, tr, mx, out = (n.new("ShaderNode" + k) for k in (
        "TexCoord", "Mapping", "TexNoise", "MapRange", "SeparateXYZ", "ValToRGB", "Math", "Math", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    mp.inputs["Scale"].default_value, mp.inputs["Location"].default_value = (w / 26, 1, h / 9), (seed * 3.7, 0, seed)
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.5, 6, .5
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .32, .66
    k = g.color_ramp.elements
    k[0].position, k[0].color, k[1].position, k[1].color = 0, (0, 0, 0, 1), 1, (0, 0, 0, 1)
    k.new(.28).color = (1, 1, 1, 1)
    k.new(.45).color = (.7, .7, .7, 1)
    a.operation = b.operation = "MULTIPLY"
    b.inputs[1].default_value = power
    e.inputs[0].default_value, e.inputs[1].default_value = (.16, .27, .50, 1), .62
    l.new(c.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], t.inputs["Vector"])
    l.new(t.outputs[0], r.inputs["Value"])
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], g.inputs[0])
    l.new(r.outputs[0], a.inputs[0])
    l.new(g.outputs[0], a.inputs[1])
    l.new(a.outputs[0], b.inputs[0])
    l.new(b.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(e.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("lapis kabut")
    me.from_pydata([(-w / 2, y, z), (w / 2, y, z), (w / 2, y, z + h), (-w / 2, y, z + h)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = K.link(bpy.data.objects.new("lapis kabut", me))
    o.visible_shadow = False
    return o


def pines(root):
    """Pinus asli Poly Haven di lereng dan di antara bangunan."""
    sys.path[:0] = [os.path.join(root, "v3", "scripts"), os.path.join(root, "blender")]
    import forest
    src = [o for o in forest.fetch(root, "pine_tree_01", ("pine_tree_01_a_LOD1", "pine_tree_01_b_LOD1", "pine_tree_01_c_LOD1"))[0] if o.type == "MESH"]
    r = random.Random(12)
    spots = [(-15, -8), (-17, -20), (16.5, -14), (18, -26), (-14.5, 4), (15, 5), (-21, -2), (22, -6), (-19, -33), (20, -36), (-25, -14), (26, -18), (-23, 10), (21, 13), (-12.5, 12), (13.5, 15), (-28, 2), (29, 4)]
    for x, y in spots:
        o = K.link(bpy.data.objects.new("pinus", r.choice(src).data))
        z = max(0, abs(x) - 11) * .10
        k = r.uniform(.45, .85)
        o.location, o.scale, o.rotation_euler = (x + r.uniform(-1, 1), y, z - .2), (k,) * 3, (r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(0, 6))
    print("PINUS", [(o.name, [round(v, 1) for v in o.dimensions]) for o in src])


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step = a[0], a[1], *(int(x) for x in a[2:5])
    q0, q1 = (int(a[5]), int(a[6])) if len(a) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    s = K.setup(width, samples)
    s.eevee.volumetric_end = 170
    s.view_settings.exposure = .55
    RU.world(root, Y0, Y1)
    for o in [o for o in bpy.data.objects if o.name.startswith(("bulan", "pendar bulan"))]:
        bpy.data.objects.remove(o)
    import nyata
    nyata.bulan(root, (-420, -1900, 520), 95, (0, 40, 10))
    RU.fog((0, 46, 5), (170, 92, 17), .014, (.62, .76, 1), -1, 8)      # lautan kabut di antara gunung

    pines(root)
    sheets = [mist(*k) for k in ((58, -3, 150, 11, .55, 1), (40, -3, 140, 9, .60, 2), (24, -2.5, 130, 6, .50, 3), (9, -2, 90, 3.6, .38, 4),
                                 (Y1 - 20, -4, 220, 13, .80, 5), (Y1 - 38, -4, 260, 19, .75, 6), (Y1 - 60, -4, 320, 26, .65, 7), (Y1 - 88, -4, 380, 32, .55, 8))]
    # burung melintas di depan bulan memberi ukuran
    r = random.Random(3)
    ink = RU.plain("burung", (.004, .006, .014), 1.)
    birds = []
    for i in range(9):
        w = r.uniform(.30, .45)
        me = bpy.data.meshes.new("burung")
        me.from_pydata([(0, -.18, 0), (0, .22, 0), (w, .02, .02), (w * 2.1, .16, 0), (-w, .02, .02), (-w * 2.1, .16, 0)], [], [(0, 2, 1), (2, 3, 1), (0, 1, 4), (4, 1, 5)])
        me.materials.append(ink)
        o = K.link(bpy.data.objects.new("burung", me))
        o.shape_key_add(name="Basis")
        k = o.shape_key_add(name="kepak")
        k.slider_min = -1
        for j, z in ((2, .20), (3, .55), (4, .20), (5, .55)):
            k.data[j].co.z += z * w * 2
        birds.append((o, V((-9 + (i % 5) * 1.7 + r.uniform(-.5, .5), -4 - (i // 5) * 2.4 + r.uniform(-1, 1), 15.5 + r.uniform(-1.2, 1.2))), r.uniform(0, 6)))

    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat
    s.camera = cam
    cam.rotation_mode, cam.data.lens = "QUATERNION", 30
    # titik kunci kamera dan sasaran, disambung kurva mulus
    P = [V((5., 74, 21)), V((1.5, 46, 15.5)), V((-1.2, 22, 7.2)), V((.35, 5.5, 1.75))]
    T = [V((-6, -60, 17)), V((-5, -60, 14)), V((-2.5, -50, 8.5)), V((-.6, -50, 5.4))]

    def curve(k, u):
        """Bezier kubik: berangkat cepat, mendarat pelan."""
        return (1 - u) ** 3 * k[0] + 3 * (1 - u) ** 2 * u * k[1] + 3 * (1 - u) * u * u * k[2] + u ** 3 * k[3]
    last = None
    for q in range(-1, N + 2):
        x = min(1, max(0, q / (N - 1)))
        u = 1 - (1 - x) ** 1.9
        p, t = curve(P, u), curve(T, u)
        k = (t - p).to_track_quat("-Z", "Y")
        if last and last.dot(k) < 0:
            k.negate()
        last = k.copy()
        cam.location, cam.rotation_quaternion = p, k
        cam.keyframe_insert("location", frame=q + 10)
        cam.keyframe_insert("rotation_quaternion", frame=q + 10)
        for i, o in enumerate(sheets):
            o.location.x = (.05 if i % 2 else -.04) * q
            o.keyframe_insert("location", frame=q + 10)
        for o, c, ph in birds:
            o.location = c + V((.075 * q, -.05 * q, .25 * math.sin(q * .07 + ph)))
            o.rotation_euler.z = -math.pi / 2 - .5
            o.keyframe_insert("location", frame=q + 10)
            b = o.data.shape_keys.key_blocks["kepak"]
            b.value = math.sin(q * .62 + ph)
            b.keyframe_insert("value", frame=q + 10)
    if os.environ.get("TANPA"):
        for o in list(bpy.data.objects):
            m = o.data.materials[0].name if o.type == "MESH" and o.data.materials and o.data.materials[0] else ""
            y = o.matrix_world.translation.y
            if (os.environ["TANPA"] == "lapis" and "lapis kabut" in o.name) or (os.environ["TANPA"] == "volume" and m.startswith("kabut") and y > 20) or (os.environ["TANPA"] == "pendar" and "pendar" in o.name):
                print("TANPA", o.name, m); o.hide_render = True
    k = time.time()
    for q in K.urut(s, dst, q0, q1, step):
        K.ke(s, q + 10)
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


main()
