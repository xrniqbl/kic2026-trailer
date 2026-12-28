from pathlib import Path
import sys, bpy, math, random
from mathutils import Matrix,Vector as V
from math import sin,cos,radians as rd,pi
from bpy_extras.object_utils import world_to_camera_view as view
root=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
def fmt(p):return tuple(round(q,3) for q in p)

pkg=root.parent/'02_Scripts'/'garuda_source_updates'
sys.path[:0]=[str(pkg/'scripts'),str(pkg/'dependensi')]
import kota_senja as k
from jakarta import Simpul
s.frame_start=347
s.frame_end=503
s.frame_set(440)
s.render.filepath='//frames/Senayan-'
s.render.use_persistent_data=True
s.cycles.max_bounces=5
s.cycles.sample_clamp_indirect=4.
s.render.motion_blur_shutter=.235
s.camera.data.dof.aperture_fstop=1.65
s.camera.data.clip_end=2500
s.view_settings.exposure=-.24
for o in s.objects:
    if o.instance_type=='COLLECTION' or o.users_collection[0].name=='SCBD_Buildings' or o.name.startswith(('KIC_SCBD_','KIC_City_','SCBD |','KIC_BlueHour_Haze','Cumulus','Kota rendah','Kanopi Merdeka','Monas','Gelombang debu')):
        o.hide_render=o.hide_viewport=True
for o in list(s.timeline_markers):
    if o.frame<347:s.timeline_markers.remove(o)
s.name='Senayan | Cahaya senja'
basis=Matrix.Rotation(-pi+.322,3,'Z')
sun=(basis@V((.304,1,.212))).normalized()
def sky():
    w=s.world=bpy.data.worlds.new('Senayan | Senja berawan')
    w.use_nodes=True
    t=w.node_tree
    a=Simpul('Atmosphere')
    a.n,a.l=t.nodes,t.links
    h=a.h
    ray=a.buat('TexCoord').outputs['Normal']
    def dot(u):return a.buat('VectorMath',ray,tuple(-u),operation='DOT_PRODUCT').outputs['Value']
    x,y,z=[dot(basis.col[i]) for i in range(3)]
    v=a.buat('CombineXYZ',x,y,h('MULTIPLY',z,2.32)).outputs[0]
    def noise(scale,detail,distortion):
        q=a.buat("TexNoise",v)
        for key,value in [('Scale',scale),('Detail',detail),('Roughness',.58),('Distortion',distortion)]:
            q.inputs[key].default_value=value
        return q.outputs[0]
    tebal=h("ADD",h("MULTIPLY",noise(3.75,7,.4),.76),h("MULTIPLY",noise(16,5,.16),.24))
    dist=h('SQRT',h('MAXIMUM',0,h('MULTIPLY_ADD',dot(sun),-2,2)))
    def glow(k):return h('EXPONENT',h('MULTIPLY',dist,-k))
    dusk=a.campur(a.halus(z,-.08,.65),(.52,.54,.6),(.027,.052,.126))
    dusk=a.campur(glow(3.85),dusk,(5.02,1.865,.402))
    cloud=a.campur(glow(3.45),(.031,.042,.088),(.91,.32,.114))
    density=a.halus(h('ADD',tebal,h('MULTIPLY',z,.265)),.501,.717)
    color=a.campur(density,dusk,cloud)
    color=a.campur(h('MULTIPLY',glow(8.7),a.halus(tebal,.43,.68,1.,.24)),color,(10.,4.35,1.3))
    color=a.campur(a.halus(dist,.014,.016,1.,0.),color,(62.,31.,8.))
    color=a.campur(a.halus(z,-.16,.016),(.06,.085,.12),color)
    path=a.buat('LightPath')
    select=h('MAXIMUM',path.outputs['Is Camera Ray'],path.outputs['Is Glossy Ray'])
    a.isi(next(n for n in t.nodes if n.type=='BACKGROUND').inputs[0],a.campur(select,(.105,.159,.24),color))
    bpy.data.materials.remove(a.m)
    w.cycles.sampling_method='MANUAL'
    w.cycles.sample_map_resolution=512
