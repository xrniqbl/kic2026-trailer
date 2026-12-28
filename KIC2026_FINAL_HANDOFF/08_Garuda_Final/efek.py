from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)

import numpy as np
sys.path.insert(0,str(root.parent/'02_Scripts'/'garuda_source_updates'/'dependensi'))
from jakarta import Simpul
from mathutils import Quaternion
def ease(a,b,t):
    x=min(max((t-a)/(b-a),0),1)
    return x*x*(3-2*x)
def mul(a,b):return a*b
def key(o,k,v,f):
    setattr(o,k,v)
    o.keyframe_insert(k,frame=f)
def visibility(o,first,last):
    for f,off in [(first-1,True),(first,False),(last,False),(last+1,True)]:
        key(o,'hide_render',off,f)
        key(o,'hide_viewport',off,f)
def shader(nt):
    a=Simpul('Tmp')
    a.n,a.l=nt.nodes,nt.links
    bpy.data.materials.remove(a.m)
    return a
def active_cam(f,name):
    m=s.timeline_markers.new(name,frame=f)
    m.camera=O[name]
s.name='Garuda | Jakarta menuju Senayan'
s.frame_start=1
s.frame_end=503
s.render.filepath='//renders/Garuda-'
active_cam(1,'Shot Awan')
active_cam(83,'Shot Kota')
for o in list(s.objects):
    if o.name.startswith(('Senayan | 20','Senayan | Lapisan','Senayan | Hunian','Senayan | Tajuk','Senayan | Teras')):
        visibility(o,347,503)
    elif o.users_collection[0].name=='SCBD_Buildings' or o.name.startswith(('KIC_SCBD_','KIC_City_','SCBD |','Kota rendah','Kanopi Merdeka','Monas')):
        visibility(o,83,346)
    elif o.instance_type=='COLLECTION':
        visibility(o,83,346)
# retain golden color while adding separation between gold and cool shade
cb=s.compositing_node_group.nodes['Color Balance']
for name,vals in zip(['Lift','Gamma','Gain'],[(.963,1.002,1.025),(.994,1.007,1.014),(1.082,1.014,.934)]):
    next(i for i in cb.inputs if i.name==name and i.type=='RGBA').default_value=(*vals,1)
# Camera pushes in after the logo disperses.
c=O['Shot Awan']
for f,l,sx,sy in [(1,20.,.12,.068),(36,20.4,.12,.068),(57,22.,.075,.072),(82,25.6,0.,.094)]:
    key(c.data,'lens',l,f)
    key(c.data,'shift_x',sx,f)
    key(c.data,'shift_y',sy,f)
s.frame_set(30)
def camera_dir(u,v):
    a=c.data.view_frame(scene=s)
    return (c.matrix_world.to_quaternion()@a[2].lerp(a[1],u).lerp(a[3].lerp(a[0],u),v)).normalized()
logo_dir=camera_dir(.75,.69)
sun_dir=camera_dir(.555,.422)
right=c.matrix_world.to_quaternion()@V((1,0,0))
up=right.cross(logo_dir).normalized()
right=logo_dir.cross(up).normalized()
w=s.world.node_tree
a=shader(w)
h=a.h
bg=next(n for n in w.nodes if n.type=='BACKGROUND')
old=bg.inputs[0].links[0].from_socket
ray=a.buat('TexCoord').outputs['Normal']
def dot(vec):return a.buat('VectorMath',ray,tuple(-vec),operation='DOT_PRODUCT').outputs['Value']
def weight(name,keys):
    n=a.buat('Value')
    n.name=name
    for f,v in keys:key(n.outputs[0],'default_value',v,f)
    return n.outputs[0]
def noise(a,v,scale,rough=.58,dist=.38,detail=6):
    n=a.buat('TexNoise',v)
    for k,val in [('Scale',scale),('Roughness',rough),('Distortion',dist),('Detail',detail)]:n.inputs[k].default_value=val
    return n.outputs[0]
