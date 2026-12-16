# Rolled sheet. Both sides share the bow, but separate fine striations make the
# transmitted roofline move independently of the reflected room.
def profilePane(y,z,outer):
    a=np.sin
    ease=np.clip((6.54-y)*.46,0.,1.)*np.clip((z-2.41)*.33,0.,1.)
    w=.047*a(y*.604+z*.118)+.068*a(.234*z-.219*y+1.12)
    w+=.0133*a(1.28*y-.34*z+1.98)+.004*a(2.7*y+.13*z+.41*a(z*1.041))
    v=.0061*a(y*1.74+.86*a(.63*z))+.0049*a(1.32*z-.94*y-.5)+.0024*a(4.15*y-.132*z+.21*a(z*1.49))
    return (.18+ease*.82)*option('WARP',.52)*(w+v*outer*option('WEDGE',.76))
def xyfield(o,label,xyz):
    m=o.data
    a=m.attributes.new(label,'FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',np.asarray(xyz,dtype='f').ravel())
def oldpane():
    p=N('Attribute',index='Vector',attribute_name='Sheet position')
    q=stretch(p,(1,1,.226))
    x,y,z=sep(p)
    streak=noise(111,4,.68,.24,q)
    residue=noise(51.,6,.71,.32,p)
    fine=noise(442,4,.68,.175,p)
    dust=noise(1220.,2,.65,.68,p)
    wrinkles=noise(248.,4,.51,.14,stretch(p,(1,1,.118)))
    dirt=noise(218.,6,.715,.48,stretch(p,(1.,1.,.713)))
    sepia=mul(noise(18,4,.63,.316,p),.347)
    # Two bands of trapped putty, dust and old salt along the bottom and the stile
    edge=mathn('MINIMUM',mul(add(z,-.024),31),mul(add(.066,mul(y,-1.)),46.))
    salts=ramp(add(edge,add(mul(streak,.49),mul(dirt,.62))),(.41,1.),(.619,.58),(.863,.245),(1.,0.))
    grit=ramp(add(mul(fine,.47),mul(dust,.53)),(.163,1.),(.275,.45),(.311,.0))
    flakes=ramp(add(mul(fine,.41),mul(dirt,.59)),(.28,.89),(.359,0.))
    f=add(mul(streak,.426),add(mul(dirt,.212),mul(residue,.362)))
    r=ramp(f,(.28,.45),(.34,.16),(.459,.06),(.528,.014),(.645,.0))
    # Wiping arcs left by a rag on the interior side
    d=N('VectorMath',{0:stretch(p,(0.,1.,1.)),1:(0.,-.139,.139)},index=1,operation='DISTANCE')
    radius=add(mul(d,4.),mul(residue,.033))
    swath=ramp(radius,(.27,.104),(.379,.07),(.391,.275),(.434,.021),(.667,.017),(.723,.316),(.761,.046),(.876,.14),(.909,.245),(1.,0.))
    h=noise(54.,3,.71,.71,getuv(mul(radius,3.1),mul(z,1.46)))
    track=mul(swath,ramp(h,(.297,.867),(.478,.16),(.609,.048),(.67,.361)))
    mist=add(add(r,track),add(mul(grit,.41),mul(flakes,.49)))
    dirtmask=mul(option('GRIME',1.),add(mul(salts,.86),mist))
    patch=ramp(dirtmask,(0,.0),(.045,.004),(.168,.058),(.433,.255),(.721,.512),(1.,.76))
    haze=ramp(dirtmask,(0.,.006),(.097,.024),(.281,.074),(.52,.137),(1.,.221))
    n=bump(wrinkles,.00173,.58);n=bump(dust,.00041,.31,n)
    stain=ramp(add(mul(dirt,.715),mul(dust,.285)),(.21,(.018,.011,.006)),(.378,(.124,.092,.051)),(.534,(.268,.208,.133)),(.761,(.476,.391,.258)))
    panes=N('BsdfGlass',{'Color':(.928,.994,.97,1),'IOR':1.518,'Roughness':haze,'Normal':n},distribution='BECKMANN')
    grime=principled(stain,.724,0,bump(fine,.009,.37))
    done(shadows(shader(patch,panes,grime),(.919,.966,.952,1.)))
    # Vertices become denser in the filmed part of the pane
    y,z=np.meshgrid(np.r_[np.linspace(-79.95,-15.,87,endpoint=False),np.linspace(-15.,6.91,198)],np.r_[np.linspace(2.39,38.42,291,endpoint=False),np.linspace(38.42,70.4,47)])
    for i,k in enumerate([1.,-1.]):
        x=PX+k*.15+profilePane(y,z,(.094 if not i else -.906))
        points=np.dstack((x,y,z))[:,::int(k),:]
        o=gridm('3 mm glazing   •   '+('room side' if not i else 'rain side'),points,pane)
        xyfield(o,'Sheet position',points*.01)
        o.visible_shadow=False
oldpane()
def followPane(o):
    m=o.data;v=np.empty(3*len(m.vertices),'f')
    m.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    v[:,0]+=.01*profilePane(v[:,1]*100.,v[:,2]*100.,-.906)
    m.vertices.foreach_set('co',v.ravel());m.update()
def weatherPane():
    for o in list(col.objects):
        if o.name.startswith(('Beads','Splashback','Rivulet')):followPane(o)
    # Specks on the near side of the pane and deposits where the putty meets the glass
    grit=Batch();pale=Batch()
    random.seed(200064)
    for i in range(1890):
        y=U(-7,6.55);z=U(2.486,32.15);r=.004+.036*R()**3
        if i<512:y=6.568-R()**2.64*1.87;r*=1.5
        elif i<945:z=2.46+R()**2.67*2.35;r*=1.73
        elif i<1160:y=1.73+U(-.571,.906);z=21.1+U(-.86,2.07);r*=.41
        elif i<1485:y=U(-3.1,3.5);z=U(3.,9.76);r*=.84
        elif R()<.44:continue
        x=PX+.15+profilePane(y,z,.094)
        p=V((x+.0017,y,z))
        a=U(-.44,.59)
        fleck(p,Z+Y*a,Y-Z*a,X,r,grit if R()<.63 else pale)
    grit.draw('Pinned dust and grit',gravel);pale.draw('Lime on glass',putty)
    # A separate bottom rail and weather lip are visible behind the stationary frame.
    box('Foot • lower casement rail',(PX-.08,-36.67,1.635),(1.13,86.6,1.43),dark,.091)
    box('Foot • water bar',(PX-.05,-36.67,2.128),(1.46,86.6,.153),edge,.06)
    box('Foot • outer bead',(PX-.11,-36.67,.92),(1.32,86.6,.27),edge,.072)
