// hanji.cpp - a small renderer for paper theatre.
// The world is a stack of flat paper sheets in 3D. Every sheet gets a light map (area lights, soft shadows cast through
// the other sheets, light bleeding through thin paper, ambient occlusion); pixels are then sampled through a real lens.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>
using std::vector; using std::max; using std::min;
struct V3{float x,y,z;};
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V3 a){return std::sqrt(dot(a,a));}
static inline float clampf(float x,float a,float b){return x<a?a:(x>b?b:x);}
struct Tex{int c;vector<int> w,h;vector<vector<uint16_t>> m;};
static vector<Tex*> TX;
extern "C" {
struct Sheet{ // keep in step with engine/stage.py
  float o[3],u[3],v[3]; float x0,z0,x1,z1; int alpha,color,ink,grain;
  float rgb[3],inkrgb[3],emi[3],ergb[3]; float glowlo,trans; float gscale,gox,goz,grot,gcon,gbump; float bevel,warp,th,lm; int flags,seed; float gain; float pad;
}; // flags: 1 casts shadow, 2 unlit, 4 additive, 8 no ambient occlusion on it, 16 no fog, 32 no shadow received
struct Light{float p[3],n[3],rgb[3];float r;int type;float cosp;float range;float amb;}; // type 0 area/point, 1 directional (p = direction to light, r = tan(angular radius))
struct Cam{float pos[3],right[3],up[3],fwd[3];float tx,ty,ap,focus;};
struct Cfg{int W,H,smin,smax;float var;float ambf[3],ambt[3];float ao,aor;float fog[3];float fogk,fog0;float bg[3];int frame;float clampv;};
int tex_new(const uint16_t*d,int w,int h,int c,int mips){
  Tex*t=new Tex; t->c=c; t->w.push_back(w); t->h.push_back(h); t->m.emplace_back(d,d+(size_t)w*h*c);
  while(mips&&(w>1||h>1)){int W=max(1,w/2),H=max(1,h/2); vector<uint16_t> q((size_t)W*H*c); const vector<uint16_t>&p=t->m.back();
    for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int k=0;k<c;k++){int x2=min(2*x+1,w-1),y2=min(2*y+1,h-1); q[(y*(size_t)W+x)*c+k]=(uint16_t)((p[(2*y*(size_t)w+2*x)*c+k]+p[(2*y*(size_t)w+x2)*c+k]+p[(y2*(size_t)w+2*x)*c+k]+p[(y2*(size_t)w+x2)*c+k]+2)/4);}
    t->m.push_back(std::move(q)); w=W;h=H; t->w.push_back(w); t->h.push_back(h);}
  for(size_t i=0;i<TX.size();i++) if(!TX[i]){TX[i]=t;return(int)i;} TX.push_back(t); return (int)TX.size()-1;}
void tex_free(int i){ if(i>=0&&i<(int)TX.size()&&TX[i]){delete TX[i];TX[i]=nullptr;} }
int sizeof_sheet(){return sizeof(Sheet);}
}
static const float I16=1.f/65535.f;
// one channel, zero outside
static inline float sA(const Tex&t,float u,float v,int l){ l=min(max(l,0),(int)t.m.size()-1); int w=t.w[l],h=t.h[l]; float x=u*w-.5f,y=(1-v)*h-.5f; int ix=(int)floorf(x),iy=(int)floorf(y); if(ix<-1||iy<-1||ix>=w||iy>=h)return 0; float fx=x-ix,fy=y-iy; const uint16_t*p=t.m[l].data(); int c=t.c;
  auto g=[&](int a,int b)->float{return(a<0||b<0||a>=w||b>=h)?0.f:p[((size_t)b*w+a)*c];}; return((g(ix,iy)*(1-fx)+g(ix+1,iy)*fx)*(1-fy)+(g(ix,iy+1)*(1-fx)+g(ix+1,iy+1)*fx)*fy)*I16;}
