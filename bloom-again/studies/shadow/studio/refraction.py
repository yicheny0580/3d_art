# Bake the extra irradiance from paths that traversed or reflected off the glass.
# Direct sunlight is already evaluated by Cycles, including silhouettes.
import subprocess
def trace():
    C.view_layer.update();data=[]
    for o in D.objects:
        cast=o.users_collection[0].name.startswith('03')
        if not cast and not o.name.startswith(('The bend','Foot','Masonry','L section','Thin edge','Rebate','Rubber','Glazing bed','Putty','Green veins','Leaflet','Ray    ','Calyx','Bract')):continue
        m=o.data
        if o.type!='MESH':continue
        n=len(m.vertices)
        v=np.empty(n*3,'f');norm=np.empty_like(v)
        m.vertices.foreach_get('co',v);m.vertices.foreach_get('normal',norm)
        trs=np.array(o.matrix_world,dtype='f')
        v=(v.reshape(-1,3)@trs[:3,:3].T+trs[:3,3])*100.
        norm=norm.reshape(-1,3)@trs[:3,:3].T
        m.calc_loop_triangles();nt=len(m.loop_triangles)
        idx=np.empty(3*nt,'i');m.loop_triangles.foreach_get('vertices',idx)
        ior=np.zeros(nt,'f')
        if cast:
            mi=np.empty(nt,'i');m.loop_triangles.foreach_get('material_index',mi)
            ior[:]=np.where(mi==0,1.516,1.516/1.333) if o==tumbler else 1.333
        data.append(np.c_[v[idx].reshape(nt,9),norm[idx].reshape(nt,9),ior])
    triangles=np.concatenate(data).astype('f')
    with open('maps/rays.bin','wb') as f:
        np.array([len(triangles)],dtype='i').tofile(f);triangles.tofile(f)
    direction=sun.rotation_euler.to_matrix()@-Z
    argv=[GX,GY,WY,direction.y/direction.x,direction.z/direction.x,option('RAYS',1460000),math.degrees(sun.data.angle)]
    print('Path tracing:',argv,flush=True)
    subprocess.run(['./trace']+list(map(str,argv)),check=True)
    irradiance=np.fromfile('maps/irradiance.bin',dtype='f').reshape(2,1024,1024)
    for field,stem in zip(irradiance,['return','board']):
        # Finite reconstruction kernel for a light footprint projected onto plaster or wood
        sigma=option('SMOOTH',1.12)
        for k in [0,1]:
            rr=int(3*sigma)+1
            h=np.arange(-rr,rr+1);g=np.exp(-h*h/(2*sigma*sigma)).astype('f');g/=g.sum()
            field=sum(v*np.roll(field,i-rr,k) for i,v in enumerate(g))
        print(stem,np.percentile(field,[50,70,95,98,99,99.8,100]),flush=True)
        img=D.images.new(stem,1024,1024,float_buffer=True,alpha=False)
        img.colorspace_settings.name='Non-Color'
        img.pixels.foreach_set(np.dstack((field,field,field,np.ones_like(field))).ravel())
        img.file_format='OPEN_EXR';img.filepath_raw=os.path.abspath('maps/'+stem+'.exr'); img.save()
        D.images.remove(img)
if option('RAYS',1)>0:trace()
def source(m,texture,plane):
    global nodes,out,mat
    mat=m;nodes=m.node_tree.nodes
    out=next(i for i in nodes if i.type=='OUTPUT_MATERIAL')
    bsdf=out.inputs[0].links[0].from_node
    base=bsdf.inputs['Base Color'].links[0].from_socket
    xyz=sep(coord());u=add(mul(xyz[0],1./.32),.14/.32);v=add(mul(xyz[plane],1./.32),0. if plane==2 else .18/.32)
    field=tex(texture+'.exr',getuv(u,v))
    radiance=cmul(cmul(field,base),(*sun.data.color,1.))
    put(bsdf,'Emission Color',radiance);put(bsdf,'Emission Strength',sun.data.energy*option('GAIN',1.075)/pi)
    m.cycles.emission_sampling='NONE'
source(wall,'return',2)
source(stone,'board',1)
