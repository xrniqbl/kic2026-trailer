"""Garuda | Surya. Pasang di salinan Garuda-Senayan-LookDev.blend (4.5 LTS).
Sumbu model X ke kanan kamera, Y ke belakang, Z ke atas. Tanpa foto atau tekstur luar.
"""
import bpy
import math
import random
import numpy as np
from math import pi, sin, cos, exp, sqrt, radians as rad
from mathutils import Vector as V, Matrix

FIRST, LAST = 225, 240
POSE = 229
ORIGIN = (150, 120, 15)
AZIMUTH = 32.6
SIZE = .875
PREFIX = "Surya · "
R = random.Random(751)
rand = R.uniform
FRONT = V((0,-1,0))
Z = V((0,0,1))
X = V((1,0,0))
s = bpy.context.scene
old = s.objects.get("Garuda")
cam = s.objects.get("Senayan LD | Potret")
if not (old and cam and "LOC_TennisIndoor" in s.objects):
    raise ValueError("Buka dahulu salinan scene LookDev Senayan.")
if bpy.data.collections.get(PREFIX+"Potret"):
    raise ValueError("Surya sudah dipasang. Mulai dari salinan LookDev asli.")
col = bpy.data.collections.new(PREFIX+"Potret")
s.collection.children.link(col)
s.frame_set(POSE)


def make(name, data=None, parent=None):
    ob = bpy.data.objects.new(PREFIX+name, data)
    col.objects.link(ob)
    ob.parent = parent
    return ob


