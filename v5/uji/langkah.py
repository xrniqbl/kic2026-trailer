"""Detik film saat kaki hero mulai menapak di adegan kotak -> v5/hasil/langkah.json"""
import bpy, json, sys
R = sys.argv[sys.argv.index("--") + 1]
with bpy.data.libraries.load(R + "/v5/hero_kotak.blend") as (a, b): b.collections = ["hero"]
bpy.context.scene.collection.children.link(b.collections[0]); rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE"); L = []; T = {"Left": [], "Right": []}
for g in range(60, 240):
    bpy.context.scene.frame_set(41 + g)
    for s in T: T[s].append((rig.matrix_world @ rig.pose.bones[s + "Foot"].matrix).translation.copy())
for s, p in T.items():
    v = [(q - r).length for r, q in zip(p, p[1:])]; diam = [x < .022 for x in v]
    L += [(60 + i) / 24 for i in range(3, len(diam)) if diam[i] and not any(diam[i - 3:i]) and max(v[max(0, i - 8):i]) > .04]
L = sorted(x for x in L if x > 3.29); json.dump(L, open(R + "/v5/hasil/langkah.json", "w")); print("LANGKAH", [round(x, 2) for x in L])
