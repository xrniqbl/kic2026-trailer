"""Perubahan film final: stage tanpa cincin, lereng malam, papan gapura, waktu film dengan rangkaian Garuda, lagu utuh, dan antrean render."""
import os

os.chdir("C:/Users/Iqbal/Documents/kic2026-trailer")
U = {
"v5/scripts/garuda.py": [(
    'for n, warna in (("pendar garuda", (1, .40, .08)), ("gelombang garuda", (1, .62, .22))):',
    'for n, warna in (("pendar garuda", (1, .40, .08)),):      # gelombang cahaya dibuang: di layar tampak seperti cincin kusam yang besar')],
"v5/scripts/panggung.py": [(
    "L[-1][0].data.volume_factor = .15",
    "L[-1][0].data.volume_factor = 0       # lampu penonton tidak menerangi kabut: itu kotak abu-abu di langit-langit")],
"v5/scripts/nyata.py": [(
    '    pohon = pindai(root, "shrub_04", "LOD2")\n',
    '    pohon = lereng_malam(pindai(root, "shrub_04", "LOD2"))\n'), (
    "ASET = {}\n",
    '''def lereng_malam(M):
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
''')],
"v5/scripts/reruntuhan.py": [(
    "    o.location, o.rotation_euler = (0, y0 - 5.2 + .225, 6.2 - .98), (math.pi / 2, 0, math.pi)\n",
    '''    o.location, o.rotation_euler = (0, y0 - 5.2 + .225, 6.2 - .98), (math.pi / 2, 0, math.pi)
    o = link(bpy.data.objects.new("papan belakang", cu))      # sisi dalam gapura terlihat saat hero berjalan pulang
    o.location, o.rotation_euler = (0, y0 - 5.2 - .225, 6.2 - .98), (math.pi / 2, 0, 0)
''')],
"v5/scripts/film5.py": [(
    "T_WALL, T_MEM, T_VEN, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT, T_END = 46.79, 52.79, 58.79, 70.79, 75.29, 79.79, 84.29, 97.79, 114.29, 115.95      # dinding foto 6 detik, arena 12 detik, stage dengan Garuda 13,5 detik",
    "T_WALL, T_MEM, T_GAR = 46.79, 52.79, 58.79                 # dinding foto 6 detik, lalu Garuda di Jakarta 24 detik\n"
    "T_VEN, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT, T_END = 82.79, 94.79, 99.29, 103.79, 108.29, 121.79, 138.29, 139.95      # arena 12 detik, stage 13,5 detik tepat di refrain terakhir"), (
    "def s_venue(t):\n",
    '''def s_garuda(t):
    """Garuda menembus awan, mengitari Monas dan SCBD, lalu hinggap di atap Tennis Indoor Senayan. Tanpa teks."""
    scene5("garuda", at(t, T_GAR), 576)


def s_venue(t):
'''), (
    "(T_MEM, s_memori), (T_VEN, s_venue),", "(T_MEM, s_memori), (T_GAR, s_garuda), (T_VEN, s_venue),"), (
    "(T_VEN, .24, .50, (1.0, .90, .74)),", "(T_GAR, .24, .50, (1.0, .90, .74)), (T_VEN, .30, .60, (1.0, .82, .62)),"), (
    "    elif T_VEN - .5 < t < T_VEN:\n        radial = .14 * ss(t, T_VEN - .5, T_VEN)", "    elif T_GAR - .5 < t < T_GAR:\n        radial = .14 * ss(t, T_GAR - .5, T_GAR)"), (
    "    if T_VEN <= t < T_DYA:                            # arena tidak bergetar", "    if T_GAR <= t < T_DYA:                            # Garuda dan arena tidak bergetar")],
"v5/scripts/musik.py": [(
    "SR, BUKA, AKHIR = 48000, 12.29, 115.95 ", "SR, BUKA, AKHIR = 48000, 12.29, 139.95 "), (
    "ULANG = ((22.79, 16.79), (57.54, 51.54), (70.79, 64.79))      # lagu mundur 4 bar di tiga tempat yang bunyinya paling mirip, untuk dinding foto, arena, dan Garuda",
    "ULANG = ((66.29, 78.29), (147.29, 153.29))      # lagu utuh, maju 8 lalu 4 bar; refrain terakhir jatuh tepat saat stage muncul"), (
    'wavfile.read("audio/song_long.wav")', 'wavfile.read("sources/song/song.wav")'), (
    '(("film_v5d", F), ("intro_sendiri", I))', '(("film_final", F), ("intro_sendiri", I))'), (
    "-> audio/film_v5d.wav dan", "-> audio/film_final.wav dan")],
"v5/colab/final_kerja.py": [(
    '("panggung", "panggung", "", [], 0, 180)', '("panggung", "panggung", "", [], 0, 324)'), (
    '("akhir", "akhir", "", [], 0, 436)]', '("akhir", "akhir", "", [], 0, 436)] + [("garuda", "garuda_film", "/content/garuda.blend", [], 0, 576)] * 2'), (
    '([f"{W}/{blend}"] if blend else [])', '([blend if blend[0] == "/" else f"{W}/{blend}"] if blend else [])')],
"v5/colab/final_rakit.py": [("/audio/film_v5c.wav", "/audio/film_final.wav"), ('"109.95"', '"139.95"')],
"v5/colab/final_akhir.py": [(
    '"panggung": (0, 180)', '"panggung": (0, 324), "garuda": (0, 576)'), (
    '"trailer-kic2026-v5c.mp4"', '"trailer-kic2026-final.mp4"'), ('"trailer-kic2026-v5c-share.mp4"', '"trailer-kic2026-final-share.mp4"')],
"v5/colab/kemas_hero.py": [(
    '"v5/aset/kartu.jpg"]', '"v5/aset/kartu.jpg", "v5/aset/poster_bus_biru_kic2026.png", "v5/scripts/garuda_film.py"]'), ("audio/film_v5d.wav", "audio/film_final.wav")],
}
T = {}
for f, L in U.items():
    t = open(f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    compile(t, f, "exec")
    T[f] = t
for f, t in T.items():
    open(f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", *T)