def mat(name, a, b, rough=.4, metal=0, scale=120, bump=.22, coat=0, glow=0):
    m = bpy.data.materials.new(PREFIX+name)
    m.use_nodes = True
    m.diffuse_color = (*b,1)
    tree = m.node_tree
    tree.nodes.clear()

    def node(kind, **props):
        n = tree.nodes.new('ShaderNode'+kind)
        for key, val in props.items():
            setattr(n,key,val)
        return n

    def plug(n, inputs):
        for key, val in inputs.items():
            if isinstance(val,bpy.types.NodeSocket):
                tree.links.new(val,n.inputs[key])
            else:
                n.inputs[key].default_value = val
        return n.outputs[0] if len(n.outputs) else None

    def op(mode, x, y=0, limit=False):
        return plug(node('Math',operation=mode,use_clamp=limit),{0:x,1:y})

    def mix(t,x,y,mode='MIX'):
        return plug(node('MixRGB',blend_type=mode),{0:t,1:x,2:y})

    def add(x,y):return op('ADD',x,y)
    def mul(x,y):return op('MULTIPLY',x,y)
    def sub(x,y):return op('SUBTRACT',x,y)
    def sat(x):return op('ADD',x,0,True)
    def noise(x,f):
        return plug(node('TexNoise'),{'Vector':x,'Scale':f,'Detail':3.,'Roughness':.62})

    out = node('OutputMaterial')
    bs = node('BsdfPrincipled')
    coord = node('TexCoord')
    xyz = coord.outputs['Object']
    grain = noise(xyz,scale)
    coarse = noise(xyz,scale*.11)
    vtx = node('SeparateXYZ')
    plug(vtx,{0:coord.outputs['UV']})
    u,v = vtx.outputs[:2]
    color = mix(coarse,(*a,1),(*b,1))
    height = grain
    args = {}
    feather = name in ('Mantel','Ruff','Primer','Jambul','Kapas','Alis')
    if feather:
        # Garis serat menuju ujung dari kedua sisi rachis. Nilai acak konstan per bulu.
        seed = node('Attribute',attribute_name='variasi').outputs['Fac']
        edge = op('ABSOLUTE',sub(mul(2,u),1))
        line = sub(mul(v,247 if name in ('Primer','Jambul') else 88),mul(edge,21))
        bundle = op('SINE',add(mul(line,.34),mul(3.5,coarse)))
        barb = op('SINE',add(line,add(mul(grain,4.2),mul(seed,7))))
        split = op('POWER',mul(.5,add(barb,1)),6)
        shaft = sat(sub(1,mul(38,edge)))
        height = add(add(mul(split,.65),mul(grain,1.3)),add(mul(.55,bundle),mul(shaft,1.7)))
        facing = node('LayerWeight').outputs['Facing']
        edgegold = sat(add(mul(op('POWER',v,9),.52),mul(op('POWER',edge,9),.27)))
        gold = mul(edgegold,add(.40,mul(.6,facing)))
        if name in ('Primer','Kapas'):gold=mul(.30,gold)
        tint = sat(add(mul(.25,v),add(mul(.74,seed),mul(.14,coarse))))
        color = mix(tint,(*a,1),(*b,1))
        color = mix(gold,color,(.64,.327,.095,1) if name=='Jambul' else (.40,.182,.054,1))
        color = mix(mul(.36,shaft),color,(.34,.169,.079,1))
        color = mix(.91,color,add(.41,add(mul(.51,split),add(mul(.33,grain),mul(.215,bundle)))),'MULTIPLY')
        shadow = node('AmbientOcclusion',samples=2,only_local=True)
        plug(shadow,{'Distance':.145})
        color = mix(.73,color,shadow.outputs['AO'],'MULTIPLY')
        metal = add(.05,mul(.54,gold))
        args = {'Anisotropic':.33,'Sheen Weight':.043,'Sheen Roughness':.38,
                'Subsurface Weight':.10,'Subsurface Scale':.0007}
    elif name == "Iris":
        # Garis radial pada irisan iris. Pupil dan pantulan kornea berupa geometri terpisah.
        ridges = op('SINE',add(mul(u,2*pi*108),mul(grain,5)))
        color = mix(sat(add(mul(grain,.81),mul(.28,ridges))),(*a,1),(*b,1))
        color = mix(sat(mul(sub(v,.72),3.4)),color,(.026,.008,.003,1))
        args = {'Emission Color':color,'Emission Strength':glow}
    elif name in ('Paruh','Kuku'):
        color = mix(sat(add(mul(coarse,.32),mul(1.36,sub(.54,v)))),(*a,1),(*b,1))
    if name in ('Paruh','Kuku','Ukir','Sisik','Patina'):
        ao = node('AmbientOcclusion',samples=3,only_local=True)
        plug(ao,{'Distance':.065})
        color = mix(.69,color,ao.outputs['AO'],'MULTIPLY')
    if name in ('Ukir','Patina'):
        long = plug(node('VectorMath',operation='MULTIPLY'),{0:xyz,1:(.3,1,5.5)})
        height = noise(long,100)
    if name=='Sisik':
        cells = plug(node('TexVoronoi',feature='DISTANCE_TO_EDGE'),{'Vector':xyz,'Scale':52.})
        height=add(mul(.7,grain),sat(mul(6,cells)))
    if bump:
        normal = plug(node('Bump'),{'Strength':bump,'Distance':.0036 if feather else .002,'Height':height})
        args['Normal'] = normal
    if glow and name!='Iris':
        args.update({'Emission Color':color,'Emission Strength':glow})
    roughness = add(rough,mul(sub(grain,.5),.17)) if rough>.12 else rough
    args.update({'Base Color':color,'Metallic':metal,'Roughness':roughness,
                 'Coat Weight':coat,'Coat Roughness':.02})
    shader = plug(bs,args)
    if feather:
        tx = plug(node('BsdfTranslucent'),{'Color':color})
        shader = plug(node('MixShader'),{0:mul(.15,edgegold),1:shader,2:tx})
    plug(out,{'Surface':shader})
    # Susun node menurut kedalaman koneksi.
    levels = {}
    def layout(n, depth):
        if levels.get(n,-1)>=depth:return
        levels[n]=depth
        for i in n.inputs:
            for link in i.links:layout(link.from_node,depth+1)
    layout(out,0)
    rows={}
    for n in list(tree.nodes):
        if n not in levels:
            tree.nodes.remove(n)
            continue
        d=levels[n]
        n.location=(-230*d,-rows.get(d,0))
        rows[d]=rows.get(d,0)+(650 if n==bs else 350)
    return m


