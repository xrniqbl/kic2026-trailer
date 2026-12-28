"""Blok kota tiga dimensi untuk potret Garuda. Seluruh ukuran lokal dalam meter.

Tata letak sinematik terinspirasi koridor Sudirman dan Monas. Geometri tidak
mengikuti kamera setelah dibangun. Tidak memerlukan peta atau tekstur luar.
"""
import math
from random import Random

import bpy
from mathutils import Vector, Matrix
from jakarta import Simpul

TAU = math.tau
UP = Vector((0, 0, 1))
SKALA = .075


def langit(scene, basis, matahari):
    """Langit prosedural yang juga terlihat dalam pantulan kaca."""
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    s = Simpul("Langit sementara")
    temp = s.m
    s.n, s.l = nt.nodes, nt.links
    h = s.h
    ray = s.buat("TexCoord").outputs["Normal"]
    def dot(v):
        return s.buat("VectorMath", ray, tuple(-v), operation='DOT_PRODUCT').outputs["Value"]
    x, y, z = [dot(basis.col[i]) for i in range(3)]
    v = s.buat("CombineXYZ", x, y, h("MULTIPLY", z, 2.9)).outputs[0]
    def noise(ukuran, detail, putar):
        q = s.buat("TexNoise", v)
        for k, a in (("Scale",ukuran),("Detail",detail),("Roughness",.58),("Distortion",putar)):
            q.inputs[k].default_value = a
        return q.outputs[0]
    tebal = h("ADD", h("MULTIPLY",noise(4.8,7,.36),.8),h("MULTIPLY",noise(19,5,.12),.2))
    jarak = h("SQRT",h("MAXIMUM",0,h("MULTIPLY_ADD",dot(matahari),-2,2)))
    def pijar(k):
        return h("EXPONENT",h("MULTIPLY",jarak,-k))
    # Cahaya ufuk, lembayung, lalu biru gelap di atas awan.
    udara = s.campur(s.halus(z,-.015,.22),(.295,.467,.652),(.012,.049,.114))
    udara = s.campur(pijar(6.2),udara,(3.21,1.19,.31))
    senja = s.campur(pijar(5.35),(.018,.043,.095),(.427,.157,.083))
    awan = s.halus(h("ADD",tebal,h("MULTIPLY",z,.403)),.49,.68)
    warna = s.campur(awan,udara,senja)
    warna = s.campur(h("MULTIPLY",pijar(16),s.halus(tebal,.43,.68,1.,.14)),warna,(12.,4.9,1.28))
    warna = s.campur(s.halus(jarak,.009,.0105,1.,0.),warna,(65.,32.,10.))
    warna = s.campur(s.halus(z,-.165,.008),(.034,.067,.103),warna)
    # Jaga pencahayaan rig. Sinar pantul fasad tetap membaca lingkungan.
    path = s.buat("LightPath")
    pilih = h("MAXIMUM",path.outputs["Is Camera Ray"],path.outputs["Is Glossy Ray"])
    s.isi(next(q for q in nt.nodes if q.type=="BACKGROUND").inputs[0],s.campur(pilih,(.064,.093,.152),warna))
    bpy.data.materials.remove(temp)


def atmosfer(s, skala):
    """Lapisan aerosol bertambah menurut panjang sinar ke kamera, dalam meter."""
    h = s.h
    d = h("DIVIDE",s.jarak(),skala)
    x = s.buat("SeparateXYZ",s.buat("TexCoord").outputs["Window"]).outputs[0]
    remang = s.halus(x,.31,.86)
    kabut = s.campur(remang,(.116,.187,.281),(.56,.30,.159))
    f = h("SUBTRACT",1.,h("EXPONENT",h("MULTIPLY",h("MAXIMUM",0.,h("SUBTRACT",d,525.)),-.00074)))
    o = s.n["Material Output"]
    asal = o.inputs[0].links[0].from_socket
    e = s.buat("Emission",kabut,1.)
    mx = s.buat("MixShader",h("MULTIPLY",f,s.buat("LightPath").outputs["Is Camera Ray"]),asal,e.outputs[0])
    s.l.new(mx.outputs[0],o.inputs[0])
    s.m.cycles.emission_sampling = 'NONE'
    return s.m


