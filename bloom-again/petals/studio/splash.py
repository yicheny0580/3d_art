collection('05b  |  After the storm')
random.seed(3453)
orient=option('PA',-2.31)
# first ligule caught by the wet wood. the second has curled up against the glazing bead
groundpetal=petal(V((GX+.68,GY-4.7,.0)),V((cos(orient),sin(orient),0)),Z,3.16,.95,.17,0,-.465,.087,12,True)
petal(V((-9.66,-3.71,0)),V((.22,-.975,0)).normalized(),Z,2.41,.78,.29,.088,.519,.143,13,True)
run('litter')
collection('06b  |   Rain held in the grain')
misting=dielectric('Stormwater  •  contact meniscus',1.333,(.985,.996,1.),(.847,.871,.898),.016)
# Water is confined to shallow depressions under the steel and at the glass foot.
# The exposed fibres out on the board only carry an absorbed stain (see sill.py).
def held_water():
    m=dielectric('At the joint   •   damp timber',1.333,(.941,.968,.993),(.85,.85,.86),.109)
    x,y=np.meshgrid(np.linspace(-10.71,-1.37,410),np.linspace(-9.7,9.4,673))
    d=np.hypot(x-GX,y-GY)
    a=gridpoint[0][2]
    z=readheight(a,((x+12.28)*(a.shape[1]-1)/11.75+.5)/a.shape[1],((y+22)*(a.shape[0]-1)/34.62+.5)/a.shape[0])
    n=fractal(x,y*.318,.235,5,3)
    apron=10.67+x
    dist=np.maximum(.356-apron+.076*n,.183-np.abs(d-3.05)+.041*n)
    # Gentle concave meniscus climbing up the vertical surfaces, falling below the high grain.
    h=-.026+.024*np.exp(-((d-2.922)/.142)**2)+.062*np.exp(-np.maximum(apron,0.)/.184)
    h+=.0023*n
    h-=.106*(np.clip((.111-dist)*5.4,0,1))**1.72
    h-=.16*np.clip((-y-6.2)*.31,0.,1.)
    keep=(h>z-.045)&(dist>-.076)&(d>2.806)
    gridm('Thin wet edge   •   glass and steel',np.dstack((x,y,h)),m,keep[:-1,:-1])
held_water()
# Pinned water on the non-porous glass, and a trace of moisture in petal folds.
def smear(batch,c,u,v,n,rx,ry,height,skew=0.):
    m=6;nn=19;phase=U(-3.14,3.14);idx=len(batch.v)
    batch.v.append(c+n*height)
    for j in range(1,m+1):
        r=j/m
        for i in range(nn):
            a=tau*i/nn
            rad=r*(1.+.079*sin(3*a+phase)+.047*cos(5*a+phase*2)+.03*cos(a*7))
            dx=rx*rad*cos(a)*(1.-skew*sin(a))
            dy=ry*rad*sin(a)
            h=height*(1.-r**2.1)**.79
            p=c+u*dx+v*dy+n*(h-.006*r**9)
            k=len(batch.v);q=k+1 if i<nn-1 else k+1-nn
            batch.v.append(p)
            if j==1:batch.f.append((idx,k,q))
            else:batch.f.append((k-nn,q-nn,q,k))
# A few small pinning sites on the smooth shoulder of the glass, off the waterline
sm=Batch()
random.seed(375)
for i in range(69):
    a=U(-2.51,.18);z=U(1.86,11.51)
    if i<23:a=-1.58+U(-.29,.17);z=U(6.9,10.2)
    r=.012+.079*R()**3
    if i==1:r=.12
    def outer(ang):
        w=3.1+(z-1.29)*.046
        return w+mill(z,ang,w,.18)+drift(ang,z)+.0043*sin(7*ang+z*.9)+.007*sin(4*ang+z*.53)
    n=V((cos(a),sin(a),0.))
    u=Z.cross(n);inc=(outer(a+.002)-outer(a-.002))/.014
    smear(sm,V((GX,GY,z))+n*(outer(a)-.0017),(u+n*inc).normalized(),Z,(n-u*inc).normalized(),r,r*U(1.08,1.771),r*U(.296,.635),.12)
sm.draw('Running down   •   a wet thumbprint',misting)
# A few adhered microbubbles on the submerged cut.
air=dielectric('Trapped air   /   water to air',1./1.333,(1.,1.,1.),(.96,.96,.96),.014)
bb=Batch()
for i in range(53):
    u=U(1.,18.19);j=int(u);a=U(-2.42,.3);r=U(.005,.029)
    bb.oval(sp[j].lerp(sp[j+1],u-j)+SHIFT+V((cos(a),sin(a),0))*(.144+r*.38),r,8,5)
bb.draw('Oxygen on the cut stem',air)
# residual moisture, held in tiny parallel folds of ligules facing the sky
ps=Batch();random.seed(583)
for k in [0,1,2,3,4,5,6,7]:
    for i in range(random.randint(2,6)):
        j=random.randint(31,68);l=random.randint(9,87);p=rays[k][j][l]+SHIFT-Z*option('SHORT',1.68)
        x=(rays[k][j+1][l]-rays[k][j-1][l]).normalized()
        v=(rays[k][j][l+1]-rays[k][j][l-1]).normalized()
        n=x.cross(v).normalized()
        if n.dot(Front)<0:n=-n;v=-v
        r=.015+.071*R()**3
        smear(ps,p,x,v,n,r*U(.93,1.34),r,r*.51)
ps.draw('Drops on the ray florets',misting)

# Rain at the lowest edge, a contact patch on both faces then a sagging pendant.
def pendant(k):
    drop=Batch()
    tip=min(rays[7][-1],key=lambda v:v.z)+SHIFT-Z*option('SHORT',1.68)
    samples=[(-.082,.003,.001),(-.064,.031,.012),(-.045,.051,.027),
             (-.018,.058,.047),(.019,.062,.058),(.056,.079,.074),
             (.091,.087,.084),(.123,.084,.082),(.156,.068,.067),
             (.177,.041,.039),(.185,.021,.02),(.187,.0005,.0005)]
    ring=[]
    for row in spline([V(v) for v in samples],4):
        z,rx,ry=row
        centre=tip+((-z*max(.0,.1-z)*2.67+.015)*Right+.019*Front-Z*z)*k
        p=[]
        for j in range(44):
            a=j*tau/44
            w=(1.+(.021*cos(2*a+.54)+.013*sin(5*a-.7))*min(1.,max(.0,(.1-z)*7.))) * k
            p.append(centre+w*(rx*cos(a)*Right+ry*sin(a)*Front))
        ring.append(p)
    sheet(drop,ring,True)
    drop.f.append(tuple(reversed(range(44))))
    drop.f.append(tuple(range(len(drop.v)-44,len(drop.v))))
    drop.draw('Still hanging   •   last rain',misting)
if option('PENDANT',1.):pendant(option('PENDANT',1.))
