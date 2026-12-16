# Cosmos sulphureus   |   one cut stem
import json
carved = np.load(SCENE_DIR / 'brushes.npz')
stroke_log = json.loads((SCENE_DIR / 'brushes.json').read_text())
def capture(name,coords):
    pts=np.array(coords, dtype='f')
    return (pts+(option("PULL",.744) if not name.startswith("Leaflet") else option("LEAF",.811))*carved[name].reshape(pts.shape)).tolist()
def label_sculpt(a):
    s=stroke_log[a.name]
    a['Native sculpt strokes']=s['strokes']
    a['Brush pass peak in mm']=s['peak_mm']
    a['Displacement weight at transfer']=option("LEAF",.811) if a.name.startswith("Leaflet") else option("PULL",.744)
    a['Sculpted vertices (> 1 micron)']=s['vertices']
    return a
random.seed(1016)
collection('04   |   Cosmos sulphureus   •   ray florets')
run('lamina')
def petalmat():
    m=material('Tangerine    /   epidermis and scattering tissue')
    uv=uvcoord();u,v,z=sep(uv);pith=noise(1.,3.,.55,.18,stretch(uv,(3.4,9.4,1.)))
    v=add(v,mul(.054,pith))
    cell=noise(94,2,.53,xyz=uv)
    fibre=N('CombineXYZ',{0:mul(u,4.23),1:mul(v,59.),2:0.})
    stripe=noise(1.,3,.55,.16,fibre)
    vein=noise(1.,4,.58,.22,stretch(fibre,(1.9,1.86,1)))
    main=mathn('SINE',mul(add(v,mul(.035,u)),55.8))
    rib=power(add(.5,mul(.5,main)),10.)
    furrow=noise(1.,2.6,.548,.093,stretch(uv,(4.7,17.,1.)))
    # Bundle pigments stretch outwards through the thin gold lip.
    blush=add(add(u,mul(-.15,add(furrow,-.48))),add(mul(.092,stripe),mul(.036,main)))
    q=ramp(blush,(0.,(.18,.014,.0003)),(.17,(.42,.057,.0003)),(.384,(.774,.33,.001)),(.704,(.819,.375,.0013)),(.87,(.73,.172,.0009)),(1.,(.507,.077,.0009)))
    q=cmul(q,ramp(add(mul(stripe,.82),mul(cell,.18)),(.24,.54),(.49,.985),(.77,1.14)))
    q=mix(mul(rib,.266),q,(.68,.159,.001,1))
    streak=ramp(add(mul(.71,furrow),mul(.29,vein)),(.264,.77),(.481,.028),(.557,.011))
    decay=ramp(u,(.44,.29),(.78,.93),(.98,1.))
    q=mix(mul(streak,decay),q,(.417,.038,.00035,1))
    q=cmul(q,ramp(vein,(.21,.66),(.46,.979),(.74,1.144)))
    per=N('ObjectInfo',index='Random')
    q=cmul(q,ramp(per,(0,(1,.802,.39)),(1.,(.966,1.091,1.1))))
    # Hairline transition at bruised tissue, faint rust speckles concentrated
    # on the high points of the tips, plus a much finer epidermal grain.
    p=noise(1.,2.7,.663,.13,stretch(uv,(43.,30.,1.)))
    freckles=ramp(add(add(mul(p,.54),mul(vein,.29)),mul(u,.17)),(.698,.0),(.737,.55),(.771,.94))
    q=mix(freckles,q,(.148,.012,.00028,1))
    edges=mathn('MAXIMUM',u,mathn('ABSOLUTE',add(mul(sep(uv)[1],2.),-1.)))
    lip=ramp(add(edges,mul(p,.042)),(.998,.0),(1.,.63))
    q=mix(mul(lip,ramp(stripe,(.257,.026),(.694,.377))),q,(.79,.398,.035,1))
    q=cmul(q,ramp(add(mul(cell,.57),mul(p,.43)),(.24,.627),(.44,.965),(.69,1.16)))
    n=bump(add(vein,mul(stripe,.462)),.004,.34)
    n=bump(cell,.0026,.52,n)
    # Shrestha et al., Cosmos sulphureus, black-backed D65 reflectance.
    # Map spectral shape to RGB. Normalise at the central orange blade, leaving
    # variation in pigment loading towards the base, veins and damaged margin.
    hue=json.loads((SCENE_DIR / 'spectrum.json').read_text())['relative_hue_clipped']
    q=cmul(q,(1.,hue[1]/.375,1.,1.))
    scale=option('REFLECT',.245)
    q=cmul(q,(scale,scale,scale,1.))
    red,green,blue=sep(q)
    q=N('CombineColor',{0:mathn('MINIMUM',red,.958),1:green,2:blue})
    length=option('MFP',.111)
    tissue=principled(q,ramp(stripe,(.27,.424),(.69,.594)),0,n,**{
         'Subsurface Weight':option('TISSUE',.525),'Subsurface Scale':length*.001,
         'Subsurface Radius':(1.,.59,.16),'Subsurface Anisotropy':.18,
         'IOR':1.4,'Specular IOR Level':.127,'Thin Wall':False})
    tissue.node.subsurface_method='RANDOM_WALK'
    tissue.node.label='Petal tissue  /  random walk'
    done(tissue)
    return m
