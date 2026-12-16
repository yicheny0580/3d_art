# The courtyard beyond the rain. A near cornice, zinc roofing and a rendered
# apartment block, modelled to scale opposite this upper floor. Dimensions in cm.
collection('07   |   Across the courtyard')
def other(o):
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_volume_scatter=False
    return o
def luminance(name,c,weight=1.,texture=0.,variation=.28,direction=(1.,1.,1.)):
    m=material(name)
    tint=(*c,1.)
    if texture:
        p=stretch(coord(),direction)
        n=noise(texture,5,.618,.352,p)
        tint=cmul(tint,ramp(n,(.239,1.-variation),(.525,1.),(.78,1.+variation)))
    done(N('Emission',{'Color':tint,'Strength':weight}));m.cycles.emission_sampling='NONE'
    return m
def building(name,p,dimensions,m,rot=None,bev=0):
    return other(box(name,p,dimensions,m,bev,rot))
def pipe(name,points,radius,m,n=12):
    a=Batch()
    a.reed(list(map(V,points)),[radius]*len(points),n)
    return other(a.draw(name,m))
def offices():
    # The roof line is seen just above the flower. The closest windows are one storey below.
    random.seed(173)
    value=option('YARD',.97)
    wallX=option('BMOVE',0.)
    wy=1550.
    base=option('BHEIGHT',0.)
    def tint(name,c,scale=0.,rough=.29,d=(1.,1.,1.)):
        return luminance(name,c,value,scale,rough,d)
    zinc=tint('Zinc  •  facing away',(.055,.088,.123),2.83,.64,(1.,1.,.6))
    seaming=tint('Wet standing seams',(.159,.206,.242),7.,.51)
    eaves=tint('Undersides',(.016,.029,.043),3.,.78)
    wet=tint('Roof edge in rain',(.26,.344,.389),3.23,.56)
    returnwall=tint('Grey stucco across the yard',(.123,.189,.241),1.91,.51,(1.,.51,.27))
    sill=tint('Damp limestone',(.191,.257,.298),6.67)
    frame=tint('Painted window wood',(.071,.099,.113),2.1)
    jamb=tint('Iron balconies',(.013,.025,.04),1.8)
    slate=tint('Courtyard dormer',(.037,.061,.08))
    ceramic=tint('Terracotta pots',(.136,.071,.054),10.,.54)
    chimney=tint('Masonry stack',(.123,.137,.139),3.7,.66)
    dusk=tint('Unlit apartments',(.022,.051,.074),2.6,.69)
    curtain=tint('Lace at dusk',(.082,.13,.164),7.24,.38,(1.,1.,.11))
    warm=luminance('Someone is home',(.914,.478,.203),option('NEIGHBOUR',.85),6.7,.41,(1.,1.,.043))
    warm2=luminance('Behind a blind',(.454,.265,.115),option('NEIGHBOUR',.85),3.42,.59,(1.,1.,.116))
    bar=tint('Pale window frames',(.221,.25,.246))
    def b(label,x,y,z,w,d,h,m,rot=None):
        return building(label,(x+wallX,y+wy,z+base),(w,d,h),m,rot)
    def duct(name,x,y,top,low,r,m):
        return pipe(name,[(x+wallX,wy+y,low+base),(x+wallX,wy+y,top+base)],r,m)
    # Top of the building at z = -35, including the pitched roof.
    b('Facing render',-1300,285,-1150,1710,570,1830,returnwall)
    for z,d,h,m in [(-241,30,31,eaves),(-230,38,16,sill),(-221,51,7,wet),(-214,41,14,zinc),(-208,46,4,wet)]:
        b('Cornice',-1300,-d*.32,z,1730,d,h,m)
    pitch=math.atan2(178.,230.)
    b('Continuous zinc sheets',-1300,95,-123,1720,292,8,zinc,(pitch,0,0))
    b('Roof ridge',-1300,211,-32,1722,19,12,eaves)
    b('Ridge cap',-1300,212,-26,1722,19,4,seaming)
    for j in range(32):
        b('Raised zinc seam',-2100.+j*53,92,-119,2.21,294,3.3,seaming,(pitch,0,0))
    for x,y,z,w,npots in [(-1802,100,14.,72,3),(option('CHIMX',-1324.),38,4.,57,2),(-1054,131,39.,104,4),(-794,83,22.,79,3)]:
        b('Chimney brickwork',x,y,z-110,w,46,221,chimney)
        b('Chimney coping',x,y,z,w+7.,52.,8.9,eaves)
        b('Chimney rain cap',x,y,z+5.2,w+6.4,52,2.78,wet)
        b('Shady side of stack',x-2,y-23.25,z-110,w-4,.45,212,zinc)
        for i in range(npots):
            xu=x-w*.5+(i+.5)*w/npots
            h=U(23,44)
            duct('Terracotta chimney pot',xu,y,z+h,z,8.1,ceramic)
            duct('Chimney pot rim',xu,y,z+h+3,z+h-3,9.91,eaves)
    for xx in [-1701,-1238,-981,-716]:
        b('Attic light',xx,34,-133,95,84,145,slate)
        b('Attic window hood',xx,29,-65,108,110,10,eaves)
        b('Attic window hood glint',xx,28,-60,110,118,4,wet)
        b('Attic window frame',xx,-11,-139,78,9,114,bar)
        b('Attic window reveal',xx,-16,-139,68,3.8,104,eaves)
        b('Sky in attic glass',xx,-18,-120,63,.96,59,curtain)
        b('Attic mullion',xx,-21,-139,4.1,7,114,frame)
        b('Attic sill',xx,-24,-195,93,25,8,seaming)
    for k in range(3):
        z=-400-k*314.
        for j,x in enumerate([-1865,-1650,-1435,-1220,-1005,-790,-575]):
            lit=(k,j) in [(0,2),(1,4),(1,1),(2,3)]
            b('Tall window   •   rebated frame',x,-3,z,136,11,225,frame)
            b('Tall window   •   dark reveal',x,-10,z,123,5,210,eaves)
            b('Stone lintel',x,-12,z+111,155,23,16,sill)
            for sx in [-1,1]:
                for hh in [-1,1]:
                    wm=(warm if hh==1 and sx==-1 else warm2) if lit else (dusk if R()<.81 else curtain)
                    b('Two-leaf casement',x+sx*29,-14,z+50*hh,52,3,94,wm)
                b('Curtain',x+sx*47,-17,z,14,3,192,warm2 if lit else curtain)
            if lit:
                b('Sash in the lit flat',x-19.,-18,z+38.6,3.35,2,107,frame)
                b('Tea room shelf',x,-18,z-24,104,5,4.,frame)
                for i in range(4):
                    height=U(10,32)
                    b('Herbs on a sill',x+18+U(-12,15),-19,z-24+height*.5,U(6.,18.),6.,height,frame)
                b('Half drawn curtain',x+42,-20,z+29,28,5,139,warm2)
            b('Mullion',x,-17,z,6.,6,207,frame)
            b('Transom',x,-18,z,118.,6,6,frame)
            b('Blue shadow below sill',x,-8,z-115,135,21,13,zinc)
            b('Projecting sill',x,-23,z-109,155,51,12,sill)
            b('Wet edge',x,-46,z-105,156,6,3,wet)
            b('Balcony handrail',x,-51,z-30,141,7,5,jamb)
            b('Handrail glint',x,-51,z-27,142,7,1.8,wet)
            for n in range(11):
                b('Baluster',x-66+13.2*n,-50,z-65,3,3,81,jamb)
        b('String course',-1300,-6,z-151,1680,14,10,zinc)
    for x in [-1760,-1326,-898]:
        duct('Drainpipe',x,-8,-215,-1310,6.13,zinc)
        duct('Water highlight',x+4,-13,-215,-1310,1.13,seaming)
        for j in range(8):
            duct('Collar',x,-8,-293-j*112,-299-j*112,7.4,eaves)
    # A band of stratified cloud above the chimney pots
    m=material('After the rain   •   clearing above the roofs')
    p=coord();x,y,z=sep(p)
    layer=noise(.79,5,.631,.46,stretch(p,(.41,.78,1.)))
    k=add(mul(layer,.55),add(.334,mul(z,-.093)))
    q=ramp(k,(.099,(.083,.166,.29)),(.417,(.293,.443,.598)),(.631,(.478,.681,.822)),(.912,(.981,.997,.957)),method='B_SPLINE')
    done(N('Emission',{'Color':q,'Strength':option('BLUE',1.)}));m.cycles.emission_sampling='NONE'
    building('The skyline',(-1740.,2630.,350.),(4700,5,3440),m)
offices()
run('linden')
