collection('08   |   Sun shower   •   light')
world=S.world=D.worlds.new('Storm sky');world.use_nodes=True;nodes=world.node_tree.nodes
bg=nodes.get('Background');bg.inputs[0].default_value=(.147,.218,.28,1);bg.inputs[1].default_value=.31
def project(name,src,ctr,w,h,energy,file,axis):
    global nodes
    # independent warm lights with angular radiant intensity, reprojected in world space
    a=illum('SPOT',name,src,ctr,energy,(1.,.334,.061),.008)
    d=a.data;d.spot_size=radians(145);d.spot_blend=.2
    d.use_nodes=True;nodes=d.node_tree.nodes;em=nodes.get('Emission')
    xyz=sep(coord('Incoming'))
    def axisproj(j,size):
        slope=mathn('DIVIDE',xyz[j],xyz[axis])
        return add(mul(slope,(ctr[axis]-src[axis])/size),.5+(src[j]-ctr[j])/size)
    uv=getuv(axisproj(0,w),axisproj(3-axis,h))
    put(em,'Color',tex(file+'.exr',uv));return a
project('II   ·   refraction on plaster',(-1.7,1.,8.),(option('AX',2.2),WY,option('AZ',22.5)),23.,23.,option('GOLD',34.),'bloom',1)
project('I   ·   refraction on stone',(0.,-1.5,4.),(5.35,.1,0.),13.,10.,option('POOL',1.1),'spill',2)
illum('SUN','Sunbreak',(-100,option('DIR',35.),option('ALT',40.)),(0,0,0),option('SUN',14.),(1.,.495,.17),1.4)
illum('AREA','Rain clouds',(-44,-16,39),(0,0,8),option('SKY',2.68),(.53,.735,1),75,75)
illum('AREA','Bounce   ·   room',(16,-55,29),(0,0,11),.36,(.77,.82,.95),35.,55.)
illum('AREA','Light scattered by wet stone',(-23,-33,18),(-8,0,19),option('FILL',.69),(.74,.81,1.),20,38)
illum('AREA','Streak   •   pale sky',(-18.9,4.11,18.),(-3.,-1.,9.4),option('STRIP',.218),(1.,.88,.7),3.2,32.).visible_transmission=False
def accent(name,p,energy,color,w,h):
    a=illum('AREA',name,p,(-1.,-1.,9.2),energy,color,w,h)
    a.visible_transmission=False
    a.data.diffuse_factor=.09
    return a
accent('Glint • rain',(-10.2,3.9,12.5),option('STREAK',.048),(1.,.79,.42),.7,14)
accent('Glint • interior',(20.2,-9.,15.),option('RIGHT',.096),(.84,.94,1.),1.21,27)
def softbox(name,p,target,w,h,c,power):
    m=distantmat(name,c,power)
    a=box(name,p,(w,h,.02),m)
    aim(a,target)
    a.visible_transmission=False;a.visible_volume_scatter=False;a.visible_camera=False;a.visible_shadow=False;a.visible_diffuse=False
    return a
softbox('Cloud reflection   /   pearly',(-31.,-27.,36.),(-2,0,13.),12.,20.,(.747,.874,1.),option('GLINT',13.))
softbox('Sun on the lintel',(-19.,8.,29.),(-2,0,13.),4.7,7.9,(1.,.746,.43),option('SPECK',86.))
softbox('Rim, far side',(28.,11.,22.),(0,-3,9.),2.35,17.,(.78,.89,1.),13.)
project('III   ·   spill between the flutes',(-5.32,1.5,3.6),(-4.89,WY,10.54),19.8,26.1,option('ECHO',.109),'echo',1).data.shadow_soft_size=.0034
# The last glints from the sun just outside the frame
softbox('Break in the sky',(-25.,-4.1,8.),(-1.,0.,5.8),3.4,22.,(.91,.934,1.),option('CATCH',37.))
softbox('Amber reflection',(4.,-66.,17.),(-1.,0.,8.4),.98,17.,(1.,.631,.28),option('AMBER',65.))
# Only a few dust specks enter the sun
random.seed(91210)
for i,(radius,pw,ct) in enumerate([(.009,.52,72),(.014,2.6,26),(.016,7.1,15)]):
    specks=Batch()
    for j in range(ct):
        h=U(-11,14);d=U(-6,17.);z=U(8.,34.)
        pt=view(h,d,z)
        if pt.x<-10.4 or pt.y>11.7 or (h<-3. and 16<z<25.): continue
        r=U(.003,radius)
        specks.oval(pt,(r,r,r*U(.89,1.52)),6,4)
    specks.draw('Motes of dust',distantmat('In the evening light',(1.,.745,.428),pw))
