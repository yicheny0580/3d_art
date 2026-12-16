# The transformed casement, its paint and its ironmongery share rest coordinates.
def base_coord():
    return N('Attribute',index='Vector',attribute_name='Before opening')
def save_surface_coordinates():
    for item in list(D.objects):
        if item.type!='MESH' or item.active_material not in window_finish:continue
        m=item.data;v=np.empty(3*len(m.vertices),'f')
        m.vertices.foreach_get('co',v)
        a=np.array(item.matrix_basis)
        xyz=v.reshape(-1,3)@a[:3,:3].T+a[:3,3]
        xyfield(item,'Before opening',xyz)
def toned(name,tone,light):
    ma=material(name)
    p=base_coord()
    low=noise(32.,4,.64,.412,p)
    drag=noise(437,4,.61,.234,stretch(p,(.79,.79,.43)))
    fine=noise(1837.,2,.514,.28,p)
    base=ramp(add(mul(.56,low),mul(.44,drag)),(.287,tone),(.706,light))
    # Pinhole corrosion away from the vulnerable ends is quite rare.
    lacunae=ramp(add(mul(.6,drag),mul(.4,low)),(.22,.997),(.267,0.))
    f=mix(lacunae,base,(.034,.018,.009,1.))
    n=bump(add(mul(lacunae,-.78),drag),.023,.639)
    n=bump(fine,.006,.364,n)
    done(principled(f,add(mul(.34,drag),.267),.061,n))
    return ma
dark=toned('Oxidised bottle-green steel',(.011,.021,.019),(.051,.08,.068))
edge=toned('Rubbed enamel',(.043,.054,.046),(.126,.15,.124))
seal=plain('Black glazing tape',(.008,.012,.01),.62)
# The mineral filler cracks and chalks. Only iron underneath the paint can rust.
cream=material('Glaziers putty   /   linseed and whiting')
p=base_coord();x,y,z=sep(p)
stains=noise(49,5,.69,.327,p)
filt=noise(368.,5,.716,.392,p);grain=noise(1550.,2,.59,.152,p)
d=add(mul(.658,stains),mul(.342,filt))
chalk=ramp(d,(.273,(.046,.032,.018)),(.49,(.148,.123,.082)),(.723,(.259,.219,.157)))
# Ragged overpaint at the heel of the bead, a warm, narrow margin against the glass.
heel=add(mul(add(x,.122),196.),add(mul(.316,filt),mul(.228,stains)))
coat=ramp(heel,(.381,.0),(.484,.942))
pigment=ramp(d,(.256,(.025,.03,.021)),(.476,(.051,.071,.062)),(.75,(.114,.133,.106)))
# Silt takes hold at the inner corner and along the foot where the cloth misses it.
grime=add(mul(add(z,-.026),69.),mul(stains,.416))
albedo=cmul(mix(coat,chalk,pigment),ramp(grime,(.28,(.324,.319,.235)),(.572,(.687,.628,.55)),(.877,(1,1,1))))
n=bump(add(filt,mul(coat,.36)),.032,.612);n=bump(grain,.011,.54,n)
done(principled(albedo,add(.773,mul(coat,-.268)),0.,n))
brass=material('Old brass   /   dark wax and verdigris')
p=base_coord()
b=noise(123,5,.667,.248,p);a=noise(946,4,.632,.34,p)
patina=ramp(add(mul(b,.672),mul(a,.328)),(.211,(.016,.032,.023)),(.35,(.029,.039,.026)),(.459,(.069,.048,.023)),(.59,(.159,.089,.03)),(.76,(.276,.185,.092)))
done(principled(patina,add(.187,mul(.384,a)),.736,bump(a,.009,.51)))
rubbed=material('Bronze   /   polished by travel')
p=base_coord()
grind=noise(2373.,3,.571,.21,stretch(p,(1.,.068,1.)))
c=ramp(grind,(.23,(.121,.07,.027)),(.49,(.298,.174,.068)),(.72,(.465,.296,.139)))
done(principled(c,add(.108,mul(.298,grind)),.882,bump(grind,.0024,.316)))
window_finish={dark,edge,cream,brass,rubbed}
# Each of these values is baked at a vertex on the top coat. They describe
# distance to a bare patch, dried runoff, trapped dust and gasket contact.
def top_coat():
    mat=material('Rolled enamel   /   salt blisters, gasket and runoff')
    p=base_coord()
    rough=noise(1297,3,.603,.27,p)
    brush=noise(461,4,.69,.285,stretch(p,(1.,.64,.8)))
    wet=noise(244.,4,.64,.28,stretch(p,(1.,1.,.129)))
    t=noise(38.,5,.726,.215,p)
    v=add(mul(t,.53),mul(brush,.47))
    chroma=N('Attribute',index='Fac',attribute_name='Chalk')
    a=ramp(v,(.23,(.012,.021,.017)),(.54,(.036,.067,.056)),(.745,(.082,.114,.092)))
    b=ramp(v,(.23,(.062,.059,.036)),(.45,(.127,.141,.105)),(.74,(.251,.251,.201)))
    c=mix(chroma,a,b)
    d,w,dust=sep(N('Attribute',index='Vector',attribute_name='Exposure'))
    damage=add(mul(d,.717),mul(rough,.283))
    ooze=mul(w,ramp(wet,(.21,.222),(.62,.95)))
    c=mix(ooze,c,(.088,.038,.013,1))
    c=cmul(c,ramp(dust,(.0,(1.,1.,1.)),(.45,(.631,.565,.447)),(1.,(.317,.206,.148))))
    # Primer, then rust-brown mill scale. The value also drives micro-relief.
    primer=ramp(damage,(.666,0.),(.73,.97))
    bare=ramp(damage,(.738,0.),(.83,1.))
    red=ramp(add(mul(brush,.71),mul(rough,.29)),(.243,(.017,.012,.008)),(.446,(.058,.025,.012)),(.658,(.168,.049,.012)),(.811,(.249,.123,.061)))
    under=ramp(brush,(.253,(.064,.043,.024)),(.531,(.143,.109,.063)),(.697,(.242,.203,.159)))
    c=mix(primer,c,under);c=mix(bare,c,red)
    rub=N('Attribute',index='Fac',attribute_name='Contact')
    c=cmul(c,ramp(rub,(0,1.),(.462,.73),(1.,.535)))
    reflect=add(add(mul(.269,brush),.319),add(mul(.294,primer),mul(-.187,rub)))
    base=bump(add(mul(.318,brush),mul(-.668,primer)),.036,.8)
    n=bump(rough,.009,.672,base)
    done(principled(c,reflect,add(.033,mul(.261,bare)),n))
    return mat
skin_enamel=top_coat()
window_finish.add(skin_enamel)