orange=petalmat()
run('foliage')
bud=herb('Sepals',(.012,.014,.001),(.093,.125,.012),(.187,.272,.069),.26)
# an oblique, slightly downcast face
ctr=view(option('HX',-6.98),option('HD',6.31),option('HZ',23.17))
normal=view(-.493,option('DN',.762),-.475).normalized()
east=(Right-Right.dot(normal)*normal).normalized();north=normal.cross(east).normalized()
def radial(a):return east*cos(a)+north*sin(a)
beads=Batch()
def petal(o,direction,n,length,width,lift,sag,twist,bend,seq,onfloor=False):
    # Corrugated, tridentate ligules. Angular drift near the tip is independent of gravity.
    a0,a1,a2=[U(-pi,pi) for j in range(3)]
    beaten=option("TORN",.68) if not onfloor else 0.
    side=n.cross(direction).normalized();pts=[];nt=80;nv=98;tip=U(.064,.111)
    for i in range(nt+1):
        t=i/nt;row=[]
        basew=width*(.078+.925*(sin(2.24*(t**1.11))**.83))
        for j in range(nv+1):
            u=j/nv*2-1
            w=u+.0025*sin(a2+68*t+19*u)+.011*sin(a1+u*14+t*7)+.017*sin(a2+u*8+t*3)
            off=basew*w*(1+u*u*(.037*sin(12*t+a0)+.016*sin(29*t+a2)+.007*sin(67*t+a0)+.008*cos(43*t+a1)))
            # three little teeth and a sometimes ragged outermost edge
            dent=.0
            for e,h in [(-.32,1.),(.313,.83),(-.842,.31),(.796,.35)]:
                dent+=tip*h*max(.0,1-abs(u-e-.042*sin(a1+e*5))*4.97)**1.16
            end=.204*abs(u)**4+dent+.017*sin(9*u+a2)+.009*cos(26*u+a1)+.0046*sin(57*u+a0)+.0026*sin(102*u+a1)
            if seq in (1,3,6,12):end+=.034*max(0,1.-abs(u-.46*sin(seq*4.17))*14.)**1.3
            if seq==0:end+=beaten*(.078*max(0,1-abs(u+.23)*6.)**.86+.058*min(1.,max(0.,(-.146-u)*5.1)))
            if seq==2:end+=beaten*.11*max(0,1-abs(u-.58)*8.)**.71
            if seq==4:end+=beaten*.26*max(0,1-abs(u-.12)*5.8)**.61
            if seq==5:end+=beaten*.12*max(0,1-abs(u-.12)*4.8)**.53
            if seq in (0,6):end+=.042*abs(u)**2
            if seq==7:end+=beaten*.091*max(0,1-abs(u+.23)*6.)**.72
            x=t-end*t**2.12
            # Taper as a function of the actual distance along the blade.
            # This prevents two neighbouring strips folding through one another.
            off*=((.078+.925*(sin(2.24*x**1.11)**.83))*width/basew)**.84
            taper=min(1.,t*2)*abs(u)**3
            off=off*(1.-taper)+taper*width*(.078+.925*(sin(2.35*x**1.11)**.83))*u*(1.+.026*sin(9*x+a0)+.009*sin(18*x+a1))
            roll=twist*x**1.2+sin(5*x+a0)*.135
            ridges=(.0087*sin(w*27.9+1.1*t+sin(w*7+a1))+.0021*cos(w*53-a1+1.7*t)+.012*sin(w*14+2*x+a1)+.032*sin(w*6+x+a2))
            ridges+=.0018*sin(w*74+1.7*t+cos(w*11+a2))+.0024*sin(43*x+15*w+a0)*abs(w)**2
            cup=(.12*w*w+(.058*sin(6*w+a1+5*t)+.045*sin(9*w+2*t+a0))*t*t+ridges)*basew
            if seq in (0,2,5,7):cup+=beaten*x**2*(.049*sin(10*w+a2)+.178*cos(3.56*w+a1)+.127*w)
            if seq in (4,6,3):cup+=beaten*x**2*(.17*sin(a2+4.31*w)-.194*w)
            r=o+direction*(length*(x-bend*x**4))+side*(off*cos(roll)+.11*sin(4.3*x+a2)*x)
            r+=n*(cup+off*sin(roll)+lift*sin(x*2.4)*length*.32)
            r-=Z*(sag*x**2.45+.031*sin(4*u+2*x+a1)*x**3)
            if seq in (1,4,5,6):r-=Z*beaten*(.122+.174*cos(4*w+seq*1.71))*x**3
            if not onfloor:
                pitch=[-.182,.184,-.109,.157,-.261,.11,-.091,.17][seq]
                if seq in (2,3):r+=n*((1 if seq==3 else -1)*.088*exp(-((t-.277)*4.8)**2))
                r+=n*(pitch*((1.-cos(t*2.8))*.635+.107)+.113*abs(u)**3*sin(2.99*t))
            if seq==2:
                r+=side*(.078*exp(-((t-.262)*6.4)**2)*max(0.,u)**2)
            if seq==3:
                r-=side*(.071*exp(-((t-.254)*6.65)**2)*max(0.,-u)**2)
            row.append(r)
        pts.append(row)
    name=('Fallen   ' if onfloor else 'Ray    ')+str(seq).zfill(2)
    gauze=np.asarray(capture(name,pts))
    # Preserve the character of the strokes while relaxing fine pressure marks.
    for _ in range(3):
        gauze[1:-1,1:-1]=gauze[1:-1,1:-1]*.4+(.15*(gauze[:-2,1:-1]+gauze[2:,1:-1]+gauze[1:-1,:-2]+gauze[1:-1,2:]))
        gauze[-1,1:-1]=gauze[-1,1:-1]*.68+.16*(gauze[-1,:-2]+gauze[-1,2:])
        gauze[1:-1,[0,-1]]=gauze[1:-1,[0,-1]]*.54+.23*(gauze[:-2,[0,-1]]+gauze[2:,[0,-1]])
    pts=[[V(p) for p in row] for row in gauze]
    if onfloor:
        bottom=np.asarray([p.z for row in pts for p in row])
        b=float(np.quantile(bottom,.19))
        for i,row in enumerate(pts):
            for j,p in enumerate(row):
                lip=.058*(i/nt)**6+.134*(1.-i/nt)**7
                if seq==12:
                    lip+=.179*(j/nv)**4+.059*(1.-j/nv)**4
                    lip+=.071*exp(-((j/nv-.74)*12)**2)*(i/nt)**3
                w=.72 if seq==12 else .52
                p.z=floorZ(p.x,p.y)+.0026+max(.0,(p.z-b)*w+lip-.052)
    return closed_ligule(name,pts,seq,onfloor)
