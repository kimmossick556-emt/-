// hanji.cpp - a small renderer for paper theatre.
// The world is a stack of flat paper sheets in 3D. Every sheet gets a light map (area lights, soft shadows cast through
// the other sheets, light bleeding through thin paper, ambient occlusion); pixels are then sampled through a real lens.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <unordered_map>
using std::vector; using std::max; using std::min;
struct V3{float x,y,z;};
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V3 a){return std::sqrt(dot(a,a));}
static inline float clampf(float x,float a,float b){return x<a?a:(x>b?b:x);}
struct Tex{int c;vector<int> w,h;vector<vector<uint16_t>> m;uint64_t uid;};
static vector<Tex*> TX; static uint64_t TXN=1;
// light already worked out for sheets, lights and casters that have not moved since an earlier frame
struct LBuf{vector<float> v;bool zero=false;int last=0;vector<uint64_t> bk;}; typedef std::shared_ptr<LBuf> LP; static std::unordered_map<uint64_t,LP> LC,FC,BC; static int LCF=0; // slots, finished maps, latest slot for a sheet+light pair
static inline uint64_t mx(uint64_t h,uint64_t k){k*=0xff51afd7ed558ccdull;k^=k>>32;h^=k;h=(h<<27|h>>37)*0x9ddfea08eb382d69ull+0x52dce729;return h^(h>>29);}
static inline uint64_t hf(uint64_t h,const float*p,int n){for(int i=0;i<n;i++){float f=p[i]==0?0.f:p[i];uint32_t b;memcpy(&b,&f,4);h=mx(h,b+1ull);}return h;}
extern "C" {
struct Sheet{ // keep in step with engine/stage.py
  float o[3],u[3],v[3]; float x0,z0,x1,z1; int alpha,color,ink,grain;
  float rgb[3],inkrgb[3],emi[3],ergb[3]; float glowlo,trans; float gscale,gox,goz,grot,gcon,gbump; float bevel,warp,th,lm; int flags,seed; float gain; float pad; float front;
}; // flags: 1 casts shadow, 2 unlit, 4 additive, 8 no ambient occlusion on it, 16 no fog, 32 no shadow received, 64 puppet (its shadows live in their own layer), 128 no lens blur; pad = reach of its shadow, 0 = no limit; front = is seen as if it stood this much nearer to us (place, size and sharpness stay; it is only covered and shaded by sheets that are brought to the front too)
struct Light{float p[3],n[3],rgb[3];float r;int type;float cosp;float range;float amb;}; // type 0 area/point, 1 directional (p = direction to light, r = tan(angular radius))
struct Cam{float pos[3],right[3],up[3],fwd[3];float tx,ty,ap,focus;};
struct Cfg{int W,H,smin,smax;float var;float ambf[3],ambt[3];float ao,aor;float fog[3];float fogk,fog0;float bg[3];int frame;float clampv;};
int tex_new(const uint16_t*d,int w,int h,int c,int mips){
  Tex*t=new Tex; t->uid=TXN++; t->c=c; t->w.push_back(w); t->h.push_back(h); t->m.emplace_back(d,d+(size_t)w*h*c);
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
struct S2{V3 o,n,uu,vv,U,V;float d0,su,sv,iw,ih,ppu;int lw,lh;LP lb;const float*lm;float side;bool flat;int alod,glod,ilod;float cg,sg;float bx0,by0,bx1,by1,depth;};
static inline uint32_t hsh(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static inline float u01(uint32_t x){return(hsh(x)>>8)*(1.f/16777216.f);}
extern "C" void hanji_forget(){LC.clear();FC.clear();BC.clear();}
extern "C" int hanji_render(const Sheet*sh,int n,const Light*li,int m,const Cam*cam,const Cfg*cf,float*out,int threads){
  if(threads>0)omp_set_num_threads(threads);
  static const bool prof=getenv("HANJI_PROF")!=nullptr; double T0=omp_get_wtime(),T1,T2,T3;
  V3 cp{cam->pos[0],cam->pos[1],cam->pos[2]},cr{cam->right[0],cam->right[1],cam->right[2]},cu{cam->up[0],cam->up[1],cam->up[2]},cfw{cam->fwd[0],cam->fwd[1],cam->fwd[2]}; int W=cf->W,H=cf->H; float pxang=2*cam->tx/W;
  vector<S2> q(n);
  for(int i=0;i<n;i++){const Sheet&s=sh[i];S2&r=q[i]; r.o={s.o[0],s.o[1],s.o[2]};r.U={s.u[0],s.u[1],s.u[2]};r.V={s.v[0],s.v[1],s.v[2]}; r.su=len(r.U);r.sv=len(r.V); V3 c=cross(r.U,r.V); r.n=c*(1.f/max(len(c),1e-9f)); r.uu=r.U*(1.f/(r.su*r.su));r.vv=r.V*(1.f/(r.sv*r.sv)); r.d0=dot(r.o,r.n); r.iw=1.f/(s.x1-s.x0);r.ih=1.f/(s.z1-s.z0);
    r.side=dot(cp-r.o,r.n)>=0?1.f:-1.f; V3 ce=r.o+r.U*((s.x0+s.x1)*.5f)+r.V*((s.z0+s.z1)*.5f); r.depth=dot(ce-cp,cfw); float dd=max(r.depth,.05f); r.flat=fabsf(dot(r.n,cfw))>.9995f;
    const Tex*ta=s.alpha>=0?TX[s.alpha]:nullptr; r.ppu=ta?ta->w[0]*r.iw/r.su:0; float wpx=dd*pxang; r.alod=ta?(int)floorf(log2f(max(r.ppu*wpx,1.f))+.35f):0; const Tex*ti=s.ink>=0?TX[s.ink]:(s.color>=0?TX[s.color]:nullptr); r.ilod=ti?(int)floorf(log2f(max(ti->w[0]*r.iw/r.su*wpx,1.f))+.25f):0; r.glod=s.grain>=0?(int)floorf(log2f(max(2048.f*s.gscale/r.su*wpx,1.f))+.25f):0; r.cg=cosf(s.grot);r.sg=sinf(s.grot);
    r.lw=min(max((int)ceilf((s.x1-s.x0)*r.su*s.lm),2),1400);r.lh=min(max((int)ceilf((s.z1-s.z0)*r.sv*s.lm),2),1400);
    // screen bounds
    r.bx0=r.by0=1e9;r.bx1=r.by1=-1e9;bool beh=false; for(int k=0;k<4;k++){V3 p=r.o+r.U*(k&1?s.x1:s.x0)+r.V*(k&2?s.z1:s.z0)-cp; float t=dot(p,cfw); if(t<.05f){beh=true;break;} float x=(dot(p,cr)/t/cam->tx*.5f+.5f)*W,y=(.5f-dot(p,cu)/t/cam->ty*.5f)*H; float coc=cam->ap*fabsf(cam->focus-t)/(t*cam->focus)/pxang+2.5f+s.th/t/pxang; r.bx0=min(r.bx0,x-coc);r.bx1=max(r.bx1,x+coc);r.by0=min(r.by0,y-coc);r.by1=max(r.by1,y+coc);} if(beh){r.bx0=r.by0=-1e9;r.bx1=r.by1=1e9;}
    if(r.bx1<0||r.by1<0||r.bx0>W||r.by0>H)r.lw=r.lh=0; if(s.flags&2)r.lw=r.lh=0;
    r.lm=nullptr;}
  // ---- light maps. Shadows are kept in two layers: from the set (flag 64 not set) and from the puppets (flag 64),
  // so a puppet that moves never makes us work out the shadows of the set again.
  struct Hx{static inline bool near(const Sheet&S,float dist){return S.pad<=0||dist<S.pad;}};
  auto fade=[](const Sheet&S,float dist){return S.pad<=0?1.f:clampf(2-2*dist/S.pad,0,1);}; // small details only shade what is right behind them
  auto lvec=[&](int l,V3 P,V3 N0,float&R){ if(l==m){R=cf->aor*1.4f+.004f;return N0*cf->aor;} const Light&L=li[l]; if(L.type==0){R=L.r;return V3{L.p[0],L.p[1],L.p[2]}-P;} R=L.r*50.f; return V3{L.p[0],L.p[1],L.p[2]}*50.f; };
  // can sheet j throw a shadow on the patch with these 5 points for light l?
  auto hits=[&](int i,int j,int l,const V3*c,float pad){ const S2&r=q[i],&b=q[j];const Sheet&S=sh[j]; V3 N0=r.n*r.side; float x0=1e9,x1=-1e9,z0=1e9,z1=-1e9,mr=0,mind=1e9;bool any=false,cr_=false;
    for(int k=0;k<5;k++){float R; V3 P=c[k],D=lvec(l,P,N0,R); float dn=dot(D,b.n),t0=b.d0-dot(P,b.n); if(fabsf(dn)<1e-6f){cr_=true;continue;} float t=t0/dn; if(t<=.0003f||t>=1){if(!r.flat||!b.flat)cr_=true;continue;} any=true; mind=min(mind,t*len(D)); V3 X=P+D*t-b.o; float x=dot(X,b.uu),z=dot(X,b.vv); mr=max(mr,R*t/min(b.su,b.sv)); x0=min(x0,x);x1=max(x1,x);z0=min(z0,z);z1=max(z1,z);}
    if(!cr_&&(!any||(S.pad>0&&mind>S.pad)))return false; mr=mr*pad+.01f; return cr_||(x0-mr<=S.x1&&x1+mr>=S.x0&&z0-mr<=S.z1&&z1+mr>=S.z0); };
  auto cover=[&](int j,V3 P,V3 DD,float RR,float&t){ const S2&b=q[j];const Sheet&S=sh[j]; float dn=dot(DD,b.n); if(fabsf(dn)<1e-7f)return 0.f; t=(b.d0-dot(P,b.n))/dn; if(t<=.0005f||t>=.999f)return 0.f; V3 X=P+DD*t-b.o; float u=(dot(X,b.uu)-S.x0)*b.iw,v=(dot(X,b.vv)-S.z0)*b.ih,R=RR*t+.0005f,a; if(S.alpha>=0)a=sAt(*TX[S.alpha],u,v,log2f(max(2*R*b.ppu,1.f))); else {float eu=max(R*b.iw/b.su,1e-4f),ev=max(R*b.ih/b.sv,1e-4f);a=clampf((min(u,1-u)/eu+1)*.5f,0,1)*clampf((min(v,1-v)/ev+1)*.5f,0,1);} return a>0&&S.pad>0?a*fade(S,t*len(DD)):a; };
  T1=omp_get_wtime(); LCF++; vector<vector<vector<int>>> cast(n); // [sheet][2*light+layer]
  #pragma omp parallel for schedule(dynamic,2)
  for(int i=0;i<n;i++){ if(!q[i].lw)continue; const Sheet&s=sh[i]; cast[i].resize(2*(m+1)); if(s.flags&32)continue; V3 c[5]; for(int k=0;k<4;k++)c[k]=q[i].o+q[i].U*(k&1?s.x1:s.x0)+q[i].V*(k&2?s.z1:s.z0); c[4]=(c[0]+c[3])*.5f;
    for(int l=0;l<=m;l++){ if(l<m&&li[l].rgb[0]+li[l].rgb[1]+li[l].rgb[2]<=0)continue; for(int j=0;j<n;j++)if(j!=i&&(sh[j].flags&1)&&!(s.front>0&&sh[j].front<=0)&&hits(i,j,l,c,2.1f))cast[i][2*l+((sh[j].flags&64)?1:0)].push_back(j);} }
  vector<uint64_t> G(n),LH(m); for(int i=0;i<n;i++){const Sheet&s=sh[i]; uint64_t h=hf(17,s.o,9); h=hf(h,&s.x0,4); h=mx(h,s.alpha>=0?TX[s.alpha]->uid:0); h=hf(h,&s.trans,1); h=hf(h,&s.pad,1); if(s.trans>0)h=hf(h,s.rgb,3); G[i]=h;}
  for(int l=0;l<m;l++){const Light&L=li[l]; float f[11]={L.p[0],L.p[1],L.p[2],L.n[0],L.n[1],L.n[2],L.r,(float)L.type,L.cosp,L.range,L.amb}; LH[l]=hf(91,f,11);}
  struct Slot{int s,l,ly;uint64_t base;LP b,prev;}; vector<Slot> todo; vector<vector<LP>> sl(n); vector<uint64_t> fk(n,0); const int BS=24; auto nb=[&](const S2&r){return (size_t)((r.lw+BS-1)/BS)*((r.lh+BS-1)/BS);};
  { vector<vector<uint64_t>> K(n),Bk(n);
    #pragma omp parallel for schedule(dynamic,4)
    for(int i=0;i<n;i++){ if(!q[i].lw)continue; const Sheet&s=sh[i]; uint64_t R=G[i]; R=hf(R,&s.warp,1); R=mx(R,(uint64_t)s.seed*(s.warp>0)+7); R=mx(R,((uint64_t)q[i].lw<<32)|q[i].lh); R=mx(R,(q[i].side>0?2:1)+((uint64_t)(s.flags&40)<<8)); K[i].assign(2*(m+1),0); Bk[i].assign(2*(m+1),0); uint64_t F=R;
      for(int l=0;l<=m;l++)for(int y=0;y<2;y++){ uint64_t h; if(l<m){const Light&L=li[l]; if(L.rgb[0]+L.rgb[1]+L.rgb[2]<=0)continue; h=mx(R,LH[l]);} else {float f[2]={cf->ao,cf->aor}; h=hf(R,f,2);} const vector<int>&cc=cast[i][2*l+y]; if(y&&cc.empty())continue; h=mx(h,y+3); Bk[i][2*l+y]=h; for(int j:cc)h=mx(h,G[j]); K[i][2*l+y]=h?h:1; F=mx(F,h); if(l<m&&!y)F=hf(F,li[l].rgb,3); }
      F=hf(F,cf->ambf,3);F=hf(F,cf->ambt,3); fk[i]=F; }
    for(int i=0;i<n;i++){ if(!q[i].lw)continue; auto it=FC.find(fk[i]); bool have=it!=FC.end(); if(have){it->second->last=LCF;q[i].lb=it->second; for(uint64_t k:K[i])if(k){auto e=LC.find(k);if(e!=LC.end())e->second->last=LCF;} for(uint64_t k:Bk[i])if(k){auto e=BC.find(k);if(e!=BC.end())e->second->last=LCF;} continue;}
      sl[i].assign(2*(m+1),nullptr); for(int k=0;k<2*(m+1);k++){uint64_t h=K[i][k]; if(!h)continue; auto e=LC.find(h); if(e!=LC.end()){e->second->last=LCF;sl[i][k]=e->second;} else{LP b=std::make_shared<LBuf>();b->last=LCF;LC[h]=b;sl[i][k]=b; auto pv=BC.find(Bk[i][k]); LP old=pv!=BC.end()?pv->second:nullptr; BC[Bk[i][k]]=b; todo.push_back({i,k/2,k%2,Bk[i][k],b,(old&&!old->zero)?old:nullptr});}} } }
  // which of the new slots can receive anything at all
  #pragma omp parallel for schedule(dynamic,8)
  for(size_t k=0;k<todo.size();k++){ Slot&t=todo[k]; const S2&r=q[t.s];const Sheet&s=sh[t.s]; size_t N=(size_t)r.lw*r.lh; if(t.l==m){ if(cast[t.s][2*m+t.ly].empty()||cf->ao<=0||(s.flags&8))t.b->zero=true; else {t.b->v.assign(N,1.f);t.b->bk.assign(nb(r),0);} continue; }
    const Light&L=li[t.l]; bool z=false; if(L.type==0){ V3 lp{L.p[0],L.p[1],L.p[2]}; if(L.range>0){V3 d=lp-r.o; float x=clampf(dot(d,r.uu),s.x0,s.x1),zz=clampf(dot(d,r.vv),s.z0,s.z1); V3 e=lp-(r.o+r.U*x+r.V*zz); if(dot(e,e)>L.range*L.range)z=true;}
      if(!z&&L.n[0]*L.n[0]+L.n[1]*L.n[1]+L.n[2]*L.n[2]>.5f){ // behind a one-sided lamp?
        float best=-1e9; for(int c=0;c<4;c++){V3 P=r.o+r.U*(c&1?s.x1:s.x0)+r.V*(c&2?s.z1:s.z0)-lp; best=max(best,P.x*L.n[0]+P.y*L.n[1]+P.z*L.n[2]);} if(best<=0&&L.cosp<=0)z=true;} }
    if(!z&&s.trans<=0&&s.warp<=0&&L.amb<=0){ V3 N=r.n*r.side; if(L.type==1)z=dot(N,V3{L.p[0],L.p[1],L.p[2]})<=0; else z=dot(N,V3{L.p[0],L.p[1],L.p[2]}-r.o)<=0; }
    if(z){t.b->zero=true;continue;} if(t.ly)t.b->v.assign(N*3,1.f); else t.b->v.assign(N*5,0.f); t.b->bk.assign(nb(r),0); }
  struct Job{int k,x,y;}; vector<Job> jobs; for(size_t k=0;k<todo.size();k++)if(!todo[k].b->zero){const S2&r=q[todo[k].s]; for(int y=0;y<r.lh;y+=BS)for(int x=0;x<r.lw;x+=BS)jobs.push_back({(int)k,x,y});}
  double Ta=omp_get_wtime(); long reused=0,texd=0;
  #pragma omp parallel for schedule(dynamic,8) reduction(+:reused,texd)
  for(size_t jb=0;jb<jobs.size();jb++){ const Slot&S_=todo[jobs[jb].k]; int i=S_.s,l=S_.l; const Sheet&s=sh[i]; const S2&r=q[i]; const Tex*ta=s.alpha>=0?TX[s.alpha]:nullptr; float skl=ta?log2f(max(ta->w[0]/(float)r.lw,1.f))+1.f:0; V3 N0=r.n*r.side; V3 uh=r.U*(1/r.su),vh=r.V*(1/r.sv); int ch=l==m?1:(S_.ly?3:5);
    int X0=jobs[jb].x,Y0=jobs[jb].y,X1=min(X0+BS,r.lw),Y1=min(Y0+BS,r.lh); auto pos=[&](float x,float y){return r.o+r.U*(s.x0+(s.x1-s.x0)*(x/r.lw))+r.V*(s.z0+(s.z1-s.z0)*(1-y/r.lh));};
    vector<int> cs; { V3 c[5]={pos(X0,Y0),pos(X1,Y0),pos(X0,Y1),pos(X1,Y1),pos((X0+X1)*.5f,(Y0+Y1)*.5f)}; for(int j:cast[i][2*l+S_.ly])if(hits(i,j,l,c,2.1f))cs.push_back(j); }
    float*B=S_.b->v.data(); uint64_t bh=S_.base; for(int j:cs)bh=mx(bh,G[j]); size_t bi=(size_t)(Y0/BS)*((r.lw+BS-1)/BS)+X0/BS; S_.b->bk[bi]=bh; if(cs.empty()&&(l==m||S_.ly))continue;
    if(S_.prev&&S_.prev->bk.size()==S_.b->bk.size()&&S_.prev->bk[bi]==bh){ const float*A=S_.prev->v.data(); for(int y=Y0;y<Y1;y++)memcpy(B+((size_t)y*r.lw+X0)*ch,A+((size_t)y*r.lw+X0)*ch,(X1-X0)*ch*4); reused++; continue; }
    texd+=(long)cs.size()*(X1-X0)*(Y1-Y0);
    for(int y=Y0;y<Y1;y++)for(int x=X0;x<X1;x++){ float fu=(x+.5f)/r.lw,fv=1-(y+.5f)/r.lh; if(ta&&sAt(*ta,fu,fv,skl)<.004f)continue; float lx=s.x0+(s.x1-s.x0)*fu,lz=s.z0+(s.z1-s.z0)*fv; V3 P=r.o+r.U*lx+r.V*lz,N=N0; float t;
      if(l==m){ float oc=1; V3 DD=N0*cf->aor; for(int j:cs){float a=cover(j,P,DD,cf->aor*1.4f,t); if(a>0)oc*=1-a*cf->ao*(1-t)*(1-.5f*sh[j].trans);} B[(size_t)y*r.lw+x]=oc; continue; }
      const Light&L=li[l]; float RR; V3 DD=lvec(l,P,N0,RR); float T[3]={1,1,1},f=1; V3 D=DD;
      if(!S_.ly){ if(s.warp>0){float a=lx*r.su,b=lz*r.sv,sd=s.seed*1.37f; float gx=sinf(a*2.1f+b*1.1f+sd)+.6f*sinf(a*4.7f-b*2.3f+sd*2.1f),gz=sinf(b*1.7f-a*.9f+sd*.7f)+.6f*sinf(b*3.9f+a*3.1f+sd*1.3f); N=N+uh*(gx*s.warp)+vh*(gz*s.warp); N=N*(1/len(N));}
        float at; if(L.type==0){float d2=dot(DD,DD); if(L.range>0&&d2>L.range*L.range)continue; float d=sqrtf(d2); D=DD*(1/max(d,1e-5f)); at=1.f/(d2+L.r*L.r*.6f+.01f); if(L.range>0){float w=1-d/L.range;at*=clampf(w*2.f,0,1);} float cn=L.n[0]*L.n[0]+L.n[1]*L.n[1]+L.n[2]*L.n[2]; if(cn>.5f){float c=-(D.x*L.n[0]+D.y*L.n[1]+D.z*L.n[2]); c=(c+L.cosp)/(1+L.cosp); if(c<=0)continue; at*=c;}}
        else{D={L.p[0],L.p[1],L.p[2]};at=1;}
        float c=dot(N,D); float tr=c>=0?(1-s.trans*.5f):s.trans; c=fabsf(c); if(L.amb>0)c=c*(1-L.amb)+L.amb; f=at*c*tr; if(f<1e-5f)continue; T[0]=T[1]=T[2]=f; }
      for(int j:cs){float a=cover(j,P,DD,RR,t); if(a<=0)continue; const Sheet&S=sh[j]; for(int k=0;k<3;k++)T[k]*=1-a*(1-S.trans*.75f*sqrtf(S.rgb[k])); if(T[0]+T[1]+T[2]<1e-6f)break;}
      float*o=B+((size_t)y*r.lw+x)*ch; o[0]=T[0];o[1]=T[1];o[2]=T[2]; if(!S_.ly){o[3]=dot(D,uh);o[4]=dot(D,vh);} } }
  double Tb=omp_get_wtime();
  // add the lights up, then fill the texels just outside the paper so the edges do not darken
  #pragma omp parallel for schedule(dynamic,2)
  for(int i=0;i<n;i++){ S2&r=q[i]; if(!r.lw)continue; if(!r.lb){ const Sheet&s=sh[i]; LP b=std::make_shared<LBuf>(); b->last=LCF; size_t N=(size_t)r.lw*r.lh; vector<float> A(N*6,0.f); const Tex*ta=s.alpha>=0?TX[s.alpha]:nullptr; float skl=ta?log2f(max(ta->w[0]/(float)r.lw,1.f))+1.f:0;
      for(int l=0;l<m;l++){ const LP&p=sl[i][2*l]; if(!p||p->zero)continue; const LP&d=sl[i][2*l+1]; const float*B=p->v.data(),*c=li[l].rgb,*M=(d&&!d->zero)?d->v.data():nullptr; for(size_t t=0;t<N;t++){const float*x=B+t*5; float a=x[0]*c[0],e=x[1]*c[1],g=x[2]*c[2]; if(M){const float*k=M+t*3;a*=k[0];e*=k[1];g*=k[2];} float w=a+e+g; float*y=&A[t*6]; y[0]+=a;y[1]+=e;y[2]+=g;y[3]+=w*x[3];y[4]+=w*x[4];y[5]+=w;} }
      auto ptr=[&](int k)->const float*{const LP&p=sl[i][k];return (p&&!p->zero)?p->v.data():nullptr;}; const float*O=ptr(2*m),*O2=ptr(2*m+1); V3 N0=r.n*r.side; float up=N0.z*.5f+.5f; vector<float>&v=b->v; v.assign(N*5,0.f); for(int y=0;y<r.lh;y++)for(int x=0;x<r.lw;x++){ if(ta&&sAt(*ta,(x+.5f)/r.lw,1-(y+.5f)/r.lh,skl)<.004f)continue; size_t t=(size_t)y*r.lw+x; const float*p=&A[t*6]; float oc=(O?O[t]:1)*(O2?O2[t]:1),w=0,E[3]; for(int k=0;k<3;k++){float e=(cf->ambf[k]+cf->ambt[k]*up)*oc;E[k]=p[k]+e;w+=e;} float id=1/max(p[5]+w,1e-6f); float*o=&v[t*5]; o[0]=E[0];o[1]=E[1];o[2]=E[2];o[3]=p[3]*id;o[4]=(p[4]+w*.25f)*id; }
      if(ta)for(int it=0;it<2;it++){vector<float> c=v; for(int y=0;y<r.lh;y++)for(int x=0;x<r.lw;x++){float*o=&v[((size_t)y*r.lw+x)*5]; if(o[0]+o[2]>0)continue; float a[5]={0,0,0,0,0};int k=0; for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int X=x+dx,Y=y+dy;if(X<0||Y<0||X>=r.lw||Y>=r.lh)continue;const float*p=&c[((size_t)Y*r.lw+X)*5];if(p[0]+p[2]>0){for(int e=0;e<5;e++)a[e]+=p[e];k++;}} if(k)for(int e=0;e<5;e++)o[e]=a[e]/k;}}
      r.lb=b; } r.lm=r.lb->v.data(); }
  for(int i=0;i<n;i++)if(q[i].lw)FC[fk[i]]=q[i].lb;
  for(auto*M:{&LC,&FC,&BC})for(auto it=M->begin();it!=M->end();){if(it->second->last<LCF-1)it=M->erase(it);else++it;}
  if(prof)fprintf(stderr,"lists+keys %.2f blocks %.2f (%zu, reused %ld, caster-texels %.0fM) sum %.2f | ",Ta-T1,Tb-Ta,jobs.size(),reused,texd*1e-6,omp_get_wtime()-Tb);
  T2=omp_get_wtime();
  // ---- pixels
  const int TS=32; int tx=(W+TS-1)/TS,ty=(H+TS-1)/TS; vector<int> ord(n); for(int i=0;i<n;i++)ord[i]=i; std::sort(ord.begin(),ord.end(),[&](int a,int b){return q[a].depth<q[b].depth;});
  #pragma omp parallel for schedule(dynamic,2) collapse(2)
  for(int tj=0;tj<ty;tj++)for(int ti=0;ti<tx;ti++){ int x0=ti*TS,y0=tj*TS,x1=min(W,x0+TS),y1=min(H,y0+TS); vector<int> L; L.reserve(64); for(int i:ord){const S2&r=q[i]; if(r.bx1>=x0&&r.bx0<=x1&&r.by1>=y0&&r.by0<=y1)L.push_back(i);}
    struct Hit{float t,x,z,a;int s,e;float o;}; Hit hb[96];
    for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){ uint32_t sd=hsh((uint32_t)(y*W+x)*9781u+(uint32_t)cf->frame*26699u); float r1=u01(sd),r2=u01(sd+1),r3=u01(sd+2),r4=u01(sd+3); float ac[3]={0,0,0},a2=0,al=0;int ns=0;
      for(int si=0;si<cf->smax;si++){ float a=r1+si*.7548776662f,b=r2+si*.5698402909f,c=r3+si*.8191725134f,d=r4+si*.6710436067f; a-=floorf(a);b-=floorf(b);c-=floorf(c);d-=floorf(d);
        float jx=a<.5f?sqrtf(2*a)-1:1-sqrtf(2-2*a),jy=b<.5f?sqrtf(2*b)-1:1-sqrtf(2-2*b); float sx=((x+.5f+jx*.8f)/W*2-1)*cam->tx,sy=(1-(y+.5f+jy*.8f)/H*2)*cam->ty; V3 D0=cfw+cr*sx+cu*sy,DL=D0,OL=cp; if(cam->ap>0){float rr=sqrtf(c)*cam->ap,th=6.2831853f*d; V3 F=cp+D0*cam->focus; OL=cp+cr*(rr*cosf(th))+cu*(rr*sinf(th)); DL=(F-OL)*(1/cam->focus);}
        int nh=0; float tO=1e9f;
        for(int i:L){const S2&r=q[i];const Sheet&s=sh[i]; const V3 D=(s.flags&128)?D0:DL,O=(s.flags&128)?cp:OL; const float fr=s.front; float dn=dot(D,r.n); if(fabsf(dn)<1e-7f)continue; float t=(r.d0-dot(O,r.n))/dn; if(t<.05f||t-fr>=tO)continue; V3 X=O+D*t-r.o; float lx=dot(X,r.uu),lz=dot(X,r.vv); float u=(lx-s.x0)*r.iw,v=(lz-s.z0)*r.ih; float al_=0; if(u>=0&&u<=1&&v>=0&&v<=1)al_=s.alpha>=0?sA(*TX[s.alpha],u,v,r.alod):1.f; int e=0;
          if(al_<.5f&&s.th>0&&!(s.flags&4)){ // cut edge: look for the body of the sheet just behind the face
            for(int k=1;k<=2;k++){float tt=(r.d0-r.side*s.th*k*.5f-dot(O,r.n))/dn; if(tt<=0||tt-fr>=tO)continue; V3 Y=O+D*tt-r.o; float uu=(dot(Y,r.uu)-s.x0)*r.iw,vv=(dot(Y,r.vv)-s.z0)*r.ih; if(uu<0||uu>1||vv<0||vv>1)continue; float a3=s.alpha>=0?sA(*TX[s.alpha],uu,vv,r.alod):1.f; if(a3>al_+.25f&&nh<90){ if(al_>.004f)hb[nh++]={t,lx,lz,al_,i,0,t-fr}; al_=a3;t=tt;lx=uu/r.iw+s.x0;lz=vv/r.ih+s.z0;e=1;break;}}}
          if(al_<.004f)continue; if(nh<95)hb[nh++]={t,lx,lz,al_,i,e,t-fr}; if(al_>.995f&&!(s.flags&4)&&t-fr<tO)tO=t-fr; }
        if(nh>1)std::sort(hb,hb+nh,[](const Hit&a,const Hit&b){return a.o<b.o;});
        float T=1,C[3]={0,0,0};
        for(int h=0;h<nh&&T>.004f;h++){const Hit&k=hb[h];const Sheet&s=sh[k.s];const S2&r=q[k.s]; float u=(k.x-s.x0)*r.iw,v=(k.z-s.z0)*r.ih; float col[3]={s.rgb[0],s.rgb[1],s.rgb[2]}; if(k.e){col[0]=s.ergb[0];col[1]=s.ergb[1];col[2]=s.ergb[2];} float gv=1,nx=0,nz=0;
          if(s.color>=0&&!k.e){float o[4]; const Tex&t=*TX[s.color]; if(t.c==4)sC<4>(t,u,v,r.ilod,o);else sC<3>(t,u,v,r.ilod,o); for(int e=0;e<3;e++)col[e]*=o[e]*o[e];}
          if(s.grain>=0){float o[3]; float gx=k.x*r.su*s.gscale,gz=k.z*r.sv*s.gscale; sW(*TX[s.grain],gx*r.cg-gz*r.sg+s.gox,gx*r.sg+gz*r.cg+s.goz,r.glod,o); gv=1+s.gcon*(o[0]-.5f)*4; nx=(o[1]-.5f)*2*s.gbump;nz=(o[2]-.5f)*2*s.gbump;}
          if(s.bevel>0&&s.alpha>=0&&TX[s.alpha]->c==3&&!k.e){float o[3]; sC<3>(*TX[s.alpha],u,v,r.alod,o); nx+=(o[1]-.5f)*2*s.bevel;nz+=(o[2]-.5f)*2*s.bevel;}
          float ink=0; if(s.ink>=0&&!k.e){ink=sA(*TX[s.ink],u,v,r.ilod); for(int e=0;e<3;e++)col[e]=col[e]*(1-ink)+s.inkrgb[e]*ink;}
          float R[3]; if(s.flags&2){for(int e=0;e<3;e++)R[e]=col[e]*gv*s.gain;}
          else{ float X=u*r.lw-.5f,Y=(1-v)*r.lh-.5f; int ix=(int)floorf(X),iy=(int)floorf(Y); float fx=X-ix,fy=Y-iy; int a0=min(max(ix,0),r.lw-1),a1=min(max(ix+1,0),r.lw-1),b0=min(max(iy,0),r.lh-1),b1=min(max(iy+1,0),r.lh-1); const float*p=r.lm,*A=p+((size_t)b0*r.lw+a0)*5,*B=p+((size_t)b0*r.lw+a1)*5,*F=p+((size_t)b1*r.lw+a0)*5,*G=p+((size_t)b1*r.lw+a1)*5; float e5[5]; for(int e=0;e<5;e++)e5[e]=(A[e]*(1-fx)+B[e]*fx)*(1-fy)+(F[e]*(1-fx)+G[e]*fx)*fy; float sf=clampf(1+(nx*e5[3]+nz*e5[4])*2.2f,.15f,2.4f); for(int e=0;e<3;e++)R[e]=col[e]*gv*e5[e]*sf*s.gain; }
          if(s.emi[0]+s.emi[1]+s.emi[2]>0){float dx=(u-.5f)*2,dz=(v-.5f)*2; float g=s.glowlo+(1-s.glowlo)*expf(-(dx*dx+dz*dz)*.9f); g*=(1-ink*.985f)*(.72f+.28f*gv)*(.4f+.6f*gv); for(int e=0;e<3;e++)R[e]+=s.emi[e]*g;}
          if(cf->fogk>0&&!(s.flags&16)){float f=1-expf(-cf->fogk*max(0.f,k.t-cf->fog0)); for(int e=0;e<3;e++)R[e]=R[e]*(1-f)+cf->fog[e]*f;}
          for(int e=0;e<3;e++)C[e]+=T*k.a*R[e]; if(!(s.flags&4))T*=1-k.a; }
        for(int e=0;e<3;e++){C[e]+=T*cf->bg[e]; C[e]=min(C[e],cf->clampv); ac[e]+=C[e];} float lu=C[0]*.3f+C[1]*.6f+C[2]*.1f; lu=lu/(1+lu); al+=lu;a2+=lu*lu; ns++; if(ns==cf->smin){float me=al/ns,va=a2/ns-me*me; if(va<cf->var*(me+.02f))break;} }
      float*o=out+((size_t)y*W+x)*3; float in=1.f/ns; o[0]=ac[0]*in;o[1]=ac[1]*in;o[2]=ac[2]*in; } }
  T3=omp_get_wtime(); if(prof){size_t tx_=0,cs=0;for(int i=0;i<n;i++){tx_+=(size_t)q[i].lw*q[i].lh;for(auto&c:cast[i])cs+=c.size();} size_t mb=0;for(auto*M:{&LC,&FC})for(auto&e:*M)mb+=e.second->v.size()*4; fprintf(stderr,"setup %.2f lightmaps %.2f pixels %.2f | sheets %d lights %d texels %.2fM casters %zu new slots %zu cache %.0fMB\n",T1-T0,T2-T1,T3-T2,n,m,tx_*1e-6,cs,todo.size(),mb/1e6);}
  return 0; }
