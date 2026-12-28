"""Komposit mandiri untuk dua bagian trailer, dari rig Blender dan plate bersih v5."""
import math,sys,time,subprocess
from functools import lru_cache
from pathlib import Path
import moderngl as gl
import numpy as np
import cv2
import cahaya_garuda as sh
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[2]
base=root/'v5/garuda_cut'
plates=root/'v5/hasil_final'
W,H=1920,1080
cv2.setNumThreads(3)
ctx=gl.create_standalone_context(require=430)
def ss(a,b,t):
    x=max(0,min(1,(t-a)/(b-a)))
    return x*x*(3-2*x)
def vec(x,y,z):return np.array([x,y,z],float)
def unit(x):return x/max(1e-8,np.linalg.norm(x))
def project(eye,target,lens):
    f=unit(target-eye)
    r=unit(np.cross(f,vec(0,0,1)))
    u=np.cross(r,f)
    rot=np.array([r,u,-f])
    view=np.eye(4)
    view[:3,:3]=rot
    view[:3,3]=-rot@eye
    z=lens/18
    return np.array([[z,0,0,0],[0,z*W/H,0,0],[0,0,-1.0002,-.1],[0,0,-1,0]])@view
def screen(M,p):
    q=M@np.r_[p,1]
    return q[:2]/q[3]*.5+.5
def program(v,f):return ctx.program(vertex_shader=v,fragment_shader=f)
def rect(p):return ctx.vertex_array(p,[])
def tex(w,h,c=4,d='f2'):
    x=ctx.texture((w,h),c,dtype=d)
    x.repeat_x=x.repeat_y=False
    return x
data=np.load(base/'sayap.npz')
bird=program(sh.vs,sh.fs)
geo=ctx.vertex_array(bird,[(ctx.buffer(data['v']),"3f 3f 2f 4f 1f 4f 4f","pos","norm","tex","attr","mat","ids","weight")],ctx.buffer(data['tri']))
skel=ctx.buffer(reserve=len(data['names'])*128)
skel.bind_to_storage_buffer(0)
ms=ctx.framebuffer([ctx.renderbuffer((W,H),4,samples=4,dtype='f2')],ctx.depth_renderbuffer((W,H),samples=4))
surface=ctx.framebuffer([tex(W,H)])
final=ctx.framebuffer([tex(W,H,4,'f1')])
cloud=program(sh.quad,sh.cloud)
cloudvao=rect(cloud)
fog=ctx.framebuffer([tex(768,432)])
post=program(sh.quad,sh.post)
composite=rect(post)
noise=ctx.texture3d((96,96,96),1,np.random.default_rng(9).integers(0,256,96**3,dtype='u1').tobytes())
noise.use(3)
cloud['volume']=3
for i,k in enumerate(('bg','bird','fog','volume')):post[k]=i
back=tex(W,H,3,'f1')
city=cv2.imread(str(base/'SCBD_at_night.jpg'))
city=cv2.resize(city,(W,H),interpolation=cv2.INTER_CUBIC)
@lru_cache(6)
def plate(path):
    im=cv2.imread(str(path))
    if im is None:raise FileNotFoundError(path)
    return im if im.shape[:2]==(H,W) else cv2.resize(im,(W,H))
@lru_cache(3)
def merdeka(j):
    image=plate(base/'merdeka'/f'{j:04d}.jpg')
    detail=cv2.imread(str(base/'cawan'/f'{j:04d}.png'),cv2.IMREAD_UNCHANGED)
    if detail is None:raise FileNotFoundError(f'cawan/{j:04d}.png')
    # Pertahankan pantulan marmar dari lapisan kota, gunakan emas asli untuk pucuk.
    opacity=np.where(detail[:,:,2]>detail[:,:,0].astype('i')+50,1.,.78).astype('f')*detail[:,:,3]/255
    alpha=opacity[:,:,None]
    return (image*(1.-alpha)+detail[:,:,:3]*alpha).astype('u1')

def flow(folder,j):
    k=int(j)
    a,b=plate(folder/f'{k:05d}.jpg'),plate(folder/f'{k+1:05d}.jpg')
    return cv2.addWeighted(a,1-(j-k),b,j-k,0)
def title():
    im=Image.new('L',(W,200))
    d=ImageDraw.Draw(im)
    d.text((W/2,100),"OURS TO TAKE",font=ImageFont.truetype(str(root/'assets/fonts/Anton-400.ttf'),124),anchor='mm',fill=255)
    a=np.asarray(im).astype('f')/255
    color=np.linspace([255,251,198],[239,149,37],200).astype('f')[:,None,:]
    return a[:,:,None],color
