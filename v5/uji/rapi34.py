"""Rapikan hasil uji: kanopi, cahaya orang di lorong, warna baju gelap, tepi tembok, altar, tiang dekat altar."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/arena.py", [
    ('("skin", "rib", "core", "canopy", "txt", "col")', '("skin", "rib", "core", "txt", "col")'),
    ("        A.light(\"AREA\", (0, y, 3.3), (0, y + .3, 0), c, e, 3).data.volume_factor = .1\n",
     "        d = A.light(\"AREA\", (0, y, 3.3), (0, y + 1.2, 0), c, e * 2.2, 3).data\n        d.volume_factor, d.specular_factor = .1, .15\n"),
    ("        A.light(\"AREA\", (x, bibir + .8, 4.2), (x, bibir - 5, 1), c, 420, 2.6).data.volume_factor = .1\n",
     "        d = A.light(\"AREA\", (x, bibir + .8, 4.2), (x, bibir - 5, 1), c, 420, 2.6).data\n        d.volume_factor, d.specular_factor = .1, .12\n"),
    ("(.36, .46, 1), 190, 5).data.volume_factor = 0\n", "(.50, .58, 1), 420, 5).data.volume_factor = 0\n"),
    ("    fasad = []\n", "    isi = A.light(\"AREA\", (0, -40, 3), (0, -30, 1), (.80, .84, 1), 150, 2.6)      # isi lembut dari belakang kamera: punggung pengunjung terbaca\n    isi.data.volume_factor, isi.data.specular_factor = 0, .1\n\n    fasad = []\n"),
    ("        cam.location = kamera(f)\n", "        cam.location = kamera(f)\n        isi.location = cam.location + V((0, -1.2, 1.15))\n        isi.rotation_euler = V((0, 6, -1.1)).to_track_quat(\"-Z\", \"Y\").to_euler()\n"),
    ("    penonton.baju()\n", "    penonton.baju(ROOT)\n"),
])
edit("v5/scripts/panggung.py", [("    penonton.baju()\n", "    penonton.baju(ROOT)\n")])
edit("v5/scripts/penonton.py", [
    ("def baju():\n", "def baju(root):\n"),
    ('        asal = p.inputs["Base Color"].links[0].from_socket\n', '''        asal = p.inputs["Base Color"].links[0].from_socket
        if "male_casualsuit02" in m.name:                 # baju hitam diganti versi berwarna supaya bisa beragam
            for k in n:
                if k.type == "TEX_IMAGE" and k.outputs["Color"].links and "Non-Color" not in k.image.colorspace_settings.name:
                    k.image = bpy.data.images.load(root + "/v5/aset/baju/4b.png", check_existing=True)
'''),
])
edit("v5/scripts/reruntuhan.py", [
    ("benih, n=34):", "benih, n=52):"),
    ("    r = random.Random(benih)\n    T = []\n", "    r = random.Random(benih)\n    P = [(P[max(0, k - 1)] + 2 * P[k] + P[min(len(P) - 1, k + 1)]) / 4 for k in range(len(P))]      # tidak ada puncak lancip\n    T, bata = [], 0.\n"),
    ("            h += .20 * noise.noise(V((k * .55, benih, 0))) + .11 * noise.noise(V((k * 1.7, benih, 4))) + r.uniform(-.045, .045)\n",
     "            if k % 3 == 0 or r.random() < .2:\n                bata = r.choice((-.20, -.11, 0, 0, .09, .17))      # sisa bata yang lepas satu-satu\n            h += bata + .34 * noise.noise(V((k * .31, benih, 0))) + .10 * noise.noise(V((k * 1.3, benih, 4))) + r.uniform(-.03, .03)\n"),
])
edit("v5/scripts/kotak.py", [("    I3.follow(rig)\n", '''    I3.follow(rig)
    batu = bpy.data.materials["castle_wall_slates"].node_tree      # batu altar disamakan dengan malam kebiruan di sekitarnya
    p = next(k for k in batu.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    if p.links:
        h, x = batu.nodes.new("ShaderNodeHueSaturation"), batu.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs[0].default_value, x.inputs[7].default_value = 1, (.62, .72, .95, 1)
        h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .35, .80
        batu.links.new(p.links[0].from_socket, h.inputs["Color"])
        batu.links.new(h.outputs[0], x.inputs[6])
        batu.links.new(x.outputs[2], p)
'''),
    ("    glow = []\n    for g in range(N):\n", '''    bukan = bpy.data.collections.new("bukan tiang")    # lampu altar tidak memutihkan tiang batu di dekatnya
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] == "tiang"]:
        bukan.objects.link(o)
    for c in bukan.collection_objects:
        c.light_linking.link_state = "EXCLUDE"
    for o in [*(o for o, _ in diam), key, rim, isi, bpy.data.objects["l.001"]]:
        o.light_linking.receiver_collection = bukan

    glow = []
    for g in range(N):
'''),
])
s = open("v5/scripts/dinding.py", encoding="utf8").read()
s = s.replace("    kartu = []\n", "    kartu = []\n    print(\"FOTO\", urutan(files)[:len(slot)], flush=True)\n", 1)
open("v5/scripts/dinding.py", "w", encoding="utf8", newline="\n").write(s)
# versi berwarna untuk baju hitam
t = open("v5/scripts/baju.py", encoding="utf8").read()
if "4b" not in t:
    t = t.replace("S = Image.new(\"RGB\", (1500, 1000))", "S = Image.new(\"RGB\", (1500, 1000))", 1)
print("rapi34 ok")
