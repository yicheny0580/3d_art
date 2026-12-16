# The thin water film has a rounded moving contact line, interrupted at high spots in the stone.
collection('06b  |   On the sill')
rng=np.random.default_rng(2601)
def film():
    ny=558;nx=486
    y,x=np.mgrid[-18.:12.:complex(ny),-10.7:14.8:complex(nx)]
    def randfield(n):
        ii,jj=np.mgrid[0:n-1:complex(ny),0:n-1:complex(nx)]
        a=rng.normal(size=(n+1,n+1))
        i=ii.astype(int);j=jj.astype(int)
        u=ii-i;v=jj-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
        return (1-u)*(1-v)*a[i,j]+u*(1-v)*a[i+1,j]+(1-u)*v*a[i,j+1]+u*v*a[i+1,j+1]
    pools=[(-6.3,-4.,2.8,6.5),(-1.53,-1.43,4.24,3.39),(-2.67,-6.2,2.11,3.04),(1.64,-9.6,2.64,1.76),(3.51,-8.83,1.92,1.27),(6.4,1.5,2.23,1.16),(8.27,1.82,1.,.61),(1.75,-1.2,2.47,2.04),(-7.79,3.36,1.76,3.29),(-7.59,-11.8,1.31,2.57)]
    d=np.maximum.reduce([min(s,t)*(1-np.sqrt(((x-u)/s)**2+((y-v)/t)**2)) for u,v,s,t in pools])
    d+=.54*randfield(15)+.30*randfield(36)+.13*randfield(80)+.066*randfield(164)+.018*randfield(258)
    d=np.minimum(d,(np.hypot(x-GX,y-GY)-2.97)*3.)
    z=.035*np.clip((d+.033)/.22,0.,1.)**.68-.007
    z+=.00075*randfield(18)+.00013*randfield(125)
    z[0,:]=z[-1,:]=z[:,0]=z[:,-1]=-.01
    ok=z>=-.005;f=np.flatnonzero((ok[1:,1:]|ok[1:,:-1]|ok[:-1,1:]|ok[:-1,:-1]).ravel())
    j=f+f//(nx-1)
    faces=j[:,None]+np.array([[0,1,nx+1,nx]])
    idx,inverse=np.unique(faces.ravel(),return_inverse=True)
    pts=np.c_[x.ravel()[idx],y.ravel()[idx],z.ravel()[idx]]
    mesh('Gathering rain    •    a thin film',pts.tolist(),inverse.reshape(-1,4).tolist(),water)
film()
dew=dielectric('Fresh drops    /    lens',1.36,(.961,.982,.973),(.42,.44,.46),.019,.0005)
random.seed(1499)
splashes=Batch()
for i in range(515):
    x=U(-10.5,11.);y=U(-14.,8.)
    if i<175:x=U(-8.6,4.);y=U(-9.,3.)
    if (x-GX)**2+(y-GY)**2<9.6:continue
    if x>4 and i%2:continue
    r=.023+R()**4.5*.229
    if i<42:r*=1.54
    cap(splashes,V((x,y,.002)),X,Y,Z,r,U(.79,1.45),U(.49,.83))
    if r>.09:
        for j in range(random.randint(1,6)):
            a=U(0,tau);d=r*U(1.52,4.23)
            cap(splashes,V((x+d*cos(a),y+d*sin(a),0.)),X,Y,Z,U(.013,.066),U(.82,1.39),U(.31,.7))
splashes.draw('Splashes   •   limestone',dew)
# droplets caught in the flutes
sweat=Batch()
for i in range(333):
    a=U(-2.63,.87)
    z=U(.97,12.87)
    if i>99:z=U(1.,6.3)
    b=20*a+.02*sin(z*1.3+a)
    dr=(.5-.5*cos(b))**.72-.526
    ridgeRadius=3.1+(z-1.29)*.046+dr*(.18 if z<11.61 else .0)+.0043*sin(7*a+z*.9)+.007*sin(4*a+z*.53)
    r=.011+R()**3*.069
    if i<31:r=U(.042,.122)
    n=V((cos(a),sin(a),0.))
    cap(sweat,V((GX,GY,z))+n*(ridgeRadius-.002),Z.cross(n),Z,n,r,U(.85,1.61),U(.41,.81),.23)
sweat.draw('Running down the glass',dew)
air=dielectric('Trapped air   /   water to air',1./1.333,(1,1,1),(.96,.96,.96),.012)
bubbles=Batch()
for i in range(88):
    a=U(-2.59,1.07);z=U(1.65,6.04);r=.006+R()**3*.039
    bubbles.oval(V((GX,GY,z))+V((cos(a),sin(a),0))*(ins(z)-r*.95),r,8,5)
for i in range(38):
    u=U(1.,17.22);j=int(u);a=U(-2.42,.3);r=U(.006,.035)
    bubbles.oval(sp[j].lerp(sp[j+1],u-j)+V((cos(a),sin(a),0))*(.17+.009),r,8,5)
bubbles.draw('Oxygen on the cut stem',air)
# Surface tension at the lowest points
for ob in D.objects:
    if ob.name.startswith(('Drops on','Dew held')):ob.data.materials[0]=dew
hang=Batch()
for k,j in [(7,26),(6,42),(5,23),(0,30)]:
    t=min([p for row in rays[k][-8:] for p in row if (p-ctr).length>1],key=lambda x:x.z)
    r=.127 if k==6 else .078 if k==5 else .097
    hang.oval(t-Z*r*.80,(r,r,1.21*r),24,16)
    hang.reed([t+Z*.028,t-Z*.038,t-Z*r*.74],[.037,.031,r*.61],12)
hang.draw('Still hanging',dew)
def surface_drop(name,shad):
    m=material(name)
    # Two extended sky reflectors, visible only in the curved surface of the beads.
    # Use the reflected view direction to avoid undersampling these highlights.
    n=coord('Normal');inc=coord('Incoming')
    r=vec('REFLECT',stretch(inc,(-1.,-1.,-1.)),n)
    def lobe(direction,k):
        d=N('VectorMath',{0:r,1:V(direction).normalized()},index='Value',operation='DOT_PRODUCT')
        return power(mathn('MAXIMUM',0.,d),k)
    sun=lobe((-.58,.55,.61),65.)
    cloud=lobe((-.85,-.42,.38),11.)
    silver=lobe((.76,.59,.09),35.)
    speck=add(mul(sun,6.7),mul(cloud,1.38))
    light=mix(1.,cmul((1.,.887,.69,1),speck),cmul((.59,.72,1.,1),mul(silver,1.43)),'ADD')
    glass=N('BsdfGlass',{'Color':(.942,.974,.967,1),'Roughness':.013,'IOR':1.338})
    surface=N('AddShader',{0:glass,1:N('Emission',{'Color':light,'Strength':option('DEW',1.066)})})
    done(shadows(surface,(shad,shad,shad,1.)))
    m.cycles.emission_sampling='NONE'
    return m
dew2=surface_drop('Gathering droplets   /   petals',.94)
dew3=surface_drop('Gathering droplets   /   stone',.67)
for o in D.objects:
    if o.name.startswith(('Drops on','Dew held','Still hanging','Running down')):o.data.materials[0]=dew2
    if o.name.startswith(('Splashes',)):o.data.materials[0]=dew3
