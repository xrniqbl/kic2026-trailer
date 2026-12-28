"""Lensa adegan hero lebih tajam, bayangan tanpa bintik, dan paket Colab ukuran penuh berisi intro, lorong, dan panji."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/kertas.py", [
    ("    gpu(s, samples)\n    s.view_settings.view_transform", "    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 3, 8      # bayangan halus, tanpa bintik di kulit\n    gpu(s, samples)\n    s.view_settings.view_transform"),
    ("s.render.image_settings.quality = \"JPEG\", 95\n    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .4", "s.render.image_settings.quality = \"JPEG\", 97\n    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .3"),
])
edit("v5/scripts/kotak.py", [("max(.3, (p - t).length if q > 0 else d), fs + 5 * e", "max(.3, (p - t).length if q > 0 else d), fs * 1.8 + 5 * e")])
edit("v5/scripts/kenangan.py", [('cam, "QUATERNION", 27, True, 2.8', 'cam, "QUATERNION", 27, True, 5.6')])
edit("v5/scripts/tangkap.py", [("aperture_fstop = 1.8 + 3.2 * k1", "aperture_fstop = 4. + 3. * k1")])

edit("v5/colab/kemas_hero.py", [
    ('shutil.rmtree(P', 'F += ["v5/scripts/lorong.py"] + [f.replace("\\\\", "/") for f in sorted(glob.glob("v5/aset/panji/*.png"))]      # panji arena dan 16 panji tim\nshutil.rmtree(P'),
])
edit("v5/colab/pratinjau_mesin.py", [('"arena": 144,', '"arena": 144, "lorong": 108,')])
edit("v5/colab/pratinjau.sh", [
    ("for g in G4 L4 T4; do", "for g in ${GPU:-A100 G4 L4 T4}; do"),
    ("for a in tangkap kotak panggung", "for a in lorong arena tangkap kotak panggung"),
    ("kenangan2 arena akhir0 akhir1; do", "kenangan2 akhir0 akhir1; do"),
    ("[ $a = arena ] ||", "[ $a = arena ] || [ $a = lorong ] ||"),
])
edit("v5/pratinjau.sh", [
    ("tangkap panggung arena akhir0 akhir1; do", "tangkap panggung arena lorong akhir0 akhir1; do"),
    ("arena:144 akhir:432; do", "arena:144 lorong:108 akhir:432; do"),
    ("-b:v 8M -maxrate 11M -bufsize 16M", "-crf 17 -maxrate 30M -bufsize 45M"),
])
print("rapi9 ok")