mats = [
    mat("Ruff",(.009,.004,.002),(.079,.033,.014),.425,bump=.36),
    mat("Mantel",(.014,.005,.002),(.123,.055,.023),.415,bump=.36),
    mat("Primer",(.006,.003,.002),(.066,.032,.019),.435,bump=.34),
    mat("Jambul",(.022,.008,.003),(.178,.084,.037),.38,bump=.38),
    mat("Kapas",(.004,.002,.001),(.072,.033,.013),.5,bump=.37),
    mat("Alis",(.019,.009,.004),(.138,.067,.026),.46,bump=.31),
    mat("Kulit",(.004,.002,.002),(.039,.022,.014),.54,scale=176,bump=.37),
    mat("Iris",(.078,.021,.002),(.59,.244,.027),.02,scale=135,bump=0,coat=1,glow=.4),
    mat("Pupil",(.001,.0006,.0003),(.005,.002,.001),.02,bump=0,coat=1),
    mat("Ukir",(.28,.11,.029),(.96,.62,.215),.28,.92,scale=120,bump=.28),
    mat("Patina",(.044,.017,.005),(.305,.131,.024),.35,.83,bump=.39),
    mat("Paruh",(.011,.012,.011),(.45,.256,.079),.386,.05,scale=164,bump=.24),
    mat("Sisik",(.042,.018,.005),(.255,.148,.048),.47,.12,bump=.38),
    mat("Kuku",(.003,.002,.002),(.067,.042,.028),.365,scale=180,bump=.28),
    mat("Cahaya",(.79,.66,.46),(1,.95,.78),.14,bump=0,glow=2.5),
]
RU,MA,PR,JA,KA,AL,SK,IR,PU,GO,PA,BE,SC,CL,HI = range(len(mats))
root = make("Hero_Garuda")
root.location=ORIGIN
root.rotation_euler.z=rad(90+AZIMUTH)
root.scale=(SIZE,)*3
root.empty_display_size=.45
feather_count = 0


class Batch:
    def __init__(self, name, pivot, parent=root):
        self.v,self.uv,self.shade,self.f,self.id=[],[],[],[],[]
        self.pivot=V(pivot)
        self.ob=make(name,bpy.data.meshes.new(PREFIX+name),parent)
        self.ob.location=self.pivot
    def grid(self,points,uv,n,material,closed=False,seed=.5,reverse=False):
        base=len(self.v)
        self.v.extend(tuple(p-self.pivot) for p in points)
        self.uv.extend(uv)
        self.shade.extend([seed]*len(points))
        for j in range(len(points)//n-1):
            for k in range(n if closed else n-1):
                a=base+j*n+k
                b=base+j*n+(k+1)%n
                self.f.append((a,a+n,b+n,b) if reverse else (a,b,b+n,a+n))
                self.id.append(material)
    def finish(self):
        mesh=self.ob.data
        mesh.from_pydata(self.v,[],self.f)
        for m in mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.array(self.id,'i'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.id),'?'))
        uv=mesh.uv_layers.new(name='Bulu')
        idx=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',idx)
        uv.data.foreach_set('uv',np.asarray(self.uv,'f')[idx].ravel())
        mesh.attributes.new('variasi','FLOAT','POINT').data.foreach_set('value',np.array(self.shade,'f'))
        self.v=self.f=self.uv=self.shade=self.id=None
        mesh.update()


def lerp(path,t):
    x=min(len(path)-1.000001,max(0,t)*(len(path)-1))
    i=int(x)
    p,q,r,w=[path[min(len(path)-1,max(0,j))] for j in (i-1,i,i+1,i+2)]
    f=x-i
    return q+.5*f*((r-p)+f*((2*p-5*q+4*r-w)+f*(3*q-p-3*r+w)))


def tube(batch,line,widths,m,seg=9,res=3,flat=1,axis=FRONT):
    line=list(map(V,line))
    if isinstance(widths,(int,float)): widths=[widths]*len(line)
    pts,uv=[],[]
    count=(len(line)-1)*res
    side=axis.copy()
    for j in range(count+1):
        t=j/count
        mid=lerp(line,t)
        radius=max(.00016,lerp(widths,t))
        tangent=(lerp(line,t+.0002)-lerp(line,t-.0002)).normalized()
        side=side-tangent*side.dot(tangent)
        if side.length<.0001:side=tangent.orthogonal()
        side.normalize()
        cross=tangent.cross(side)
        for k in range(seg):
            a=2*pi*k/seg
            pts.append(mid+radius*(flat*cos(a)*side+sin(a)*cross))
            uv.append((k/seg,t))
    batch.grid(pts,uv,seg,m,True)


def ell(batch,c,r,m,n=16,l=11,turn=None):
    pts,uv=[],[]
    for j in range(l+1):
        lat=-pi*.4999+pi*.9998*j/l
        for k in range(n):
            a=2*pi*k/n
            p=V((r[0]*cos(lat)*cos(a),r[1]*cos(lat)*sin(a),r[2]*sin(lat)))
            pts.append(V(c)+(turn@p if turn is not None else p))
            uv.append((k/n,j/l))
    batch.grid(pts,uv,n,m,True)


