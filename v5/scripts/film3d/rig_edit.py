"""Rangka animasi skala meter v5f untuk penyuntingan gerak dan pertukaran FBX."""
from pathlib import Path
import sys,math
import bpy,numpy as np
from mathutils import Matrix,Vector as V
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
import garuda as g
import anatomi
from kamera import orbit
root=here.parents[2]
out=root/'out'/'rig-garuda-v5f'
out.mkdir(exist_ok=True)
data=root/'v5'/'film3d'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.fps=60
scene.render.resolution_x,scene.render.resolution_y=1920,1080
scene.frame_start=1
scene.frame_end=720
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
J,d=anatomi.model()
T=d['tulang']
cache=np.load(data/'lintas.npz')
B=cache['bones']
P=cache['p']*10
time=np.arange(1,721)
scale=8.6
me=bpy.data.meshes.new('Garuda')
me.from_pydata([tuple(p*scale) for p in np.array(J.v)],[],J.f)
me.polygons.foreach_set('use_smooth',[True]*len(J.f))
uv=me.uv_layers.new(name='uv')
idx=np.empty(len(me.loops),'i4')
me.loops.foreach_get('vertex_index',idx)
uv.data.foreach_set('uv',np.array(J.uv,'f4')[idx].ravel())
me.attributes.new('sifat','FLOAT_COLOR','POINT').data.foreach_set('color',np.array(J.sifat,'f4').ravel())
for name,c,metal in [('Bulu',(.034,.026,.023),0.),('Kulit',(.013,.009,.008),0.),('Keratin',(.27,.11,.018),.15),('Iris',(.85,.35,.026),.23),('Ekor',(.023,.019,.028),0.),('Perunggu',(.69,.32,.055),.76)]:
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    m.metallic=metal
    m.roughness=.51-.28*metal
    me.materials.append(m)
me.polygons.foreach_set('material_index',J.mat)
def link(name,data):
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    return o
o=link('Garuda',me)
arm=bpy.data.armatures.new('GarudaRig')
rig=link('Armature',arm)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
r=arm.edit_bones.new('Root')
r.head,r.tail=(0,0,0),(0,1,0)
for n,p in T.items():
    b=arm.edit_bones.new(n)
    b.head,b.tail=p*scale,p*scale+V((0,.74,0))
    b.parent=r
bpy.ops.object.mode_set(mode='OBJECT')
groups={n:o.vertex_groups.new(name=n) for n in T}
for i,w in enumerate(J.bobot):
    for n,k in w:
        if k>0:groups[n].add([i],float(k),'REPLACE')
o.parent=rig
o.modifiers.new('Skin','ARMATURE').object=rig
def quat(mats):
    q=np.array([tuple(Matrix(m.tolist()).to_quaternion()) for m in mats])
    q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1,1))[:,None]
    return q
g.kunci(rig,'pose.bones["Root"].location',time,P)
for j,(n,p) in enumerate(T.items()):
    pb=rig.pose.bones[n]
    pb.rotation_mode='QUATERNION'
    mats=B[:,j,:3,:3]/.86
    origin=np.array(p)*scale
    location=B[:,j,:3,3]*10-P+mats@origin-origin
    g.kunci(rig,f'pose.bones["{n}"].location',time,location)
    g.kunci(rig,f'pose.bones["{n}"].rotation_quaternion',time,quat(mats))
print('rig',len(arm.bones),len(J.v),flush=True)
cam=link('Kamera',bpy.data.cameras.new('Lensa'))
cam.data.sensor_width=36
cam.data.clip_end=5000
cam.rotation_mode='QUATERNION'
scene.camera=cam
loc,rot,lens=[],[],[]
for i in range(720):
    shot,eye,aim,f,_=orbit(i/60)
    loc.append(eye*10)
    rot.append(np.array(V(aim-eye).to_track_quat('-Z','Y').to_matrix()))
    lens.append([f])
g.kunci(cam,'location',time,loc)
g.kunci(cam,'rotation_quaternion',time,quat(rot))
g.kunci(cam.data,'lens',time,lens)
for i,n in enumerate(['Awan','Monas','SCBD','Senayan']):scene.timeline_markers.new(n,frame=i*180+1)
for i in (0,150,270,420,590,715):
    scene.frame_set(i+1)
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    errors=[]
    for k in range(0,len(J.v),353):
        target=sum((B[i,list(T).index(n)]@np.r_[J.v[k],1.])[:3]*w*10 for n,w in J.bobot[k])
        errors.append(np.linalg.norm(target-np.array(mesh.vertices[k].co)))
    print('Frame',i+1,'max error meters',max(errors),flush=True)
    assert max(errors)<.003
scene.frame_set(144)
rig.hide_set(True)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Garuda-gerak.blend'))
rig.hide_set(False)
scene.frame_set(1)
bpy.ops.export_scene.fbx(filepath=str(out/'Garuda-gerak.fbx'),object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0.,bake_anim_step=1.,apply_unit_scale=True,use_mesh_modifiers=False)

