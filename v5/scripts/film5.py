"""Penggabung trailer KIC 2026 versi 5, turunan tools/film.py (versi 4). Waktunya sama, jadi potongan tetap jatuh di ketukan.

Pakai dari folder proyek:
  v5/scripts/film5.py still 1.5,5,13      -> v5/uji/stills/*.jpg dan sheet.jpg
  v5/scripts/film5.py render keluaran.mp4 -> video tanpa suara; berhenti bila ada gambar ukuran penuh yang belum ada
"""
import glob
import json
import math
import os
import subprocess
import sys

import cv2
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 60          # gambar adegan ke-j = frame 24fps ke j x 0,4
BEAT, PHASE, BAR = .375, .29, 1.5
T_WALK, T_FACE, T_BOX, T_OPEN, T_TUN = 3.29, 6.29, 7.79, 12.29, 15.29
CH = 10.5  # panjang tiap bab kenangan
T_WALL, T_MEM, T_GAR = 46.79, 52.79, 58.79                 # dinding foto 6 detik, lalu Garuda di Jakarta 24 detik
T_VEN, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT, T_END = 82.79, 94.79, 99.29, 103.79, 108.29, 121.79, 138.29, 139.95      # arena 12 detik, stage 13,5 detik tepat di refrain terakhir
FOV = math.radians(45)
SITE = "C:/Users/Iqbal/Documents/hokbandung/images"

ctx = moderngl.create_standalone_context(**({"backend": "egl"} if os.environ.get("EGL") else {}))
print("GPU PENGGABUNG", ctx.info["GL_RENDERER"], flush=True)
ctx.enable(moderngl.BLEND)

VS = """#version 330
in vec2 p; out vec2 uv; uniform mat4 mvp; uniform vec2 size;
void main(){ uv=vec2(p.x+.5,.5-p.y); gl_Position=mvp*vec4(p*size,0,1); }"""
FS_CARD = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D tex, noise; uniform float alpha,t,sway,border,dissolve,reveal,sweep,lod,aspect,add,seed,disp; uniform vec2 soft;
uniform vec3 tint,rim; uniform vec2 rimdir; uniform vec4 crop;
vec4 S(vec2 q){ return texture(tex,q,lod); }
void main(){
  vec2 q=crop.xy+uv*crop.zw;
  if(sway>0.){ float w=smoothstep(.22,.95,q.y)*smoothstep(.10,.34,abs(q.x-.53));
    q.x+=sway*w*sin(t*2.3+q.y*5.5+q.x*2.); q.y+=sway*.35*w*sin(t*1.9+q.x*7.); }
  vec4 c=S(q); vec3 col=pow(c.rgb,vec3(2.2))*tint; float a=c.a;
  if(rim.r+rim.g+rim.b>0.){ float n=0.; for(int i=1;i<=4;i++) n+=S(q+rimdir*.0045*float(i)).a; col+=rim*.55*a*clamp(1.-n/4.,0.,1.); }
  if(border>0.){ vec2 e=min(uv,1.-uv)*vec2(aspect,1.); float m=min(e.x,e.y); col=mix(vec3(1.0,.93,.80)*1.05,col,smoothstep(border*.9,border,m)); }
  if(sweep>-1.){ float d=uv.x+(uv.y-.5)*.25-sweep; col+=vec3(1.,.9,.7)*exp(-d*d*260.)*1.6*step(.02,a); }
  if(reveal<1.5){ a*=smoothstep(0.,.10,reveal*1.12-uv.x); }
  if(dissolve>0.){ float n=texture(noise,uv*vec2(.40,.55)+seed).r*.75+uv.x*.25; float d=n-dissolve; a*=smoothstep(0.,.02,d);
    col+=vec3(3.4,1.35,.25)*exp(-max(d,0.)*26.); }
  if(soft.x>0.) a*=smoothstep(0.,soft.x,min(uv.x,1.-uv.x)); if(soft.y>0.) a*=smoothstep(0.,soft.y,min(uv.y,1.-uv.y));
  if(disp>.5) col=pow(clamp(col,0.,1.),vec3(1./2.2)); a*=alpha; o=vec4(col*a,a*(1.-add)); }"""
FS_BEAM = """#version 330
in vec2 uv; out vec4 o; uniform float t,aspect,k,horizon; uniform sampler2D noise;
void main(){ vec2 p=vec2((uv.x-.5)*aspect,uv.y); vec3 c=vec3(0);
  for(int i=0;i<8;i++){ float f=float(i); float x0=(f-3.5)*.27; float an=.42*sin(t*.9+f*1.7)+.10*(f-3.5);
    vec2 q=vec2(p.x-x0,horizon-p.y); if(q.y<0.) continue; float x=q.x-q.y*tan(an);
    float w=.010+.055*q.y; float b=exp(-x*x/(w*w))*exp(-q.y*1.5)*smoothstep(0.,.16,q.y); vec3 h=mix(vec3(.10,.55,1.4),vec3(1.2,.12,.75),step(.5,fract(f*.5)));
    c+=h*b*(.7+.5*texture(noise,vec2(p.x*.4+t*.02,p.y*.5)).r); }
  o=vec4(c*(.30+.70*k),0.); }"""
VS_FULL = "#version 330\nin vec2 p; out vec2 uv; void main(){ uv=vec2(p.x+.5,.5-p.y); gl_Position=vec4(p*2.,0,1); }"
FS_COPY = "#version 330\nin vec2 uv; out vec4 o; uniform sampler2D tex; uniform float gain; void main(){ o=texture(tex,vec2(uv.x,1.-uv.y))*gain; }"
FS_BRIGHT = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D tex; void main(){ vec3 c=texture(tex,vec2(uv.x,1.-uv.y)).rgb; float l=max(c.r,max(c.g,c.b));
  o=vec4(min(c*smoothstep(.62,1.5,l),vec3(6.)),1.); }"""
