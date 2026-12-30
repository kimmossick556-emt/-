// clean.cpp - removes the sampling noise of a rendered picture. No neural network: non-local means on two independent half
// renders (A guides B and B guides A), with the first-hit colour and normal as extra guides (after Rousselle et al. 2012/2013).
// g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC clean.cpp -o libclean.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <omp.h>
typedef std::vector<float> V;
static void box(const float*in,float*out,int W,int H,int r){ // separable mean, clamped at the border
  V t(size_t(W)*H);
  #pragma omp parallel for schedule(static)
  for(int y=0;y<H;y++){ const float*a=in+size_t(y)*W; float*b=&t[size_t(y)*W]; for(int x=0;x<W;x++){ float s=0; for(int k=-r;k<=r;k++) s+=a[std::min(W-1,std::max(0,x+k))]; b[x]=s; } }
  float n=1.f/((2*r+1)*(2*r+1));
  #pragma omp parallel for schedule(static)
  for(int y=0;y<H;y++){ float*b=out+size_t(y)*W; std::memset(b,0,sizeof(float)*W); for(int k=-r;k<=r;k++){ const float*a=&t[size_t(std::min(H-1,std::max(0,y+k)))*W]; for(int x=0;x<W;x++) b[x]+=a[x]; } for(int x=0;x<W;x++) b[x]*=n; }
}
// guide G, its per-pixel noise variance S, feature images F (nf channels) with noise SF; filters X (3 channels) into out
static void nlm(const float*G,const float*S,const float*F,const float*SF,int nf,const float*X,float*out,int W,int H,int R,int P,float k,float kf){
  size_t N=size_t(W)*H; std::vector<double> dummy; V acc(N*3,0.f),wsum(N,0.f),d(N),e(N);
  for(int dy=-R;dy<=R;dy++) for(int dx=-R;dx<=R;dx++){
    if(dx*dx+dy*dy>R*R+1) continue;
    #pragma omp parallel for schedule(static)
    for(int y=0;y<H;y++) for(int x=0;x<W;x++){ size_t p=size_t(y)*W+x; int yy=y+dy,xx=x+dx; if(yy<0||yy>=H||xx<0||xx>=W){ d[p]=1e3f; continue; } size_t q=size_t(yy)*W+xx; float s=0;
      for(int c=0;c<3;c++){ float a=G[p*3+c]-G[q*3+c],vp=S[p*3+c],vq=S[q*3+c]; s+=(a*a-(vp+std::min(vp,vq)))/(1e-7f+k*k*(vp+vq)); }
      d[p]=s/3.f; }
    box(d.data(),e.data(),W,H,P);
    #pragma omp parallel for schedule(static)
    for(int y=std::max(0,-dy);y<std::min(H,H-dy);y++) for(int x=std::max(0,-dx);x<std::min(W,W-dx);x++){ size_t p=size_t(y)*W+x,q=size_t(y+dy)*W+x+dx; float w=std::max(0.f,e[p]);
      if(w>12.f) continue; float f=0; for(int c=0;c<nf;c++){ float a=F[p*nf+c]-F[q*nf+c],vp=SF[p*nf+c],vq=SF[q*nf+c]; f=std::max(f,(a*a-(vp+std::min(vp,vq)))/(kf*kf*std::max(1.2e-3f,vp+vq))); }
      w=std::exp(-std::max(w,f)); acc[p*3]+=w*X[q*3]; acc[p*3+1]+=w*X[q*3+1]; acc[p*3+2]+=w*X[q*3+2]; wsum[p]+=w; }
  }
  #pragma omp parallel for schedule(static)
  for(size_t p=0;p<N;p++){ float n=1.f/std::max(1e-9f,wsum[p]); for(int c=0;c<3;c++) out[p*3+c]=acc[p*3+c]*n; }
}
// a single ray far brighter than everything around it (3x3 in both halves) is cut to the brightest of its neighbours, or to `times` their mean
static void single(const float*A,const float*B,float*O,int W,int H,float times){
  #pragma omp parallel for schedule(static)
  for(int y=0;y<H;y++) for(int x=0;x<W;x++) for(int c=0;c<3;c++){ size_t p=(size_t(y)*W+x)*3+c; float m=0,s=0; int n=0;
    for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ size_t q=(size_t(std::min(H-1,std::max(0,y+j)))*W+std::min(W-1,std::max(0,x+i)))*3+c; float a=B[q]; m=std::max(m,a); s+=a; n++; if(i||j){ m=std::max(m,A[q]); s+=A[q]; n++; } }
    O[p]=std::min(A[p],std::max(times*s/n,m)); }
}
extern "C" void clean(const float*A,const float*B,const float*FA,const float*FB,int nf,int W,int H,int R,int P,float k,float kf,float keep,float*out){
  size_t N=size_t(W)*H; V a(N*3),b(N*3),v(N*3),fv(N*nf),t(N),u(N),f(N*nf);
  // work on a compressed scale so that bright spots do not dominate; undo at the end
  #pragma omp parallel for schedule(static)
  for(size_t i=0;i<N*3;i++){ a[i]=std::sqrt(std::max(0.f,A[i])); b[i]=std::sqrt(std::max(0.f,B[i])); }
  auto var=[&](const float*x,const float*y,int c,int n,float*o,int r){ // variance of ONE half picture: half the squared difference, smoothed
    #pragma omp parallel for schedule(static)
    for(size_t p=0;p<N;p++){ float q=x[p*n+c]-y[p*n+c]; t[p]=q*q*.5f; } box(t.data(),u.data(),W,H,r);
    #pragma omp parallel for schedule(static)
    for(size_t p=0;p<N;p++) o[p*n+c]=u[p]+2e-7f; };
  for(int c=0;c<3;c++) var(a.data(),b.data(),c,3,v.data(),2);
  for(int c=0;c<nf;c++) var(FA,FB,c,nf,fv.data(),1);
  #pragma omp parallel for schedule(static)
  for(size_t i=0;i<N*nf;i++){ f[i]=.5f*(FA[i]+FB[i]); fv[i]*=.5f; }
  V oa(N*3),ob(N*3); nlm(b.data(),v.data(),f.data(),fv.data(),nf,A,oa.data(),W,H,R,P,k,kf); nlm(a.data(),v.data(),f.data(),fv.data(),nf,B,ob.data(),W,H,R,P,k,kf);
  #pragma omp parallel for schedule(static)
  for(size_t i=0;i<N*3;i++) out[i]=(1-keep)*.5f*(oa[i]+ob[i])+keep*.5f*(A[i]+B[i]);
}
extern "C" void clean_cut(const float*A,const float*B,const float*FA,const float*FB,int nf,int W,int H,int R,int P,float k,float kf,float keep,float times,float*out){
  size_t N=size_t(W)*H; V a(N*3),b(N*3); single(A,B,a.data(),W,H,times); single(B,A,b.data(),W,H,times); clean(a.data(),b.data(),FA,FB,nf,W,H,R,P,k,kf,keep,out);
}
