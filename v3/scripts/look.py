"""Lihat desain hero cepat tanpa simulasi kain. Pakai: look.py -- <folder_proyek> <keluaran>"""
import math,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import hero as H0
root,out=sys.argv[-2:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
s=bpy.context.scene; s.render.fps=24; H=H0.build(root,3); s.frame_set(1); s.render.engine="BLENDER_EEVEE"; s.eevee.taa_render_samples=24; s.eevee.use_raytracing=True; s.view_settings.view_transform="AgX"
s.render.resolution_x,s.render.resolution_y=480,720; w=s.world or bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; e=w.node_tree.nodes.new("ShaderNodeTexEnvironment"); e.image=bpy.data.images.load(root+"/v3/dl/polyhaven/autumn_forest_04/autumn_forest_04.hdr"); w.node_tree.links.new(e.outputs[0],w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value=.5; s.render.film_transparent=True
c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera=c; c.data.lens=60; h=(H["rig"].matrix_world@H["rig"].pose.bones["Hips"].matrix).translation
for p,col,en in (((-2.2,-2.4,1.6),(1,.85,.68),150),((2.4,1.8,1.8),(.6,.75,1),240)):
    d=bpy.data.lights.new("l","AREA"); d.energy,d.color,d.size=en,col,1.4; o=bpy.data.objects.new("l",d); s.collection.objects.link(o); o.location=h+Vector(p); o.rotation_euler=(-Vector(p)).to_track_quat("-Z","Y").to_euler()
for i,(off,z) in enumerate((((.9,-4.3,.2),0),((4.3,.5,.2),0),((-.5,4.3,.3),0),((.35,-1.45,.62),.60),((-.45,-1.4,.72),.71))):
    c.data.lens=60 if i<4 else 130
    c.location=h+Vector(off); t=h+Vector((0,0,z)); c.rotation_euler=(t-c.location).to_track_quat("-Z","Y").to_euler(); s.render.filepath=f"{out}/look_{i}.png"; bpy.ops.render.render(write_still=True)
print("DONE")
