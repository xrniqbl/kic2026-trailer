"""Plate Monas 3D. Blender -b --factory-startup -P v5/scripts/orbit_monas.py"""
import sys, os, math
from pathlib import Path
import bpy
from mathutils import Vector as V
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'v5/scripts'))
import jakarta as j, kertas
dest=root/'v5/garuda_cut/merdeka'
dest.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=kertas.setup(1920,5)
s.world=bpy.data.worlds.new('senja')
s.render.use_motion_blur=False
s.eevee.use_raytracing=False
s.eevee.shadow_ray_count=1
s.eevee.shadow_step_count=3
s.view_settings.exposure=.48
j.malam(root.as_posix())
j.UDARA=(.025,.048,.103)
w=j.bangun(root.as_posix())
x,y=j.MONAS
# Lapangan terbuka di sekitar tugu, berkas lampu dan garis pelataran
m=j.polos('plaza',(.33,.27,.23),.6,0,(.54,.46,.29),.085)
g=j.polos('lampu taman',(.18,.1,.03),.45,0,(1,.47,.12),3)
for i in range(4):
    a=i*math.pi/2
    for b in (-1,1):
        for k in range(1,22):
            r=3.1+k*.76
            px,py=x+r*math.cos(a)-b*.68*math.sin(a),y+r*math.sin(a)+b*.68*math.cos(a)
            j.putar('lampu',[(.22,1.35),(.18,2.2),(.01,2.4)],(px,py),g,6)
for r in (65,72,80):
    j.putar('tepi',[(r,.5),(r+.28,.5)],(x,y),g,96)
j.putar('pelataran',[(.01,.32),(82,.32)],(x,y),m,96)
for o in bpy.data.objects:
    if o.name.startswith('pohon jakarta'):
        import numpy as np
        a=np.empty(len(o.data.vertices)*3,'f')
        o.data.vertices.foreach_get("co",a)
        p=a.reshape((-1,42,3))
        u,v=(p[:,:,:2].mean(1)-[x,y]).T
        p[(u*u+v*v<90) | ((np.minimum(abs(u),abs(v))<1.4)&(u*u+v*v<420)),:,2]-=5
        o.data.vertices.foreach_set('co',a)
    if o.name.startswith('kota jauh'):o.hide_render=True
cam=bpy.data.objects.new('orbit',bpy.data.cameras.new('orbit'))
bpy.context.collection.objects.link(cam)
s.camera=cam
cam.data.clip_end=3000
cam.data.lens=39
for i in [0,44,89]+list(range(90)):
    f=dest/f'{i:04}.jpg'
    if f.exists():continue
    t=i/90
    a=2.35-t*1.73
    r=54-9*t
    cam.location=(x+math.cos(a)*r,y+math.sin(a)*r,25-6*t)
    target=V((x,y,9.5))+V((-math.sin(a),math.cos(a),0))*(7.8-3*t)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    w.outputs[0].default_value=10+i/30
    s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)
