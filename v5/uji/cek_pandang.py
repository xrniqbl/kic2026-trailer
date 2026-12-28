"""Tanpa render: benda yang menghalangi kamera ke Garuda, benda terdekat ke kamera, dan jarak cakar ke atap saat bertengger."""
import collections
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
s = bpy.context.scene
hero, cam = bpy.data.objects["Hero_Bird"], s.camera
burung = {o.name for o in hero.children_recursive}
LEWAT = ("Jejak", "Orbit", "Pijar", "Bara", "Debu", "Cumulus", "KIC | Kabut", "Awan")
for o in s.objects:                                   # kabut, pita, dan percikan bukan penghalang
    if o.name.startswith(LEWAT) or o.name in burung:
        o.hide_viewport = True
halang, dekat = collections.defaultdict(list), []
for f in range(1, 241, 2):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e, p = cam.matrix_world.translation.copy(), hero.matrix_world.translation.copy()
    d = p - e
    ok, q, n, i, o, m = s.ray_cast(dg, e, d.normalized(), distance=d.length - 2.6)
    if ok:
        halang[o.name].append(f)
    r = cam.matrix_world.to_quaternion()
    for x in (-.5, 0, .5):
        for y in (-.28, 0, .28):
            ok, q, n, i, o, m = s.ray_cast(dg, e, r @ V((x, y, -1)).normalized(), distance=4)
            if ok:
                dekat.append((round((q - e).length, 2), f, o.name))
print("HALANG", {k: (v[0], v[-1], len(v)) for k, v in halang.items()} or "tidak ada")
print("DEKAT KAMERA < 4", sorted(dekat)[:8] or "tidak ada")
s.frame_set(235)
dg = bpy.context.evaluated_depsgraph_get()
ok, q, n, i, o, m = s.ray_cast(dg, V((150, 120, 40)), V((0, 0, -1)))
print("ATAP di bawah burung", ok and (o.name, round(q.z, 3)))
rendah = 1e9
for x in hero.children_recursive:
    if x.type == "MESH":
        x.hide_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for x in hero.children_recursive:
    if x.type == "MESH":
        w = x.evaluated_get(dg)
        a = min((w.matrix_world @ v.co).z for v in w.data.vertices)
        rendah = min(rendah, a)
print("CAKAR terendah", round(rendah, 3))
