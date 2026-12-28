"""Detail permukaan dan pose baru untuk rangka Garuda v5."""
import math,random
import numpy as np
from mathutils import Vector as V, Matrix
import garuda as g

def model():
    j,d=g.bangun(geometri=True)
    rng=random.Random(401)
    g.rnd.seed(101)
    # Lebarkan sternum, pangkal leher, dan paha, tanpa mengubah rentang sayap.
    for i,weights in enumerate(j.bobot):
        x,y,z=j.v[i]
        for n,w in weights:
            if n in ('badan','leher1','leher2'):
                k=.24*w*math.exp(-((y-.5)/.68)**2)
                x*=1+k
                z=z*(1+.58*k)-k*.15
            if n.startswith('kaki'):
                x*=1+.29*w
            if n=='jambul':
                z+=.16*w
                x*=1-.35*w
        j.v[i]=(x,y,z)
    def tube(p,r,bone,mat=5):
        points,width=g.rapat(p,[(a,a*.78) for a in r],4)
        g.tabung(j,points,width,lambda t,p:[(bone,1.)],.8,12,mat)
    for s,sg in [('R',1),('L',-1)]:
        def mirror(p):return V((p[0]*sg,p[1],p[2]))
        def arch(points,r,bone,mat=5):tube([mirror(q) for q in points],r,bone,mat)
        # Bahu berbulu tebal dengan lapisan penutup yang bertumpuk melintasi siku.
        for i in range(450):
            u=rng.uniform(.045,1.97)
            p=g.garis_sayap(u)
            a=rng.uniform(-1.92,1.92)
            n=V((0,math.cos(a),math.sin(a)))
            length=(1-.24*u)*rng.uniform(.24,.55)
            r=(.176-.048*u)*rng.uniform(.86,1.13)
            org=p+n*r
            dr=V((.93,-.44-.6*abs(math.sin(a)),.10*math.sin(a)))+n*.08
            g.bulu(j,mirror(org),mirror(dr),mirror(n),length,rng.uniform(.033,.074),lambda t,p=org:g.bobot_sayap(p,s),(.08,.32),rng.uniform(.27,.65),.14,ny=6,nx=2,ujung=.57,meruncing=.72)
        # Surai leher dan bulu halus mengikuti arah aliran udara, bukan baris konsentris.
        for i in range(480):
            y=rng.uniform(-.34,1.08)
            a=rng.uniform(-1.61,1.57)
            n=V((math.cos(a),0,math.sin(a)))
            z,rx,rz=g.kulit(y)
            rx*=1.18
            org=V((rx*n.x,y,z+rz*1.1*n.z))+n*rng.uniform(.0,.035)
            dr=V((.17*n.x,-1.,-.19+.19*n.z))
            g.bulu(j,mirror(org),mirror(dr),mirror(n),rng.uniform(.12,.32),rng.uniform(.009,.029),lambda t,y=y:g.bobot_badan(y),(.01,.07),rng.uniform(.14,.58),.08,ny=5,nx=1,ujung=.8,meruncing=.22)
        # Jambul dan alis meruncing.
        arch([(.042,1.545,.452),(.122,1.482,.498),(.216,1.34,.503),(.25,1.22,.54),(.264,1.10,.638)], [.011,.029,.025,.014,.001],'kepala')
        for k in range(3):
            arch([(.018+k*.04,1.52,.47),(.046+k*.045,1.37,.575),(.074+k*.044,1.19,.647),(.065+k*.06,1.04,.75-.05*k)], [.006,.019,.014,.001],'kepala')
        arch([(.10,1.53,.434),(.175,1.455,.457),(.219,1.393,.475),(.238,1.273,.495),(.23,1.17,.539)], [.012,.029,.027,.023,.002],'kepala',1)
        # Punggung bulu penjaga pergelangan beraksen perunggu yang mengikuti tulang.
        for k in range(3):
            x=1.39+.14*k
            arch([(x-.26,.15+.075*k,.15),(x,.28+.085*k,.24),(x+.15,.49+.06*k,.33),(x+.29,.59+.05*k,.47-.045*k),(x+.41,.5+.07*k,.535-.05*k)],
                 [.015,.074,.053,.027,.001],'bawah'+s)
            arch([(x-.16,.18+.08*k,.16),(x-.04,.39+.06*k,.25),(x+.17,.42+.075*k,.37),(x+.29,.59+.05*k,.47-.045*k)],
                 [.009,.014,.011,.003],'bawah'+s)
        for k in range(3):
            arch([(.005,.43-.061*k,-.634),(.255,.54-.06*k,-.59),(.49,.56-.06*k,-.407),(.58,.47-.06*k,-.08),(.43,.23-.06*k,.24)],
                 [.008,.044 if k==1 else .012,.03 if k==1 else .009,.016,.006],'badan')
        for k in range(84):
            a=rng.random()*6.283
            h=rng.uniform(0,.23)
            p=V((.23+.12*math.cos(a),-.30+.12*math.sin(a),-.26-h))
            n=V((math.cos(a),math.sin(a),0))
            g.bulu(j,mirror(p),mirror(n*.27+V((0,-.05,-1))),mirror(n),rng.uniform(.13,.25),.033,lambda t:[('kaki'+s,1.)],(.06,.18),.22,.1,ny=5,nx=1)
    return j,d

def acting():
    old=g.pose
    def pose(d,i,G,sim):
        t=G[0][i]
        H=G[4][i]
        # Tahan rentang sayap saat menghadap penonton, sembari mengimbangi kepakan.
        if H>0:
            amp=G[-1][i]
            G[-1][i]*=1.-.29*H
        D=old(d,i,G,sim)
        if H>0:
            G[-1][i]=amp
            k=t-g.TIBA
            for n in ('kepala','jambul'):
                D[n]=D[n]@g.di(d['tulang']['kepala'],g.rot('X',-H*(22.+3*math.sin(k*1.9)))@g.rot('Z',H*(14.+9*math.cos(k*1.55))))
            for s,sg in [('R',1),('L',-1)]:
                n='kaki'+s
                D[n]=D[n]@g.di(d['tulang'][n],g.rot('X',H*24)@g.rot('Y',-sg*H*12))
        return D
    g.pose=pose