def fasad(nama, warna, peluang, logam, hunian=False):
    """Panel mengikuti UV satu modul per jendela, dengan ruang dan tirai per lantai."""
    s = Simpul(nama)
    h = s.h
    x,y = s.buat("SeparateXYZ",s.buat("UVMap",uv_map="modul").outputs[0]).outputs[:2]
    col,fl = h("FLOOR",x),h("FLOOR",y)
    def variasi(k):
        return s.acak(col,fl,k)
    px,py = h("FRACT",x),h("FRACT",y)
    tepi = h("ABSOLUTE",h("SUBTRACT",px,.5))
    sisi = h("LESS_THAN",tepi,.39 if hunian else .471)
    ambang = h("GREATER_THAN",py,.19 if hunian else .103)
    lis = h("LESS_THAN",py,.86 if hunian else .948)
    kaca = h("MULTIPLY",h("MULTIPLY",sisi,ambang),lis)
    # Peluang per blok menghasilkan lantai dengan sebagian kantor kosong.
    ruangan = s.acak(h("FLOOR",h("DIVIDE",x,4.)),fl,6.5)
    hidup = h("LESS_THAN",h("ADD",h("MULTIPLY",ruangan,.66),h("MULTIPLY",variasi(3.),.34)),peluang)
    layar = h("LESS_THAN",py,h("MULTIPLY_ADD",variasi(5.),.70,.40))
    terang = h("MULTIPLY",h("MULTIPLY",kaca,hidup),h("MULTIPLY_ADD",layar,.83,.17))
    lampu = s.campur(s.halus(s.acak(fl,9.,3.2),.42,.95),(1.,.493,.178),(.58,.82,1.))
    s.isi(s.p.inputs["Emission Color"],lampu)
    intens = h("MULTIPLY_ADD",h("POWER",variasi(9.),3.),2.3,.15)
    plafon = s.halus(py,.43,.88,.22,1.6)
    kisi = s.halus(tepi,.378,.453,1.,.175)
    lampu_lantai = s.halus(s.acak(fl,18.,1.),.095,.34,.018,1.)
    intens = h("MULTIPLY",h("MULTIPLY",intens,plafon),h("MULTIPLY",kisi,lampu_lantai))
    # Munculnya langit-langit terang dan ruang gelap di balik tiap panel kaca.
    strip=s.halus(py,.735,.849,.27,1.6)
    jalusi=h("LESS_THAN",h("FRACT",h("MULTIPLY",py,11)),.67)
    tirai=h("MULTIPLY_ADD",h("GREATER_THAN",variasi(10.),.68),h("MULTIPLY_ADD",jalusi,.62,-.78),1.)
    pijar=h("MULTIPLY",h("MULTIPLY",strip,tirai),intens)
    s.isi(s.p.inputs["Emission Strength"],h("MULTIPLY",terang,pijar))
    biru = s.campur(h("MULTIPLY",variasi(1.),.48),warna,(.012,.02,.032))
    beton = (.30,.285,.264) if hunian else (.017,.026,.043)
    # Pantulan langit atas, bidang gelap gedung tetangga di bagian bawah.
    tinggi = s.buat("SeparateXYZ",s.buat("TexCoord").outputs["Object"]).outputs[2]
    biru = s.campur(s.halus(tinggi,32.,190.),(.032,.051,.066),biru)
    biru = s.campur(h("MULTIPLY",h("SUBTRACT",1.,layar),.32),biru,(.34,.306,.25))
    biru = s.campur(h("MULTIPLY",s.halus(py,.07,.35,.6,0.),.67),biru,(.011,.015,.031))
    s.isi(s.p.inputs["Base Color"],s.campur(kaca,beton,biru))
    s.isi(s.p.inputs["Metallic"],h("MULTIPLY",kaca,logam))
    kasar = h("MULTIPLY_ADD",variasi(2.),.117,.063)
    s.isi(s.p.inputs["Roughness"],h("MULTIPLY_ADD",h("SUBTRACT",1.,kaca),.48,kasar))
    # Bingkai tipis dan variasi kecil pada pantulan tiap kaca.
    b = s.buat("Bump")
    b.inputs["Strength"].default_value = .23
    b.inputs["Distance"].default_value = .0052
    s.isi(b.inputs["Height"],h("MULTIPLY_ADD",kaca,-.6,h("MULTIPLY",px,h("SUBTRACT",variasi(7.),.5))))
    s.isi(s.p.inputs["Normal"],b.outputs[0])
    return atmosfer(s,SKALA)


def palet():
    bahan = [fasad("Kaca biru",(.085,.246,.34),.218,.84),
             fasad("Kaca grafit",(.078,.122,.187),.31,.73),
             fasad("Perunggu",(.24,.139,.078),.24,.76),
             fasad("Kaca hijau",(.065,.191,.188),.28,.81),
             fasad("Apartemen",(.044,.074,.10),.31,.39,True)]
    for nama,c,metal,r,e in (
        ("Struktur",(.017,.028,.045),.44,.52,0),
        ("Aluminium",(.46,.45,.438),.59,.31,.025),
        ("Beton",(.22,.202,.184),.03,.74,0),
        ("Atap",(.061,.068,.073),.15,.63,0),
        ("Lis emas",(1.,.42,.085),.35,.38,3.7),
        ("Lis es",(.29,.73,1.),.37,.28,2.7),
        ("Lampu aman",(1.,.027,.009),.1,.29,12.),
        ("Marka",(.58,.51,.39),.04,.52,.13),
        ("Aspal",(.033,.037,.043),.12,.29,0),
        ("Lampu depan",(1.,.77,.46),0.,.3,14.),
        ("Lampu belakang",(1.,.032,.004),0.,.3,8.),
        ("Pohon",(.016,.06,.044),0.,.87,0),
        ("Hijau",(.042,.089,.044),0.,.86,0),
        ("Marmer",(.82,.74,.63),.08,.46,.0),
        ("Emas",(1.,.49,.058),.79,.235,.21)):
        s = Simpul(nama)
        s.p.inputs["Base Color"].default_value = (*c,1)
        s.p.inputs["Roughness"].default_value = r
        s.p.inputs["Metallic"].default_value = metal
        if e:
            s.p.inputs["Emission Color"].default_value = (*c,1)
            s.p.inputs["Emission Strength"].default_value = e
        if nama in ("Marmer","Emas"):
            titik = s.buat("TexCoord").outputs["Object"]
            uv = s.buat("SeparateXYZ",titik)
            n = s.buat("TexNoise",titik)
            n.inputs["Scale"].default_value = 1.6
            n.inputs["Detail"].default_value = 5
            v = n.outputs[0]
            if nama=="Marmer":
                garis = s.h("LESS_THAN",s.h("FRACT",s.h("MULTIPLY",uv.outputs[2],.79)),.021)
                batu = s.campur(s.halus(v,.3,.7),(.57,.56,.56),(.92,.835,.72))
                s.isi(s.p.inputs["Base Color"],s.campur(garis,batu,(.33,.31,.28)))
                v=s.h("MULTIPLY_ADD",garis,-.55,v)
            b = s.buat("Bump")
            b.inputs["Strength"].default_value = .18
            b.inputs["Distance"].default_value = .0016
            s.isi(b.inputs["Height"],v)
            s.isi(s.p.inputs["Normal"],b.outputs[0])
        bahan.append(atmosfer(s,SKALA))
    for j in range(3):
        s = Simpul("Punggung bukit %d"%(j+1))
        # Hamburan di bukit meneruskan warna langit, terutama dekat matahari.
        z = s.buat("SeparateXYZ",s.buat("TexCoord").outputs["Generated"]).outputs[2]
        e = s.buat("Emission",(.133+.04*j,.174+.03*j,.222+.016*j,1),1.)
        t = s.buat("BsdfTransparent")
        f = s.halus(z,.22,.91,.08,.48-.09*j)
        mx = s.buat("MixShader",f,t.outputs[0],e.outputs[0])
        s.l.new(mx.outputs[0],s.n["Material Output"].inputs[0])
        s.m.cycles.emission_sampling = 'NONE'
        bahan.append(s.m)
    for nama,c,logam,r in (
        ("Teras bata",(.45,.135,.058),.07,.55),
        ("Batu andesit",(.083,.081,.078),.09,.42),
        ("Jendela dek",(.025,.043,.065),.58,.29),
        ("Taman",(.057,.14,.067),.0,.88),
        ("Kisi titanium",(.172,.191,.215),.69,.26),
        ("Sirip sampanye",(.64,.442,.26),.68,.31)):
        s=Simpul(nama)
        s.p.inputs["Base Color"].default_value=(*c,1.)
        s.p.inputs["Metallic"].default_value=logam
        s.p.inputs["Roughness"].default_value=r
        bahan.append(atmosfer(s,SKALA))
    bahan.append(vegetasi())
    return bahan


