# Reuse the full solar solve. To refresh it on an edited file use retrace.py.
def source(m,texture,plane):
    global nodes,out,mat
    mat=m;nodes=m.node_tree.nodes
    out=next(i for i in nodes if i.type=='OUTPUT_MATERIAL')
    bsdf=out.inputs[0].links[0].from_node
    base=bsdf.inputs['Base Color'].links[0].from_socket
    xyz=sep(coord());u=add(mul(xyz[0],1./.32),.14/.32);v=add(mul(xyz[plane],1./.32),0. if plane==2 else .18/.32)
    field=tex(texture+'.exr',getuv(u,v))
    value=mul(field,add(.7,mul(ramp(field,(.32,0),(.92,1.)),option('PUSH',1.18))))
    radiance=cmul(cmul(value,base),(*sun.data.color,1.))
    put(bsdf,'Emission Color',radiance);put(bsdf,'Emission Strength',sun.data.energy*option('GAIN',1.075)/pi)
    m.cycles.emission_sampling='NONE'
source(wall,'return',2)
source(stone,'board',1)
