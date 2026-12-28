"""Periksa paket hasil rakit_senja.py dari proses Blender latar."""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

assert len(bpy.data.scenes) == 6
assert not bpy.data.libraries, "Masih ada pustaka luar"
for sc in bpy.data.scenes:
    bpy.context.window.scene = sc
    bpy.context.view_layer.update()
    induk, = [o for o in sc.objects if o.name.startswith("Jakarta | meter")]
    rig, = [o for o in sc.objects if o.type == 'ARMATURE']
    assert len(rig.pose.bones) == 206
    assert sc.camera and sc.world.use_nodes
    mesh = [o for o in induk.children if o.type == 'MESH']
    assert len(mesh) >= 8
    tugu, = [m for m in mesh if m.name.startswith("Monas | marmer")]
    assert len(tugu.data.polygons)>9000
    assert len([o for o in induk.children if o.type=='LIGHT'])==8
    if sc.name.endswith("Monas"):
        assert sc.camera.data.lens == 87 and sc.frame_end == 1
        assert sc.camera != bpy.data.scenes["04 | Kota"].camera
        assert tugu in bpy.data.scenes["04 | Kota"].objects.values()
    assert all(len(o.data.polygons)>0 and o.data.uv_layers.get("modul") for o in mesh)
    assert all(o.library is None for o in sc.objects)
    print(sc.name, sc.frame_end, len(mesh), "kelompok kota", sum(len(o.data.polygons) for o in mesh), "bidang", flush=True)
    if sc.name.endswith("Kota"):
        posisi = []
        assert induk.parent is None and not induk.constraints
        awal = induk.matrix_basis.copy()
        for f in (1,96):
            sc.frame_set(f)
            assert induk.matrix_basis == awal
            pts = [awal @ Vector((0,y,110)) for y in (556,2700)]
            proyeksi = [world_to_camera_view(sc,sc.camera,p) for p in pts]
            assert all(p.z > 0 and 0 < p.x < 1 and 0 < p.y < 1 for p in proyeksi)
            posisi.append([p.x for p in proyeksi])
        perpindahan = [abs(a-b) for a,b in zip(*posisi)]
        print("Paralaks",perpindahan,flush=True)
        assert perpindahan[0] > .05 > perpindahan[1] > .01
        sc.frame_set(1)
    if sc.name.endswith("Gerak"):
        assert sc.frame_end==324 and rig.animation_data.action
        assert any(o.name.startswith('Blok hunian depan') for o in sc.objects)
print("PAKET OK", flush=True)
