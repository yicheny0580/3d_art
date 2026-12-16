# Parametric surfaces. Coordinates in centimetres, all radii in cm too.
X=V((1,0,0)); Y=V((0,1,0)); Z=V((0,0,1))
Right=V((.8645,.5029,0)); Front=V((.5029,-.8645,0))
def view(x,d,z):return x*Right+d*Front+z*Z
class Batch:
    def __init__(self): self.v=[];self.f=[]
    def draw(self,name,mat):
        return mesh(name,self.v,self.f,mat) if self.v else None
    def oval(self,c,r,n=10,m=6,ax=X,ay=Y,az=Z):
        c=V(c)
        if type(r) in (float,int):r=(r,r,r)
        vx=ax*r[0];vy=ay*r[1];vz=az*r[2]
        sides=[vx*cos(j*tau/n)+vy*sin(j*tau/n) for j in range(n)]
        begin=len(self.v);self.v.append(c-vz);end=begin+1+(m-1)*n
        for i in range(1,m):
            a=i*pi/m
            p=c-vz*cos(a)
            for j in range(n):
                a0=len(self.v);a1=a0+1 if j<n-1 else a0+1-n
                self.v.append(p+sides[j]*sin(a))
                self.f.append((begin,a1,a0) if i==1 else (a0-n,a1-n,a1,a0))
                if i==m-1:self.f.append((a0,a1,end))
        self.v.append(c+vz)
    def reed(self,pts,rs,n=8,ridge=0):
        # Minimum-rotation moving frame
        pole=(pts[1]-pts[0]).orthogonal().normalized()
        for i,p in enumerate(pts):
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            side=tangent.cross(pole).normalized();pole=side.cross(tangent).normalized()
            rad=rs[i] if type(rs)!=float else rs
            for j in range(n):
                a=j*tau/n; b=len(self.v);d=b+1 if j<n-1 else b+1-n
                self.v.append(p+(cos(a)*pole+sin(a)*side)*rad*(1+ridge*sin(7*a)))
                if i:self.f.append((b-n,d-n,d,b))
        self.f.append(tuple(reversed(range(len(self.v)-n*len(pts),len(self.v)-n*len(pts)+n))))
        self.f.append(tuple(range(len(self.v)-n,len(self.v))))
def patch(name,data,mat,thickness=0.):
    f=[];uv=[];v=[];nu=len(data)-1;nv=len(data[0])-1
    for i,pts in enumerate(data):
        for j,pt in enumerate(pts):
            t=len(v);v.append(pt);uv.append((i/nu,j/nv))
            if i*j:f.append((t-nv-2,t-1,t,t-nv-1))
    o=mesh(name,v,f,mat,True,uv)
    if thickness:
        b=o.modifiers.new('Thickness','SOLIDIFY');b.thickness=thickness*.01;b.offset=0
    return o
def spline(pts,steps=10):
    a=pts[:1]+pts+pts[-1:];out=[]
    for v0,v1,v2,v3 in zip(a,a[1:],a[2:],a[3:]):
        for j in range(steps):
            t=j/steps
            out.append(v1+((v2-v0)+(2*v0-5*v1+4*v2-v3+(3*v1-v0-3*v2+v3)*t)*t)*(.5*t))
    return out+pts[-1:]
def herb(name,low,hi,pale,trans=.25,rough=.44):
    m=material(name)
    n=noise(100.,5,.62,.17);fine=noise(980.,3,.61)
    q=ramp(add(mul(n,.78),mul(fine,.22)),(.24,low),(.49,hi),(.76,pale))
    norm=bump(fine,.004,.5)
    done(shader(trans,principled(q,rough,0,norm,**{'Coat Weight':.16,'Coat Roughness':.19}),N('BsdfTranslucent',{0:q,'Normal':norm})))
    return m
