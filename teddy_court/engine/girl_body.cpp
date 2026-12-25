// girl_body.cpp - the tailor's gravity: sewn cloth falls, folds and comes to rest on a body made of simple shapes.
// Position based dynamics in many small steps, one thread: the same input always gives the same folds. Own code, no library.
// g++ -O3 -march=native -ffast-math -shared -fPIC girl_body.cpp -o libgirlbody.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
typedef float F;
struct V{F x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,F k){return{a.x*k,a.y*k,a.z*k};}
static inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V at(const F*p){return{p[0],p[1],p[2]};}
enum{SH=24};      // numbers per shape: kind, friction, group bits, gap, then its geometry
// signed distance to shape s and the direction away from it. kinds: 0 round cone, 1 ellipsoid, 2 rounded box, 3 half space,
// 4 the inside of a bent tube a-b-c with radii ra rb rc (keeps the points of its group within it),
// 5 a table top: lifts the points of its group (sleeves, scarf) on to it even when they hang under it
static inline F touch(const F*s,V p,V&n){
  int k=int(s[0]); const F*q=s+4;
  auto cone=[&](V a,V b,F ra,F rb,V&m){ V ab=b-a,ap=p-a; F t=dot(ap,ab)/(dot(ab,ab)+1e-12f); t=std::min(1.f,std::max(0.f,t)); V d=ap-ab*t; F l=std::sqrt(dot(d,d))+1e-9f; m=d*(1/l); return l-(ra+(rb-ra)*t); };
  if(k==0) return cone(at(q),at(q+3),q[6],q[7],n);
  if(k==4){ V m,w; F h=cone(at(q),at(q+3),q[9],q[10],m),g=cone(at(q+3),at(q+6),q[10],q[11],w); if(g<h){ h=g; m=w; } n=m*-1.f; return -h; }
  if(k==3){ n=at(q+3); return dot(p-at(q),n); }
  if(k==5){ n={0,0,1}; return (p.x>q[0]&&p.x<q[3]&&p.y>q[1]&&p.y<q[4]&&p.z>q[2])?p.z-q[5]:1.f; }
  V d=p-at(q); V X=at(q+3),Y=at(q+6),Z=at(q+9); F u=dot(d,X),v=dot(d,Y),w=dot(d,Z); const F*r=q+12;
  if(k==1){ F a=u/r[0],b=v/r[1],c=w/r[2],k0=std::sqrt(a*a+b*b+c*c)+1e-9f; a/=r[0];b/=r[1];c/=r[2]; F k1=std::sqrt(a*a+b*b+c*c)+1e-9f; n=(X*a+Y*b+Z*c)*(1/k1); return k0*(k0-1)/k1; }
  F e=q[15],a=std::fabs(u)-r[0]+e,b=std::fabs(v)-r[1]+e,c=std::fabs(w)-r[2]+e,A=std::max(a,0.f),B=std::max(b,0.f),C=std::max(c,0.f),l=std::sqrt(A*A+B*B+C*C); F su=u<0?-1:1,sv=v<0?-1:1,sw=w<0?-1:1;
  if(l>0){ n=(X*(A*su)+Y*(B*sv)+Z*(C*sw))*(1/l); return l-e; }
  if(a>b&&a>c){ n=X*su; return a-e; } if(b>c){ n=Y*sv; return b-e; } n=Z*sw; return c-e; }
struct Hash{ F c; int H; std::vector<int> head,item; const F*p; int n;
  static inline uint32_t key(int x,int y,int z,int H){ return (uint32_t(x)*73856093u^uint32_t(y)*19349663u^uint32_t(z)*83492791u)&(H-1); }
  void build(const F*p_,int n_,F c_){ p=p_;n=n_;c=c_; H=1024; while(H<2*n) H*=2; head.assign(H+1,0); item.resize(n); std::vector<uint32_t> k(n); for(int i=0;i<n;i++){ k[i]=key(int(std::floor(p[3*i]/c)),int(std::floor(p[3*i+1]/c)),int(std::floor(p[3*i+2]/c)),H); head[k[i]+1]++; } for(int h=0;h<H;h++) head[h+1]+=head[h]; std::vector<int> o(head.begin(),head.end()-1); for(int i=0;i<n;i++) item[o[k[i]]++]=i; }
  template<class T> void near(V q,T f)const{ int a=int(std::floor(q.x/c)),b=int(std::floor(q.y/c)),d=int(std::floor(q.z/c)); uint32_t s[27]; int m=0; for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){ uint32_t h=key(a+x,b+y,d+z,H); bool dup=false; for(int i=0;i<m;i++) dup|=s[i]==h; if(dup) continue; s[m++]=h; for(int i=head[h];i<head[h+1];i++) f(item[i]); } } };
