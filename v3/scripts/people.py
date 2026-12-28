"""Orang untuk keramaian: tubuh MPFB ringan, disimpan sebagai rangkaian mesh per frame.

walk_00..: satu siklus jalan dari rekaman gerak. cheer_00..: bersorak, 18 frame (dua ketukan).
Pakai: blender -b --python people.py -- <folder_proyek>
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import bpy
from mathutils import Matrix, Vector

import hero as H
import hero_base as HB

root = sys.argv[-1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.fps = 24
H.HOLD, H.RAMP = 0, 1
body, rig = HB.make_human()
n = HB.retarget(rig, f"{root}/v3/dl/mocap/07_01.bvh", first=5)
for m in [m for m in body.modifiers if m.type == "MASK"]:
    body.modifiers.remove(m)
g = body.vertex_groups["body"].index
H.keep_only(body, lambda v: any(e.group == g and e.weight > .5 for e in v.groups))
d = body.modifiers.new("dec", "DECIMATE")
d.ratio = .16
while body.modifiers[0] != d:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_move_up(modifier="dec")
p = body.modifiers.new("puff", "DISPLACE")   # pakaian longgar
p.strength, p.mid_level = .016, 0
mat = bpy.data.materials.new("people")
body.data.materials.clear()
for name, c in (("people", None), ("people_hair", (.006, .005, .005)), ("people_skin", (.10, .055, .038))):
    m = mat if name == "people" else bpy.data.materials.new(name)
    if c:
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
    body.data.materials.append(m)
bare = {body.vertex_groups[k].index for k in ("Head", "Neck1", "LeftHand", "RightHand", "LeftFingerBase", "RightFingerBase", "LeftHandFinger1", "RightHandFinger1",
                                               "LThumb", "RThumb", "LeftForeArm", "RightForeArm") if k in body.vertex_groups}
skin = {v.index for v in body.data.vertices if sum(e.weight for e in v.groups if e.group in bare) > .5}
for q in body.data.polygons:
    q.material_index = 2 if all(i in skin for i in q.vertices) else 0
keep = []


def snap(name, shift):
    dg = bpy.context.evaluated_depsgraph_get()
    e = body.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(e)
    me.transform(Matrix.Translation(-shift) @ body.matrix_world)
    # rambut pendek: selubung di atas dan belakang kepala
    pb = rig.pose.bones["Head"]
    hm = Matrix.Translation(-shift) @ rig.matrix_world @ pb.matrix
    bm = bmesh.new()
    bm.from_mesh(me)
    r = bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1,
                                  matrix=Matrix.Translation(hm.translation + Vector((0, .028, .125))) @ Matrix.Diagonal((.092, .112, .118, 1)))
    for q in {q for v in r["verts"] for q in v.link_faces}:
        q.material_index = 1
    bm.to_mesh(me)
    bm.free()
    me.name = name
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.use_fake_user = True
    keep.append(me)


def hips():
    return (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation.copy()


L = H.loop_walk(rig, n, 90)
sc.frame_set(30)
h0 = hips()
sc.frame_set(30 + L)
stride = (hips() - h0).length
for i in range(L):
    sc.frame_set(30 + i)
    h = hips()
    snap(f"walk_{i:02d}", Vector((h.x, h.y, 0)))
mat["stride"], mat["cycle"] = stride, L

# bersorak: kaki berdiri, lengan terangkat dan mengayun mengikuti ketukan
rig.animation_data_clear()
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
    pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()


def point(bone, direction):
    """Arahkan sumbu tulang ke arah dunia tertentu."""
    pb = rig.pose.bones[bone]
    m = (rig.matrix_world @ pb.matrix)
    q = m.to_3x3().col[1].normalized().rotation_difference(Vector(direction).normalized())
    w = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4() @ m.to_3x3().to_4x4()
    pb.matrix = rig.matrix_world.inverted() @ w
    bpy.context.view_layer.update()


for i in range(18):
    a = 2 * math.pi * i / 18
    for s, sx in (("Left", 1), ("Right", -1)):
        k = math.sin(a + (0 if sx > 0 else .5))
        point(s + "UpLeg", (sx * .10, 0, -1))
        point(s + "Leg", (sx * .02, .02, -1))
        point(s + "Arm", (sx * (.50 - .12 * k), -.18, .86))
        point(s + "ForeArm", (sx * (.10 + .20 * k), -.22 + .16 * k, 1))
        point(s + "Hand", (sx * (.05 + .25 * k), -.15, 1))
    h = hips()
    snap(f"cheer_{i:02d}", Vector((h.x, h.y, 0)))
bpy.data.libraries.write(root + "/v3/people.blend", {*keep, mat}, fake_user=True)
print("ORANG", len(keep), "muka", len(keep[0].polygons), "siklus", L, "langkah", round(stride, 2), "m; tinggi", round(max(v.co.z for v in keep[0].vertices), 2))
