"""Ekspor geometri dan matriks tulang 60 Hz langsung dari rig Blender untuk komposit GPU."""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'v5/scripts'))
import garuda as g
out=root/'v5/film3d'
out.mkdir(exist_ok=True)
sys.path.insert(0,str(Path(__file__).parent))
import anatomi
j,d=anatomi.model()
anatomi.acting()
names=list(d['tulang'])
idx={n:i for i,n in enumerate(names)}
weights=np.zeros((len(j.v),8),'f')
for i,row in enumerate(j.bobot):
    for k,(n,w) in enumerate(row):
        weights[i,k]=idx[n]
        weights[i,k+4]=w
faces=[]
mat=np.zeros(len(j.v),'f')
for f,m in zip(j.f,j.mat):
    mat[list(f)]=m
    for k in range(1,len(f)-1):faces.append((f[0],f[k],f[k+1]))
pos=np.asarray(j.v,'f')
tri=np.asarray(faces,'i')
a,b,c=pos[tri].transpose(1,0,2)
n=np.cross(b-a,c-a)
n/=np.maximum(1e-10,np.linalg.norm(n,axis=1,keepdims=True))
normal=np.zeros_like(pos)
for i in range(3):np.add.at(normal,tri[:,i],n)
normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=1,keepdims=True))
np.savez(out/'sayap.npz',v=np.ascontiguousarray(np.c_[pos,normal,j.uv,j.sifat,mat,weights],'f'),tri=tri,names=names)
def bake(title):
    t,p,r,v,h,size=g.lintasan()
    G=(t,p,r,v,h,size,*g.kepakan(t,h))
    sim=g.simulasi(d,G)
    frames=np.arange(int(-g.AWAL*g.HZ),int((g.DURASI-g.AWAL)*g.HZ),2)
    bones=[]
    for i in frames:
        pose=g.pose(d,i,G,sim)
        world=Matrix.LocRotScale(V(p[i]),Quaternion(r[i]),V((size[i],)*3))
        bones.append([np.asarray(world@pose[n],dtype='f') for n in names])
    np.savez(out/(title+'.npz'),bones=np.array(bones),p=p[frames],v=v[frames],size=size[frames],h=h[frames])
    print(title,len(frames),flush=True)
bake('dalam')
# Koordinat relatif untuk tiap shot. 1 unit = 10 m, rentang luar ~67 m.
# Turun melalui awan, sekali putar mengelilingi tugu, meluncur ke arah Senayan, mengerem di atas atap.
route=[(0,54,53),(0,32,36),(1,16,24),(4,5,16)]
for a in np.linspace(.27,-math.pi*1.95,21):
    route.append((4+9*math.cos(a),-5+9*math.sin(a),15+a*.64))
route += [(11,-12,10),(4,-26,8),(-2,-39,7),(-4,-53,6),(-2,-61,5),(0,-66,5.5),(0,-69,6.0)]
g.atur(DURASI=12,TIBA=10.34,IRAMA=.67,SKALA=.86,GRAV=29.,LAHIR=False,JALUR=route,LUNCUR=((.05,1.20),(2.55,4.3),(5.05,6.35),(7.34,8.6)))
bake('luar')
