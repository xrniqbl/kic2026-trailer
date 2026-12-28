import sys
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy, collections
from mathutils import Vector as V
import assets as A, venue3d as VN
A.reset(); VN.crowd = lambda *a, **k: (lambda f: None)
old, _ = VN.build_stage(R, "stage"); s = bpy.context.scene; old(100); bpy.context.view_layer.update()
G = collections.OrderedDict()
for o in s.objects:
    if o.type not in ("MESH", "LIGHT", "CAMERA", "EMPTY", "FONT", "CURVE"): continue
    P = [o.matrix_world @ V(b) for b in o.bound_box] if o.type in ("MESH", "FONT", "CURVE") else [o.matrix_world.translation]
    G.setdefault((o.name.split(".")[0].rstrip("0123456789"), o.type), []).append(P)
for k, L in G.items():
    P = [p for q in L for p in q]
    print("ST", k, len(L), [round(min(p[i] for p in P), 2) for i in range(3)], [round(max(p[i] for p in P), 2) for i in range(3)])
