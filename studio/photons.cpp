// Direct sunlight through the actual triangulated tumbler. All lengths in centimetres.
// One unbiased specular path per photon. No radius or shape is prescribed at the receiver.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <thread>
using namespace std;
struct P{
 float x,y,z;
 float operator[](int i)const{return (&x)[i];}
 P operator+(P a)const{return {x+a.x,y+a.y,z+a.z};}
 P operator-(P a)const{return {x-a.x,y-a.y,z-a.z};}
 P operator*(float a)const{return{x*a,y*a,z*a};}
 float dot(P a)const{return x*a.x+y*a.y+z*a.z;}
 P cross(P a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 P unit()const{return *this*(1.f/sqrtf(dot(*this)));}
};
struct Ray{P o,d,rd;};
struct Hit{int i=-1;float dist,u=0,v=0;};
struct Facet{
 P p,q,r,n,m,k;float ior;
 P ctr()const{return p+(q+r)*.3333333f;}
 void hit(Ray a,Hit& h,int i)const{
  P s=a.o-p, v=a.d.cross(r);
  float d=1.f/q.dot(v);float u=s.dot(v)*d;
  if(!(u>=0.f&&u<=1.f))return;
  P f=s.cross(q);float w=a.d.dot(f)*d;if(w<0||w+u>1)return;
  float t=r.dot(f)*d;if(t>1e-5f&&t<h.dist)h={i,t,u,w};
 }
};
vector<Facet> tris;
struct Box{
 P l={1.e8,1.e8,1.e8},h={-1.e8,-1.e8,-1.e8};int a,b,c=-1;
 void add(P v){
  l={min(l.x,v.x),min(l.y,v.y),min(l.z,v.z)};h={max(h.x,v.x),max(h.y,v.y),max(h.z,v.z)};
 }
 bool hit(Ray r,float far)const{
  float near=0;
  for(int k=0;k<3;k++){
   float u=(l[k]-r.o[k])*r.rd[k],v=(h[k]-r.o[k])*r.rd[k];
   near=max(near,min(u,v));far=min(far,max(u,v));
  }
  return far>=near;
 }
};
vector<Box> tree;
int make(int a,int b){
 int j=tree.size();tree.emplace_back();Box x;x.a=a;x.b=b;
 for(int i=a;i<b;i++){auto& t=tris[i];x.add(t.p);x.add(t.p+t.q);x.add(t.p+t.r);}
 if(b-a>6){
  P r=x.h-x.l;int k=r.x>r.y?0:1;if(r[k]<r.z)k=2;int m=(a+b)/2;
  nth_element(tris.begin()+a,tris.begin()+m,tris.begin()+b,[k](auto& p,auto& q){return p.ctr()[k]<q.ctr()[k];});
  make(a,m);x.c=make(m,b);
 }
 tree[j]=x;return j;
}
void shoot(int i,const Ray& s,Hit& t){
 const auto& x=tree[i];if(!x.hit(s,t.dist))return;
 if(x.c<0){for(int k=x.a;k<x.b;k++)tris[k].hit(s,t,k);}
 else{shoot(i+1,s,t);shoot(x.c,s,t);}
}
struct Rng{
 unsigned state;
 float sample(){state^=state<<13;state^=state>>17;state^=state<<5;return(state>>8)*5.96046447754e-8f;}
};
constexpr int N=1024, M=N*N*2;
int main(int argc,char**argv){
 auto fi=fopen("maps/rays.bin","rb");if(!fi)return 1;
 int n;fread(&n,4,1,fi);tris.resize(n);fread(tris.data(),sizeof(Facet),n,fi);fclose(fi);
 for(auto&t:tris){t.q=t.q-t.p;t.r=t.r-t.p;}make(0,n);
 float x0=atof(argv[1]),y0=atof(argv[2]),wall=atof(argv[3]);
 P dir=P{1.f,float(atof(argv[4])),float(atof(argv[5]))}.unit();
 P side=P{dir.y,-dir.x,0}.unit(),up=side.cross(dir).unit();
 int count=atoi(argv[6]);float ang=atof(argv[7])*.00872664626f;
 int threads=9;vector<vector<float>> bins(threads,vector<float>(M));vector<thread> tasks;
 for(int j=0;j<threads;j++)tasks.emplace_back([&,j](){
  auto& dest=bins[j];Rng rng{unsigned(87413+j*754513)};
  for(int i=j;i<count;i+=threads){
   float x=(rng.sample()-.5f)*8.5f,z=(rng.sample()-.5f)*16.f;
   float phi=rng.sample()*6.283185f,rad=ang*sqrtf(rng.sample());
   P d=(dir+side*(rad*cosf(phi))+up*(rad*sinf(phi))).unit();
   P o=P{x0,y0,6.45f}+side*x+up*z-d*26.f;
   bool active=false;float w=1;
   for(int l=0;l<17;l++){
    float tZ=d.z<0?-o.z/d.z:1.e5f,tY=d.y>0?(wall-o.y)/d.y:1.e5f;
    float t=min(tZ,tY);
    Ray s{o,d,{1.f/d.x,1.f/d.y,1.f/d.z}}; Hit h{-1,t};
    shoot(0,s,h);
    if(h.i<0){
     if(!active||t>68.f||t<0)break;
     P a=o+d*t;
     int u=floorf((a.x+14.f)*N/32.f), v=floorf(((tZ<tY)?a.y+18.f:a.z)*N/32.f);
     if(u>=0&&v>=0&&u<N&&v<N)dest[u+v*N+(tZ<tY?N*N:0)]+=w;
     break;
    }
    auto& f=tris[h.i];if(f.ior==0)break;
    active=true;
    P norm=(f.n*(1-h.u-h.v)+f.m*h.u+f.k*h.v).unit();
    float ci=-norm.dot(d);float eta=1.f/f.ior;
    if(ci<0){norm=norm*(-1);ci=-ci;eta=f.ior;}
    float sin2=eta*eta*(1-ci*ci);
    o=o+d*h.dist;
    float ct=sqrtf(max(0.f,1.f-sin2)),rs=(eta*ci-ct)/(eta*ci+ct),rp=(ci-eta*ct)/(ci+eta*ct);
    if(sin2>=1.f||rng.sample()<.5f*(rs*rs+rp*rp))d=d+norm*(2*ci);
    else d=d*eta+norm*(eta*ci-ct);
    w*=.982f; o=o+d*.00017f;
   }
  }
 });
 for(auto& t:tasks)t.join();
 auto out=fopen("maps/irradiance.bin","wb");
 for(int i=0;i<M;i++){
  float u=0;for(auto& b:bins)u+=b[i];
  u*=8.5f*16.f/float(count)*(N/32)*(N/32);fwrite(&u,4,1,out);
 }
 fclose(out);return 0;
}
