collection('08   |   Sun shower   •   light')
world=S.world=D.worlds.new('Storm sky');world.use_nodes=True;nodes=world.node_tree.nodes
bg=nodes.get('Background');bg.inputs[0].default_value=(.147,.218,.28,1);bg.inputs[1].default_value=.31
sun=illum('SUN','Sunbreak',(-100,option('DIR',-122.),option('ALT',34.)),(0,0,0),option('SUN',14.),(1.,.397,.133),option('SIZE',.71))
illum('AREA','Rain clouds',(-44,-16,39),(0,0,8),option('SKY',3.06),(.53,.735,1),75,75)
illum('AREA','Bounce   ·   room',(16,-55,29),(0,0,11),.36,(.77,.82,.95),35.,55.)
illum('AREA','Light scattered by wet stone',(-23,-33,18),(-8,0,19),option('FILL',.69),(.74,.81,1.),20,38)
illum('AREA','Streak   •   pale sky',(-21.,.4,20.),(-3.,-1.,9.4),option('STRIP',.28),(1.,.88,.7),3.2,32.).visible_transmission=False
def catch(p,energy,c,w,h):
    a=illum('AREA','Window glint',p,(-5.,4.1,7.1),energy,c,w,h)
    a.visible_transmission=False;return a
catch((-9.5,5.7,13.),.035,(1.,.897,.69),.78,10.)
catch((24,-16.,21.),.068,(.716,.829,1.),2.59,24.)
# Out of frame branches interrupt the top of the evening sun.
if option('TREE',1):
    random.seed(341118)
    branches=Batch(); canopy=Batch()
    shadowdir=sun.rotation_euler.to_matrix()@-Z
    for bx,bz,az,length,depth in [(21,35.62,3.27,22.,254.),(9.2,42.,4.06,17.,204.),(22.1,23.45,2.43,14.1,233.),(-12.,29.,1.12,12.,263.)]:
        root=V((bx,WY,bz))-shadowdir*depth
        direction=V((cos(az),0,sin(az)))
        v1=V((-sin(az),0,cos(az)))
        branches.reed([root,root+direction*length*.52+Z,root+direction*length],[.87,.46,.07],9)
        for j in range(9):
            t=U(.22,1.);off=U(-6.,6.)
            centre=root+direction*t*length+v1*off
            branches.reed([root+direction*(t-.19)*length+Z*.54,centre],[.174,.063],7)
            for k in range(random.randint(3,8)):
                a=U(0,tau);u=V((cos(a),0,sin(a)));v=V((-sin(a),0,cos(a)))
                r=U(.87,2.4)
                canopy.oval(centre+u*U(.8,3.2),(r,.07,r*.424),9,5,u,Y,v)
    for o in [branches.draw('Branches beyond the window',leaf),canopy.draw('Leaves outside',leaf)]:
        o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False;o.visible_diffuse=False
# Interior daylight coming back from the wall behind the camera
catch((12.,-41.,14.),.41,(.76,.894,1.),4.,32.)
# reflected moving clouds, from the other side of the casement
catch((-13.1,-18.3,8.),.063,(1.,.92,.801),1.4,15.)
# Soft daylight in the deep reveal
bounce=illum('AREA','Daylight   /   inner return',(-9.1,6.08,7.82),(-7.,12.51,4.52),option('WALL',.050),(.95,.93,.882),6.6,10.)
bounce.visible_glossy=False;bounce.visible_transmission=False
# Sun cut by the courtyard canopy, projected from well beyond the casement
if option("CUT",1):
    random.seed(136)
    move=sun.rotation_euler.to_matrix()@-Z
    def blind(pts,depth,name):
        v=[V((x,WY,z))-move*depth for x,z in pts]
        o=mesh(name,v,[tuple(range(len(v)))],leaf,False)
        o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False;o.visible_diffuse=False
    def fringe(x,z0,w,h,slant,depth,name):
        pts=[]
        for j in range(131):
            u=j/130.
            z=z0+sin(u*11)*.94+sin(u*27)*.45+sin(u*65)*.274+sin(u*83)*.18+random.gauss(0,.135)+slant*u
            pts.append((x+w*u,z))
        blind(pts+[(x+w,h),(x,h)],depth,name)
    fringe(-23.,option("SHADE",22.1),47.,73,-15.8,option("PEN",253.),'Linden   /   across the lane')
    fringe(-23.,option("LOW",-8.),47.,-26,10.6,218.,'The parapet   /   across the lane')
