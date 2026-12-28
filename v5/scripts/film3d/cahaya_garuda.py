"""Shader linear untuk bulu, volume awan, dan komposit panggung."""
quad="""#version 430
out vec2 uv;
void main(){
 vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1);
 uv=p;gl_Position=vec4(p*2.-1.,0,1);
}"""
vs="""#version 430
layout(std430,binding=0) readonly buffer Rig{mat4 bone[];};
uniform mat4 proj;
uniform int count;
out float motion;
in vec3 pos,norm;
in vec2 tex;
in vec4 attr,ids,weight;
in float mat;
out vec3 N,P,local;
out vec2 st;
out vec4 val;
flat out int id;
void main(){
 mat4 m=bone[int(ids.x)]*weight.x+bone[int(ids.y)]*weight.y+bone[int(ids.z)]*weight.z+bone[int(ids.w)]*weight.w;
 P=(m*vec4(pos,1)).xyz;
 N=mat3(m)*norm;
 local=pos;st=tex;val=attr;id=int(mat);
 gl_Position=proj*vec4(P,1);
 mat4 prev=bone[count+int(ids.x)]*weight.x+bone[count+int(ids.y)]*weight.y+bone[count+int(ids.z)]*weight.z+bone[count+int(ids.w)]*weight.w;
 vec4 p0=proj*prev*vec4(pos,1);
 vec2 move=gl_Position.xy/gl_Position.w-p0.xy/p0.w;
 motion=length(move*vec2(960.,540.));
}"""
fs="""#version 430
in vec3 N,P,local;
in float motion;
in vec2 st;
in vec4 val;
flat in int id;
uniform vec3 eye,key,fill;
uniform mat4 light;
uniform bool shadowPass;
uniform sampler2DShadow shadowMap;
out vec4 frag;
float hash(float x){return fract(sin(mod(x,389.13)*173.18)*1521.54);}
float sat(float u){return clamp(u,0.,1.);}
float shine(vec3 n,vec3 v,vec3 l,float a){return pow(sat(dot(n,normalize(v+l))),a);}
float visibility(vec3 n){
 vec3 p=(light*vec4(P,1)).xyz*.5+.5;
 p.z-=.00036+.00094*(1.-abs(dot(n,key)));
 vec2 dx=vec2(.00044,0);
 return (texture(shadowMap,p)+texture(shadowMap,p+dx.xyy)+texture(shadowMap,p-dx.xyy)+texture(shadowMap,p+dx.yxy)+texture(shadowMap,p-dx.yxy))*.20;
}
void main(){
 float a=val.y,b=abs(st.x*2.-1.),u=st.y;
 float fibre=u-b*(.032/(val.w+.059)+.054)+.012*sin(9.*u+a*26.);
 float f=fibre*(57.+val.w*144.)+a*76.;
 float res=1.-smoothstep(.24,1.,fwidth(f));
 float line=hash(floor(f));
 float cut=hash(floor(f*.24)+a*358.);
 if(id==0||id==4){
   if(b>.995-.345*pow(cut,12.)*smoothstep(.24,.78,u)-.064*line)discard;
 }
 if(shadowPass)return;
 vec3 V=normalize(eye-P), n=normalize(N);
 if(dot(n,V)<0.)n=-n;
 float vis=visibility(n);
 float ridge=1.-smoothstep(.006,.025+fwidth(b),b);
 float thread=(line-.5)*(.43+.57*res)/(1.+.12*motion);
 float face=sat(dot(V,n));
 float edge=pow(1.-face,3.);
 float lit=dot(n,key);
 float bounce=sat(dot(n,fill));
 float l=sat(.40*val.x+.31*a+.21*u+.07*thread);
 vec3 mid=mix(vec3(.006,.008,.016),vec3(.096,.065,.045),smoothstep(.26,.86,l));
 float wing=smoothstep(.38,1.53,abs(local.x));
 float head=smoothstep(.73,1.39,local.y);
 float longF=smoothstep(.24,.7,val.w);
 float end=smoothstep(.57,1.,u);
 vec3 gold=vec3(1.,.52,.157);
 vec3 sky=vec3(.39,.66,1.);
 float spec=shine(n,V,key,27.);
 vec3 light=vec3(.29,.34,.45)+gold*vis*sat(lit)*2.6+sky*bounce*.64;
 float strand=(.38+.62*u)*(1.+thread*.96);
 vec3 col=mid*light*strand;
 float sheen=shine(n,V,fill,13.);
 col+=sky*(.055*sheen+.11*edge*bounce+.018*bounce)*strand;
 col+=gold*vis*(spec*.36+edge*.66+.065*ridge*longF)*strand;
 // Sinar menembus tepi tipis bulu primer. Bayangan mengikuti lipatan sayap.
 float thin=(.08+.82*end)*(.26+.74*wing)+.23*head;
 col+=vec3(1.,.42,.093)*thin*vis*(.15+.5*sat(-lit))*(.46+.54*a)*strand;
 col+=gold*pow(u,12.)*(.007+.096*a*a)*(.2+longF);
 col+=gold*.042*ridge*longF*(.3+u);
 if(id==1)col=vec3(.012,.011,.015)*light+.032*sheen+vis*.16*spec;
 if(id==2)col=mix(vec3(.23,.088,.017),vec3(.014,.011,.009),smoothstep(.26,.92,u))*light+vec3(1.,.73,.39)*(.42*spec*vis+.14*edge+.055*sheen);
 if(id==3){
   float pupil=smoothstep(.8,.91,abs(n.x));
   col=gold*(.074+.48*face)*(1.-.44*pupil)+vec3(.93)*shine(n,V,fill,82.);
 }
 if(id==5){
   float mirror=shine(n,V,key,87.);
   col=vec3(.265,.113,.024)*(.24+.72*bounce+vis*sat(lit)*2.);
   col+=vec3(1.,.68,.27)*(vis*(mirror*4.6+spec*.79+edge*1.36)+sheen*.47+edge*.1);
 }
 frag=vec4(col,1.);
}"""
cloud="""#version 430
in vec2 uv;
uniform sampler3D volume;
uniform float t;
uniform int shot;
uniform bool flight;
out vec4 frag;
float sq(float x){return x*x;}
float density(vec3 p){
 vec3 q=p*.231+vec3(.466,.153,.31);
 float erode=texture(volume,q*4.03).r-.5;
 float mass=texture(volume,q+erode*.026).r+.32*erode+.15*(texture(volume,q*12.1).r-.5);
 mass+=.078*(texture(volume,q*27.).r-.5);
 float mouth=length(p.xy-vec2(.2,.12));
 // Tiga bank cumulus di sepanjang lintasan, dengan inti lebih padat.
 float bank=1.48-length(p-vec3(1.97,-.93,2.49));
 bank=max(bank,1.28-length(p-vec3(2.21,.53,3.25)));
 bank=max(bank,1.66-length(p-vec3(-1.91,-1.39,2.89)));
 bank=max(bank,1.41-length(p-vec3(-.21,-1.86,3.04)));
 bank=max(bank,1.43-length(p-vec3(-1.82,1.83,1.81)));
 bank=max(bank,1.41-length(p-vec3(.96,1.84,2.46)));
 float shell=.688+.093*(1.-smoothstep(.21,1.65,mouth))-.34*smoothstep(-.42,.51,bank);
 float veil=.394*exp(-sq((p.z-1.78)*3.65));
 return 1.86*max(0.,mass-shell+veil);
}
void main(){
 vec2 a=(uv-.5)*vec2(1.77778,1.);
 float u=mod(t,3.)/3.;
 vec3 ray=normalize(vec3(a,1.47));
 vec3 sun=normalize(vec3(flight?-.65+.28*u:-.49+.34*u,.203,1.47));
 float light=max(0.,dot(ray,sun));
 vec3 warm=vec3(1.,.61,.29);
 float seed=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
 if(shot!=0){
   float hor=shot==3?-.46:(shot==1?.293-.107*u:.239);
   float h=max(0.,a.y-hor);
   float s=shot==1?-.61+u*1.75:shot==2?-.4-.21*u:.11-.12*u;
   vec3 sky=mix(vec3(.006,.019,.075),vec3(.068,.10,.17),exp(-h*4.));
   sky+=vec3(1.,.384,.14)*exp(-h*10.)*(.117+.33*exp(-sq((a.x-s)*2.)));
   vec3 pt=normalize(vec3(a.x-s,h,1.))*.48+vec3(.28,.33,.94);
   float cover=texture(volume,pt*2.4).r+.22*texture(volume,pt*7.4).r+.12*texture(volume,pt*22.).r;
   float shade=smoothstep(.47,.8,cover)*smoothstep(.0,.12,h);
   sky=mix(sky,vec3(.009,.019,.052)+warm*.18*exp(-h*5.),.88*shade);
   frag=vec4(sky,0.);
   return;
 }
 vec3 sky=mix(vec3(.026,.091,.22),vec3(.36,.52,.71),pow(light,16.))+warm*(.55*pow(light,75.)+2.5*pow(light,780.));
 vec3 eye=vec3(.34-.22*t,.32-.19*t,-2.36+t*1.92);
 float trans=1.,fore=0.;vec3 c=vec3(0);
 for(int i=0;i<94;i++){
   float d=.055+(float(i)+seed)*.063;
   vec3 p=eye+ray*d;
   float rho=density(p);
   if(rho>.001){
     float tau=.13*density(p+.115*sun)+.32*density(p+.335*sun)+.68*density(p+.81*sun)+.95*density(p+1.6*sun);
     float L=exp(-tau*16.);
     float alpha=1.-exp(-rho*.86);
     vec3 amb=mix(vec3(.011,.028,.066),vec3(.117,.19,.31),exp(-rho*6.-tau*2.));
     vec3 direct=warm*L*(.49+pow(light,18.)*.92+pow(light,110.)*1.49);
     c+=(direct+amb)*alpha*trans;
     trans*=1.-alpha;
   }
   if(d<2.33-.47*t)fore=1.-trans;
   if(trans<.007)break;
 }
 frag=vec4((c+sky*trans)*.65+warm*.034*pow(light,48.),fore);
}"""

