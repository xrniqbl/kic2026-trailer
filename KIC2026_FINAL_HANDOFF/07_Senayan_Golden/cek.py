"""Audit the actual evaluated mesh against the active camera in each shot."""
import bpy, numpy as np, math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent/'work'
night=True
s=bpy.data.scenes[0 if night else 4]
bpy.context.window.scene=s
rig=next(o for o in s.objects if o.type=='ARMATURE')
bird=next(o for o in s.objects if o.type=='MESH' and o.parent==rig and len(o.data.vertices)>200000)
assert len(rig.data.bones)==206
N=len(bird.data.vertices)
xyz=np.empty((N,3),np.float32)
last=None
rows=[]
prefix='Senayan'
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    obj=bird.evaluated_get(dg)
    obj.data.vertices.foreach_get('co',xyz.ravel())
    cam=s.camera
    assert cam.name=='Shot Stadion'
    assert len(s.objects['Garuda'].data.vertices)==261066
    view=cam.matrix_world.inverted()
    p=cam.calc_matrix_camera(dg,x=1920,y=1080)
    tr=np.array(p@view@obj.matrix_world,dtype='f')
    x,y,z=xyz.T
    def coord(v):return v[0]*x+v[1]*y+v[2]*z+v[3]
    depth=coord(tr[3])
    a=.5+.5*coord(tr[0])/depth
    b=.5-.5*coord(tr[1])/depth
    head=view@(rig.matrix_world@rig.pose.bones['kepala'].head)
    ndc=p@head.to_4d()
    rot=cam.matrix_world.to_quaternion()
    step=math.degrees(2*math.acos(min(1,abs(rot.dot(last))))) if last is not None and cam==previous else 0
    rows.append([f,a.min(),b.min(),a.max(),b.max(),.5+.5*ndc.x/ndc.w,.5-.5*ndc.y/ndc.w,step,depth.min(),abs(-head.z-cam.data.dof.focus_distance)])
    last=rot
    previous=cam
    if False and f in (82,83,250,346,347,413,440,503,324):
        img=np.zeros((180,320),dtype=np.uint8)
        img[np.clip((b*180).astype(int),0,179),np.clip((a*320).astype(int),0,319)]=255
        (root/(prefix+str(f)+'.pgm')).write_bytes(b'P5\n320 180\n255\n'+img.tobytes())
    if f%60==0:print('verified',f,flush=True)
r=np.array(rows)
np.savetxt(root/(prefix+'.csv'),r,delimiter=',',fmt='%.5f',header='frame,left,top,right,bottom,head_x,head_y,cam_deg,near,focus_error')
assert len(rows)==157 and r[:,1:3].min()>0 and r[:,3:5].max()<1
print('MIN',r.min(axis=0),'MAX',r.max(axis=0),'Worst frame',r.argmax(axis=0)+1)
print('OUT',r[(r[:,1:3].min(axis=1)<0)|(r[:,3:5].max(axis=1)>1),0])
print('Missing',[(i.name,i.filepath) for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()])

