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
uniform vec3 eye;
uniform float t;
out vec4 frag;
float hash(float x){return fract(sin(mod(x,389.13)*173.18)*1521.54);}
void main(){
 vec3 V=normalize(eye-P), n=normalize(N);
 if(dot(n,V)<0.)n=-n;
 float a=val.y,b=abs(st.x*2.-1.),u=st.y;
 float fibre=u-b*(.045/(val.w+.066)+.04)+.012*sin(9.*u+a*26.);
 float f=fibre*(74.+val.w*190.)+a*76.;
 float res=1.-smoothstep(.12,.95,fwidth(f));
 float line=hash(floor(f));
 float cut=hash(floor(f*.27)+a*387.);
 if(id==0||id==4){
   if(b>.995-.36*pow(cut,10.)*smoothstep(.28,.78,u)-.065*line)discard;
 }
 float ridge=1.-smoothstep(.008,.046+fwidth(b),b);
 float thread=(line-.5)*res/(1.+.18*motion);
 vec3 key=normalize(vec3(-.5,-.45,.84));
 vec3 rim=normalize(vec3(.45,.75,.62));
 float edge=pow(1.-max(dot(n,V),0.),3.);
 float shade=max(dot(key,n),0.);
 float rimlight=pow(max(dot(n,rim),0.),2.);
 float l=clamp(.12+.42*val.x+.25*a+.29*u+.08*thread,0.,1.);
 vec3 mid=mix(vec3(.009,.015,.036),vec3(.23,.075,.016),smoothstep(.29,.85,l));
 mid=mix(mid,vec3(.91,.50,.145),smoothstep(.73,1.06,l));
 float wing=smoothstep(.34,1.56,abs(local.x));
 float head=smoothstep(.72,1.4,local.y);
 float longF=smoothstep(.18,.55,val.w);
 float end=smoothstep(.65,1.,u);
 float band=exp(-pow(abs(val.z-fract(.48*t)*1.65+.3)*7.,2.));
 float hot=pow(smoothstep(.76,1.,u),2.)*(.03+.46*a*a)+.18*ridge*longF+.035*b;
 hot*=mix(.29,1.,max(wing,head))*(1.+band*2.6);
 hot+=.83*pow(a,9.)*smoothstep(.62,.96,u)*longF;
 float spec=pow(max(dot(n,normalize(V+key)),0.),24.);
 vec3 gold=vec3(1.,.44,.058);
 vec3 sky=vec3(.27,.59,1.);
 vec3 light=vec3(.1,.135,.24)+vec3(1.,.82,.59)*shade+sky*max(0.,-n.x)*.46;
 vec3 col=mid*light*(.13+.87*smoothstep(.12,.91,u))*(1.+thread*.85);
 col+=sky*(.028+.16*spec)*(.4+shade)*(.18+.82*u);
 col+=gold*(hot*2.35+rimlight*(.045+.6*end)+edge*(.034+.33*u));
 col+=gold*(.21+.63*band)*ridge*longF*(.5+u)+gold*pow(u,12.)*(.045+.28*a*a);
 col+=sky*edge*max(-n.x,0.)*.48;
 if(id==1)col=mix(vec3(.009,.011,.019),vec3(.085,.033,.012),val.x)*light+.09*spec;
 if(id==2)col=mix(vec3(.77,.395,.065),vec3(.018,.012,.015),smoothstep(.47,.88,u))*light+vec3(1.,.72,.31)*(.5*spec+.26*edge+.08);
 if(id==3){
   // Radius tersimpan dalam atribut nada. Serat stabil pada UV kornea.
   float r=val.x;
   float theta=atan(st.y-.5,st.x-.5);
   float fibreEye=hash(floor(theta*87.));
   fibreEye=mix(fibreEye,.5,smoothstep(.01,.06,fwidth(r)));
   vec3 iris=mix(vec3(.27,.070,.004),vec3(1.,.62,.12),fibreEye);
   iris=mix(iris,vec3(.018,.24,.27),smoothstep(.56,.88,r));
   iris=mix(iris,vec3(.002,.009,.011),smoothstep(.70,.92,r));
   float aa=min(.085,.02+fwidth(r)*.4);
   col=mix(vec3(.001,.002,.004),iris,smoothstep(.40-aa,.40+aa,r))*(.68+.5*shade);
   col+=sky*edge*.14+vec3(1.,.95,.85)*pow(spec,5.)*4.;
 }
 if(id==4)col=col*.66+mix(gold,sky,.62)*(.12+.66*end);
 float moving=smoothstep(5.,29.,motion);
 col=mix(col,mid*light*.65+gold*(.10+.38*end)+sky*.045,.32*moving*wing);
 frag=vec4(col,1.);
}"""
cloud="""#version 430
in vec2 uv;
uniform sampler3D volume;
uniform float t;
out vec4 frag;
float fbm(vec3 p){
 return dot(vec4(texture(volume,p).r,texture(volume,p*2.17).r,texture(volume,p*4.33).r,texture(volume,p*8.87).r),vec4(.55,.25,.135,.065));
}
void main(){
 vec2 a=(uv-.5)*vec2(1.78,1.);
 vec3 ray=normalize(vec3(a,1.16));
 vec3 sun=normalize(vec3(-.29,.23,1.));
 float light=max(0.,dot(ray,sun));
 vec3 sky=mix(vec3(.025,.064,.165),vec3(.52,.76,.87),pow(light,7.))+vec3(1.,.63,.21)*(1.25*pow(light,33.)+2.6*pow(light,250.));
 float opacity=0.;vec3 c=vec3(0);
 float seed=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
 for(int i=0;i<46;i++){
   float d=.08+(float(i)+seed)*.076;
   vec3 p=vec3(.18*t,.21*t,-1.55*t)+ray*d;
   vec3 q=p*.042+vec3(.365,.081,.078);
   float bulk=fbm(q);
   float portal=length(a+vec2(.03,-.07))-.29+.19*t;
   float mass=bulk-.49+.12*portal+.22*exp(-pow(abs(p.z+1.88)*1.6,2.));
   float m=smoothstep(0.,.18,mass)*.285;
   if(m>0.001){
     float diffuse=clamp(.27+6.*(bulk-fbm(q+sun*.008)),0.,1.);
     vec3 lit=mix(vec3(.025,.063,.135),vec3(.57,.71,.84),diffuse);
     lit+=vec3(1.,.58,.205)*pow(light,12.)*max(0.,1.-4.*mass)*1.95;
     c+=lit*m*(1.-opacity);opacity+=m*(1.-opacity);
   }
   if(opacity>.993)break;
 }
 frag=vec4((c+sky*(1.-opacity))*.39,opacity);
}"""
post="""#version 430
in vec2 uv;
out vec4 frag;
uniform sampler2D bg,bird,fog;
uniform vec2 centre;
uniform float t,offset,zoom,pan,fade;
uniform int shot;
uniform sampler3D volume;
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.00584))));}
vec3 film(vec3 c){return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
void main(){
 vec2 q=uv-.5;
 vec2 a=q*vec2(1.7778,1.);
 vec2 r=(uv-centre)*vec2(1.7778,1.);
 float rr=dot(r,r);
 vec2 st=q/zoom+vec2(.5+pan,.5+offset);
 if(shot==3)st.y=(st.y-.5)*1.13+.5;
 vec3 b=texture(bg,vec2(st.x,1.-st.y)).bgr;
 vec3 haze=vec3(.015,.035,.084);
 vec3 gold=vec3(1.,.38,.05);
 vec4 cloud=texture(fog,uv);
 if(shot==0)b=cloud.rgb;
 else{
   b=pow(b,vec3(2.2));
   if(shot==1){
     b=b*vec3(.49,.64,.79)+haze*(.12+smoothstep(.46,1.,uv.y)*.72);
     b=mix(b,cloud.rgb,.67*(1.-smoothstep(3.,3.48,t)));
   }
   if(shot==2){
     vec3 soft=vec3(0.);
     for(int i=-2;i<=2;i++)soft+=texture(bg,vec2(st.x+.00165*float(i),1.-st.y)).bgr;
     b=pow(soft*.20,vec3(2.2))*vec3(.49,.60,.74)+haze*.19;
   }
   if(shot>=3){
     float roof=smoothstep(.91,1.,st.y);
     vec3 roofcol=texture(bg,vec2(st.x,.01)).bgr;
     if(shot==3){
       roof=smoothstep(.945,1.,st.y);
       b=mix(b,vec3(.007,.011,.026)+cloud.rgb*.19*smoothstep(.97,1.23,st.y),roof);
       b*=vec3(.77,.84,1.);
     }else{
       b=mix(b,pow(roofcol,vec3(2.2))*exp(-max(0.,st.y-1.)*12.)+haze*.055,roof);
       float shaft=abs(q.x)/(.07+max(.0,st.y-.77));
       b+=vec3(.035,.074,.12)*exp(-pow(abs(shaft-.57)*9.,2.))*smoothstep(.86,1.21,st.y);
       b*=1.-.79*exp(-rr*4.);
       float cone=exp(-abs(q.x)*2.7)*smoothstep(.3,1.,uv.y);
       b+=vec3(.037,.064,.14)*cone*(.75+.25*sin(t*3.+a.x*8.));
       b*=.77+.2*exp(-fract(t/.375)*5.);
     }
   }
 }
 vec4 g=texture(bird,uv);
 vec3 col=g.rgb+b*(1.-g.a);
 float noise=texture(volume,vec3(a*.042,t*.004)).x;
 col+=gold*(.048+.08*noise)*exp(-rr*13.)*(1.-.9*g.a);
 if(shot==0)col=mix(col,cloud.rgb,.91*cloud.a*smoothstep(.98,1.57,t)*(1.-smoothstep(2.04,2.83,t)));
 if(shot==3)col+=gold*.10*exp(-rr*7.)*smoothstep(9.,10.6,t)*(1.-g.a);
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
 col+=gold*max(0.,dust)*exp(-rr*3.8)*2.2;
 col+=gold*fade;
 col*=1.04-.44*dot(a,a);
 frag=vec4(pow(film(col),vec3(.46))+.008*(hash(gl_FragCoord.xy+fract(t))-.5),1.);
}"""
