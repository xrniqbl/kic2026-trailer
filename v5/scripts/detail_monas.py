"""Lapisan transparan monumen, relief pelataran, dan lampu taman. Kamera sama seperti orbit_monas."""
import bpy, math, sys, random
from pathlib import Path
from mathutils import Vector as V
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'v5/scripts'))
import jakarta as j, kertas
dest=root/'v5/garuda_cut/cawan'
dest.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=kertas.setup(1920,8)
s.world=bpy.data.worlds.new('senja')
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.compression=16
s.render.use_motion_blur=False
s.eevee.use_raytracing=False
s.eevee.shadow_ray_count=1
s.eevee.shadow_step_count=3
s.view_settings.exposure=-.36
x,y=j.MONAS
j.UDARA=(.021,.031,.066)
j.monas()
for o in list(bpy.data.objects):
    if o.type=='LIGHT':o.data.energy=115
    if o.name=='monas':
        o.scale=(1.045,1.045,1.)
        o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.048
    if o.name=='monas.001':
        o.scale=(1.10,1.10,1.001)
        m=o.data.materials[0].node_tree.nodes['Principled BSDF']
        m.inputs['Emission Color'].default_value=(1,.28,.008,1)
        m.inputs['Emission Strength'].default_value=2.25
j.lampu('AREA',(x-9,y+4,15),(x,y,6),(.53,.69,1.),1020,5)
j.lampu('AREA',(x+7,y-5,9),(x,y,4),(1,.63,.33),390,3)
j.lampu('POINT',(x,y,12.6),(x,y,0),(1,.45,.035),39,.7)
stone=j.polos('andesit',(.16,.155,.18),.85,0,(.43,.40,.36),.08)
rim=j.polos('cahaya',(.65,.39,.08),.55,0,(1,.60,.22),1.85)
shade=j.polos('bayang',(.03,.021,.02),.84,0,(.17,.17,.22),.05)
def ring(r,z,h,m):
    a=j.putar('segi',[(r*1.414,z),(r*1.414,z+h)],(x,y),m,4)
    a.rotation_euler.z=math.pi/4
for r,z,h,m in [(42,0,2.7,stone),(42,2.6,.28,rim),(23.7,16.9,1.87,stone),(23.7,18.77,.26,rim),(5.8,114.87,2.42,shade),(5.9,117.29,.42,rim),(5.85,114.8,.24,rim)]:
    ring(r,z,h,m)
for k in range(6):
    r=46-k*.68
    a=j.putar('undakan',[(r*1.414,.34+.42*k),(r*1.414,.76+.42*k),((r-.74)*1.414,.76+.42*k)],(x,y),stone,4)
    a.rotation_euler.z=math.pi/4
r=random.Random(52)
verts,faces=[],[]
def point(u,v,z,a):
    c=len(verts)
    verts.extend([(x+u+du*a,y+v+dv*a,z+dz*a) for du,dv,dz in [(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)]])
    for i in range(4):
        for q in (4,5):faces.append((c+i,c+(i+1)%4,c+q))
for i in range(4):
    a=math.pi/2*i
    for k in range(25):
        u=(k/24-.5)*1.14
        point(.585*math.cos(a)-u*math.sin(a),.585*math.sin(a)+u*math.cos(a),11.61,.012)
    for k in range(90):
        for b in [-1,1]:
            u=8+k*.37
            v=b*(.84+max(u-25,0)*.65)
            point(u*math.cos(a)-v*math.sin(a),u*math.sin(a)+v*math.cos(a),1.39,r.uniform(.022,.063))
for k in range(1300):
    a=r.uniform(0,math.pi*2)
    u=r.choice([15,23,36])+r.gauss(0,.085)
    if r.random()<.25:continue
    point(math.cos(a)*u,math.sin(a)*u,1.36,r.uniform(.014,.049))
me=bpy.data.meshes.new('taman')
me.from_pydata(verts,[],faces)
me.materials.append(j.polos('lilin',(.86,.57,.17),.6,0,(1,.56,.24),5.8))
bpy.context.collection.objects.link(bpy.data.objects.new('taman',me))
cam=bpy.data.objects.new('orbit',bpy.data.cameras.new('orbit'))
bpy.context.collection.objects.link(cam)
s.camera=cam
cam.data.clip_end=3000
cam.data.lens=39
for i in [44,0,89]+list(range(90)):
    f=dest/f'{i:04}.png'
    if f.exists():continue
    t=i/90
    a=2.35-t*1.73
    r=54-9*t
    cam.location=(x+math.cos(a)*r,y+math.sin(a)*r,25-6*t)
    target=V((x,y,9.5))+V((-math.sin(a),math.cos(a),0))*(7.8-3*t)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)