x,y,z=[dot(V(v)) for v in [(1,0,0),(0,1,0),(0,0,1)]]
uv=a.buat('CombineXYZ',x,y,h('MULTIPLY',z,1.85)).outputs[0]
cl=h('ADD',h('MULTIPLY',noise(a,uv,3.2),.76),h('MULTIPLY',noise(a,uv,15.5),.24))
light=h('SQRT',h('MAXIMUM',0,h('MULTIPLY_ADD',dot(sun_dir),-2,2)))
glow=lambda k:h('EXPONENT',h('MULTIPLY',light,-k))
base=a.campur(a.halus(z,.08,1.),(.68,.65,.57),(.016,.063,.167))
base=a.campur(glow(3.),base,(6.7,2.84,.76))
cloud=a.campur(glow(2.7),(.014,.042,.096),(.604,.247,.099))
cover=a.halus(cl,.415,.605)
base=a.campur(cover,base,cloud)
base=a.campur(h('MULTIPLY',glow(8),a.halus(cl,.4,.63,1.,.21)),base,(16,6.2,1.4))
base=a.campur(a.halus(light,.017,.021,1.,0.),base,(45,32,11))
# Project the supplied alpha onto the sky dome. Warping and extinction
# come from the same cloud field as the sky, never from a camera overlay.
front=dot(logo_dir)
# Compensate for the dive camera's azimuth without locking the glyph to a pixel.
# Each axis is a projection plane. Their origin drifts as the camera descends.
axis_nodes=[a.buat('CombineXYZ') for _ in range(3)]
for f in range(1,69,2):
    s.frame_set(f)
    q=c.matrix_world.to_quaternion()
    span=36/c.data.lens
    center_x=.752+.00115*(f-30)
    center_y=.692-.0003*(f-30)
    width=.219+.00056*(f-16)
    cx=(center_x-.5+c.data.shift_x)*span
    cy=((center_y-.5)*.5625+c.data.shift_y)*span
    for n,v in zip(axis_nodes,[q@V((1,0,cx))/(span*width),q@V((0,1,cy))/(span*width*.963),q@V((0,0,-1))]):
        for j in range(3):key(n.inputs[j],'default_value',-v[j],f)
proj=[a.buat('VectorMath',ray,n.outputs[0],operation='DOT_PRODUCT').outputs['Value'] for n in axis_nodes]
uvlist=[]
for i in range(2):
    coord=h('DIVIDE',proj[i],h('MAXIMUM',.08,proj[2]))
    fringe=h('MULTIPLY_ADD',cl,.147,-.0735)
    fine=h('MULTIPLY_ADD',noise(a,uv,26+i*3,.55,.22,3),.034,-.017)
    uvlist.append(h('ADD',h('ADD',coord,.5),h('ADD',fringe,fine)))
s.frame_set(30)
logo=a.buat('TexImage',a.buat('CombineXYZ',*uvlist,0.).outputs[0])
logo.name='HOK | Logo asli'
logo.image=bpy.data.images.load(str(root/'logohokapi.png'))
logo.image.pack()
logo.extension='CLIP'
opacity=weight('HOK | Kemunculan',[(1,.0),(9,.36),(18,.96),(37,.94),(51,.56),(64,0.),(83,0.)])
mask=h('MULTIPLY',h('MULTIPLY',opacity,a.halus(front,.87,.97)),h('MULTIPLY',h('MULTIPLY',logo.outputs['Alpha'],1.93),a.halus(cl,.35,.675,1.,.56)))
copper=a.campur(a.halus(cl,.345,.635),(.07,.023,.008),(.563,.174,.025))
base=a.campur(mask,base,copper)
lp=a.buat('LightPath')
dive=a.campur(h('MAXIMUM',lp.outputs['Is Camera Ray'],lp.outputs['Is Glossy Ray']),(.215,.251,.34),base)
switch=weight('Langit | Menukik',[(1,1.),(82,1.),(83,0.)])
a.isi(bg.inputs[0],a.campur(switch,old,dive))
s.world.cycles.sampling_method='NONE'
# Track the actual deformed wing tips, including the flex of the outer quills.
rig=O['Garuda_Rig']
bird=O['Garuda']
tips=[]
for sign in (1,-1):
    # use rest coordinates for the outer primary fan
    side='R' if sign==1 else 'L'
    groups={bird.vertex_groups[n].index for n in ['p7'+side+'u','p8'+side+'u','p9'+side+'u','p10'+side+'u'] if bird.vertex_groups.get(n)}
    ids=[v.index for v in bird.data.vertices if any(g.group in groups and g.weight>.63 for g in v.groups)]
    tips.append(sorted(ids,key=lambda i:-sign*bird.data.vertices[i].co.x)[:65])
    assert len(tips[-1])>5
flight=[]
for f in range(1,84):
    s.frame_set(f)
    ob=bird.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points=[sum((ob.matrix_world@ob.data.vertices[i].co for i in ids),V())/len(ids) for ids in tips]
    rootpos=rig.matrix_world.translation
    lift=[(rig.pose.bones['atas'+side].rotation_quaternion@V((sign,0,0))).z for sign,side in [(1,'R'),(-1,'L')]]
    flight.append([rootpos.copy(),*points,*lift])
