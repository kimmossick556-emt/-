// props_cloth.cpp - a small cloth press for the prop box: a sheet or tube of cloth falls, folds and comes to rest.
// Position based dynamics in small steps (one pass of all threads per step), own code, no library.
// g++ -O3 -march=native -ffast-math -shared -fPIC props_cloth.cpp -o libpropscloth.so
#include <cmath>
#include <vector>
#include <cstdint>
#include <algorithm>
typedef double D;
struct Grid{ const float*g; int n[3]; D o[3],c; // sampled distance field of a solid body
  D at(int i,int j,int k)const{ return g[(size_t(i)*n[1]+j)*n[2]+k]; }
  bool eval(const D*p,D&d,D*nn)const{ D f[3]; int q[3]; for(int a=0;a<3;a++){ D t=(p[a]-o[a])/c; if(t<1||t>n[a]-3) return false; q[a]=int(t); f[a]=t-q[a]; }
    D v[2][2][2]; for(int x=0;x<2;x++)for(int y=0;y<2;y++)for(int z=0;z<2;z++) v[x][y][z]=at(q[0]+x,q[1]+y,q[2]+z);
    auto L=[&](D a,D b,D t){return a+(b-a)*t;}; D y00=L(v[0][0][0],v[1][0][0],f[0]),y10=L(v[0][1][0],v[1][1][0],f[0]),y01=L(v[0][0][1],v[1][0][1],f[0]),y11=L(v[0][1][1],v[1][1][1],f[0]); D z0=L(y00,y10,f[1]),z1=L(y01,y11,f[1]); d=L(z0,z1,f[2]);
    nn[0]=L(L(v[1][0][0]-v[0][0][0],v[1][1][0]-v[0][1][0],f[1]),L(v[1][0][1]-v[0][0][1],v[1][1][1]-v[0][1][1],f[1]),f[2]); nn[1]=L(y10-y00,y11-y01,f[2]); nn[2]=z1-z0; D l=std::sqrt(nn[0]*nn[0]+nn[1]*nn[1]+nn[2]*nn[2])+1e-12; for(int a=0;a<3;a++) nn[a]/=l; return true; }
};
// n points p (3n) with inverse weights w; m threads e (2m) with rest length L, softness when pulled cs and when pushed cc;
// np half spaces pl (nx,ny,nz,d,friction: the cloth stays where n.x>=d); body: distance grid (may be null); gi,gj,ni,sr,thick: self collision
// nk: the first nk points are cloth and can touch things, the rest are pins and wires; steps of dt seconds, gravity+wind g(3), damp: loss of speed per second
extern "C" void cloth(int n,int nk,D*p,const D*w,int m,const int*e,const D*L,const D*cs,const D*cc,int np,const D*pl,const float*body,const int*bn,const D*bo,D bc,D bmu,
                      const int*gi,const int*gj,int ni,int sr,D thick,D smu,int steps,D dt,const D*g,D damp,D vmax){
  std::vector<D> q(3*n),v(3*n,0.); std::vector<int> pairs; Grid G; if(body){ G.g=body; G.c=bc; for(int a=0;a<3;a++){G.n[a]=bn[a];G.o[a]=bo[a];} }
  D k=std::exp(-damp*dt),h2=1./(dt*dt); const D margin=.0024,reach=thick+margin; const int HS=1<<14; std::vector<D> old(3*n,1e9); std::vector<int> head(HS+1),order(n),cell(n);
  auto key=[&](int x,int y,int z){ return int((uint32_t(x)*73856093u^uint32_t(y)*19349663u^uint32_t(z)*83492791u)&(HS-1)); };
  for(int s=0;s<steps;s++){
    if(thick>0){ // who is near whom: a list that is renewed when something has moved by half the margin
      D far=0; for(int i=0;i<nk;i++){ D d=0; for(int a=0;a<3;a++){ D t=p[3*i+a]-old[3*i+a]; d+=t*t; } far=std::max(far,d); }
      if(far>margin*margin*.25){ old.assign(p,p+3*n); pairs.clear(); std::fill(head.begin(),head.end(),0);
        for(int i=0;i<nk;i++){ cell[i]=key(int(std::floor(p[3*i]/reach)),int(std::floor(p[3*i+1]/reach)),int(std::floor(p[3*i+2]/reach))); head[cell[i]+1]++; } for(int c=0;c<HS;c++) head[c+1]+=head[c];
        { std::vector<int> at(head.begin(),head.end()-1); for(int i=0;i<nk;i++) order[at[cell[i]]++]=i; }
        for(int i=0;i<nk;i++){ int c[3]; for(int a=0;a<3;a++) c[a]=int(std::floor(p[3*i+a]/reach)); int seen[27],ns=0;
          for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){ int h=key(c[0]+x,c[1]+y,c[2]+z); bool dup=false; for(int u=0;u<ns;u++) dup|=seen[u]==h; if(dup) continue; seen[ns++]=h;
            for(int o=head[h];o<head[h+1];o++){ int j=order[o]; if(j<=i) continue; D d=0; for(int a=0;a<3;a++){ D t=p[3*i+a]-p[3*j+a]; d+=t*t; } if(d>=reach*reach) continue; int di=std::abs(gi[i]-gi[j]); if(ni) di=std::min(di,ni-di); if(di<=sr&&std::abs(gj[i]-gj[j])<=sr) continue; pairs.push_back(i); pairs.push_back(j); } } } }
    }
    for(int i=0;i<n;i++) for(int a=0;a<3;a++){ int c=3*i+a; q[c]=p[c]; if(w[i]>0){ v[c]=(v[c]+g[a]*dt)*k; v[c]=std::max(-vmax,std::min(vmax,v[c])); p[c]+=v[c]*dt; } }
    for(int z=0;z<m;z++){ int c=(s&1)?m-1-z:z; int i=e[2*c],j=e[2*c+1]; D W=w[i]+w[j]; if(W<=0) continue; D d[3],l=0; for(int a=0;a<3;a++){ d[a]=p[3*i+a]-p[3*j+a]; l+=d[a]*d[a]; } l=std::sqrt(l)+1e-12; D C=l-L[c],al=(C>0?cs[c]:cc[c]); if(al<0) continue; D f=-C/(W+al*h2)/l; for(int a=0;a<3;a++){ p[3*i+a]+=w[i]*f*d[a]; p[3*j+a]-=w[j]*f*d[a]; } }
    if(thick>0) for(size_t c=0;c<pairs.size();c+=2){ int i=pairs[c],j=pairs[c+1]; D W=w[i]+w[j]; if(W<=0) continue; D d[3],l=0; for(int a=0;a<3;a++){ d[a]=p[3*i+a]-p[3*j+a]; l+=d[a]*d[a]; } if(l>=thick*thick) continue; l=std::sqrt(l)+1e-9; D f=(thick-l)/l/W; D r[3],rn=0; for(int a=0;a<3;a++){ p[3*i+a]+=w[i]*f*d[a]; p[3*j+a]-=w[j]*f*d[a]; r[a]=(p[3*i+a]-q[3*i+a])-(p[3*j+a]-q[3*j+a]); rn+=r[a]*d[a]/l; }
      for(int a=0;a<3;a++){ D t=(r[a]-rn*d[a]/l)*smu/W; p[3*i+a]-=w[i]*t; p[3*j+a]+=w[j]*t; } }
    auto touch=[&](int i,const D*nn,D pen,D mu){ D t[3],l=0,dn=0; for(int a=0;a<3;a++){ p[3*i+a]+=nn[a]*pen; t[a]=p[3*i+a]-q[3*i+a]; dn+=t[a]*nn[a]; } for(int a=0;a<3;a++){ t[a]-=dn*nn[a]; l+=t[a]*t[a]; } l=std::sqrt(l)+1e-12; D f=std::min(1.,mu*pen/l); for(int a=0;a<3;a++) p[3*i+a]-=t[a]*f; };
    for(int i=0;i<nk;i++) if(w[i]>0){ D nn[3],d; if(body&&G.eval(p+3*i,d,nn)&&d<thick*.5) touch(i,nn,thick*.5-d,bmu);
      for(int c=0;c<np;c++){ const D*a=pl+5*c; D z=a[0]*p[3*i]+a[1]*p[3*i+1]+a[2]*p[3*i+2]-a[3]-thick*.5; if(z<0) touch(i,a,-z,a[4]); } }
    for(int c=0;c<3*n;c++) v[c]=(p[c]-q[c])/dt;
  }
}
