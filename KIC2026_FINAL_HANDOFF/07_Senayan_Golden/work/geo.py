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
for col in bpy.data.collections:
 if col.name.startswith(("KIC |","SCBD_")):
  print(col.name,Counter((o.name.split('.')[0][:8],o.type) for o in col.objects if not o.hide_render).most_common(9))
for o in s.objects:
 if not o.hide_render and o.type in ('MESH','EMPTY') and not o.name.startswith(('Monas','Senayan','Pohon','Menara','KIC_','Tennis','Lampu','Gedung','Atap','SCBD')) and o.users_collection[0].name not in ('SCBD_Buildings','KIC | Malam SCBD'): print(o.name,fmt(o.dimensions),o.active_material and o.active_material.name)
for m in O['Garuda'].data.materials:
 print(m.name,[(n.name,n.outputs[0].default_value) for n in m.node_tree.nodes if n.type=='VALUE'])
print([(n.type,n.name) for n in s.world.node_tree.nodes])
print(s.cycles.max_bounces,s.cycles.volume_bounces,s.cycles.use_light_tree)
