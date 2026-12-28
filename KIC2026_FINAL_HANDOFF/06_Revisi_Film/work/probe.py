import bpy
from mathutils import Vector
s=bpy.context.scene
def v(x):
 try: return tuple(round(y,3) for y in x)
 except:return x
def nodes(nt):
 for n in nt.nodes:
  if n.type in {'BSDF_PRINCIPLED','BSDF_HAIR_PRINCIPLED','BUMP','GLARE','COLORBALANCE','LENSDIST','BSDF_GLOSSY','VOLUME_PRINCIPLED','EMISSION','BSDF_TRANSPARENT','MIX_SHADER','OUTPUT_MATERIAL','BACKGROUND'}:
   print(n.type,[(i.name,i.links[0].from_node.name if i.is_linked else v(getattr(i,'default_value',0))) for i in n.inputs if i.enabled and (i.is_linked or n.type!='BSDF_PRINCIPLED' or i.name in ['Metallic','Roughness','Base Color','Sheen Weight','Emission Strength','Anisotropic','Coat Weight'])])
for m in bpy.data.materials:
 if m.name.startswith(('bulu garuda','paruh garuda','mata garuda','KIC_CurtainWall_Blue','Senayan |','Kolosal |','KIC_Blue','Kaca biru','Lis emas','Marmer')) and (len(bpy.data.scenes)==1 or not '.' in m.name):
  print(m.name)
  if m.node_tree:nodes(m.node_tree)
nodes(s.compositing_node_group)
nodes(s.world.node_tree)
print('RENDER',s.cycles.max_bounces,s.cycles.transparent_max_bounces,s.cycles.volume_bounces,s.cycles.sample_clamp_indirect,s.render.resolution_percentage)
for o in s.objects:
 if o.name.startswith(('KIC_','Hero_Bird','Garuda','Shot','Tennis','LOC_','Pita','Serpihan','Awan','SCBD_0','Senayan','Bara','Kabut','Atmos','Menara |','Jakarta | meter','Monas | marmer')) and 'Traffic' not in o.name:
  print(o.name,o.type,v(o.matrix_world.translation),v(o.dimensions),o.hide_render,o.parent and o.parent.name, o.type=='LIGHT' and (o.data.energy,v(o.data.color)),o.animation_data and o.animation_data.action and o.animation_data.action.name,[(m.name,m.type) for m in o.modifiers])
r=next(o for o in s.objects if o.type=='ARMATURE')
print('BONES',list(r.data.bones.keys())[-65:])
for n in ['badan','kepala','atasR','atasL','bawahR','tanganR','t0R','t5Ru','jambul']:
 b=r.pose.bones[n];print(n,b.rotation_mode,v(b.bone.head_local),v(b.bone.tail_local),v(b.rotation_quaternion))
if len(bpy.data.scenes)==1:
 for f in [1,25,50,80,83,95,135,190,220,240,250,300,345,347,380,390,406,413,440,466,503]:
  s.frame_set(f)
  print('ACT',f,v(r.parent.location),v(r.parent.rotation_euler),v(r.pose.bones['atasR'].rotation_quaternion),s.camera.data.dof.aperture_fstop,v((r.matrix_world@r.pose.bones['kepala'].head)),v((r.matrix_world@r.pose.bones['t0Ru'].tail)))
 for o in list(bpy.data.collections['SCBD_Buildings'].objects)[:3]:
  print(o.name,v(o.location),v(o.dimensions),v(o.scale),len(o.data.polygons),[v(p.co) for p in o.data.vertices[:10]])
