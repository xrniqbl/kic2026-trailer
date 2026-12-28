import bpy, numpy as np
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
def kurva(a):
    return list(a.fcurves) if hasattr(a, "fcurves") else [c for l in a.layers for q in l.strips for b in q.channelbags for c in b.fcurves]
for f, aw in (("/v5/orang.blend", "org_"), ("/v5/jalan.blend", "jln_")):
    with bpy.data.libraries.load(R + f) as (a, b): b.collections = [c for c in a.collections if c.startswith(aw)][:3]
    for c in b.collections:
        bpy.context.scene.collection.children.link(c)
        rig = next(o for o in c.objects if o.type == "ARMATURE"); K = kurva(rig.animation_data.action)
        print("U", c.name, "rentang", tuple(rig.animation_data.action.frame_range), "siklus", sum(any(m.type == "CYCLES" for m in k.modifiers) for k in K), "/", len(K), "| mesh", [(o.name, len(o.data.vertices), [g.name for g in o.vertex_groups if "Foot" in g.name or "Toe" in g.name]) for o in c.objects if o.type == "MESH"])
        P = []
        for g in (100, 143, 144, 145, 146, 200, 260, 320):
            bpy.context.scene.frame_set(g); P.append((g, [round(x, 3) for x in rig.pose.bones["LeftHand"].head], [round(x, 3) for x in rig.pose.bones["Hips"].head]))
        print("   ", P)
