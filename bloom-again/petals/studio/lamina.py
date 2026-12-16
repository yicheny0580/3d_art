"""Two closed skins joined by a rim. The grid is in cm. Caliper in mm."""
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def closed_ligule(name,rows,seq,ground):
    surface=np.array(rows,dtype=float)
    nr,nc,_=surface.shape
    t,v=np.meshgrid(np.linspace(0,1,nr),np.linspace(0,1,nc),indexing='ij')
    # The shape over this grid is an estimate, not a scan of the specimen.
    # Proxy scale from Cichorium intybus, van der Kooi et al. (2016), Table 1.
    flimsy=np.minimum(np.minimum(2.*v,2.-2.*v),1.-t)
    margin=(1.-np.exp(-flimsy/.036))
    vein=np.cos(58.*v+1.54*t+.417*np.sin(8.*v+seq))
    fluctuation=.0038*np.sin(t*13.+seq*2.405)+.0034*np.cos(v*24.+t*6.6+seq)
    thick=(.148+.045*np.exp(-t/.24)-.018*t+fluctuation+.015*((1.+vein)*.5)**5)
    thick*=.574+.426*margin
    thick*=option('CALIPER',1.)
    u,w=np.gradient(surface,axis=(0,1))
    normals=unit(np.cross(u,w))
    for _ in range(2):
        ext=np.pad(normals,((1,1),(1,1),(0,0)),mode='edge')
        normals=unit(2*normals+ext[1:-1,2:]+ext[1:-1,:-2]+ext[:-2,1:-1]+ext[2:,1:-1])
    # Near the tightly bunched throat use the average normal across a
    # physical patch, not one normal per closely packed epidermal sample.
    avg=unit(normals.mean(axis=1,keepdims=True))
    base=np.clip(1.-t/.24,0.,1.)**1.5
    normals=unit((1.-base[...,None])*normals+base[...,None]*avg)
    # At the rolled tip the radius of curvature can fall below half
    # the local thickness. Smooth only the *extrusion direction* there.
    corner=np.exp(-((t-.97)/.106)**2)*np.exp(-(np.minimum(v,1.-v)/.091)**2)
    broad=normals.copy()
    for i in range(35):
        ext=np.pad(broad,((1,1),(1,1),(0,0)),mode='edge')
        broad=unit(ext[1:-1,2:]+ext[1:-1,:-2]+ext[:-2,1:-1]+ext[2:,1:-1]+ext[1:-1,1:-1])
    normals=unit(normals*(1.-corner[...,None])+broad*corner[...,None])
    if ground:
        # A damp fallen petal bridges splinters rather than folding to
        # the local gradient of every individual fibre. Maintain clearance.
        h0=surface[:,:,2].copy()
        for _ in range(5):
            ext=np.pad(h0,1,mode='edge')
            h0=np.maximum(surface[:,:,2],(ext[1:-1,2:]+ext[1:-1,:-2]+ext[:-2,1:-1]+ext[2:,1:-1])*.25)
        surface[:,:,2]=h0
        normals=unit(.317*broad+.683*np.array([0.,0.,1.]))
    delta=normals*(.05*thick)[...,None]
    if ground:surface[:,:,2]+=.05*thick
    face,back=surface+delta,surface-delta
    h=nr*nc
    ii=np.arange(h).reshape(nr,nc)
    a=ii[:-1,:-1].ravel()
    quads=np.stack([a,a+nc,a+nc+1,a+1],axis=1)
    ring=np.concatenate((ii[:-1,0],ii[-1,:-1],ii[:0:-1,-1],ii[0,:0:-1]))
    nxt=np.roll(ring,-1)
    sides=np.stack([ring,ring+h,nxt+h,nxt],axis=1)
    fs=np.concatenate([quads,h+quads[:,::-1],sides])
    uv=np.array([t.ravel(),v.ravel()]).T
    shell=mesh(name,np.vstack((face.reshape(-1,3),back.reshape(-1,3))).tolist(),fs.tolist(),
               orange,uv=np.vstack((uv,uv)))
    attr=shell.data.attributes.new('Thickness (mm)','FLOAT','POINT')
    attr.data.foreach_set('value',np.tile(thick.ravel(),2).astype('f'))
    shell.data.polygons.foreach_set('use_smooth',np.arange(len(fs))<len(quads)*2)
    shell['Skin samples']=h
    shell['Mean thickness (mm)']=float(thick.mean())
    shell['Min thickness (mm)']=float(thick.min())
    shell['Max thickness (mm)']=float(thick.max())
    label_sculpt(shell)
    return [[V(p) for p in row] for row in face]