FS_BLUR = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D tex; uniform vec2 d; void main(){ vec3 c=vec3(0); float s=0.;
  for(int i=-10;i<=10;i++){ float w=exp(-float(i*i)/42.); c+=texture(tex,vec2(uv.x,1.-uv.y)+d*float(i)).rgb*w; s+=w; } o=vec4(c/s,1.); }"""
FS_POST = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D tex,b1,b2; uniform float suck,flash,chroma,bar,fade,t,radial,bloom,shake,sat; uniform vec2 center; uniform vec3 fcol;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
vec2 warp(vec2 p){ if(suck<=0.) return p; vec2 d=(p-center)*vec2(1.7778,1.); float r=length(d)+1e-4;
  float a=suck*2.6*exp(-r*1.7); d=mat2(cos(a),-sin(a),sin(a),cos(a))*d; d*=1.+suck*suck*(.55/(r+.16)); return center+d/vec2(1.7778,1.); }
vec3 T(sampler2D s,vec2 p){ vec2 m=smoothstep(vec2(-.06),vec2(.02),p)*smoothstep(vec2(-.06),vec2(.02),1.-p); return texture(s,vec2(p.x,1.-p.y)).rgb*mix(1.,m.x*m.y,step(.001,suck)); }
void main(){ vec2 p=uv+shake*vec2(sin(t*91.),cos(t*77.)); vec2 q=warp(p); vec2 c=center; vec3 col=vec3(0); float amt=radial;
  float j=h(uv*971.+t); int N=amt>.001?14:1; for(int i=0;i<N;i++){ float s=(float(i)+j)/float(N)*amt; vec2 z=N==1?q:mix(q,c,s);
    vec2 e=(z-.5)*chroma; col+=vec3(T(tex,z+e).r,T(tex,z).g,T(tex,z-e).b); } col/=float(N);
  col+=(T(b1,q)*.55+T(b2,q)*.75)*bloom;
  if(suck>0.){ float r=length((p-center)*vec2(1.7778,1.)); col+=vec3(.75,.55,1.7)*exp(-r*(13.-7.*min(suck,1.)))*suck*1.8; }
  vec2 v=(uv-.5)*vec2(1.05,1.); col*=1.-.75*pow(dot(v,v)*1.6,1.2);
  col=mix(col,fcol,flash); float l=dot(col,vec3(.21,.72,.07)); col=mix(vec3(l),col,sat);
  vec3 x=max(col,0.); vec3 hi=.72+.28*(1.-exp(-(x-.72)/.28)); x=mix(x,hi,step(.72,x)); x=pow(x,vec3(1./2.2));
  x=mix(x,x*x*(3.-2.*x),.22); x+=(h(uv*vec2(1920,1080)+t*60.)-.5)*.014; x*=fade; x*=step(bar,uv.y)*step(bar,1.-uv.y); o=vec4(x,1.); }"""
VS_PT = "#version 330\nin vec3 pos; in vec4 col; in float sz; out vec4 c; uniform mat4 vp; void main(){ gl_Position=vp*vec4(pos,1); gl_PointSize=clamp(sz/max(gl_Position.w,.05),1.,90.); c=col; }"
FS_PT = "#version 330\nin vec4 c; out vec4 o; void main(){ vec2 d=gl_PointCoord*2.-1.; float r=dot(d,d); o=vec4(c.rgb*c.a*exp(-r*3.8)*step(r,1.),0.); }"

quad = ctx.buffer(np.array([-.5, -.5, .5, -.5, -.5, .5, .5, .5], "f4").tobytes())


def prog(vs, fs):
    p = ctx.program(vertex_shader=vs, fragment_shader=fs)
    return p, ctx.vertex_array(p, [(quad, "2f", "p")])


