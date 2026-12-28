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
s.frame_set(440)
print(Counter((o.type,o.instance_type,o.hide_render,o.users_collection[0].name) for o in s.objects).most_common(24))
dg=bpy.context.evaluated_depsgraph_get()
print(Counter((o.parent and o.parent.name.split('.')[0][:18],o.object.name.split('.')[0][:18]) for o in dg.object_instances if o.is_instance).most_common(25))
for b in bpy.data.collections['SCBD_Buildings'].objects[:3]:print(b.name,b.hide_render,b.animation_data,b.users_collection)
for o in list(s.objects):
 if o.instance_type!='NONE' and not o.hide_render:
  print(o.name,o.instance_type,o.instance_collection)
  break
print('HERO',[(o.name,o.light_linking.receiver_collection) for o in s.objects if o.name.startswith("KIC_Hero")])
print('SUN',[(o.name,o.data.energy) for o in s.objects if o.type=='LIGHT' and not o.hide_render and not o.name.startswith(('Malam','Sorot'))])
