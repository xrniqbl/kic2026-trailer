import sys
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy, numpy as np, kaki, motion as MO
with bpy.data.libraries.load(R + "/v5/hero_kenangan0.blend") as (a, b): b.collections = ["hero"]
bpy.context.scene.collection.children.link(b.collections[0])
rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
sk = MO.Skel(rig); P = MO.grab(rig, 200)
for S in ("Left", "Right"):
    T = np.array([sk.fk(p)[1][S + "ToeBase"][:] for p in P])
    print("PIJAK", S, kaki.tapakan(T)[2:9])