sky()
def haze(a,scale):
    # Atmospheric extinction in world space. Softer, denser layer near street level.
    h=a.h
    geo=a.buat('NewGeometry')
    incoming=geo.outputs['Incoming']
    toward=a.buat('VectorMath',incoming,tuple(-sun),operation='DOT_PRODUCT').outputs['Value']
    height=a.buat('SeparateXYZ',geo.outputs['Position']).outputs[2]
    depth=h('MAXIMUM',0.,h('SUBTRACT',a.jarak(),48))
    base=h('MULTIPLY_ADD',a.halus(height,4.,38.,1.,0.),.005,.00395)
    fog=h('SUBTRACT',1.,h('EXPONENT',h('MULTIPLY',depth,h('MULTIPLY',base,-1.))))
    tint=a.campur(a.halus(toward,.62,.985),(.081,.154,.241),(.408,.226,.137))
    tint=a.campur(a.halus(toward,.92,1.),tint,(1.04,.52,.238))
    out=a.n['Material Output']
    old=out.inputs[0].links[0].from_socket
    scatter=a.buat('Emission',tint,1.)
    mix=a.buat('MixShader',h('MULTIPLY',fog,a.buat('LightPath').outputs['Is Camera Ray']),old,scatter.outputs[0])
    a.l.new(mix.outputs[0],out.inputs[0])
    a.m.cycles.emission_sampling='NONE'
    return a.m
k.atmosfer=haze
k.SKALA=.16
mats=k.palet()
city=O.new('Senayan | Latar kota',None)
s.collection.objects.link(city)
city.location=(139,152,0)
city.rotation_euler=basis.to_euler()
city.scale=(k.SKALA,)*3
B=k.Blok(city,mats)
R=random.Random(805)
# Plan in real metres along the sightline. Reserve the center for the crest and wingtips.
silhouette=[
(-1.92,690,85,54,190,2,3,.2),(-1.48,795,68,61,258,5,1,.4),
(-1.19,690,54,63,138,3,0,-.2),(-.94,870,69,53,226,2,2,.25),
(-.79,683,60,52,159,4,4,.18),(-.631,831,74,57,256,5,0,-.37),
(-.494,643,83,63,253,6,0,-.08),(-.392,802,54,68,187,2,2,.45),
(-.314,586,43,46,122,1,3,.04),(-.246,992,59,70,208,3,1,-.22),
(-.133,862,51,51,116,4,4,.14),(-.048,935,51,45,126,2,3,.47),
(.084,816,41,55,128,1,0,.1),(.19,957,65,58,162,0,1,.18),
(.32,845,65,57,143,2,2,-.35),(.429,765,62,48,209,2,3,-.28),
(.571,619,75,52,254,3,1,-.28),(.705,804,50,52,168,1,2,.36),
(.88,706,53,53,204,4,4,.32),(1.032,783,71,50,287,6,0,.58)]
for u,y,w,d,H,style,mat,rot in silhouette:
    k.menara(B,R,u*y,y,w,d,H,style,mat,rot,2)
B.susun('Senayan | 20 menara utama')
for j in range(12):
    y=1120+145*j
    for x in range(int(-y*1.98),int(y*1.13),105):
        u=x/y
        H=R.uniform(62,210)+R.uniform(-30,35)
        if abs(u)<.24 or .24<u<.38: H=min(H,90+y*.071)
        k.menara(B,R,x+R.uniform(-18,18),y+R.uniform(-16,16),R.uniform(32,65),R.uniform(35,59),H,R.choice([0,1,2,3,4,5,6]),R.randrange(5),R.uniform(-.6,.6),int(j<4))
B.susun('Senayan | Lapisan jauh')
for j in range(3):
    y=381+68*j
    for x in range(-1030,660,72):
        if j==0 and abs(x/y)<.4: continue
        k.menara(B,R,x+R.uniform(-5,5),y,R.uniform(25,51),R.uniform(26,48),R.uniform(38,88),R.choice([1,3,4]),R.choice([1,2,3,4]),R.uniform(-.32,.32),1)
B.susun('Senayan | Hunian dan kantor')
for i in range(460):
    x=R.uniform(-420,440)
    y=R.uniform(317,374)
    if i%3==1: x=R.choice([-1,1])*R.uniform(138,206); y=R.uniform(138,330)
    k.pohon(B,R,x,y,R.uniform(46,66),R.uniform(4,14),True)
B.susun('Senayan | Tajuk taman')

def sunlamp(name,direction,col,strength,angle):
    data=bpy.data.lights.new(name,'SUN')
    ob=O.new(name,data)
    s.collection.objects.link(ob)
    ob.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    data.energy=strength
    data.color=col
    data.angle=angle
sunlamp('Sore | Arah matahari',sun,(1.,.526,.202),3.8,.056)
sunlamp('Sore | Pantulan langit',V((-1,.7,1)),(.52,.716,1.),1.69,.58)
sunlamp('Sore | Cahaya samping',V((1,.1,.28)),(.56,.72,1.),.84,.39)
for name,fac in [('KIC_Hero_Golden_Rim',.48),('KIC_Hero_Soft_Key',.42),('KIC_Hero_Stadium_Bounce',.42),('KIC_Stadium_Right_Fill',.38),('Tepi hangat Senayan',.42)]:
    O[name].data.energy*=fac
