"""Bahan nyata untuk reruntuhan: langit foto, bulan NASA, pegunungan dari data elevasi, serta batu dan tanaman hasil pindai.

Dipanggil dari reruntuhan.world(). Asetnya diunduh oleh ambil_aset.py dan ambil_gunung.py.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise

DL = "/v5/dl/nyata/"
KABUT = (.030, .056, .118)          # warna udara malam di kejauhan


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def langit(root, arah, terang=.30, isi=.11, warna=(.36, .58, 1)):
    """Langit berawan dari foto malam bulan purnama. arah = vektor menuju bulan; cahaya awan diputar ke sana."""
    w = bpy.context.scene.world
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    c, mp, t, hs, mx, lp, st, bg, out = (n.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexEnvironment", "HueSaturation", "Mix", "LightPath", "MapRange", "Background", "OutputWorld"))
    t.image = bpy.data.images.load(root + DL + "kloppenheim_07_puresky/kloppenheim_07_puresky.hdr", check_existing=True)
    u = 2 * math.pi * (.612 - .5)                                      # letak bulan pada foto
    asal = math.atan2(math.sin(u), -math.cos(u))
    mp.inputs["Rotation"].default_value = (0, 0, asal - math.atan2(arah[1], arah[0]))
    hs.inputs["Saturation"].default_value = .55
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value, mx.inputs[7].default_value = 1, (*warna, 1)
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = isi, terang
    l.new(c.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], t.inputs[0])
    l.new(t.outputs[0], hs.inputs["Color"])
    l.new(hs.outputs[0], mx.inputs[6])
    l.new(mx.outputs[2], bg.inputs[0])
    l.new(lp.outputs["Is Camera Ray"], st.inputs["Value"])
    l.new(st.outputs[0], bg.inputs[1])
    l.new(bg.outputs[0], out.inputs[0])


def piringan_bulan(root):
    """Sisi bulan yang menghadap bumi, dari peta LRO NASA, sebagai gambar bulat beralfa."""
    f = root + DL + "bulan/piringan.png"
    if os.path.exists(f):
        return f
    src = bpy.data.images.load(root + DL + "bulan/bulan.jpg")
    w, h = src.size
    p = np.array(src.pixels[:], "f4").reshape(h, w, 4)
    N = 1024
    y, x = (np.mgrid[0:N, 0:N] + .5) / N * 2 - 1
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    lon, lat = np.arctan2(x, np.maximum(z, 1e-4)), np.arcsin(np.clip(y, -1, 1))
    fu, fv = (lon / (2 * np.pi) + .5) * w - .5, (lat / np.pi + .5) * h - .5
    a, b = np.floor(fu).astype(int), np.floor(fv).astype(int)
    ku, kv = (fu - a)[..., None], (fv - b)[..., None]
    g = lambda i, j: p[np.clip(j, 0, h - 1), i % w, :3]
    c = (g(a, b) * (1 - ku) + g(a + 1, b) * ku) * (1 - kv) + (g(a, b + 1) * (1 - ku) + g(a + 1, b + 1) * ku) * kv
    m = c[r2 < .9].mean()
    c = np.clip(.60 + (c - m) * 1.9, .05, 1) * (.86 + .14 * z[..., None])
    alfa = np.clip((1 - np.sqrt(r2)) * N / 5, 0, 1)
    im = bpy.data.images.new("piringan", N, N, alpha=True)
    im.pixels.foreach_set(np.dstack([c, alfa]).astype("f4").ravel())
    im.filepath_raw, im.file_format = f, "PNG"
    im.save()
    return f


def bulan(root, loc, r, ke, kuat=3.2):
    """Bulan purnama dengan kawah asli, menghadap titik ke, ditambah pendar tipis di sekelilingnya."""
    q = (V(ke) - V(loc)).to_track_quat("Z", "Y").to_euler()
    for nama, besar, mundur in (("pendar bulan", 5.5, 1.), ("bulan", 1., 0.)):
        m = bpy.data.materials.new(nama)
        m.surface_render_method = "BLENDED"
        n, l = m.node_tree.nodes, m.node_tree.links
        n.clear()
        e, tr, mx, out = (n.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
        l.new(tr.outputs[0], mx.inputs[1])
        l.new(e.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs[0])
        me = bpy.data.meshes.new(nama)
        s = r * besar
        me.from_pydata([(-s, -s, -mundur), (s, -s, -mundur), (s, s, -mundur), (-s, s, -mundur)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="uv")
        for k, x in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            k.uv = x
        if nama == "bulan":
            t = n.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(piringan_bulan(root), check_existing=True)
            x = n.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value, x.inputs[7].default_value = 1, (.93, .97, 1, 1)
            l.new(t.outputs[0], x.inputs[6])
            l.new(x.outputs[2], e.inputs[0])
            l.new(t.outputs["Alpha"], mx.inputs[0])
            e.inputs[1].default_value = kuat
        else:
            c, d, g, k = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
            d.operation, k.operation = "LENGTH", "POWER"
            g.inputs["From Min"].default_value, g.inputs["From Max"].default_value = s, r * .8
            g.inputs["To Max"].default_value, k.inputs[1].default_value = .55, 3.
            e.inputs[0].default_value, e.inputs[1].default_value = (.50, .68, 1, 1), .8
            l.new(c.outputs["Object"], d.inputs[0])
            l.new(d.outputs["Value"], g.inputs["Value"])
            l.new(g.outputs[0], k.inputs[0])
            l.new(k.outputs[0], mx.inputs[0])
        me.materials.append(m)
        o = link(bpy.data.objects.new(nama, me))
        o.location, o.rotation_euler, o.visible_shadow = loc, q, False


def gunung(root, pusat, arah_bulan, skala=.24, kosong=84., n=318, tegak=1.6):
    """Pegunungan karst Yangshuo dari data elevasi, mengelilingi pelataran. Lembah datar disisakan di tengah."""
    H = np.load(root + DL + "gunung/tinggi.npy")
    cy, cx = 706, 690                                    # titik di lembah, dikelilingi menara karst
    P = H[cy - n:cy + n, cx - n:cx + n] if cy + n <= 1024 and cx + n <= 1024 else H[1024 - 2 * n:, 1024 - 2 * n:]
    P = np.maximum(P - np.percentile(P, 12), 0)
    m = P.shape[0]
    d = 17.3 * skala
    g = (np.arange(m) - m / 2) * d
    X, Y = np.meshgrid(g, -g)
    R = np.hypot(X, Y)
    k = np.clip((R - kosong) / 95, 0, 1)
    k = k * k * (3 - 2 * k)
    Z = P * skala * tegak * k
    r = np.random.default_rng(4)
    for u, a in ((2, .9), (4, 1.5), (9, 2.2)):           # tekstur tebing yang terlalu halus untuk data 17 meter
        q = r.normal(size=(m // u + 2, m // u + 2))
        i = np.arange(m) / u
        a0, f = i.astype(int), (i % 1)
        f = f * f * (3 - 2 * f)
        b = q[a0][:, a0] * (1 - f)[None] + q[a0][:, a0 + 1] * f[None]
        b2 = q[a0 + 1][:, a0] * (1 - f)[None] + q[a0 + 1][:, a0 + 1] * f[None]
        Z += (b * (1 - f)[:, None] + b2 * f[:, None]) * a * np.clip(Z / 14, 0, 1)
    # puncak dibatasi menurut sudut pandang dari pelataran, dan paling rendah di arah bulan supaya bulan tidak tertutup
    beda = np.abs(np.angle(np.exp(1j * (np.arctan2(Y, X) - math.atan2(arah_bulan[1], arah_bulan[0])))))
    batas = np.radians(8 + 11 * np.clip((beda - .25) / .6, 0, 1))
    puncak = np.maximum(R, 1) * np.tan(batas)
    Z = Z / (1 + (np.maximum(Z, 0) / puncak) ** 4) ** .25
    co = np.dstack([X + pusat[0], Y + pusat[1], Z - 3.2]).reshape(-1, 3)
    i = np.arange((m - 1) * m).reshape(m - 1, m)[:, :-1]
    F = np.stack([i, i + m, i + m + 1, i + 1], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("gunung")
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype("f4").ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel().astype("i4"))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype="i4"))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    me.validate()
    mt = bpy.data.materials.new("gunung")
    nt, l = mt.node_tree.nodes, mt.node_tree.links
    b, out = nt["Principled BSDF"], nt["Material Output"]
    geo, sep, lereng, der, der2, warna, gelap, bump, cam, udara, kab, mix = (nt.new("ShaderNode" + k) for k in (
        "NewGeometry", "SeparateXYZ", "MapRange", "TexNoise", "TexNoise", "Mix", "Mix", "Bump", "CameraData", "MapRange", "Emission", "MixShader"))
    der.inputs["Scale"].default_value, der.inputs["Detail"].default_value = .16, 10
    mp, foto, tajuk, campur = (nt.new("ShaderNode" + k) for k in ("Mapping", "TexImage", "TexVoronoi", "Mix"))
    foto.image, foto.projection, foto.projection_blend = bpy.data.images.load(root + "/v5/dl/marble_cliff_03/diff.jpg", check_existing=True), "BOX", .3
    mp.inputs["Scale"].default_value = (.045,) * 3
    tajuk.inputs["Scale"].default_value, tajuk.inputs["Randomness"].default_value = .55, 1.
    campur.data_type, campur.blend_type, campur.inputs[0].default_value, campur.inputs[7].default_value = "RGBA", "MULTIPLY", 1., (.22, .27, .36, 1)
    l.new(geo.outputs["Position"], mp.inputs[0])
    l.new(mp.outputs[0], foto.inputs[0])
    l.new(foto.outputs[0], campur.inputs[6])
    l.new(campur.outputs[2], warna.inputs[6])
    l.new(geo.outputs["Position"], tajuk.inputs["Vector"])
    der2.inputs["Scale"].default_value, der2.inputs["Detail"].default_value = .9, 8
    lereng.inputs["From Min"].default_value, lereng.inputs["From Max"].default_value = .42, .66
    warna.data_type = gelap.data_type = "RGBA"
    warna.inputs[6].default_value, warna.inputs[7].default_value = (.12, .14, .18, 1), (.012, .022, .020, 1)      # batu di lereng curam, hutan di lereng landai
    gelap.blend_type, gelap.inputs[0].default_value = "MULTIPLY", .85
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .9, 1.6
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .15
    l.new(geo.outputs["Position"], der.inputs["Vector"])
    l.new(geo.outputs["Position"], der2.inputs["Vector"])
    l.new(geo.outputs["Normal"], sep.inputs[0])
    l.new(sep.outputs["Z"], lereng.inputs["Value"])
    l.new(lereng.outputs[0], warna.inputs[0])
    l.new(warna.outputs[2], gelap.inputs[6])
    l.new(der.outputs[0], gelap.inputs[7])
    l.new(gelap.outputs[2], b.inputs["Base Color"])
    tinggi = nt.new("ShaderNodeMix")                       # tebing: retakan batu; lereng landai: tajuk pohon membulat
    tinggi.data_type = "FLOAT"
    l.new(lereng.outputs[0], tinggi.inputs[0])
    l.new(der2.outputs[0], tinggi.inputs[2])
    balik = nt.new("ShaderNodeMath")
    balik.operation, balik.inputs[0].default_value = "SUBTRACT", 1.
    l.new(tajuk.outputs["Distance"], balik.inputs[1])
    l.new(balik.outputs[0], tinggi.inputs[3])
    l.new(tinggi.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    udara.interpolation_type = "SMOOTHERSTEP"             # makin jauh makin menyatu dengan udara malam
    udara.inputs["From Min"].default_value, udara.inputs["From Max"].default_value, udara.inputs["To Max"].default_value = 18, 380, .90
    kab.inputs[0].default_value, kab.inputs[1].default_value = (*KABUT, 1), 1.
    l.new(cam.outputs["View Distance"], udara.inputs["Value"])
    l.new(udara.outputs[0], mix.inputs[0])
    l.new(b.outputs[0], mix.inputs[1])
    l.new(kab.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    me.materials.append(mt)
    pohon = lereng_malam(pindai(root, "shrub_04", "LOD2"))
    N = np.empty(len(co) * 3, "f4")
    me.vertices.foreach_get("normal", N)
    N, R = N.reshape(-1, 3), R.ravel()
    pilih = np.flatnonzero((R > kosong + 6) & (R < 230) & (N[:, 2] > .42) & (co[:, 2] > -2))
    pilih = r.choice(pilih, min(2400, len(pilih)), False, p=(1 / R[pilih] ** 2) / (1 / R[pilih] ** 2).sum())
    for j in pilih:
        x, y, z = co[j]
        taruh("pohon", pohon[int(r.integers(len(pohon)))], (x + r.uniform(-1.8, 1.8), y + r.uniform(-1.8, 1.8), z - .9), r.uniform(0, 6.3), float(r.uniform(11, 23))).visible_shadow = False
    return link(bpy.data.objects.new("gunung", me))


def lereng_malam(M):
    """Salinan semak untuk lereng jauh: gelap, dingin, dan larut ke udara malam seperti gunungnya."""
    M, salin = [q.copy() for q in M], {}
    for q in M:
        for i, m in enumerate(q.materials):
            if not m:
                continue
            if m.name not in salin:
                z = salin[m.name] = m.copy()
                n, l = z.node_tree.nodes, z.node_tree.links
                for h in n:
                    if h.type == "HUE_SAT":
                        h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .30, .30
                b = next((x for x in n if x.type == "BSDF_PRINCIPLED"), None)
                if b:                                         # pancaran warna kabut menurut jarak; sela daun tetap tembus karena alpha milik bahan yang sama
                    c, u = n.new("ShaderNodeCameraData"), n.new("ShaderNodeMapRange")
                    u.interpolation_type = "SMOOTHERSTEP"
                    u.inputs["From Min"].default_value, u.inputs["From Max"].default_value, u.inputs["To Max"].default_value = 18, 380, .90
                    l.new(c.outputs["View Distance"], u.inputs["Value"])
                    b.inputs["Emission Color"].default_value = (*KABUT, 1)
                    l.new(u.outputs[0], b.inputs["Emission Strength"])
            q.materials[i] = salin[m.name]
    return M


ASET = {}


def pindai(root, nama, tanda="", folder=None):
    """Mesh hasil pindai yang namanya memuat tanda. Dipakai bersama oleh semua salinannya."""
    k = (nama, tanda)
    if k not in ASET:
        f = f"{folder or root + DL}{nama}/{nama}.blend"
        with bpy.data.libraries.load(f) as (a, b):
            b.objects = [o for o in a.objects if tanda in o]
        ASET[k] = [o.data for o in b.objects if o.type == "MESH"]
        for o in b.objects:
            bpy.data.objects.remove(o)
        for me in ASET[k]:                                # warna siang dibuat sedikit lebih dingin dan gelap, basah oleh embun
            for m in me.materials:
                for n in m.node_tree.nodes if m else ():
                    if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].links and not m.get("malam"):
                        s = n.inputs["Base Color"].links[0].from_socket
                        h = m.node_tree.nodes.new("ShaderNodeHueSaturation")
                        h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .72, .62
                        m.node_tree.links.new(s, h.inputs["Color"])
                        m.node_tree.links.new(h.outputs[0], n.inputs["Base Color"])
                        m["malam"] = 1
    return ASET[k]


def taruh(nama, me, loc, yaw=0., k=1., miring=(0., 0.)):
    o = link(bpy.data.objects.new(nama, me))
    o.location, o.rotation_euler = loc, (miring[0], miring[1], yaw)
    o.scale = (k,) * 3 if isinstance(k, (int, float)) else k
    return o


def jalan(x):
    """0 di jalur hero (lantainya rata supaya telapak menapak), 1 di luar jalur."""
    k = min(1, max(0, (abs(x) - 1.3) / 1.2))
    return k * k * (3 - 2 * k)


def tinggi_lantai(x, y):
    """Sama dengan bentuk lantai di reruntuhan.world()."""
    return jalan(x) * .035 * noise.noise(V((x * .5, y * .5, 3))) - .035 + max(0, abs(x) - 11) * .10 * (1 + noise.noise(V((x * .2, y * .2, 0))))


def hiasi(root, y0, y1, jalur=1.9, seed=8):
    """Batu, puing, ranting, semak, rumput, dan tebing hasil pindai. Jalur hero di tengah tetap kosong."""
    r = random.Random(seed)
    batu, bongkah, kerikil = pindai(root, "rock_moss_set_02"), pindai(root, "namaqualand_boulders_01", "LOD2"), pindai(root, "namaqualand_stones_01", "LOD3")
    ranting, semak, gulma = pindai(root, "dry_branches_medium_01"), pindai(root, "shrub_04", "LOD2"), pindai(root, "weed_plant_02", "LOD2")
    rumput = pindai(root, "grass_medium_01", "LOD", root + "/v3/dl/polyhaven/") or pindai(root, "grass_medium_01", "", root + "/v3/dl/polyhaven/")
    tebing = [pindai(root, n, t)[0] for n, t in (("rock_face_01", ""), ("rock_face_02", ""), ("namaqualand_cliff_02", "LOD3"), ("mountainside", "LOD3"))]
    a, b = y1 - 14, y0 + 9

    def titik(x0, x1):
        x = r.choice((-1, 1)) * r.uniform(x0, x1)
        y = r.uniform(a, b)
        return x, y, tinggi_lantai(x, y)
    for i in range(26):
        x, y, z = titik(6.2, 17)
        taruh("batu", r.choice(batu), (x, y, z - .12), r.uniform(0, 6.3), r.uniform(.25, .75), (r.uniform(-.15, .15), r.uniform(-.15, .15)))
    for i in range(46):
        x, y, z = titik(jalur + .7, 12)
        taruh("bongkah", r.choice(bongkah), (x, y, z - .03), r.uniform(0, 6.3), r.uniform(.35, 1.1), (r.uniform(-.4, .4), r.uniform(-.4, .4)))
    for i in range(420):
        x, y, z = titik(jalur * .55 if i % 5 == 0 else jalur, 11)
        taruh("kerikil", r.choice(kerikil), (x, y, z), r.uniform(0, 6.3), r.uniform(.4, 1.5) if abs(x) > jalur else .35)
    for i in range(46):
        x, y, z = titik(jalur + .4, 11)
        taruh("ranting", r.choice(ranting), (x, y, z + .03), r.uniform(0, 6.3), r.uniform(.5, 1.2), (0, r.uniform(-.1, .1)))
    for i in range(300):                                  # tumbuhan berkelompok, bukan tersebar rata
        x, y, z = titik(jalur + .5, 16)
        if noise.noise(V((x * .33, y * .33, 7))) < .02 and abs(x) < 9:
            continue
        taruh("gulma", r.choice(gulma), (x, y, z), r.uniform(0, 6.3), r.uniform(1.2, 3.2))
        if i % 3 == 0:
            taruh("semak", r.choice(semak), (x + .3, y, z - .02), r.uniform(0, 6.3), r.uniform(1.4, 4.2))
    if rumput:
        for i in range(620):
            x, y, z = titik(jalur + .9, 19)
            if noise.noise(V((x * .28, y * .28, 2))) < .06 and abs(x) < 11:
                continue
            taruh("rumput", r.choice(rumput), (x, y, z - .01), r.uniform(0, 6.3), r.uniform(.5, 1.25))
    for sx in (-1, 1):                                    # tebing menutup tepi pelataran
        y, i = b + 6, 0
        while y > a - 14:
            me = tebing[(i + (sx > 0)) % 4]
            lebar = max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)
            k = r.uniform(9, 13) / lebar
            taruh("tebing", me, (sx * r.uniform(24, 28), y, r.uniform(-.8, .2)), -sx * math.pi / 2 + r.uniform(-.35, .35), (k, k, k * r.uniform(.75, 1.15)))
            y -= r.uniform(7, 9.5)
            i += 1