def feather(batch,a,b,w,m,normal=FRONT,bend=(0,0,0),roundness=.63,quality=1,spine=False):
    global feather_count
    feather_count+=1
    a,b,bend=V(a),V(b),V(bend)
    size=(b-a).length
    cols,rows=[(2,5),(3,9),(5,18),(7,32)][quality]
    seed=R.random()
    pts,uv,shaft=[],[],[]
    notch=rand(.42,.88)
    direction=R.choice([-1,1])
    tilt=rand(-.23,.20)
    for j in range(rows+1):
        t=j/rows
        p=a.lerp(b,t)+bend*(4*t*(1-t))
        d=(b-a+bend*(4-8*t)).normalized()
        x=d.cross(normal).normalized()
        face=x.cross(d).normalized()
        width=w*(.017+sin(pi*(.09+.91*t))**roundness)*(.8+.26*t)
        ridge=face*(width*.126)
        shaft.append(p+ridge+face*.0012)
        for i in range(-cols,cols+1):
            u=i/cols
            nick=exp(-((t-notch)*rows)**2*2)*.36 if i*direction==cols else 0
            fray=rand(.86,1.032) if abs(i)==cols else 1
            arc=.126-.29*abs(u)**1.4+tilt*u
            q=p+x*(u*width*fray*(1-nick))+face*(width*arc)
            q+=d*(width*abs(u)*(.093+rand(-.017,.017)))
            pts.append(q)
            uv.append((.5*u+.5,t))
    batch.grid(pts,uv,2*cols+1,m,False,seed)
    if quality>=2 and size>.20:
        # Serat bebas pada tepi luar bulu.
        for side in (-1,1):
            for j in range(2,rows,2 if quality==2 else 1):
                if (j+feather_count)%3==0:continue
                ix=j*(2*cols+1)+cols+side*cols
                p,q=pts[ix],pts[ix-side]
                spread=(p-q).normalized()
                along=(shaft[j+1]-shaft[j-1]).normalized()
                length=min(size*.092,.049)
                e=p+along*length+spread*(length*.31)
                batch.grid([p.lerp(q,.62),p+along*.004,e-spread*.00024,e],
                     [(.08,.48),(.12,.51),(.015,.82),(.01,.8)],2,m,False,seed)
    if spine:
        r=min(w*.048,.008)
        tube(batch,shaft,[r*(1-.92*i/rows) for i in range(rows+1)],MA if m!=JA else GO,5,1)


def plumage(batch,center,radii,rows,num,m,top=1.27,low=-1.18,length=.43):
    # Petak di permukaan elipsoid. Ujung menindih petak di bawahnya.
    c=V(center)
    rx,ry,rz=radii
    def surface(a,t):
        return c+V((rx*sin(a)*cos(t),-ry*cos(a)*cos(t),rz*sin(t)))
    for row in range(rows):
        t=low+(top-low)*row/(rows-1)
        count=max(8,int(num*cos(t)))
        for j in range(count):
            a=2*pi*(j+.48*(row%2)+rand(-.14,.14))/count
            t0=t+rand(-.05,.05)
            p=surface(a,t0)
            normal=V((sin(a)*cos(t0),-cos(a)*cos(t0),sin(t0))).normalized()
            delta=length/rz*rand(.86,1.14)
            end=surface(a+.13*sin(a)+rand(-.04,.04),max(-1.52,t0-delta))
            end+=normal*(length*rand(.22,.44))+V((.058*sin(a),.025,-.084))
            feather(batch,p-normal*.04,end,rx*pi/num*rand(1.52,2.1),m,
                    normal,normal*.064,rand(.54,.95),1 if cos(a)>.08 else 0)

body=Batch("Mantel dada",(0,0,1.35))
ell(body,(0,.12,2.13),(1.09,1.10,1.07),SK,38,24)
plumage(body,(0,.10,2.16),(1.13,1.15,1.11),13,45,RU,length=.405)
# Kerah panjang membentuk V di dada, lebih pendek ke arah pangkal sayap.
for row in range(6):
    for k in range(-9,10):
        u=(k+.45*(row%2))/10
        a=u*1.30
        z=1.89+row*.172+.32*abs(u)
        y=-1.08+.53*u*u+.26*(z-2.3)**2
        n=V((.55*u,-1,.12)).normalized()
        p=V((.997*sin(a),y,z))
        b=p+V((.20*u+rand(-.042,.042),-.144,-rand(.33,.49)))
        feather(body,p,b,rand(.074,.116),MA if row>3 else RU,n,
                (0,-.062,0),rand(.87,1.11),2)
for i in range(15):
    u=(i-7)/7
    feather(body,(u*.38,.3,1.87),(u*1.5,3.15-.55*abs(u),.42+.17*abs(u)),
            .19,PR,Z,(u*.19,0,.15),.43,2,True)
body.finish()

