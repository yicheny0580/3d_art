# Cosmos sulphureus   |   one cut stem
random.seed(1016)
collection('04   |   Cosmos sulphureus   •   ray florets')
def petalmat():
    m=material('Tangerine    /   carotene & fine vascular bundles')
    uv=uvcoord();u,v,z=sep(uv);v=add(v,mul(.014,noise(6,2,.58,xyz=uv)))
    cell=noise(94,2,.53,xyz=uv)
    stripe=noise(1.,4,.62,.07,stretch(uv,(3,63,1)))
    main=mathn('SINE',mul(add(v,mul(.035,u)),55.8))
    rib=power(add(.5,mul(.5,main)),10.)
    blush=add(u,add(mul(.16,stripe),mul(.055,main)))
    q=ramp(blush,(0.,(.216,.010,.0006)),(.22,(.66,.044,.001)),(.38,(.95,.173,.001)),(.84,(.965,.398,.005)),(1.,(.951,.501,.023)))
    q=cmul(q,ramp(add(mul(stripe,.72),mul(cell,.28)),(.29,.56),(.48,.94),(.72,1.12)))
    q=mix(mul(rib,.21),q,(.83,.102,.002,1))
    per=N('ObjectInfo',index='Random')
    q=cmul(q,ramp(per,(0,(1,.52,.38)),(1.,(1.,1.09,1.1))))
    n=bump(add(stripe,mul(rib,.37)),.009,.53);n=bump(cell,.002,.52,n)
    base=principled(q,ramp(stripe,(.33,.27),(.61,.48)),0,n,**{'Specular IOR Level':.29,'Sheen Weight':.055})
    trans=N('BsdfTranslucent',{0:cmul(q,(1.16,1.17,.63,1)),'Normal':n})
    done(shader(.48,base,trans))
    return m
orange=petalmat()
stem=herb('Stem   •   sap & ochre',(.016,.023,.004),(.099,.182,.021),(.288,.326,.033),.27)
leaf=herb('Pinnae   •   bronze-green',(.003,.009,.002),(.038,.085,.011),(.135,.23,.014),.29)
bud=herb('Sepals',(.012,.014,.001),(.093,.125,.012),(.187,.272,.069),.26)
ochre=herb('Disc   •   ochre',(.104,.018,.002),(.29,.061,.002),(.70,.23,.008),.2)
nectar=herb('Disc   •   tubular florets',(.21,.041,.0005),(.86,.289,.002),(.99,.56,.012),.32)
anther=herb('Pollen   •   saffron',(.49,.121,.001),(1.,.53,.009),(1.,.865,.111),.19)
# an oblique, slightly downcast face
ctr=view(option('HX',-7.1),option('HD',3.1),option('HZ',20.3))
normal=view(-.385,option('DN',.70),-.70).normalized()
east=(Right-Right.dot(normal)*normal).normalized();north=normal.cross(east).normalized()
def radial(a):return east*cos(a)+north*sin(a)
beads=Batch()
def petal(o,direction,n,length,width,lift,sag,twist,bend,seq,onfloor=False):
    # Corrugated, tridentate ligules. Angular drift near the tip is independent of gravity.
    a0,a1,a2=[U(-pi,pi) for j in range(3)]
    side=n.cross(direction).normalized();pts=[];nt=60;nv=62;tip=U(.064,.119)
    for i in range(nt+1):
        t=i/nt;row=[]
        basew=width*(.078+.925*(sin(2.19*(t**1.05))**.83))
        for j in range(nv+1):
            u=j/nv*2-1
            w=u+.011*sin(a1+u*14+t*7)+.017*sin(a2+u*8+t*3)
            off=basew*w*(1+u*u*(.037*sin(12*t+a0)+.016*sin(29*t+a2)))
            # three little teeth and a sometimes ragged outermost edge
            dent=.0
            for e,h in [(-.32,1.),(.313,.83),(-.842,.31),(.796,.35)]:
                dent+=tip*h*max(.0,1-abs(u-e-.042*sin(a1+e*5))*6.4)**1.4
            end=.162*abs(u)**4+dent+.034*sin(9*u+a2)+.009*cos(26*u+a1)+.004*sin(57*u+a0)
            x=t-end*t**4
            roll=twist*x**1.2+sin(5*x+a0)*.135
            ridges=(.022*sin(w*27.9+1.1*t)+.005*cos(w*73-a1+1.7*t)+.012*sin(w*17+2*x+a1))
            cup=(.16*w*w+(.12*sin(6*w+a1+5*t)+.08*sin(9*w+2*t+a0))*t*t+ridges)*basew
            r=o+direction*(length*(x-bend*x**4))+side*(off*cos(roll)+.11*sin(4.3*x+a2)*x)
            r+=n*(cup+off*sin(roll)+lift*sin(x*2.4)*length*.32)
            r-=Z*(sag*x**2.45)
            row.append(r)
        pts.append(row)
    if onfloor:
        b=min(p.z for row in pts for p in row)
        for row in pts:
            for p in row:p.z=max(.006,(p.z-b)*.7-.046)
    patch(('Fallen   ' if onfloor else 'Ray    ')+str(seq).zfill(2),pts,orange)
    for j in range(14 if not onfloor else 9):
        a=random.randint(19,55);b=random.randint(4,nv-4)
        v1=pts[a+1][b]-pts[a-1][b];v2=pts[a][b+1]-pts[a][b-1];NN=v1.cross(v2).normalized()
        if NN.dot(Front+Z*.19)<0:NN=-NN
        radius=.014+.073*R()**3.3
        beads.oval(pts[a][b]+NN*radius*.49,radius,12,8)
    return pts
