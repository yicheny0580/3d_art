# Longitudinal strands follow the changing tangent through the kink in the stem.
def cortex():
    m=material('Stem   •   green ribs, bruising and pith')
    pos=N('TexCoord',index='Object')
    varying=noise(179.,4.,.56,.32,pos)
    band=N('Attribute',index='Vector',attribute_name='Strand')
    x,y,t=sep(band)
    ribs=noise(1.,3.1,.64,.071,stretch(band,(3.4,3.4,16.)))
    thread=noise(1.,2.3,.59,.15,stretch(band,(12.,12.,43.)))
    lenticel=noise(1054.,2.6,.63,.22,pos)
    color=ramp(add(mul(.46,varying),add(mul(ribs,.333),mul(.207,thread))),
             (.241,(.018,.035,.002)),(.446,(.073,.113,.009)),(.587,(.124,.217,.022)),(.809,(.342,.354,.077)))
    stress=ramp(add(t,mul(.043,lenticel)),(.677,.04),(.714,.11),(.735,.773),(.751,.388),(.772,.019))
    color=mix(stress,color,(.18,.065,.009,1))
    color=cmul(color,ramp(lenticel,(.228,.63),(.33,.89),(.712,1.188)))
    n=bump(thread,.003,.41)
    n=bump(lenticel,.0027,.41,n)
    skin=principled(color,.452,0.,n,**{'Specular IOR Level':.307,'Coat Weight':.058,'Coat Roughness':.27})
    done(shader(.22,skin,N('BsdfTranslucent',{0:color,'Normal':n})))
    return m
def shoot():
    global stem
    stem=cortex()
    strands=[]
    for j,r in enumerate(rad):
        rad[j]=r*(1.+.017*cos(.678*j)+.015*sin(1.431*j)+.01*sin(j*3.11))
        rad[j]*=(1.-.176*exp(-((j-100.3)*1.32)**2)+.073*exp(-((j-98.)*.64)**2))
        for b in range(44):
            a=b*tau/44
            strands.append((sin(a),cos(a),j/(len(rad)-1)))
    st.reed(sp,rad,44,.051)
    # Break the parallel fluting locally. Preserve the axis and the cut.
    for j,p in enumerate(st.v):
        t,k=divmod(j,44)
        p+=(p-sp[t])*(.014*sin(.45*t+k*3.31)+.022*cos(.69*t-k*1.86))
    plant=st.draw('The bend   •   cut stem',stem)
    attr=plant.data.attributes.new('Strand','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',np.array(strands,dtype='f').ravel())
shoot()
