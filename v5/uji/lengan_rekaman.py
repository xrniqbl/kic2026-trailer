"""Seberapa tinggi tangan terangkat dan kapan bertepuk di tiap rekaman yang sudah ada."""
import bpy, sys, glob, os
root = sys.argv[sys.argv.index("--") + 1]
for f in sorted(glob.glob(root + "/v5/dl/mocap/*.bvh") + glob.glob(root + "/v3/dl/mocap2/1[345]_*.bvh")):
    old = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=f, global_scale=.056444, use_fps_scale=False, axis_forward="-Z", axis_up="Y")
    o = (set(bpy.data.objects) - old).pop(); n = int(o.animation_data.action.frame_range[1])
    R = []
    for k in range(5, n, 30):
        bpy.context.scene.frame_set(k)
        p = {b: (o.matrix_world @ o.pose.bones[b].matrix).translation for b in ("LeftHand", "RightHand", "Head", "Hips", "Spine1")}
        R.append((k, p["LeftHand"].z - p["Head"].z, p["RightHand"].z - p["Head"].z, (p["LeftHand"] - p["RightHand"]).length))
    up = lambda i: [r[0] for r in R if r[i] > -.05]
    clap = [r[0] for r in R if r[3] < .20 and min(r[1], r[2]) > -.55]
    print("REKAM", os.path.basename(f), n, "frame | kiri di atas kepala", len(up(1)), up(1)[:1], up(1)[-1:], "| kanan", len(up(2)), up(2)[:1], up(2)[-1:], "| dua tangan rapat", len(clap), clap[:1], clap[-1:], "dari", len(R))
    bpy.data.objects.remove(o)
