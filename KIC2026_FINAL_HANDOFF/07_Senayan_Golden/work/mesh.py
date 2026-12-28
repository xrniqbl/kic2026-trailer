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
s.frame_set(440)
dg=bpy.context.evaluated_depsgraph_get()
g=O['Garuda'].evaluated_get(dg)
m=g.data
vertices=np.empty((len(m.vertices),3),np.float32)
m.vertices.foreach_get('co',vertices.ravel())
w=np.array(g.matrix_world);pos=vertices@w[:3,:3].T+w[:3,3]
for i,mat in enumerate(m.materials):
 if i==0:continue
 ids=list(set(v for p in m.polygons if p.material_index==i for v in p.vertices))
 if not ids:continue
 print(mat.name,len(ids),'min',fmt(pos[ids].min(0)),'max',fmt(pos[ids].max(0)),'center',fmt(pos[ids].mean(0)))
 if mat.name.startswith('mata garuda'):
  for sign in [-1,1]:
   id2=[v for v in ids if (vertices[v,0]*sign)>0]
   if id2:print('Eye',sign,fmt(pos[id2].mean(0)))
print('min foot',fmt(pos[pos[:,2].argmin()]))
print('roof',[(o.name,min((o.matrix_world@v.co).z for v in o.data.vertices),max((o.matrix_world@v.co).z for v in o.data.vertices)) for o in s.objects if o.name in ('Senayan atap membran','Senayan busur atap')])
print('head',(O['Garuda_Rig'].matrix_world@O['Garuda_Rig'].pose.bones['kepala'].matrix))
