import bpy
from mathutils import Vector
s=bpy.context.scene
for o in s.objects:
 if o.name in ['Hero_Bird','Garuda_Rig','Shot Kota','Shot Awan','Shot Stadion','Senayan talang','Senayan gelang','Senayan balok keliling'] or (o.type=='MESH' and o.active_material and 'Awan' in o.active_material.name):
  print(o.name,o.rotation_mode,[(c.type,c.target and c.target.name) for c in o.constraints],o.delta_location[:],o.delta_rotation_euler[:],o.location[:],o.scale[:])
  if o.type=='MESH':print('bbox',[(round(z,2)) for z in [min((o.matrix_world@Vector(v)).z for v in o.bound_box),max((o.matrix_world@Vector(v)).z for v in o.bound_box)]],[(v.co[:]) for v in o.data.vertices[:3]])
  if o.animation_data and o.animation_data.action:
   a=o.animation_data.action
   print([(c.data_path,len(c.keyframe_points)) for c in a.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves][:12])
  if o.type=='CAMERA':print('cam',o.data.shift_x,o.data.shift_y,o.data.sensor_width,o.data.animation_data)
for n in bpy.data.materials['bulu garuda.003'].node_tree.nodes:
 if n.type=='VALTORGB':print(n.name,[(round(e.position,2),[round(x,3) for x in e.color]) for e in n.color_ramp.elements])
print([o.name for o in s.objects if o.type=='LIGHT' and not o.hide_render and not o.name.startswith(('Sorot','Monas'))][:40])