np.savetxt(root/'work'/'Sayap.csv',[[i+1,*x,*y,*z,L,R] for i,(x,y,z,L,R) in enumerate(flight)],delimiter=',',fmt='%.4f',header='frame,cx,cy,cz,rx,ry,rz,lx,ly,lz,R,L')
def shape(name,vs,fs,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    mesh.update()
    o=O.new(name,mesh)
    s.collection.objects.link(o)
    mesh.materials.append(mat)
    return o
cube=[(x,y,z) for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
# Floating cumulus banks, carved by the rig with rolling edges on each side.
def vapor(puff=False):
    a=Simpul('Hembusan | Uap' if puff else 'Cumulus | Arus sayap')
    h=a.h
    xyz=a.buat('NewGeometry').outputs['Position']
    uv=a.buat('TexCoord').outputs['Generated']
    def dis(x,y):return a.buat('VectorMath',x,y,operation='DISTANCE').outputs['Value']
    if not puff:
        tex=a.buat('VectorMath',xyz,(.104,.115,.18),operation='MULTIPLY').outputs[0]
        turbul=noise(a,tex,1.14,.57,.43,4)
        den=a.halus(turbul,.46,.62)
        falloff=a.halus(dis(uv,(.5,.5,.5)),.32,.497,1.,0.)
        den=h('MULTIPLY',den,falloff)
        # Displace the air around each entire span from the body to the tip.
        controls=[]
        for j in range(3):
            node=a.buat('CombineXYZ')
            node.label=['Badan','Ujung kanan','Ujung kiri'][j]
            for i,frame in enumerate(flight):
                for k,val in enumerate(frame[j]):key(node.inputs[k],'default_value',val,i+1)
            controls.append(node.outputs[0])
        def vm(op,x,y):return a.buat('VectorMath',x,y,operation=op).outputs[0]
        def dot(x,y):return a.buat('VectorMath',x,y,operation='DOT_PRODUCT').outputs['Value']
        dist=dis(xyz,controls[0])
        for side in (1,2):
            axis=vm('SUBTRACT',controls[side],controls[0])
            t=h('DIVIDE',dot(vm('SUBTRACT',xyz,controls[0]),axis),dot(axis,axis),jepit=True)
            d=dis(xyz,vm('ADD',controls[0],vm('MULTIPLY',axis,t)))
            dist=h('MINIMUM',dist,d)
        hole=a.halus(dist,1.8,4.8,0.,1.)
        rim=a.halus(dist,4.8,8.,2.25,1.)
        viewdir=a.buat('NewGeometry').outputs['Incoming']
        rayfac=dot(viewdir,tuple(-logo_dir))
        clearance=a.halus(rayfac,.891,.979,1.,.065)
        den=h('MULTIPLY',h('MULTIPLY',den,h('MULTIPLY',hole,rim)),h('MULTIPLY',clearance,.051))
    else:
        turbul=noise(a,uv,3.24,.54,.34,3)
        f=h('ADD',dis(uv,(.5,.5,.5)),h('MULTIPLY_ADD',turbul,.44,-.22))
        den=h('MULTIPLY',a.halus(f,.10,.43,1.,0.),h('MULTIPLY',a.halus(turbul,.22,.69),.47))
    vol=a.buat('VolumePrincipled')
    vol.inputs['Color'].default_value=(.756,.791,.86,1)
    vol.inputs['Anisotropy'].default_value=.38
    vol.inputs['Emission Color'].default_value=(1.,.555,.236,1.)
    a.isi(vol.inputs['Density'],den)
    a.isi(vol.inputs['Emission Strength'],h('MULTIPLY',den,.30 if puff else .175))
    a.l.new(vol.outputs[0],a.n['Material Output'].inputs['Volume'])
    a.n.remove(a.p)
    return a.m
main=vapor()
puff=vapor(True)
for j,(loc,sc) in enumerate([((0,-.5,136),(36,13,18)),((-9,-4,105),(27,11,13)),((9,-9,76),(25,11,12))]):
    box=shape('Awan | Lapisan %d'%j,cube,faces,main)
    box.location=loc
    box.scale=sc
    box.display_type='WIRE'
    visibility(box,1,82)
R=random.Random(187)
for j in [1,2]:
    for t in range(1,80,3):
        center=flight[t-1][0]
        tip=flight[t-1][j]
        span=tip-center
        velocity=(flight[t+1][j]-flight[max(t-3,0)][j])*.25
        flap=abs(flight[t+1][j+2]-flight[max(t-3,0)][j+2])*.25
        force=min(1,.21+flap*8.7+.17*velocity.xy.length)
        direction=(span.normalized()*.66+V((velocity.x,velocity.y,-.18))*.47).normalized()
        o=shape('Pusaran | %s %02d'%('R' if j==1 else 'L',t),cube,faces,puff)
        o.display_type='WIRE'
        o.rotation_mode='QUATERNION'
        life=R.randint(12,18)
        for age in [0,3,7,life-2,life]:
            u=age/life
            drift=direction*force*(12*u-4*u*u)+V((0,.8*u,1.75*u*u))
            pos=center+span*.91+drift
            size=max(.002,(.72+force)*sin(pi*u)**.61)
            key(o,'location',pos,t+age)
            key(o,'rotation_quaternion',direction.to_track_quat('X','Z')@Quaternion((0,1,0),u*.76),t+age)
            key(o,'scale',(size*(1.54+u*1.35),size*1.26,size*(1.1+u)),t+age)
        visibility(o,t+1,min(t+life-1,82))
# Golden edge from behind and sky fill from the camera side.
def bird_sun(name,d,col,strength):
    data=bpy.data.lights.new(name,'SUN')
    data.color=col; data.angle=.33
    ob=O.new(name,data)
    s.collection.objects.link(ob)
    ob.light_linking.receiver_collection=bpy.data.collections['KIC | Hero Light Receiver']
    ob.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
    for f,e in [(1,strength),(82,strength),(83,strength*.55),(339,strength*.55),(347,0.)]:key(data,'energy',e,f)
bird_sun('Awan | Tepi',(.3,1,.39),(1.,.56,.238),6.6)
bird_sun('Awan | Ambien',(-.6,-1,-.35),(1.,.838,.631),5.26)
s.cycles.volume_bounces=0
bird_sun('Awan | Nada bulu',(.72,-1,.21),(1.,.704,.38),4.6)
s.cycles.volume_step_rate=2.55
s.frame_set(32)

# Tropical planting: volumetric clumps, compound foliage and individual folded leaflets.
rng=random.Random(440)
def paint(name,rgb,rough=.52,metal=.0,em=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*rgb,1)),('Emission Strength',em)]:p.inputs[k].default_value=v
    return m
