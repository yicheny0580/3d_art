# Cosmos sulphureus   |   one cut stem
random.seed(1016)
collection('04   |   Cosmos sulphureus   •   ray florets')
def petalmat():
    m=material('Tangerine    /   carotene & fine vascular bundles')
    uv=uvcoord();u,v,z=sep(uv);pith=noise(1.,3.,.55,.18,stretch(uv,(3.4,9.4,1.)))
    v=add(v,mul(.054,pith))
    cell=noise(94,2,.53,xyz=uv)
    fibre=N('CombineXYZ',{0:mul(u,4.23),1:mul(v,59.),2:0.})
    stripe=noise(1.,3,.55,.16,fibre)
    vein=noise(1.,4,.58,.22,stretch(fibre,(1.9,1.86,1)))
    main=mathn('SINE',mul(add(v,mul(.035,u)),55.8))
    rib=power(add(.5,mul(.5,main)),10.)
    blush=add(u,add(mul(.125,stripe),mul(.055,main)))
    q=ramp(blush,(0.,(.63,.108,.001)),(.22,(.94,.211,.001)),(.38,(.95,.345,.001)),(.84,(.89,.304,.001)),(1.,(.712,.146,.001)))
    q=cmul(q,ramp(add(mul(stripe,.72),mul(cell,.28)),(.29,.44),(.48,.94),(.72,1.18)))
    q=mix(mul(rib,.23),q,(.731,.124,.002,1))
    wear=ramp(add(mul(.5,vein),mul(pith,.5)),(.321,.6),(.387,.0))
    q=mix(wear,q,(.327,.034,.00081,1))
    q=cmul(q,ramp(vein,(.28,.6),(.446,.96),(.694,1.21)))
    per=N('ObjectInfo',index='Random')
    q=cmul(q,ramp(per,(0,(1,.722,.39)),(1.,(1.,1.09,1.1))))
    n=bump(add(vein,mul(stripe,.66)),.006,.37);n=bump(cell,.002,.52,n)
    base=principled(q,ramp(stripe,(.33,.27),(.61,.48)),0,n,**{'Specular IOR Level':.215,'Sheen Weight':.011})
    trans=N('BsdfTranslucent',{0:cmul(q,(.875,1.12,.21,1)),'Normal':n})
    done(shader(.695,base,trans))
    return m
orange=petalmat()
stem=herb('Stem   •   sap & ochre',(.016,.023,.004),(.099,.182,.021),(.288,.326,.033),.27)
leaf=herb('Pinnae   •   bronze-green',(.003,.009,.002),(.038,.085,.011),(.135,.23,.014),.29)
bud=herb('Sepals',(.012,.014,.001),(.093,.125,.012),(.187,.272,.069),.26)
ochre=herb('Disc   •   ochre',(.104,.018,.002),(.29,.061,.002),(.70,.23,.008),.2)
nectar=herb('Disc   •   tubular florets',(.21,.041,.0005),(.86,.289,.002),(.99,.56,.012),.32)
anther=herb('Pollen   •   saffron',(.52,.155,.001),(1.,.615,.009),(1.,.844,.037),.19)
# an oblique, slightly downcast face
ctr=view(option('HX',-6.98),option('HD',6.31),option('HZ',23.17))
normal=view(-.493,option('DN',.762),-.475).normalized()
east=(Right-Right.dot(normal)*normal).normalized();north=normal.cross(east).normalized()
def radial(a):return east*cos(a)+north*sin(a)
beads=Batch()
def petal(o,direction,n,length,width,lift,sag,twist,bend,seq,onfloor=False):
    # Corrugated, tridentate ligules. Angular drift near the tip is independent of gravity.
    a0,a1,a2=[U(-pi,pi) for j in range(3)]
    side=n.cross(direction).normalized();pts=[];nt=80;nv=98;tip=U(.045,.087)
    for i in range(nt+1):
        t=i/nt;row=[]
        basew=width*(.078+.925*(sin(2.24*(t**1.11))**.83))
        for j in range(nv+1):
            u=j/nv*2-1
            w=u+.011*sin(a1+u*14+t*7)+.017*sin(a2+u*8+t*3)
            off=basew*w*(1+u*u*(.037*sin(12*t+a0)+.016*sin(29*t+a2)))
            # three little teeth and a sometimes ragged outermost edge
            dent=.0
            for e,h in [(-.32,1.),(.313,.83),(-.842,.31),(.796,.35)]:
                dent+=tip*h*max(.0,1-abs(u-e-.042*sin(a1+e*5))*6.4)**1.4
            end=.192*abs(u)**4+dent+.017*sin(9*u+a2)+.009*cos(26*u+a1)+.0046*sin(57*u+a0)+.0026*sin(102*u+a1)
            if seq in (1,3,6,12):end+=.077*max(0,1.-abs(u-.46*sin(seq*4.17))*19.)**1.4
            x=t-end*t**4
            roll=twist*x**1.2+sin(5*x+a0)*.135
            ridges=(.0087*sin(w*27.9+1.1*t+sin(w*7+a1))+.0021*cos(w*53-a1+1.7*t)+.012*sin(w*14+2*x+a1)+.032*sin(w*6+x+a2))
            cup=(.12*w*w+(.058*sin(6*w+a1+5*t)+.045*sin(9*w+2*t+a0))*t*t+ridges)*basew
            r=o+direction*(length*(x-bend*x**4))+side*(off*cos(roll)+.11*sin(4.3*x+a2)*x)
            r+=n*(cup+off*sin(roll)+lift*sin(x*2.4)*length*.32)
            r-=Z*(sag*x**2.45+.031*sin(4*u+2*x+a1)*x**3)
            row.append(r)
        pts.append(row)
    if onfloor:
        b=min(p.z for row in pts for p in row)
        for row in pts:
            for p in row:p.z=max(.006,(p.z-b)*.7-.046)
    patch(('Fallen   ' if onfloor else 'Ray    ')+str(seq).zfill(2),pts,orange)
    return pts
