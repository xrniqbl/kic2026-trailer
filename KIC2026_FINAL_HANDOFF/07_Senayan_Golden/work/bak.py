from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
ob=O['Senayan bak tanaman']
pts=[ob.matrix_world@v.co for v in ob.data.vertices]
print([fmt(v) for v in pts[:18]])
print([fmt(sum(pts[i:i+8],V())/8) for i in range(0,len(pts),8)][:22])
for o in s.objects:
 if o.name.startswith(('KIC_Hero','Tepi hangat','Garuda |')):
  print(o.name,fmt(o.matrix_world.translation),o.data.energy,o.data.size,o.data.specular_factor)
for name in ['bulu garuda.003','mata garuda.003']:
 t=bpy.data.materials[name].node_tree
 print([(n.name,n.type,[(i.name,i.default_value) for i in n.inputs if i.type=='VALUE' and not i.is_linked][:5]) for n in t.nodes if n.type=='BSDF_PRINCIPLED'])
print (s.cycles.sample_clamp_direct)

