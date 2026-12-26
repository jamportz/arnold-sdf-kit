# Small shaders written in OSL and carried inside the scene files
import re


def lint(name, c):
    b = c[c.index('shader ') :]
    h = b[: b.index('{')]
    b = b[b.index('{') :]  # OSL already owns u, v, P, N, I inside a shader
    for q in re.findall(r'(?:float|color|vector|point|int)\s+(\w+)\s*=', h):
        if q in ('u', 'v', 'P', 'N', 'I'):
            raise ValueError('%s takes %s' % (name, q))
    for d in re.findall(r'\b(?:float|color|vector|point|normal|int)\s+([^;()]*?(?:\([^;]*?\)[^;()]*?)*);', b):
        for q in re.split(r',(?![^()]*\))', d):
            n = re.match(r'\s*(\w+)', q)
            if n and n.group(1) in ('u', 'v', 'P', 'N', 'I', 'Ng', 'Ps', 'Ci', 'time', 'dtime', 'dPdu', 'dPdv'):
                raise ValueError('%s declares %s' % (name, n.group(1)))


def osl(name, code, **p):
    c = re.sub(r'//[^\n]*', '', code)
    c = ' '.join(c.split()).replace('"', '\\"')
    s = ['osl', '{', f' name {name}', f' code "{c}"']
    lint(name, c)
    for k, v in p.items():
        s.append(
            f" param_{k} "
            + (
                ' '.join('%.6g' % x for x in v)
                if hasattr(v, '__len__') and not isinstance(v, str)
                else ('"%s"' % v if isinstance(v, str) else (str(v) if isinstance(v, int) else '%.6g' % v))
            )
        )
    return '\n'.join(s) + '\n}\n'


