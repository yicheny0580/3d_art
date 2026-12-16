# Casement hinge, slotted screws, hand-applied putty and curled paint fragments
random.seed(7841)
collection('02b  |   Casement details')
brass=material('Old brass   /   rubbed back')
b=noise(138,5,.67,.54);a=noise(943,3,.69)
patina=ramp(add(mul(b,.61),mul(a,.39)),(.21,(.026,.041,.026)),(.382,(.041,.039,.024)),(.49,(.129,.073,.028)),(.673,(.42,.292,.093)))
done(principled(patina,add(.114,mul(.49,a)),.69,bump(a,.021,.76)))
tar=plain('Iron oxide',(.022,.013,.007),.79,.22)
paintchip=plain('Lifting paint',(.285,.253,.189),.77)
putty=plain('Putty • weathered',(.093,.078,.048),.84)
def bar(name,p,q,r,m,bev=.01):
    cyl=Batch();cyl.reed([V(p),V(q)],[r,r],36)
    o=cyl.draw(name,m)
    if bev:
        mod=o.modifiers.new('Edges','BEVEL');mod.width=bev*.01;mod.segments=3
    return o
# The hinge is set against the return of the folded sash.
x=PX+1.63;y=7.;zc=5.33
box('Hinge leaf',(x+.09,y+1.28,zc),(.15,2.5,5.71),dark,.071)
box('Hinge leaf under paint',(x+.01,y-.34,zc),(.21,.62,4.94),dark,.067)
bar('Hinge pin',(x+.18,y,zc-2.53),(x+.18,y,zc+2.54),.209,brass)
for i,(l,r) in enumerate([(-2.56,-1.33),(-1.27,1.28),(1.34,2.56)]):
    bar('Hinge knuckle',(x+.18,y,zc+l),(x+.18,y,zc+r),.352 if i==1 else .373,brass if i==1 else dark,.038)
bar('Pin collar',(x+.18,y,zc+2.54),(x+.18,y,zc+2.73),.376,brass,.044)
bolts=Batch()
for j in [-1,1]:
    q=V((x+.18,y+1.48,zc+j*2.08))
    bolts.oval(q,(.081,.25,.25),20,10);a=U(-1.6,1.6)
    box('Slot',q+X*.076,(.022,.397,.054),tar,.011,(a,0,0))
bolts.oval((x+.18,y,zc+2.73),(.37,.37,.138),28,15);bolts.draw('Countersunk brass fasteners',brass)
# uneven lips of old glazing cement
for k in [0,1]:
    data=[]
    for j in range(601):
        d=j*.074
        a=.031*sin(d*2.3)+.027*sin(d*4.4)+.018*sin(d*11.8)+U(-.013,.013)
        b=.039*sin(d*1.22)+.07*sin(d*.75)+.04*cos(d*1.93)
        if k==0:p=V((PX+.138,6.538+a+b,d));axis=Y
        else:p=V((PX+.138,6.54-d,2.588-a+b*.43));axis=-Z
        data.append([p+X*((.373+a)*t)+axis*(.033+.384*t+a*.22) for t in (0.,.14,.73,1.)])
    patch('Glazing compound',data,putty)
# fragmented paint along exposed edges
chips=Batch();spots=Batch()
def fleck(c,u,v,n,r,m):
    idx=len(m.v);m.v.append(c+n*.006)
    for i in range(7):
        a=i*tau/7+U(-.14,.14)
        m.v.append(c+u*(cos(a)*r*U(.51,1.1))+v*(sin(a)*r*U(.27,.57))+n*U(-.01,.012))
        m.f.append((idx,idx+i+1,idx+1+(i+1)%7))
for k in range(109):
    p=V((PX+1.67,U(-19,6.5),U(.02,1.45)))
    for i in range(random.randint(2,7)):
        q=p+Y*U(-.24,.24)+Z*U(-.061,.095)
        fleck(q,Y,Z,X,U(.032,.142),spots if R()<.51 else chips)
for k in range(105):
    p=V((PX+1.71,U(7.03,9.52),U(.1,37.)))
    for i in range(random.randint(2,6)):
        q=p+Z*U(-.35,.31)+Y*U(-.04,.03)
        fleck(q,Z,Y,X,U(.031,.194),spots if R()<.62 else chips)
for k in range(390):
    p=V((PX+1.72+R()**3*1.7,U(-17.,10.),.002))
    fleck(p,Y,X,Z,U(.022,.1),spots if R()<.78 else chips)
for k in range(190):
    p=V((U(-9.,11.),WY-.02-R()**3*.66,.003))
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
