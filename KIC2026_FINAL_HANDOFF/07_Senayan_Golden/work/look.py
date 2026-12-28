from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
for f in [347,362,380,397,407,415,431,440,458,478,503]:
 s.frame_set(f)
 c=s.camera
 h=O['Garuda_Rig']
 print('CAM',f,fmt(c.location),fmt(c.matrix_world.to_quaternion()@V((0,0,-1))),fmt(view(s,c,h.matrix_world@h.pose.bones['kepala'].head)),fmt(view(s,c,V((141.67,129.7,10.59)))),fmt(view(s,c,c.location+V((-.57,-1,.29))*250)))
for col in bpy.data.collections:
 print(col.name,len(col.objects),list(col.objects.keys())[:10])
for o in s.objects:
 if o.type=='MESH' and not o.hide_render and o.users_collection[0].name not in ('SCBD_Buildings','KIC | Malam SCBD') and not o.name.startswith(('Senayan','KIC_Traffic','Monas','Trotoar')):
  print(o.name,fmt(o.dimensions),o.active_material and o.active_material.name)
for o in s.objects:
 if o.type=='LIGHT' and not o.hide_render and not o.name.startswith(('Sorot','Malam','Monas')): print(o.name,o.data.energy,fmt(o.location),fmt(o.data.color),o.data.size if o.data.type=='AREA' else 0)
print('SCBD',[(o.name,o.type,o.hide_render,o.parent and o.parent.name) for o in bpy.data.collections['KIC | Malam SCBD'].objects[:6]])
