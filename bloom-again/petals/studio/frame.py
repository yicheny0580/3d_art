# x increases towards the room. All profiles and pin centres are in cm.
# In the closed position the moving section fits in the rebate with clearance.
hinge=V((-14.34,9.48,0.))
sash_left,sash_right=-81.99,9.24
low,high=.831,72.44
rail=2.045
glz=low+rail
glt=high-rail
gyl=sash_left+rail
gyr=sash_right-rail
outer,inner=-13.91,-11.89
swing_angle=option('AJAR',22.5)
def block(title,a,b,m,r=.034):
    a,b=V(a),V(b)
    return box(title,(a+b)*.5,b-a,m,r)
def run_section(name,profile,ystart,yend,ma,r=.019):
    # A closed x,z profile extruded along the length of the sill.
    n=len(profile)
    v=[(x,y,z) for y in (ystart,yend) for x,z in profile]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    for j in range(n):
        k=(j+1)%n;f.append((k,j,j+n,k+n))
    o=mesh(name,v,f,ma,False)
    if r:
        b=o.modifiers.new('Rolled edge','BEVEL');b.width=r*.01;b.segments=3;b.harden_normals=True
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
def perimeter(prefix,x0,x1,y0,y1,z0,z1,width,m,r):
    # Two full stiles, with the horizontal members butted between them.
    for name,yl,yr in [('Hinge stile',y1-width,y1),('Free stile',y0,y0+width)]:
        block(prefix+name,(x0,yl,z0),(x1,yr,z1),m,r)
    for name,zb,zt in [('Bottom rail',z0,z0+width),('Top rail',z1-width,z1)]:
        block(prefix+name,(x0,y0+width,zb),(x1,y1-width,zt),m,r)
def fixed_frame():
    block('Masonry reveal',(-14.11,11.98,-2.2),(-10.85,12.55,79),edge,.108)
    block('Masonry  •  dripped outer sill',(-22.25,-88.,-3.8),(-11.7,12.07,-.21),dark,.067)
    run_section('Foot  •  canted flashing',[(-22.5,-.858),(-22.34,-.858),(-22.34,-.493),(-13.97,.33),
        (-13.97,.454),(-22.5,-.368)],-88.,12.12,edge,.025)
    block('Foot  •  bedded outer frame',(-14.11,-84.56,-.23),(-10.69,12.,.456),dark,.048)
    block('Foot  •  stepped rebate',(-12.648,-84.56,.44),(-10.69,12.,.56),edge,.028)
    # Open weeps at the toe discharge to the sloping flashing.
    for a,b in [(-84.56,-79.),(-77.96,-46.),(-45.,-13.1),(-12.18,5.6),(6.61,12.)]:
        block('Foot  •  weep lands',(-14.11,a,.424),(-13.14,b,.56),dark,.024)
    block('Foot  •  room stop',(-11.692,-82.3,.55),(-10.69,9.671,1.684),edge,.055)
    block('Foot  •  compression strip',(-11.884,-82.31,.95),(-11.69,9.671,1.614),seal,.023)
    for name,a,b in [('Hinged jamb',9.67,12.0),('Latch jamb',-84.56,-82.41)]:
        block('Masonry  •  '+name,(-14.11,a,.56),(-10.69,b,75.22),dark,.052)
    block('Masonry  •  head',(-14.11,-82.41,72.88),(-10.69,9.67,75.22),dark,.042)
    block('Rebate  •  inner stop',(-11.692,8.21,1.684),(-10.69,9.67,72.88),edge,.053)
    block('Rebate  •  latch stop',(-11.692,-82.41,1.684),(-10.69,-81.11,72.88),edge,.051)
    block('Rebate  •  top stop',(-11.692,-81.11,71.591),(-10.69,8.21,72.88),edge,.047)
    block('Rubber  •  jamb',(-11.884,8.245,1.63),(-11.692,9.67,72.86),seal,.023)
    block('Rubber  •  latch',(-11.884,-82.41,1.63),(-11.692,-81.146,72.86),seal,.023)
    block('Rubber  •  head',(-11.884,-81.146,71.618),(-11.692,8.245,72.86),seal,.023)
    block('Junction · caulk',(-11.162,11.83,-.051),(-10.53,12.45,75.11),cream,.114)
def sash_geometry():
    perimeter('Casement   •   ',outer,inner,sash_left,sash_right,low,high,rail,dark,.053)
    perimeter('Outer lip   •   ',outer,-12.553,gyl,gyr,glz,glt,.554,edge,.035)
    perimeter('Bedding   •   ',-12.553,-12.501,gyl,gyr,glz,glt,.528,seal,.014)
    perimeter('Putty seat   •   ',-12.199,-12.041,gyl,gyr,glz,glt,.219,cream,.028)
    # A bevel of hand worked linseed putty, pressed against the glass.
    r=random.Random(406)
    for k in range(4):
        data=[]
        for j in range(1521):
            t=j/1520.
            a=.017*sin(j*.21)+.014*cos(j*.46)+r.uniform(-.007,.007)
            pts=[]
            for frac in (-.14,0.,.065,.45,.91,1.):
                q=(-.018+.658*frac+a)
                x=-11.842-.358*frac+.009*sin(tau*frac)+.36*a
                if frac<0.:x=-11.947;q=-.037
                y=gyl+q+(gyr-gyl-2*q)*t
                z=glz+q+(glt-glz-2*q)*t
                pts.append([(x,y,glz+q),(x,gyr-q,z),(x,y,glt-q),(x,gyl+q,z)][k])
            data.append([V(p) for p in pts])
        patch('Glazing compound   •   '+('sill','jamb','head','outer stile')[k],data if k<2 else data[::-1],cream)
    run_section('Casement   •   rain deflector',[(-14.68,.61),(-14.56,.61),(-14.56,.805),(-13.91,1.026),(-13.91,1.199),(-14.68,.915)],sash_left+.3,sash_right-.4,dark,.021)
    block('Casement   •   lower arris',(inner-.026,sash_left+rail,2.597),(inner+.064,sash_right-rail,2.729),edge,.028)
fixed_frame()
