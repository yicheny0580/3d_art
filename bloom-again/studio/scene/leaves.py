# Sulphur cosmos. Two entire bipinnately divided blades, individually rolled around their rachides.
# A signed-distance skin gives each blade connected sinuses at the base of the lobes.
def blade(path,roll,scale,side,index):
    from numpy import sin as si,cos as co
    rng=random.Random(2110+index)
    samples=324
    s,t=np.meshgrid(np.linspace(-.465,.465,283),np.linspace(0.,1.,samples+1))
    dist=np.full_like(s,-10); heights=np.zeros_like(s); veins_l=[]; branches=[]
    def lobe(start,end,r0,r1,curve,primary=False):
        nonlocal dist,heights
        u,v=start;x,y=end;dx=x-u;dy=y-v
        ll=math.hypot(dx,dy);fx=dx/ll;fy=dy/ll
        bounds=(slice(max(0,int((min(y,v)-.097)*samples)),int((max(y,v)+.1)*samples)),slice(max(0,int((min(u,x)+.365)*303)),int((max(u,x)+.565)*303)))
        a=s[bounds]-u;b=t[bounds]-v
        q=np.clip((a*fx+b*fy)/ll,0,1)
        phase=rng.uniform(0,tau)
        def curvefun(q):
            return si(pi*q)*(curve+.0026*co(q*8+phase))
        j=curvefun(q)
        width=(r0*(1.-q)**.75+r1*np.maximum(si(q*pi),0.)**.83*(.88+q*.26))*(1.+.046*si(q*17+phase)+.036*si(q*31+phase))
        d=np.hypot(a-q*dx-fy*j,b-q*dy+fx*j)
        z=width-d
        df=dist[bounds];w=heights[bounds]
        rel=np.clip(d/(width+.001),0,1)
        curl=rng.uniform(-.13,.14)
        height=width*(.34*rel**1.3+.17*si(phase+9*q)*rel**2+.04*co(q*22+phase)*rel)+curl*q**4*ll
        if primary:height*=.25
        blend=np.clip(.5+(z-df)*46.,0,1)
        w[:]=w+(height-w)*blend
        df[:]=np.maximum(df,z)+.0045*np.maximum(1.-np.abs(z-df)/.018,0.)**2
        q=np.linspace(0.,.96,28);j=curvefun(q)
        veins_l.append((u+dx*q+fy*j,v+dy*q-fx*j,(.048 if primary else .015 if r0>=.009 else .008)*(1.-q)**.84+.001))
        if not primary:
            # Delicate secondary veins arch towards the leaf margin.
            for k in (-1,1):
                for pos in np.linspace(.138,.778,5):
                    x0=pos+twig.uniform(-.046,.052)
                    w=(r0*(1.-x0)**.75+r1*max(sin(pi*x0),0.)**.83*(.88+x0*.26))
                    f=np.linspace(.0,1.,12)
                    q=x0+f*min(.16,.89-x0)*twig.uniform(.63,1.1)
                    j=curvefun(q)+k*w*(f**.87-.168*f*f)*twig.uniform(.66,1.)
                    branches.append((u+dx*q+fy*j,v+dy*q-fx*j,(1.-f)**1.1*.0058+.0011))
    twig=random.Random(7139+index)
    lobe((0,0),(0,.848),.009,.004,.0,True)
    for k in (-1,1):
        skew=rng.uniform(.908,1.025)
        for pair,(base,limits) in enumerate([
            (.234,[(.381,.536),(.276,.374),(.182,.524),(.08,.469)]),
            (.437,[(.297,.736),(.254,.595),(.128,.701)]),
            (.604,[(.197,.855),(.105,.868)]),
            (.744,[(.119,.91)])]):
            v=base+rng.uniform(-.026,.024)
            def point(p):return (k*p[0]*skew*rng.uniform(.948,1.046),p[1]+rng.uniform(-.025,.019))
            tip=point(limits[0]);u=.0
            def split(a):
                return (tip[0]*a,v+(tip[1]-v)*a)
            h=split(.242 if pair<2 else .129)
            if pair<3:lobe((u,v),h,.012,.004,.003*k,True)
            else:h=(0,v)
            lobe(h,tip,.012,.041-pair*.003,rng.uniform(-.015,.014))
            for j,target in enumerate(limits[1:]):
                if index and pair==0 and j==2 and k<0:continue
                lobe(split([.304,.335,.225][j]),point(target),.008,.032-pair*.0025,rng.uniform(-.013,.018))
    lobe((0,.695),(rng.uniform(-.036,.043),1.),.012,.036,.008)
    # fit the planar profile over a curved, chipped and folded blade
    center=np.asarray(spline(path,81),dtype=float)
    tang=np.gradient(center,axis=0);tang/=np.linalg.norm(tang,axis=1)[:,None]
    across=np.cross(tang,np.asarray(Front)*side)
    across/=np.linalg.norm(across,axis=1)[:,None]
    rad=np.asarray(spline(roll,81))[:,None]
    axis=across*np.cos(rad)+np.cross(across,tang)*np.sin(rad)*side
    up=np.cross(axis,tang)*side
    h=heights+(.26+.21*si(13*t+index))*abs(s)**1.46+.012*si(28*t+13*s)*abs(s)+.007*si(79*s+24*t)*abs(s)
    xyz=center[:,None,:]+scale*(axis[:,None,:]*s[...,None]+up[:,None,:]*h[...,None])
    xyz[:,:,2]-=scale*(.71*s**2+.009*si(23*t-11*s)*abs(s))
    if index==0:
        # Ease the short transition at the outer sinus where the blade turns.
        from numpy import exp as envelope
        weight=envelope(-((s-.236)/.122)**4-((t-.727)/.071)**4)
        weight=weight[1:-1,1:-1,None]
        for repeat in range(44):
            region=xyz[1:-1,1:-1]
            region+=weight*(.25*(xyz[2:,1:-1]+xyz[:-2,1:-1]+xyz[1:-1,2:]+xyz[1:-1,:-2])-region)
    # keep all interior cells, then solve for each unique edge crossing
    ni=s.shape[1];dp=dist.ravel()
    ii=np.arange(s.size).reshape(s.shape)[:-1,:-1].ravel()
    edges=ii[:,None]+np.array([0,1,ni+1,ni])
    mask=dp[edges]>0
    vs=xyz.reshape(-1,3)[dp>0].tolist()
    idx=np.cumsum(dp>0)-1
    fs=idx[edges[mask.all(1)]].tolist()
    cuts={};flat=xyz.reshape(-1,3)
    for face in edges[mask.any(1)&~mask.all(1)].tolist():
        prev=face[-1];f=[]
        for k in face:
            if (dp[prev]>0)!=(dp[k]>0):
                key=(min(prev,k),max(prev,k))
                if key not in cuts:
                    cuts[key]=len(vs)
                    ratio=dp[k]/(dp[k]-dp[prev])
                    vs.append((flat[k]+(flat[prev]-flat[k])*ratio).tolist())
                f.append(cuts[key])
            if dp[k]>0:f.append(int(idx[k]))
            prev=k
        if len(f)>2:fs.append(f)
    name='Leaflet   •   opposite blade '+str(index+1)
    final=capture(name,vs)
    o=label_sculpt(mesh(name,final,fs,leaf))
    # Rachis and secondary veins follow the live sculpted surface.
    xyz.reshape(-1,3)[dp>0]=np.array(final[:np.count_nonzero(dp>0)])
    edge=np.zeros(len(final),dtype='f')
    edge[:np.count_nonzero(dp>0)]=np.clip(dp[dp>0]*84.,0.,1.)
    edgeAttr=o.data.attributes.new('Mesophyll','FLOAT','POINT')
    edgeAttr.data.foreach_set('value',edge)
    # Sparse side branches stop before the sinus and sink into the leaf.
    # conform rib geometry on both sides
    for row,(a,b,sizes) in enumerate(veins_l+branches):
        pts=[]
        for u,v in zip(a,b):
            fx=(u+.465)*282/.93;fy=v*samples;i=int(fx);j=int(fy)
            x=fx-i;y=fy-j
            if row>=len(veins_l) and dist[round(fy),round(fx)]<.0042:break
            p=(1-y)*(xyz[j,i]*(1-x)+xyz[j,i+1]*x)+y*(xyz[j+1,i]*(1-x)+xyz[j+1,i+1]*x)
            pts.append(V(p))
        if len(pts)>2:
            if row<len(veins_l):veins.reed(pts,sizes,8)
            else:spark.reed(pts,sizes[:len(pts)],5)
blade([axil,view(.24,-.25,17.59),view(2.18,-1.41,18.08),view(3.822,-1.89,17.744),view(5.088,-2.09,16.16)],[.57,.77,.63,.36,1.18],6.67,1,0)
blade([axil,view(-1.94,1.37,17.27),view(-3.06,2.73,17.22),view(-4.47,3.65,16.33),view(-5.19,4.16,14.57)],[.32,.66,1.14,.81,.31],5.8,-1,1)

spark.draw('Capillaries   •   arched secondary veins',veinmat)
