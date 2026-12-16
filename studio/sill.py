# Tongued boards and the nosing. Every point in the upper skin follows the same wear fields as the finish.
collection('02a  |   Timber   •   old sill')
deck=[(-12.28,-.53,.012,.109,.232,.372,.408,.014),(-.454,7.64,.23,.339,.393,.54,option('PATCH',.754),-.029),(7.727,13.7,.524,.599,.235,.341,.265,-.083)]
spikes=[(-1.66,9.65,.127),(.716,9.84,.166),(6.46,9.77,.163),(9.013,9.81,.133),(-9.581,-5.9,.17),(-1.71,-5.87,.143),(.667,-6.063,.122),(6.56,-6.107,.159),(8.91,-5.889,.164),(12.46,-5.854,.163)]
checks=[(-1.677,-5.87,-7.8,.06),(.69,-5.98,3.14,.036),(6.52,9.576,-9.834,.054),(-8.77,-2.126,-9.15,.04),(6.54,-5.93,-11,.032),(11.07,7.13,-11.,.075),(-6.89,-6.73,-9.84,.057),(-2.25,2.2,-5.1,.021),(4.38,-3.27,-14.,.029)]
def makebase(p,n):
    return np.minimum(1,np.maximum(0,p/n))
def decktop():
    worn=greyscale('worn_planks')
    blue=greyscale('blue_painted_planks')
    for j,(left,right,u1,u2,v1,v2,v0,p) in enumerate(deck):
        w=option('DETAIL',1.)
        a,b=np.meshgrid(np.linspace(0,1,int((right-left)*24*w)),np.linspace(-22.,12.62,int(496*w)))
        x=left+a*(right-left)
        s=fractal(x,b,.551,134,4)
        x+=.018*s*np.abs(2.*a-1.)**6
        z1=readheight(blue,v0+b*.0176,v1+(v2-v1)*a)
        z2=readheight(worn,u1+(u2-u1)*a,v0+b*.0152)
        z3=fractal(x,b*.21,.187,672,4)
        dr=np.minimum(a,1.-a)*(right-left)
        rolloff=.123+.022*s+.023*z3
        rim=np.where((a>.51)&(j==2),.357,np.maximum(rolloff,.044))
        top=p-.021+.055*(z1-.56)+.824*(z2-.846)+.016*z3+.009*s
        top+=.025*np.sin(4.62*a+.721*j)+.016*np.sin(b*.61+.415)
        # Repeated rubbing around the foot of the vase
        if j==0:
            d=np.hypot(x-GX,b-GY)
            top*=np.clip((d-2.35)*.58,0,1)*.95+.05
            top-=.006
        top-=rim*np.maximum(0,1.-dr/rim)**2.36
        for xx,yy,r in spikes:
            if xx<left or xx>right:continue
            d=np.hypot(x-xx,b-yy)+.009*z3
            top-=.126*makebase(r+.115-d,.138)
            top-=.015*np.exp(-(d/.44)**2)
        for k,(xx,yy,l,r) in enumerate(checks):
            if xx<left or xx>right:continue
            u=(b-yy)/l
            y=np.clip(u,0,1)
            dx=xx+.025*np.sin(b*2.24+k)+.014*np.cos(6.8*b)+.012*s+np.sin(6.4*y+k)*.057*y
            drop=np.abs(x-dx)/np.maximum(.008,r*(.33+np.sin(y*np.pi))+.011*s)
            top-=.134*(u>0)*(u<1)*np.clip(1.17-drop,0,1)
        o=gridm('Bowed board  '+str(j+1),np.dstack((x,b,top)),stone)
        lip(o,3.64)
        # extra board thickness beyond the foreground, giving the opening its black core
        box('Board return '+str(j),(left+(right-left)/2,-37.5,p-1.94),(right-left-.088,100.,3.3),sapwood,.105)
        gridpoint.append((left,right,top))
