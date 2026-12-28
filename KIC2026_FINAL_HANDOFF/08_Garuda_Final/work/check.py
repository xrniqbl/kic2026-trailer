from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
import numpy as np
from collections import Counter
r=O['Garuda_Rig']
c=O['Shot Awan']
print('wing',list(r.pose.bones.keys())[20:69])
for f in range(1,84,4):
 s.frame_set(f)
 print(f,'C',fmt(c.location),fmt(c.matrix_world.to_quaternion()@V((0,0,-1))),'ARM',fmt(r.matrix_world.translation),'R',fmt(r.matrix_world@r.pose.bones['tanganR'].head),round((r.pose.bones['atasR'].rotation_quaternion@V((1,0,0))).z,2))
print('trees')
for o in s.objects:
 if o.name.startswith('Pohon plaza'):
  vs=[o.matrix_world@v.co for v in o.data.vertices]
  print(o.name,fmt(o.location),fmt(o.dimensions),len(vs),round(min(v.z for v in vs),2),round(max(v.z for v in vs),2),[m.name for m in o.data.materials])
print('mark',[(i.frame,i.camera and i.camera.name) for i in s.timeline_markers])
print('cloud shaders:',[(x.name,x.hide_render,x.animation_data and x.animation_data.action.name) for x in s.objects if x.name.startswith(('Cumulus','Monas tugu','Menara bertingkat 1','Shot','Gelombang','Garuda','KIC_BlueHour'))])
print(c.data.shift_x,c.data.shift_y,c.data.lens)

