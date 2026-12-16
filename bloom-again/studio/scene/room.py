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
# The final colour and the adjusted relief in compose.plaster use the same offset.
peel_offset = 0.659
uv1=uvwall(1.61,(.595,.14));uv2=uvwall(1.05,(peel_offset,.456))
blue=maskmat(bl,uv1)
red=maskmat(cr,uv2)
a,b,c=sep(red)
# the red paint is tinted back to a soft sage, maintaining exposed cement
loss=ramp(add(.5,add(a,mul(b,-1.))),(.51,1.),(.59,0.))
tint=cmul(blue,(.778,.669,.615,1.))
tint=mix(.21,tint,(.147,.182,.148,1.))
tint=mix(.68,tint,ramp(red,(.03,.31),(.155,1.),(.47,1.28)),'MULTIPLY')
tint=mix(mul(loss,.4824),tint,cmul(red,(.77,.726,.611,1)))
color=cmul(tint,ramp(color,(.05,.39),(.185,.865),(.421,1.22)))
heightCr=maskmat(cr,uv2,'disp'); heightBl=maskmat(bl,uv1,'disp')
peel_bump=bump(heightCr,.346,.91,norm)
norm=bump(heightBl,.169,.87,peel_bump)
done(principled(color,.79,0,norm,**{'Specular IOR Level':.194}))
run('surfaces')
run('enamel')
run('frame')
run('sill')