# Sayap setengah terbuka: primer tertekuk, sekunder menyambung ke dada,
# penutup kecil membalut bahu. Setiap ruas berotasi dari sendinya.
wings=[]
for sign in (-1,1):
    tag='kiri' if sign<0 else 'kanan'
    def pt(x,y,z):return V((sign*x,y,z))
    shoulder=Batch("Bahu "+tag,pt(.79,.02,2.77))
    tip=Batch("Remiges "+tag,pt(2.08,0,2.90))
    wings.append((sign,shoulder.ob,tip.ob))
    tube(shoulder,[pt(.67,.04,2.68),pt(1.12,.06,2.93),pt(1.66,.07,3.13),
                   pt(2.02,.04,3.05),pt(2.29,.04,2.74),pt(2.52,.11,2.37)],
          [.335,.40,.45,.413,.33,.107],SK,24,5)
    # Drape primer berbentuk sabit, pangkal tersembunyi di bawah coverts.
    for j in range(9):
        u=j/8
        p=pt(1.73+.55*u,.11-.17*u,3.14-.28*u)
        b=pt(1.45+1.22*u,-.45+.33*u,1.11+.87*u**1.7+.102*sin(j*3.9))
        feather(tip,p,b,.145-.036*u,PR,FRONT,pt(.24,-.27+.053*sin(j*2.4),.06),.74,3,True)
    for row in range(3):
        for j in range(12):
            u=(j+.3*(row%2))/12
            a=pt(.89+.98*u,.21-.18*row,2.88+.14*sin(u*pi)+.12*row)
            b=pt(1.03+.91*u,-.15-.18*row,2.16-.59*u+.27*row+rand(-.036,.045))
            feather(shoulder,a,b,.129,PR if row==0 else RU,FRONT,
                    pt(-.055,-.145,.018),.35,2)
    for k in range(16):
        u=k/15
        feather(shoulder,pt(1.42+.78*u,-.13,3.28-.28*u),
                pt(2.02+.88*u,-.47,2.21-.22*u+rand(-.06,.06)),.119,MA if k%4==0 else RU,
                FRONT,pt(.102,-.15,.075),.49,2)
    for row in range(7):
        for k in range(15):
            u=(k+.48*(row%2))/15
            x=.84+1.46*u
            y=-.32-.19*sin(u*pi)-.064*sin(row*pi/6)
            z=2.74+.274*sin(u*pi)-.21*u+.105*row
            p=pt(x,y+.128*(row/6)**2,z)
            b=pt(x+.12+.281*u+rand(-.051,.044),y-.144,z-rand(.27,.416)-.115*u)
            feather(shoulder,p,b,rand(.10,.137),MA if row>2 else RU,
                    FRONT,pt(.047,-.082,.066),.44,2)
    # Lapisan puncak bahu membulat, mengikuti garis sayap luar.
    for j in range(60):
        u=rand(0,1)
        x=1.01+1.19*u
        y=rand(-.41,.19)
        z=3.21+.31*sin(u*pi)-.134*u
        feather(shoulder,pt(x,y,z),pt(x+.32,y-.185,z+.083-.35*u),
                .092,MA, V((0,-.61,.792)),pt(.04,-.03,.104),.51,1)
    shoulder.finish()
    tip.finish()

# Sisik tarsus dan bantalan jari, tiga menghadap depan dan satu ke belakang.
feet=Batch("Tarsus dan kuku",(0,0,0))
for sign in (-1,1):
    thigh=(sign*.765,.12,1.26)
    ell(feet,thigh,(.372,.46,.54),SK,23,12)
    plumage(feet,thigh,(.39,.48,.545),8,19,KA,length=.237)
    ankle=V((.963*sign,-.19,.161))
    knee=V((.82*sign,.053,.99))
    tube(feet,[knee,knee.lerp(ankle,.6),ankle,ankle-Z*.115],[.124,.105,.14,.065],SC,19,5)
    for j in range(14):
        t=(j+.4)/14
        p=ankle.lerp(knee,t)
        r=.109+.038*abs(t-.57)
        ell(feet,p,(r,r+.013,.054),SC,16,6)
        ell(feet,p+FRONT*r*.83,(r*.82,.044,.044),SC,13,6)
    ell(feet,ankle,(.167,.18,.147),SC)
    for j,angle in enumerate((-.76,.016,.82,3.04)):
        a=angle*sign
        direction=V((sin(a),-cos(a),0))
        L=[.662,.805,.682,.49][j]
        def toe(t,z):return ankle+direction*(L*t)+Z*(z-.161)
        tube(feet,[toe(0,.153),toe(.28,.137),toe(.5,.103),toe(.8,.101),toe(1,.109)],
             [.097,.108,.092,.076,.071],SC,15,4)
        for k in range(10):
            t=(k+.53)/10
            ell(feet,toe(t,.141+.047*(1-t)**3+.011*sin(4*pi*t)),
                (.106-.026*t,L*.085,.051),SC,12,6,Matrix.Rotation(a,3,'Z'))
        # Kait kuku menyentuh rusuk atap; pusat telapak berada di atasnya.
        tube(feet,[toe(.94,.109),toe(1.01,.127),toe(1.10,.123),toe(1.18,.074),toe(1.21,.018),toe(1.20,-.015)],
             [.061,.069,.048,.032,.014,.0012],CL,14,5,1,Z)
