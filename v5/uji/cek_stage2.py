"""Scene sederhana ala pengguna: Hero_Garuda satu mesh, Piala_KIC di (0,0,0), arena berbentuk cangkang. kic_stage lalu kic_grading, dua kali. Tanpa render."""
import runpy
import sys
import traceback

import bpy
import bmesh
import numpy as np
from mathutils import Vector as V

D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene


def ob(n, bm):
    me = bpy.data.meshes.new(n)
    bm.to_mesh(me)
    o = bpy.data.objects.new(n, me)
    s.collection.objects.link(o)
    return o


bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=24, y_segments=4, size=1)
for v in bm.verts:
    v.co = V((v.co.x * 4, v.co.y * 1.1, .25 * abs(v.co.x)))
ob("Hero_Garuda", bm)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.35, radius2=.2, depth=1.2)
for v in bm.verts:
    v.co.z += .6
ob("Piala_KIC", bm)
bm = bmesh.new()                                   # arena: silinder besar mengelilingi semuanya
bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=24, radius2=20, depth=16)
for v in bm.verts:
    v.co.z += 8
ob("Arena", bm)
print("BLENDER", bpy.app.version_string)
for n in range(2):
    for f in ("kic_stage.py", "kic_grading.py"):
        try:
            runpy.run_path(D + f, run_name="__main__")
        except Exception:
            traceback.print_exc()
            sys.exit(1)
    print("KE", n + 1, "objek", len(s.objects), "mesh", len(bpy.data.meshes), "aksi", len(bpy.data.actions), "kurva", len(bpy.data.curves), "| nama", [x for x in ("Stage_Flight_Path", "Cam_Path", "Cam_Target", "KIC_Stage_Cam") if x in bpy.data.objects])
h, c, e = (bpy.data.objects[k] for k in ("Hero_Garuda", "KIC_Stage_Cam", "Cam_Target"))
print("BATASAN", [(k.type, k.target.name) for o in (h, c) for k in o.constraints], "DOF", c.data.dof.use_dof, c.data.dof.focus_object.name, "blur", s.render.use_motion_blur, "rentang", s.frame_start, s.frame_end, s.render.fps)
for f in (1, 60, 100, 135, 170, 180, 210, 240):
    s.frame_set(f)
    m = c.matrix_world
    a = (m.to_quaternion() @ V((0, 0, -1))).angle(e.matrix_world.translation - m.translation)
    q = np.array([tuple(h.matrix_world @ v.co) for v in h.data.vertices])
    print("F", f, "burung", [round(x, 2) for x in h.matrix_world.translation], "jarak terjauh sayap dari sumbu", round(float(np.hypot(q[:, 0], q[:, 1]).max()), 1), "kamera", [round(x, 1) for x in m.translation], "meleset", round(float(np.degrees(a)), 2))
t = s.node_tree if bpy.app.version < (5, 0, 0) else s.compositing_node_group
print("COMPOSITOR", len(t.nodes), all(l.is_valid for l in t.links))