greens=[]
for i,rgb in enumerate([(.043,.132,.031),(.103,.224,.052),(.185,.319,.074),(.199,.267,.044),(.022,.097,.054),(.25,.33,.067)]):
    m=paint('Daun | %02d'%i,rgb,.56,0.,.116)
    a=shader(m.node_tree)
    p=a.n['Principled BSDF']
    p.inputs['Specular IOR Level'].default_value=.27
    leaf=a.buat('BsdfTranslucent',(*[x*1.27 for x in rgb],1))
    a.l.new(a.buat('MixShader',.28,p.outputs[0],leaf.outputs[0]).outputs[0],a.n['Material Output'].inputs[0])
    greens.append(m)
greens += [paint('Tangkai',(.08,.046,.018),.73),paint('Kayu taman',(.192,.087,.036),.49),paint('Bronze gelap',(.049,.044,.032),.3,.62),paint('Cahaya jalur',(1.,.437,.115),.38,0.,3.35),paint('Batu taman',(.128,.117,.1),.83)]
class Geometry:
    def __init__(self):
        self.points=[];self.polys=[];self.indices=[]
    def add(self,pts,faces,index):
        start=len(self.points)
        self.points.extend(pts)
        self.polys.extend([tuple(start+i for i in p) for p in faces])
        self.indices.extend([index]*len(faces))
    def mesh(self,name):
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.points,[],self.polys)
        for mat in greens:m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.asarray(self.indices,'i4'))
        m.update()
        return m
    def twig(self,a,b,r,i):
        axis=(b-a).normalized()
        e=axis.orthogonal().normalized()*r
        q=axis.cross(e)
        self.add([p+t for p in (a,b) for t in [e+q,q-e,-e-q,e-q]],faces,i)
    def leaf(self,base,axis,side,index,fold=.24):
        mid=base+axis*.45
        tip=base+axis
        keel=mid+axis.cross(side).normalized()*side.length*fold
        self.add([base,mid+side,keel,mid-side,tip],[(0,2,1),(0,3,2),(2,4,1),(2,3,4)],index)
    def box(self,P,X,Y,Z,i):
        self.add([P+X*x+Y*y+Z*z for x,y,z in cube],faces,i)
