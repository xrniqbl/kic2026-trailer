from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)
for f,wh,pts in [(490,(640,360),[(x,148) for x in range(319,391,8)]),(440,(800,450),[(360,167),(370,166),(473,194),(489,184),(402,195),(346,175)])]:
 s.frame_set(f); O["Gelombang debu"].hide_viewport=True; bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 c=s.camera
 pr=c.calc_matrix_camera(dg,x=wh[0],y=wh[1]).inverted()
 for x,y in pts:
  d=pr@V((x*2/wh[0]-1,1-y*2/wh[1],0,1))
  d=c.matrix_world.to_quaternion()@d.xyz.normalized()
  ok,hit,n,id,o,w=s.ray_cast(dg,c.location,d)
  if ok:
   print(f,x,y,o.name,id,fmt(hit),fmt(n),o.evaluated_get(dg).data.materials[o.evaluated_get(dg).data.polygons[id].material_index].name if id!=-1 else None)
for m in O['Garuda'].data.materials:
 print(m.name,[(n.name,n.outputs[0].default_value) for n in m.node_tree.nodes if n.type=='VALUE'])
for o in s.objects:
 if o.type=='CURVE': print(o.name,o.hide_render,o.data.bevel_depth,o.active_material)


