# Local coordinates for years of washing, gripping and drying. This is a scalar
# material field generated with the vessel, not a photograph of a glass.
def makeHandling():
    rnd=np.random.default_rng(4862)
    width=1584;height=970
    span=3.446*tau;high=13.26
    u,v=np.meshgrid(np.linspace(-span/2,span/2,width,dtype='f'),np.linspace(0,high,height,dtype='f'))
    def octaves(u,v,p,n):
        # Bilinear interpolation of noise lattices
        out=np.zeros(u.shape,dtype='f')
        for j in range(n):
            x=(u/p)%254;y=(v/p)%254
            ix=x.astype(np.int32);iy=y.astype(np.int32);tx=x-ix;ty=y-iy
            tx=tx*tx*(3.-2.*tx);ty=ty*ty*(3.-2.*ty)
            g=rnd.standard_normal((256,256)).astype('f')
            out+=.63**j*((1.-ty)*((1.-tx)*g[iy,ix]+tx*g[iy,ix+1])+ty*((1.-tx)*g[iy+1,ix]+tx*g[iy+1,ix+1]))
            p*=.494
        return out
    def sat(a):return np.clip(a,0,1)
    rag=octaves(u,v,.861,4)
    r=octaves(u,v,.125,3)
    streak=octaves(u,v*.144,.106,4)
    fine=rnd.standard_normal(u.shape,dtype='f')
    veil=sat(.136+.109*rag+.07*r+.138*streak+.031*fine)**1.67
    residue=np.zeros_like(u);haze=veil*.58
    # Three overlapping partial pad prints. Gaps in ridges are much more common than full prints.
    for x,z,w,h,a,factor in [(3.713,8.968,1.04,1.54,-.68,.92),(-.474,9.48,.724,1.06,.63,.713),(-.919,7.68,.696,1.23,.68,.62),(6.17,5.45,.94,1.32,-.37,.54),(1.88,3.81,1.11,1.62,.36,.52),(-6.76,8.71,.78,1.17,.45,.723)]:
        dx=u-x;dy=v-z
        q=dx*cos(a)+dy*sin(a);t=-dx*sin(a)+dy*cos(a)
        field=np.hypot((q+.018*r+.044*rag)/w,(t+.017*streak+.039*r)/h)
        pressure=sat((1.-field)*2.65)*sat(.581+.48*r+.159*rag+.217*fine)
        arc=np.hypot(q+.074*np.sin(t*3.2)+.006*r,t*.68-.21+.19*q*q+.036*np.cos(9.*q+2.*t))
        ridges=(.5+.5*np.cos(arc*138.+rag*1.27+.3*streak))**1.36
        haze+=pressure*(.246+.81*ridges)*factor
        residue+=pressure*(.031+.068*ridges)*factor
    # Old fill line evaporated along the inner wall. A second partial ring at the foot.
    for z,factor in [(7.18,.54),(7.27,.17),(1.04,.54),(1.35,.31),(12.97,.41)]:
        y=v-z+.018*rag+.008*r+.013*np.sin(1.576*u)
        coverage=sat(.433+rag*.24+r*.304+fine*.215)
        residue+=factor*coverage*(.52*np.exp(-(y/.028)**2)+.14*np.exp(-(y/.125)**2))
        haze+=.174*coverage*np.exp(-(y/.16)**2)
    # Little evaporative arcs, several partly wiped clean. Mostly clustered at rim and heel.
    for i in range(202):
        x=rnd.uniform(-9.7,10.1)
        y=rnd.uniform(.21,13.)
        if i<106:y=12.93-2.145*rnd.random()**1.6
        elif i<143:y=.174+1.85*rnd.random()
        if i<35:x=rnd.uniform(-1.64,2.97)
        rx=rnd.uniform(.039,.195) if i>44 else rnd.uniform(.045,.151)
        ry=rx*rnd.uniform(.84,1.86)
        ii=int((x/span+.5)*width);jj=int(y/high*height)
        sx=int(1.66*rx*width/span)+1;sy=int(1.66*ry*height/high)+1
        sub=(slice(max(0,jj-sy),jj+sy),slice(max(0,ii-sx),ii+sx))
        dx=(u[sub]-x)/rx;dy=(v[sub]-y)/ry
        dist=np.hypot(dx*(1.-.125*dy),dy)+.061*r[sub]+.03*streak[sub]
        rim=np.exp(-((dist-.86)*10.7)**2)
        grab=sat(rnd.random()*.75+.15+dx*rnd.uniform(-.912,.89)+dy*.33+fine[sub]*.263)
        val=rnd.uniform(.062,.267)
        residue[sub]+=val*grab*(rim+.129*(dist<.89))
        haze[sub]+=.24*grab*sat(1.12-dist)
    # faint cleaning scuffs curving around the body
    scuff=np.zeros_like(u)
    for i in range(610):
        a=rnd.uniform(-.49,.49)
        if i%4==0:a=rnd.uniform(-1.57,1.57)
        x=rnd.uniform(-10,10);y=rnd.uniform(.17,13.08)
        if i<145:y=rnd.uniform(.2,1.31)
        if 145<=i<231:y=rnd.uniform(11.09,12.91)
        length=.073+1.98*rnd.random()**3
        t=np.linspace(-.5,.5,int(180*length))
        xx=x+length*cos(a)*t
        yy=y+length*sin(a)*t+rnd.uniform(-.12,.12)*t*t*length
        ri=np.clip(((xx/span+.5)*width).astype(int),0,width-1);rj=np.clip((yy/high*height).astype(int),0,height-1)
        scuff[rj,ri]+=rnd.uniform(.076,.67)*(.3+.67*np.cos(t*pi))*rnd.uniform(.21,.92,len(t))
    salt=sat((r*.39+fine*.82+rag*.133+streak*.24-1.975)*.543)*sat(.43+rag*.36)
    residue+=.38*salt+.23*scuff+.036*veil
    haze+=.4*salt+.133*scuff
    field=np.dstack((sat(residue),sat(haze),sat(scuff),np.ones_like(salt)))
    img=D.images.new('Scouring and hard water',width,height,float_buffer=True,alpha=False)
    img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(field.astype('f').ravel())
    img.file_format='OPEN_EXR';img.filepath_raw=os.path.abspath('maps/handling.exr');img.save();D.images.remove(img)