def obj(name,mesh):
    o=O.new(name,mesh)
    s.collection.objects.link(o)
    return o
Z=V((0,0,1))
def heading(theta):return V((cos(theta),sin(theta),0))
def attach(o,mesh):
    q=obj('Tajuk | '+o.name,mesh)
    q.parent=o
    return q
trees=[o for o in s.objects if o.name.startswith('Pohon plaza')]
variants={}
for tree in trees:
    data=tree.data
    if data not in variants:
        g=Geometry()
        palm='palem' in data.materials[1].name
        if not palm:
            # Split each canopy into alternating sprays along existing outer branchlets.
            for i,poly in enumerate(data.polygons):
                if poly.material_index!=1 or i%3:continue
                p=poly.center.copy()
                direction=(poly.normal+heading(rng.uniform(0,2*pi))*.75+Z*.17).normalized()
                length=rng.uniform(.36,.77)
                end=p+direction*length
                g.twig(p,end,.014,6)
                side=direction.cross(Z).normalized()
                tone=rng.choice([0,1,1,2,3,4])
                for j in range(5):
                    f=.18+.158*j
                    axis=(direction*.69+side*(1 if j%2 else -1)*.74+Z*rng.uniform(-.28,.47)).normalized()*rng.uniform(.24,.42)
                    g.leaf(p.lerp(end,f),axis,axis.cross(Z).normalized()*rng.uniform(.063,.113),tone)
        else:
            top=max(data.vertices,key=lambda v:v.co.z).co.z
            center=V((0,0,top-.93))
            for j in range(17):
                side=heading(j*2.39996)
                tangent=side.cross(Z)
                length=rng.uniform(1.95,3.92)
                lift=rng.uniform(1.4,3.75)
                fall=rng.uniform(1.35,2.65)
                last=center
                for k in range(1,17):
                    t=k/16
                    p=center+side*length*t+Z*(lift*t*(1-t)-fall*t*t+.56*t)
                    g.twig(last,p,.028*(1-.62*t),1)
                    last=p
                    if k<3:continue
                    for sign in [-1,1]:
                        w=(.48+.35*sin(pi*t))*(1.23-t*.74)
                        axis=(tangent*sign*.8+side*.58-Z*rng.uniform(.48,.93))*w
                        g.leaf(p,axis,side*.063,rng.choice([0,1,1,2,4]))
        variants[data]=g.mesh('Daun dan tangkai | '+data.name)
    attach(tree,variants[data])
    tree.scale*=rng.uniform(1.,1.125)
    if 'palem' in data.materials[1].name:tree.scale.z*=1.21
# Fill the empty gaps in the planting belt with taller scattered trees.
for i in range(40):
    th=rng.uniform(-pi,pi)
    offset=heading(th)
    p=V((150,120,8.38))+offset*rng.uniform(19.4,26.2)
    if p.y>133 and 132<p.x<157:continue
    tree=rng.choice(trees)
    new=obj('Taman luar | %02d'%i,tree.data)
    new.location=p
    new.scale=tree.scale*rng.uniform(.82,1.55)
    new.rotation_euler.z=th
    attach(new,variants[new.data])
g=Geometry()
# Pavers, warm wayfinding lights, benches and planting beds sit on the existing plaza.
planter=O['Senayan bak tanaman']
pts=[planter.matrix_world@v.co for v in planter.data.vertices]
for i in range(0,len(pts),16):
    center=sum(pts[i:i+8],V())/8
    out=(center-V((150,120,center.z))).normalized()
    tangent=out.cross(Z)
    for j in range(18):
        plant=center+heading(2*pi*j/18)*rng.uniform(.23,.397)+Z*.134
        for d in range(9):
            axis=heading(2.4*d+j)*rng.uniform(.095,.212)+Z*rng.uniform(.085,.3)
            g.leaf(plant,axis,axis.cross(Z).normalized()*.032,rng.choice([0,1,2,3,4]))
    foot=center-Z*.104+tangent*.78
    g.box(foot+Z*.146,tangent*.053,out*.053,Z*.146,8)
    g.box(foot+Z*.292,tangent*.045,out*.045,Z*.033,9)
    g.box(foot+Z*.33,tangent*.058,out*.058,Z*.012,8)
    if i%32==0:
        mid=center-Z*.105-tangent*1.38
        for side in (-1,1):g.box(mid+tangent*.41+Z*.071,out*.106,tangent*.043,Z*.071,8)
        for j in range(4):g.box(mid+Z*.15+out*(j-1.5)*.065,tangent*.53,out*.028,Z*.022,7)
        for j in range(2):g.box(mid+Z*(.229+j*.079)+out*.124,tangent*.52,out*.021,Z*.034,7)
        for side in (-1,1):g.box(mid+Z*.216+out*.154+tangent*.42,tangent*.021,out*.019,Z*.119,8)
