import bpy, collections
def v(x):return tuple(round(y,3) for y in x)
for s in bpy.data.scenes:
 bpy.context.window.scene=s
 print('SCENE',s.name,s.frame_current,s.frame_end,s.render.fps,s.render.engine,s.cycles.samples,s.render.use_motion_blur,s.render.motion_blur_shutter,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,len(s.objects))
 print('MARK',[(m.frame,m.name,m.camera and m.camera.name) for m in s.timeline_markers])
 print('CAM',[(o.name,v(o.location),o.data.lens,o.data.dof.use_dof,o.data.dof.focus_distance,o.data.dof.focus_object and o.data.dof.focus_object.name,o.data.dof.aperture_fstop,[c.type for c in o.constraints]) for o in s.objects if o.type=='CAMERA'])
 print('LIGHT',[(o.name,o.data.type,round(o.data.energy,2),v(o.location)) for o in s.objects if o.type=='LIGHT'][:18])
 print('ARM',[(o.name,v(o.location),v(o.scale),o.parent and o.parent.name,len(o.data.bones),list(o.data.bones.keys())[:22]) for o in s.objects if o.type=='ARMATURE'])
 print('OBJ',[(o.name,len(o.data.vertices),v(o.location),o.parent and o.parent.name) for o in s.objects if o.type=='MESH' and len(o.data.vertices)>20000][:30])
 print('COL',collections.Counter([o.users_collection[0].name for o in s.objects if o.users_collection]))
 print('COMP',[(n.name,n.type) for n in s.compositing_node_group.nodes] if s.compositing_node_group else None)
 if s.frame_end>100:
  for f in range(1,s.frame_end+1,24):
   s.frame_set(f)
   print(f,s.camera.name,v(s.camera.matrix_world.translation),v(s.camera.matrix_world.to_euler()),[(v(o.matrix_world.translation),v(o.matrix_world.to_euler())) for o in s.objects if o.type=='ARMATURE'])
print('MATS', list(bpy.data.materials.keys())[:140])
