// air.cpp - everything in the air of the boat film: morning mist, light shafts between trees, and the sea of clouds.
// Own renderer (no library, no neural network): marches through a noise field in front of a picture whose depth is known.
// g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC air.cpp -o libair.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdint>
#include <omp.h>
typedef std::vector<float> V;
struct v3{ float x,y,z; };
static inline v3 operator+(v3 a,v3 b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
static inline v3 operator-(v3 a,v3 b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
static inline v3 operator*(v3 a,float k){return {a.x*k,a.y*k,a.z*k};}
static inline float dot(v3 a,v3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline float cl(float x,float a=0.f,float b=1.f){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
// ---------------------------------------------------------------- noise, tileable, N^3
static const int N=128; static V T0,T1;      // T0: soft billows (perlin-worley), T1: fine cauliflower (worley, three octaves)
static inline uint32_t hsh(int x,int y,int z,int s){ uint32_t h=uint32_t(x)*374761393u+uint32_t(y)*668265263u+uint32_t(z)*2147483647u+uint32_t(s)*1274126177u; h=(h^(h>>13))*1274126177u; h^=h>>16; h*=2246822519u; h^=h>>13; return h; }
static inline float rnd(int x,int y,int z,int s){ return (hsh(x,y,z,s)&0xffffff)/16777216.f; }
static float worley(float x,float y,float z,int f,int s){ x*=f;y*=f;z*=f; int X=floorf(x),Y=floorf(y),Z=floorf(z); float m=9; for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ int a=X+i,b=Y+j,c=Z+k,A=((a%f)+f)%f,B=((b%f)+f)%f,C=((c%f)+f)%f; float dx=a+rnd(A,B,C,s)-x,dy=b+rnd(A,B,C,s+1)-y,dz=c+rnd(A,B,C,s+2)-z; m=std::min(m,dx*dx+dy*dy+dz*dz);} return 1-cl(sqrtf(m)); }
static float grad(int X,int Y,int Z,int f,int s,float dx,float dy,float dz){ int a=((X%f)+f)%f,b=((Y%f)+f)%f,c=((Z%f)+f)%f; float u=rnd(a,b,c,s)*2-1,w=rnd(a,b,c,s+7)*6.2831853f,r=sqrtf(1-u*u); return r*cosf(w)*dx+r*sinf(w)*dy+u*dz; }
static float perlin(float x,float y,float z,int f,int s){ x*=f;y*=f;z*=f; int X=floorf(x),Y=floorf(y),Z=floorf(z); x-=X;y-=Y;z-=Z; auto q=[](float t){return t*t*t*(t*(t*6-15)+10);}; float a=q(x),b=q(y),c=q(z),r[2]; for(int k=0;k<2;k++){ float e[2]; for(int j=0;j<2;j++) e[j]=mixf(grad(X,Y+j,Z+k,f,s,x,y-j,z-k),grad(X+1,Y+j,Z+k,f,s,x-1,y-j,z-k),a); r[k]=mixf(e[0],e[1],b);} return mixf(r[0],r[1],c); }
extern "C" void air_init(){
  if(!T0.empty()) return; T0.resize(N*N*N); T1.resize(N*N*N);
  #pragma omp parallel for schedule(dynamic,2)
  for(int k=0;k<N;k++)for(int j=0;j<N;j++)for(int i=0;i<N;i++){ float x=(i+.5f)/N,y=(j+.5f)/N,z=(k+.5f)/N; float p=0,a=1,t=0; for(int o=0;o<4;o++){ p+=a*perlin(x,y,z,4<<o,11+o); t+=a; a*=.52f; } p=cl(p/t*1.5f+.5f);
    float w=worley(x,y,z,5,31)*.6f+worley(x,y,z,10,41)*.27f+worley(x,y,z,20,51)*.13f; T0[(k*N+j)*N+i]=cl(mixf(p,w,.55f)); 
    T1[(k*N+j)*N+i]=cl(worley(x,y,z,8,61)*.55f+worley(x,y,z,16,71)*.29f+worley(x,y,z,32,81)*.16f); }
}
static inline float tex(const V&T,v3 p){ float x=p.x*N,y=p.y*N,z=p.z*N; int X=floorf(x),Y=floorf(y),Z=floorf(z); x-=X;y-=Y;z-=Z; const int M=N-1; int x0=X&M,x1=(X+1)&M,y0=(Y&M)*N,y1=((Y+1)&M)*N,z0=(Z&M)*N*N,z1=((Z+1)&M)*N*N; const float*t=T.data();
  float a=mixf(mixf(t[z0+y0+x0],t[z0+y0+x1],x),mixf(t[z0+y1+x0],t[z0+y1+x1],x),y),b=mixf(mixf(t[z1+y0+x0],t[z1+y0+x1],x),mixf(t[z1+y1+x0],t[z1+y1+x1],x),y); return mixf(a,b,z); }
// ---------------------------------------------------------------- the scene
struct Air{
  float eye[3],fwd[3],right[3],up[3]; float tx,ty;          // tangents of the half angles
  float sun[3],sunc[3];                                      // direction TO the sun, its light
  float zen[3],hor[3],gnd[3];                                // light of the sky from above, from the side, from below
  float t;                                                   // time
  float kind;                                                // 0 mist, 1 sea of clouds
  float z0,soft,dens,far_;                                   // height of the top, softness of the top, density, how far
  float big,bigs,mid,mids,fine,fines;                        // hills: height and size, billows, cauliflower
  float drift[3];                                            // wind
  float g,back,mult;                                         // forward scattering, backward part, how much light is scattered again
  float wake,wx,wy,wdir,wlen,wwid;                           // the trench behind the boat: depth, place of the stern, direction (radians), length, width
  float oar[4];                                              // the blade: x y z radius
  float haze,hz;                                             // a thin even haze over everything and its height
  float steps,lsteps; float boat[6];                         // boat: x y z (centre), half length, half width, depth of the hollow it presses into the cloud
  float shift[2];                                            // the world has moved by this much (rowing)
  float grain;                                               // seed of the jitter
  float near_;                                               // mist begins at this distance from the camera
  float vee,veet,veel,veew;                                  // waves from bow and stern that open like a V (seen from above: a mountain): height, tangent of the half angle, length, width of a crest
  float calm,calm2;                                          // around the boat the billows are low (radius), hills begin beyond calm2
};
static inline float wakef(const Air&A,float x,float y,float&push){ // how deep the cloud top is pressed down at x,y
  push=0; float dx=x-A.wx,dy=y-A.wy,c=cosf(A.wdir),s=sinf(A.wdir); float l=-(dx*c+dy*s),w=-dx*s+dy*c; float r=0;
  if(l>-1.f){ float k=l<0?1+l:1.f; float a=expf(-std::max(l,0.f)/A.wlen),W=A.wwid*(1+std::max(l,0.f)*.085f); float q=w/W; r=A.wake*a*k*expf(-q*q*1.4f); float e=(fabsf(w)-W*1.55f)/(W*.55f); push=A.wake*.55f*a*k*expf(-e*e); }
  // hollow of the hull
  float bx=x-A.boat[0],by=y-A.boat[1],u=(bx*c+by*s)/A.boat[3],v=(-bx*s+by*c)/A.boat[4]; float q=u*u+v*v; r=std::max(r,A.boat[5]*expf(-q*q*1.2f));
  if(A.vee>0) for(int k=0;k<3;k++){ float ax=k==0?2.55f:k==1?-.2f:-2.7f; float X=(x-A.boat[0])*c+(y-A.boat[1])*s,Y=-(x-A.boat[0])*s+(y-A.boat[1])*c; float d=ax-X; if(d<=0) continue; float g=k==0?1.f:k==1?.62f:.78f; float wob=.22f*sinf(d*1.9f+k*2.f+(Y>0?1.3f:0.f))*std::min(1.f,d*.2f); float W=d*A.veet*(k==0?1.f:k==1?.80f:.60f)+wob+.25f; float wd=A.veew*(.55f+.075f*d); float e=(fabsf(Y)-W)/wd; float a=A.vee*g*expf(-d/A.veel)*std::min(1.f,d*.9f)*(.74f+.26f*cosf(d*3.4907f+A.t*0.f)); push+=a*expf(-e*e*1.1f); float f=e+1.9f; r=std::max(r,a*.85f*expf(-f*f*.8f)); }
  return r; }
static float cloud(const Air&A,v3 p,bool cheap,float ex=0,float*gap=0){ // ex: how coarse the steps are here, far away the edge gets softer
  if(A.boat[5]>0&&p.z>-.12f&&p.z<2.f){ float u=(p.x-.12f)/2.70f,v=p.y/(.36f+.20f*(1-u*u)); if(fabsf(u)<1&&fabsf(v)<1){ if(gap)*gap=0; return 0; } }  // no cloud inside the boat
  float x=p.x+A.shift[0],y=p.y+A.shift[1]; float push=0,dn=0; if(A.wake>0||A.boat[5]>0||A.vee>0) dn=wakef(A,p.x,p.y,push);
  float am=1; float H=A.z0; { v3 q={x/A.bigs+A.drift[0]*A.t/A.bigs,y/A.bigs+A.drift[1]*A.t/A.bigs,.37f+A.t*.002f}; float rr=A.calm>0?sqrtf(p.x*p.x+p.y*p.y):1e9f; am=A.calm>0?.30f+.70f*ss(A.calm*.6f,A.calm*3.f,rr):1.f; H+=A.big*(tex(T0,q)-.5f)*2*(A.calm2>0?ss(A.calm2*.3f,A.calm2,rr):1.f); }
  float h=H-p.z; { float top=H+A.mid*1.2f*am+A.soft+ex+push; if(gap) *gap=p.z-top; if(p.z>top) return 0; }
  if(h>A.mid*2.2f+A.soft*3&&dn<.01f&&push<.01f){ if(gap)*gap=-1; return A.dens; }
  v3 q={(x+A.drift[0]*A.t*1.6f)/A.mids,(y+A.drift[1]*A.t*1.6f)/A.mids,(p.z*1.15f+A.drift[2]*A.t)/A.mids}; float m=tex(T0,q); H+=A.mid*(m-.5f)*2.4f*am; H+=push-dn; 
  if(A.oar[3]>0){ float ox=p.x-A.oar[0],oy=p.y-A.oar[1]; H-=A.oar[2]*expf(-(ox*ox+oy*oy)/(A.oar[3]*A.oar[3])); }
  h=H-p.z; float sf=A.soft+ex, fn=A.fine/(1+ex*1.3f); float d=h/sf; if(d<=-1){ if(gap)*gap=-(d+1)*sf*.45f; return 0; } if(gap)*gap=0; if(!cheap){ v3 f={(x+A.drift[0]*A.t*2.2f)/A.fines+m*.10f,(y+A.drift[1]*A.t*2.2f)/A.fines,(p.z-A.t*.10f)/A.fines}; float w=tex(T1,f); d-=fn*(1-w)*cl(1.4f-d*.35f); if(ex<.13f&&d>-.6f){ float k4=1/(A.fines*.21f); v3 f2={f.x*A.fines*k4+w*.35f,f.y*A.fines*k4,f.z*A.fines*k4*1.1f}; d-=.55f*(1-ex*7.5f)*(1-tex(T1,f2))*cl(1.1f-d*.5f); } } else d-=fn*.42f*cl(1.4f-d*.35f);
  float k=1; if(A.boat[5]>0&&A.boat[5]<.6f){ float u=(p.x-.05f)/3.5f,v=p.y/1.9f,w=1-u*u-v*v; if(w>0) k+=7.f*std::min(1.f,w*2.f)*ss(.12f,-.07f,p.z); }      // thick where the hull lies in it: its bottom edge must not show through
  return A.dens*k*cl(d,0.f,1.f); }
static float mist(const Air&A,v3 p){ float x=p.x+A.shift[0],y=p.y+A.shift[1]; v3 q={(x+A.drift[0]*A.t)/A.bigs,(y+A.drift[1]*A.t)/A.bigs,p.z/A.bigs*1.7f+A.drift[2]*A.t/A.bigs}; float m=tex(T0,q); v3 r={(x+A.drift[0]*A.t*1.5f)/A.mids,(y+A.drift[1]*A.t*1.5f)/A.mids,p.z/A.mids*1.5f}; m=m*.68f+tex(T0,r)*.32f;
  float top=A.z0+A.big*(m-.5f)*2; float h=ss(top+A.soft,top-A.soft,p.z); return A.dens*h*mixf(1.f,ss(.30f,.68f,m)*1.7f,A.mid)+A.haze*expf(-std::max(0.f,p.z)/A.hz); }
struct Sh{ const float*d; int n; float o[3],r[3],u[3],f[3],half,bias; };   // depth seen from the sun (parallel rays)
static inline float lit(const Sh*S,v3 p){ if(!S||!S->d) return 1; v3 q={p.x-S->o[0],p.y-S->o[1],p.z-S->o[2]}; float a=(q.x*S->r[0]+q.y*S->r[1]+q.z*S->r[2])/S->half*.5f+.5f,b=.5f-(q.x*S->u[0]+q.y*S->u[1]+q.z*S->u[2])/S->half*.5f,z=q.x*S->f[0]+q.y*S->f[1]+q.z*S->f[2]; if(a<0||a>=1||b<0||b>=1) return 1;
  float x=a*S->n-.5f,y=b*S->n-.5f; int X=floorf(x),Y=floorf(y); x-=X;y-=Y; float s=0; for(int j=0;j<2;j++)for(int i=0;i<2;i++){ int xi=std::min(S->n-1,std::max(0,X+i)),yi=std::min(S->n-1,std::max(0,Y+j)); s+=(i?x:1-x)*(j?y:1-y)*(S->d[size_t(yi)*S->n+xi]>z-S->bias?1.f:0.f); } return s; }
static inline float hg(float c,float g){ float d=1+g*g-2*g*c; return .0795774715f*(1-g*g)/(d*sqrtf(d)); }
extern "C" void air(const Air*Ap,const Sh*S,const float*depth,int W,int H,int y0,int y1,float*L,float*Tr,float*Z){
  const Air A=*Ap; air_init(); const v3 e={A.eye[0],A.eye[1],A.eye[2]},F={A.fwd[0],A.fwd[1],A.fwd[2]},R={A.right[0],A.right[1],A.right[2]},U={A.up[0],A.up[1],A.up[2]},su={A.sun[0],A.sun[1],A.sun[2]}; const int n=int(A.steps),ln=int(A.lsteps);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=y0;y<y1;y++) for(int x=0;x<W;x++){ size_t i=size_t(y)*W+x; float a=((x+.5f)/W*2-1)*A.tx,b=(1-(y+.5f)/H*2)*A.ty; v3 d=F+R*a+U*b; float len=sqrtf(dot(d,d)); d=d*(1/len); float tmax=std::min(A.far_,depth?depth[i]*len:1e9f),tmin=0;
    float r=0,g=0,bl=0,T=1,zs=0,zw=0; 
    if(A.kind>.5f){ float top=A.z0+A.big+A.mid*1.6f+A.soft+1.f+A.vee; if(e.z>top){ if(d.z>=-1e-5f) tmax=0; else tmin=(top-e.z)/d.z; } else if(d.z>1e-5f) tmax=std::min(tmax,(top-e.z)/d.z); }
    if(tmax>tmin){ const float cs=dot(d,su); const float ph1=hg(cs,A.g),ph2=hg(cs,-.25f),ph3=.0795774715f; float jit=fmodf(rnd(x&127,y&127,int(A.grain),5)+.61803f*A.grain,1.f);
      float t=tmin; const float k0=.0085f; float near_=std::max(tmin,.6f); float dt0=(tmax-tmin)/n; 
      if(A.kind>.5f){ // clouds: long steps through empty air, short ones at the surface
        const float slope=std::max(.02f,-d.z)+.10f; float fine0=std::min(.16f,A.soft*.42f); t=std::max(tmin,.4f); bool first=true;
        for(int q=0;q<1700&&t<tmax;q++){ float dt=std::max(fine0,t*.0016f)*(q>420?1.f+(q-420)*.02f:1.f); float tt=t+(first?0.f:dt*jit); float gap=0; v3 p=e+d*tt; float s=cloud(A,p,false,dt*.7f,&gap);
          if(s<=1e-4f){ float st=gap>0?(gap>A.mid*.5f?gap/slope:gap*.8f):0; t+=std::max(dt,std::min(st,250.f)); first=st>dt*2; continue; } first=false;
          float od=0,ls=.13f+tt*.0022f,l=0; for(int m=0;m<ln;m++){ l+=ls*(m==0?jit:.5f); od+=cloud(A,p+su*l,m>1,dt*.7f)*ls; l+=ls*(m==0?1-jit:.5f); ls*=1.72f; if(od>9) break; }
          float vis=S&&S->d?lit(S,p):1.f; float se=0,at=1,co=1; for(int o=0;o<3;o++){ se+=co*expf(-od*at)*(o==0?mixf(ph2,ph1,1-A.back):o==1?mixf(ph1,ph3,.6f):ph3); at*=.38f; co*=A.mult; }
          float up=cl(expf(-std::max(0.f,(A.z0+A.big*.3f-p.z))/(A.mid*1.4f+.4f))); float dt2=dt*(1.f+std::min(1.5f,(1-T)*1.5f)); float st=expf(-s*dt2),in=(1-st)*T; float am[3]; for(int c=0;c<3;c++) am[c]=mixf(A.gnd[c],A.zen[c]*.62f+A.hor[c]*.38f,up);
          r+=in*(A.sunc[0]*se*vis+am[0]); g+=in*(A.sunc[1]*se*vis+am[1]); bl+=in*(A.sunc[2]*se*vis+am[2]); zs+=in*tt; zw+=in; T*=st; t+=dt2; if(T<.012f){ T=0; break; } } }
      else for(int q=0;q<n*3&&t<tmax;q++){ float dt=A.kind>.5f?std::max(.055f,std::min(dt0*2.5f,(t-tmin*.0f)*k0+.02f)):dt0; float tt=t+dt*(q==0?jit:.5f+(jit-.5f)*.98f); v3 p=e+d*tt; float s=A.kind>.5f?cloud(A,p,false,dt*.95f):mist(A,p)*(A.near_>0?ss(A.near_*.45f,A.near_,tt):1.f); 
        if(s>1e-4f){ float od=0; float vis=1; if(A.kind>.5f){ float ls=.14f+tt*.004f,l=0; for(int m=0;m<ln;m++){ l+=ls*.5f; od+=cloud(A,p+su*l,m>1,dt*.95f)*ls; l+=ls*.5f; ls*=1.75f; } }
          if(S&&S->d) vis=lit(S,p);
          float se=0,at=1,co=1; for(int o=0;o<3;o++){ se+=co*expf(-od*at)*(o==0?mixf(ph2,ph1,1-A.back):o==1?mixf(ph1,ph3,.6f):ph3); at*=.38f; co*=A.mult; }
          float up=cl((A.kind>.5f?expf(-std::max(0.f,(A.z0+A.big*.3f-p.z))/(A.mid*1.4f+.4f)):1.f)); float am[3]; for(int c=0;c<3;c++) am[c]=mixf(A.gnd[c],A.zen[c]*.62f+A.hor[c]*.38f,up);
          float st=expf(-s*dt),in=(1-st)*T; r+=in*(A.sunc[0]*se*vis+am[0]); g+=in*(A.sunc[1]*se*vis+am[1]); bl+=in*(A.sunc[2]*se*vis+am[2]); zs+=in*tt; zw+=in; T*=st; if(T<.004f){ T=0; break; } }
        t+=dt; } }
    L[i*3]=r; L[i*3+1]=g; L[i*3+2]=bl; Tr[i]=T; if(Z) Z[i]=zw>0?zs/zw/len:1e9f; }
}
// takes the grain of the jitter out of the air: 5x5, never across an edge of the picture's depth (what lies hidden in the cloud does not count)
extern "C" void calm_air(float*L,float*T,const float*z,int W,int H,float s2){
  std::vector<float> A(size_t(W)*H*4); for(size_t i=0;i<size_t(W)*H;i++){ A[i*4]=L[i*3];A[i*4+1]=L[i*3+1];A[i*4+2]=L[i*3+2];A[i*4+3]=T[i]; }
  #pragma omp parallel for schedule(static)
  for(int y=0;y<H;y++) for(int x=0;x<W;x++){ size_t i=size_t(y)*W+x; float v[4]={0,0,0,0},w=0,z0=z?std::min(z[i],2e4f):1.f; for(int b=-2;b<=2;b++)for(int a=-2;a<=2;a++){ int X=x+a,Y=y+b; if(X<0||Y<0||X>=W||Y>=H) continue; size_t j=size_t(Y)*W+X; float q=expf(-(a*a+b*b)*s2); if(z&&(A[i*4+3]>.012f||A[j*4+3]>.012f)){ float e=(std::min(z[j],2e4f)-z0)/z0; q*=expf(-e*e*400.f); } w+=q; for(int c=0;c<4;c++) v[c]+=q*A[j*4+c]; } L[i*3]=v[0]/w;L[i*3+1]=v[1]/w;L[i*3+2]=v[2]/w;T[i]=v[3]/w; }
}