rays=[]
for i,(a,l,w,rise,droop,rot,curl) in enumerate([
    (-12.6,3.074,1.06,.17,.56,-.28,.065),(31,3.2,1.081,.31,.49,-.218,.069),
    (74,3.17,1.052,.12,.35,.16,.05),(119,3.27,1.084,.32,.19,.197,.083),
    (164,3.22,1.054,.20,.44,-.177,.032),(210,3.13,1.06,.29,.53,-.16,.084),
    (253,3.13,1.082,.155,.307,.131,.072),(306,3.087,1.164,.32,.32,-.203,.049)]):
    g=radial(radians(a))
    rays.append(petal(ctr+.241*g-normal*.051,g,normal,l,w*.854,rise,option('SAG',1.)*droop,rot,curl,i))
cup=Batch();cup.oval(ctr-normal*.226,(.421,.421,.245),32,14,east,north,normal);cup.draw('Calyx',bud)
for i in range(8):
    a=(i+.17)*tau/8;g=radial(a);side=normal.cross(g);data=[];length=U(.76,1.05)
    for t in np.linspace(0,1,16):
        base=ctr+g*(.11+length*t)-normal*(.135+.256*(1-t)**3+.196*t*t)
        data.append([base+side*(u*.117*(sin(pi*t)**.71+.016))+normal*(u*u*.064*sin(pi*t)) for u in np.linspace(-1,1,7)])
    patch('Bract  '+str(i),data,bud)
