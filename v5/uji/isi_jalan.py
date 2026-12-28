import bpy
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
with bpy.data.libraries.load(R + "/v5/jalan.blend") as (a, b):
    b.collections = list(a.collections)
for c in b.collections:
    for o in c.objects:
        if o.animation_data and o.animation_data.action:
            print("GERAK", c.name, o.type, tuple(o.animation_data.action.frame_range))
bpy.ops.wm.open_mainfile(filepath=R + "/v5/altar.blend")
for o in bpy.data.objects:
    if o.type in ("MESH", "LIGHT"):
        print("ALTAR", o.name, o.type, [round(x, 2) for x in o.matrix_world.translation], [round(x, 2) for x in o.dimensions], [m.name for m in o.data.materials if m] if o.type == "MESH" else (o.data.type, o.data.energy))
