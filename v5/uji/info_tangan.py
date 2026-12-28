import bpy
from mathutils import Vector as V
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for n in ("RightHand", "RightFingerBase", "RightHandFinger1", "RThumb"):
    b = rig.data.bones.get(n)
    if b: print("TULANG", n, [round(x, 3) for x in b.head_local], [round(x, 3) for x in b.tail_local])
for o in bpy.data.objects:
    kb = o.type == "MESH" and o.data.shape_keys and o.data.shape_keys.key_blocks
    if kb and "grip_R" in kb:
        print("MESH", o.name, len(o.data.vertices), [k.name for k in kb], [g.name for g in o.vertex_groups if "Hand" in g.name or "humb" in g.name])
        a = rig.data.bones["RightHand"].head_local
        for k in ("Basis", "open_R", "grip_R"):
            d = kb[k].data if k in kb else kb[0].data
            for g in ("RightHandFinger1", "RThumb"):
                if g in o.vertex_groups:
                    i = o.vertex_groups[g].index
                    p = [d[v.index].co for v in o.data.vertices if any(w.group == i and w.weight > .6 for w in v.groups)]
                    if p:
                        far = sorted(p, key=lambda c: -(c - a).length)[:8]
                        print("UJUNG", k, g, len(p), [round(x, 3) for x in sum(far, V()) / len(far)])
