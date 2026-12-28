"""Komposit mandiri untuk dua bagian trailer, dari rig Blender dan plate bersih v5."""
import math,sys,time,subprocess
from functools import lru_cache
from pathlib import Path
import moderngl as gl
import numpy as np
import cv2
from lingkungan import Kota
from kamera import orbit
import cahaya_garuda as sh
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[3]
base=root/'v5/film3d'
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
    return np.array([[z,0,0,0],[0,z*W/H,0,0],[0,0,-1.00006,-.1],[0,0,-1,0]])@view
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
exposures=[ctx.framebuffer([tex(W,H)]) for _ in range(3)]
final=ctx.framebuffer([tex(W,H,4,'f1')])
cloud=program(sh.quad,sh.cloud)
cloudvao=rect(cloud)
fog=ctx.framebuffer([tex(1152,648)])
post=program(sh.quad,sh.post)
composite=rect(post)
post['early']=5
post['late']=6
noise=ctx.texture3d((160,160,160),1,np.load(base/'uap.npy').tobytes())
noise.use(3)
cloud['volume']=3
for i,k in enumerate(('bg','bird','fog','volume')):post[k]=i
back=tex(W,H,3,'f1')
city=Kota(ctx,base,W,H,project)
depth=ctx.depth_texture((2048,2048))
depth.repeat_x=depth.repeat_y=False
depth.compare_func='<='
dummyDepth=ctx.depth_texture((1,1))
shadow=ctx.framebuffer(depth_attachment=depth)
bird['shadowMap']=4
def sunlight(p,cam,size):
    f=unit(p-cam)
    r=unit(np.cross(f,vec(0,0,1)))
    u=np.cross(r,f)
    key=unit(f-.63*r+.87*u)
    side=unit(np.cross(-key,u))
    m=np.eye(4)
    m[:3,:3]=np.array([side,np.cross(side,-key),-key])/(size*4.45)
    m[:3,3]=-m[:3,:3]@p
    return m,key,unit(.64*r+.75*u-f*.54)

@lru_cache(6)
def plate(path):
    im=cv2.imread(str(path))
    if im is None:raise FileNotFoundError(path)
    return im if im.shape[:2]==(H,W) else cv2.resize(im,(W,H))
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
    if tracking:
        shot,cam,target,lens,_=orbit(t)
        if shot==0:fade=1.25*math.exp(-t*9.5)
        if shot==3:fade=.92*ss(11.84,12,t)
    elif stage:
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
        target=p+vec(.25,-.35,.17)
        lens=46-17*ss(.85,2.8,t)
        fade=1.25*math.exp(-t*9.5)
    elif t<6:
        shot=1
        u=(t-3)/3
        f=unit(v*vec(1,1,0))
        r=np.cross(f,vec(0,0,1))
        angle=-.7+1.65*u
        cam=p+(-math.cos(angle)*f+math.sin(angle)*r)*(17-5*u)+vec(0,0,5.-u*4.)
        target=p-unit(np.cross(p-cam,vec(0,0,1)))*(2.5-1.4*u)-vec(0,0,.6)
        lens=39
    elif t<9:
        shot=2
        u=(t-6)/3
        f=unit(v*vec(1,1,0))
        r=np.cross(f,vec(0,0,1))
        cam=p+r*(5.4+3.6*u)+f*(.4+6.2*u)+vec(0,0,.18-2.5*u)
        target=p+f*(.72-.84*u)+vec(0,0,.05)
        lens=44-6*u
    else:
        shot=3
        u=(t-9)/3
        cam=vec(.8-.92*u,-83+2.2*u,1.25)
        target=vec(0,-69,4.13)
        lens=34.3
        fade=.92*ss(11.84,12,t)
    M=project(cam,target,lens)
    if stage:
        M[0]*=zoom
        M[1]=M[1]*zoom-2*off*zoom*M[3]
    return shot,cam,M,bg,off,zoom,pan,fade
def load(scene):
    global stage,poses,pts,vel,sizes,tracking
    tracking=scene=="lintas"
    stage=scene=='dalam'
    d=np.load(base/(scene+'.npz'))
    post['flight']=tracking
    cloud['flight']=tracking
    poses=np.ascontiguousarray(d['bones'].swapaxes(2,3))
    pts,vel,sizes=d['p'],d['v'],d['size']
