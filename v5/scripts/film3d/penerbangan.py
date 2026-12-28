"""Penerbangan eksterior v5f. Tiap potongan mempunyai ruang, kecepatan dan praroll sendiri."""
from pathlib import Path
import math,sys
from math import pi
import numpy as np
from mathutils import Matrix,Quaternion,Vector as V
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
import garuda as g
import anatomi

out=here.parents[1]/'film3d'
_,d=anatomi.model()
names=list(d['tulang'])
assert names==list(np.load(out/'sayap.npz')['names'])
g.atur(DURASI=3.,TIBA=2.11,LAHIR=False,SKALA=.86)
dt=1/g.HZ
t=np.arange(-120,421)*dt
def ease(a,b):
    x=np.clip((t-a)/(b-a),0.,1.)
    return x*x*x*(10+x*(-15+6*x))
def bump(m,s):return np.exp(-((t-m)/s)**2)
def deriv(x):return np.gradient(x,dt,axis=0)
def later(x,delay):return np.interp(t+delay,t,x)
def beat(f,origin):return 2*pi*(np.cumsum(f)*dt-origin)
# Tanda positif = belok ke kiri. Sumbu kanan terangkat, kepala menatap ke dalam tikungan.
def path(shot):
    g.TIBA=2.11 if shot==3 else 10.
    H=np.zeros_like(t)
    if shot==0:
        x=-6.5+2.32*t+.82*np.sin(1.91*t-.5)
        y=-9.35*t-.32*t*t
        z=22.8-8.25*t+1.03*t*t
        amp=26-17*bump(.73,.43)+9*bump(1.96,.41)
        F=beat(.84+.19*bump(1.96,.51),.70)
    elif shot==1:
        a=.26+.485*t+.22*t*t-.048*t**3
        r=14.7+.72*np.cos(1.78*t-.15)
        x,y=np.cos(a)*r,np.sin(a)*r
        z=12.98-1.37*t+.24*t*t+.64*np.sin(2.05*t-.65)
        F=beat(.91-.27*bump(1.3,.41),.82)
        amp=28.-19*bump(1.33,.39)+3*bump(2.31,.36)
    elif shot==2:
        x=55-3.2*t-1.46*np.sin(t*2.06+.24)
        y=-35.-9.98*t
        z=21.8-1.38*t+.69*np.sin(2.15*t-.51)
        amp=29.-14.*bump(1.37,.29)+2*bump(2.17,.34)
        F=beat(.93-.14*bump(1.39,.33),1.1)
    else:
        # Laju masih tinggi saat masuk frame. Membuka ekor dan menaikkan dada sebelum berhenti.
        H=ease(.94,2.06)
        x=4.9*(1.-ease(-1.14,1.88))-.35*bump(1.26,.47)+.104*np.sin(3.9*t)*H
        y=26.8*(1.-ease(-.95,2.21))+.19*np.sin(3.82*t)*H
        z=3.57+9.7*(1.-ease(-.64,1.98))-.27*bump(1.30,.34)+.23*bump(1.99,.32)
        F=beat(.86+.235*bump(1.58,.53)-.073*H,1.08)
        amp=24.+11*bump(1.43,.54)+3*H
    pos=np.stack([x,y,z],1)
    direction=deriv(pos)
    heading=np.unwrap(np.arctan2(-direction[:,0],direction[:,1]))
    speed=np.linalg.norm(direction[:,:2],axis=1)
    pitch=np.arctan2(direction[:,2],speed)
    if shot==3:
        heading=np.where(t>1.5,heading[np.searchsorted(t,1.5)],heading)
        heading=heading*(1-H)+round(heading[120]/pi)*pi*H
        pitch=pitch*(1.-ease(1.4,1.79))+.19*ease(1.4,1.79)
    omega=deriv(heading)
    bank=np.degrees(np.arctan(speed*later(omega,.18)/16.))
    bank=g.lembut(bank[:,None],10)[:,0]
    bank=39.*np.tanh(bank/39.)*(1-H)+1.76*np.sin(t*3.47+shot)
    # Pusat massa sedikit tertinggal dari dorongan sayap.
    pos[:,2]-=(.163+.037*H)*amp/30*np.sin(F-.71)
    pos[:,2]+=.024*np.sin(F*2.)*amp/30
    vel=deriv(pos)
    pitch=np.degrees(pitch)*(1-H)+H*56.+4.+2.25*np.cos(F-.6)+6*bump(1.71,.23)*(shot==3)
    rot=[]
    for yaw,tilt,roll in zip(heading,pitch,bank):
        m=g.rot('Z',math.degrees(yaw))@g.rot('X',tilt)@g.rot('Y',-roll)
        q=m.to_quaternion()
        if rot and q.dot(Quaternion(rot[-1]))<0:q.negate()
        rot.append(tuple(q))
    G=(t,pos,np.array(rot),vel,H,np.full_like(t,.86),F,amp)
    return G,bank,omega

def animate(shot):
    G,bank,omega=path(shot)
    _,pos,R,vel,H,size,F,A=G
    sim=g.simulasi(d,G)
    sim['belok']=np.clip(np.degrees(later(omega,.24))*.32,-24,24)
    result=[]
    T=d['tulang']
    for i in range(120,480,2):
        D=g.pose(d,i,G,sim)
        # Leher mengimbangi bank. Ujung sayap sisi luar menerima dorongan lebih besar.
        level=g.di(T['leher2'],g.rot('Y',.68*bank[i])@g.rot('X',-1.6*math.cos(F[i]-.42)-H[i]*16))
        for n in ('leher2','kepala','jambul'):
            D[n]=level@D[n]
        for side,sign in [('R',1),('L',-1)]:
            root=V((sign*g.BAHU.x,g.BAHU.y,g.BAHU.z))
            inside=-sign*bank[i]/38.
            sweep=inside*(5.5+2.6*math.cos(F[i]))+H[i]*5*math.cos(F[i]-.45)
            if shot==0:sweep+=13.*math.exp(-((t[i]-.92)/.54)**2)
            twist=g.di(root,g.rot('Z',-sign*sweep)@g.rot('X',-inside*4.6))
            for n in names:
                if n.endswith(side) or n.endswith(side+'u'):
                    if n.startswith('kaki'):
                        D[n]=D[n]@g.di(T[n],g.rot('X',22*H[i]))
                    else:D[n]=twist@D[n]
        # Ekor bertindak sebagai kemudi, kemudian mengembang saat pendekatan.
        rudder=g.di(g.PINGGUL_EKOR,g.rot('Y',bank[i]*.31)@g.rot('X',4*math.sin(F[i]-.92)))
        for n in names:
            if n.startswith('ekor'):D[n]=rudder@D[n]
        world=Matrix.LocRotScale(V(pos[i]),Quaternion(R[i]),V((size[i],)*3))
        result.append([np.array(world@D[n],dtype='f') for n in names])
    take=slice(120,480,2)
    print('shot',shot,'bank',bank[take].min(),bank[take].max(),'cycles',np.ptp(F[take])/(2*pi),flush=True)
    return dict(bones=np.array(result),p=pos[take],v=vel[take],size=size[take],h=H[take],bank=bank[take],phase=F[take])
shots=[animate(k) for k in range(4)]
np.savez(out/'lintas.npz',**{k:np.concatenate([s[k] for s in shots]) for k in shots[0]})

