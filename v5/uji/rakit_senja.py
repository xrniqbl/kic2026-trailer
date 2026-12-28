"""Paket senja mandiri untuk Blender. Hanya berjalan di proses latar terpisah.
blender -b --factory-startup --python-exit-code 1 -P v5/uji/rakit_senja.py -- ./hasil
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from potret_senja import potret, objek, g, kota, kilau

BIDIKAN = ("terbang", "sayap", "dekat", "kota", "gerak")


def gerak(dst):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = 32
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 3
    s.cycles.transparent_max_bounces = 40
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.resolution_percentage = 100
    s.render.fps = 24
    s.world = bpy.data.worlds.new('Studio')
    s.world.color = (.042, .068, .13)
    s.view_settings.look = 'AgX - Medium High Contrast'
    rig, _, _, papan = g.pasang()
    cam = objek('Kamera rig', bpy.data.cameras.new('Kamera rig'), (0,-14,1), (0,0,0))
    cam.data.lens = 29
    s.camera = cam
    ikut = cam.constraints.new('COPY_LOCATION')
    ikut.target = rig
    ikut.use_offset = True
    g.hadap(papan,cam)
    for o in s.objects:
        if o.name.startswith('jejak'):
            o.hide_render = o.hide_viewport = True
    s.frame_end = 324
    s.frame_set(237)
    kota(s, cam, 'gerak')
    kilau(s)
    s.name = 'Jakarta | Gerak'
    s.render.filepath = '//render/gerak-'
    bpy.ops.wm.save_as_mainfile(filepath=str(dst/'gerak.blend'),compress=True)


def gabung(src, dst):
    bpy.ops.wm.open_mainfile(filepath=str(src/'terbang.blend'))
    utama = bpy.context.scene
    for i, nama in enumerate(BIDIKAN,1):
        if i == 1:
            sc = utama
        else:
            with bpy.data.libraries.load(str(src/(nama+'.blend')),link=False) as (a,b):
                b.scenes = list(a.scenes)
            sc = b.scenes[0]
        sc.name = f'{i:02} | {nama.title()}'
        sc.use_fake_user = True
        sc.render.filepath = '//render/'+nama+'-'
        sc.cycles.samples = (72,64,36,48,32)[i-1]
        # Sampling lingkungan berdasarkan resolusi tetap agar uji animasi lebih ringan.
        sc.world.cycles.sampling_method = 'MANUAL'
        sc.world.cycles.sample_map_resolution = 512
        if nama == 'dekat':
            sc.render.resolution_x,sc.render.resolution_y = 1280,720
        if nama == 'kota':
            # Satu set bangunan bersama, kamera tele terpisah tanpa animasi.
            detail = sc.copy()
            detail.name = '06 | Monas'
            detail.use_fake_user = True
            cam = sc.camera.copy()
            cam.data = sc.camera.data.copy()
            cam.animation_data_clear()
            cam.name = "Monas | 87 mm"
            detail.collection.objects.link(cam)
            detail.camera = cam
            cam.data.lens = 87
            cam.data.shift_x = -.182*87/36
            cam.data.shift_y = -.072*87/36
            detail.frame_end = 1
            detail.cycles.samples = 64
            detail.render.filepath = '//render/monas-'
    bpy.context.window.scene = utama
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                v = area.spaces.active
                v.overlay.show_overlays = False
                v.region_3d.view_perspective = 'CAMERA'
                v.shading.show_cavity = True
    assert len(bpy.data.scenes)==6 and all(o.library is None for o in bpy.data.objects)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Jalankan dengan blender -b dalam proses terpisah.')
    tujuan = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    tujuan.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as direktori:
        d = Path(direktori)
        for nama in BIDIKAN[:-1]:
            potret(nama,d,1920,54,simpan=True,render=False)
        gerak(d)
        gabung(d,tujuan/'Garuda-Jakarta-Detail.blend')