rays=[]
for i,(a,l,w,rise,droop,rot,curl) in enumerate([
    (-15,3.52,1.19,-.14,1.37,-.31,.10),(28,3.85,1.36,.16,1.92,-.45,.15),
    (78,3.85,1.37,-.29,1.62,.15,.08),(125,3.82,1.23,.09,1.10,.44,.12),
    (166,3.77,1.29,.28,1.55,-.36,.18),(210,4.11,1.29,-.18,1.32,-.34,.18),
    (255,3.89,1.28,.26,.72,.15,.15),(300,3.94,1.24,-.12,.80,-.37,.14)]):
    g=radial(radians(a))
    rays.append(petal(ctr+.42*g-normal*.10,g,normal,l*1.09,w*1.075,rise,option('SAG',1.)*droop,rot,curl,i))
# green bracts and disk
cup=Batch();cup.oval(ctr-normal*.27,(.68,.68,.33),32,14,east,north,normal);cup.draw('Calyx',bud)
for i in range(10):
    a=(i+.17)*tau/10;g=radial(a);side=normal.cross(g);data=[];bend=U(.6,1.26);length=U(1.,1.48)
    for t in np.linspace(0,1,16):
        base=ctr+g*(.12+length*t)-normal*(.23+.31*(1-t)**3+bend*t*t*.52)
        data.append([base+side*(u*.211*(sin(pi*t)**.75+.016))+normal*(u*u*.069*sin(pi*t)) for u in np.linspace(-1,1,7)])
    patch('Bract  '+str(i),data,bud)
plate=Batch();plate.oval(ctr-normal*.022,(.737,.737,.307),48,16,east,north,normal);plate.draw('Receptacle',ochre)
disc=Batch();tips=Batch();pollen=Batch()
for i in range(204):
    a=i*2.39996;r=.725*sqrt((i+.2)/204)
    g=radial(a);p=ctr+g*r+normal*(.023+.207*sqrt(1-(r/.77)**2))
    axis=(normal+g*.44*r).normalized();e=normal.cross(g);h=axis.cross(e)
    k=U(.082,.185)*(.9+1.3*r)
    disc.reed([p-axis*.07,p+axis*.03,p+axis*(k*.83),p+axis*k],[.038,.053,.054,.042],7)
    q=p+axis*k
    for j in range(5):
        d=e*cos(tau*j/5+a)+h*sin(tau*j/5+a)
        tips.oval(q+d*.043,(.025,.023,.046),6,4,d,axis.cross(d),axis)
    if r>.42:
        q2=q+axis*U(.10,.185)
        pollen.reed([q,q2],[.011,.013],5)
        for j in [-1,1]:
            pollen.oval(q2+j*e*.021,(.016,.016,.039),6,4,e,h,(axis+e*j*.47).normalized())
    else:disc.oval(q+axis*.02,.036,7,4)