def draw(i):
    t=i/60
    p=pts[i]
    shot,cam,M,bg,off,zoom,pan,fade=camera(t,stage,p,vel[i])
    centre=screen(M,p)
    skel.write(poses[i])
    # Vektor kecepatan pada bulu relatif ke pusat tubuh.
    start=i//180*180 if tracking else 0
    stop=start+179 if tracking else len(poses)-1
    before=poses[max(start,i-1)].copy()
    before[:,3,:3]+=pts[i]-pts[max(start,i-1)]
    skel.write(before,offset=poses[i].nbytes)
    L,key,fill=sunlight(p,cam,sizes[i])
    bird['light'].write(L.T.astype('f').tobytes())
    bird['key']=tuple(key)
    bird['fill']=tuple(fill)
    bird['count']=len(data['names'])
    bird['eye']=tuple(cam)
    bird['shadowPass']=True
    bird['proj'].write(L.T.astype('f').tobytes())
    ctx.enable(gl.DEPTH_TEST)
    # Gunakan tekstur pembanding lain saat menulis peta kedalaman.
    dummyDepth.use(4)
    shadow.use()
    shadow.clear(depth=1)
    geo.render()
    depth.use(4)
    bird['shadowPass']=False
    bird['proj'].write(M.T.astype('f').tobytes())
    # Sampel waktu rana dengan kamera terkunci ke pusat burung di luar.
    for sample,j in zip(exposures,(i,max(i-1,start),min(i+1,stop))):
        if j!=i:
            frame=poses[i]*.85+poses[j]*.15
            if not stage and not tracking:frame[:,3,:3]+=(p-pts[j])*.15
            skel.write(frame)
        else:skel.write(poses[i])
        ms.use()
        ms.clear(0,0,0,0)
        geo.render()
        ctx.copy_framebuffer(sample,ms)
    ctx.disable(gl.DEPTH_TEST)
    if not stage:
        fog.use()
        cloud['t']=t
        cloud['shot']=shot
        cloudvao.render(gl.TRIANGLE_STRIP,vertices=4)
    if bg is not None:back.write(bg)
    view=None
    if tracking and shot:
        _,eye,aim,lens,origin=orbit(t)
        view=(eye+origin,aim+origin,lens)
    env=back if shot in (0,4) else city.render(shot,t,view)
    final.use()
    env.use(0)
    for sample,k in zip(exposures,(1,5,6)):sample.color_attachments[0].use(k)
    fog.color_attachments[0].use(2)
    for k,value in dict(t=t,shot=shot,offset=off,zoom=zoom,pan=pan,centre=tuple(centre),fade=fade).items():post[k]=value
    composite.render(gl.TRIANGLE_STRIP,vertices=4)
    im=np.frombuffer(final.read(components=3),np.uint8).reshape(H,W,3)[::-1].copy()
    # Dua ukuran difusi optik, hanya pada sorotan.
    lit=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA)
    glow=cv2.subtract(lit,(154,154,154))
    blur=cv2.GaussianBlur(glow,(0,0),2.8)
    wide=cv2.resize(cv2.GaussianBlur(cv2.resize(glow,(120,68)),(0,0),5.),(480,270))
    im=cv2.add(im,cv2.resize(cv2.addWeighted(blur,.39,wide,.73,0),(W,H)))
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
            im=cv2.addWeighted(im,1.,cv2.resize(streak,(W,H)),k*.33,0)
    if ctx.error!='GL_NO_ERROR': raise RuntimeError(i)
    return im
if __name__=='__main__':
    for scene in (('lintas',) if 'lintas' in sys.argv else ('dalam','luar')):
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
            if tracking:times=[k*3+a for k in range(4) for a in (.12,.48,.85,1.26,1.61,2.,2.45,2.92)]
            for t in times:
                im=draw(round(t*60))[:,:,::-1]
                cv2.imwrite(str(base/f'{scene}_{t}.jpg'),im)
                small.append(cv2.resize(im,(400,225),interpolation=cv2.INTER_AREA))
            cv2.imwrite(str(base/(scene+'.jpg')),np.vstack([np.hstack(small[i:i+4]) for i in range(0,len(small),4)]))
