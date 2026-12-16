collection('05b  |  After the storm')
random.seed(3453)
orient=option('PA',-2.31)
# first ligule caught by the wet wood. the second has curled up against the glazing bead
groundpetal=petal(V((GX+.68,GY-4.7,.0)),V((cos(orient),sin(orient),0)),Z,3.16,.95,.17,0,-.465,.087,12,True)
petal(V((-9.66,-3.71,0)),V((.22,-.975,0)).normalized(),Z,2.41,.78,.29,.088,.519,.143,13,True)
collection('06b  |   Rain held in the grain')
misting=dielectric('Stormwater  •  contact meniscus',1.333,(.985,.996,1.),(.847,.871,.898),.016)
def pool():
    # the water has a horizontal free surface, except in the transition to the contact line
    nx,ny=470,956
    x,y=np.meshgrid(np.linspace(-10.71,-.63,nx),np.linspace(-14,11.1,ny))
    puddles=[(GX+.1,GY-.07,3.42,3.47),(-7.31,.06,3.083,2.19),(-5.26,-1.28,2.13,1.16),(-9.79,-2.25,1.026,5.83),(-9.19,-.36,1.802,3.27),(-7.43,-3.85,.72,2.1),(-9.72,-8.76,1.17,1.16),(-3.79,.74,1.56,.51),(-5.3,1.33,.489,.894),(-4.81,-4.06,.486,1.12),(-7.681,-6.9,.38,.77)]
    d=np.maximum.reduce([min(s,t)*(1.-np.hypot((x-u)/s,(y-v)/t)) for u,v,s,t in puddles])
    lo=fractal(x,y,.748,91,5,.61);hi=fractal(x,y*.56,.211,7703,4,.54)
    d+=.245*lo+.094*hi
    foot=np.hypot(x-GX,y-GY)
    d=np.where(foot>2.88,d,np.minimum(d,foot-2.78))
    a=gridpoint[0][2]
    surface=readheight(a,((x+12.28)*(a.shape[1]-1)/11.75+.5)/a.shape[1],((y+22)*(a.shape[0]-1)/34.62+.5)/a.shape[0])
    h=option('DEPTHMM',.436)*.1+.00088*lo+.00027*hi
    h+=.046*np.exp(-((foot-2.895)/.114)**2)+.048*np.exp(-((x+10.658)/.116)**2)
    h-=.121*np.maximum(0,1.-np.clip((d+.08)/.219,0.,1.))**2.88
    # Thin water runs into low spots. Keep the whole contact line below the solid surface.
    h[0,:]=h[-1,:]=-.16
    mesh=gridm('Wet tracks and shallow pools',np.dstack((x,y,h)),misting,(h[:-1,:-1]>surface[:-1,:-1]-.084)&(d[:-1,:-1]>-.183))
    return x,y,h
_,_,poolheight=pool()
def poollevel(x,y):
    if not -10.7<x<-.63 or not -14<y<11:return -.20
    return float(poolheight[round((y+14)*955/25.1),round((x+10.71)*469/10.08)])
# Drops merging into the film. Height limited by wetting in the direction of the grain.
def smear(batch,c,u,v,n,rx,ry,height,follow=False,skew=0.):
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
            if follow:
                foot=floorZ(p.x,p.y)
                p.z+=r**2*(foot-c.z)-.007*r**5
            k=len(batch.v);q=k+1 if i<nn-1 else k+1-nn
            batch.v.append(p)
            if j==1:batch.f.append((idx,k,q))
            else:batch.f.append((k-nn,q-nn,q,k))
random.seed(318)
motes=Batch()
for i in range(132):
    x=U(-10.46,-.79) if i>28 else U(-.26,2.4)
    y=U(-10.42,3.27)
    if math.hypot(x-GX,y-GY)<3.36 or abs(x+.49)<.41:continue
    if math.hypot(x+4.98,y+.638)<1.62:continue
    if math.hypot(x+9.2,y+4.7)<1.53:continue
    if poollevel(x,y)>floorZ(x,y)-.006:continue
    r=.026+.173*R()**3.8
    if i<28:r*=.678
    smear(motes,V((x,y,floorZ(x,y))),X,Y,Z,r,r*U(1.06,2.11),r*U(.22,.44),True,U(-.17,.25))
motes.draw('Wicking along the grain',misting)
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
        return w+mill(z,ang,w,.18)+.0043*sin(7*ang+z*.9)+.007*sin(4*ang+z*.53)
    n=V((cos(a),sin(a),0.))
    u=Z.cross(n);inc=(outer(a+.002)-outer(a-.002))/.014
    smear(sm,V((GX,GY,z))+n*(outer(a)-.0017),(u+n*inc).normalized(),Z,(n-u*inc).normalized(),r,r*U(1.08,1.771),r*U(.296,.635),False,.12)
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

filmdew=Batch()
for i,j,r in [(29,21,.06),(32,33,.088),(36,37,.043),(52,18,.081),(49,21,.045),(52,45,.118),(54,39,.041),(56,22,.034)]:
    a=groundpetal[i][j]
    u=(groundpetal[i+1][j]-groundpetal[i-1][j]).normalized()
    t=(groundpetal[i][j+1]-groundpetal[i][j-1]).normalized()
    smear(filmdew,a,u,t,u.cross(t),r*1.41,r,r*.59)
filmdew.draw('Water in the creases',misting)
