"""Rasterisasi kota. Koordinat lokal per gedung, atmosfer berbasis jarak."""
import numpy as np
import math
import moderngl as gl
vs="""#version 430
in vec3 pos;
in vec2 tex;
in vec3 prop;
out vec3 P;
out vec2 st;
flat out vec3 m;
uniform mat4 proj;
void main(){
 P=pos; st=tex; m=prop; gl_Position=proj*vec4(pos,1);
}"""
fs="""#version 430
in vec3 P;
in vec2 st;
flat in vec3 m;
uniform float t;
uniform vec3 eye;
uniform sampler3D volume;
out vec4 frag;
float hash(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float sq(float v){return v*v;}
float pulse(float v,float w){return exp(-sq(v*w));}
const vec3 amber=vec3(1.,.46,.15), ice=vec3(.31,.62,1.);
void main(){
 int id=int(m.x);
 vec3 V=eye-P; float d=length(V);V/=d;
 vec3 N=normalize(cross(dFdx(P),dFdy(P)));
 if(dot(N,V)<0.)N=-N;
 vec3 R=reflect(-V,N);
 float s=m.y, h=m.z,z=P.z;
 float n=texture(volume,P*.054).r;
 float a=texture(volume,P*.008).r;
 float nd=dot(N,normalize(vec3(-.35,-.67,.7)));
 float f=pow(clamp(1.-dot(V,N),0.,1.),4.);
 vec3 c=vec3(.004,.008,.017);
 vec3 accent=s<.34?vec3(.1,.44,1.):s<.49?vec3(.96,.085,.09):s<.81?vec3(1.,.57,.2):vec3(.65,.91,1.);
 if(id==1||id==12){
   vec2 g=st*vec2(4.2+floor(s*3.),2.58);
   vec2 wh=min(fwidth(g),vec2(2));
   vec2 cell=floor(g);
   vec2 uv=abs(fract(g)-.5);
   float floorseed=hash(vec2(cell.y,s*251.));
   float rnd=hash(cell+s*254.);
   float zone=hash(floor(cell/vec2(4.,1.))+s*12.);
   float lit=smoothstep(.59,.72,zone*.57+floorseed*.24+rnd*.19+(.1-s*.16));
   vec2 pane=1.-smoothstep(vec2(.45,.31)-wh*.5,vec2(.49,.39)+wh*.5,uv);
   float window=pane.x*pane.y;
   float refl=texture(volume,R*.46+vec3(s*.01,0,0)).x;
   float view=smoothstep(-.23,.16,R.z+z*.006);
   vec3 sky=mix(ice*.094,mix(vec3(.39,.26,.15),vec3(.15,.27,.48),s),pulse(R.z-.08,4.))*(.13+refl*refl);
   sky*=.31+.69*smoothstep(.3,.9,abs(sin(R.x*6.34+R.y*5.5+refl*.85)));
   float face=.35+.65*abs(nd);
   c=(ice*.012+sky*(.24+f)*view)*(.5+face)*(.25+.82*window)*(.45+.35*s+.21*rnd);
   vec3 lamp=mix(vec3(.55,.8,1.),vec3(1.,.55,.26),smoothstep(.15,.78,zone*.54+s*.46));
   float spec=pulse(uv.y-.235,48.)*(1.-smoothstep(.06,.24,wh.y));
   float lights=lit*(.04+.52*rnd*rnd+spec*.32);
   float far=smoothstep(.42,1.5,max(wh.x,wh.y));
   float fin=step(.62,s)*step(.37,uv.x)*(.15+.85*step(.62,fract(cell.x*.3333)));
   float strip=step(.51,s)*step(.986,fract(cell.x*.1587+1.));
   c=mix(c,ice*.07*(face+.5),.68*fin);
   c+=accent*strip*window*.53;
   c+=lamp*mix(window*lights,.021,far)*(.58+.44*floorseed);
   c+=ice*.036*step(.35,uv.y)*step(s,.34);
   c+=accent*.086*step(.78,s)*step(.45,uv.x)*step(.88,fract(cell.x/7.))*(1.-far);
   c*=.37+.63*smoothstep(0.,4.,z);
   if(id==12)c=vec3(.025,.043,.072)*(.5+f)+window*lamp*(.14+.65*rnd);
 }else if(id==2){
   c=vec3(.014,.021,.032)*(.68+.52*nd)*(.4+n)+.013*f;
 }else if(id==3){
   float x=st.x,y=st.y-.5;
   float lane=abs(y)*(h>.59?6.:4.);
   float road=fract(lane);
   float car=x*.073+91.*s+floor(lane)*.31+sign(y)*t*.72;
   float light=hash(vec2(floor(car),s+floor(lane)));
   float bulbs=pulse(abs(fract(car)-.5)-.064,13.)*pulse(road-.5,3.)*step(.29,light);
   c+=vec3(.026,.02,.021)*(.7+n)+amber*(.034+.15*pulse(abs(y)-.47,19.))*(.5+.5*cos(x*.18));
   c+=mix(vec3(1.,.058,.012),vec3(.72,.78,1.),step(.0,y))*(bulbs*1.8+.036)*(.2+.9*h);
   c+=amber*(.29*pulse(y,68.)+.11*step(.66,fract(x*.14))*step(.936,road));
 }else if(id==4){
   vec2 b=P.xy;
   float blocks=hash(floor(b*1.6));
   c+=vec3(.01,.02,.02)*n;
   c+=smoothstep(39.,76.,length(b-vec2(295.25,484.75)))*smoothstep(20.,63.,length(b))*
    (mix(amber,ice,n)*pow(blocks,21.)*.19+amber*.017)*a;
 }else if(id==5)c=accent*(.29+1.5*s*s);
 else if(id==6)c=vec3(3.,.027,.008)*(.2+.8*smoothstep(.4,.8,sin(t*4.+s)));
 else if(id==7||id==8){
   float tile=step(.977,fract(st.y*4.))*.085;
   c=vec3(.86,.76,.59)*(.21+.18*nd+.24*n-.06*tile);
   c*=id==8?.22:.78+1.3*exp(-.66*st.y);
   c+=ice*.051;
   c*=.78+.17*n+.14*sin(2.*z);
   if(id==7)c+=vec3(.65,.46,.24)*(.29+.47*pulse(z-2.45,.77))*pulse(fract(st.x*.63)-.5,4.);
   if(id==8)c+=amber*.27*pow(a,3.);
 }else if(id==9)c=amber*(.58+1.7*max(0.,nd)+1.8*f)+vec3(.57,.3,.047);
 else if(id==10)c=vec3(1.6,.88,.38);
 else if(id==11){
   float leaf=texture(volume,P*2.18).r+.47*(texture(volume,P*6.39).r-.5);
   if(leaf<.353)discard;
   c=vec3(.014,.04,.032)*(.15+max(0.,nd))*leaf*leaf*(.25+z/h)*(.38+n);
   c+=amber*pow(a,8.)*leaf;
   c+=vec3(.028,.053,.056)*pow(leaf,3.)*(.2+z/h);
 }else if(id==14){
   float x=P.x;
   float above=z-.36;
   float spot=pulse(fract((x+.2)/.76)-.5,4./(.55+above));
   vec3 uplight=mix(vec3(.04,.24,1.),vec3(.88,.25,.075),.5+.49*cos(x*4.));
   vec2 holes=fract(vec2(st.x,P.z)*143.)-.5;
   float perforation=smoothstep(.21,.36,length(holes));
   float metal=.28+.47*max(0.,N.z*.8-N.y)+.33*f;
   c=vec3(.033,.076,.155)*metal;
   c+=uplight*(.053+spot*.7)*exp(-above*1.6)*metal;
   c+=amber*(.06+.69*smoothstep(9.,10.5,t))*exp(-2.7*(h-above)-x*x*.28)*metal;
   c*=mix(.5+.5*perforation,.91,smoothstep(.45,1.,fwidth(z)*143.))*(.79+.19*N.x);
   c+=vec3(.53,.46,.36)*pulse(z-.54,9.)*pulse(x,.83)*.25;
 }else if(id==16)c=(ice*.056+accent*.094)*(.24+max(0.,nd)+.77*f)*.52;
 else if(id==15)c=vec3(1.45,1.25,.87)*(.09+.91*max(-N.y,0.));
 vec3 haze=mix(vec3(.034,.066,.119),vec3(.32,.195,.127),.41*pulse(V.z,4.2));
 float air=exp(-d*.0038*mix(1.28,.72,smoothstep(1.,19.,z)));
 float alpha=1.-smoothstep(133.,435.,d);
 frag=vec4(mix(haze,c,air)*alpha,alpha);
}"""
class Kota:
    def __init__(self,ctx,base,W,H,project):
        self.ctx=ctx
        self.project=project
        self.p=p=ctx.program(vertex_shader=vs,fragment_shader=fs)
        p['volume']=3
        self.obj={}
        for k in ['menara','jalan','gedung','tugu']:
            buf=ctx.buffer(np.load(base/(k+'.npy')))
            self.obj[k]=ctx.vertex_array(p,[(buf,'3f 2f 3f','pos','tex','prop')])
        self.ms=ctx.framebuffer([ctx.renderbuffer((W,H),4,samples=4,dtype='f2')],ctx.depth_renderbuffer((W,H),samples=4))
        self.color=ctx.texture((W,H),4,dtype='f2')
        self.color.repeat_x=self.color.repeat_y=False
        self.out=ctx.framebuffer([self.color])
    def render(self,shot,t,camera=None):
        u=t/3-shot
        if camera is not None:
            eye,aim,lens=camera
        elif shot==1:
            a=2.25-1.48*u
            v=np.array([math.cos(a),math.sin(a),0.])
            origin=np.array([.02668*11132*math.cos(math.radians(6.21923)),.04384*11057.4,0.])
            eye=origin+(45-9*u)*v+[0,0,16-4*u]
            aim=origin+np.array([-v[1],v[0],0])*6+[0,0,8.6]
            lens=37
        elif shot==2:
            eye=np.array([27+24*u,-62+23*u,23.-4*u])
            aim=np.array([83,-88,14.])
            lens=32
        else:
            eye=np.array([.7-.81*u,-7.8+1.15*u,.24])
            aim=np.array([0,-1.7,1.915])
            lens=26.5
        self.ms.use()
        self.ms.clear(0,0,0,0)
        self.ctx.enable(gl.DEPTH_TEST)
        self.p['proj'].write(self.project(eye,aim,lens).T.astype('f').tobytes())
        self.p['eye']=tuple(eye)
        self.p['t']=t
        for k in (['gedung','tugu','menara','jalan'] if shot==3 else ['menara','tugu','jalan']):
            self.obj[k].render()
        self.ctx.disable(gl.DEPTH_TEST)
        self.ctx.copy_framebuffer(self.out,self.ms)
        return self.color

