"""Model lingkungan dalam satuan 10 m, titik asal di Tennis Indoor. Tidak memuat gambar."""
from pathlib import Path
import math,sys,random
from math import sin,cos,pi,sqrt
import bpy
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'v5/scripts'))
import jakarta as jk
out=root/'v5/film3d'
rng=random.Random(72)
r=np.random.default_rng(47)
mx,my=jk.MONAS
bpy.ops.wm.read_factory_settings(use_empty=True)
# Vektor per sudut XYZ, UV lokal, ID bahan, variasi, tinggi.
parts=[]
def batch(p,uv,kind,seed,h):
    n=len(p)
    buf=np.empty((n,8),'f')
    buf[:,:3]=p
    buf[:,3:5]=uv
    buf[:,5]=kind
    buf[:,6]=seed
    buf[:,7]=h
    parts.append(buf)
def export(n):
    a=np.concatenate(parts)
    np.save(out/(n+'.npy'),a)
    print(n,len(a)//3,'segitiga',flush=True)
    parts.clear()

def tower(q,z,h,kind=1,seed=None,scale=1.,roof=2):
    q=np.asarray(q)
    if seed is None:seed=rng.random()
    c=q.mean(0)
    top=c+(q-c)*scale
    S=len(q)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.roll(q,-1,0)-q,axis=1))]
    bottom=np.c_[q,np.full(S,z)]
    high=np.c_[top,np.full(S,h)]
    pts=np.stack([bottom,np.roll(bottom,-1,0),np.roll(high,-1,0),high],1)
    tex=np.zeros((S,4,2))
    tex[:,[0,3],0]=u[:-1,None]
    tex[:,[1,2],0]=u[1:,None]
    tex[:,[2,3],1]=h-z
    tri=[0,1,2,0,2,3]
    batch(pts[:,tri].reshape(-1,3),tex[:,tri].reshape(-1,2),kind,seed,h-z)
    if roof:
        t=np.stack([high,np.roll(high,-1,0),np.tile([*c,h],(S,1))],1).reshape(-1,3)
        batch(t,t[:,:2],roof,seed,h-z)

def box(x,y,z,w,d,h,m,seed=.5):
    tower([(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)],z,z+h,m,seed,roof=m)
def circle(x,y,r,n=64,angle=0,aspect=1):
    a=np.arange(n)*pi*2/n+angle
    return np.c_[x+np.cos(a)*r,y+np.sin(a)*r*aspect]
def ring(x,y,z,radius,h,kind,n=72,scale=1.,angle=0,roof=0,aspect=1.):
    tower(circle(x,y,radius,n,angle,aspect),z,z+h,kind,.48,scale,roof)

# Tapak jalan yang sebenarnya dan arus dua arah.
L=[]
for e in jk.muat(root.as_posix(),'jalan'):
    t=e['tags']
    key=t['highway'].replace('_link','')
    q=jk.titik(e['geometry'])
    if len(q)<2:continue
    w=7.5 if t['highway'].endswith('_link') else jk.LEBAR[key]
    L.append((q,w,(rng.random(),w/26,0,0),(.24+.016*w)+(7.5 if key=='motorway' else 0)))
p,F,uv,sf=jk.pita(L,0)
idx=[0,1,2,0,2,3]
ii=F[:,idx].ravel()
batch(p[ii],uv.reshape(-1,4,2)[:,idx].reshape(-1,2),3,sf[ii,0],sf[ii,1])
box(50,180,-.4,2600,2600,.4,4)
export('jalan')