# Sesuaikan telapak dan tiap ujung kuku dengan rusuk atap terdekat.
bpy.context.view_layer.update()
roof=s.objects['LOC_TennisIndoor'].matrix_world.inverted() @ root.matrix_world
for i,p in enumerate(feet.v):
    if p[2]>.32:continue
    x=(roof@V(p)).x
    z_roof=-8.4*(round(x/.34)*.34/20.4)**2
    weight=max(0,min(1,(.32-p[2])/.21))
    delta=(z_roof-.0009)/SIZE
    floor=delta
    z=p[2]+weight*delta
    if z<floor+.025:
        z=floor+.025*max(0,(p[2]+.015)/.04)**1.5
    feet.v[i]=(p[0],p[1],max(floor,z))
feet.finish()

# Kepala, iris, alis dan mahkota bergerak sebagai satu struktur.
head=Batch("Kepala", (0,-.67,2.91))
ell(head,(0,-.909,3.054),(.724,.645,.648),SK,42,24)
plumage(head,(0,-.889,3.061),(.728,.64,.651),10,36,RU,length=.309)
for sign in (-1,1):
    def pt(x,y,z):return V((sign*x,y,z))
    # Bulu aurikular, arah menyapu dari tepi paruh ke samping wajah.
    for row in range(10):
        for k in range(7):
            u=(k+.38*(row%2))/7
            z=2.63+.09*row+.086*u
            x=.151+u*.53
            y=-1.53+.343*u*u+.32*(z-3.10)**2
            if 2.956<z<3.34 and x<.55:continue
            dist=rand(.215,.37)
            feather(head,pt(x,y,z),pt(x+dist,y-.073,z+.145*(row-4)/4+rand(-.07,.041)),
                    rand(.049,.088),RU if row<5 else MA,FRONT,
                    pt(.018,-.046,-.02),.71,2)
    # Rongga mata, tepian gelap dan kelopak yang miring.
    eye=pt(.369,-1.501,3.118)
    ell(head,eye,(.209,.112,.196),SK,34,20)
    ell(head,eye+FRONT*.061,(.15,.105,.147),PU,38,27)
    # Iris melengkung dengan pigmen radial dan cincin limbal.
    center=eye+FRONT*.166+pt(-.017,0,-.009)
    pts=[];uv=[]
    for j in range(10):
        t=j/9
        r=.048+.076*t
        for k in range(112):
            a=2*pi*k/112
            pts.append(center+V((cos(a)*r,.038*t*t,sin(a)*r)))
            uv.append((k/112,t))
    head.grid(pts,uv,112,IR,True,reverse=True)
    ell(head,center+FRONT*.001,(.064,.017,.067),PU,32,16)
    ell(head,center+V((-.029,-.018,.039)),(.012,.005,.014),HI,14,8)
    ell(head,center+V((-.046,-.015,.024)),(.005,.003,.005),HI,10,6)
    for i in range(4):
        rim=[eye+pt((.144+.014*i)*cos(a),-.087+.013*i,-(.149+.014*i)*sin(a))
             for a in np.linspace(-.22,3.24,14)]
        tube(head,rim,.015 if i else .024,SK if i!=1 else PA,8,2)
    ridge=[pt(.097,-1.58,3.145),pt(.244,-1.65,3.166),pt(.419,-1.63,3.239),
           pt(.608,-1.493,3.312),pt(.824,-1.29,3.411)]
    tube(head,ridge,[.03,.068,.085,.072,.005],RU,16,6)
    for i in range(46):
        t=i/46
        p=lerp(ridge,t)+V((0,-rand(.042,.076),rand(-.039,.064)))
        feather(head,p,p+pt(rand(.098,.267),.046,rand(.049,.177)),rand(.015,.043),AL,
                FRONT,pt(.012,-.045,.016),.75,1)
    # Detail bulu kecil mengisi tepi pipi dan rahang.
    for i in range(165):
        x=rand(.19,.647)
        z=rand(2.68,2.96)
        y=-1.572+.35*(x-.21)**2
        start=pt(x,y,z)
        feather(head,start,start+pt(rand(.065,.19),-.023,rand(-.1,.016)),rand(.01,.026),AL,
                FRONT,pt(.004,-.018,0),.74,0)
    for k in range(9):
        u=k/8
        feather(head,pt(.407+.22*u,-.85,3.24),
                pt(.684+.62*u,-.782,3.982-.59*u+rand(-.09,.11)),
                rand(.081,.128),MA,FRONT,pt(.035,-.072,.064),.81,2,True)