GRAIN = '''
vector flow(point p, int mode, float a, float b, output float tilt, output float idx){
  tilt=0; idx=0; vector t=vector(1,0,0);
  if(mode==0){ t=vector(cos(a),sin(a),0); }
  else if(mode==1){ t=vector(p[0],p[1],0); }
  else if(mode==2){
    float s=b; int ix=(int)floor(p[0]/s), iy=(int)floor(p[1]/s); int best=-1; float R=b*.74;
    for(int j=-1;j<=2;j++) for(int i=-1;i<=2;i++){ float ox=mod(iy+j,2)*.5*s; vector d=vector(p[0]-(ix+i)*s-ox,p[1]-(iy+j)*s*.86,0);
      float iyy=floor(p[1]/(s*.86)); }
    float ry=s*.86; int jy=(int)floor(p[1]/ry); float bo=-1e9; vector bd=vector(1,0,0);
    for(int j=-1;j<=2;j++){ float o=(mod(jy+j,2)>.5)?.5*s:0.; int jx=(int)floor((p[0]-o)/s); for(int i=-1;i<=2;i++){ vector d=vector(p[0]-(jx+i)*s-o,p[1]-(jy+j)*ry,0); if(length(d)<R){ float ord=(jy+j)*1000.+(jx+i); if(ord>bo){ bo=ord; bd=d; idx=ord; tilt=length(d)/R; } } } }
    t=bd; }
  else { float q=p[0]*cos(a)+p[1]*sin(a); float u=mod(q,b)/b*2-1; idx=floor(q/b); float g=a+M_PI/2+u*.55; t=vector(cos(g),sin(g),0); tilt=u; }
  return normalize(t+vector(1e-6,0,0)); }
'''
TANG = GRAIN + '''
shader grain_t(int mode=0, float a=0, float b=5, output vector result=0){ point p=transform("object",P); float ti,id; vector t=flow(p,mode,a,b,ti,id); vector w=normalize(transform("object","common",t)); w=w-N*dot(w,N); result=(length(w)>1e-3)?normalize(w):vector(1,0,0); }
'''
NORM = GRAIN + '''
shader grain_n(int mode=0, float a=0, float b=5, float fine=.02, float wave=.006, float ws=.12, output vector result=0){
  point p=transform("object",P); float ti,id; vector t=flow(p,mode,a,b,ti,id); float r=(mode==1)?sqrt(p[0]*p[0]+p[1]*p[1]):dot(vector(p),t); if(mode==2) r=ti*b*.74;
  float s=fine*(float)noise("snoise",r*5.+id*3.7)+.6*fine*(float)noise("snoise",r*13.+id*1.7);
  vector gr=vector((float)noise("snoise",p*ws),(float)noise("snoise",p*ws+vector(31,7,3)),(float)noise("snoise",p*ws+vector(5,17,43)));
  vector d=t*s+gr*wave; if(mode==3) d+=t*ti*.02; vector w=transform("object","common",d); w=w/max(length(transform("object","common",vector(0,0,1))),1e-6); result=normalize(N+w-N*dot(w,N)); }
'''
ROUGH = '''
shader rough(float lo=.15, float hi=.3, float s=.08, float smudge=.3, output float result=0){ point p=transform("object",P); float n=.5+.5*(float)noise("snoise",p*s)+.25*(float)noise("snoise",p*s*3.1)+.12*(float)noise("snoise",p*s*9.7); n=smoothstep(.15,1.05,n); float f=(float)noise("perlin",p*s*2.3+vector(9,2,5)); f=smoothstep(.12,.45,f)*smudge; result=mix(lo,hi,clamp(n*.7+f,0,1)); }
'''
WOOD = '''
float W(point p, output float ring, output float pore){ point q=p; float d1=(float)noise("snoise",point(p[0]*.012,p[1]*.004,p[2]*.012)); float d2=(float)noise("snoise",point(p[0]*.05,p[1]*.012,p[2]*.05)); float x=p[0]+60+14*d1+3*d2+.10*p[1]; float z=p[2]*1.0-70+8*d1; float r=sqrt(x*x+z*z)*.33+.5*d2; ring=r-floor(r); float g=pow(ring,2.2); g=mix(g,1-ring*6,ring<.12); float f=(float)noise("perlin",point(p[0]*3.2,p[1]*.09,p[2]*3.2)); float f2=(float)noise("perlin",point(p[0]*8.5,p[1]*.16,p[2]*8.5)); pore=smoothstep(.34,.52,f2+.25*f)*mix(.35,1,g); return clamp(.55*g+.35*(.5+.5*f)+.25*d1,0,1); }
'''
WOODC = WOOD + '''
shader wood_c(color c0=color(.17,.082,.04), color c1=color(.055,.024,.012), color cp=color(.02,.009,.005), float s=1, output color result=0){ point p=transform("object",P)*s; float r,o; float g=W(p,r,o); float m=.5+.5*(float)noise("snoise",point(p[0]*.02,p[1]*.006,p[2]*.02)); color c=mix(c0,c1,smoothstep(.15,.95,g)); c*=mix(.82,1.18,m); result=mix(c,cp,o*.75); }
'''
WOODN = WOOD + '''
shader wood_n(float d=.05, float s=1, output vector result=0){ point p=transform("object",P)*s; float e=.06; float r,o0,ox,oy,oz; W(p,r,o0); W(p+vector(e,0,0),r,ox); W(p+vector(0,e*3,0),r,oy); W(p+vector(0,0,e),r,oz); vector g=vector((ox-o0)/e,(oy-o0)/(e*3),(oz-o0)/e)*d; vector w=transform("object","common",g); result=normalize(N+w-N*dot(w,N)); }
'''
FIBRE = '''
float F(point p){ float a=0; for(int i=0;i<4;i++){ float t=i*.83+.3; point q=point(p[0]*cos(t)+p[1]*sin(t),-p[0]*sin(t)+p[1]*cos(t),p[2]); q+=.35*vector((float)noise("snoise",p*1.1+i),(float)noise("snoise",p*1.1+9+i),0); a+=abs((float)noise("snoise",point(q[0]*1.3,q[1]*9.,i*7.3))); } return a*.25+.35*(float)noise("perlin",p*2.6); }
shader fibre_n(float d=.02, float s=1, output vector result=0){ point p=transform("object",P)*s; float e=.03; float f0=F(p); vector g=vector((F(p+vector(e,0,0))-f0)/e,(F(p+vector(0,e,0))-f0)/e,0)*d; vector w=transform("object","common",g); result=normalize(N+w-N*dot(w,N)); }
'''
FIBREC = '''
shader fibre_c(color c=color(.86,.83,.755), float s=1, output color result=0){ point p=transform("object",P)*s; float n=(float)noise("snoise",p*.35)*.5+(float)noise("snoise",p*1.7)*.3+(float)noise("snoise",p*6.)*.3; float fl=smoothstep(.62,.7,(float)noise("perlin",point(p[0]*2.1,p[1]*2.1,3))); result=c*(1+.03*n)*(1-.10*fl*(float)noise("perlin",p*4)); }
'''