# Pertahankan tapak OSM. Beri detail tajuk, sirip kaca, lantai mekanikal,
# dek, penangkal petir dan bagian atap pada gedung tinggi.
S,H=jk.denah(root.as_posix())
for q,h in zip(S,H):
    x,y=q[0]
    if h<24 and min((x-mx)**2+(y-my)**2,(x-80)**2+(y+74)**2)>204**2:continue
    if (x-mx)**2+(y-my)**2<36 or abs(x)<4 and abs(y)<4:continue
    c=q.mean(0)
    h*=.1
    seed=rng.random()
    if h<6:
        tower(q,0,h,1,seed)
        continue
    top=rng.uniform(.905,.982)
    tower(q,0,h*top,1,seed)
    shrink=rng.uniform(.76,.99)
    a=(q-c)*shrink+c
    tower(a,h*top,h,1,seed,scale=.93)
    if seed>.31:
        tower(q,h*top-.055,h*top,5,seed,roof=0)
    if h>11:
        # Bidang ganda, pengikat lantai, bingkai sudut, teras servis dan kisi mahkota.
        if seed>.3:
            for px,py in q[::max(1,len(q)//9)]:
                box(px,py,0,.074,.074,h*top,16,seed)
        for band in range(1,1+int(seed*5)):
            level=band/(1+int(seed*5))
            tower((q-c)*1.012+c,h*top*level,h*top*level+.115,16,seed,roof=0)
        for i in range(3):
            tower(a,h-.094*i-.092,h-.094*i-.06,16,seed,roof=0)
        if seed<.32:
            tower((a-c)*.73+c,h,h+.47,12,seed,.84)
            tower((a-c)*.64+c,h+.47,h+.52,5,seed)
        elif seed>.63:
            for px,py in a[::max(1,len(a)//18)]:
                box(px,py,h*top,.068,.068,h*(1-top)+.26,16,seed)
        # Mahkota dan dek yang mengikuti denah, sudut divariasikan.
        tower((a-c)*.92+c,h,h+.14,5,seed,roof=0)
        for k in range(int(seed*5)+2):
            px,py=c+(a[rng.randrange(len(a))]-c)*.45
            box(px,py,h,.32,.32,rng.uniform(.15,.47),2)
        if seed>.49:
            ring(*c,h,.032,1.37,2,8)
            ring(*c,h+1.37,.052,.09,6,8,roof=6)
export('menara')
# Tugu marmer, museum, pelataran, mahkota, jendela dek pandang.
def square(r,z,h,m,scale=1,roof=0):
    ring(mx,my,z*.1,r*sqrt(2)*.1,h*.1,m,4,scale,pi/4,roof)
for k in range(12):square(48-.57*k,.38+.19*k,.2,8,roof=8)
square(41,2.3,2.0,12,roof=8)
square(40.9,4.24,.1,10)
square(12,4.25,1.75,8,.77)
square(9.24,6,3,7,1.1)
square(10.16,9,4,7,1.47)
square(14.94,13,4,7,1.51)
square(22.55,17,1.85,12,roof=8)
square(22.6,18.84,.32,10,roof=8)
square(7.4,19.16,5,7,.86)
square(6.36,24.16,88.84,7,.453)
square(2.9,113,2,7,1.92)
square(5.55,115,2.43,12,roof=8)
square(5.65,117.43,.54,10,roof=8)
for i in range(48):
    u=i/48
    rad=.355*max(.005,sin((u*.79+.21)*pi)**.76)
    a=np.arange(72)*pi/36
    w=rad*(1+.18*np.sin(9*a-7*u)+.1*np.sin(17*a-4*u))
    q=np.c_[mx+w*np.cos(a)+.155*u**3,my+w*np.sin(a)+.03*sin(5*u)]
    tower(q,11.80+1.5*u,11.80+1.5*(u+1/48),9,.45,1. if i<47 else .01,0)
for radius in (7.8,8.4,16,17.4,27,28):
    ring(mx,my,.045,radius,.01,8,144,1+.42/radius,roof=0)
    ring(mx,my,.068,radius,.025,10,144,1+.018/radius,roof=0)
for i in range(4):
    a=i*pi*.5
    box(mx+cos(a)*22,my+sin(a)*22,.008,36 if i%2==0 else 1.9,1.9 if i%2==0 else 36,.024,8)
    for side in [-1,1]:
        for k in range(49):
            d=4.85+k*.72
            x=mx+d*cos(a)-.86*side*sin(a)
            y=my+d*sin(a)+.86*side*cos(a)
            box(x,y,0,.014,.014,.29,2)
            box(x,y,.29,.055,.055,.055,10)
# Pepohonan berkelompok dengan kanopi tak beraturan
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1)
b=bpy.context.object
tree=np.array([p.co[:] for p in b.data.vertices])
tf=np.array([p.vertices[:] for p in b.data.polygons]).ravel()
for x0,y0,w,n in [(mx,my,41,9900),(26,12,52,5100)]:
    for _ in range(5):
        x,y=r.uniform(-w,w,(2,n//5))
        rad=np.hypot(x,y)
        good=(np.minimum(abs(x),abs(y))>1.2)&(rad>9)&(abs(rad-16.8)>1.45)&(abs(rad-27.8)>1.7)
        if x0==26:good&=(abs(x+x0)>6.5)|(abs(y+y0)>12)
        x,y=x[good],y[good]
        a=r.uniform(.27,.86,len(x))
        p=np.c_[x+x0,y+y0,a*.91][:,None,:]+tree[None,:,:]*a[:,None,None]*r.uniform(.68,1.22,(len(x),len(tree),1))
        pp=p[:,tf].reshape(-1,3)
        batch(pp,pp[:,:2],11,np.repeat(r.random(len(x)),len(tf)),np.repeat(a,len(tf)))
export('tugu')

# Tennis Indoor, bentuk dasar melengkung dan pelat aluminium berlubang.
for i in range(144):
    x=-3.13+6.26*i/144
    u=x/3.13
    y=-1.72+.63*u*u
    top=1.72-.84*u*u-.11*u**8
    q=circle(x,y,.0265,12,aspect=1.88)
    tower(q,.36,top,14,i/144,1.,14)
    if i%4==0:box(x,y+.037,0,.019,.023,.377,2)
box(0,-1.64,.32,2.34,.47,.042,2)
box(0,-1.889,.31,2.34,.01,.012,10)
for k in range(27):box(-1.10+.085*k,-1.8,.307,.03,.034,.01,10)
box(0,-1.27,0,5.74,.48,.365,12)
for side in [-1,1]:
    for k in range(10):
        x=side*(1.31+.165*k)
        box(x,-1.54,0,.092,.19,.34,16,.42)
    for k in range(4):
        x=side*(1.22+.39*k)
        y=-2.23-.24*k
        box(x,y,0,.012,.012,.47,16)
        box(x,y,.469,.052,.052,.017,10)
    for k in range(12):
        x=side*(1.38+.117*k)
        box(x,-1.99,0,.095,.052,.078,16)
        box(x,-2,.078,.088,.053,.012,10)
    for k in range(72):
        x=side*r.uniform(2.85,5.6)
        y=r.uniform(-2.8,.5)
        h=r.uniform(.15,.76)
        radius=r.uniform(.073,.29)
        p=np.array([x,y,h])+tree*radius*r.uniform(.7,1.21,(len(tree),1))
        q=p[tf]
        batch(q,q[:,:2],11,r.random(),h)
for k in range(7):
    box(0,-1.943+.062*k,.018*k,2.53-.035*k,.28,.017,16)
    box(0,-2.084+.062*k,.018*k,2.53-.035*k,.01,.004,10)
for k in range(11):
    box((k-5)*.196,-1.612,.115,.009,.14,.201,2)
# Huruf sungguhan dengan bevel.
font=bpy.data.curves.new('Senayan','FONT')
font.body='TENNIS INDOOR SENAYAN'
font.align_x='CENTER'
font.align_y='CENTER'
font.font=bpy.data.fonts.load(str(root/'assets/fonts/Poppins-700.ttf'))
font.extrude=.023
font.bevel_depth=.006
o=bpy.data.objects.new('papan nama',font)
bpy.context.collection.objects.link(o)
bpy.context.view_layer.update()
m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
m.calc_loop_triangles()
p=np.array([v.co[:] for v in m.vertices])*(2.50/o.dimensions.x)
p=np.c_[p[:,0],-1.814-p[:,2],p[:,1]+.534]
f=np.array([t.vertices[:] for t in m.loop_triangles]).ravel()
batch(p[f],p[f,:2],15,.4,1.)
export('gedung')

