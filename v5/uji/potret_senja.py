"""Potret Cycles dari rig panggung. Jalankan di proses Blender kosong.
blender -b --factory-startup -P v5/uji/potret_senja.py -- ./potret 1920 64
Argumen tambahan opsional: nama bidikan (dekat, sayap, terbang, kota).
Gunakan --blend untuk menyimpan scene saja atau --simpan untuk menyimpan keduanya.
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector as V

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import garuda as g
from kota_senja import kota, kilau


def objek(nama, data, posisi, sasaran=None):
    o = bpy.data.objects.new(nama, data)
    bpy.context.collection.objects.link(o)
    o.location = posisi
    if sasaran is not None:
        o.rotation_euler = (V(sasaran)-V(posisi)).to_track_quat("-Z","Y").to_euler()
    return o


def potret(nama, dst, lebar, sampel, simpan=False, render=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = sampel
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 3
    s.cycles.sample_clamp_indirect = 2
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .022
    s.render.resolution_x, s.render.resolution_y = lebar, round(lebar*9/16)
    s.render.resolution_percentage = 100
    s.world = bpy.data.worlds.new("Langit")
    s.world.color = (.042,.068,.13)
    s.view_settings.look = "AgX - Medium High Contrast"
    rig,o,d = g.bangun()
    simpul = g.bahan(o)
    dekat = nama == "dekat"
    detik, elevasi, sasaran, offset, lensa = {
        "dekat": (10.13,57, (.23,1.08,1.025),(3.44,1.70,.035),92),
        "sayap": (9.85,57,(0,0,-.44),(-1.4,12.6,-.55),48),
        "terbang": (5.34,0,(.34,.22,1.10),(8.1,7.1,2.8),44),
    }["sayap" if nama=="kota" else nama]
    # Satu pose asli, dipusatkan untuk pencahayaan studio tanpa mengubah lintasan film.
    t,p,r,v,h,size = g.lintasan()
    data = (t,p,r,v,h,size,*g.kepakan(t,h))
    i = round((detik-g.AWAL)*g.HZ)
    pose = g.pose(d,i,data,g.simulasi(d,data))
    for b in rig.pose.bones:
        b.matrix = pose[b.name] @ b.bone.matrix_local
    rig.rotation_euler.x = math.radians(elevasi)
    for waktu,kuat in simpul:
        waktu.outputs[0].default_value = detik+3
        kuat.outputs[0].default_value = 1.35
    bpy.context.view_layer.update()
    mata = rig.matrix_world @ pose["kepala"] @ V((.20,1.40,.393))
    cam = objek(nama,bpy.data.cameras.new(nama),V(sasaran)+V(offset),sasaran)
    cam.data.lens = lensa
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (cam.location-mata).dot(V(offset).normalized())
    cam.data.dof.aperture_fstop = 5.6 if dekat else 4.8
    cam.data.dof.aperture_blades = 9
    s.camera = cam
    kota(s,cam,nama)
    kilau(s)
    if nama == "kota":
        o.hide_render = o.hide_viewport = True
        cam.data.dof.use_dof = False
        s.frame_end = 96
        titik = cam.location.copy()
        cam.keyframe_insert("location",frame=1)
        cam.location = titik+cam.rotation_euler.to_matrix()@V((2.4,.66,-3.2))
        cam.keyframe_insert("location",frame=96)
        s.frame_set(1)
    else:
        s.frame_end = 1
    s.render.fps = 24
    for posisi,warna,daya,w in [
            ((3.5,4.5,4),(1.,.81,.61),240,2.5),
            ((-3.,2.5,2.6),(.28,.59,1),330,3.0),
            ((-1.,-3.,2.8),(1.,.43,.105),(220 if nama=="terbang" else 1050),1.6),
            ((4.,-.85,1.1),(1.,.57,.21),325,1.6),
            ((2.2,4.,1.1),(.72,.92,1.),55,.66)]:
        l = bpy.data.lights.new("Sorot","AREA")
        l.energy,l.color,l.size = daya,warna,w
        objek("Sorot",l,posisi,(0,1,.26))
    # Refleksi lembut di kornea, searah sumber utama.
    normal = (rig.matrix_world @ pose["kepala"]).to_3x3() @ V((.744,.668,0))
    pantul = -(cam.location-mata).normalized().reflect(normal.normalized())
    l = bpy.data.lights.new("Pantulan","AREA")
    l.energy,l.size,l.shape = 14.,.28,'DISK'
    l.diffuse_factor = 0
    objek("Pantulan",l,mata + pantul*1.8 + V((0,0,.43)),mata)
    s.name = "Jakarta | "+nama.title()
    if simpan:
        s.render.filepath = "//render/"+nama+"-"
        for a in bpy.context.screen.areas:
            if a.type=="VIEW_3D":
                a.spaces.active.overlay.show_overlays = False
                a.spaces.active.region_3d.view_perspective = "CAMERA"
        bpy.ops.wm.save_as_mainfile(filepath=str(dst/(nama+".blend")),compress=True)
    if render:
        s.render.filepath = str(dst / ("Jakarta-"+nama+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Gunakan Blender -b dalam proses terpisah untuk potret.")
    args = sys.argv[sys.argv.index("--")+1:]
    folder = Path(args[0]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    simpan = "--blend" in args or "--simpan" in args
    for nama in [a for a in args[3:] if not a.startswith("--")] or ("sayap","terbang","dekat","kota"):
        potret(nama,folder,int(args[1]),int(args[2]),simpan,"--blend" not in args)
