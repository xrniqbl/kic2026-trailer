"""Uji impor ulang rig dan durasi di Blender."""
import bpy
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=60
bpy.ops.import_scene.fbx(filepath=str(root/'out'/'rig-garuda-v5f'/'Garuda-gerak.fbx'),anim_offset=0.)
arm=next(o for o in s.objects if o.type=='ARMATURE')
obj=next(o for o in s.objects if o.type=='MESH')
print(arm.name,len(arm.data.bones),obj.name,len(obj.data.vertices),s.render.fps,arm.animation_data.action.frame_range[:],flush=True)
assert len(arm.data.bones)==207
assert len(obj.data.vertices)==len(np.load(root/'v5/film3d/sayap.npz')['v'])
assert abs(arm.animation_data.action.frame_range[1]-720)<.01
p=np.load(root/'v5/film3d/lintas.npz')['p']
for i in [0,100,178,220,302,497,600,719]:
    s.frame_set(i+1)
    xyz=np.array((arm.matrix_world@arm.pose.bones['Root'].matrix).translation)
    error=np.linalg.norm(xyz-p[i]*10)
    print(i+1,xyz,error,flush=True)
    assert error<.003