rays=[]
for i,(a,l,w,rise,droop,rot,curl) in enumerate([
    (-14,3.10,1.004,.13,.43,-.21,.035),(28,3.26,1.046,.31,.58,-.22,.069),
    (74,3.03,.99,.12,.35,.16,.05),(119,3.14,1.12,.32,.26,.11,.083),
    (164,3.12,1.09,.20,.44,-.09,.032),(209,3.26,1.03,.41,.51,-.154,.076),
    (255,3.24,1.04,.147,.28,.13,.072),(300,3.12,1.15,.32,.32,-.18,.049)]):
    g=radial(radians(a))
    rays.append(petal(ctr+.241*g-normal*.051,g,normal,l,w*.924,rise,option('SAG',1.)*droop,rot,curl,i))
cup=Batch();cup.oval(ctr-normal*.226,(.421,.421,.245),32,14,east,north,normal);cup.draw('Calyx',bud)
for i in range(8):
    a=(i+.17)*tau/8;g=radial(a);side=normal.cross(g);data=[];length=U(.76,1.05)
    for t in np.linspace(0,1,16):
        base=ctr+g*(.11+length*t)-normal*(.135+.256*(1-t)**3+.196*t*t)
        data.append([base+side*(u*.117*(sin(pi*t)**.71+.016))+normal*(u*u*.064*sin(pi*t)) for u in np.linspace(-1,1,7)])
    patch('Bract  '+str(i),data,bud)
plate=Batch();plate.oval(ctr-normal*.057,(.39,.39,.143),48,16,east,north,normal);plate.draw('Receptacle',nectar)
# Separate golden florets with five triangular lobes and dark, fused anthers
brown=herb('Anther column',(.092,.003,.0002),(.205,.024,.001),(.406,.045,.001),.13)
disc=Batch();tips=Batch();pollen=Batch();columns=Batch()
for i in range(32):
    a=i*2.39996;r=.444*sqrt((i+.21)/32)
    g=radial(a);p=ctr+g*r*.68-normal*.08
    axis=(normal+g*1.21*r).normalized();e=normal.cross(g);h=axis.cross(e)
    k=U(.366,.472)+.245*sqrt(1-(r/.467)**2)
    if i<4:k-=.106
    disc.reed([p,p+axis*.21,p+axis*(k*.83),p+axis*k],[.038,.046,.079,.085],9)
    q=p+axis*k
    for j in range(5):
        d=e*cos(tau*j/5+a)+h*sin(tau*j/5+a);side=axis.cross(d)
        offset=len(tips.v);p1=q+d*.046-axis*.047
        tips.v.extend([p1+side*.057,p1-side*.057,p1+d*.076+axis*.075+side*.034,p1+d*.076+axis*.075-side*.034,p1+d*U(.102,.15)+axis*U(.092,.172)])
        tips.f.extend([(offset,offset+1,offset+3,offset+2),(offset+2,offset+3,offset+4)])
    if i>=4:
        q2=q+axis*U(.137,.239)
        columns.reed([q-axis*.019,q2],[.051,.034],7)
        for side in [-1.,1.]:
            u=q2+axis*.035
            pollen.reed([q2-axis*.016,u,u+axis*.054+e*.047*side],[.019,.015,.006],6)
        for j in range(21):
            pollen.oval(q2+e*U(-.039,.039)+h*U(-.035,.035)+axis*U(-.05,.014),U(.006,.014),6,4)
    else:disc.oval(q+axis*.02,.066,7,4)
