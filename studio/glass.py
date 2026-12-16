run('hand')
# Old canteen glass, clipped oval panels meeting a plain round lip
facets=option('FLUTES',12)
crest=option('CREST',8.87)
taper=option('TAPER',1.87)
belly=option('BELLY',.19)
def mill(z,a,r,rib):
    phase=(facets*a+fluteRot+pi)%tau-pi
    h=(z-crest)/taper
    q=(phase/pi)**2+max(0,h)**2+max(0,(2.3-z)/1.38)**2
    # Shallow concave ground flutes with rounded shoulders 
    return -rib*optionFlute*max(0.,1-q)**1.5 + swell(z)
def swell(z):
    return belly*math.exp(-((z-(crest+.3))/(taper*1.31))**2)
optionFlute=option("FLUTE",.18)
fluteRot=option("ROT",1.1)
collection('03   |   Fluted tumbler   •   waterline')
def dielectric(name,ior,c,shadow,rough=.016,slight=.0007):
    m=material(name)
    fine=noise(88.,3,.53,.2)
    norm=bump(fine,slight,.44)
    if name.startswith('Pressed'):
        old=noise(77.,5,.638,.517,stretch(coord(),(1.,1.,.396)))
        grain=noise(1066.,3,.656,.39)
        stain=ramp(add(mul(old,.636),mul(grain,.364)),(.271,.96),(.366,.17),(.46,.015))
        rough=add(rough,mul(stain,.179))
        norm=bump(grain,.00022,.22,norm)
    refl=N('BsdfGlass',{'Color':(*c,1),'Roughness':rough,'IOR':ior,'Normal':norm},distribution='BECKMANN')
    if name.startswith('Pressed'):refl=usedGlass(m,refl,norm)
    done(refl if name.startswith(('Pressed','Buried','Spring')) else shadows(refl,(*shadow,1)));return m
clear=dielectric('Pressed glass    /    outer face',1.516,(.974,.996,.986),(.69,.76,.73))
water=dielectric('Spring water    /    curved meniscus',1.333,(.981,.996,.994),(.94,.94,.89),.008,.00025)
under=dielectric('Buried interface    /    soda-lime to water',1.516/1.333,(.99,.999,.993),(.94,.94,.91))
def drift(a,z):
    # faint ovality from the mould, pulled streaks in the glass, a slight wave in the lip
    return optionWear*(.0157*sin(3*a+z*.31)+.0062*cos(9*a+z*.37)+.00294*sin(19*a-z*1.05)+.00145*cos(28*a+.861*z)+.0042*sin(2.38*z+2*a))
optionWear=option('HANDMADE',1.11)
def turned(profile,n):
    v=[];f=[];mi=[];coordinate=[]
    for i,(z,r,rib,material_i) in enumerate(profile):
        for j in range(n):
            a=tau*j/n
            rr=r+(mill(z,a,r,rib) if r>ins(z)+.114 and z>1.0 and not material_i else swell(z)*.76 if z>1.29 else 0.)+.0043*sin(7*a+z*.9)+.007*sin(4*a+z*.53)
            ext=r>ins(z)+.114 and not material_i
            top=max(0.,min(1.,(z-12.5)*1.92))
            rr+=drift(a,z)*min(1.,z/.5)*(.87 if not ext else 1.)
            lip=z+.004*sin(a*2+z)+top*(.024*sin(3*a+1.38)+.0146*cos(5*a+.13)+.009*sin(9*a))
            lip-=top*.047*exp(-((a-4.209)/.037)**2)
            v.append((GX+rr*cos(a),GY+rr*sin(a),lip))
            coordinate.append(((j/n-.25)%1.,z/13.26,1. if ext or z>12.93 else .212))
            if i>0:
                k=i*n+j;h=i*n+(j+1)%n
                f.append((k-n,h-n,h,k));mi.append(material_i)
    o=mesh('Mould-blown glass   ·   arched panels',v,f,clear);o.data.materials.append(under)
    o.data.polygons.foreach_set('material_index',np.array(mi,dtype=np.int32))
    uv=o.data.attributes.new('Cylindrical coordinates','FLOAT_VECTOR','POINT')
    uv.data.foreach_set('vector',np.asarray(coordinate,dtype='f').ravel())
    return o
profile=[(.315,.015,0,0),(.31,1.8,0,0),(.23,2.35,0,0),(.08,2.55,0,0),(.013,2.61,0,0),(.009,2.805,0,0),(.056,2.902,.004,0),(.12,2.98,.01,0),(.245,3.032,.025,0),(.37,3.045,.04,0),(.59,3.071,.07,0),(.82,3.078,.112,0),(1.025,3.09,.16,0),(1.29,3.10,.181,0)]
profile+=[(z,3.10+(z-1.29)*.046,.18,0) for z in np.r_[np.linspace(1.36,6.18,31),np.linspace(6.21,11.47,222)]]
profile+=[(11.54,3.575,.177,0),(11.61,3.578,.175,0),(11.68,3.58,.168,0),(11.80,3.591,.134,0),(11.9,3.61,.072,0),(11.98,3.622,.03,0),(12.08,3.63,.002,0),(12.25,3.64,0,0),(12.82,3.661,0,0),(12.96,3.672,0,0)]
for a in np.linspace(0,pi,17):
    profile.append((13.+.10*sin(a),3.571+.102*cos(a),0,0))
WL=option('WL',6.65)
def ins(z):return 2.858+(z-1.5)*.053
profile+=[(12.88,3.465,0,0),(12.52,3.443,0,0),(12.18,3.425,0,0)]
profile+=[(z,ins(z),0,1 if z<WL+.154 else 0) for z in [*np.linspace(12.01,WL+.155,16),*np.linspace(WL+.136,1.69,13)]]
profile+=[(1.47,2.849,0,1),(1.285,2.807,0,1),(1.167,2.706,0,1),(1.076,2.49,0,1),(1.052,2.34,0,1),(1.05,2.24,0,1),(1.094,1.94,0,1),(1.13,1.68,0,1),(1.14,.014,0,1)]
tumbler=turned(profile,688)
v=[(GX,GY,WL)];f=[];n=688
for i,rad0 in enumerate([1.23,2.75,2.83,2.92,3.,3.03,3.06,3.078,3.085,3.094,3.101,3.11,3.118]):
    for j in range(n):
        a=tau*j/n
        r=rad0-3.11+ins(WL+.155)+.76*swell(WL+.155)+.0043*sin(7*a+WL*.9)+.007*sin(4*a+WL*.53)+drift(a,WL+.155)*.87
        k=i*n+j+1;h=i*n+(j+1)%n+1
        v.append((GX+r*cos(a),GY+r*sin(a),WL+.156*exp((rad0-3.11)*28)))
        f.append((k,h,0) if not i else (k-n,k,h,h-n))
mesh('Half full   •   capillary rise',v,f,water)
