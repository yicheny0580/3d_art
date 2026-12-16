# Centimetre-scale relief. Coherent ridges in the scans are resampled for the actual mesh.
def gridm(name,v,mat,keep=None,flat=False):
    a,b=v.shape[:2]
    i=np.arange(a*b,dtype='i').reshape(a,b)[:-1,:-1]
    faces=(i if keep is None else i[keep]).reshape(-1,1)+np.array([0,1,b+1,b],dtype='i')
    m=D.meshes.new(name)
    v=(v*.01).astype('f').ravel()
    m.vertices.add(a*b);m.vertices.foreach_set('co',v)
    n=len(faces)
    m.loops.add(4*n);m.polygons.add(n)
    m.loops.foreach_set('vertex_index',faces.ravel())
    m.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype='i'))
    if not flat:m.polygons.foreach_set('use_smooth',np.ones(n,dtype=bool))
    m.update(calc_edges=True)
    if mat:m.materials.append(mat)
    return obj(name,m)
def greyscale(name):
    im=D.images.load(os.path.abspath('maps/'+name+'_disp.jpg'),check_existing=True)
    im.colorspace_settings.name='Non-Color'
    w,h=im.size;field=np.empty(w*h*4,'f');im.pixels.foreach_get(field)
    return field.reshape(h,w,4)[:,:,0].copy()
def readheight(a,u,v):
    h,w=a.shape
    x=(u*w-.5)%w;y=(v*h-.5)%h
    i=x.astype(int)%w;j=y.astype(int)%h;du=x-i;dv=y-j
    return (1-dv)*((1-du)*a[j,i]+du*a[j,(i+1)%w])+dv*((1-du)*a[(j+1)%h,i]+du*a[(j+1)%h,(i+1)%w])
def fractal(x,y,pitch,seed=13,octaves=4,fall=.61):
    rng=np.random.default_rng(seed);value=0
    for k in range(octaves):
        u=(x/pitch)%255;v=(y/pitch)%255
        i=u.astype(int);j=v.astype(int);du=u-i;dv=v-j
        du=du*du*(3-2*du);dv=dv*dv*(3-2*dv)
        a=rng.standard_normal((256,256))
        value+=fall**k*((1-dv)*((1-du)*a[j,i]+du*a[j,i+1])+dv*((1-du)*a[j+1,i]+du*a[j+1,i+1]))
        pitch*=.492
    return value
def lip(m,d=.038):
    t=m.modifiers.new('Broken edge','SOLIDIFY');t.thickness=.01*d;t.offset=-1
    t.use_rim_only=True
def plaster():
    w=option('DETAIL',1.)
    x,z=np.meshgrid(np.linspace(-12.,24.,int(590*w)),np.linspace(-.4,39.5,int(675*w)))
    crk=readheight(greyscale('peeling_painted_wall'),.0105*x+option('MAP',.659),.0105*z+.456)
    st=readheight(greyscale('blue_plaster_weathered'),.0161*x+.595,.0161*z+.14)
    fn=fractal(x,z,3.27,44,6,.66)
    patchy=fractal(x,z,.47,899,4,.73)
    height=.032*fn+.52*(st-.49)+np.clip(2.13*(crk-.526),-.132,.089)+.005*patchy
    # Old salts lift the paint, chiefly near the damp foot of the return.
    b=fractal(x,z,1.41,111,6,.63)
    m=b+.23*patchy+.17*fn-.4*height
    m+=1.23*np.exp(-z/2.02)+1.06*np.exp(-(x+10.4)/1.45)
    m+=.72*np.exp(-((x-9.)**2/13+(z-27.1)**2/40))+.57*np.exp(-((x+4.)**2/7+(z-13.)**2/11))
    m-=.44*np.exp(-((x-3.)**2/22+(z-9.)**2/18))
    dist=option('LOSS',2.88)-m
    lifted=(.046+.023*np.cos(patchy*1.72))*np.exp(-(dist/.43)**2)
    y=WY-height
    skin=gridm('Limewash  •  cupped edges',np.dstack((x,y-lifted,z)),wall,dist[:-1,:-1]>0)
    lip(skin,.168)
    base=material('Old lime   •   exposed aggregate')
    n=noise(343,5,.68,.2);g=noise(1278,3,.71)
    c=ramp(add(mul(n,.71),mul(g,.29)),(.24,(.051,.032,.017)),(.45,(.169,.137,.092)),(.68,(.353,.313,.23)),(.79,(.471,.421,.309)))
    done(principled(c,.86,0,bump(g,.045,.67,bump(n,.123,.81))))
    recess=y+.083+.012*patchy
    gridm('Render scratch coat',np.dstack((x,recess,z)),base,dist[:-1,:-1]<.82)
    box('North return  •  masonry behind the plaster',(40.7,WY+1.37,35),(110,2,95),base,.07)
plaster()