class Blok:
    """Gabungkan bidang per kelompok agar jumlah draw call tetap rendah."""
    def __init__(self, induk, bahan):
        self.v,self.f,self.uv,self.idx = [],[],[],[]
        self.induk,self.bahan = induk,bahan

    def bidang(self, titik, m, uv=None):
        a = len(self.v)
        self.v.extend(titik)
        self.f.append(tuple(range(a,len(self.v))))
        self.uv.extend(uv or [(0.,0.)]*len(titik))
        self.idx.append(m)

    def susun(self,nama):
        if not self.f:
            return
        import numpy as np
        me = bpy.data.meshes.new(nama)
        me.from_pydata(self.v,[],self.f)
        for m in self.bahan:
            me.materials.append(m)
        me.polygons.foreach_set("material_index",np.asarray(self.idx,dtype="i4"))
        me.uv_layers.new(name="modul").data.foreach_set("uv",np.asarray(self.uv,dtype="f4").ravel())
        me.update()
        obj = bpy.data.objects.new(nama,me)
        bpy.context.collection.objects.link(obj)
        obj.parent = self.induk
        self.v,self.f,self.uv,self.idx = [],[],[],[]

    def antara(self, a,b, m, uv=None):
        for k in range(len(a)):
            j = (k+1)%len(a)
            self.bidang((a[k],a[j],b[j],b[k]),m,uv(k) if uv else None)

    def balok(self,x,y,z,w,d,t,m,arah=0.):
        a = math.cos(arah)
        b = math.sin(arah)
        p = [(x+u*a-v*b,y+u*b+v*a,z) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
        q = [(xx,yy,z+t) for xx,yy,_ in p]
        self.antara(p,q,m)
        self.bidang(q,m)

    def batang(self,p,q,r,m):
        p,q = Vector(p),Vector(q)
        v = (q-p).normalized()
        x = v.orthogonal().normalized()*r
        y = v.cross(x)
        l = [x+y,y-x,-x-y,x-y]
        a,b = [[tuple(t+u) for u in l] for t in (p,q)]
        self.antara(a,b,m)
        self.bidang(b,m)


def bentuk(jenis):
    if jenis in (1,5):
        return [(math.cos(i*TAU/24),math.sin(i*TAU/24)) for i in range(24)]
    if jenis in (2,6):
        return [(-.98,-.62),(-.58,-1.),(.5,-1.),(1.,-.42),(1.,.93),(-.98,.93)]
    if jenis==4:
        return [(-1,-1),(-.12,-1),(-.12,-.70),(1,-.70),(1,.5),(.64,.5),(.64,1),(-1,1)]
    return [(-1,-.78),(-.78,-1),(.78,-1),(1,-.78),(1,.78),(.78,1),(-.78,1),(-1,.78)]


def menara(B,rng,x,y,w,d,h,jenis,mat,sudut,mutu):
    """Penampang bertingkat, mulion fasad, ruang mesin, mahkota dan suar."""
    poly = bentuk(jenis)
    puncak = h*(.80 if jenis==6 else .935 if jenis in (0,3) else .97)
    putar = .62 if jenis == 5 else 0.
    def ring(z,sk=1.,loncat=0.):
        t = z/h
        a = sudut+t*putar
        taper = (1-.26*t*t if jenis in (2,5) else 1.)
        c,s = math.cos(a)*sk*taper/2,math.sin(a)*sk*taper/2
        return [(x+w*u*c-d*v*s+loncat,y+w*u*s+d*v*c,z) for u,v in poly]

    def lis(z,tebal,m,lebar=1.014):
        B.antara(ring(z,lebar),ring(z+tebal,lebar),m)

    lantai = max(2,round(puncak/3.61))
    led = rng.choice([9,9,10])
    asal = rng.randint(1,1100)
    jendela = [0]
    dasar = ring(0)
    for i,p in enumerate(dasar):
        jarak = math.dist(p,dasar[(i+1)%len(dasar)])
        jendela.append(jendela[-1]+max(1,round(jarak/(3.15 if mat==4 else 1.82))))
    n = 12 if putar else 1
    for i in range(n):
        a,b = i/n,(i+1)/n
        def uv(k):
            l,r = asal+jendela[k],asal+jendela[k+1]
            return [(l,lantai*a),(r,lantai*a),(r,lantai*b),(l,lantai*b)]
        ra,rb = ring(puncak*a),ring(puncak*b)
        B.antara(ra,rb,mat,uv)
        if mutu==2:
            for k in range(len(ra)):
                step = 4 if jenis==4 else 3 if jenis in (2,3) else 2
                for j in range(0,jendela[k+1]-jendela[k],step):
                    f = j/(jendela[k+1]-jendela[k])
                    def titik(R):
                        return Vector(R[k]).lerp(Vector(R[(k+1)%len(R)]),f)
                    B.batang(titik(ra),titik(rb),.104 if j else .26,27 if j else 6)
    B.bidang(ring(puncak),8)
    if mutu:
        for j in range(1,lantai,1 if mutu==2 else 6):
            if j%13==0:
                lis(j*puncak/lantai,2.2,5)
                lis(j*puncak/lantai,.4,6)
            elif jenis not in (0,2,6) or j%4==0:
                lis(j*puncak/lantai,.42 if jenis!=1 else .81,6 if jenis in (1,4) else 5)
        lis(puncak-2.4,2.4,5,1.024)
        lis(puncak-.55,.52,led if jenis not in (0,1,3,4) else 6,1.028)
    if jenis==6:
        # Menara bermahkota miring dan sirip seperti layar.
        bawah = ring(puncak,.94)
        atas = [(u,v,h-(u-x+w/2)*.14*h/w) for u,v,z in ring(h,.73,-.11*w)]
        B.antara(bawah,atas,5)
        B.bidang(atas,6)
        for i,a in enumerate(atas):
            b = atas[(i+1)%len(atas)]
            B.batang(a,b,.46,led)
            B.batang(bawah[i],a,.49,6)
            for j in range(1,6):
                B.batang(Vector(bawah[i]).lerp(Vector(bawah[(i+1)%len(atas)]),j/6),
                         Vector(a).lerp(Vector(b),j/6),.17,6)
        m = max(atas,key=lambda p:p[2])
        B.batang(m,(m[0],m[1],h+8),.5,6)
    else:
        for j in range(2 if jenis in (0,3) else 1):
            z = puncak+(h-puncak)*j*.5
            q = ring(z+(h-puncak)*.49,.82-.3*j)
            B.antara(ring(z,.82-.3*j),q,5 if j==0 else 7)
            B.bidang(q,8)
        if mutu:
            for j in range(6):
                B.balok(x+w*rng.uniform(-.19,.15),y+d*rng.uniform(-.16,.16),h-.025*h,
                        w*rng.uniform(.055,.13),d*.09,.025*h+rng.uniform(.6,2.3),rng.choice([5,6,8]),sudut)
            if jenis in (0,2,3):
                B.balok(x,y,h,.48,.48,.09*h,6)
                B.balok(x,y,h*1.09,.94,.94,.8,11)
    if mutu==2:
        # Struktur pelindung atap, rel tepi, dan deretan sirip mekanikal.
        if jenis not in (5,6):
            a = ring(puncak+.78,.979)
            for k,p in enumerate(a):
                q = a[(k+1)%len(a)]
                B.batang(p,q,.089,6)
                B.batang(p,(p[0],p[1],p[2]-.82),.1,6)
            for k in range(4):
                for u in (-1,1):
                    p = (x+u*w*.236,y+d*(k/4-.41),h)
                    B.balok(*p,2.75,2.1,1.66,6)
                    B.balok(p[0],p[1],h+1.67,2.3,1.69,.1,5)
        if jenis in (0,3,4):
            for j in range(2,lantai-1,6):
                lis(j*puncak/lantai,.62,6,1.019)
        for i in (0,len(poly)//2):
            if jenis in (0,6):
                B.batang(ring(5,1.027)[i],ring(puncak,1.027)[i],.20,led)
        B.balok(x,y,0,w*1.19,d*1.09,8,5,sudut)
        B.balok(x,y,8,w*1.20,d*1.10,.4,27,sudut)


    if mutu==2:
        # Dinding tirai dengan sabuk ventilasi gelap dan bingkai kantilever.
        dz=puncak/lantai
        for j in range(1,lantai):
            z=j*dz
            if jenis in (0,3,6) and j%15 in (1,2) and j>2:
                lis(z,dz,27,1.021)
                for t in range(4):
                    lis(z+t*.85,.19,6,1.026)
            if jenis in (1,4,5) or (jenis==3 and j%3==0):
                w=1.067 if jenis in (1,4) else 1.038
                B.antara(ring(z-.14,w),ring(z-.14),5)
                B.antara(ring(z+.12),ring(z+.12,w),6)
                lis(z-.14,.26,28 if jenis==5 else 6,w)
                if jenis==4:
                    lis(z+.18,.67,27,1.052)
            if jenis in (2,6):
                lis(z,.19,27,1.009)
        if jenis in (0,3,6):
            for i,p in enumerate(poly):
                if p[1]>.5:
                    continue
                a,b=ring(1,1.044)[i],ring(puncak,1.044)[i]
                B.batang(a,b,.25,28)
                if jenis==6:
                    B.batang(ring(0,1.062)[i],ring(puncak,1.062)[i],.063,9)
        if jenis in (3,0):
            for j in range(1,7):
                lis(puncak+(h-puncak)*j/8,.21,6,.832 if j<4 else .533)
        if jenis==6:
            for i in range(1,8):
                a=[Vector(p).lerp(Vector(q),i/8) for p,q in zip(bawah,atas)]
                for j,p in enumerate(a):
                    B.batang(p,a[(j+1)%len(a)],.085,27)


def vegetasi():
    """Dedaunan berongga pada tepi tajuk, dengan variasi rona dan relief."""
    s=Simpul("Tajuk | rumpun daun")
    h=s.h
    xyz=s.buat("TexCoord").outputs["Object"]
    uv=s.buat("SeparateXYZ",s.buat("UVMap",uv_map="modul").outputs[0])
    def tekstur(k):
        n=s.buat("TexNoise",xyz)
        n.inputs["Scale"].default_value=k
        n.inputs["Detail"].default_value=3.
        n.inputs["Roughness"].default_value=.65
        return n.outputs[0]
    rimbun=tekstur(.49)
    daun=tekstur(3.8)
    tepi=h("MULTIPLY_ADD",rimbun,.54,h("MULTIPLY",daun,.46))
    arah=s.halus(uv.outputs[1],.08,1.,.16,.98)
    f=h("MULTIPLY",s.halus(tepi,.28,.76),arah)
    dasar=s.campur(tekstur(.092),(.009,.026,.022),(.024,.051,.034))
    warna=s.campur(f,dasar,(.146,.226,.08))
    s.isi(s.p.inputs["Base Color"],warna)
    s.p.inputs["Roughness"].default_value=.86
    s.p.inputs["Specular IOR Level"].default_value=.14
    b=s.buat("Bump")
    b.inputs["Strength"].default_value=.46
    b.inputs["Distance"].default_value=.026
    s.isi(b.inputs["Height"],daun)
    s.isi(s.p.inputs["Normal"],b.outputs[0])
    s.isi(s.p.inputs["Alpha"],h("GREATER_THAN",tepi,h("MULTIPLY_ADD",uv.outputs[0],.36,.185)))
    return atmosfer(s,SKALA)


def pohon(B,rng,x,y,z,r,rapat):
    """Bentuk tajuk tiga dimensi dengan beberapa pucuk tidak beraturan."""
    B.batang((x,y,max(0,z-r*2)),(x,y,z),r*.053,24)
    for k in range(3 if rapat else 1):
        t=k*2.09+x
        u,v=x+.43*r*math.cos(t),y+.43*r*math.sin(t)
        a=r*rng.uniform(.65,.93)
        h=z+rng.random()*r*.41
        n=7
        p,q=[],[]
        for i in range(n):
            b=i*TAU/n+t
            w=a*rng.uniform(.8,1.14)
            dx,dy=w*math.cos(b),w*math.sin(b)
            p.append((u+dx,v+dy,h+a*rng.uniform(-.59,-.06)))
            q.append((u+.76*dx,v+.76*dy,h+a*rng.uniform(.25,.64)))
        for j in range(n):
            i=(j+1)%n
            B.bidang([p[j],p[i],q[i],q[j]],29,[(1,0),(1,0),(.83,.7),(.83,.7)])
            B.bidang([q[j],q[i],(u,v,h+a*.74)],29,[(.83,.7),(.83,.7),(.13,1)])
            B.bidang([p[i],p[j],(u,v,h-a*.76)],29,[(1,0),(1,0),(.28,0)])


def hunian(B,r,x,y,w,d,h,j):
    """Blok padat dengan toko, balkon, teritis, dan ruang utilitas atap."""
    a=r.uniform(-.22,.42) if w<36 else 0.
    m=r.choice([1,3,4,4,4])
    c,s=math.cos(a),math.sin(a)
    def p(u,v,z):
        return (x+u*c-v*s,y+u*s+v*c,z)
    def sisi(z):
        return [p(u*w*.5,v*d*.5,z) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    n=round(h/3.22)
    def uv(k):
        l=j%739+11*k
        b=l+max(2,round((d if k%2 else w)/2.57))
        return [(l,0),(b,0),(b,n),(l,n)]
    B.antara(sisi(0),sisi(h),m,uv)
    B.bidang(sisi(h),8)
    B.balok(x,y,h,w+.5,d+.5,.37,7 if j%3 else 27,a)
    B.balok(*p(-w*.16,d*.16,h+.37),w*.34,d*.43,1.79,8,a)
    if j%3==0:
        B.balok(*p(w*.28,0,h+.37),w*.19,d*.28,1.3,6,a)
    if y<1270:
        for i in range(1,n,2 if j%3 else 1):
            B.balok(*p(.05*w,-d*.5,h*i/n),.85*w,1.16,.25,7 if j%2 else 8,a)
        if j%4:
            B.balok(*p(-.24*w,-d*.5,h-.42),.41*w,.36,.33,9 if j%5 else 10,a)


def monas(B,x,y):
    """Cawan, pelataran, lidah api dan lingkungan dalam koordinat lokal tugu."""
    rng = Random(731)
    arah = .55
    C,S = math.cos(arah),math.sin(arah)
    def P(a,b,z):
        return x+C*a-S*b,y+S*a+C*b,z
    def kotak(a,b,z,w,d,t,m):
        B.balok(*P(a,b,z),w,d,t,m,arah)
    def sisi(r,z):
        return [P(u*r,v*r,z) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    def profil(data):
        for (z,r,_),(h,t,m) in zip(data,data[1:]):
            B.antara(sisi(r,z),sisi(t,h),m)
        B.bidang(sisi(t,h),m)
    # Pelataran gelap, empat taman, jalur pejalan kaki dan tangga di empat sudut.
    kotak(0,0,.04,214,214,.1,26)
    kotak(0,0,.15,119,119,.14,24)
    for i in range(-9,10):
        for dx,dy in ((.18,119),(119,.18)):
            kotak(i*6 if dx<1 else 0,i*6 if dy<1 else 0,.3,dx,dy,.015,7)
    for u in (-1,1):
        for v in (-1,1):
            kotak(u*47,v*47,.32,14,14,.15,26)
            kotak(u*79,v*79,.16,34,34,.13,16)
            for i in range(19):
                a = u*(39.7-i*.91)
                b = v*(39.7-i*.91)
                B.balok(*P(a,b,.32),6.4,1.33,(i+1)*.213,18,arah-u*v*math.pi/4)
    profil([(.32,40,0),(1.1,40,18),(1.1,37.6,24),(3.76,37.6,25),
            (3.97,38.3,18),(4.27,38.3,18),(4.38,36,7),(4.38,22.5,23),
            (4.58,22.5,18),(4.97,20.4,18),(5.6,17.1,18),(6.6,14.1,18),
            (8.1,12.1,18),(9.4,11.6,18),(10.7,11.9,18),(12.2,12.8,18),
            (13.6,14.65,18),(14.9,17.65,18),(15.8,21,18),(16,22.5,18),
            (16.88,22.5,18),(16.95,22.1,25),(17,21.74,23)])
    for i in range(4):
        def lindung(u,r,h):
            a,b = ((u,-r),(r,u),(-u,r),(-r,-u))[i]
            return P(a,b,h)
        for k in range(-17,18):
            B.batang(lindung(k*2.14,37.66,1),lindung(k*2.14,37.66,4),.19,18)
        for r,z in ((22.23,17),(5.81,114.97),(5.29,118.74)):
            for h in (.44,.97):
                B.batang(lindung(-r,r,z+h),lindung(r,r,z+h),.048,6)
            for k in range(-int(r),int(r)+1):
                B.batang(lindung(k,r,z),lindung(k,r,z+1),.048,5)
        for u in (-18,-13,-8,8,13,18):
            B.batang(lindung(u,21.8,17),lindung(u,21.8,17.46),.13,14)
    # Batang marmer dengan tepi berfase dan sambungan panel pada tiap sisi.
    def inti(z,r):
        a=r-.19
        return [P(u,v,z) for u,v in [(-a,-r),(a,-r),(r,-a),(r,a),(a,r),(-a,r),(-r,a),(-r,-a)]]
    profil([(17,6.6,18),(17.44,6.6,18),(17.8,5.2,18),(18.8,4.8,18)])
    for (z,r),(h,t) in zip([(18.75,4.81),(24,4.46),(105,2.85),(109.8,2.99)],
                           [(24,4.46),(105,2.85),(109.8,2.99),(111.65,3.91)]):
        B.antara(inti(z,r),inti(h,t),18)
    profil([(111.47,3.8,18),(111.9,4.86,18),(112.15,5.68,18),
            (114.33,6.15,18),(114.51,6.15,18),(114.58,5.95,5),(114.95,5.95,18),
            (115,4.12,24),(117.44,4.12,25),(117.47,5.57,5),
            (118.84,6.07,18),(118.92,6.07,18),(118.94,5.75,24),
            (119.01,3.1,7),(119.45,2.47,19)])
    for i in (-1,1):
        for k in range(-4,5):
            for a,b in [(i*4.17,k),(k,i*4.17)]:
                kotak(a,b,115,.13,.13,2.48,6)
        for j in (-1,1):
            kotak(4.88*i,4.88*j,118.95,.8,.6,.31,5)
            kotak(4.88*i,4.88*j,119.27,.5,.45,.14,14)
    # Siluet lidah api dipahat sebagai lapisan emas beralur yang memuntir.
    def api(t):
        r = 2.10*(1-t)**.67*(1+.35*math.sin(1.8*math.pi*t)+.14*math.sin(9*t))
        q = .22*math.sin(11*t)+.75*t
        a = -.51*math.sin(7*t)+.2*math.sin(16*t)
        titik=[]
        for i in range(112):
            f=i*TAU/112
            k=r*(1+.115*math.cos(f*14)+.033*math.cos(28*f)+.07*math.sin(3*f+7*t))
            titik.append(P(a+k*math.cos(f+q),k*math.sin(f+q),119.4+t*12.6))
        return titik
    a=api(0)
    for i in range(1,83):
        b=api(i/82.05)
        B.antara(a,b,19)
        a=b
    B.bidang(a,19)
    B.batang(P(-.4,0,131.54),P(-.4,0,132.6),.048,5)
    B.susun("Monas | marmer, cawan dan api")
    # Sorot simetris dari pelataran dan lampu khusus untuk menyinari relief emas.
    for i in range(4):
        a=i*math.pi/2
        for h,z,r,daya,warna in [(17.33,47,12,1180,(1.,.76,.46)),(119.1,124,5.2,145,(1.,.74,.38))]:
            p=Vector(P(math.cos(a)*r,math.sin(a)*r,h))
            q=Vector(P(0,0,z))
            l=bpy.data.lights.new("Sorot Monas",'SPOT')
            l.energy,l.color,l.spot_size,l.spot_blend,l.shadow_soft_size=daya*SKALA**2,warna,.97,.83,.045
            o=bpy.data.objects.new("Sorot Monas",l)
            bpy.context.collection.objects.link(o)
            o.parent=B.induk
            o.location=p
            o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()
    for sg in (-1,1):
        for k in range(-12,13):
            for a,b in ((60*sg,k*5),(k*5,60*sg)):
                kotak(a,b,.16,.26,.26,2.2,5)
                kotak(a,b,2.35,.5,.5,.38,9)
        for j in (-1,1):
            for i in range(12):
                kotak(68*j,sg*(4+8*i),.155,6,7.98,.03,7)
                kotak(sg*(4+8*i),68*j,.155,7.98,6,.03,7)
    # Kepadatan pohon bervariasi di luar jalur pejalan kaki.
    for i in range(430):
        a,b = rng.uniform(-120,120),rng.uniform(-120,120)
        if max(abs(a),abs(b))<73 or min(abs(a),abs(b))<12:
            continue
        r=rng.uniform(2.5,6.65)
        p,q,_=P(a,b,0)
        pohon(B,rng,p,q,r*1.29,r,True)


def jalur(y):
    return 64*math.sin((y-720)/202.)+.07*(y-780)+37


def jalan(B,rng,gerak=False):
    """Jalur layang, penyangga, marka lajur, dan dua arus kendaraan."""
    # Perpanjang jalan hingga bawah lintasan untuk kamera animasi rendah.
    percobaan = Random(299)
    biasa = rng
    for y in range(-55 if gerak else 305,2800,10):
        rng = percobaan if y<305 else biasa
        x = jalur(y)
        x1 = jalur(y+10)
        for sisi in (-1,1):
            def pita(l,r,z,m):
                B.bidang([(x+sisi*l,y,z),(x+sisi*r,y,z),(x1+sisi*r,y+10,z),(x1+sisi*l,y+10,z)],m)
            pita(0,15,8,13)
            pita(14.6,15.1,8.6,7)
            pita(.0,.4,8.7,7)
            for k in (0.,14.8):
                B.bidang([(x+sisi*k,y,6.6),(x+sisi*k,y,8.65),(x1+sisi*k,y+10,8.65),(x1+sisi*k,y+10,6.6)],7)
            for k in (5,10):
                B.batang((x+sisi*k,y,8.1),(x+(x1-x)*.45+sisi*k,y+4.5,8.1),.081,12)
            if y%40==25:
                B.balok(x+sisi*10,y,0,2.6,2.8,8,7)
                B.batang((x+sisi*14,y,8),(x+sisi*14,y,16),.105,6)
                B.batang((x+sisi*14,y,16),(x+sisi*11,y,16.5),.115,6)
                B.balok(x+sisi*11,y,16.4,1.24,.84,.46,9)
            for k in (2.7,7.6,12.5):
                if rng.random()>.39:
                    continue
                u = rng.random()
                cx = x+(x1-x)*u+sisi*k
                cy = y+10*u
                B.balok(cx,cy,8,2.,4.2,1.5,rng.choice([5,6,7,8]))
                for sg in (-1,1):
                    B.balok(cx+sg*.64,cy-2.19,8.5,.57,.42,.44,14 if sisi>0 else 15)
    B.susun("Sudirman | jalan layang")


def lingkungan_depan(B,zona):
    """Blok rendah di bawah kamera yang mengikuti animasi selama 324 frame."""
    r = Random(412)
    for y in range(97,701,39):
        for x in range(-526,527,37):
            xx,yy = x+r.uniform(-2.5,2.5),y+r.uniform(-2.5,2.5)
            if abs(xx-jalur(yy)) < 50 or any(math.hypot(xx-u,yy-v)<radius+18 for u,v,radius in zona):
                continue
            w,d = r.uniform(13,26),r.uniform(15,27)
            h = r.uniform(8,min(28,11+y*.025))
            hunian(B,r,xx,yy,w,d,h,r.randrange(300))
            B.batang((x-15.5,y-15,0),(x-15.5,y-15,4),.076,5)
            B.balok(x-15.5,y-15,4,.48,.47,.36,14)
    B.susun("Blok hunian depan")
    for y in range(120,550,8):
        for sisi in (-1,1):
            x = jalur(y)+sisi*r.uniform(21,29)
            pohon(B,r,x,y,r.uniform(4.,7.),r.uniform(3.,6.),True)
    B.susun("Pepohonan jalan")


def kota(scene, kamera, mode):
    """Tempatkan kota sekali, lalu bebaskan kamera untuk dolly dan paralaks."""
    rng = Random(90617)
    fov = 36/kamera.data.lens
    bpy.context.view_layer.update()
    sudut = kamera.matrix_world.to_3x3().normalized()
    pitch = -.022 if mode=="terbang" else -.011
    basis = sudut @ Matrix.Rotation(-math.pi/2+pitch,3,'X')
    induk = bpy.data.objects.new("Jakarta | meter",None)
    bpy.context.collection.objects.link(induk)
    tinggi = 113
    induk.matrix_world = Matrix.LocRotScale(kamera.matrix_world.translation-basis@Vector((0,0,tinggi*SKALA)),
                                           basis.to_quaternion(),Vector((SKALA,)*3))
    kamera.data.clip_end = 1000.
    az = (.73 if mode=="terbang" else .699) if mode!="dekat" else .82
    matahari = (basis @ Vector(((az-.5)*fov,1,.056))).normalized()
    langit(scene,basis,matahari)
    sun = bpy.data.lights.new("Matahari Jakarta",'SUN')
    sun.color,sun.energy,sun.angle = (1.,.55,.24),2.35,.045
    sore = bpy.data.objects.new("Senja",sun)
    bpy.context.collection.objects.link(sore)
    sore.rotation_euler = (-matahari).to_track_quat("-Z","Y").to_euler()
    # Pendamping cahaya yang memantul dari langit sore, menyapu sisi gedung.
    for v,k,c in [((.88,-.46,.34),2.31,(1.,.64,.38)), ((-.52,-.4,.86),1.19,(.55,.70,1.))]:
        l=bpy.data.lights.new("Isi kota",'SUN')
        l.energy,l.angle,l.color=k,.235,c
        o=bpy.data.objects.new("Isi kota",l)
        bpy.context.collection.objects.link(o)
        o.rotation_euler=(-(basis@Vector(v))).to_track_quat('-Z','Y').to_euler()
    B = Blok(induk,palet())
    B.balok(0,2600,-5,7500,5300,5,16)
    jalan(B,rng,mode=="gerak")
    monas(B,-.243*728*fov,728)
    B.susun("Monas | taman")
    # Slot komposisi untuk menara depan dan celah di sekitar subjek.
    utama = [(-.004,537,.432,39,51,0,1,.39),(.082,708,.786,57,52,6,0,-.30),
             (.155,964,.468,39,48,3,1,-.26),(.125,580,.194,39,34,4,4,.25),
             (.358,970,.359,37,32,2,3,.61),(.389,1430,.667,47,55,2,0,-.23),(.701,1510,.536,49,38,3,1,.4),(.751,966,.286,42,35,1,2,-.24),
             (.803,1000,.456,45,41,2,0,.56),(.863,804,.615,51,51,5,0,.25),
             (.989,585,.792,52,48,3,1,.45),(.904,539,.341,38,34,1,3,.2)]
    zones = [(-.243*728*fov,728.,157.)]
    for pos,y,t,w,d,j,m,a in utama:
        x = (pos-.5)*fov*y
        h = tinggi+(t-.5)*fov*9/16*y-pitch*y
        menara(B,rng,x,y,w,d,h,j,m,a,2)
        zones.append((x,y,max(w,d)*.79))
    # Teras hunian bertingkat di sisi kanan dekat jalan.
    taman=Random(790)
    zones_teras=[]
    for i in range(3):
        y=564+i*47
        x=(.211+.032*i)*fov*y
        zones_teras.append((x-11,y-14,46))
        h=30+14*i
        for j in range(3):
            w=62-8*j
            z=h-j*9
            a=x-11*j
            b=y-14*j
            hunian(B,taman,a,b,w,19,z,42+3*i+j)
            B.balok(a,b,z+1.6,w*.93,13,.75,16)
            for u in range(8):
                pohon(B,taman,a+w*(u/9-.38),b-4,z+3.,1.85,False)
            for v in range(5):
                B.balok(a+w*(v/6-.31),b-6.,z+2.4,.39,.39,.27,9)
    B.susun("Menara | fasad dan mahkota")
    for baris in range(35):
        y0 = 540+baris*95
        for x0 in range(-int(y0*.73),int(y0*.73),86):
            x,y = x0+rng.uniform(-15,15),y0+rng.uniform(-16,16)
            if abs(x-jalur(y))<74 or (y<774 and .165<x/(fov*y)+.5<.346) or (y<1380 and -.025<x/(fov*y)<.218) or (y<950 and .19<x/(fov*y)+.5<.305) or any(math.hypot(x-a,y-b)<r+32 for a,b,r in zones):
                continue
            w,d = rng.uniform(31,54),rng.uniform(29,54)
            t = (x/(fov*y))+.5
            dekat = y<1760
            h = 16+rng.random()**1.8*88
            if y>1250 and (t<.18 or .31<t<.52 or t>.81) and rng.random()<.162:
                h = rng.uniform(102,244)
            if y<910:
                h = min(h,61 if .13<t<.88 else 104)
                if .19<t<.33:
                    h *= .43
            j = rng.choice([0,1,2,3,4,5]) if dekat else rng.choice([0,2,3,4])
            m = rng.randrange(5)
            menara(B,rng,x,y,w,d,h,j,m,rng.uniform(-.76,.76),int(dekat))
    B.susun("Jakarta | lapisan jauh")
    arsitek=Random(115)
    for j in range(1750):
        y = rng.uniform(700,1900)
        x = rng.uniform(-.52,.52)*y
        if abs(x-jalur(y))<27 or math.hypot(x+.243*728*fov,y-728)<144:
            continue
        w = rng.uniform(7,22)
        h = rng.uniform(5,29)
        hunian(B,arsitek,x,y,w,w*.75,h,j)
    B.susun("Kampung | atap dan lampu")
    kebun=Random(72)
    for i in range(1470):
        y = rng.uniform(550,1510)
        x = jalur(y)+rng.choice([-1,1])*rng.uniform(20,48)
        if i>684:
            x = rng.uniform(-415,415)
            if abs(x-jalur(y))<21 or math.hypot(x+.243*728*fov,y-728)<110:
                continue
        r = rng.uniform(3.5,10.)
        z = rng.uniform(3.,11.)
        pohon(B,kebun,x,y,z,r,y<900)
    for i in range(235):
        y=kebun.uniform(435,625)
        x=kebun.uniform(-218,234)
        if abs(x-jalur(y))>22 and math.hypot(x+.243*728*fov,y-728)>128:
            pohon(B,kebun,x,y,kebun.uniform(4,11),kebun.uniform(4,9),True)
    B.susun("Kanopi pohon")
    # Perbukitan jauh, tinggi punggungan bervariasi tanpa bidang tegak di tepi.
    for j in range(3):
        jarak = 4750+1590*j
        titik = []
        for i in range(601):
            u = (i/600-.5)*1.4
            z = 109+98*j+66*math.sin(24*u+j)+35*math.sin(51*u+3*j)+20*math.sin(106*u+j)+rng.uniform(-9,9)
            titik.append((u*jarak,jarak,z))
        for a,b in zip(titik,titik[1:]):
            B.bidang([a,b,(b[0],jarak,0),(a[0],jarak,0)],20+j)
    B.susun("Pegunungan jauh")
    if mode=="gerak":
        lingkungan_depan(B,zones+zones_teras)
    return induk


def kilau(scene):
    """Pendar tipis pada lampu yang melampaui putih, di ruang linear."""
    if bpy.app.version >= (5,0,0):
        tree = bpy.data.node_groups.new("Senja | komposit","CompositorNodeTree")
        tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
        scene.compositing_node_group = tree
        out = tree.nodes.new("NodeGroupOutput")
    else:
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("CompositorNodeComposite")
    masuk = tree.nodes.new("CompositorNodeRLayers")
    glow = tree.nodes.new("CompositorNodeGlare")
    glow.glare_type = 'FOG_GLOW'
    glow.quality = 'HIGH'
    if glow.inputs.get("Threshold"):
        glow.inputs["Threshold"].default_value = 1.45
        glow.inputs["Strength"].default_value = .38
        if glow.inputs.get("Size"):
            glow.inputs["Size"].default_value = .54
    else:
        glow.threshold = 1.45
        glow.size = 8
        glow.mix = -.62
    masuk.location,glow.location,out.location = (-350,0),(0,0),(320,0)
    tree.links.new(masuk.outputs["Image"],glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"],out.inputs[0])