post="""#version 430
in vec2 uv;
out vec4 frag;
uniform sampler2D bg,bird,fog,early,late;
uniform vec2 centre;
uniform float t,offset,zoom,pan,fade;
uniform int shot;
uniform bool flight;
uniform sampler3D volume;
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.00584))));}
vec3 film(vec3 c){return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
void main(){
 vec2 q=uv-.5;
 vec2 a=q*vec2(1.7778,1.);
 vec2 r=(uv-centre)*vec2(1.7778,1.);
 float rr=dot(r,r);
 vec2 st=q/zoom+vec2(.5+pan,.5+offset);
 vec3 haze=vec3(.015,.035,.084);
 vec3 gold=vec3(1.,.415,.083);
 vec4 cloud=texture(fog,uv);
 vec3 b=cloud.rgb;
 if(shot>0 && shot<4){
   vec4 env=texture(bg,uv);
   if(shot==2){
     vec2 d=vec2(.00075,.00133)*(1.25-.61*(t-6.)/3.);
     env*=.25;
     for(int j=0;j<6;j++){
       float theta=float(j)*1.0472;
       env+=.125*texture(bg,uv+vec2(cos(theta),sin(theta))*d);
     }
   }
   b=env.rgb+cloud.rgb*(1.-env.a);
 }else if(shot==4){
       b=pow(texture(bg,vec2(st.x,1.-st.y)).bgr,vec3(2.2));
       vec3 roofcol=texture(bg,vec2(st.x,.01)).bgr;
       float roof=smoothstep(.91,1.,st.y);
       b=mix(b,pow(roofcol,vec3(2.2))*exp(-max(0.,st.y-1.)*12.)+haze*.055,roof);
       float shaft=abs(q.x)/(.07+max(.0,st.y-.77));
       b+=vec3(.035,.074,.12)*exp(-pow(abs(shaft-.57)*9.,2.))*smoothstep(.86,1.21,st.y);
       b*=1.-.79*exp(-rr*4.);
       float cone=exp(-abs(q.x)*2.7)*smoothstep(.3,1.,uv.y);
       b+=vec3(.037,.064,.14)*cone*(.75+.25*sin(t*3.+a.x*8.));
       b*=.77+.2*exp(-fract(t/.375)*5.);
 }
 vec4 g=.5*texture(bird,uv)+.25*(texture(early,uv)+texture(late,uv));
 vec3 col=g.rgb+b*(1.-g.a);
 float noise=texture(volume,vec3(a*.042,t*.004)).x;
 col+=gold*(.023+.061*noise)*exp(-rr*13.)*(1.-.9*g.a);
 if(shot==0)col=mix(col,cloud.rgb,cloud.a*(flight?.81*(1.-smoothstep(2.03,2.49,t)):.93));
 if(shot==3){
   float cone=exp(-pow(abs(abs(a.x)-.56+.56*a.y)*14.,2.))*smoothstep(-.32,.04,uv.y)*(1.-smoothstep(-.15,.43,a.y));
   col+=vec3(.018,.037,.071)*cone*(1.-g.a);
 }
 if(shot==3)col+=gold*.067*exp(-rr*7.)*smoothstep(9.,10.6,t)*(1.-g.a);
 if(shot==4)col+=gold*.15*exp(-rr*11.)*exp(-pow(abs(t-8.96)*3.,2.));
 float dust=0.;
 for(int k=0;k<3;k++){
   float s=9.+float(k)*10.;
   vec2 pt=a*s+vec2(t*.96,-t*1.74)+float(k)*5.;
   vec2 cell=floor(pt);
   float h=hash(cell);
   vec2 c=fract(pt)-.22-.56*vec2(hash(cell+4.21),hash(cell+89.));
   dust+=smoothstep(.68,1.,h)*exp(-dot(c,c)*1140.)*(.45+.55*sin(24.*h+t*4.));
 }
 col+=gold*max(0.,dust)*exp(-rr*3.8)*.91;
 if(shot==0)col+=vec3(1.,.62,.32)*.041*exp(-abs(a.y-.193)*25.-abs(a.x+(flight?.65-.093*t:.49-.113*t))*2.);
 col+=gold*fade;
 col*=1.04-.44*dot(a,a);
 frag=vec4(pow(film(col),vec3(.46))+.008*(hash(gl_FragCoord.xy+fract(t))-.5),1.);
}"""
