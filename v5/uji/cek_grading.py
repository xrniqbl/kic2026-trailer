"""Periksa nilai node kic_grading.py dan vignette kic_lookdev.py tanpa merender."""
import runpy
import sys

import bpy

D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
print("BLENDER", bpy.app.version_string)
if bpy.app.version < (5, 0, 0):
    sys.path.insert(0, D)
    import kic_lookdev as LD
    s = bpy.context.scene
    LD.compositor(s)
    e = next(n for n in s.node_tree.nodes if n.type == "ELLIPSEMASK")
    b = [(n.filter_type, tuple(n.inputs["Size"].default_value)) for n in s.node_tree.nodes if n.type == "BLUR"]
    print("LOOKDEV elips", tuple(round(x, 2) for x in e.inputs["Size"].default_value), "lebar kotak node", e.width, "blur", b)
for _ in range(2):
    m = runpy.run_path(D + "kic_grading.py", run_name="__main__")
s = bpy.context.scene
t = s.node_tree if hasattr(s, "node_tree") and bpy.app.version < (5, 0, 0) else s.compositing_node_group
v = s.view_settings
print("WARNA", v.view_transform, "|", v.look, v.exposure, v.gamma)
for n in t.nodes:
    N = {}
    for i in n.inputs:
        if not i.is_linked and hasattr(i, "default_value") and i.enabled:
            x = i.default_value
            N[i.name + ("*" if i.type == "RGBA" else "")] = x if isinstance(x, (str, bool, int)) else tuple(round(q, 3) for q in x) if hasattr(x, "__len__") else round(x, 4)
    print("NODE", n.label or n.bl_idname, "|", N if n.type in ("GLARE", "LENSDIST", "ELLIPSEMASK", "BLUR", "MIX_RGB", "MIX") else {k: q for k, q in N.items() if k in ("Lift*", "Gamma*", "Gain*")})
print("ALIR", [(l.from_node.label, l.to_node.label or l.to_node.bl_idname, l.is_valid) for l in t.links])
k = next(n for n in t.nodes if n.type == "CURVE_RGB").mapping
print("KURVA", [(x, round(k.evaluate(k.curves[3], x), 3)) for x in (0, .01, .03, .06, .1, .18, .3, .55, .8, 1, 2, 8, 30)])
