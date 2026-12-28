from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
for o in s.objects:
 if o.name.startswith(('Senayan ','Taman Senayan','Malam interior')) and o.type=='MESH':
  vs=[o.matrix_world@v.co for v in o.data.vertices]
  print(o.name,fmt(o.matrix_world.to_euler()),len(vs),round(min(v.z for v in vs),3),round(max(v.z for v in vs),3),[m.name for m in o.data.materials],fmt(sum(vs,V())/len(vs)))
for n in ['GBK | Atap putih','Senayan | Busur putih','GBK | Plaza basah','Senayan | Sirip aluminium','Senayan | Lantai plaza','Malam | Interior lobi','Malam | Kaca lobi']:
 m=bpy.data.materials.get(n)
 if m:
  print(n,[(p.name,[(i.name,i.is_linked,str(i.default_value)[:30]) for i in p.inputs if i.name in ('Base Color','Emission Strength','Roughness','Specular IOR Level','Coat Weight')]) for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED'])
print('dust',[(n, O[n].hide_render,O[n].animation_data and O[n].animation_data.action) for n in ('Gelombang debu','Serpihan')])
