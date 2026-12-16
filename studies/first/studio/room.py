# Window reveal and limewashed north wall
collection('02   |   Limewash & steel sash')
random.seed(9080)
GX=-1.55; GY=-1.15; PX=-12.35; WY=12.5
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
done(principled(color,.82,0,norm,**{'Specular IOR Level':.22}))
box('North return   •   plaster',(40.7,WY+1.,35),(110,2,95),wall,.17)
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
cream=paint('Ivory, old linseed putty',(.19,.175,.132),(.57,.51,.385))
dark=paint('Oxidised bottle-green steel',(.016,.028,.024),(.063,.095,.079),wear_level=.41)
edge=paint('Rubbed enamel',(.045,.059,.047),(.16,.182,.145))
seal=plain('Black glazing tape',(.008,.012,.01),.62)
def upright(name,x,y,w,t,m,b=.08):
    return box(name,(x,y,34),(w,t,71),m,b)
def ledge(name,x,z,w,t,m,b=.08):
    return box(name,(x,-38,z),(w,100,t),m,b)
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
# porous pale shelf
stone=material('Rain on worn limestone')
p=coord();q=stretch(p,(1.,.3,1.))
base=noise(14.,5,.7,.3,q); whorls=noise(63,6,.69,.45,q); flint=noise(400.,4,.65,.23)
f=ramp(add(mul(base,.45),mul(whorls,.55)),(.24,(.085,.063,.037)),(.46,(.235,.223,.169)),(.57,(.345,.325,.265)),(.71,(.446,.42,.368)))
dust=ramp(add(mul(whorls,.44),mul(flint,.56)),(.32,.12),(.387,.86),(.60,1.02),(.7,1.26))
f=cmul(f,dust);wet=noise(14.,5,.51,.46)
mask=ramp(wet,(.31,.0),(.42,.47),(.61,.84))
norm=bump(whorls,.044,.68);norm=bump(flint,.019,.58,norm)
done(principled(cmul(f,ramp(mask,(0,.71),(1.,1.))),add(.22,mul(mask,.50)),0,norm,**{'Coat Weight':ramp(mask,(0,.61),(.96,.05)),'Coat Roughness':.115}))
box('The sill   ·   limestone',(-.57,-32.35,-1.83),(31.8,90,3.66),stone,.26)
box('Interior shadow', (18.9,-32.,-45),(10,90,84),wall,.1)
# Outside wall below sill
box('Downstand', (0,-32,-35),(27,90,64),wall)
# Hairline fractures under the many coats of paint
old=plain('Line in the limewash',(.036,.041,.022),.86)
key=plain('Edges of the paint',(.36,.316,.192),.88)
def crack(pts,width=.034):
    aa=Batch();bb=Batch()
    def split(a,b):
        if (b-a).length<.071:return [a]
        m=(a+b)*.5+V((U(-.085,.085),0.,U(-.081,.081)))*(b-a).length
        return split(a,m)+split(m,b)
    vs=[]
    for a,b in zip(pts[:-1],pts[1:]):
        vs+=split(V((a[0],WY-.003,a[1])),V((b[0],WY-.003,b[1])))
    w=[width*U(.73,1.5)*(1.-j/len(vs))**.8 for j in range(len(vs))]
    aa.reed(vs,w,5);bb.reed([p+X*r*1.27 for r,p in zip(w,vs)],[r*.59 for r in w],5)
    aa.draw('Craquelure',old);bb.draw('Raised border',key)
crack([(-9.94,-.35),(-8.63,.86),(-8.91,1.55),(-7.22,2.94),(-7.06,4.19),(-6.54,4.56),(-6.84,5.68)],.043)
crack([(19.,9.),(15.22,11.44),(13.61,11.27),(12.97,11.66),(10.8,11.21),(10.4,11.47),(9.15,10.55)],.029)
crack([(13.08,11.52),(13.19,11.01),(12.86,10.38),(12.3,10.09),(11.91,9.24)],.014)
crack([(-6.,45.),(-4.55,36.51),(-5.48,34.56),(-6.18,33.56),(-5.74,33.14),(-5.8,31.52),(-5.,30.02)],.025)