run('heart')
collection('05   |   A bent stem')
st=Batch()
neck=ctr-normal*.43
stempts=[view(-3.62,-.5,1.16),view(-3.21,-.31,3.),view(-2.49,-.12,7.15),view(-1.66,.26,12.45),view(-1.12,.47,15.32),view(-.85,.63,17.05),view(-1.11,.31,19.55),view(-1.91,-.22,22.96),view(-2.95,-.18,25.79),view(-3.61,.42,26.68),view(-4.08,1.42,26.81),view(-4.56,2.47,26.27),view(-5.77,4.43,24.38),neck-normal*.96,neck]
radii=[.158,.146,.148,.139,.142,.157,.125,.103,.09,.083,.065,.078,.093,.102,.17]
sp=spline(stempts,10);rad=spline(radii,10)
run('stalk')
random.seed(134)
# pinnatifid, sagging, narrow leaves
veinmat=herb('Pinnate midribs',(.014,.025,.002),(.092,.164,.009),(.27,.313,.04),.24)
veins=Batch();spark=Batch()
axil=sp[49]
run('leaves')
# a small broken node with peeled fibres
fiber=herb('Torn fibres',(.156,.094,.012),(.375,.297,.067),(.64,.59,.29))
tear=Batch()
for i in range(14):
    q=stempts[10]+view(U(-.07,.05),U(-.06,.075),U(-.04,.06))
    d=view(-U(.052,.196),U(-.18,.17),U(.02,.13))
    tear.reed([q,q+.44*d+Z*.04,q+d-Z*U(.018,.105)],[U(.012,.024),.011,.002],5)
tear.draw('Splintered pith',fiber)
veins.oval(axil,(.183,.167,.247),28,19)
# Short vestigial axillary growth, folded into the stem at the node.
for sign in (-1,1):
    h=axil+sign*Right*.094
    v=sign*Right*.166+Z*.426+Front*.043
    veins.reed(spline([h-Z*.123,h+v*.32,h+v*.71+Right*sign*.035,h+v],4),
               spline([.073,.066,.044,.009],4),10,.026)
    for a in (-1.,1.):
        data=[]
        for t in np.linspace(.0,1.,10):
            core=h+float(t)*(v*.8+Front*.08*a)+Right*sign*.1*sin(2.42*t)
            data.append([core+Front*u*.058*sin(t*pi)+Right*sign*u*u*.025 for u in np.linspace(-1,1,7)])
        patch('Axillary bud',data,bud)
veins.draw('Green veins',veinmat)
# A sparse pubescence picks up the backlight on the stem.
random.seed(17310)
hair_mat=herb('Soft hairs in the low light',(.143,.094,.023),(.274,.299,.068),(.52,.53,.28),.62)
pubescence=Batch()
for i in range(1600):
    u=U(34.5,138.45);j=int(u);frac=u-j
    a=U(-pi,pi)
    n=(sp[j+1]-sp[j]).normalized();axis=n.orthogonal().normalized()
    e=axis*cos(a)+n.cross(axis)*sin(a)
    p=sp[j].lerp(sp[j+1],frac)+e*(rad[j]*(1.-frac)+rad[j+1]*frac-.012)
    k=e*U(.021,.063)-n*U(.014,.059)
    pubescence.reed([p,p+k*.62,p+k+n*.012],[.0028,.002,.00055],4)
pubescence.draw('Pubescence',hair_mat)
dustgrain=Batch()
for i in range(119):
    t=choice(rays);j=int(3+R()**2*26);k=random.randint(5,57)
    a=(t[j+1][k]-t[j-1][k]).cross(t[j][k+1]-t[j][k-1]).normalized()
    if a.dot(Front)<0:a=-a
    dustgrain.oval(t[j][k]+a*.004,U(.002,.0071),6,4)
dustgrain.draw('Pollen left by the rain',anther)

for o in D.objects:
    if o.users_collection[0].name.startswith(('04','05')):
        if o.name.startswith(('The bend','Pubescence')):
            for pt in o.data.vertices:
                t=min(1.,max(0.,(pt.co.z-.175)/.072))
                pt.co.z-=option('SHORT',1.68)*.01*t
        elif o.name.startswith(('Splintered','Pollen left')) or o.users_collection[0].name.startswith('04'):
            o.location.z-=option('SHORT',1.68)*.01
        o.location+=SHIFT*.01