alpha,color=title()
shade=np.minimum(.84,np.linspace(0,1.82,325,dtype='f')**1.8)[:,None,None]
# Ujung tiga bulu primer. Jejak mengikuti posisi dalam ruang, diproyeksi ulang terhadap kamera kini.
verts=data['v']
tips=[]
for side in 'RL':
    for part in (9,6,3):
        bone=list(data['names']).index(f'p{part}{side}u')
        mask=((verts[:,13:17]==bone)&(verts[:,17:21]>.95)).any(1)
        tip=verts[mask & (verts[:,7]>.99),:3].mean(0)
        assert np.isfinite(tip).all()
        tips.append((bone,np.r_[tip,1]))
def trail(M,i,shot):
    limit=(0,180,360,540,0)[shot]
    count=min(24,i-limit)
    if count<2:return
    trace=np.zeros((540,960,3),'u1')
    for j,(n,tip) in enumerate(tips):
        xyz=poses[i-count:i+1,n].transpose(0,2,1)@tip
        xy=xyz@M.T
        if np.any(xy[:,3]<1.):continue
        uv=(xy[:,:2]/xy[:,3:]) * [480,-270]+[480,270]
        for k in range(count):
            power=(k/count)**1.65*(1.-.23*(j%3))*.80
            cv2.line(trace,tuple(uv[k].round().astype(int)),tuple(uv[k+1].round().astype(int)),(163*power,84*power,18*power),1,cv2.LINE_AA)
    return cv2.addWeighted(trace,.59,cv2.GaussianBlur(trace,(0,0),2.2),1.5,0)

def camera(t,stage,p,v):
    off=pan=fade=0.
    zoom=1.
    bg=None
    if stage:
        shot=4
        # Ikuti kamera asli, lalu dongakkan pandangan saat Garuda naik.
        j=75*(1-(1-t/13.5)**1.65)
        bg=flow(plates/'panggung',j)
        u=j/450
        e=1-(1-u)**1.7
        y=-17.6+12.9*e
        cam=vec(.30*math.sin(.35*y),y,.55+.85*ss(.05,.45,u))
        target=vec(0,1.5*(1-e),1.75)
        lens=25+5*e
        off=.105*ss(0,1.65,t)+.417*ss(6.25,8.85,t)+.145*ss(2.4,4.1,t)*(1-ss(5.1,6.95,t))
        zoom=1+.063*ss(7.75,12.8,t)
        fade=1.4*math.exp(-t*14)+1.6*ss(13.24,13.5,t)
    elif t<3:
        shot=0
        # Menukik dari balik awan lalu berbelok melewati kamera.
        cam=p+vec(-3.7+6.6*ss(0,2.8,t),-14+9.5*ss(0,2.95,t),-6.9+5.7*ss(0,3,t))
        target=p+vec(.25,-.35,.05)
        lens=46-17*ss(.85,2.8,t)
        fade=1.4*math.exp(-t*7)
    elif t<6:
        shot=1
        j=min(89,int((t-3)*30+.0001))
        bg=merdeka(j)
        u=(t-3)/3
        f=unit(v*vec(1,1,0))
        r=np.cross(f,vec(0,0,1))
        angle=-.7+1.65*u
        cam=p+(-math.cos(angle)*f+math.sin(angle)*r)*(17-5*u)+vec(0,0,5.-u*4.)
        target=p-unit(np.cross(p-cam,vec(0,0,1)))*(2.5-1.4*u)-vec(0,0,.6)
        lens=39
        zoom=1.14
        off=-.048
    elif t<9:
        shot=2
        u=(t-6)/3
        bg=city
        f=unit(v*vec(1,1,0))
        r=np.cross(f,vec(0,0,1))
        cam=p+r*(5.4+3.6*u)+f*(.4+6.2*u)+vec(0,0,.18-2.5*u)
        target=p+f*(.72-.84*u)+vec(0,0,.05)
        lens=44-6*u
        zoom=1.55-.34*u
        pan=.159-.24*u
        off=.043
    else:
        shot=3
        u=(t-9)/3
        j=u*55
        bg=flow(plates/'arena',j)
        cam=vec(.8-.92*u,-83+2.2*u,1.25)
        target=vec(0,-69,3.94)
        lens=32.6
        off=.352+.004*ss(0,1,u)
        fade=.92*ss(11.84,12,t)
    M=project(cam,target,lens)
    if stage:
        M[0]*=zoom
        M[1]=M[1]*zoom-2*off*zoom*M[3]
    return shot,cam,M,bg,off,zoom,pan,fade
