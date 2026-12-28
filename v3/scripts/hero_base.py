"""Tubuh hero orisinal (MPFB) dengan gerak jalan dari rekaman gerak manusia CMU.

Uji: blender -b --python hero_base.py -- <folder_proyek> <keluaran> <nama_gerak>
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

SCALE = .056444  # satuan CMU ke meter


def make_human():
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    info = TargetService.get_default_macro_info_dict()
    info.update(gender=0.0, age=.5, muscle=.55, weight=.42, height=.72, proportions=.85)
    for k in ("cupsize", "firmness"):
        if k in info:
            info[k] = .22 if k == "cupsize" else .5
    body = HumanService.create_human(macro_detail_dict=info)
    rig = HumanService.add_builtin_rig(body, "cmu_mb")
    return body, rig


def rest_rot(rig, name):
    return (rig.matrix_world @ rig.data.bones[name].matrix_local).to_3x3().normalized()


def retarget(rig, bvh_path, fps=24, first=1, heading=True):
    """Salin rotasi global tiap sendi dari rekaman ke rig hero. Mengembalikan jumlah frame."""
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=bvh_path, global_scale=SCALE, use_fps_scale=False, update_scene_fps=False, update_scene_duration=False,
                            axis_forward="-Z", axis_up="Y", rotate_mode="NATIVE")
    src = (set(bpy.data.objects) - before).pop()
    act = src.animation_data.action
    n_src = int(act.frame_range[1])
    step = 120 / fps
    count = int((n_src - first) / step)
    pairs = {}
    for b in rig.data.bones:
        s = {"LeftHandFinger1": "LeftHandIndex1", "RightHandFinger1": "RightHandIndex1"}.get(b.name, b.name)
        if s in src.data.bones and src.data.bones[s].length > 1e-4:
            pairs[b.name] = s
    align = {}
    for t, s in pairs.items():
        tr, sr = rest_rot(rig, t), rest_rot(src, s)
        q = tr.col[1].normalized().rotation_difference(sr.col[1].normalized())
        align[t] = sr.inverted() @ (q.to_matrix() @ tr)
    leg_t = (rig.data.bones["LeftUpLeg"].head_local - rig.data.bones["LeftFoot"].head_local).length
    leg_s = (src.data.bones["LeftUpLeg"].head_local - src.data.bones["LeftFoot"].head_local).length
    ratio = leg_t / leg_s
    # arah jalan diputar ke -Y supaya mudah diarahkan di adegan
    def hips(f):
        sc.frame_set(int(f), subframe=f % 1)
        return (src.matrix_world @ src.pose.bones["Hips"].matrix).translation.copy()
    h0, h1 = hips(first), hips(n_src - 1)
    d = h1 - h0
    turn = Matrix.Rotation(-math.pi / 2 - math.atan2(d.y, d.x), 3, "Z") if heading else Matrix.Identity(3)
    if heading == "face":
        sc.frame_set(int(first))
        a, b = ((src.matrix_world @ src.pose.bones[k].matrix).translation for k in ("LeftUpLeg", "RightUpLeg"))
        turn = Matrix.Rotation(-math.atan2((a - b).y, (a - b).x), 3, "Z")
    order = []

    def walk(b):
        order.append(b.name)
        for c in b.children:
            walk(c)
    for b in rig.data.bones:
        if not b.parent:
            walk(b)
    rig.animation_data_create()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    inv = rig.matrix_world.inverted()
    prev = {}
    for i in range(count):
        f = first + i * step
        sc.frame_set(int(f), subframe=f % 1)
        S = {t: (src.matrix_world @ src.pose.bones[s].matrix).to_3x3().normalized() for t, s in pairs.items()}
        loc = (src.matrix_world @ src.pose.bones["Hips"].matrix).translation - h0
        loc = turn @ loc * ratio
        world = {}
        for name in order:
            b = rig.data.bones[name]
            pb = rig.pose.bones[name]
            if name in pairs:
                w = turn @ S[name] @ align[name]
            else:
                w = world[b.parent.name] @ (rest_rot(rig, b.parent.name).inverted() @ rest_rot(rig, name)) if b.parent else rest_rot(rig, name)
            world[name] = w
            if b.parent:
                base = world[b.parent.name] @ rest_rot(rig, b.parent.name).inverted() @ rest_rot(rig, name)
            else:
                base = rest_rot(rig, name)
                p = b.matrix_local.to_3x3().inverted() @ (inv.to_3x3() @ loc)
                pb.location = p
                pb.keyframe_insert("location", frame=i + 1)
            q = (base.inverted() @ w).to_quaternion()
            if name in prev and prev[name].dot(q) < 0:
                q.negate()
            prev[name] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i + 1)
    bpy.data.objects.remove(src)
    sc.frame_start, sc.frame_end = 1, count
    return count


if __name__ == "__main__":
    root, out, clip = sys.argv[-3:]
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    try:
        bpy.ops.preferences.addon_enable(module="io_anim_bvh")
    except Exception as e:
        print("bvh addon", e)
    body, rig = make_human()
    n = retarget(rig, f"{root}/v3/dl/mocap/{clip}.bvh")
    foot = []
    for f in range(1, n + 1):
        sc.frame_set(f)
        foot.append([(rig.matrix_world @ rig.pose.bones[b].tail) for b in ("LeftFoot", "RightFoot")])
    low = [min(p.z for p in q) for q in foot]
    # geser telapak yang sedang menapak: ukuran apakah kaki meluncur di lantai
    slip = [min((a - b).length for a, b in zip(p, q)) for p, q in zip(foot, foot[1:])]
    print("FRAMES", n, "telapak terendah", round(min(low), 3), round(max(low), 3), "geser tapak rata2 cm/frame", round(100 * sum(slip) / len(slip), 2))
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 400, 540
    sc.render.film_transparent = False
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 55
    for k in range(8):
        f = 1 + int(k * (n - 1) / 7)
        sc.frame_set(f)
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        cam.location = h + Vector((2.6, -3.0, .35))
        cam.rotation_euler = (h - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{out}/{clip}_{k}.png"
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=f"{root}/v3/hero_{clip}.blend")
    print("DONE")
