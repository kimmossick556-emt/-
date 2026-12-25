// quick.cpp - a small rasteriser: shows a stage in a fraction of a second, with the real lamps and their shadows, without fibres' softness and without bounced light
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cstring>
typedef float f;
static inline void tri(const f*a,const f*b,const f*c,int W,int H,f*Z,int*I,int id){      // a = x,y,closeness
    f d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); if(std::fabs(d)<1e-12f||!(d==d))return; f x0=std::min({a[0],b[0],c[0]}),x1=std::max({a[0],b[0],c[0]}),y0=std::min({a[1],b[1],c[1]}),y1=std::max({a[1],b[1],c[1]}); if(x1<0||y1<0||x0>W||y0>H)return;
    int X0=std::max(0,(int)std::ceil(x0-.5f)),X1=std::min(W-1,(int)std::floor(x1-.5f)),Y0=std::max(0,(int)std::ceil(y0-.5f)),Y1=std::min(H-1,(int)std::floor(y1-.5f)); if(X0>X1||Y0>Y1)return; f q=1/d;
    f ux=(c[1]-a[1])*q,uy=-(c[0]-a[0])*q,vx=-(b[1]-a[1])*q,vy=(b[0]-a[0])*q,zu=b[2]-a[2],zv=c[2]-a[2];
    for(int y=Y0;y<=Y1;y++){ f u=(X0+.5f-a[0])*ux+(y+.5f-a[1])*uy,v=(X0+.5f-a[0])*vx+(y+.5f-a[1])*vy; f*z=Z+(size_t)y*W; int*i=I?I+(size_t)y*W:0; for(int x=X0;x<=X1;x++,u+=ux,v+=vx) if(u>=-1e-5f&&v>=-1e-5f&&u+v<=1.00001f){ f k=a[2]+u*zu+v*zv; if(k>z[x]){z[x]=k; if(i)i[x]=id;} } }
}
extern "C" {
// M: rows x,y (pixels times depth), depth. persp: closeness = 1/depth, otherwise far-depth
void raster(const f*V,int nv,const int*T,int nt,const f*M,int persp,int W,int H,f nearz,f*Z,int*I,int id0){
    std::vector<f> P(nv*3); for(int i=0;i<nv;i++){ const f*v=V+3*i; for(int k=0;k<3;k++) P[3*i+k]=M[4*k]*v[0]+M[4*k+1]*v[1]+M[4*k+2]*v[2]+M[4*k+3]; }
    auto put=[&](const f*p,f*o){ if(persp){ f q=1/p[2]; o[0]=p[0]*q;o[1]=p[1]*q;o[2]=q; } else { o[0]=p[0];o[1]=p[1];o[2]=100-p[2]; } };
    for(int t=0;t<nt;t++){ const f*p[3]={&P[3*T[3*t]],&P[3*T[3*t+1]],&P[3*T[3*t+2]]}; int in=0; if(persp) for(int k=0;k<3;k++) in+=p[k][2]>nearz; else in=3; if(!in)continue; f o[4][3];
        if(in==3){ for(int k=0;k<3;k++)put(p[k],o[k]); tri(o[0],o[1],o[2],W,H,Z,I,id0+t); }
        else { f c[4][3]; int n=0; for(int k=0;k<3;k++){ const f*a=p[k],*b=p[(k+1)%3]; bool A=a[2]>nearz,B=b[2]>nearz; if(A)std::memcpy(c[n++],a,12); if(A!=B){ f s=(nearz-a[2])/(b[2]-a[2]); for(int j=0;j<3;j++)c[n][j]=a[j]+(b[j]-a[j])*s; c[n][2]=nearz*1.0001f; n++; } } for(int k=0;k<n;k++)put(c[k],o[k]); for(int k=1;k+1<n;k++)tri(o[0],o[k],o[k+1],W,H,Z,I,id0+t); } }
}
// threads: n curves of m points, radius r (metres), id0+curve
void hairs(const f*V,int n,int m,f r,const f*M,int persp,int W,int H,f nearz,f*Z,int*I,int id0,f*A){
    for(int c=0;c<n;c++){ f a[3],b[3]; bool ok=false; for(int j=0;j<m;j++){ const f*v=V+3*(c*(size_t)m+j); f p[3]; for(int k=0;k<3;k++)p[k]=M[4*k]*v[0]+M[4*k+1]*v[1]+M[4*k+2]*v[2]+M[4*k+3]; bool o=!persp||p[2]>nearz; if(persp){ f q=1/p[2]; p[0]*=q;p[1]*=q;p[2]=q; } else p[2]=100-p[2];
            if(o&&ok){ std::memcpy(b,p,12); f L=std::max(std::fabs(b[0]-a[0]),std::fabs(b[1]-a[1])); if(L<4000&&!(std::max(a[0],b[0])<0||std::min(a[0],b[0])>W||std::max(a[1],b[1])<0||std::min(a[1],b[1])>H)){ int s=std::max(1,(int)std::ceil(L)); f w=r*(persp?A[0]*p[2]:A[0]); int h=std::min(6,(int)(w+.5f)); for(int i=0;i<=s;i++){ f u=(f)i/s,x=a[0]+(b[0]-a[0])*u,y=a[1]+(b[1]-a[1])*u,z=a[2]+(b[2]-a[2])*u; int X=(int)x,Y=(int)y; for(int dy=-h;dy<=h;dy++)for(int dx=-h;dx<=h;dx++){ int xx=X+dx,yy=Y+dy; if(xx<0||yy<0||xx>=W||yy>=H)continue; size_t q=(size_t)yy*W+xx; if(z>Z[q]){Z[q]=z; if(I)I[q]=id0+c;} } } } }
            std::memcpy(a,p,12); ok=o; } }
}
// L: 32 numbers per lamp: type(0 point 1 spot 2 area 3 sun) pos3 dir3 rgb3 cosOuter cosInner shadow bias . . M12
void shade(const f*V,const f*N,const int*T,const int*G,const f*C,int nt,const f*HC,const int*HG,const f*eye,const f*R,int W,int H,const f*Z,const int*I,int nl,const f*L,const f*S,int ss,const f*amb,f*out){
    #pragma omp parallel for schedule(dynamic,16) num_threads(2)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){ size_t q=(size_t)y*W+x; int i=I[q]; f*o=out+3*q; if(i<0)continue; f d[3],z=1/Z[q],p[3],n[3]; for(int k=0;k<3;k++){ d[k]=R[k]*(x+.5f)+R[3+k]*(y+.5f)+R[6+k]; p[k]=eye[k]+d[k]*z; }
        int g; if(i<nt){ const int*t=T+3*i; const f*a=V+3*t[0],*b=V+3*t[1],*c=V+3*t[2]; f e1[3],e2[3],w[3]; for(int k=0;k<3;k++){e1[k]=b[k]-a[k];e2[k]=c[k]-a[k];w[k]=p[k]-a[k];} f d11=e1[0]*e1[0]+e1[1]*e1[1]+e1[2]*e1[2],d12=e1[0]*e2[0]+e1[1]*e2[1]+e1[2]*e2[2],d22=e2[0]*e2[0]+e2[1]*e2[1]+e2[2]*e2[2],w1=w[0]*e1[0]+w[1]*e1[1]+w[2]*e1[2],w2=w[0]*e2[0]+w[1]*e2[1]+w[2]*e2[2],D=d11*d22-d12*d12; f u=D!=0?(d22*w1-d12*w2)/D:0,v=D!=0?(d11*w2-d12*w1)/D:0; u=std::min(1.f,std::max(0.f,u));v=std::min(1.f,std::max(0.f,v)); for(int k=0;k<3;k++)n[k]=N[3*t[0]+k]*(1-u-v)+N[3*t[1]+k]*u+N[3*t[2]+k]*v; g=G[i]; }
        else { const f*c=HC+3*HG[2*(i-nt)+1]; for(int k=0;k<3;k++)n[k]=p[k]-c[k]; g=HG[2*(i-nt)]; }
        f l=std::sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1e-20f; f s=(n[0]*d[0]+n[1]*d[1]+n[2]*d[2])>0?-1:1; for(int k=0;k<3;k++)n[k]*=s/l; const f*c=C+8*g; f E[3]={amb[0]*(.6f+.4f*n[2]),amb[1]*(.6f+.4f*n[2]),amb[2]*(.6f+.4f*n[2])},B[3]={0,0,0};
        for(int j=0;j<nl;j++){ const f*a=L+32*j; int ty=(int)a[0]; f v[3],r2,cs,e; if(ty==3){ for(int k=0;k<3;k++)v[k]=-a[4+k]; r2=1; } else { for(int k=0;k<3;k++)v[k]=a[1+k]-p[k]; r2=v[0]*v[0]+v[1]*v[1]+v[2]*v[2]; f q_=1/std::sqrt(r2+1e-12f); for(int k=0;k<3;k++)v[k]*=q_; }
            cs=n[0]*v[0]+n[1]*v[1]+n[2]*v[2]; if(i>=nt)cs=.42f; f back=c[7]; if(cs<=0&&back<=0)continue; e=1/(r2+1e-4f); f co=-(v[0]*a[4]+v[1]*a[5]+v[2]*a[6]); if(ty==1){ if(co<=a[10])continue; f u=std::min(1.f,(co-a[10])/(a[11]-a[10]+1e-6f)); e*=u*u*(3-2*u); } else if(ty==2){ if(co<=0)continue; e*=co; }
            if(a[12]>=0){ const f*M=a+16; f h[3],pp[3]; for(int k=0;k<3;k++)pp[k]=p[k]+n[k]*a[13]*(cs>0?1:-1)+v[k]*a[13]; for(int k=0;k<3;k++)h[k]=M[4*k]*pp[0]+M[4*k+1]*pp[1]+M[4*k+2]*pp[2]+M[4*k+3]; f cl; if(ty!=3){ if(h[2]<=.01f){cl=0;} else { h[0]/=h[2];h[1]/=h[2];cl=1/h[2]; } } else cl=100-h[2]; const f*m=S+(size_t)a[12]*ss*ss; f lit=0; for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){ int X=(int)(h[0]-.5f+dx),Y=(int)(h[1]-.5f+dy); if(X<0||Y<0||X>=ss||Y>=ss)lit+=.25f; else lit+=m[(size_t)Y*ss+X]<=cl*(ty!=3?1.004f:1.f)+(ty!=3?0:.004f)?.25f:0; } e*=lit; }
            if(cs>0)for(int k=0;k<3;k++)E[k]+=a[7+k]*e*cs; else for(int k=0;k<3;k++)B[k]+=a[7+k]*e*-cs*back; }
        for(int k=0;k<3;k++)o[k]=c[3+k]+c[k]*(E[k]*(1-c[7]*.5f)+B[k])*.3183099f; }
}}