def setu(p, **kw):
    for k, v in kw.items():
        if k in p:
            p[k].value = v


CARD, BEAM = prog(VS, FS_CARD), prog(VS_FULL, FS_BEAM)
COPY, BRIGHT, BLUR, POST = (prog(VS_FULL, f) for f in (FS_COPY, FS_BRIGHT, FS_BLUR, FS_POST))
PT = ctx.program(vertex_shader=VS_PT, fragment_shader=FS_PT)
ptbuf = ctx.buffer(reserve=8 * 4 * 6000)
ptvao = ctx.vertex_array(PT, [(ptbuf, "3f 4f 1f", "pos", "col", "sz")])
ctx.enable(moderngl.PROGRAM_POINT_SIZE)


def target(w, h, dt="f2"):
    t = ctx.texture((w, h), 4, dtype=dt)
    t.repeat_x = t.repeat_y = False
    return ctx.framebuffer([t])


scene, acc = target(W, H), target(W, H, "f4")
s4 = [target(W // 4, H // 4) for _ in range(2)]
s16 = [target(W // 16, H // 16) for _ in range(2)]
final = ctx.framebuffer([ctx.texture((W, H), 3)])


def upload(im, repeat=False):
    im = im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    t = ctx.texture((im.shape[1], im.shape[0]), 4, np.ascontiguousarray(im).tobytes())
    t.build_mipmaps()
    t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    t.anisotropy = 8.0
    t.repeat_x = t.repeat_y = repeat
    return t


def load(path, maxw=None, repeat=False):
    im = np.array(Image.open(path).convert("RGBA"))
    if maxw and im.shape[1] > maxw:
        im = cv2.resize(im, (maxw, int(im.shape[0] * maxw / im.shape[1])), interpolation=cv2.INTER_AREA)
    return upload(im, repeat)


def text(s, font, size, color=(255, 255, 255), track=0, grad=None, shadow=True):
    f = ImageFont.truetype(f"assets/fonts/{font}.ttf", size)
    w = int(sum(f.getlength(c) + track for c in s)) + size
    h = int(size * 1.75)
    m = Image.new("L", (w, h))
    d = ImageDraw.Draw(m)
    x = size / 2
    for c in s:
        d.text((x, h / 2), c, 255, f, anchor="lm")
        x += f.getlength(c) + track
    a = np.array(m, np.float32) / 255
    g = np.linspace(0, 1, h)[:, None]
    top, bot = (np.array(c, np.float32) for c in (grad or (color, color)))
    k = np.clip((g - .25) / .5, 0, 1)[..., None]
    rgb = np.repeat(top * (1 - k) + bot * k, w, 1)
    sh = cv2.GaussianBlur(a, (0, 0), size * .10) * .75 if shadow else a * 0
    out = a + sh * (1 - a)
    rgb = rgb * (a / np.maximum(out, 1e-4))[..., None]
    return upload(np.dstack([rgb, out * 255]).astype(np.uint8))


def tile(im):
    im = im.astype(np.float32)
    for ax in (0, 1):
        n = im.shape[ax]
        w = np.clip(1.5 - 3 * np.abs(np.arange(n) / n - .5), 0, 1)
        w = (w * w * (3 - 2 * w)).reshape((-1, 1) if ax == 0 else (1, -1))
        im = im * w + np.roll(im, n // 2, ax) * (1 - w)
    return np.repeat(np.clip(im, 0, 255).astype(np.uint8)[..., None], 3, 2)


NOISE = upload(tile(cv2.imread("assets/bg/smoke.png", 0)), True)
GOLDBG = load("assets/bg/gold.png")
LOGO = load("assets/logo/hok_white.png")
names = {os.path.basename(f)[:-4]: f for f in glob.glob("assets/photos/*.jpg")}
BIG = {"bkcall_03", "bkc_45", "kis31_25", "kis8_28", "kctcam2_30", "kctcam2_31", "kctwin_02"}
PH = {n: load(f, 2400 if n in BIG else 1200) for n, f in sorted(names.items())}
V5 = os.environ.get("HASIL", "v5/hasil")      # folder gambar adegan; pratinjau memakai folder lain
TRACK = {n: {int(k): v for k, v in json.load(open(f"v5/hasil/lacak_{n}.json")).items()} for n in ("kotak", "tangkap")}
GOLD = ((255, 246, 205), (240, 178, 70))
TX = dict(
    unfinished=text("ADA YANG BELUM SELESAI", "Anton-400", 78, track=10),
    watch=text("KITA PERNAH NONTON BARENG", "Anton-400", 92, track=5),
    play=text("KITA PERNAH BERTANDING BARENG", "Anton-400", 92, track=5),
    sub1=text("KIS4 Watch Party, Bandung", "Poppins-600", 38, (255, 214, 140)),
    sub2=text("KCT Region Bandung", "Poppins-600", 38, (255, 214, 140)),
    party=text("KITA PERNAH MERAYAKAN BARENG", "Anton-400", 92, track=5),
    sub3=text("Bandung Kings Champions 2026", "Poppins-600", 38, (255, 214, 140)),
    teams=text("16 TIM", "Anton-400", 230, track=6),
    prize=text("1.000.000 USD", "Anton-400", 160, track=4),
    onecup=text("SATU PIALA", "Anton-400", 200, grad=GOLD, track=6),
    turn=text("SEKARANG, GILIRAN JAKARTA", "Anton-400", 120, grad=GOLD, track=5),
    venue=text("TENNIS INDOOR SENAYAN", "Anton-400", 150, track=6),
    venue2=text("Gelora Bung Karno, Jakarta", "Poppins-600", 44, (255, 214, 140)),
    ours=text("OURS TO TAKE", "Anton-400", 210, grad=GOLD, track=8),
    c0=text("NONTON BARENG HOK BANDUNG", "Poppins-700", 38, (255, 214, 140), track=3),
    c1=text("GRAND FINAL", "Anton-400", 176, track=9),
    c2=text("KIC 2026", "Anton-400", 236, grad=GOLD, track=12),
    c3=text("Minggu, 10 Januari 2027", "Poppins-800", 62),
    c4=text("Tennis Indoor Senayan, GBK, Jakarta", "Poppins-600", 42),
    c5=text("GRATIS MASUK", "Poppins-800", 42, (20, 14, 40), shadow=False),
    c6=text("hokbandung.id", "Poppins-700", 42, (255, 214, 140)),
)
PLATE = upload(np.full((8, 8, 4), 255, np.uint8))


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def out(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 4


def kick(t, d=6.):
    return math.exp(-((t - PHASE) / BEAT % 1) * BEAT * d) if t > PHASE else 0.


PROJ = np.zeros((4, 4), "f4")
_f = 1 / math.tan(FOV / 2)
PROJ[0, 0], PROJ[1, 1], PROJ[2, 2], PROJ[2, 3], PROJ[3, 2] = _f * H / W, _f, -1.0002, -.02, -1
ORTHO = np.diag([2 / W, 2 / H, 1, 1]).astype("f4")


def rotm(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = (f(a) for a in (rx, ry, rz) for f in (math.cos, math.sin))
    return (np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
            @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]))


def card(tex, pos, h, rot=(0, 0, 0), a=1., tint=(1, 1, 1), sway=0., t=0., border=0., dissolve=0., reveal=2., sweep=-9.,
         rim=(0, 0, 0), rimdir=(0, -1), lod=0., crop=(0, 0, 1, 1), add=0., screen=False, w=None, soft=(0, 0), seed=0., disp=0.):
    if a <= .002:
        return
    asp = tex.width * crop[2] / (tex.height * crop[3])
    m = np.eye(4, dtype="f4")
    m[:3, :3] = rotm(*rot)
    m[:3, 3] = pos
    p, vao = CARD
    tex.use(0)
    NOISE.use(1)
    setu(p, tex=0, noise=1, alpha=a, t=t, sway=sway, border=border, dissolve=dissolve, reveal=reveal, sweep=sweep, lod=lod,
         aspect=asp, add=add, soft=soft, seed=seed, disp=disp, tint=tint, rim=rim, rimdir=rimdir, crop=crop, size=(w or h * asp, h),
         mvp=tuple(((ORTHO if screen else PROJ) @ m).T.ravel()))
    ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
    vao.render(moderngl.TRIANGLE_STRIP)


TITLES = []


def label(key, x, y, h, a=1., **kw):
    """Teks di layar; x,y = pusat dalam piksel dari tengah, h = tinggi huruf nominal."""
    TITLES.append((TX[key], (x, y, 0), h * 1.75, a, kw))


def left(key, x, y, h, **kw):
    tx = TX[key]
    label(key, x + h * 1.75 * tx.width / tx.height / 2 - h / 2, y, h, **kw)


def full(pr, **kw):
    NOISE.use(1)
    setu(pr[0], noise=1, aspect=W / H, **kw)
    ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
    pr[1].render(moderngl.TRIANGLE_STRIP)


def points(pos, col, sz, screen=False):
    n = len(pos)
    ptbuf.write(np.hstack([pos, col, sz[:, None]]).astype("f4").tobytes())
    PT["vp"].value = tuple((ORTHO if screen else PROJ).T.ravel())
    ctx.blend_func = moderngl.ONE, moderngl.ONE
    ptvao.render(moderngl.POINTS, vertices=n)


R = np.random.default_rng(26)
E = R.random((900, 6))


def embers(t, n, color=(1.6, .62, .14), speed=1., wind=.5, zr=(-9, -1.6)):
    e = E[:n]
    z = zr[0] + (zr[1] - zr[0]) * e[:, 2]
    s = -z * .9
    x = ((e[:, 0] + t * .035 * wind * (1 + e[:, 3])) % 1 - .5) * 2.1 * s + .05 * np.sin(t * 2 + e[:, 4] * 9)
    y = ((e[:, 1] + t * .05 * speed * (.5 + e[:, 3])) % 1 - .5) * 1.2 * s
    a = (.35 + .65 * np.sin(t * (2 + 3 * e[:, 4]) + e[:, 5] * 6.3) ** 2) * .9
    points(np.stack([x, y, z], 1), np.hstack([np.tile(color, (n, 1)), a[:, None]]), 12 + 44 * e[:, 5] ** 5)


_clip = {}


def frame(key, path):
    """Frame gambar dengan tembolok kecil; tekstur lama dilepas supaya memori GPU tidak habis."""
    if key not in _clip:
        while len(_clip) >= 6:
            _clip.pop(next(iter(_clip))).release()
        _clip[key] = load(path)
    return _clip[key]


FIREFLY = (1.3, 1.0, .35)


def scene5(name, i, n, g=1., zoom=1.):
    """Satu gambar adegan versi 5; adegan yang tidak dirender ulang diambil dari v5/hasil."""
    j = min(math.ceil(n * 2.5) - 1, max(0, round(i * 2.5)))
    f = f"{V5}/{name}/{j:05d}.jpg"
    if not os.path.exists(f):
        raise SystemExit(f"GAMBAR BELUM ADA {name} {i}")
    card(frame((name, j), f), (0, 0, 0), H * zoom, tint=(g, g, g), screen=True)


def swirl(t, t0, t1, n, a, b, wide=1500):
    """Partikel berputar masuk ke pusat sedot, makin cepat menjelang akhir."""
    k = min(1, max(0, (t - t0) / (t1 - t0)))
    cx, cy = center(t)
    e = E[:n]
    life = (e[:, 0] + (t - t0) * (.35 + .8 * e[:, 1]) * (.6 + k)) % 1
    r = (1 - life) ** 1.5 * wide + 6
    an = e[:, 2] * 6.283 + life ** 2 * 5.5
    x, y = (cx - .5) * W + r * np.cos(an), (.5 - cy) * H + r * np.sin(an) * .72
    col = np.array([a]) * e[:, 3:4] + np.array([b]) * (1 - e[:, 3:4])
    al = np.sin(np.pi * np.clip(life, 0, 1)) * min(1, k * 5)
    points(np.stack([x, y, x * 0], 1), np.hstack([col, al[:, None]]), 5 + 20 * e[:, 4] ** 3 + 8 * life, True)


def jejak(n, i):
    a, b, w = TRACK[n][int(i)], TRACK[n].get(int(i) + 1, TRACK[n][int(i)]), i % 1
    return a[0] * (1 - w) + b[0] * w, a[1] * (1 - w) + b[1] * w


def center(t):
    """Pusat sedot di layar: kotak di babak pertama, foto di tangan pada babak kedua."""
    if t < T_TUN:
        x, y = jejak("kotak", min(366, max(0, at(t))))
    else:
        x, y = jejak("tangkap", min(185, max(0, 30 + at(t, T_WALL))))
    return min(.85, max(.15, x)), min(.85, max(.15, y))


GESERAN = 0.      # sampel blur di dalam satu gambar tetap memakai frame adegan yang sama


def at(t, t0=0.):
    """Frame adegan dalam hitungan 24 per detik; kelipatan 0,4."""
    return int((t + GESERAN - t0) * FPS + 1e-3) * 24 / FPS


def s_walk_a(t):
    scene5("intro", at(t), 84)


def s_walk_b(t):
    q = t - T_WALK
    scene5("kotak", at(t), 367)
    a = ss(q, .3, .7) * (1 - ss(q, 2.6, 2.95))
    label("unfinished", 330, -390, 78, a, reveal=out((q - .25) / 1.0), sweep=-.3 + 1.6 * ss(q, .8, 2.3))


def s_face(t):
    scene5("kotak", at(t), 367)


def step(t):
    """Fase langkah: satu langkah tiap dua beat."""
    ph = (t - PHASE) / (BEAT * 2) * math.pi
    return abs(math.sin(ph)), math.sin(ph)


def s_box(t):
    scene5("kotak", at(t), 367)
    embers(t, 70, FIREFLY)
    cx, cy = center(t)
    k = kick(t, 5) * ss(t, T_BOX + 2.5, T_OPEN)
    card(PLATE, ((cx - .5) * W, (.5 - cy) * H, 0), 560, a=.10 * k + .30 * ss(t, T_OPEN, T_OPEN + .4), tint=(.75, .50, .95) if t > T_OPEN else (1., .62, .22),
         add=1., w=820, screen=True, soft=(.5, .5))
    if t > T_OPEN:
        swirl(t, T_OPEN, T_TUN, 800, (1.7, .75, .22), (.65, .42, 1.9))


KIS = [n for n in PH if n.startswith("kis")]
KCT = [n for n in PH if n.startswith("kct")]
BKC = [n for n in PH if n.startswith("bkc")]


def s_tunnel(t):
    """Aula kenangan: satu adegan 3D per bab, dirender oleh v3/scripts/memory.py."""
    c = min(2, int((t - T_TUN + 1e-6) / CH))
    q = t - T_TUN - c * CH
    scene5(f"kenangan{c}", at(q), 252, 1.06 + .08 * kick(t, 5), 1 + .010 * kick(t, 7))
    embers(t, 130, (1.5, .8, .35), speed=1.3, wind=.3, zr=(-9, -2))
    for key, sub, a0, a1 in (("watch", "sub1", T_TUN + 1.5, T_TUN + CH - .9), ("play", "sub2", T_TUN + CH + .5, T_TUN + 2 * CH - .9),
                             ("party", "sub3", T_TUN + 2 * CH + .5, T_WALL - .7)):
        a = ss(t, a0, a0 + .3) * (1 - ss(t, a1, a1 + .4))
        card(PLATE, (0, -470, 0), 520, a=.66 * a, tint=(.008, .005, .014), screen=True, w=W, soft=(0, .5))
        label(key, 0, -372, 92, a, reveal=out((t - a0) / .9), sweep=-.3 + 1.6 * ss(t, a0 + .8, a0 + 2.4))
        label(sub, 0, -462, 38, a * ss(t, a0 + .5, a0 + .9))


def s_wall(t):
    """Menangkap foto lalu tersedot ke dalamnya; 30 gambar pertama dilewati supaya kertas menyedot tepat 0,9 detik sebelum dinding foto."""
    q = t - T_WALL
    scene5("tangkap", 30 + at(q), 186)
    embers(t, 90, (1.5, .8, .35), speed=1.1, wind=.4)
    if t > T_MEM - .95:
        swirl(t, T_MEM - .95, T_MEM, 800, (1.8, .95, .30), (.45, .70, 1.9), 1300)


def s_memori(t):
    """Dinding foto kenangan di reruntuhan malam: foto berpusar keluar, tersusun, berbalik, lalu foto tengah membuka jalan ke arena."""
    q = t - T_MEM
    scene5("dinding", at(q), 144, 1.06)
    k = 1 - ss(q, .1, 1.5)
    if k > 0:                                         # sisa pusaran sedotan menyebar keluar
        e = E[:700]
        r, an = 40 + 1500 * (out(q / 1.5) * (.35 + .65 * e[:, 0])), e[:, 2] * 6.283 + 2.2 * q * (1 - e[:, 0])
        col = np.array([(1.8, .95, .30)]) * e[:, 3:4] + np.array([(.45, .70, 1.9)]) * (1 - e[:, 3:4])
        points(np.stack([r * np.cos(an), r * np.sin(an) * .72, 0 * r], 1), np.hstack([col, np.full((700, 1), k)]), 5 + 22 * e[:, 4] ** 3, True)
    embers(t, 110, (1.5, .8, .35), speed=1.1, wind=.4)
    s = (q - 2.35) / 1.5                              # kilau menyapu saat foto-foto berbalik
    if 0 < s < 1:
        card(PLATE, (-1300 + 2600 * s, 0, 0), H * 1.5, (0, 0, -.22), a=.20 * math.sin(math.pi * s), tint=(1., .82, .55), add=1., w=420, screen=True, soft=(.5, .1))
    a = ss(q, 1.5, 1.8) * (1 - ss(q, 4.7, 5.0))
    card(PLATE, (0, -430, 0), 520, a=.72 * a, tint=(.004, .006, .02), screen=True, w=W, soft=(0, .5))
    label("turn", 0, -385, 118, a, reveal=out((q - 1.5) / .8), sweep=-.3 + 1.6 * ss(q, 2.2, 3.8))


def s_garuda(t):
    """Garuda menembus awan, mengitari Monas dan SCBD, lalu hinggap di atap Tennis Indoor Senayan. Tanpa teks."""
    scene5("garuda", at(t, T_GAR), 576)


def s_venue(t):
    q = t - T_VEN
    scene5("arena", at(q), 288, 1.12)                # tenang: tanpa zoom dan kilat mengikuti ketukan
    pergi = 1 - ss(q, 7.6, 8.3)                       # teks pergi sebelum kamera masuk lorong
    card(PLATE, (0, -520, 0), 620, a=.80 * ss(q, .9, 1.6) * pergi, tint=(.004, .003, .016), screen=True, w=W, soft=(0, .5))
    x = -860 + 7 * q
    left("venue", x, -330, 130, a=ss(q, 1.35, 1.6) * pergi, reveal=out((q - 1.3) / 1.0), sweep=-.3 + 1.6 * ss(q, 2.6, 4.8))
    left("venue2", x + 4, -440, 42, a=ss(q, 2.2, 2.8) * pergi)


def headline(key, q, x, y, size, end=4.5):
    z = 1 + .30 * (1 - out((q - .75) / .4))
    label(key, x, y, size * z, ss(q, .75, .85) * (1 - ss(q, end - .3, end)), sweep=-.3 + 1.6 * ss(q, 1.4, 3.0))


def s_desk(t):
    q = t - T_DYA
    scene5("lorong", at(q), 108, 1.15)
    card(PLATE, (0, -470, 0), 760, a=.85, tint=(.004, .006, .03), screen=True, w=W, soft=(0, .5))
    embers(t, 200, (.6, .8, 1.8), speed=1.6, zr=(-9, -2.5))
    headline("teams", q, 0, -300, 210)


def s_prize(t):
    q = t - T_YAR
    scene5("hadiah", at(q), 108, .92)
    card(PLATE, (430, 0, 0), H * 1.1, a=.55, tint=(.004, .006, .03), screen=True, w=1200, soft=(.4, 0))
    embers(t, 200, (1.6, .85, .3), speed=1.6, zr=(-9, -2.5))
    headline("prize", q, 455, 0, 140)


def s_cup(t):
    q = t - T_CUP
    k = kick(t, 5)
    scene5("piala", at(q), 108, .95 + .06 * k)
    card(PLATE, (-460, 0, 0), H * 1.1, a=.45, tint=(.004, .006, .03), screen=True, w=1200, soft=(.4, 0))
    embers(t, 340, (1.7, .85, .25), speed=2.2, zr=(-9, -2.2))
    z = 1 + .30 * (1 - out((q - .75) / .4))
    label("onecup", -430, 0, 200 * z, ss(q, .75, .85) * (1 - ss(q, 4.2, 4.5)), sweep=-.3 + 1.6 * ss(q, 1.4, 3.0))


def s_stage(t):
    q = t - T_STAGE
    scene5("panggung", at(q), 324, 1.04 + .06 * kick(t, 5))
    card(PLATE, (0, -500, 0), 480, a=.72 * ss(q, 8.8, 9.2), tint=(.006, .003, .02), screen=True, w=W, soft=(0, .5))
    z = 1 + .30 * (1 - out((q - 9.0) / .5))           # teks datang bersama Garuda yang berhenti
    label("ours", 0, -425, 150 * z, ss(q, 9.0, 9.1), sweep=-.3 + 1.6 * ss(q, 9.7, 11.5))


def s_cta(t):
    """Ajakan nonton tercetak di balik kertas foto, jadi tidak ada teks tambahan."""
    scene5("akhir", at(t, T_CTA), 436)


SCENES = [(0, s_walk_a), (T_WALK, s_walk_b), (T_FACE, s_face), (T_BOX, s_box), (T_TUN, s_tunnel), (T_WALL, s_wall), (T_MEM, s_memori), (T_GAR, s_garuda), (T_VEN, s_venue),
          (T_DYA, s_desk), (T_YAR, s_prize), (T_CUP, s_cup), (T_STAGE, s_stage), (T_CTA, s_cta)]
# (awal, akhir) adegan bergerak cepat yang butuh motion blur lebih rapat
FAST = [(T_OPEN, T_TUN - .1), (T_WALL - .1, T_WALL + 1.6), (T_MEM - .95, T_MEM + .9)] + [(a, a + 1.4) for a in (T_CUP, T_STAGE)] + [(T_STAGE + 8.9, T_STAGE + 9.8)]


def render(t):
    global GESERAN
    n = 10 if any(a <= t < b for a, b in FAST) else 3
    fn = [f for a, f in SCENES if t >= a - 1e-6][-1]
    acc.use()
    ctx.clear(0, 0, 0, 0)
    for i in range(n):
        scene.use()
        ctx.clear(0, 0, 0, 1)
        TITLES.clear()
        GESERAN = -i / n * .5 / FPS
        fn(t + i / n * .5 / FPS)
        acc.use()
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        scene.color_attachments[0].use(0)
        setu(COPY[0], tex=0, gain=1 / n)
        COPY[1].render(moderngl.TRIANGLE_STRIP)
    ctx.disable(moderngl.BLEND)

    def pas(pr, dst, src, **kw):
        dst.use()
        src.color_attachments[0].use(0)
        setu(pr[0], tex=0, **kw)
        pr[1].render(moderngl.TRIANGLE_STRIP)

    pas(BRIGHT, s4[0], acc)
    pas(BLUR, s4[1], s4[0], d=(1.0 / s4[0].width, 0.))
    pas(BLUR, s4[0], s4[1], d=(0., 1.0 / s4[0].height))
    pas(BLUR, s16[1], s4[0], d=(1.0 / s16[0].width, 0.))
    pas(BLUR, s16[0], s16[1], d=(0., 1.0 / s16[0].height))
    s4[0].color_attachments[0].use(1)
    s16[0].color_attachments[0].use(2)

    suck, ctr = 0., (.5, .47)
    if T_OPEN < t < T_TUN:
        suck, ctr = 1.55 * ss(t, T_OPEN + .35, T_TUN) ** 1.7, center(t)
    elif T_MEM - .92 < t < T_MEM:
        suck, ctr = 1.45 * ss(t, T_MEM - .92, T_MEM) ** 1.35, center(t)
    flash, col = 0., (1.6, 1.4, 1.8)
    for t0, up, dn, c in ((T_TUN, .38, .7, (1.5, 1.3, 1.9)), (T_MEM, .22, .55, (1.8, 1.35, .8)), (T_GAR, .24, .50, (1.0, .90, .74)), (T_VEN, .30, .60, (1.0, .82, .62)), *((a, .04, .30, (1.0, 1.1, 1.8)) for a in (T_DYA, T_YAR, T_CUP, T_STAGE)),
                          *((T_TUN + CH * c, .16, .45, (1.5, 1.2, 1.7)) for c in (1, 2)), (T_CTA, .06, .40, (1.7, 1.4, .9))):
        if t0 - up < t < t0 + dn:
            flash, col = (ss(t, t0 - up, t0) if t < t0 else (1 - (t - t0) / dn) ** 2.2), c
    radial = .32 * suck
    if T_TUN < t < T_WALL:
        radial = .006 * kick(t, 9) + .45 * (1 - ss(t, T_TUN, T_TUN + .9))
        for c in (1, 2):                          # ganti bab: melesat maju
            a = T_TUN + CH * c
            radial += .30 * (ss(t, a - .22, a) if t < a else 1 - ss(t, a, a + .45)) if a - .22 < t < a + .45 else 0
    elif T_MEM <= t < T_MEM + .8:
        radial = .30 * (1 - ss(t, T_MEM, T_MEM + .8))
    elif T_GAR - .5 < t < T_GAR:
        radial = .14 * ss(t, T_GAR - .5, T_GAR)
    GESERAN = 0.
    lb = .055 * (1 - ss(t, T_TUN, T_TUN + .8)) if t < T_MEM else 0.
    hit = sum(math.exp(-(t - a) * 7) for a in (T_OPEN, T_MEM - .92, T_MEM, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT) if t >= a)
    if T_GAR <= t < T_DYA:                            # Garuda dan arena tidak bergetar
        hit = 0.
    fade = ss(t, 0, .5) * (1 - ss(t, T_END - .75, T_END - .08))
    pas(POST, final, acc, b1=1, b2=2, suck=suck, center=ctr, flash=flash, fcol=col, radial=radial, bar=lb, fade=fade, t=t, bloom=.70,
        chroma=.0002 + .012 * min(1, suck) + .004 * hit, shake=.0035 * hit + .0022 * suck, sat=1.06)
    ctx.enable(moderngl.BLEND)
    for tex, pos, h, a, kw in TITLES:
        card(tex, pos, h, a=a * fade * (1 - min(1, flash)), screen=True, disp=1., **kw)
    return np.frombuffer(final.read(components=3), np.uint8).reshape(H, W, 3)[::-1]


if __name__ == "__main__":
    if sys.argv[1] == "still":
        ts = [float(x) for x in sys.argv[2].split(",")]
        os.makedirs("v5/uji/stills", exist_ok=True)
        cols = 2 if len(ts) <= 6 else 3
        w = 960 if cols == 2 else 640
        sheet = Image.new("RGB", (cols * w, -(-len(ts) // cols) * w * 9 // 16))
        for i, t in enumerate(ts):
            im = Image.fromarray(render(t))
            im.save(f"v5/uji/stills/{t:06.2f}.jpg", quality=93)
            sheet.paste(im.resize((w, w * 9 // 16), Image.LANCZOS), (i % cols * w, i // cols * w * 9 // 16))
        sheet.save("v5/uji/stills/sheet.jpg", quality=90)
    else:
        n = round(T_END * FPS)
        i0, i1 = (round(float(v) * FPS) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (0, n)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                               "-color_primaries", "bt709", "-color_trc", "bt709", sys.argv[2]], stdin=subprocess.PIPE)
        for i in range(i0, i1):
            ff.stdin.write(render(i / FPS).tobytes())
            if ctx.error != "GL_NO_ERROR":
                raise SystemExit(f"GPU error di frame {i}")
            if i % 120 == 0:
                print(i, n, flush=True)
        ff.stdin.close()
        print("ffmpeg", ff.wait())