// x,v: points and speeds (n*3, changed); w: 1/weight; vm: group bits of a point (a shape acts on it if they share a bit)
// e: threads (pairs, rest length, softness, 0 = does not stretch); b: bends (triples of neighbours, weights, softness, rest size)
// pins: point, strength 0..1, target (3), axis (3; zero = hold in all directions, else only along the axis)
// shapes: see touch(); q: points and normals of another cloth, this one stays on the side of its normal (side=1) or behind it (-1)
// xa,xj: who is a neighbour in the weave (no contact between them); d: thickness kept between folds
extern "C" void settle(int n,F*x,F*v,const F*w,const int*vm,int ne,const int*e,const F*el,const F*es,int nb,const int*b,const F*bk,const F*bs,const F*b0,
    int np,const int*pi,const F*pd,int ns,const F*S,int nq,const F*q,const F*qn,F qgap,F qcell,F qside,const int*xa,const int*xj,F d,F mu,int steps,int iters,F dt,const F*g,F damp,F vmax,F over){
  std::vector<F> o(3*n); std::vector<int> pr,cs,cf(n+1),qi; Hash H,Q; if(nq) Q.build(q,nq,qcell); const int K=6; F reach=d*1.45f,vm_=vmax*dt; V G={g[0]*dt*dt,g[1]*dt*dt,g[2]*dt*dt};
  for(int s=0;s<steps;s++){
    if(s%K==0){      // who may touch whom during the next steps
      pr.clear(); if(d>0){ H.build(x,n,reach); for(int i=0;i<n;i++){ V p=at(x+3*i); H.near(p,[&](int j){ if(j<=i) return; V r=at(x+3*j)-p; if(dot(r,r)>reach*reach) return; for(int c=xa[i];c<xa[i+1];c++) if(xj[c]==j) return; pr.push_back(i); pr.push_back(j); }); } }
      cs.clear(); for(int i=0;i<n;i++){ cf[i]=int(cs.size()); if(w[i]>0){ V p=at(x+3*i),nn; for(int c=0;c<ns;c++) if((vm[i]&int(S[c*SH+2]))&&touch(S+c*SH,p,nn)<S[c*SH+3]+.035f) cs.push_back(c); } } cf[n]=int(cs.size());
      if(nq){ qi.assign(n,-1); for(int i=0;i<n;i++){ V p=at(x+3*i); F best=qcell*qcell; Q.near(p,[&](int j){ V r=at(q+3*j)-p; F l=dot(r,r); if(l<best){ best=l; qi[i]=j; } }); } }
    }
    for(int i=0;i<n;i++){ F*p=x+3*i,*a=&o[3*i],*u=v+3*i; a[0]=p[0];a[1]=p[1];a[2]=p[2]; if(w[i]<=0) continue; V m={u[0]*dt+G.x,u[1]*dt+G.y,u[2]*dt+G.z}; F l=std::sqrt(dot(m,m)); if(l>vm_) m=m*(vm_/l); p[0]+=m.x;p[1]+=m.y;p[2]+=m.z; }
    for(int it=0;it<iters;it++){
      for(int c_=0;c_<ne;c_++){ int c=((s+it)&1)?ne-1-c_:c_; int i=e[2*c],j=e[2*c+1]; V r=at(x+3*j)-at(x+3*i); F l=std::sqrt(dot(r,r))+1e-9f,f=(l-el[c])/(l*(w[i]+w[j]+es[c])+1e-9f); if(es[c]==0) f*=over; V m=r*f; F a=w[i],k=w[j]; x[3*i]+=m.x*a;x[3*i+1]+=m.y*a;x[3*i+2]+=m.z*a; x[3*j]-=m.x*k;x[3*j+1]-=m.y*k;x[3*j+2]-=m.z*k; }
      for(int c=0;c<nb;c++){ int i=b[3*c],j=b[3*c+1],k=b[3*c+2]; F a=bk[2*c],z=bk[2*c+1]; V L=at(x+3*i)*a+at(x+3*k)*z-at(x+3*j)*2.f; F f=1.f/(w[i]*a*a+w[k]*z*z+w[j]*4.f+bs[c]); if(b0[c]>0){ F l=std::sqrt(dot(L,L))+1e-9f; f*=1-b0[c]/l; } L=L*f; F u=w[i]*a,t=w[k]*z,m=w[j]*2; x[3*i]-=L.x*u;x[3*i+1]-=L.y*u;x[3*i+2]-=L.z*u; x[3*k]-=L.x*t;x[3*k+1]-=L.y*t;x[3*k+2]-=L.z*t; x[3*j]+=L.x*m;x[3*j+1]+=L.y*m;x[3*j+2]+=L.z*m; }
    }
    for(int c=0;c<np;c++){ F*p=x+3*pi[c]; const F*t=pd+7*c; V r={t[1]-p[0],t[2]-p[1],t[3]-p[2]},a=at(t+4); if(dot(a,a)>0) r=a*dot(r,a); p[0]+=r.x*t[0];p[1]+=r.y*t[0];p[2]+=r.z*t[0]; }
    for(size_t c=0;c<pr.size();c+=2){ int i=pr[c],j=pr[c+1]; F W=w[i]+w[j]; if(W<=0) continue; V r=at(x+3*j)-at(x+3*i); F l2=dot(r,r); if(l2>=d*d) continue; F l=std::sqrt(l2)+1e-9f; V nn=r*(1/l); F f=(d-l)/W; V m=nn*f; V a={x[3*j]-o[3*j]-x[3*i]+o[3*i],x[3*j+1]-o[3*j+1]-x[3*i+1]+o[3*i+1],x[3*j+2]-o[3*j+2]-x[3*i+2]+o[3*i+2]}; a=a-nn*dot(a,nn); F h=std::sqrt(dot(a,a))+1e-12f; a=a*(std::min(1.f,mu*(d-l)/h)/W); m=m-a;
      F u=w[i],k=w[j]; x[3*i]-=m.x*u;x[3*i+1]-=m.y*u;x[3*i+2]-=m.z*u; x[3*j]+=m.x*k;x[3*j+1]+=m.y*k;x[3*j+2]+=m.z*k; }
    auto rest=[&](int i,V nn,F pen,F m_){ F*p=x+3*i; V r={p[0]+nn.x*pen-o[3*i],p[1]+nn.y*pen-o[3*i+1],p[2]+nn.z*pen-o[3*i+2]}; V t=r-nn*dot(r,nn); F l=std::sqrt(dot(t,t))+1e-12f; t=t*std::min(1.f,m_*pen/l); p[0]+=nn.x*pen-t.x;p[1]+=nn.y*pen-t.y;p[2]+=nn.z*pen-t.z; };
    if(nq) for(int i=0;i<n;i++) if(qi[i]>=0&&w[i]>0){ int j=qi[i]; V r=at(x+3*i)-at(q+3*j),nn=at(qn+3*j)*qside; F h=dot(r,nn),side=dot(r,r)-h*h; if(h<qgap&&side<qcell*qcell*.6f) rest(i,nn,std::min(qgap-h,.004f),mu); }
    for(int i=0;i<n;i++) for(int c=cf[i];c<cf[i+1];c++){ const F*z=S+cs[c]*SH; V nn; F h=touch(z,at(x+3*i),nn)-z[3]; if(h<0) rest(i,nn,z[0]==5?std::min(-h,.005f):-h,z[1]); }
    F k=damp/dt; for(int c=0;c<3*n;c++) v[c]=(x[c]-o[c])*k;
  }
}