def load(scene):
    global stage,poses,pts,vel
    stage=scene=='dalam'
    d=np.load(base/(scene+'.npz'))
    poses=np.ascontiguousarray(d['bones'].swapaxes(2,3))
    pts,vel=d['p'],d['v']
def draw(i):
    t=i/60
    p=pts[i]
    shot,cam,M,bg,off,zoom,pan,fade=camera(t,stage,p,vel[i])
    centre=screen(M,p)
    skel.write(poses[i])
    # Vektor kecepatan pada bulu relatif ke pusat tubuh.
    before=poses[max(0,i-1)].copy()
    before[:,3,:3]+=pts[i]-pts[max(0,i-1)]
    skel.write(before,offset=poses[i].nbytes)
    ms.use()
    ms.clear(0,0,0,0)
    ctx.enable(gl.DEPTH_TEST)
    bird['proj'].write(M.T.astype('f').tobytes())
    bird['count']=len(data['names'])
    bird['eye']=tuple(cam)
    bird['t']=t
    geo.render()
    ctx.disable(gl.DEPTH_TEST)
    ctx.copy_framebuffer(surface,ms)
    if t<3.5 and not stage or shot==3:
        fog.use()
        cloud['t']=t if t<4 else .65+.18*(t-9)
        cloudvao.render(gl.TRIANGLE_STRIP,vertices=4)
    if bg is not None:back.write(bg)
    final.use()
    back.use(0)
    surface.color_attachments[0].use(1)
    fog.color_attachments[0].use(2)
    for k,value in dict(t=t,shot=shot,offset=off,zoom=zoom,pan=pan,centre=tuple(centre),fade=fade).items():post[k]=value
    composite.render(gl.TRIANGLE_STRIP,vertices=4)
    im=np.frombuffer(final.read(components=3),np.uint8).reshape(H,W,3)[::-1].copy()
    # Dua ukuran difusi optik, hanya pada sorotan.
    lit=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA)
    glow=cv2.subtract(lit,(154,154,154))
    blur=cv2.GaussianBlur(glow,(0,0),2.8)
    wide=cv2.resize(cv2.GaussianBlur(cv2.resize(glow,(120,68)),(0,0),5.),(480,270))
    im=cv2.add(im,cv2.resize(cv2.addWeighted(blur,.55,wide,.95,0),(W,H)))
    if stage and t>=8.95:
        dark=ss(8.95,9.27,t)*(1-ss(13.13,13.37,t))
        im[-325:]=np.clip(im[-325:]*(1.-dark*shade),0,255).astype('u1')
        a=ss(8.95,9.27,t)*(1-ss(13.13,13.37,t))
        layer=im[-228:-28]
        layer[:]=np.clip(layer*(1-alpha*a)+color*alpha*a,0,255)
    if (stage and .55<t<8.85) or (not stage and 2.2<t<9.93):
        streak=trail(M,i,shot)
        if streak is not None:
            k=ss(.55,1.55,t)*(1-ss(8.,8.85,t)) if stage else ss(2.2,2.88,t)*(1-ss(9.,9.93,t))
            im=cv2.addWeighted(im,1.,cv2.resize(streak,(W,H)),k,0)
    if ctx.error!='GL_NO_ERROR': raise RuntimeError(i)
    return im
if __name__=='__main__':
    for scene in ('dalam','luar'):
        if len(sys.argv)>2 and scene not in sys.argv[2:]:continue
        load(scene)
        if 'render' in sys.argv:
            proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','-','-vf','scale=out_color_matrix=bt709','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-crf','15',str(base/(scene+'.mp4'))],stdin=subprocess.PIPE)
            start=time.time()
            for i in range(len(pts)):
                proc.stdin.write(draw(i).tobytes())
                if i%60==0:print(scene,i,round(time.time()-start,1),flush=True)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('ffmpeg')
        else:
            small=[]
            times=[.4,1.25,1.85,2.55,3,4.47,5.97,6.2,7.77,8.91,9.,9.5,10,10.6,11,11.7] if not stage else [.5,1.4,2.,3,3.8,4.5,5.3,6.1,7,7.7,8.5,9,10.1,11,12.1,13]
            for t in times:
                im=draw(round(t*60))[:,:,::-1]
                cv2.imwrite(str(base/f'{scene}_{t}.jpg'),im)
                small.append(cv2.resize(im,(400,225),interpolation=cv2.INTER_AREA))
            cv2.imwrite(str(base/(scene+'.jpg')),np.vstack([np.hstack(small[i:i+4]) for i in range(0,len(small),4)]))