if not os.path.exists('maps/handling.exr') or option('HAND',0):makeHandling()
def usedGlass(m,s,normal):
    # UV unwrap fixed to the turned surface. The fourth input isolates the outside of the cup.
    texcoord=N('Attribute',index='Vector',attribute_name='Cylindrical coordinates')
    chalk,haze,lines=sep(tex('handling.exr',texcoord,'REPEAT'))
    active=sep(texcoord)[2]
    amount=mul(option('AGE',.88),active)
    dirt=mul(chalk,amount)
    smudge=mul(haze,amount)
    port=s.node
    scum=noise(1630,3,.62,.18)
    # The glass still catches a coherent Fresnel reflection through the greasy film
    oldr=port.inputs['Roughness'].links[0].from_socket
    put(port,'Roughness',add(oldr,add(mul(smudge,.395),mul(dirt,.42))))
    put(port,'Normal',bump(add(mul(lines,-.39),mul(chalk,.28)),.0052,.62,normal))
    mineral=ramp(scum,(.19,(.095,.083,.041)),(.44,(.349,.311,.236)),(.639,(.555,.554,.501)),(.87,(.73,.722,.689)))
    film=principled(mineral,.464,0,bump(scum,.0033,.42),**{'Specular IOR Level':.245})
    mask=add(mul(dirt,.813),mul(smudge,.143))
    return shader(mask,s,film)