obj('Plaza | Lampu, bangku dan tanaman',g.mesh('Plaza | Detail dekat'))
for name in ('GBK | Daun trembesi','GBK | Daun palem'):
    m=bpy.data.materials[name]
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value=(.084,.178,.039,1.)
    p.inputs['Emission Strength'].default_value=.129
print('LEAVES',len(trees),len(variants),sum(len(variants[o.data].polygons) for o in trees))

# More irregular palms and trunks flank the view without obstructing the lettering.
for i,(x,y,size) in enumerate([(163.28,127.5,.348),(160.76,130.92,.296),(134.,127.1,.351),(133.0,124.3,.278),(132.5,121.06,.339),(162.8,121,.396)]):
    source=next(t for t in trees if 'palem' in t.data.materials[1].name)
    new=obj('Palem | %d'%i,source.data)
    new.location=(x,y,8.446)
    new.scale=(size*1.21,size*1.21,size*1.48)
    new.rotation_euler=(rng.uniform(-.084,.084),rng.uniform(-.065,.065),i*1.85)
    attach(new,variants[new.data])
# Architectural pavement grooves aligned with the stadium footprint
m=bpy.data.materials['GBK | Plaza basah']
a=shader(m.node_tree)
p=a.n['Principled BSDF']
h=a.h
uv=a.buat('SeparateXYZ',a.buat('TexCoord').outputs['Object']).outputs
def seam(n,f):
    d=h('FRACT',h('MULTIPLY',n,f))
    return a.halus(h('MINIMUM',d,h('SUBTRACT',1,d)),.0,.021,1.,0.)
joints=h('MAXIMUM',seam(uv[0],.66),seam(uv[1],1.32))
r=a.buat('Bump')
r.inputs['Strength'].default_value=.23
r.inputs['Distance'].default_value=.007
a.l.new(h('SUBTRACT',1.,joints),r.inputs['Height'])
a.l.new(p.inputs['Normal'].links[0].from_socket,r.inputs['Normal'])
a.l.new(r.outputs[0],p.inputs['Normal'])
s.frame_set(32)

# Aerial perspective for the middle take. Preserve the original, mapped SCBD blocks.
for m in list(bpy.data.materials):
    if not m.name.startswith(('KIC_CurtainWall','KIC_SCBD_','Malam | Kaca panel','Blok |','Atap |','Monas |','Kota | Atap','Film | Titanium')) or not m.node_tree:continue
    t=m.node_tree
    output=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.inputs[0].is_linked),None)
    if not output:continue
    a=shader(t)
    h=a.h
    depth=h('MAXIMUM',0.,h('SUBTRACT',a.jarak(),44))
    factor=h('SUBTRACT',1.,h('EXPONENT',h('MULTIPLY',depth,-.00355)))
    factor=h('MULTIPLY',factor,a.buat('LightPath').outputs['Is Camera Ray'])
    tone=a.campur(a.halus(a.buat('SeparateXYZ',a.buat('NewGeometry').outputs['Incoming']).outputs[0],-.93,.84),(.122,.184,.237),(.38,.227,.148))
    soft=a.buat('Emission',tone,1.)
    mix=a.buat('MixShader',factor,output.inputs[0].links[0].from_socket,soft.outputs[0])
    a.l.new(mix.outputs[0],output.inputs[0])
a=shader(s.world.node_tree)
h=a.h
warm=weight('Kota | Sinar senja',[(82,0.),(83,.25),(245,.45),(346,.47),(347,0.)])
color=bg.inputs[0].links[0].from_socket
skyfill=a.campur(a.halus(z,.12,.69),(.863,.455,.215),(.145,.093,.122))
a.isi(bg.inputs[0],a.campur(h('MULTIPLY',warm,lp.outputs['Is Camera Ray']),color,skyfill))
s.frame_set(32)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Garuda-KIC-Final.blend'),compress=True)