# Low cloud on the western horizon glows more brightly than the sky overhead.
a=illum('AREA','Amber cloud bank',(-20.4,2.4,27.),(-7.9,-2.,20.35),option('RIM',.62),(1.,.662,.294),6.91,10.2)
a.visible_transmission=False
a=illum('AREA','Wet whitewash bounce',(-12.,-16.5,24.4),(-6.,0.,21.),option('PETAL',.29),(.99,.795,.635),11.,9.)
a.visible_transmission=False
# A genuine gap in the distant canopy. The upper pool of sunlight still contains
# the real silhouette of the drooping flower, only admitted in this area.
def canopy_cut():
    source_offset=option('GAP',4.56)
    if not source_offset:return
    depth=option('GPEN',242.)
    x0=option('GX0',5.64);z0=option('GZ0',18.97)
    width=option('GW',1.);height=option('GH',.935)
    random.seed(12026)
    pts=[]
    for i in range(286):
        a=tau*i/286
        l=source_offset+.421*sin(3*a+.975)+.631*cos(5*a+1)+.436*sin(7*a+2.171)+.32*cos(11*a+3)+.124*sin(21*a)+U(-.251,.242)
        pts.append((x0+l*cos(a)*width+l*sin(a)*option('SKEW',0.),z0+l*sin(a)*height))
    # Only the area above the silhouette of the glass is affected.
    pts2=[(x0+(x-x0)*19,z0+(z-z0)*19) for x,z in pts]
    def trim(ps):
        pp=[]
        for i,(x,z) in enumerate(ps):
            p,q=ps[i-1]
            def d(x,z):return z-option('GBASE',12.85)-.42*sin(x*.87)-.16*cos(x*2.1)
            a,b=d(x,z),d(p,q)
            if (a<0)!=(b<0):
                t=b/(b-a)
                pp.append((p+(x-p)*t,q+(z-q)*t))
            if a>0:pp.append((x,z))
        return pp
    shade=Batch()
    for j,p in enumerate(pts):
        ps=trim([p,pts2[j],pts2[j-1],pts[j-1]])
        if len(ps)>=3:
            base=len(shade.v)
            shade.v+= [V((x,WY,z))-move*depth for x,z in ps]
            shade.f.append(tuple(range(base,base+len(ps))))
    o=shade.draw('The elm   •   a gap in the boughs',leaf)
    o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False;o.visible_diffuse=False
if option('GAP',0.):canopy_cut()
# The clear band of sky reflected by the wet sill beyond the glazing bar.
def glancing():
    m=material('Pale sky behind the sill')
    sky=noise(52,3,.59,.47)
    y=sep(coord())[1]
    f=ramp(add(mul(sky,.472),mul(add(y,.255),2.603)),(.26,(.028,.059,.093)),(.53,(.307,.456,.635)),(.716,(.674,.682,.651)),(1.,(1.34,.791,.356)))
    exposure=N('Emission',{'Color':f,'Strength':option('HORIZON',3.1)})
    wi=sep(coord('Incoming'))
    # The reflector only faces down towards the floor, feathered off at eye level
    acceptance=ramp(mul(-1.,wi[2]),(.058,0.),(.286,1.))
    done(shader(acceptance,transparent(),exposure));m.cycles.emission_sampling='NONE'
    o=mesh('Reflection  •  opening in clouds',[(-12.116,-33.,2.485),(-12.116,6.585,2.58),(-12.116,6.58,6.14),(-12.116,-36,7.53)],[(0,1,2,3)],m,False)
    o.visible_shadow=False;o.visible_camera=False;o.visible_diffuse=False;o.visible_transmission=False
if option('HORIZON',0.):glancing()
