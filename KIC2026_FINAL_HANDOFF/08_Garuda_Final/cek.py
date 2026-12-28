"""Audit the actual evaluated mesh against the active camera in each shot."""
import bpy, numpy as np, math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent/'work'
night=len(bpy.data.scenes)==1
s=bpy.data.scenes[0 if night else 4]
bpy.context.window.scene=s
rig=next(o for o in s.objects if o.type=='ARMATURE')
bird=next(o for o in s.objects if o.type=='MESH' and o.parent==rig and len(o.data.vertices)>200000)
assert len(rig.data.bones)==206
N=len(bird.data.vertices)
xyz=np.empty((N,3),np.float32)
last=None
rows=[]
prefix='Final'
logo= s.world.node_tree.nodes['HOK | Logo asli']
assert logo.image.packed_file and logo.image.size[0]==7358
fx_nodes=[n for n in s.world.node_tree.nodes if n.bl_idname=='ShaderNodeCombineXYZ' and all(not i.is_linked for i in n.inputs)]
cloud=bpy.data.materials['Cumulus | Arus sayap']
controllers=[next(n for n in cloud.node_tree.nodes if n.label==k) for k in ['Badan','Ujung kanan','Ujung kiri']]
actual=np.loadtxt(root/'Sayap.csv',delimiter=',')
assert len(fx_nodes)==3, [n.name for n in fx_nodes]
assert len(actual)==83
bounds=[]
def vec(node):return [float(v.default_value) for v in node.inputs]

exposure=[]
for f in range(1,s.frame_end+1):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    obj=bird.evaluated_get(dg)
    obj.data.vertices.foreach_get('co',xyz.ravel())
    cam=s.camera
    if f<=64:
        lp=s.world.node_tree.nodes['HOK | Kemunculan'].outputs[0].default_value
        transform=np.array([vec(n) for n in fx_nodes])
        inv=np.linalg.inv(transform)
        for i in [-.525,.525]:
            for j in [-.525,.525]:
                direction=Vector(inv@np.array([i,j,1.]))
                if direction.dot(cam.matrix_world.to_quaternion()@Vector((0,0,-1)))<0:direction.negate()
                from bpy_extras.object_utils import world_to_camera_view
                u,v,d=world_to_camera_view(s,cam,cam.location+direction*90)
                bounds.append((u,v))
        exposure.append(lp)
    if f<=82:
        assert np.max(np.abs(np.array([vec(n) for n in controllers]).ravel()-actual[f-1,1:10]))<.001
        assert not bpy.data.objects['Awan | Lapisan 0'].hide_render
    if f>82:
        assert bpy.data.objects['Awan | Lapisan 0'].hide_render
    assert cam.name==('Shot Awan' if f<=82 else 'Shot Kota' if f<=346 else 'Shot Stadion')
    if f in (1,12,23,32,49,63,82,83,250,346,347,407,440,503):
        print('FX',f,cam.name,'cloud shells',sum(1 for o in s.objects if o.name.startswith('Pusaran') and not o.hide_render),
              'SCBD',sum(1 for o in bpy.data.collections['SCBD_Buildings'].objects if not o.hide_render),
              'Senayan',not bpy.data.objects['Senayan | 20 menara utama'].hide_render,flush=True)
    assert bpy.data.objects['Senayan | 20 menara utama'].hide_render==(f<=346)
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
    if f%60==0:print('verified',f,flush=True)
r=np.array(rows)
np.savetxt(root/(prefix+'.csv'),r,delimiter=',',fmt='%.5f',header='frame,left,top,right,bottom,head_x,head_y,cam_deg,near,focus_error')
print('Logo bounds incl 2.5% padding',np.min(bounds,0),np.max(bounds,0))
assert np.min(bounds)>0 and np.max(bounds)<1
print('Packed HOK',bpy.data.images['logohokapi.png'].packed_file.size)
print('MIN',r.min(axis=0),'MAX',r.max(axis=0),'Worst frame',r.argmax(axis=0)+1)
print('OUT',r[(r[:,1:3].min(axis=1)<0)|(r[:,3:5].max(axis=1)>1),0])
print('Missing',[(i.name,i.filepath) for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()])

assert max(exposure)>.9 and exposure[-1]<.01
assert len(rows)==503 and min(r[:,1:].min(axis=0)[:2])>0 and r[:,3:5].max()<1