static inline float sAt(const Tex&t,float u,float v,float lod){ if(lod<=0)return sA(t,u,v,0); int l=(int)lod; float f=lod-l; return f<.02f?sA(t,u,v,l):sA(t,u,v,l)*(1-f)+sA(t,u,v,l+1)*f;}
template<int C> static inline void sC(const Tex&t,float u,float v,int l,float*o){ l=min(max(l,0),(int)t.m.size()-1); int w=t.w[l],h=t.h[l]; float x=u*w-.5f,y=(1-v)*h-.5f; int ix=(int)floorf(x),iy=(int)floorf(y); float fx=x-ix,fy=y-iy; const uint16_t*p=t.m[l].data(); int a0=min(max(ix,0),w-1),a1=min(max(ix+1,0),w-1),b0=min(max(iy,0),h-1),b1=min(max(iy+1,0),h-1);
  const uint16_t*A=p+((size_t)b0*w+a0)*C,*B=p+((size_t)b0*w+a1)*C,*D=p+((size_t)b1*w+a0)*C,*E=p+((size_t)b1*w+a1)*C; for(int k=0;k<C;k++)o[k]=((A[k]*(1-fx)+B[k]*fx)*(1-fy)+(D[k]*(1-fx)+E[k]*fx)*fy)*I16;}
