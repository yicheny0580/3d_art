# Casement hinge, slotted screws, hand-applied putty and curled paint fragments
random.seed(7841)
collection('02b  |   Casement details')
tar=plain('Iron oxide',(.022,.013,.007),.79,.22)
paintchip=plain('Lifting paint',(.285,.253,.189),.77)
putty=plain('Putty • weathered',(.093,.078,.048),.84)
def bar(name,p,q,r,m,bev=.01):
    cyl=Batch();cyl.reed([V(p),V(q)],[r,r],36)
    o=cyl.draw(name,m)
    if bev:
        mod=o.modifiers.new('Edges','BEVEL');mod.width=bev*.01;mod.segments=3
    return o
# fragmented paint along exposed edges
chips=Batch();spots=Batch()
def fleck(c,u,v,n,r,m):
    idx=len(m.v);m.v.append(c+n*.006)
    for i in range(7):
        a=i*tau/7+U(-.14,.14)
        m.v.append(c+u*(cos(a)*r*U(.51,1.1))+v*(sin(a)*r*U(.27,.57))+n*U(-.01,.012))
        m.f.append((idx,idx+i+1,idx+1+(i+1)%7))
for k in range(390):
    p=V((PX+1.72+R()**3*1.7,U(-17.,10.),.002))
    p.z=floorZ(p.x,p.y)+.004
    fleck(p,Y,X,Z,U(.022,.1),spots if R()<.78 else chips)
for k in range(190):
    p=V((U(-9.,11.),WY-.02-R()**3*.66,.003))
    p.z=floorZ(p.x,p.y)+.004
    fleck(p,X,Y,Z,U(.018,.111),spots if R()<.61 else chips)
chips.draw('Flakes in the rebate',paintchip);spots.draw('Dark enamel showing through',tar)
# A thin dirt seam, caught beneath the frame.
dust=Batch()
for x0,y0,direction,length in [(PX+1.61,-21.,Y,33.45),(-10.7,12.46,X,24.4)]:
    path=[];sizes=[]
    for j in range(414):
        t=j/413
        path.append(V((x0,y0,-.011))+direction*(length*t))
        sizes.append(.063+U(-.018,.019)+sin(12*t)*.012+cos(39*t)*.012)
    dust.reed(path,sizes,8)
dust.draw('Dust under the frame',tar)
# Nails are countersunk, on two battens. Slightly twisted and off their original centres.
nail=material('Nail heads  •  iron and red oxide')
n=noise(691,4,.7);s=noise(272.,6,.61,.17)
done(principled(ramp(add(mul(n,.42),mul(s,.58)),(.24,(.014,.017,.016)),(.42,(.032,.021,.012)),(.53,(.116,.038,.009)),(.66,(.183,.137,.077)),(.78,(.344,.213,.126))),add(.175,mul(.66,n)),.721,bump(n,.023,.72)))
deep=plain('Dirt in the checks',(.009,.005,.002),.872)
gravel=herb('Soil  •  dry flecks',(.008,.005,.002),(.05,.025,.012),(.107,.056,.025),.02,.885)
oxide=Batch();heads=Batch();bark=Batch();crumb=Batch();dust0=Batch();och=Batch();pulp=Batch();grain=Batch()
random.seed(4570)
for j,(u,v,r) in enumerate(spikes):
    z0=floorZ(u,v)
    origin=V((u,v,z0))
    # old hole, rim of powdery rust
    oxide.oval(origin+Z*.069,(r*1.2,r*1.15,.031),16,7)
    if j!=2:
        p=origin+Z*U(.059,.105)
        n=V((U(-.091,.1),U(-.088,.081),1.)).normalized()
        a1=n.orthogonal().normalized();a2=n.cross(a1)
        heads.oval(p,(r,r*.948,.038),21,9,a1,a2,n)
        for i in range(8):
            fleck(p+Z*.035+X*U(-.067,.069)+Y*U(-.063,.065),a1,a2,n,U(.019,.046),oxide)
    for i in range(50):
        a=U(0,tau);k=r*U(1.03,2.33)
        x=u+cos(a)*k;y=v+sin(a)*k
        fleck(V((x,y,floorZ(x,y)+.002)),Y,X,Z,U(.011,.056),oxide if R()<.64 else bark)
# irregular, forked checks along the grain
for k,(xx,yy,l,r) in enumerate(checks):
    for row in range(3):
        path=[];radii=[]
        for j in range(125):
            t=j/124
            u=t if row==0 else .16*row+t*.306
            y=yy+l*u
            deviation=(1 if row==1 else -1)*(.13*t+.08*sin(4.3*t)) if row else 0.
            x=xx+.025*sin(y*2.24+k)+.014*cos(6.8*y)+sin(6.4*u+k)*.057*u+deviation+U(-.009,.009)
            w=r*(.33+sin(t*pi))*U(.6,.94)*(1. if not row else .314)
            path.append(V((x,y,floorZ(x,y)-w*.69+.004)))
            radii.append(w)
        grain.reed(path,radii,5)
    for j in range(18):
        y=yy+l*R();x=xx+U(-.14,.14)
        p=V((x,y,floorZ(x,y)))
        q=p+Y*U(.054,.357)+X*U(-.029,.019)+Z*U(.005,.041)
        pulp.reed([p,q.lerp(p,.47),q],[.016,.012,.003],4)
# flakes and bits of ordinary dirt, clumped by the wet cracks. Keep the wiped centre quiet.
for k in range(312):
    x=U(-10.54,11.3);y=U(-15.,12.23)
    if k<114:x=-10.682+R()**2*1.16
    elif k<184:y=12.34-R()**2*2.38
    elif k<264:x=choice([-.49,7.68])+U(-.25,.261)
    if (x-GX)**2+(y-GY)**2<9.36:continue
    r=U(.016,.115)
    for j in range(random.randint(3,10)):
        px=x+U(-.23,.21);py=y+U(-.44,.59);pz=floorZ(px,py)
        p=V((px,py,pz));size=r*(.31+R()**2)
        if R()<.326:
            group=och if R()>.58 else crumb
            fleck(p+Z*.011,Y,X,Z,size,group)
        else:
            group=dust0 if R()<.71 else crumb
            group.oval(p+Z*(size*.1),(.37*size,.73*size,.36*size),5,3)
# little spalls of raised veneer next to the seam
for k in range(86):
    q=choice([-.53,-.454,7.64,7.727,-10.42]);x=q+choice([-1.,1.])*U(.04,.156)
    y=U(-15,12.3);z=floorZ(x,y);d=U(.1,.48);w=U(.01,.041)
    h=U(.02,.14);pp=V((x,y,z))
    n=len(pulp.v)
    pulp.v.extend([pp-X*w-Z*.016,pp+X*w,pp+Y*d+X*(w*.64)+Z*h,pp+Y*d*1.064+Z*(h*.82)])
    pulp.f.append((n,n+1,n+2,n+3))
softwood=plain('Torn oak fibres',(.208,.121,.052),.72)
for grp,name,ma in [(oxide,'Rust in the grain',nail),(heads,'Square-cut nails',nail),(bark,'Grit  I',deep),(crumb,'Grit  II',gravel),(dust0,'Grit  III',tar),(och,'Loose lime',paintchip),(grain,'Checking',deep),(pulp,'Splinters',softwood)]:grp.draw(name,ma)
