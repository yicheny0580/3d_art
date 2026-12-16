collection('07   |   Through the window')
random.seed(517)
def exterior(o):
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_volume_scatter=False
    return o
def distantmat(name,c,w=1.):
    m=material(name)
    done(N('Emission',{'Color':(*c,1),'Strength':w}))
    m.cycles.emission_sampling='NONE'
    return m
def far(h,d,z):
    return view(h,-64.,z-24.)*d+V((32,-55,24))
def distant(n,h,d,z,width,height,m):
    p=far(h,d,z);vs=[p+Right*(sx*width*d*.5)+Z*(sy*height*d*.5) for sx,sy in ((-1,1),(-1,-1),(1,-1),(1,1))]
    return exterior(mesh(n,vs,[(0,1,2,3)],m,False))
sky=material('Storm clouds  ·   blue hour')
p=coord();x,y,z=sep(p)
q=noise(1.48,4,.63,.18,stretch(p,(1.,1.,1.4)))
q2=noise(3.,3,.52,.2,stretch(p,(1.,1.,.34)))
height=add(.313,add(mul(z,.26),mul(q,.29)))
t=ramp(height,(.04,(.019,.046,.069)),(.31,(.039,.079,.086)),(.48,(.145,.255,.36)),(.60,(.43,.61,.726)),(.74,(.25,.392,.59)),(1.,(.072,.14,.235)),method='B_SPLINE')
t=cmul(t,ramp(add(mul(q,.42),mul(q2,.58)),(.24,.03),(.43,.43),(.59,1.12),(.8,2.37),method='EASE'))
done(N('Emission',{'Color':t,'Strength':option('BLUE',1.14)}));sky.cycles.emission_sampling='NONE'
distant('Blue in the distance',-8.,11.,24,105,85,sky)
# soft optical discs from the distant sun shining on wet leaves
for i,(rgb,count,size) in enumerate([((.08,.141,.153),40,1.65),((.05,.076,.076),38,2.5),((.027,.058,.066),74,.85),((.155,.25,.29),26,.29),((.367,.529,.644),11,.34),((.315,.383,.396),5,.39),((.78,.391,.18),3,.22),((1.59,.827,.371),2,.165)]):
    m=distantmat('Courtyard, layer '+str(i),rgb);b=Batch()
    for j in range(count):
        h=U(-20.5,-5.5);z=U(3.,18.) if i<4 else U(7.8,31.)
        if j%4==0 and i<3:z=U(25.,38.);h=U(-25.,-19.5)
        if i>=5:z=U(9.,18.7)
        if i==7:h,z=[(-14.84,14.1),(-9.09,9.69)][j]
        d=U(7.,9.5)-.53*i
        p=far(h,d,z);r=U(.15,1.)*d*size
        b.oval(p,r,18,12)
    exterior(b.draw('Wet leaves    '+str(i),m))
