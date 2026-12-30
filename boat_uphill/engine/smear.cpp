// smear.cpp - the blur of things that glide past while the shutter is open. rgb: linear light; hx,hy: half of the way (points) that each point travels while the shutter is open; iz: 1/distance.
// For every point and every moment of the open shutter: which surface lies there at that moment? Candidates are the fastest surface near by, the own one and the slowest one; the nearest that really arrives there wins.
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
extern "C" void smear(const float*c,const float*hx,const float*hy,const float*iz,int W,int H,int K,float*out){
  int tw=(W+K-1)/K,th=(H+K-1)/K; std::vector<float> fx(tw*th),fy(tw*th),sx(tw*th),sy(tw*th),Fx(tw*th),Fy(tw*th),Sx(tw*th),Sy(tw*th);
  #pragma omp parallel for schedule(dynamic,4)
  for(int j=0;j<th;j++)for(int i=0;i<tw;i++){ float a=-1,b=1e9f; int A=0,B=0; for(int y=j*K;y<std::min(H,j*K+K);y++)for(int x=i*K;x<std::min(W,i*K+K);x++){int p=y*W+x; float l=hx[p]*hx[p]+hy[p]*hy[p]; if(l>a){a=l;A=p;} if(l<b){b=l;B=p;}} int q=j*tw+i; fx[q]=hx[A];fy[q]=hy[A];sx[q]=hx[B];sy[q]=hy[B]; }
  for(int j=0;j<th;j++)for(int i=0;i<tw;i++){ float a=-1,b=1e9f; int A=0,B=0; for(int v=std::max(0,j-1);v<=std::min(th-1,j+1);v++)for(int u=std::max(0,i-1);u<=std::min(tw-1,i+1);u++){int q=v*tw+u; float l=fx[q]*fx[q]+fy[q]*fy[q],m=sx[q]*sx[q]+sy[q]*sy[q]; if(l>a){a=l;A=q;} if(m<b){b=m;B=q;}} int q=j*tw+i; Fx[q]=fx[A];Fy[q]=fy[A];Sx[q]=sx[B];Sy[q]=sy[B]; }
  auto at=[&](float x,float y)->int{int u=(int)std::lround(x),v=(int)std::lround(y); u=u<0?0:u>=W?W-1:u; v=v<0?0:v>=H?H-1:v; return v*W+u;};
  auto add=[&](float x,float y,float*s){ x=std::min(std::max(x,0.f),W-1.001f); y=std::min(std::max(y,0.f),H-1.001f); int u=(int)x,v=(int)y; float a=x-u,b=y-v; const float*p=c+3*(v*W+u),*q=p+3*W; for(int k=0;k<3;k++) s[k]+=(p[k]*(1-a)+p[k+3]*a)*(1-b)+(q[k]*(1-a)+q[k+3]*a)*b; };
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    int p=y*W+x,q=(y/K)*tw+x/K; float ax=Fx[q],ay=Fy[q],l=std::sqrt(ax*ax+ay*ay); float*o=out+3*p;
    if(l<.35f){memcpy(o,c+3*p,12);continue;}
    int n=std::min(24,(int)std::ceil(l)); if(n<2)n=2; float s[3]={0,0,0}; float X[3]={ax,hx[p],Sx[q]},Y[3]={ay,hy[p],Sy[q]};
    for(int i=-n;i<=n;i++){ float t=(float)i/n*(1.f-.5f/(n+.5f)),bz=-1,bx=x,by=y;
      for(int k=0;k<3;k++){ float vx=X[k],vy=Y[k],px=0,py=0; int r=p; for(int m=0;m<4;m++){ px=x-vx*t; py=y-vy*t; r=at(px,py); if(std::fabs(hx[r]-vx)+std::fabs(hy[r]-vy)<.08f) break; vx=hx[r]; vy=hy[r]; }
        float ex=px+hx[r]*t-x,ey=py+hy[r]*t-y; if(ex*ex+ey*ey<.8f&&iz[r]>bz){bz=iz[r];bx=x-hx[r]*t;by=y-hy[r]*t;} }
      add(bx,by,s); }
    float w=1.f/(2*n+1); for(int k=0;k<3;k++)o[k]=s[k]*w; }
}