# Paruh melengkung. Penampang berubah dari pangkal lebar ke ujung sempit.
tube(head,[(0,-1.416,3.008),(0,-1.566,3.032),(0,-1.772,3.012),(0,-1.938,2.973),
           (0,-2.09,2.87),(0,-2.156,2.705),(0,-2.162,2.547),(0,-2.13,2.424)],
     [.171,.252,.243,.206,.153,.083,.034,.001],BE,40,8,.885,Z)
tube(head,[(0,-1.4,2.847),(0,-1.64,2.832),(0,-1.848,2.822),(0,-2.019,2.788)],
     [.133,.184,.139,.033],BE,22,6,.484,Z)
for sign in (-1,1):
    def pt(x,y,z):return V((sign*x,y,z))
    hinge=[pt(.06,-2.106,2.69),pt(.146,-2.016,2.799),pt(.245,-1.831,2.851),
           pt(.346,-1.655,2.846),pt(.464,-1.58,2.891)]
    tube(head,hinge,[.018,.028,.037,.031,.006],BE,16,6)
    tube(head,[p-Z*.023+FRONT*.009 for p in hinge],[.002,.006,.009,.009,.001],SK,8,5)
    nose=pt(.174,-1.962,3.070)
    turn=Matrix.Rotation(-sign*.47,3,'Y')@Matrix.Rotation(-.41,3,'X')
    ell(head,nose,(.037,.027,.059),SK,20,14,turn)
    lip=[nose+turn@V((.042*cos(a),-.006,.064*sin(a))) for a in np.linspace(0,2*pi,27)]
    tube(head,lip,.008,SC,8,2)
# Jambul elang bertingkat, batang dan vanes tersendiri.
for k in range(-5,6):
    u=k/5
    x=u*.51
    start=(x*.71,-.95+abs(u)*.23,3.367-.125*abs(u))
    end=(.464+u*.77,-.238+.21*abs(u),5.022-.95*abs(u)+rand(-.052,.052))
    feather(head,start,end,.117+.042*(1-abs(u)),JA if k in (-2,0,3) else MA,
            FRONT,(-.032,-.205,.039),.734,3,True)

# Relief mahkota dengan garis timbul, bidang patina, butir logam dan sulur spiral.
for sign in (-1,1):
    def pt(x,y,z):return V((sign*x,y,z))
    for k,(points,width) in enumerate([
        ([(.014,-1.608,3.219),(.071,-1.606,3.454),(.146,-1.545,3.699),(.104,-1.389,3.941)],.078),
        ([(.083,-1.642,3.236),(.181,-1.637,3.437),(.318,-1.562,3.563),(.433,-1.394,3.796)],.089),
        ([(.19,-1.613,3.266),(.327,-1.61,3.391),(.515,-1.514,3.469),(.666,-1.329,3.625)],.067)]):
        line=[pt(*p) for p in points]
        centers=[lerp(line,j/24) for j in range(25)]
        widths=[width*(.06+sin(pi*t)**.77) for t in np.linspace(0,1,25)]
        tube(head,centers,widths,PA,14,1,.48)
        for side in (-1,1):
            pipe=[]
            for j,p in enumerate(centers):
                tangent=(centers[min(24,j+1)]-centers[max(0,j-1)]).normalized()
                across=FRONT.cross(tangent).normalized()
                pipe.append(p+across*widths[j]*side*.936+FRONT*.017)
            tube(head,pipe,.013,GO,9,1)
        filigree=[]
        for j,p in enumerate(centers):
            offset=sin(j*.36)*widths[j]*.44
            filigree.append(p+pt(offset,-widths[j]*.56-.009,0))
            if j%3==0 and 1<j<23:
                ell(head,p+pt(-offset,-widths[j]*.53-.004,.0),(.011,.011,.014),GO,9,6)
        tube(head,filigree,.0088,GO,7,1)
    curl=[pt(.298+(.009+.0042*t)*cos(t),-1.688+.0017*t,3.466+(.009+.0042*t)*sin(t))
          for t in np.linspace(0,pi*4.6,54)]
    tube(head,curl,.0094,GO,8,1)
