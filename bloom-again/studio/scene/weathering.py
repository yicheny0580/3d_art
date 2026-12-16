"""Local wear patterns on steel, glazing compound and bronze."""
def g(x,scale):
    return np.exp(-(x/scale)**2)
def layer(title,area,ref,seed):
    # y,z for vertical surfaces. y,x for the stop top.
    a,b,c,d,res=area
    y,z=np.meshgrid(np.linspace(a,b,int((b-a)*res)+1),np.linspace(c,d,int((d-c)*res)+1))
    scratch=fractal(y,z,.092,seed,3,.67)
    coarse=fractal(y,z,.342,seed+114,4,.64)
    under=fractal(y,z,.874,seed+142,6,.586)
    line=fractal(y,z*.107,.146,seed+69,4,.57)
    distress=.506*coarse+.235*scratch+.32*under
    # A stain from corrosion starts at a joint and travels down the face.
    stain=np.zeros_like(y)
    if ref in ('rail','stile'):
        bead=g(z-2.57,.066)+g(z-2.775,.087) if ref=='rail' else g(y-7.29,.137)
        butt=g(y-gyr,.138)*g(z-1.47,1.36)
        seam=g(z-low,.221)
        bolt=np.hypot(np.maximum(0.,np.abs(y-pin_y)-1.341),np.maximum(0.,np.abs(z-2.165)-.354))
        seat=g(bolt,.12)
        gasket=g(z-1.213,.371) if ref=='rail' else np.maximum(g(y-8.68,.491),g(z-1.213,.371))
        contact=np.clip(.769*gasket+.123*line,0.,1.)
        dust=.246*bead+.617*seam+.668*seat+.466*butt
        for source,start,width,extent in [(gyr-.16,2.87,.132,2.48),(pin_y-1.282,2.08,.065,1.19),
                (pin_y+1.309,2.25,.114,1.46),(5.34,2.665,.087,.85),(7.355,7.327,.078,3.48)]:
            stain+=g(y-source+line*.029,width)*np.clip((start-z)*12.,.0,1.)*g(z-start,extent)
        distress+=1.56*seam+1.83*butt+1.327*seat+.835*bead+.47*stain+.188*g(z-2.,1.4)
        lift=2.308
        chalk=.046
    elif ref=='stop':
        foot=np.exp(-np.maximum(0,z-.059)*2.596)
        join=g(y-8.245,.231)
        ledge=g(z-1.68,.139)
        old_joint=g(z-.531,.078)
        mounting=g(y+2.68,.312)+g(y+7.051,.285)
        stain=.849*mounting*g(z-1.715,1.106)+.184*line
        distress+=1.62*foot+1.064*ledge+.448*old_joint+.763*mounting+.64*join+.185
        contact=ledge*.432
        dust=.86*foot+.286*old_joint+.641*join
        lift=1.825
        chalk=.831
    elif ref=='jamb':
        foot=np.exp(-np.maximum(0,z-1.21)*.431)
        edge=g(y-8.226,.181)+g(y-11.92,.442)
        stain=.104*line+.4*g(y-11.861+.02*line,.172)
        distress+=1.244*foot+1.25*edge+.51*g(z-1.7,.099)
        contact=.3*g(y-8.209,.259);dust=.624*foot+.6*edge
        lift=2.396
        chalk=.437
    else:
        side=g(z+10.69,.092)+g(z+11.68,.114)
        gap=g(np.maximum(0,np.abs(y+4.875)-2.534),.185)
        rim=g(y+7.422,.174)+g(y+2.334,.243)
        heel=g(y-8.21,.43)
        distress+=.82*side+1.41*rim+.94*heel+.53*gap
        contact=g(z+10.778,.175)*.651
        dust=.89*heel+.72*rim+.625*g(z+11.669,.144)
        lift=2.216
        chalk=.783
    loss=distress-lift
    height=.011+.019*g(loss,.441)+.0046*coarse+.0019*scratch+.0028*under
    height+=.013*g(loss,.234)-.0029*contact
    height=np.clip(height,.0019,.054)
    # Paint seated under metal fittings, and burnished flush under the seal.
    if ref in ('rail','stile'):
        height=height*(1.-.898*seat)*(1.-.836*contact)
        coords=np.dstack((inner+height,y,z))
    elif ref=='cap':
        height*=1.-.96*gap
        coords=np.dstack((z,y,1.684+height))[:,::-1]
    else:
        coords=np.dstack((-10.69+height,y,z))
    peel=np.clip(.731+loss*.586,.0,1.23)
    attrib=np.dstack((peel,np.clip(stain,.0,.96),np.clip(dust+.074*line,0.,1.)))
    if ref=='cap':
        attrib=attrib[:,::-1];contact=contact[:,::-1];loss=loss[:,::-1]
    obj=gridm(title,coords,skin_enamel,loss[:-1,:-1]<.957)
    lip(obj,.039)
    for key,kind,field in [('Exposure','FLOAT_VECTOR',attrib),('Chalk','FLOAT',np.full_like(contact,chalk)),('Contact','FLOAT',contact)]:
        v=obj.data.attributes.new(key,kind,'POINT')
        v.data.foreach_set('vector' if kind=='FLOAT_VECTOR' else 'value',field.astype('f').ravel())
