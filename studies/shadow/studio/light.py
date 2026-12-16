collection('08   |   Sun shower   •   light')
world=S.world=D.worlds.new('Storm sky');world.use_nodes=True;nodes=world.node_tree.nodes
bg=nodes.get('Background');bg.inputs[0].default_value=(.147,.218,.28,1);bg.inputs[1].default_value=.31
sun=illum('SUN','Sunbreak',(-100,option('DIR',-122.),option('ALT',34.)),(0,0,0),option('SUN',14.),(1.,.482,.182),option('SIZE',.71))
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