tube(head,[(0,-1.646,3.204),(0,-1.649,3.43),(0,-1.58,3.683),(0,-1.423,3.936)],
     [.003,.035,.038,.002],GO,10,5)
head.finish()

# Model terbang tetap aktif hingga kamera berganti.
def visible(ob,new):
    for frame,state in [(FIRST-1,new),(FIRST,not new)]:
        for prop in ('hide_render','hide_viewport'):
            setattr(ob,prop,state)
            ob.keyframe_insert(data_path=prop,frame=frame)


visible(old,False)
for ob in list(col.objects):
    if ob.type=='MESH':
        visible(ob,True)
        ob['Potret']=True

def key(ob,prop,val,f):
    setattr(ob,prop,val)
    ob.keyframe_insert(data_path=prop,frame=f)


for sign,shoulder,tip in wings:
    for f,upper,outer in [(225,6,11),(229,0,0),(234,-6,-13),(238,-7.2,-16),(240,-7,-15)]:
        key(shoulder,"rotation_euler",(0,rad(-sign*upper),rad(sign*upper*.57)),f)
        key(tip,"rotation_euler",(0,rad(-sign*outer),rad(sign*outer*.9)),f)
        key(tip,"location",V((sign*2.08,0,2.9))+V((sign*.015*upper,.007*upper,.018*upper)),f)
for f,pitch,roll,yaw in [(225,3,-1,-8),(229,0,-1,-6),(235,-1.9,.7,-2),(240,-3.4,.4,3)]:
    key(head.ob,'rotation_euler',(rad(pitch),rad(roll),rad(yaw)),f)
    key(body.ob,'scale',(1,1+.004*sin(f*.4),1+.011*cos(f*.4)),f)

eye_focus=make("Fokus iris",parent=head.ob)
eye_focus.location=V((-.352,-1.663,3.109))-head.pivot
eye_focus.empty_display_size=.05
cam.data.dof.focus_object=eye_focus
cam.data.dof.aperture_fstop=2.8
cam.data.lens=34
s.frame_set(POSE)
basis=root.matrix_world.copy()
for f,dist,truck in [(225,11.03,-.065),(229,10.68,0),(240,10.26,.167)]:
    pos=basis@V((truck,-dist,2.80))
    target=basis@V((0,-.41,2.482))
    key(cam,'location',pos,f)
    key(cam,'rotation_euler',(target-pos).to_track_quat('-Z','Y').to_euler(),f)
fill=s.objects["Senayan LD | Fill"]
fill.location=basis@V((2.25,-5.63,5.74))
fill.rotation_euler=(basis@V((0,-.9,2.57))-fill.location).to_track_quat('-Z','Y').to_euler()
fill.data.energy=535
fill.data.size=3.95
fill.data.color=(1,.832,.652)
# Pantulan lebar membantu memperlihatkan tekstur bulu.
bounce=make("Pantul atap",bpy.data.lights.new(PREFIX+"Reflektor","AREA"))
bounce.location=basis@V((-3.24,-4.1,2.73))
bounce.rotation_euler=(basis@V((0,-.63,2.71))-bounce.location).to_track_quat('-Z','Y').to_euler()
bounce.data.energy=145
bounce.data.color=(.76,.84,1)
bounce.data.size=3.63
visible(bounce,True)
s.view_settings.exposure=-.36
sun=s.objects["Senayan LD | Sinar tepi"]
sun.data.energy=5.2
sky=s.world.node_tree.nodes.get('Sky Texture')
sky.sun_intensity=.57
sky.dust_density=1.43
# Reflektor dari belakang kiri mempertegas tepi jambul.
edge=make("Semburat senja",bpy.data.lights.new(PREFIX+"Tepi","AREA"))
edge.location=basis@V((-2.6,3.5,5.61))
edge.rotation_euler=(basis@V((0,-.62,2.65))-edge.location).to_track_quat('-Z','Y').to_euler()
edge.data.color=(1,.73,.397)
edge.data.size=2.2
edge.data.energy=1960
visible(edge,True)
s.frame_set(POSE)
bpy.context.view_layer.update()
root['Jumlah bulu']=feather_count
print("SURYA",feather_count,"bulu",sum(len(o.data.polygons) for o in col.objects if o.type=='MESH'),"bidang",flush=True)