def moving_wear():
    layer('Casement   •   lower paint skin',(-18.,gyr-.037,low+.048,glz-.038,52),'rail',278)
    layer('Casement   •   stile paint skin',(gyr+.035,sash_right-.04,low+.047,38.,38),'stile',147)
def fixed_wear():
    layer('Stop   •   paint lifted by damp',(-17.5,11.978,-.045,1.643,49),'stop',417)
    layer('Stop   •   on the ledge',(-18.2,8.23,-11.646,-10.728,56),'cap',156)
    layer('Stop   •   repainted jamb',(8.247,11.926,1.68,38.,28),'jamb',677)

def old_putty():
    # Trace the actual irregular fillet, interpolating its cross section.
    # A contraction check begins at the glass and tails off in the paint.
    r=random.Random(7301)
    lines=Batch();dust=Batch();crumbs=Batch();light=Batch()
    for k in (0,1):
        o=D.objects['Glazing compound   •   '+('sill','jamb')[k]]
        rows=np.array([v.co[:] for v in o.data.vertices]).reshape(-1,6,3)*100.
        def position(along,s):
            i=min(int(along),len(rows)-2)
            f=along-i
            q=rows[i]*(1.-f)+rows[i+1]*f
            j=min(int(s),4)
            return V(q[j]+(s-j)*(q[j+1]-q[j]))
        inward=(X*.66+(Z if k==0 else -Y)*.357).normalized()
        across=(Z if k==0 else -Y)*.842-X*.539
        length=(glt-glz if k else gyr-gyl)
        for n in range(9 if k==0 else 14):
            start=(len(rows)-1)*((1.-r.uniform(.45,17.)/length) if not k else r.uniform(.76,33.)/length)
            slant=r.uniform(-5.9,7.7)
            radius=r.uniform(.0024,.0086)
            finish=r.uniform(1.54,3.39)
            path=[];w=[];drift=0.
            for t in np.linspace(0.,1.,27):
                drift+=r.uniform(-.221,.197)
                pt=position(start+drift+t*slant,4.979-(4.979-finish)*t)
                path.append(pt-inward*.0018)
                w.append(radius*(1.-t**1.72)*r.uniform(.65,1.35)+.00034)
            lines.reed(path,w,6)
        for j in range(179 if not k else 157):
            start=1520*((1.-r.uniform(.083,14.46)/length) if not k else r.uniform(.063,17.61)/length)
            s=4.973-.885*r.random()**2
            pt=position(start,s)
            radius=r.uniform(.004,.026)
            (crumbs if r.random()>.116 else light).oval(pt,(radius*1.76,radius*.781,radius*.54),7,4,Y if k==0 else Z,across,inward)
    lines.draw('Putty   •   shrinkage checks',tar)
    crumbs.draw('Putty   •   grit by the glass',gravel)
    light.draw('Putty   •   exposed whiting',paintchip)
    # Grime held against the edges of the mounting plate, out of reach of a rag.
    for i in range(206):
        z=2.165+r.choice((-1,1))*(.365+r.uniform(-.02,.08))
        y=pin_y+r.uniform(-1.365,1.365)
        a=r.uniform(.0038,.027)
        dust.oval((inner+.014,y,z),(a*.59,a*1.42,a*.86),7,4)
    dust.draw('Stay  •  traces of oil and grit',tar)