static inline void sW(const Tex&t,float u,float v,int l,float*o){ l=min(max(l,0),(int)t.m.size()-1); int w=t.w[l],h=t.h[l]; float x=u*w,y=v*h; int ix=(int)floorf(x),iy=(int)floorf(y); float fx=x-ix,fy=y-iy; int a0=ix&(w-1),a1=(ix+1)&(w-1),b0=iy&(h-1),b1=(iy+1)&(h-1); const uint16_t*p=t.m[l].data(); const uint16_t*A=p+((size_t)b0*w+a0)*3,*B=p+((size_t)b0*w+a1)*3,*D=p+((size_t)b1*w+a0)*3,*E=p+((size_t)b1*w+a1)*3; for(int k=0;k<3;k++)o[k]=((A[k]*(1-fx)+B[k]*fx)*(1-fy)+(D[k]*(1-fx)+E[k]*fx)*fy)*I16;}
struct S2{V3 o,n,uu,vv,U,V;float d0,su,sv,iw,ih,ppu;int lw,lh;vector<float> lm;float side;bool flat;int alod,glod,ilod;float cg,sg;float bx0,by0,bx1,by1,depth;};
static inline uint32_t hsh(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static inline float u01(uint32_t x){return(hsh(x)>>8)*(1.f/16777216.f);}
extern "C" int hanji_render(const Sheet*sh,int n,const Light*li,int m,const Cam*cam,const Cfg*cf,float*out,int threads){
  if(threads>0)omp_set_num_threads(threads);
  V3 cp{cam->pos[0],cam->pos[1],cam->pos[2]},cr{cam->right[0],cam->right[1],cam->right[2]},cu{cam->up[0],cam->up[1],cam->up[2]},cfw{cam->fwd[0],cam->fwd[1],cam->fwd[2]}; int W=cf->W,H=cf->H; float pxang=2*cam->tx/W;
  vector<S2> q(n);
  for(int i=0;i<n;i++){const Sheet&s=sh[i];S2&r=q[i]; r.o={s.o[0],s.o[1],s.o[2]};r.U={s.u[0],s.u[1],s.u[2]};r.V={s.v[0],s.v[1],s.v[2]}; r.su=len(r.U);r.sv=len(r.V); V3 c=cross(r.U,r.V); r.n=c*(1.f/max(len(c),1e-9f)); r.uu=r.U*(1.f/(r.su*r.su));r.vv=r.V*(1.f/(r.sv*r.sv)); r.d0=dot(r.o,r.n); r.iw=1.f/(s.x1-s.x0);r.ih=1.f/(s.z1-s.z0);
    r.side=dot(cp-r.o,r.n)>=0?1.f:-1.f; V3 ce=r.o+r.U*((s.x0+s.x1)*.5f)+r.V*((s.z0+s.z1)*.5f); r.depth=dot(ce-cp,cfw); float dd=max(r.depth,.05f); r.flat=fabsf(dot(r.n,cfw))>.9995f;
    const Tex*ta=s.alpha>=0?TX[s.alpha]:nullptr; r.ppu=ta?ta->w[0]*r.iw/r.su:0; float wpx=dd*pxang; r.alod=ta?(int)floorf(log2f(max(r.ppu*wpx,1.f))+.35f):0; const Tex*ti=s.ink>=0?TX[s.ink]:(s.color>=0?TX[s.color]:nullptr); r.ilod=ti?(int)floorf(log2f(max(ti->w[0]*r.iw/r.su*wpx,1.f))+.25f):0; r.glod=s.grain>=0?(int)floorf(log2f(max(2048.f*s.gscale/r.su*wpx,1.f))+.25f):0; r.cg=cosf(s.grot);r.sg=sinf(s.grot);
    r.lw=min(max((int)ceilf((s.x1-s.x0)*r.su*s.lm),2),1400);r.lh=min(max((int)ceilf((s.z1-s.z0)*r.sv*s.lm),2),1400);
    // screen bounds
    r.bx0=r.by0=1e9;r.bx1=r.by1=-1e9;bool beh=false; for(int k=0;k<4;k++){V3 p=r.o+r.U*(k&1?s.x1:s.x0)+r.V*(k&2?s.z1:s.z0)-cp; float t=dot(p,cfw); if(t<.05f){beh=true;break;} float x=(dot(p,cr)/t/cam->tx*.5f+.5f)*W,y=(.5f-dot(p,cu)/t/cam->ty*.5f)*H; float coc=cam->ap*fabsf(cam->focus-t)/(t*cam->focus)/pxang+2.5f+s.th/t/pxang; r.bx0=min(r.bx0,x-coc);r.bx1=max(r.bx1,x+coc);r.by0=min(r.by0,y-coc);r.by1=max(r.by1,y+coc);} if(beh){r.bx0=r.by0=-1e9;r.bx1=r.by1=1e9;}
    if(r.bx1<0||r.by1<0||r.bx0>W||r.by0>H)r.lw=r.lh=0; if(s.flags&2)r.lw=r.lh=0;
    r.lm.assign((size_t)r.lw*r.lh*5,0.f);}
  // ---- light maps
  struct Job{int s,y;}; vector<Job> jobs; vector<vector<vector<int>>> cast(n);
  #pragma omp parallel for schedule(dynamic,4)
  for(int i=0;i<n;i++){ if(!q[i].lw)continue; const Sheet&s=sh[i]; cast[i].resize(m+1); V3 c[5]; for(int k=0;k<4;k++)c[k]=q[i].o+q[i].U*(k&1?s.x1:s.x0)+q[i].V*(k&2?s.z1:s.z0); c[4]=(c[0]+c[3])*.5f; if(s.flags&32)continue;
    for(int l=0;l<=m;l++)for(int j=0;j<n;j++){ if(j==i||!(sh[j].flags&1))continue; const S2&b=q[j]; const Sheet&S=sh[j]; float X0=1e9,X1=-1e9,Z0=1e9,Z1=-1e9;bool any=false,cross_=false; float mr=0;
      for(int k=0;k<5;k++){V3 P=c[k],D; float R; if(l<m){const Light&L=li[l]; if(L.type==0){D=V3{L.p[0],L.p[1],L.p[2]}-P;R=L.r;}else{D=V3{L.p[0],L.p[1],L.p[2]}*50.f;R=L.r*50.f;}} else{D=q[i].n*(q[i].side*cf->aor);R=cf->aor*1.4f;}
        float dn=dot(D,b.n),t0=b.d0-dot(P,b.n); if(fabsf(dn)<1e-6f){cross_=true;continue;} float t=t0/dn; if(t<=.0005f||t>=1){ if(!q[i].flat||!b.flat)cross_=true; continue;} any=true; V3 X=P+D*t-b.o; float x=dot(X,b.uu),z=dot(X,b.vv),e=R*t/min(b.su,b.sv); mr=max(mr,e); X0=min(X0,x);X1=max(X1,x);Z0=min(Z0,z);Z1=max(Z1,z);}
      if(cross_||(any&&X0-mr<=S.x1&&X1+mr>=S.x0&&Z0-mr<=S.z1&&Z1+mr>=S.z0))cast[i][l].push_back(j);} }
  for(int i=0;i<n;i++)for(int y=0;y<q[i].lh;y+=8)jobs.push_back({i,y});
  #pragma omp parallel for schedule(dynamic,1)
  for(size_t jb=0;jb<jobs.size();jb++){ int i=jobs[jb].s; const Sheet&s=sh[i]; S2&r=q[i]; const Tex*ta=s.alpha>=0?TX[s.alpha]:nullptr; float skl=ta?log2f(max(ta->w[0]/(float)r.lw,1.f))+1.f:0; V3 N0=r.n*r.side; V3 uh=r.U*(1/r.su),vh=r.V*(1/r.sv);
    for(int y=jobs[jb].y;y<min(jobs[jb].y+8,r.lh);y++)for(int x=0;x<r.lw;x++){ float fu=(x+.5f)/r.lw,fv=1-(y+.5f)/r.lh; if(ta&&sAt(*ta,fu,fv,skl)<.004f)continue; float lx=s.x0+(s.x1-s.x0)*fu,lz=s.z0+(s.z1-s.z0)*fv; V3 P=r.o+r.U*lx+r.V*lz,N=N0;
      if(s.warp>0){float a=lx*r.su,b=lz*r.sv,sd=s.seed*1.37f; float gx=sinf(a*2.1f+b*1.1f+sd)+.6f*sinf(a*4.7f-b*2.3f+sd*2.1f),gz=sinf(b*1.7f-a*.9f+sd*.7f)+.6f*sinf(b*3.9f+a*3.1f+sd*1.3f); N=N+uh*(gx*s.warp)+vh*(gz*s.warp); N=N*(1/len(N));}
      float E[3]={0,0,0},Dx=0,Dz=0,Dl=0;
      for(int l=0;l<m;l++){const Light&L=li[l]; V3 D; float at; if(L.type==0){D=V3{L.p[0],L.p[1],L.p[2]}-P; float d2=dot(D,D); if(L.range>0&&d2>L.range*L.range)continue; float d=sqrtf(d2); D=D*(1/max(d,1e-5f)); at=1.f/(d2+L.r*L.r*.6f+.01f); if(L.range>0){float w=1-d/L.range;at*=clampf(w*2.f,0,1);} float cn=L.n[0]*L.n[0]+L.n[1]*L.n[1]+L.n[2]*L.n[2]; if(cn>.5f){float c=-(D.x*L.n[0]+D.y*L.n[1]+D.z*L.n[2]); c=(c+L.cosp)/(1+L.cosp); if(c<=0)continue; at*=c;}}
        else{D={L.p[0],L.p[1],L.p[2]};at=1;}
        float c=dot(N,D); float tr=c>=0?(1-s.trans*.5f):s.trans; c=fabsf(c); if(L.amb>0)c=c*(1-L.amb)+L.amb; float f=at*c*tr; if(f<1e-5f)continue; float T[3]={f,f,f};
        for(int j:cast[i][l]){const S2&b=q[j];const Sheet&S=sh[j]; V3 DD=L.type==0?V3{L.p[0],L.p[1],L.p[2]}-P:D*50.f; float dn=dot(DD,b.n); if(fabsf(dn)<1e-7f)continue; float t=(b.d0-dot(P,b.n))/dn; if(t<=.0005f||t>=.999f)continue; V3 X=P+DD*t-b.o; float u=(dot(X,b.uu)-S.x0)*b.iw,v=(dot(X,b.vv)-S.z0)*b.ih; float R=(L.type==0?L.r:L.r*50.f)*t; float a;
          if(S.alpha>=0){a=sAt(*TX[S.alpha],u,v,log2f(max(2*R*b.ppu,1.f)));} else {float eu=max(R*b.iw/b.su,1e-4f),ev=max(R*b.ih/b.sv,1e-4f); a=clampf((min(u,1-u)/eu+1)*.5f,0,1)*clampf((min(v,1-v)/ev+1)*.5f,0,1);}
          if(a<=0)continue; for(int k=0;k<3;k++)T[k]*=1-a*(1-S.trans*.75f*sqrtf(S.rgb[k])); if(T[0]+T[1]+T[2]<1e-6f)break;}
        float w=0; for(int k=0;k<3;k++){float e=T[k]*L.rgb[k];E[k]+=e;w+=e;} Dx+=w*dot(D,uh);Dz+=w*dot(D,vh);Dl+=w;}
      float oc=1; if(cf->ao>0&&!(s.flags&8))for(int j:cast[i][m]){const S2&b=q[j];const Sheet&S=sh[j]; float dn=dot(N0,b.n); if(fabsf(dn)<1e-6f)continue; float t=(b.d0-dot(P,b.n))/dn; if(t<=.0004f||t>=cf->aor)continue; V3 X=P+N0*t-b.o; float u=(dot(X,b.uu)-S.x0)*b.iw,v=(dot(X,b.vv)-S.z0)*b.ih,R=t*1.4f+.004f; float a; if(S.alpha>=0)a=sAt(*TX[S.alpha],u,v,log2f(max(2*R*b.ppu,1.f)));else{float eu=max(R*b.iw/b.su,1e-4f),ev=max(R*b.ih/b.sv,1e-4f);a=clampf((min(u,1-u)/eu+1)*.5f,0,1)*clampf((min(v,1-v)/ev+1)*.5f,0,1);} oc*=1-a*cf->ao*(1-t/cf->aor)*(1-.5f*S.trans);}
      float up=N.z*.5f+.5f; float w=0; for(int k=0;k<3;k++){float e=(cf->ambf[k]+cf->ambt[k]*up)*oc;E[k]+=e;w+=e;} Dz+=w*.25f;Dl+=w;
      float*o=&r.lm[((size_t)y*r.lw+x)*5]; o[0]=E[0];o[1]=E[1];o[2]=E[2]; float id=1/max(Dl,1e-6f); o[3]=Dx*id;o[4]=Dz*id; } }
  // fill texels just outside the paper so the edges do not darken
  #pragma omp parallel for schedule(dynamic,2)
  for(int i=0;i<n;i++){S2&r=q[i]; if(!r.lw)continue; for(int it=0;it<2;it++){vector<float> c=r.lm; for(int y=0;y<r.lh;y++)for(int x=0;x<r.lw;x++){float*o=&r.lm[((size_t)y*r.lw+x)*5]; if(c[((size_t)y*r.lw+x)*5]+c[((size_t)y*r.lw+x)*5+2]>0)continue; float a[5]={0,0,0,0,0};int k=0; for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=r.lw||Y>=r.lh)continue;const float*p=&c[((size_t)Y*r.lw+X)*5];if(p[0]+p[2]>0){for(int e=0;e<5;e++)a[e]+=p[e];k++;}} if(k)for(int e=0;e<5;e++)o[e]=a[e]/k;}}}
  // ---- pixels
  const int TS=32; int tx=(W+TS-1)/TS,ty=(H+TS-1)/TS; vector<int> ord(n); for(int i=0;i<n;i++)ord[i]=i; std::sort(ord.begin(),ord.end(),[&](int a,int b){return q[a].depth<q[b].depth;});
  #pragma omp parallel for schedule(dynamic,2) collapse(2)
  for(int tj=0;tj<ty;tj++)for(int ti=0;ti<tx;ti++){ int x0=ti*TS,y0=tj*TS,x1=min(W,x0+TS),y1=min(H,y0+TS); vector<int> L; L.reserve(64); for(int i:ord){const S2&r=q[i]; if(r.bx1>=x0&&r.bx0<=x1&&r.by1>=y0&&r.by0<=y1)L.push_back(i);}
    struct Hit{float t,x,z,a;int s,e;}; Hit hb[96];
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){ uint32_t sd=hsh((uint32_t)(y*W+x)*9781u+(uint32_t)cf->frame*26699u); float r1=u01(sd),r2=u01(sd+1),r3=u01(sd+2),r4=u01(sd+3); float ac[3]={0,0,0},a2=0,al=0;int ns=0;
      for(int si=0;si<cf->smax;si++){ float a=r1+si*.7548776662f,b=r2+si*.5698402909f,c=r3+si*.8191725134f,d=r4+si*.6710436067f; a-=floorf(a);b-=floorf(b);c-=floorf(c);d-=floorf(d);
        float jx=a<.5f?sqrtf(2*a)-1:1-sqrtf(2-2*a),jy=b<.5f?sqrtf(2*b)-1:1-sqrtf(2-2*b); float sx=((x+.5f+jx*.8f)/W*2-1)*cam->tx,sy=(1-(y+.5f+jy*.8f)/H*2)*cam->ty; V3 D=cfw+cr*sx+cu*sy,O=cp; if(cam->ap>0){float rr=sqrtf(c)*cam->ap,th=6.2831853f*d; V3 F=cp+D*cam->focus; O=cp+cr*(rr*cosf(th))+cu*(rr*sinf(th)); D=(F-O)*(1/cam->focus);}
        int nh=0; float tO=1e9f;
        for(int i:L){const S2&r=q[i];const Sheet&s=sh[i]; float dn=dot(D,r.n); if(fabsf(dn)<1e-7f)continue; float t=(r.d0-dot(O,r.n))/dn; if(t<.05f||t>=tO)continue; V3 X=O+D*t-r.o; float lx=dot(X,r.uu),lz=dot(X,r.vv); float u=(lx-s.x0)*r.iw,v=(lz-s.z0)*r.ih; float al_=0; if(u>=0&&u<=1&&v>=0&&v<=1)al_=s.alpha>=0?sA(*TX[s.alpha],u,v,r.alod):1.f; int e=0;
          if(al_<.5f&&s.th>0&&!(s.flags&4)){ // cut edge: look for the body of the sheet just behind the face
            for(int k=1;k<=2;k++){float tt=(r.d0-r.side*s.th*k*.5f-dot(O,r.n))/dn; if(tt<=0||tt>=tO)continue; V3 Y=O+D*tt-r.o; float uu=(dot(Y,r.uu)-s.x0)*r.iw,vv=(dot(Y,r.vv)-s.z0)*r.ih; if(uu<0||uu>1||vv<0||vv>1)continue; float a3=s.alpha>=0?sA(*TX[s.alpha],uu,vv,r.alod):1.f; if(a3>al_+.25f&&nh<90){ if(al_>.004f)hb[nh++]={t,lx,lz,al_,i,0}; al_=a3;t=tt;lx=uu/r.iw+s.x0;lz=vv/r.ih+s.z0;e=1;break;}}}
          if(al_<.004f)continue; if(nh<95)hb[nh++]={t,lx,lz,al_,i,e}; if(al_>.995f&&!(s.flags&4)&&t<tO)tO=t; }
        if(nh>1)std::sort(hb,hb+nh,[](const Hit&a,const Hit&b){return a.t<b.t;});
        float T=1,C[3]={0,0,0};
        for(int h=0;h<nh&&T>.004f;h++){const Hit&k=hb[h];const Sheet&s=sh[k.s];const S2&r=q[k.s]; float u=(k.x-s.x0)*r.iw,v=(k.z-s.z0)*r.ih; float col[3]={s.rgb[0],s.rgb[1],s.rgb[2]}; if(k.e){col[0]=s.ergb[0];col[1]=s.ergb[1];col[2]=s.ergb[2];} float gv=1,nx=0,nz=0;
          if(s.color>=0&&!k.e){float o[4]; const Tex&t=*TX[s.color]; if(t.c==4)sC<4>(t,u,v,r.ilod,o);else sC<3>(t,u,v,r.ilod,o); for(int e=0;e<3;e++)col[e]*=o[e]*o[e];}
          if(s.grain>=0){float o[3]; float gx=k.x*r.su*s.gscale,gz=k.z*r.sv*s.gscale; sW(*TX[s.grain],gx*r.cg-gz*r.sg+s.gox,gx*r.sg+gz*r.cg+s.goz,r.glod,o); gv=1+s.gcon*(o[0]-.5f)*4; nx=(o[1]-.5f)*2*s.gbump;nz=(o[2]-.5f)*2*s.gbump;}
          if(s.bevel>0&&s.alpha>=0&&TX[s.alpha]->c==3&&!k.e){float o[3]; sC<3>(*TX[s.alpha],u,v,r.alod,o); nx+=(o[1]-.5f)*2*s.bevel;nz+=(o[2]-.5f)*2*s.bevel;}
          float ink=0; if(s.ink>=0&&!k.e){ink=sA(*TX[s.ink],u,v,r.ilod); for(int e=0;e<3;e++)col[e]=col[e]*(1-ink)+s.inkrgb[e]*ink;}
          float R[3]; if(s.flags&2){for(int e=0;e<3;e++)R[e]=col[e]*gv*s.gain;}
          else{ float X=u*r.lw-.5f,Y=(1-v)*r.lh-.5f; int ix=(int)floorf(X),iy=(int)floorf(Y); float fx=X-ix,fy=Y-iy; int a0=min(max(ix,0),r.lw-1),a1=min(max(ix+1,0),r.lw-1),b0=min(max(iy,0),r.lh-1),b1=min(max(iy+1,0),r.lh-1); const float*p=r.lm.data(),*A=p+((size_t)b0*r.lw+a0)*5,*B=p+((size_t)b0*r.lw+a1)*5,*F=p+((size_t)b1*r.lw+a0)*5,*G=p+((size_t)b1*r.lw+a1)*5; float e5[5]; for(int e=0;e<5;e++)e5[e]=(A[e]*(1-fx)+B[e]*fx)*(1-fy)+(F[e]*(1-fx)+G[e]*fx)*fy; float sf=clampf(1+(nx*e5[3]+nz*e5[4])*2.2f,.15f,2.4f); for(int e=0;e<3;e++)R[e]=col[e]*gv*e5[e]*sf*s.gain; }
          if(s.emi[0]+s.emi[1]+s.emi[2]>0){float dx=(u-.5f)*2,dz=(v-.5f)*2; float g=s.glowlo+(1-s.glowlo)*expf(-(dx*dx+dz*dz)*.9f); g*=(1-ink*.985f)*(.72f+.28f*gv)*(.4f+.6f*gv); for(int e=0;e<3;e++)R[e]+=s.emi[e]*g;}
          if(cf->fogk>0&&!(s.flags&16)){float f=1-expf(-cf->fogk*max(0.f,k.t-cf->fog0)); for(int e=0;e<3;e++)R[e]=R[e]*(1-f)+cf->fog[e]*f;}
          for(int e=0;e<3;e++)C[e]+=T*k.a*R[e]; if(!(s.flags&4))T*=1-k.a; }
        for(int e=0;e<3;e++){C[e]+=T*cf->bg[e]; C[e]=min(C[e],cf->clampv); ac[e]+=C[e];} float lu=C[0]*.3f+C[1]*.6f+C[2]*.1f; lu=lu/(1+lu); al+=lu;a2+=lu*lu; ns++; if(ns==cf->smin){float me=al/ns,va=a2/ns-me*me; if(va<cf->var*(me+.02f))break;} }
      float*o=out+((size_t)y*W+x)*3; float in=1.f/ns; o[0]=ac[0]*in;o[1]=ac[1]*in;o[2]=ac[2]*in; } }
  return 0; }