O['KIC_Hero_Soft_Key'].data.color=(1.,.81,.645)
O['KIC_Hero_Golden_Rim'].data.color=(1.,.518,.195)
for o in s.objects:
    if o.type=='LIGHT' and o.name.startswith(('Sorot pilar','Malam lampu')):o.data.energy*=.45
def socket(n,key,val):n.inputs[key].default_value=val
def surface(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def weaken(t,inp,fac):
    if not inp.is_linked:inp.default_value*=fac;return
    mul=t.nodes.new('ShaderNodeMath')
    mul.operation='MULTIPLY'
    mul.location=inp.node.location+V((-290,-840))
    socket(mul,1,fac)
    t.links.new(inp.links[0].from_socket,mul.inputs[0])
    t.links.new(mul.outputs[0],inp)
for m in O['Garuda'].data.materials:
    p=surface(m)
    if m.name.startswith('mata bulu'):
        weaken(m.node_tree,p.inputs['Emission Strength'],.12)
    if m.name.startswith('bulu garuda'):
        socket(p,'Sheen Weight',.082)
        ramp=p.inputs['Base Color'].links[0].from_node.color_ramp
        ramp.elements[1].color=(.064,.026,.008,1)
        ramp.elements[2].color=(.317,.123,.028,1)
        socket(p.inputs['Normal'].links[0].from_node,'Strength',.385)
    if m.name.startswith('mata garuda'):
        socket(p,'Coat Weight',.68)
        weaken(m.node_tree,p.inputs['Emission Strength'],.69)
def micro():
    for m in bpy.data.materials:
        beak=m.name.startswith('paruh garuda')
        if not (beak or m.name.startswith('kulit garuda')): continue
        t=m.node_tree
        p=surface(m)
        bump=p.inputs['Normal'].links[0].from_node
        noise=bump.inputs['Height'].links[0].from_node
        socket(noise,'Scale',390 if beak else 305)
        socket(noise,'Detail',4.8)
        socket(bump,'Strength',.42 if beak else .54)
        socket(bump,'Distance',.00145 if beak else .0024)
        # Two scales of mottling anchored to rest coordinates.
        cloud=t.nodes.new('ShaderNodeTexNoise')
        cloud.location=p.location+V((-1200,720))
        t.links.new(noise.inputs['Vector'].links[0].from_socket,cloud.inputs['Vector'])
        socket(cloud,'Scale',64 if beak else 92)
        socket(cloud,'Detail',5)
        socket(cloud,'Roughness',.68)
        for j,source in enumerate([cloud,noise]):
            var=t.nodes.new('ShaderNodeMapRange')
            var.location=p.location+V((-910+420*j,660))
            t.links.new(source.outputs[0],var.inputs[0])
            for k,val in [('From Min',.26),('From Max',.75),('To Min',(.47 if beak else .32) if j==0 else .64),('To Max',1.12)]:
                socket(var,k,val)
            mix=t.nodes.new('ShaderNodeMix')
            mix.data_type='RGBA'
            mix.blend_type='MULTIPLY'
            mix.location=var.location+V((195,0))
            socket(mix,0,1.)
            t.links.new(p.inputs['Base Color'].links[0].from_socket,mix.inputs[6])
            t.links.new(var.outputs[0],mix.inputs[7])
            t.links.new(mix.outputs[2],p.inputs['Base Color'])

micro()
nt=s.compositing_node_group
cb=nt.nodes['Color Balance']
for name,vals in zip(['Lift','Gamma','Gain'],[(.967,1.,1.021),(.99,1.004,1.012),(1.062,1.01,.952)]):
    next(i for i in cb.inputs if i.name==name and i.type=='RGBA').default_value=(*vals,1)
socket(nt.nodes['Glare'],'Strength',.205)
socket(nt.nodes['Glare'],'Threshold',1.54)
s.frame_set(440)

def hero_light(name,loc,tgt,energy,col,size):
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.color=col
    light.shape='DISK'
    light.size=size
    ob=O.new(name,light)
    s.collection.objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler()
    ob.light_linking.receiver_collection=bpy.data.collections['KIC | Hero Light Receiver']
    return ob
hero_light('Garuda | Aksen mata',(146,130,20),(152.4,123.53,17.85),420,(1.,.94,.804),2.1)
hero_light('Garuda | Pantulan dada',(148,128,13),(150,121,17),375,(1.,.62,.355),5.)
hero_light('Garuda | Tepi sayap',(162,118,24),(150,120,18),2500,(1.,.58,.275),6.)
# Secondary unbound camera for still review; motion camera remains primary.
detail=O.new('Potret Garuda | 440',bpy.data.cameras.new('Potret 90mm'))
s.collection.objects.link(detail)
eye=V((152.0,123.59,17.80))
detail.location=eye+V((-8.25,9.7,-1.28))
detail.rotation_euler=(eye+V((.035,-.115,.09))-detail.location).to_track_quat('-Z','Y').to_euler()
detail.data.lens=102
detail.data.dof.use_dof=True
detail.data.dof.focus_distance=(eye-detail.location).length
detail.data.dof.aperture_fstop=1.12
detail.data.dof.aperture_blades=9
detail.data.clip_end=2400
s.frame_set(440)

# Avoid the old opaque fragments covering the face during the landing.
for name in ['Gelombang debu','Serpihan']:
    o=O[name]
    o.animation_data_clear()
    o.hide_render=o.hide_viewport=True
# Texture in feather space. Keep the shaft lighter, darken the gaps between barbs.
for m in O['Garuda'].data.materials:
    if not m.name.startswith(('bulu garuda','mata bulu')):continue
    p=surface(m)
    socket(p,'Specular IOR Level',.22)
    socket(p,'Sheen Weight',.066)
    socket(p,'Metallic',.022)
    t=m.node_tree
    a=Simpul('Tmp')
    a.n,a.l=t.nodes,t.links
    h=a.h
    v=a.buat('SeparateXYZ',a.buat('UVMap',uv_map='uv').outputs[0])
    u,y=v.outputs[:2]
    edge=h('ABSOLUTE',h('MULTIPLY_ADD',u,2.,-1.))
    start=h('MULTIPLY_ADD',edge,-.123,y)
    attribute=a.buat('Attribute',attribute_name='sifat')
    seed=a.buat('SeparateColor',attribute.outputs[0]).outputs[1]
    coord=a.buat('CombineXYZ',h('MULTIPLY',start,58.),h('MULTIPLY',seed,195.),h('MULTIPLY',edge,1.1))
    n=a.buat('TexNoise',coord.outputs[0])
    socket(n,'Detail',2.3)
    socket(n,'Scale',1.)
    fac=a.halus(n.outputs[0],.25,.78,.655,1.125)
    fac=h('ADD',fac,a.halus(edge,.0,.036,.32,0.))
    color=p.inputs['Base Color']
    mix=a.buat('Mix',data_type='RGBA',blend_type='MULTIPLY')
    socket(mix,0,1.)
    a.l.new(color.links[0].from_socket,mix.inputs[6])
    a.l.new(fac,mix.inputs[7])
    a.l.new(mix.outputs[2],color)
    rough=p.inputs['Roughness']
    if rough.is_linked:
        low=h('MAXIMUM',rough.links[0].from_socket,.455)
        a.l.new(low,rough)
    bpy.data.materials.remove(a.m)
# Staggered terraces, planted roofs, bronze balcony edges.
for x,y,H in [(-154,425,110),(228,486,124),(-320,516,134)]:
    for j in range(3):
        w=52-8*j
        z=H-j*12
        a=x+j*8
        b=y-18*j
        k.hunian(B,R,a,b,w,17,z,100+j)
        B.balok(a,b-8.62,z,w,.7,.42,28)
        B.balok(a,b-5,z+.5,w*.96,5,.48,26)
        for l in range(9):k.pohon(B,R,a+(l/9-.44)*w,b-6,z+2.6,R.uniform(1.4,2.8),False)
        for l in range(4):B.balok(a+(l/4-.37)*w,b-8.87,z+.51,.58,.31,.19,9)
k.menara(B,R,-138,559,54,42,159,1,3,.38,2)
B.susun('Senayan | Teras hijau dan menara oval')
roof=surface(bpy.data.materials['GBK | Atap putih'])
socket(roof,'Specular IOR Level',.18)
socket(roof,'Coat Weight',.015)
# Real mullions and base rail on each lobby segment.
lobby=O['Senayan kaca lobi']
G=k.Blok(None,mats)
for face in lobby.data.polygons:
    pts=[lobby.matrix_world@lobby.data.vertices[j].co for j in face.vertices]
    low=sorted(pts,key=lambda p:p.z)[:2]
    if max(v.z for v in pts)-min(v.z for v in pts)<.75:continue
    p,q=low
    out=V(((p.x+q.x)*.5-150,(p.y+q.y)*.5-120,0)).normalized()
    p=p+out*.036
    q=q+out*.036
    count=max(1,round((q-p).length/.55))
    for i in range(count):
        b=p.lerp(q,i/count)
        G.batang(b,b+V((0,0,1.22)),.018,27)
    for z,idx in [(.12,27),(.94,28),(1.11,9)]:
        G.batang(p+V((0,0,z)),q+V((0,0,z)),.014,idx)
G.susun('Lobi | Bilah kaca dan ambang')
glass=surface(bpy.data.materials['Malam | Kaca lobi'])
socket(glass,'Roughness',.145)
socket(glass,'Emission Color',(1.,.419,.126,1.))
socket(glass,'Emission Strength',.098)
p=surface(bpy.data.materials['GBK | Plaza basah'])
weaken(bpy.data.materials['GBK | Plaza basah'].node_tree,p.inputs['Coat Weight'],.56)
s.frame_set(440)

# Match the direction of the skylight in both the wet plaza and the low air.
def mist(material):
    t=material.node_tree
    out=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
    if out is None or not out.inputs[0].is_linked:return
    a=Simpul('layer')
    a.n,a.l=t.nodes,t.links
    h=a.h
    geo=a.buat('NewGeometry')
    xyz=geo.outputs['Position']
    level=a.buat('SeparateXYZ',xyz).outputs[2]
    forward=a.buat('VectorMath',geo.outputs['Incoming'],tuple(-sun),operation='DOT_PRODUCT').outputs['Value']
    noise=a.buat('TexNoise',xyz)
    socket(noise,'Scale',.19)
    socket(noise,'Detail',4.2)
    f=h('MULTIPLY',a.halus(level,7.8,14.5,.38,0.),a.halus(a.jarak(),11,54,.13,.92))
    f=h('MULTIPLY',f,a.halus(noise.outputs[0],.23,.78,.46,1.25))
    glow=a.campur(a.halus(forward,.58,.985),(.13,.177,.23),(.72,.345,.145))
    scatter=a.buat('Emission',glow,1.)
    mix=a.buat('MixShader',h('MULTIPLY',f,a.buat('LightPath').outputs['Is Camera Ray']),out.inputs[0].links[0].from_socket,scatter.outputs[0])
    a.l.new(mix.outputs[0],out.inputs[0])
    bpy.data.materials.remove(a.m)
for m in list(bpy.data.materials):
    if m.node_tree and m.name.startswith(('GBK | Plaza','GBK | Daun','GBK | Kulit','Kota | Rumput','Senayan | Beton','Senayan | Rangka','Malam | Kaca','Senayan | Dinding','Senayan | Sirip')):
        mist(m)
pots=O['Senayan bak tanaman']
pts=[pots.matrix_world@v.co for v in pots.data.vertices]
for i in range(0,len(pts),16):
    center=sum(pts[i:i+8],V())/8
    for j in range(15):
        r=R.uniform(.06,.38)
        angle=R.random()*2*pi
        k.pohon(G,R,center.x+r*cos(angle),center.y+r*sin(angle),8.86+R.uniform(.04,.21),R.uniform(.119,.254),True)
G.susun('Plaza | Perdu di bak tanaman')
for name in ('KIC_Hero_Golden_Rim','Garuda | Tepi sayap','Tepi hangat Senayan'):
    light=O[name].data
    light.specular_factor=.23
    light.energy*=.64
O['Sore | Arah matahari'].data.specular_factor=.36
s.cycles.sample_clamp_direct=7.5
# Warm softbox reflection on the cornea.
eye_mat=next(m for m in O['Garuda'].data.materials if m.name.startswith('mata garuda'))
t=eye_mat.node_tree
a=Simpul('Eye')
a.n,a.l=t.nodes,t.links
geo=a.buat('NewGeometry')
h=a.h
direction=a.buat('VectorMath',geo.outputs['Incoming'],(-.32,.65,.64),operation='ADD')
half=a.buat('VectorMath',direction.outputs[0],operation='NORMALIZE')
d=a.buat('VectorMath',geo.outputs['Normal'],half.outputs[0],operation='DOT_PRODUCT').outputs['Value']
strength=h('MULTIPLY',a.halus(d,.993,.9994),a.buat('LightPath').outputs['Is Camera Ray'])
shine=a.buat('Emission',(1.,.905,.78,1.),h('MULTIPLY',strength,4.2))
out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
comb=a.buat('AddShader',out.inputs[0].links[0].from_socket,shine.outputs[0])
a.l.new(comb.outputs[0],out.inputs[0])
bpy.data.materials.remove(a.m)
s.frame_set(440)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Garuda-Senayan-Golden.blend'),compress=True)

