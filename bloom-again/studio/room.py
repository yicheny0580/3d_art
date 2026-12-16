# Window reveal and limewashed north wall
collection('02   |   Limewash & steel sash')
random.seed(9080)
GX=-1.55; GY=-1.15; PX=-12.35; WY=12.5
SLIDE=option('SLIDE',6.85);SHIFT=-Front*SLIDE
GX+=SHIFT.x;GY+=SHIFT.y
# Plaster built up from scumbled pigment, trowel marks and broken aggregate
wall=material('Limewash    /    terre verte')
p=coord()
cloud=noise(8,6,.68,.27);scuff=noise(43,7,.68,.7)
wear=noise(101,5,.70,.46);grit=noise(1040,2,.62)
f=ramp(add(mul(cloud,.72),mul(scuff,.28)),(.23,(.053,.075,.055)),(.44,(.119,.167,.132)),(.55,(.18,.232,.175)),(.78,(.291,.324,.237)))
chips=ramp(add(mul(wear,.67),mul(scuff,.33)),(.316,1),(.367,.0))
color=mix(chips,f,(.254,.254,.182,1))
flecks=ramp(grit,(.21,.14),(.37,.83),(.67,1.04),(.81,1.33))
color=cmul(color,flecks)
x,y,z=sep(p)
damp=mathn('MINIMUM',mul(z,17),mul(add(x,.125),24))
color=cmul(color,ramp(add(damp,mul(scuff,.7)),(.38,(.27,.24,.15)),(.96,(1,1,1))))
norm=bump(scuff,.124,.79);norm=bump(add(wear,mul(chips,-.54)),.094,.79,norm);norm=bump(grit,.017,.60,norm)
# Scanned surface grain and areas of paint loss
def maskmat(name,uv,t='diff'):return tex(name+'_'+t+'.jpg',uv,'REPEAT','sRGB' if t=='diff' else 'Non-Color')
def uvwall(sc,off):return getuv(add(mul(x,sc),off[0]),add(mul(z,sc),off[1]))
bl='blue_plaster_weathered';cr='peeling_painted_wall'
uv1=uvwall(1.61,(.595,.14));uv2=uvwall(1.05,(option('MAP',.659),.456))
blue=maskmat(bl,uv1)
red=maskmat(cr,uv2)
a,b,c=sep(red)
# the red paint is tinted back to a soft sage, maintaining exposed cement
loss=ramp(add(.5,add(a,mul(b,-1.))),(.51,1.),(.59,0.))
tint=cmul(blue,(.778,.669,.615,1.))
tint=mix(.21,tint,(.147,.182,.148,1.))
tint=cmul(tint,ramp(red,(.03,.31),(.155,1.),(.47,1.28)))
tint=mix(mul(loss,.67),tint,cmul(red,(.77,.726,.611,1)))
color=cmul(tint,ramp(color,(.05,.39),(.185,.865),(.421,1.22)))
heightCr=maskmat(cr,uv2,'disp'); heightBl=maskmat(bl,uv1,'disp')
norm=bump(heightCr,.346,.91,norm);norm=bump(heightBl,.169,.87,norm)
done(principled(color,.79,0,norm,**{'Specular IOR Level':.194}))
run('surfaces')
# Many layers of enamel over oxidized steel and glazing compound
def paint(name,base,base2,axis=(1,1,.22),wear_level=.385):
    m=material(name);p=coord();q=stretch(p,axis)
    brush=noise(155.,5,.62,.34,q)
    rust=noise(84.,5,.72,.3);macro=noise(19,5,.62,.75);rough=noise(600,3,.6)
    d=N('Bevel',{'Radius':.0018},samples=3) if False else None
    mask=add(add(mul(rust,.44),mul(brush,.22)),mul(macro,.34))
    intact=ramp(mask,(wear_level-.016,.01),(wear_level,1))
    paintcolor=ramp(add(mul(macro,.42),mul(brush,.58)),(.29,base),(.71,base2))
    rustcolor=ramp(add(mul(rust,.6),mul(rough,.4)),(.22,(.023,.014,.009)),(.4,(.127,.044,.012)),(.56,(.055,.052,.034)))
    f=mix(intact,rustcolor,paintcolor)
    norm=bump(add(brush,mul(intact,.74)),.031,.67);norm=bump(rough,.009,.52,norm)
    done(principled(f,ramp(mask,(.39,.69),(.53,.32)),.08,norm))
    return m
cream=paint('Ivory, old linseed putty',(.109,.077,.043),(.38,.322,.21),wear_level=.47)
dark=paint('Oxidised bottle-green steel',(.016,.028,.024),(.063,.095,.079),wear_level=.439)
edge=paint('Rubbed enamel',(.045,.059,.047),(.16,.182,.145),wear_level=.448)
seal=plain('Black glazing tape',(.008,.012,.01),.62)
def upright(name,x,y,w,t,m,b=.08):
    return box(name,(x,y,34),(w,t,71),m,b)
def ledge(name,x,z,w,t,m,b=.08):
    return box(name,(x,-38,z*.597),(w,100,t*.597),m,b)
upright('Masonry reveal',PX-.7,10.68,3.65,4.08,cream,.15)
upright('Junction · caulk',PX+1.1,12.35,.33,.46,edge,.11)
upright('L section',PX+.31,8.48,2.47,1.7,dark)
upright('Thin edge',PX+1.53,8.32,.36,2.67,edge)
upright('Glazing bed',PX+.44,7.65,1.77,1.28,edge)
upright('Rebate',PX-.05,7.,1.67,.39,dark)
upright('Putty bevel',PX+.11,6.94,.79,.71,cream,.21)
upright('Rubber',PX+.015,6.62,.24,.29,seal)
ledge('Masonry foot',PX-.16,1.12,3.62,2.36,cream,.16)
ledge('Foot · shadow gap',PX+.14,2.4,3.32,.21,seal)
ledge('Foot · shoe',PX+.14,2.87,3.32,.88,dark)
ledge('Foot · rabbet',PX+.23,3.41,1.93,.61,edge)
ledge('Foot · putty',PX+.18,3.75,.81,.66,cream,.19)
ledge('Foot · seal',PX+.02,4.,.34,.26,seal,.05)

run('sill')
