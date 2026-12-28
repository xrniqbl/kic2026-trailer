"""Tangan dari dekat. Pakai: handcheck.py -- <folder_proyek> <keluaran> <frame,frame,...>"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import hero as H0
root,out,fr=sys.argv[-3:]; fr=[int(x) for x in fr.split(",")]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
s=bpy.context.scene; s.render.fps=24; H=H0.build(root,max(fr)+1); rig=H["rig"]
s.render.engine="BLENDER_EEVEE"; s.eevee.taa_render_samples=12; s.render.resolution_x=s.render.resolution_y=420
w=s.world or bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.5,.5,.55,1)
H["cape"].hide_render=True
c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera=c; c.data.lens=70
L=bpy.data.objects.new("l",bpy.data.lights.new("l","SUN")); L.data.energy=2; L.rotation_euler=(.9,.2,-.5); s.collection.objects.link(L)
B=rig.data.bones
for f in fr:
    s.frame_set(f)
    for side,sx in (("Left",1),("Right",-1)):
        a,h=rig.pose.bones[side+"ForeArm"],rig.pose.bones[side+"Hand"]; th=B[("L" if sx>0 else "R")+"Thumb"]; b=B[side+"Hand"]
        al=(b.tail_local-b.head_local).normalized(); ac=th.tail_local-b.head_local; ac=(ac-al*ac.dot(al)).normalized(); pm=al.cross(ac)*sx
        R=h.matrix.to_3x3().normalized()@b.matrix_local.to_3x3().normalized().inverted()
        print("CEK",f,side,"diam: arah",[round(x,2) for x in al],"jempol",[round(x,2) for x in ac],"telapak",[round(x,2) for x in pm],"| pose: arah",[round(x,2) for x in R@al],"telapak",[round(x,2) for x in R@pm],"lengan",[round(x,2) for x in (h.head-a.head).normalized()])
        p=rig.matrix_world@h.head+Vector((0,0,-.05))
        for k,off in enumerate((Vector((sx*1,-.15,.05)),Vector((sx*.1,-1,.05)))):
            c.location=p+off; c.rotation_euler=(-off).to_track_quat("-Z","Y").to_euler(); s.render.filepath=f"{out}/hc_{f:03d}_{side}_{k}.png"; bpy.ops.render.render(write_still=True)
