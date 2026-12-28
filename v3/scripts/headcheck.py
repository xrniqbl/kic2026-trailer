"""Audit kepala sampai leher. Pakai: blender -b <blend> --python headcheck.py -- <keluaran> <frame,...> <sudut derajat,...> [lebar]"""
import math,sys
import bpy
from mathutils import Vector
v=sys.argv[sys.argv.index("--")+1:]; out=v[0]; F=[int(x) for x in v[1].split(",")]; A=[int(x) for x in v[2].split(",")]; wd=float(v[3]) if len(v)>3 else .62
s=bpy.context.scene; rig=next(o for o in bpy.data.objects if o.type=="ARMATURE")
for o in list(bpy.data.objects):
    if o.type in("LIGHT","CAMERA"): bpy.data.objects.remove(o)
s.render.engine="BLENDER_EEVEE"; s.eevee.taa_render_samples=12; s.eevee.use_raytracing=False; s.render.resolution_x=s.render.resolution_y=480; s.render.film_transparent=False; s.render.use_motion_blur=False
s.view_settings.view_transform="AgX"; s.render.image_settings.file_format="JPEG"
w=s.world; w.node_tree.nodes["Background"].inputs[0].default_value=(.42,.44,.48,1)
for l in list(w.node_tree.nodes["Background"].inputs[0].links): w.node_tree.links.remove(l)
w.node_tree.nodes["Background"].inputs[1].default_value=.7
c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera=c; c.data.type="ORTHO"; c.data.ortho_scale=wd
L=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); L.data.energy=2.6; L.data.angle=.3; s.collection.objects.link(L)
for f in F:
    s.frame_set(f); b=rig.pose.bones["Head" if wd<1.2 else "Spine"]; h=rig.matrix_world@b.head
    for a in A:
        d=Vector((math.sin(math.radians(a)),-math.cos(math.radians(a)),.10)); c.location=h+d*3+Vector((0,0,.04)); c.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler()
        L.rotation_euler=(-(d+Vector((-.5*d.y,.5*d.x,.8)))).to_track_quat("-Z","Y").to_euler()
        s.render.filepath=f"{out}_{f:03d}_{a:03d}.jpg"; bpy.ops.render.render(write_still=True)
