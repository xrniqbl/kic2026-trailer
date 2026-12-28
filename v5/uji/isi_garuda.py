import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
s = bpy.context.scene
h, c = bpy.data.objects["Hero_Bird"], s.camera
print("SCENE", s.frame_start, s.frame_end, s.render.fps, "penanda", [(m.name, m.frame, m.camera and m.camera.name) for m in s.timeline_markers])
def info(o):
    a = o.animation_data
    return (o.name, o.type, o.parent and o.parent.name, [round(x, 3) for x in o.scale], [(k.type, k.name) for k in o.constraints], [(m.type, m.name) for m in o.modifiers], a and a.action and [(f.data_path, f.array_index, len(f.keyframe_points)) for f in a.action.fcurves][:14], a and len(a.drivers))
print("HERO", info(h)); print("CAM", info(c), c.data.lens, c.data.sensor_width, c.data.animation_data and [(f.data_path, len(f.keyframe_points)) for f in c.data.animation_data.action.fcurves] if c.data.animation_data and c.data.animation_data.action else None)
p = c.parent
while p: print("INDUK KAMERA", info(p)); p = p.parent
for o in h.children_recursive: print("ANAK", info(o), len(o.data.vertices) if o.type == "MESH" else (len(o.data.bones) if o.type == "ARMATURE" else ""), [m.name for m in o.data.materials] if o.type == "MESH" else "")
for o in s.objects:
    if not o.name.startswith("Bara naik") and o.name.startswith(("Orbit", "Pijar", "Bara", "Debu", "Cumulus", "Awan", "KIC", "LOC", "Senayan", "Tepi", "Garuda", "Bezier", "Jalur")) or o.type in ("LIGHT", "CURVE"): print("LAIN", o.name, o.type, [round(x, 1) for x in o.matrix_world.translation], [round(x, 1) for x in o.dimensions], [m.type for m in o.modifiers])
for f in (1, 20, 40, 60, 80, 100, 120, 140, 157, 175, 190, 201, 210, 220, 230, 240):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    B = [o.evaluated_get(dg).matrix_world @ V(b) for o in h.children_recursive if o.type == "MESH" for b in o.evaluated_get(dg).bound_box]
    lo = [round(min(b[i] for b in B), 1) for i in range(3)]; hi = [round(max(b[i] for b in B), 1) for i in range(3)]
    print("F", f, "burung", [round(x, 1) for x in h.matrix_world.translation], "kotak", lo, hi, "kamera", [round(x, 1) for x in c.matrix_world.translation], "lensa", round(c.data.lens, 1), "jarak", round((h.matrix_world.translation - c.matrix_world.translation).length, 1))
n = [o for o in s.objects if o.name.startswith("Bara naik")]
print("BARA NAIK", len(n), info(n[0]))
for a in ("Jejak emas", "Orbit emas 1", "Bara sumber"):
    o = bpy.data.objects[a]; print("EFEK", info(o), o.data.name, o.data.animation_data and [(f.data_path, [tuple(round(x, 2) for x in k.co) for k in f.keyframe_points][:8]) for f in o.data.animation_data.action.fcurves] if o.data.animation_data and o.data.animation_data.action else "", [m.name for m in o.data.materials])
fp = bpy.data.objects["Flight_Path"]; print("JALUR", [(sp.type, len(sp.points), len(sp.bezier_points)) for sp in fp.data.splines], fp.data.use_path_follow, h.constraints[0].use_curve_follow, h.constraints[0].use_fixed_location)
fc = next(f for f in h.animation_data.action.fcurves if "offset" in f.data_path); print("OFFSET", [(int(k.co[0]), round(k.co[1], 4)) for k in fc.keyframe_points][::12])
print("CAM ANIM", [(o.name, f.data_path, len(f.keyframe_points)) for o in (c,) for f in o.animation_data.action.fcurves] if c.animation_data and c.animation_data.action else "", c.constraints[0].target.name if c.constraints else "")
for m in ("Bulu", "Kulit", "Ekor", "Perunggu"):
    print("BAHAN", m, [(x.type, x.name) for x in bpy.data.materials[m].node_tree.nodes], [(i.name, tuple(round(v, 3) for v in i.default_value) if hasattr(i.default_value, "__len__") else round(i.default_value, 3), i.is_linked) for x in bpy.data.materials[m].node_tree.nodes if x.type == "BSDF_PRINCIPLED" for i in x.inputs if i.name in ("Base Color", "Metallic", "Roughness", "Subsurface Weight", "Subsurface Scale", "Coat Weight", "Sheen Weight", "Emission Strength", "Emission Color", "Transmission Weight")])
print("TULANG", [b.name for b in bpy.data.objects["Garuda_Rig"].data.bones][:210])
