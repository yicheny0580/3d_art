# Objects naturally in view in the reflection of a partly opened pane
collection('07b  |   In the glass  •  a reading corner')
def reading():
    k=option('INSIDE',1.)
    def mat(n,c,pat=5,d=(1,1,1)):
        return luminance(n,c,k,pat,.47,d)
    def b(n,p,w,m):
        return building(n,p,w,m)
    plaster=mat('Return of the room',(.109,.088,.061))
    oak=mat('Sideboard   •   oak',(.067,.034,.016),4,(.06,.06,1.))
    sh=mat('Sideboard   •   shadow',(.017,.012,.008))
    end=mat('Sideboard   •   rubbed edge',(.73,.295,.091))
    gilt=mat('Evening gleam on brass',(2.35,1.154,.416))
    leaf=mat('Parchment',(.73,.425,.205))
    binding=mat('Faded bottle green',(.019,.055,.049))
    linen=mat('Curtain   •   last light',(.37,.263,.168),5.,(1,1,.047))
    c=V((option('LAMPX',215.),option('LAMPY',-19.2),option('LAMPZ',-21.)))
    def boxrel(n,p,dim,m):return b(n,c+V(p),dim,m)
    boxrel('A wall opposite the casement',(107,0,40),(12,408,300),plaster)
    boxrel('Sideboard carcass',(8,0,-37),(43,117,71),oak)
    boxrel('Under the top',(8,0,-3),(46,119,3),sh)
    boxrel('Polished walnut top',(7,0,-1.2),(48,120,2.4),oak)
    boxrel('Bullnose',(-17.1,0,-.68),(.71,120,.66),end)
    for j in range(4):
        boxrel('Drawer',(-14.,0,-11.-16*j),(2.1,111,14.7),sh)
        boxrel('Drawer panel',(-15.2,0,-11.-16*j),(.85,109,12.79),oak)
        for py in [-23.,23.]:
            boxrel('Drawer pull',(-16.25,py,-10.-16*j),(1.7,5.71,1.82),end)
    for i,(z,dy,sign) in enumerate([(0.,17,1),(2.57,16.,-1),(5.14,18.,1)]):
        centre=V((-5,dy,z))
        m=binding if i!=1 else sh
        for off in [.1,2.45]:
            boxrel('Clothbound books',centre+Z*off,(18.,13.6,.21),m)
        boxrel('Leaves of a book',centre+Z*1.28,(17.5,13.4,2.17),leaf if i!=1 else end)
        boxrel('Spine',centre+Z*1.29+Y*6.62*sign,(18.,.56,2.44),m)
    # A very small lamp, a rolled weighted foot, narrow neck and pleated flax shade
    def lathe(n,profile,m):
        rows=[]
        for z,r in profile:
            rows.append([c+V((cos(j*tau/64)*r,sin(j*tau/64)*r,z)) for j in range(65)])
        return other(patch(n,rows,m))
    lathe('Lamp base',[(0.,5.91),(.67,6.35),(1.38,6.19),(1.67,4.94),(2.01,4.44),(2.91,2.93),(3.32,1.75),(4.3,1.36),(5.6,1.37),(5.8,.67),(22.91,.67),(23.5,1.88),(26.,1.91),(26.48,.91),(28.,.89),(28.67,2.35),(32.5,2.35)],end)
    lathe('Lit stem',[(5.86,1.1),(23.4,1.11)],gilt)
    lathe('Spun brass',[(.98,6.39),(1.37,6.35)],gilt)
    lathe('Brass socket',[(25.55,1.96),(26.38,1.91)],gilt)
    shade=material('Pleated flax  •  lamplight')
    u,v,h=sep(uvcoord())
    stripe=add(.842,mul(.156,mathn('SINE',mul(v,tau*46))))
    q=ramp(u,(.0,(1.,.49,.159)),(.29,(1.,.624,.283)),(.75,(.74,.314,.091)),(1.,(.483,.211,.055)))
    hotspot=N('VectorMath',{0:stretch(coord(),(1.,1.,.78)),1:tuple((c+Z*34.)*.01*1.)[:2]+((c.z+34.)*.0078,)},index=1,operation='DISTANCE')
    q=cmul(q,ramp(hotspot,(.05,.92),(.068,1.14),(.076,.957),(.089,.65)))
    done(N('Emission',{'Color':cmul(q,stripe),'Strength':option('LAMP',2.75)}));shade.cycles.emission_sampling='NONE'
    data=[]
    for z,r in [(29,11.46),(29.4,11.28),(39,7.13),(43.6,5.12),(44.,4.98)]:
        r*=.82
        data.append([c+V((cos(j*pi/46)*r*(1.+.028*(-1)**j),sin(j*pi/46)*r*(1.+.028*(-1)**j),z)) for j in range(93)])
    other(patch('Lamp   •   pleated shade',data,shade))
    lathe('Top binding',[(43.89,4.31),(44.42,4.32)],oak)
    lathe('Lower binding',[(28.64,9.61),(29.21,9.59)],oak)
    # The pool of lamplight runs across the front edge.
    gleam=luminance('Warm light on wood',(1.04,.568,.213),k,6.)
    boxrel('Lamp reflection in polish',(-17.55,0,-1.56),(.43,53.,1.754),gleam)
    boxrel('Lamp foot reflected in varnish',(-17.8,0,-1.52),(.263,6.29,1.76),gilt)
    # painted architrave and folds to the left
    boxrel('Door jamb',(61,-21,11),(9,8,158),oak)
    boxrel('Door trim',(56.,-18.,11),(2.,1.61,158),end)
    curtain=[]
    for zz in [-68.,-15.,29.,82.,130.]:
        curtain.append([c+V((52+2.32*sin(j*.41)+.19*sin(2.4*j),-41.+.45*j+.52*sin(zz*.024),zz)) for j in range(62)])
    other(patch('Linen at the doorway',curtain,linen))
reading()