disc.draw('Disc florets',nectar);tips.draw('Five lobes per floret',anther);pollen.draw('Styles and pollen',anther);columns.draw('Anther column',brown)
collection('05   |   A bent stem')
st=Batch()
neck=ctr-normal*.43
stempts=[view(-3.62,-.5,1.16),view(-3.21,-.31,3.),view(-2.49,-.12,7.15),view(-1.66,.26,12.45),view(-1.12,.47,15.32),view(-.85,.63,17.05),view(-1.11,.31,19.55),view(-1.91,-.22,22.96),view(-2.95,-.18,25.79),view(-3.61,.42,26.68),view(-4.08,1.42,26.81),view(-4.56,2.47,26.27),view(-5.77,4.43,24.38),neck-normal*.96,neck]
radii=[.158,.146,.148,.139,.142,.157,.125,.103,.09,.083,.065,.078,.093,.102,.17]
sp=spline(stempts,10);rad=spline(radii,10);st.reed(sp,rad,28,.053)
st.draw('The bend   •   cut stem',stem)
# shed petals on the stone
random.seed(134)
# pinnatifid, sagging, narrow leaves
veinmat=herb('Pinnate midribs',(.014,.025,.002),(.092,.164,.009),(.27,.313,.04),.24)
veins=Batch();spark=Batch()
def pinna(c,d,w,up,curve,index):
    f=d.normalized();side=f.cross(up).normalized()
    lift=U(-.06,.09)
    angle=U(-.67,.67);ph=U(0,6.28);sz=U(.3,1.)
    data=[];mid=[]
    for t in np.linspace(0,1.,26):
        ref=c+d*t+up*(sin(t*pi)*.14+lift*t*t)+curve*t**2.7+side*.1*sin(t*pi)
        mid.append(ref+up*.004)
        width=w*(sin(pi*t)**.67+.025)*(.85+.16*t)*(.95+.10*sin(17*t+ph))
        wd=side*cos(t*angle)+up*sin(t*angle)
        data.append([ref+wd*u*width+up*(width*(.31*abs(u)+u*u*(.26*sin(7*t+ph)+.17*cos(15*t+4*u+ph)))) for u in np.linspace(-1.,1.,7)])
    veins.reed(mid,[.011*(1-t**1.3)+.002 for t in np.linspace(0,1,len(mid))],5)
    patch('Leaflet    '+index,data,leaf)
    if R()<.83:
        r=U(.02,.07);spark.oval(mid[random.randint(6,22)]+up*.016,r,10,6)
    if R()<.19:
        r=U(.046,.089);spark.oval(mid[-1]-Z*r*.56,(r,r,r*1.21),14,9)
def sprig(keypoints,count,size,up,phase,name):
    path=spline(keypoints,12);up=up.normalized()
    veins.reed(path,[size*(1-t*.81) for t in np.linspace(0,1,len(path))],10)
    for i in range(count):
        for k in [-1,1]:
            t=(i+.13-.11*k)/(count+.18)
            ix=int((.21+t*.765)*(len(path)-2))
            f=(path[ix+1]-path[ix-1]).normalized()
            side=f.cross(up).normalized();a=phase+.35*sin(t*pi*2+phase)
            direction=k*(side*cos(a)+up*sin(a))
            length=size*U(38.,56.)*(1.-.51*t)
            v=(f*(.74+.51*t)+direction*(1.-.37*t)+up*U(-.25,.30)).normalized()
            bend=(U(.22,.66)*f-Z*U(.37,1.02))*length*.47
            width=size*U(3.95,6.88)*(1.12-.39*t)
            if i<2:
                joint=path[ix]+v*length*.36
                sec=v.cross(up).normalized()
                for sign in [-1,1]:
                    if R()<.8:pinna(joint,(v+sec*sign*.50)*length*.45,width*.76,up,bend*.86,name)
            pinna(path[ix],v*length,width,up,bend,name)
    pinna(path[-2],(path[-1]-path[-3]).normalized()*size*21.,size*4.21,up,-Z*size*6.,name)