def gutter():
    water=dielectric('Under the sash  /  last water in the drain',1.333,(.975,.995,.994),(.917,.934,.984),.047)
    # Pinned, concave water surfaces in the bottom rebate and against the stop.
    # The weep openings interrupt the deeper film.
    for i,(x0,x1,z0) in enumerate([(-13.142,-12.646,.456),(-12.265,-11.69,.56)]):
        x,y=np.meshgrid(np.linspace(x0,x1,36),np.linspace(-17.,9.66,871))
        jitter=fractal(x,y*.47,.224,i+301,5,.635)
        edge=np.minimum(x-x0,x1-x) if i==0 else x1-x
        z=z0+.013+.0036*jitter+.035*np.exp(-edge/.051)
        if not i:
            z-=.125*(g(y-6.04,.854)+g(y+12.6,.809))
        else:
            z-=.151*np.clip(x1-x-.182+.031*jitter+.098*np.cos(y*2.315),0.,1.)
        gridm('Foot  •  concave storm film',np.dstack((x,y,z)),water,z[:-1,:-1]>z0-.008)
    r=random.Random(442)
    grit=Batch();dust=Batch();chips=Batch();drag=Batch()
    for _ in range(890):
        y=r.uniform(-13.,9.429)
        # Leaves wet grit at the sharp inside bend, not uniformly across the bed.
        x=r.choice([-12.655,-13.133])+r.uniform(.0,.101)*(1 if r.random()<.5 else -1)
        a=r.uniform(.006,.047)
        z=.456 if -13.14<x<-12.648 else .56
        if x<-13.14 and (-13.1<y<-12.18 or 5.6<y<6.61):z=.456
        grit.oval((x,y,z+a*.13),(a*.781,a*1.287,a*.638),7,3)
    for _ in range(310):
        # Chipped edges at each end of the screwed-down rail, beyond the sliding shoe.
        y=r.choice([-7.422,-2.331])+r.gauss(0.,.105)
        x=track_x+r.uniform(-.42,.42)
        a=.006+r.random()**2*.036
        (dust if r.random()<.778 else chips).oval((x,y,1.697),(a*.785,a*1.116,a*.416),7,4)
    for _ in range(174):
        y=r.choice([-6.291,-3.457])+r.uniform(-.146,.118)
        x=track_x+r.uniform(-.288,.288)
        a=.007+r.random()**2*.019
        dust.oval((x,y,1.793),(a*.678,a*1.286,a*.538),6,4)
    for _ in range(46):
        # Old marks on the two runners parallel to actual slider travel.
        x=track_x+r.choice((-1.,1.))*r.uniform(.194,.232)
        a=r.uniform(-6.245,-4.49)
        b=a+r.uniform(.089,.772)
        drag.reed([V((x,a,1.937)),V((x+.003,(a+b)*.5,1.949)),V((x,b,1.94))],[.003,.005,.003],5)
    grit.draw('Foot  •  black grit in the gutter',gravel)
    dust.draw('Stay  •  oil at the end stops',tar)
    chips.draw('Stay  •  compressed paint',putty)
    drag.draw('Stay  •  worn runners',rubbed)