gridpoint=[]
def floorZ(x,y):
    for left,right,a in gridpoint:
        if left<=x<=right:
            h,w=a.shape
            u=np.clip((x-left)*(w-1)/(right-left),0,w-1.0001);v=np.clip((y+22)*(h-1)/34.62,0,h-1.0001)
            i=int(u);j=int(v);u-=i;v-=j
            return float((a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v)
    return -.12
def boardgraph():
    global stone,sapwood
    p1='worn_planks';p2='blue_painted_planks'
    stone=material('Old sill   /   pewter-grey enamel over oak')
    p=coord();x,y,z=sep(p)
    # piecewise UV transforms keep differently sized boards in register with the displacement
    for j,(left,right,u1,u2,v1,v2,t,bz) in enumerate(deck):
        q=mul(add(mul(x,100),-left),1./(right-left))
        uv1=getuv(add(mul(q,u2-u1),u1),add(mul(y,1.52),t))
        uv2=getuv(add(mul(y,1.76),t),add(mul(q,v2-v1),v1))
        if j==0:uv,tex2=uv1,uv2
        else:
            select=mathn('GREATER_THAN',x,(left-.032)*.01)
            uv=mix(select,uv,uv1);tex2=mix(select,tex2,uv2)
    uv=vec('ADD',uv,stretch(z,(.81,0,0)));tex2=vec('ADD',tex2,stretch(z,(0.,1.83,0)))
    wd=maskmat(p1,uv);wb=maskmat(p2,tex2)
    d=maskmat(p1,uv,'disp');e=maskmat(p2,tex2,'disp')
    r=maskmat(p1,uv,'rough');s=maskmat(p2,tex2,'rough')
    gr=noise(650.,4,.61,.26,stretch(p,(1,.18,1)))
    thin=noise(147.,6,.72,.43,stretch(p,(1,.34,1)))
    stain=noise(21,6,.73,.37,stretch(p,(1.,.47,.61)))
    fractured=add(add(mul(thin,.414),mul(stain,.39)),add(mul(gr,.19),mul(e,.22)))
    chips=ramp(fractured,(.585,.04),(.613,.87),(.75,1))
    wt=cmul(wd,(1.224,1.064,.916,1))
    coat=cmul(wb,(1.514,1.25,1.052,1.))
    coat=cmul(coat,ramp(wd,(.008,.15),(.102,.86),(.31,1.53)))
    c=mix(mul(option('PAINT',.75),chips),wt,coat)
    split=ramp(add(mul(gr,.46),mul(thin,.54)),(.238,.143),(.363,.721),(.521,1.),(.75,1.12))
    c=cmul(c,split)
    def distance(a,b):
        return N('VectorMath',{0:stretch(p,(1,1,0)),1:(a*.01,b*.01,0.)},index=1,operation='DISTANCE')
    def ring(a,b,r,wt):
        radius=add(mul(distance(a,b),100.),add(mul(thin,.169),mul(stain,.251)))
        radius=mul(radius,.1); r=r*.1
        chalk=ramp(radius,(r-.0021,0),(r+.0042,.91),(r+.0132,.08),(r+.0145,0))
        rust=ramp(radius,(r-.0551,.16),(r-.0212,.33),(r-.0101,.9),(r,.87),(r+.021,.0))
        pat=ramp(add(mul(gr,.42),mul(stain,.58)),(.34,.094),(.482,.632),(.65,.94))
        # An old stain is lost where the grain has been rubbed smooth.
        scuff=add(mul(noise(54.,3,.534,.37,stretch(p,(1.,.71,1.))),.79),mul(thin,.21))
        pat=mul(pat,ramp(scuff,(.328,.026),(.401,.104),(.495,.927),(.64,1.),method='EASE'))
        return mul(mul(rust,wt),pat),mul(mul(chalk,wt),pat)
    for xx,yy,rad,wt in [(3.38,-4.45,4.83,1.04),(3.64,-4.18,4.74,.47),(-5.353,3.74,3.53,.633)]:
        rusty,chalk=ring(xx,yy,rad,wt)
        c=mix(rusty,c,(.039,.017,.0045,1.))
        c=mix(mul(chalk,.442),c,(.556,.46,.317,1))
    # Absorbed moisture. A broken front advances further along the open grain.
    fibres=noise(212.,6,.64,.33,stretch(p,(1.,.093,1.)))
    feather=add(mul(fibres,.319),add(mul(thin,.218),mul(stain,.257)))
    def absorbed(dx,dy,ax,ay):
        disp=stretch(vec('ADD',p,(-dx*.01,-dy*.01,0.)),(ax,ay,0.))
        d=N('VectorMath',{0:disp},index=1,operation='LENGTH')
        return ramp(add(d,feather),(.48,1.),(.72,.965),(.844,.74),(.92,.21),(.998,0.),method='EASE')
    foot=absorbed(GX,GY,13.22,11.77)
    jamb=ramp(add(mul(add(x,.106),15.),feather),(.54,1.),(.81,.81),(.934,.278),(1.,.0))
    pressed=absorbed(-5.20,-.72,32.3,20.15)
    damp=absorbed(-8.84,-.095,15.8,8.36)
    path=absorbed(-8.17,-3.17,52.27,9.01)
    wet=mathn('MAXIMUM',foot,mathn('MAXIMUM',jamb,mathn('MAXIMUM',damp,mathn('MAXIMUM',mul(path,.73),pressed))))
    uptake=mul(wet,ramp(chips,(.01,.99),(.89,.811)))
    c=cmul(c,ramp(uptake,(0.,(1.,1.,1.)),(.344,(.735,.716,.682)),(.671,(.471,.393,.328)),(.989,(.342,.267,.2))))
    stain2=mathn('MINIMUM',add(.125,mul(-1.,y)),add(.108,x))
    c=cmul(c,ramp(add(mul(stain2,23),mul(stain,.6)),(.331,.18),(.71,.816),(.89,1.)))
    n=bump(d,.84,.89);n=bump(e,.11,.70,n);n=bump(add(mul(chips,.38),mul(wd,.735)),.047,.64,n);n=bump(gr,.024,.65,n)
    done(principled(c,mul(mix(chips,r,s),ramp(wet,(.0,.964),(.95,.742))),0,n,**{'Specular IOR Level':.228,'Coat Weight':mul(mul(chips,wet),.083),'Coat Roughness':.326}))
    sapwood=plain('End grain inside the split',(.026,.016,.009),.917)
boardgraph()
decktop()
box('Dark inside the reveal',(0,-32,-34.3),(23,90,64),sapwood)
