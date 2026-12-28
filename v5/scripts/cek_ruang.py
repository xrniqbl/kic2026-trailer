"""Periksa seluruh mesh terdeformasi pada 60 fps terhadap objek panggung."""
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree
import bpy
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/p) for p in ('v5/scripts','v3/scripts','blender')]
import assets as A
import venue3d as VN
A.reset()
VN.crowd=lambda *a,**k:lambda f:None
VN.build_stage(root.as_posix(),'stage')
dg=bpy.context.evaluated_depsgraph_get()
T=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.split('.')[0] in ('beam','fog','pool','floor','pit','seam','sign') or o.name.startswith('trophy'):continue
    e=o.evaluated_get(dg)
    m=e.to_mesh()
    if len(m.polygons):
        p=np.array([e.matrix_world@v.co for v in m.vertices])
        T.append((o.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,[tuple(q.vertices) for q in m.polygons])))
    e.to_mesh_clear()
base=root/'v5/garuda_cut'
z=np.load(base/'sayap.npz')
v,tri=z['v'],z['tri']
motion=np.load(base/'dalam.npz')['bones']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
f0,f1,step=map(int,args or (15,810,1))
# Kelompok segitiga berurutan. Kotak pembatas tiap kelompok mencakup semua titik.
points=np.c_[v[:,:3],np.ones(len(v),'f')]
weights=[]
for k in range(4):
    ix=np.flatnonzero(v[:,17+k]>0)
    weights.append((ix,v[ix,13+k].astype('i'),points[ix]*v[ix,17+k:18+k]))
obstacles=np.array([[x[1],x[2]] for x in T])
total=0
groups=np.r_[tri,np.repeat(tri[-1:],-len(tri)%96,axis=0)].reshape(-1,96,3)
# Petakan tiap kelompok ke titik uniknya.
gv=np.sort(groups.reshape(len(groups),-1),axis=1)
sel=np.diff(gv,axis=1,prepend=-1)!=0
flat=gv[sel]
start=np.cumsum(np.r_[0,sel.sum(1)[:-1]])
for i in range(f0,f1,step):
    P=np.zeros((len(v),3),'f')
    for ix,ids,w in weights:
        if len(ix):P[ix]+=np.einsum('ijk,ik->ij',motion[i,ids,:3],w)
    p=P[flat]
    lo=np.minimum.reduceat(p,start,axis=0)
    hi=np.maximum.reduceat(p,start,axis=0)
    test=np.flatnonzero(((obstacles[:,1]>=lo.min(0))&(obstacles[:,0]<=hi.max(0))).all(1))
    for k in test:
        name,a,b,obj=T[k]
        hit=((lo<=b)&(hi>=a)).all(1)
        if not hit.any():continue
        faces=groups[hit].reshape(-1,3)
        G=P[faces]
        pick=((G.min(1)<=b)&(G.max(1)>=a)).all(1)
        if not pick.any():continue
        G=G[pick]
        tree=BVHTree.FromPolygons(G.reshape(-1,3),np.arange(len(G)*3).reshape(-1,3),all_triangles=True)
        pairs=tree.overlap(obj)
        if pairs:
            total+=1
            pts=G[[r for r,_ in pairs]].reshape(-1,3)
            print(i,name,len(pairs),a.round(2),b.round(2),pts.min(0).round(2),pts.max(0).round(2),flush=True)
    if i%120==0:print("FRAME",i,flush=True)
print('TABRAK',total,flush=True)