disc.draw('Hundreds of small flowers',nectar);tips.draw('Five lobes per floret',anther);pollen.draw('Styles and pollen',anther)
collection('05   |   A bent stem')
st=Batch()
neck=ctr-normal*.43
stempts=[view(-3.62,-.5,1.16),view(-3.21,-.31,3.),view(-2.49,-.12,7.15),view(-1.66,.26,12.45),view(-1.12,.47,15.32),view(-.85,.63,17.05),view(-.92,.89,19.2),view(-1.7,1.13,22.38),view(-2.86,1.25,24.74),view(-3.51,1.32,25.24),view(-3.99,1.39,25.42),view(-4.29,1.48,24.85),view(-4.85,1.52,23.42),neck-normal*.87,neck]
radii=[.186,.18,.168,.161,.158,.171,.148,.13,.119,.112,.092,.107,.113,.146,.227]
sp=spline(stempts,10);rad=spline(radii,10);st.reed(sp,rad,28,.053)
st.draw('The bend   •   cut stem',stem)
# shed petals on the stone
for i,(x,y,a,l,w,tw) in enumerate([(-3.7,-7.15,3.27,3.47,1.26,.14),(1.,-6.99,-.42,3.46,1.09,-.15),(7.14,1.22,2.24,3.18,.93,.43)]):
    petal(V((x,y,0)),V((cos(a),sin(a),0)),Z,l,w,.06,0,tw,.02,9+i,True)
beads.draw('Drops on the ray florets',water)
random.seed(134)
# pinnatifid, sagging, narrow leaves
veinmat=herb('Pinnate midribs',(.014,.025,.002),(.092,.164,.009),(.27,.313,.04),.24)
veins=Batch();spark=Batch()
def pinna(c,d,w,up,curve,index):
    f=d.normalized();side=f.cross(up).normalized()
    lift=U(-.06,.09)
    angle=U(-.83,.83);ph=U(0,6.28);sz=U(.3,1.)
    data=[];mid=[]
    for t in np.linspace(0,1.,26):
        ref=c+d*t+up*(sin(t*pi)*.14+lift*t*t)+curve*t**2.7+side*.1*sin(t*pi)
        mid.append(ref+up*.004)
        width=w*(sin(pi*t)**.76+.025)*(1.33-.72*t)*(.95+.10*sin(17*t+ph))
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
            length=size*U(34.,47.)*(1.-.51*t)
            v=(f*(.74+.51*t)+direction*(1.-.37*t)+up*U(-.25,.30)).normalized()
            bend=(U(.22,.66)*f-Z*U(.48,1.13))*length*.47
            width=size*U(1.48,3.36)*(1.12-.39*t)
            if i<2:
                joint=path[ix]+v*length*.36
                sec=v.cross(up).normalized()
                for sign in [-1,1]:
                    if R()<.8:pinna(joint,(v+sec*sign*.50)*length*.45,width*.56,up,bend*.86,name)
            pinna(path[ix],v*length,width,up,bend,name)
    pinna(path[-2],(path[-1]-path[-3]).normalized()*size*21.,size*1.83,up,-Z*size*6.,name)
axil=sp[49]
sprig([axil,view(.06,.14,17.78),view(1.64,-.24,17.96),view(3.,-.36,17.43),view(4.28,.31,16.35),view(5.05,.64,15.19)],5,.063,Z+Front*.86,-.34,'01')
sprig([axil,view(-1.85,1.49,17.39),view(-2.92,2.31,16.84),view(-3.64,3.61,15.70),view(-3.93,4.27,14.15)],4,.044,Z+Front*.42,.15,'02')
# a small broken node with peeled fibres
fiber=herb('Torn fibres',(.156,.094,.012),(.375,.297,.067),(.64,.59,.29))
tear=Batch()
for i in range(14):
    q=stempts[10]+view(U(-.07,.05),U(-.06,.075),U(-.04,.06))
    d=view(-U(.125,.47),U(-.18,.17),U(.025,.34))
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
spark.draw('Dew held by leaves',water)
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
