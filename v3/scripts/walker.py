"""Hero berjalan berlatar transparan untuk lorong foto, tiga sudut kamera.
Pakai: blender -b v3/hero_test.blend --python walker.py -- <folder_proyek> <keluaran> <sampel> <langkah>"""
import math,os,sys,time
import bpy
from mathutils import Vector
root,out,samples,step=sys.argv[-4],sys.argv[-3],int(sys.argv[-2]),int(sys.argv[-1])
s=bpy.context.scene; s.render.engine="BLENDER_EEVEE"; s.eevee.taa_render_samples=samples; s.eevee.use_raytracing=True; s.view_settings.view_transform="AgX"; s.view_settings.look="AgX - Medium High Contrast"
s.render.resolution_x,s.render.resolution_y=1080,1080; s.render.film_transparent=True; s.render.use_persistent_data=True; s.render.image_settings.file_format="PNG"; s.render.image_settings.color_mode="RGBA"; s.render.image_settings.compression=30
w=s.world or bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; nt=w.node_tree; e=nt.nodes.new("ShaderNodeTexEnvironment"); e.image=bpy.data.images.load(root+"/assets/bg/studio.hdr"); nt.links.new(e.outputs[0],nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value=.35
rig=next(o for o in bpy.data.objects if o.type=="ARMATURE"); c=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera=c; c.data.lens=50
L=[]
for off,col,en in (((-2.0,-2.6,1.5),(1,.82,.62),170),((2.6,1.6,1.6),(.55,.45,1),330),((-2.4,1.8,1.2),(1,.55,.25),260)):
    d=bpy.data.lights.new("l","AREA"); d.energy,d.color,d.size=en,col,1.3; o=bpy.data.objects.new("l",d); s.collection.objects.link(o); L.append((o,Vector(off)))
F0,N=42,252; smooth=None; k=time.time()
def hip(f):
    s.frame_set(f); return (rig.matrix_world@rig.pose.bones["Hips"].matrix).translation.copy()
A,B=hip(F0),hip(F0+N-1)
for f in range(F0,F0+N,step):
    s.frame_set(f); u=(f-F0)/(N-1); h=A.lerp(B,u); h.z=(A.z+B.z)/2
    for o,v in L: o.location=h+v; o.rotation_euler=(-v).to_track_quat("-Z","Y").to_euler()
    for name,a0,a1,z,d in (("front",-.42,.10,.10,3.9),("side",-1.25,-.55,.25,4.0),("other",.40,1.10,.14,3.9)):
        a=a0+(a1-a0)*u; c.location=h+Vector((math.sin(a)*d,-math.cos(a)*d,z)); t=h+Vector((0,0,.02)); c.rotation_euler=(t-c.location).to_track_quat("-Z","Y").to_euler()
        s.render.filepath=f"{out}/{name}/{f-F0:04d}.png"; os.path.exists(s.render.filepath) or bpy.ops.render.render(write_still=True)
print("DONE",round(time.time()-k),"dtk")
