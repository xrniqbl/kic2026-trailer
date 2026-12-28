"""Scene sederhana ala pengguna: Hero_Garuda (tanpa kunci di Follow Path) dan Tennis_Indoor_Senayan satu mesh. Kedua skrip dijalankan dua kali."""
import math, runpy, sys, traceback
import bpy, bmesh, numpy as np
from mathutils import Vector as V
D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene; s.frame_end = 250
def ob(n, bm):
    me = bpy.data.meshes.new(n); bm.to_mesh(me); o = bpy.data.objects.new(n, me); s.collection.objects.link(o); return o
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, "co", V((v.co.x * 66, v.co.y * 68, (v.co.z + .5) * 21))) for v in bm.verts]
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True); st = ob("Tennis_Indoor_Senayan", bm); st.location = (300, 200, 0)
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=20, y_segments=4, size=1); [setattr(v, "co", V((v.co.x * 6, v.co.y * 1.6, .3 * abs(v.co.x)))) for v in bm.verts]
bmesh.ops.create_cube(bm, size=1.2); h = ob("Hero_Garuda", bm)
m = bpy.data.materials.new("Bulu"); m.use_nodes = True; h.data.materials.append(m)
c = bpy.data.curves.new("Jalur", "CURVE"); c.dimensions = "3D"; c.use_path = True; sp = c.splines.new("BEZIER"); P = [(-300, -300, 400), (-150, -200, 260), (0, 0, 190), (150, 110, 120), (300, 200, 23)]
sp.bezier_points.add(4)
for a, p in zip(sp.bezier_points, P): a.co = p; a.handle_left_type = a.handle_right_type = "AUTO"
j = bpy.data.objects.new("Jalur", c); s.collection.objects.link(j)
k = h.constraints.new("FOLLOW_PATH"); k.target = j; k.use_curve_follow = True; k.forward_axis = "FORWARD_Y"
bpy.ops.mesh.primitive_cube_add(size=1, location=(-200, -240, 320)); bpy.context.object.scale = (260, 260, 90); bpy.context.object.name = "Cloud"
print("BLENDER", bpy.app.version_string)
for n in range(2):
    for f in ("kic_kolosal.py", "kic_gbk.py"):
        try: runpy.run_path(D + f, run_name="__main__")
        except Exception: traceback.print_exc(); sys.exit(1)
    print("KE", n + 1, len(s.objects), s.frame_start, s.frame_end, round(h.scale.x, 3), [(q.name, q.frame) for q in s.timeline_markers], "bahan", len(bpy.data.materials), "mesh", len(bpy.data.meshes))
for f in (1, 200, 380, 420, 440, 499):
    s.frame_set(f); q = np.array([tuple(h.matrix_world @ v.co) for v in h.data.vertices]); print("F", f, [round(x, 1) for x in h.matrix_world.translation], "bawah", round(float(q[:, 2].min()), 2), "bentang", round(float(np.linalg.norm(np.ptp(q[:, :2], axis=0))), 1), "kamera", s.camera.name, [round(x, 1) for x in s.camera.matrix_world.translation])
print("BAHAN STADION", [(m.name, sum(p.material_index == i for p in st.data.polygons)) for i, m in enumerate(st.data.materials)])
t = s.node_tree if hasattr(s, "node_tree") else s.compositing_node_group
print("COMPOSITOR", [n.type for n in t.nodes], [l.is_valid for l in t.links], s.view_settings.look, s.render.motion_blur_shutter)
print("RUSAK", [m.name for m in bpy.data.materials if m.use_nodes and any(not l.is_valid for l in m.node_tree.links)] or "tidak ada")
