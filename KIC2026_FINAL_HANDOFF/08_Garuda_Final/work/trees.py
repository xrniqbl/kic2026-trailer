from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
from collections import Counter
for name in ('Pohon plaza','Pohon plaza.002','Pohon plaza.004','Pohon plaza.047'):
 o=O[name]
 print(name,fmt(o.scale),fmt(o.rotation_euler),o.data.name)
 m=o.data
 print(Counter((len(p.vertices),p.material_index) for p in m.polygons))
 print([(fmt(p.center),fmt(p.normal),round(p.area,4)) for p in [p for p in m.polygons if p.material_index==1][:7]])
 print('local',fmt(o.bound_box[0]),fmt(o.bound_box[6]))
for m in bpy.data.materials:
 if m.name.startswith('GBK | Daun') or m.name.startswith('GBK | Plaza'):
  print(m.name,[(n.name,[(i.name,i.is_linked) for i in n.inputs if i.name in ('Base Color','Roughness','Normal','Alpha','Emission Strength')]) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'])
for o in s.objects:
 if o.name.startswith('Tiang lampu') and o.location.y>125:print(o.name,fmt(o.location))