axil=sp[49]
sprig([axil,view(-.05,-.43,17.52),view(.79,-1.43,17.76),view(1.91,-2.38,17.21),view(3.35,-3.34,16.64),view(3.83,-3.94,15.86)],4,.061,Z+Front*1.45,-.34,'01')
sprig([axil,view(-1.65,1.41,17.42),view(-2.11,2.34,17.36),view(-3.29,3.83,16.5),view(-4.19,4.76,15.24)],3,.056,Z+Front*1.22,.15,'02')
# a small broken node with peeled fibres
fiber=herb('Torn fibres',(.156,.094,.012),(.375,.297,.067),(.64,.59,.29))
tear=Batch()
for i in range(14):
    q=stempts[10]+view(U(-.07,.05),U(-.06,.075),U(-.04,.06))
    d=view(-U(.052,.196),U(-.18,.17),U(.02,.13))
    tear.reed([q,q+.44*d+Z*.04,q+d-Z*U(.018,.105)],[U(.012,.024),.011,.002],5)
tear.draw('Splintered pith',fiber)
veins.oval(axil,(.19,.185,.228),24,14)
for i in range(2):
    p=axil+Right*.07;i2=i*2-1
    pinna(p,view(i2*.41,.28,.89),.077,Front,view(.22*i2,.18,-.25),'stipule')
veins.draw('Green veins',veinmat)
for i in range(83):
    j=random.randint(36,len(sp)-5);a=U(0,tau);r=.01+.064*R()**5
    n=(sp[j+1]-sp[j-1]).normalized();u=n.orthogonal().normalized()
    q=sp[j]+(rad[j]+r*.44)*(u*cos(a)+n.cross(u)*sin(a))
    spark.oval(q,(r,r,r*1.37),10,7)
# A sparse pubescence picks up the backlight on the stem.
random.seed(17310)
hair_mat=herb('Soft hairs in the low light',(.143,.094,.023),(.274,.299,.068),(.52,.53,.28),.62)
pubescence=Batch()
for i in range(1250):
    u=U(34.5,138.45);j=int(u);frac=u-j
    a=U(-pi,pi)
    n=(sp[j+1]-sp[j]).normalized();axis=n.orthogonal().normalized()
    e=axis*cos(a)+n.cross(axis)*sin(a)
    p=sp[j].lerp(sp[j+1],frac)+e*(rad[j]*(1.-frac)+rad[j+1]*frac-.012)
    k=e*U(.028,.071)-n*U(.014,.059)
    pubescence.reed([p,p+k*.62,p+k+n*.012],[.0028,.002,.00055],4)
pubescence.draw('Pubescence',hair_mat)
dustgrain=Batch()
for i in range(154):
    t=choice(rays);j=int(3+R()**2*26);k=random.randint(5,57)
    a=(t[j+1][k]-t[j-1][k]).cross(t[j][k+1]-t[j][k-1]).normalized()
    if a.dot(Front)<0:a=-a
    dustgrain.oval(t[j][k]+a*.004,U(.005,.015),6,4)
dustgrain.draw('Pollen left by the rain',anther)

for o in D.objects:
    if o.users_collection[0].name.startswith(('04','05')):
        if o.name.startswith(('The bend','Pubescence')):
            for pt in o.data.vertices:
                t=min(1.,max(0.,(pt.co.z-.175)/.072))
                pt.co.z-=option('SHORT',1.68)*.01*t
        elif o.name.startswith(('Splintered',)) or o.users_collection[0].name.startswith('04'):
            o.location.z-=option('SHORT',1.68)*.01
        o.location+=SHIFT*.01
