"""Alat bersama untuk orang di arena dan stage: rambut gelap, warna baju beragam, dan putaran gerak yang tersambung."""
import bpy

LONG = 144          # panjang satu putaran gerak penonton di orang.blend


def rambut():
    """Rambut hitam tetap hitam di bawah lampu hangat."""
    for m in bpy.data.materials:
        if m.name.startswith("helai"):
            for k in m.node_tree.nodes:
                if k.type == "VECT_MATH":
                    k.inputs[0].default_value = [x * .30 for x in k.inputs[0].default_value]
                elif k.type == "BSDF_PRINCIPLED":
                    k.inputs["Specular IOR Level"].default_value = .10
        elif any(x in m.name for x in ("short0", "long0", "bob0", "ponytail0")):
            for k in m.node_tree.nodes:
                if k.type == "HUE_SAT":
                    k.inputs["Value"].default_value = .14


def ringan():
    """Helai rambut, mata, dan alis tidak menghitung bayangan sendiri; kepala dan topi rambut di bawahnya tetap berbayang. Render hampir dua kali lebih cepat."""
    n = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and any(k in o.name for k in ("helai", "high-poly", "eyebrow")):
            o.visible_shadow = False
            n += 1
    print("RINGAN", n, "mesh halus tanpa bayangan", flush=True)


def baju(root):
    """Tiap orang mendapat rona, kepekatan, dan terang baju sendiri, supaya model yang sama tidak tampak kembar."""
    jumlah = 0
    for m in bpy.data.materials:
        if "casualsuit" not in m.name or not m.node_tree or m.get("beragam"):
            continue
        n, l = m.node_tree.nodes, m.node_tree.links
        p = next((k for k in n if k.type == "BSDF_PRINCIPLED"), None)
        if not p or not p.inputs["Base Color"].links:
            continue
        asal = p.inputs["Base Color"].links[0].from_socket
        if "male_casualsuit02" in m.name:                 # baju hitam diganti versi berwarna supaya bisa beragam
            for k in n:
                if k.type == "TEX_IMAGE" and k.outputs["Color"].links and "Non-Color" not in k.image.colorspace_settings.name:
                    k.image = bpy.data.images.load(root + "/v5/aset/baju/4b.png", check_existing=True)
        o, w, s, h = (n.new("ShaderNode" + k) for k in ("ObjectInfo", "TexWhiteNoise", "SeparateColor", "HueSaturation"))
        w.noise_dimensions = "1D"
        l.new(o.outputs["Random"], w.inputs["W"])
        l.new(w.outputs["Color"], s.inputs[0])
        for i, (slot, a, b) in enumerate((("Hue", .40, .60), ("Saturation", .45, 1.15), ("Value", .50, 1.30))):
            r = n.new("ShaderNodeMapRange")
            r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = a, b
            l.new(s.outputs[i], r.inputs["Value"])
            l.new(r.outputs[0], h.inputs[slot])
        l.new(asal, h.inputs["Color"])
        l.new(h.outputs[0], p.inputs["Base Color"])
        m["beragam"] = 1
        jumlah += 1
    print("BAJU beragam", jumlah, flush=True)


def haluskan(F, path, lebar=7, sigma=2.2):
    """Ratakan sentakan kecil di sekitar sambungan putaran; gerak di luar beberapa frame itu tidak berubah."""
    import numpy as np
    x = np.arange(1, LONG + 1)
    A = np.array([[fc.evaluate(f) for f in x] for fc in F])
    tanda = -1 if path.endswith("rotation_quaternion") and A[:, 0] @ A[:, -1] < 0 else 1
    r = int(3 * sigma)
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    B = np.concatenate([tanda * A[:, -r:], A, tanda * A[:, :r]], 1)
    B = np.stack([np.convolve(b, w / w.sum(), "valid") for b in B])
    k = np.clip(1 - np.minimum(x - 1, LONG + 1 - x) / lebar, 0, 1)
    k = k * k * (3 - 2 * k)
    A = A * (1 - k) + B * k
    if path.endswith("rotation_quaternion"):
        A /= np.maximum(1e-9, np.linalg.norm(A, axis=0))
    for fc, a in zip(F, A):
        for f in np.flatnonzero(k > 0):
            fc.keyframe_points.insert(int(x[f]), float(a[f]), options={"REPLACE", "FAST"})
        fc.update()


def sambung(cols, ulang=False):
    """Frame LONG + 1 disamakan dengan frame 1. ulang = putaran diulang terus untuk adegan yang lebih panjang."""
    sudah = set()
    for c in cols:
        for o in c.objects:
            a = o.animation_data and o.animation_data.action
            if not a or a.name in sudah:
                continue
            sudah.add(a.name)
            for layer in a.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        G = {}
                        for fc in bag.fcurves:
                            G.setdefault(fc.data_path, []).append(fc)
                        for path, F in G.items():
                            haluskan(F, path)
                            awal, akhir = ([fc.evaluate(x) for fc in F] for x in (1, LONG))
                            tanda = -1 if path.endswith("rotation_quaternion") and sum(p * q for p, q in zip(awal, akhir)) < 0 else 1
                            for fc, x in zip(F, awal):
                                fc.keyframe_points.insert(LONG + 1, tanda * x)
                                if ulang and tanda == 1:
                                    fc.modifiers.new("CYCLES")
                                fc.update()
    print("PUTARAN disambung", len(sudah), flush=True)
