collection('06   |   After the downpour')
random.seed(334)
# small spherical caps, with a receding contact angle and a heavier leading edge
def cap(batch,c,u,v,w,r,ratio=1.,height=.7,trail=0.):
    n=16 if r>.085 else 10 if r>.037 else 7
    m=7 if r>.085 else 4 if r>.037 else 3
    phase=U(0,6.28);wind=U(-.13,.13)
    start=len(batch.v);batch.v.append(c+w*(r*height))
    for i in range(1,m+1):
        t=i/m;f=1.34*t
        span=sin(f)/sin(1.34);h=height*(cos(f)-.254)/.771
        for j in range(n):
            a=tau*j/n;cr=cos(a);sr=sin(a);rho=span*(1.+.042*sin(3*a+phase)+.023*sin(5*a-phase))
            tx=rho*cr*(1.-.24*sr*trail)+wind*sr*span
            ty=ratio*rho*sr*(1.+max(0,sr)**4*trail*.54*span)
            b=len(batch.v);d=b+1 if j<n-1 else b+1-n
            batch.v.append(c+r*(u*tx+v*ty+w*h))
            batch.f.append((start,b,d) if i==1 else (b-n,b,d,d-n))
# Camera-near face of the window
pane=material('Old drawn window glass')
q=stretch(coord(),(1,1,.26))
faint=noise(43,5,.57,.3,q)
x,y,z=sep(coord())
patina=noise(113,4,.66,.16,q)
spatter=noise(680.,3,.61,.08)
edge=mathn('MINIMUM',mul(add(z,-.024),24.),mul(add(.067,mul(y,-1.)),26.))
fog=ramp(add(add(edge,mul(patina,.46)),mul(spatter,.22)),(.34,.58),(.62,.24),(.915,.0))
mineral=add(mul(ramp(patina,(.296,1.),(.389,.0)),.043),mul(fog,.41))
n=bump(faint,.0033,.48);n=bump(spatter,.00018,.24,n)
pane_s=N('BsdfGlass',{'Color':(.944,.991,.975,1),'IOR':1.517,'Roughness':add(.006,mul(mineral,.44)),'Normal':n})
pane_s=shader(mineral,pane_s,principled((.26,.231,.165,1),.63,0,n))
done(shadows(pane_s,(.918,.97,.955,1)))
box('3 mm glazing',(PX,-36.45,38.3),(.30,87.,72),pane).visible_shadow=False
window_water=dielectric('Rain    /    exterior pane',1.334,(.978,.996,1),(.92,.976,.95),.008,.00072)
def at(y,z):return V((PX-.151,y,z))
# The trails meander around earlier drops
bead=Batch();flat=Batch();trails=[]
for ii,(y0,z0,length,rad) in enumerate([(-13.,7.,15.,.083),(-11.6,27.25,20,.058),(-9.75,17.94,26,.095),(-6.29,21.25,14,.055),(-3.23,6.25,19,.096),(-2.85,30.4,18,.072),(-.5,18.8,7.,.052),(1.46,12.55,35,.089),(3.75,26.55,15,.038),(-14.8,12.45,29,.071),(-18.23,6.15,23.,.09)]):
    n=int(length*11);pts=[];sizes=[];phase=U(0,6.28)
    rad=rad*option('STREAM',1.0)
    r=rad*U(1.94,3.2)
    for j in range(n):
        t=j/(n-1);z0j=z0+length*t
        y=y0+.088*sin(1.79*z0j)+.05*sin(4.3*z0j+phase)+.021*sin(9*z0j)+.24*sin(z0j*.88+phase)+sin(4*t+phase)*.29
        wr=rad*(.52+.23*sin(12*t+phase)+.23*sin(21*t)+.29*cos(76*t)+.114*sin(148*t+phase))
        wr=max(wr,.006)+r*(1.-t)**130
        sizes.append(wr)
        pts.append(at(y,z0j))
        if j==0:cap(bead,at(y,z0j-.20),-Y,Z,-X,r,1.23,.84,1.3)
    data=[]
    for j,c in enumerate(pts):
        w=sizes[j];data.append([c+Y*(w*k)-X*w*(.28-.34*k*k) for k in np.linspace(-1,1,9)])
        if R()<.21:
            r0=U(.008,.045);cap(flat,c+Y*choice([-1,1])*U(.10,.45),-Y,Z,-X,r0,1.12,.54)
    patch('Rivulet  '+str(ii+1),data,window_water)
    trails+=pts[::7]
for i in range(option('DROPS',1720)):
    y=U(-18,6.54);z=U(2.7,41.4)
    # broader distribution of specks, dried dots and big beads
    r=.008+option('PIN',.099)*R()**4
    if i<29:r=U(.09,.151)
    if i>1700:r*=.67
    if sin(y*.93+z*.48)+.67*cos(y*1.47-z*.89)>.99 and R()<.63:continue
    height=U(.4,.74);c=at(y,z)
    cap(bead,c,-Y,Z,-X,r,U(.86,1.37),height,R()*(.18+2.8*r))
    if r>.09:
        for j in range(random.randint(0,3)):
            cap(flat,at(y+U(-.10,.10),z+r*U(1.75,5.7)),-Y,Z,-X,U(.012,.046),1.29,.54,.24)
bead.draw('Beads of rain',window_water);flat.draw('Splashback',window_water)
