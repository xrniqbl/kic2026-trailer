"""Ukur posisi dada, laju dan batas sayap di bingkai final."""
from pathlib import Path
import numpy as np
from kamera import orbit
base=Path(__file__).resolve().parents[2]/'film3d'
data=np.load(base/'sayap.npz')
z=np.load(base/'lintas.npz')
p=z['p']
B=z['bones']
v=data['v']
idx=np.flatnonzero((v[:,7]>.92)&(np.abs(v[:,0])>1.42))
pos=np.c_[v[idx,:3],np.ones(len(idx))]
weights=v[idx,17:]
ids=v[idx,13:17].astype(int)
def projected(i):
    _,eye,aim,lens,_=orbit(i/60)
    f=aim-eye
    f/=np.linalg.norm(f)
    r=np.cross(f,[0,0,1])
    r/=np.linalg.norm(r)
    u=np.cross(r,f)
    tri=np.einsum('njxy,ny,nj->nx',B[i][ids,:3],pos,weights)
    points=np.vstack((p[i],tri))-eye
    xy=points@np.array([r,u]).T/(points@f)[:,None]*(lens/36)*[1,16/9]+.5
    return np.r_[xy[0],xy[:,0].min(),xy[:,0].max(),xy[:,1].min(),xy[:,1].max()]
q=np.array([projected(i) for i in range(len(p))])
for j in range(4):
    a=q[180*j:180*j+180]
    print(j,'min',a.min(0).round(2),'max',a.max(0).round(2),'max change',np.abs(np.diff(a,axis=0)).max(0).round(3))
    print('crop',np.flatnonzero((a[:,2]<0)|(a[:,3]>1)|(a[:,4]<0)|(a[:,5]>1)))
    print('body',a[::24,:2].round(2).T)
    assert np.isfinite(a).all()
    assert np.abs(np.diff(a[:,:2],axis=0)).max()<.04