def exposed_sill():
    # Terraces of the steel section. The sill falls away from the room.
    skin=material('Folded steel   /   pooled water and zinc bloom')
    p=base_coord()
    b=noise(49.,6,.669,.413,p)
    t=noise(522.,5,.7,.32,stretch(p,(.613,1.,1.)))
    r=noise(1472.,2,.59,.27,p)
    variation=add(mul(.631,b),mul(.369,t))
    w,oxide,scour=sep(N('Attribute',index='Vector',attribute_name='Weather'))
    f=ramp(variation,(.235,(.019,.028,.024)),(.409,(.042,.061,.058)),(.594,(.083,.103,.093)),(.748,(.145,.158,.135)))
    earth=ramp(t,(.286,(.008,.006,.003)),(.466,(.058,.035,.017)),(.75,(.14,.095,.039)))
    f=mix(oxide,f,earth)
    f=cmul(f,ramp(w,(0.,1.0),(.876,.447)))
    f=mix(scour,f,(.124,.143,.137,1.))
    n=bump(b,.051,.483)
    n=bump(t,.023,.584,n)
    n=bump(r,.012,.63,n)
    glaze=bump(b,.002,.327)
    done(principled(f,add(.716,mul(-.276,w)),.216,n,**{
        'Coat Weight':w,'Coat IOR':1.333,'Coat Normal':glaze,'Coat Roughness':add(.081,mul(t,.204))}))
    window_finish.add(skin)
    for group,x1,x2 in [('flashing',-21.92,-14.084),('land',-14.08,-13.158),('inner',-12.63,-11.68)]:
        x,y=np.meshgrid(np.linspace(x1,x2,int(37*(x2-x1))),np.linspace(-16.,9.66,762))
        outer=group=='flashing'
        h0=.454+.822/8.53*(x+13.97) if outer else .56
        n=fractal(x,y,.268,314,4,.691)
        erosion=fractal(x*.229,y,.188,143,4,.684)
        m=fractal(x,y,.053,97,3,.618)
        # Four sill weeps in all, two inside this field of view.
        silt=fractal(x*.48,y,.748,723,4,.631)
        dd=np.maximum(-14.1-x,0.)
        runline=np.minimum(np.abs(y-6.105),np.abs(y+12.64))
        trail=g(runline+.064*erosion+.02*dd*n,.424+.17*dd)
        shoulder=g(runline-.549-.103*dd+.073*erosion,.161+.048*dd)
        joint=g(x+14.121,.189)+g(x+13.127,.117)+g(x+12.655,.073)+g(x+11.717,.235)
        sediment=.158+.537*joint+.103*silt+.062*n+.049*m+.323*shoulder+.062*erosion
        ox=np.clip(sediment-.772*trail,0,1)
        washed=trail*np.clip(.61+.23*erosion-.19*dd,.0,.69)
        # Dry on the crests, glossy on the flat metal still holding storm water.
        tide=.551+.093*silt+.098*erosion+.069*n+.038*m+.592*trail+joint*.247
        damp=np.clip(.134+(tide-.45)*3.235,.0,.924)
        height=.011+.0013*n+.002*silt+.0013*m+.009*ox+.0042*joint
        arr=np.dstack((x,y,h0+np.clip(height,.001,.043)))
        keep=None
        if group=='land':keep=(runline[:-1,:-1]>.528)
        o=gridm('Foot  •  washed '+group,arr,skin,keep)
        lip(o,.026)
        values=o.data.attributes.new('Weather','FLOAT_VECTOR','POINT')
        values.data.foreach_set('vector',np.dstack((damp,ox,washed)).astype('f').ravel())
    dirt=Batch();debris=Batch();dry=Batch()
    rng=random.Random(4151)
    for _ in range(153):
        y=rng.uniform(-14.,9.6)
        if min(abs(y-6.105),abs(y+12.64))<.59:continue
        spread=rng.uniform(.025,.206)
        for _ in range(rng.randint(2,8)):
            xx=-14.105-rng.expovariate(4.7)
            yy=y+rng.gauss(0.,spread)
            a=rng.uniform(.003,.043)
            zz=.454+.822/8.53*(xx+13.97)+.015
            target=dirt if rng.random()<.684 else debris if rng.random()<.917 else dry
            target.oval((xx,yy,zz),(a*1.41,a*.887,a*.494),6,4)
    dirt.draw('Foot  •  grit held by flashing',tar)
    debris.draw('Foot  •  grit from the yard',gravel)
    dry.draw('Foot  •  small lime flakes',paintchip)
