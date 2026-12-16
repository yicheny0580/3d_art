"""Outswing casement. A and F are the moving and the sliding pin centres in cm."""
def slotted(c,axis,r,depth,material,twist):
    # Two separate half crowns leave a recessed, parallel-sided slot.
    c=V(c)
    e=axis.orthogonal().normalized()
    e=e*cos(twist)+axis.cross(e)*sin(twist)
    f=axis.cross(e)
    bar('Screw  •  root',c-axis*.018,c+axis*.34*depth,r,material,.007)
    bar('Screw  •  depth of slot',c+axis*.34*depth,c+axis*.37*depth,r*.967,tar,0)
    for side in (1.,-1.):
        pts=[];faces=[]
        for k,(radius,h) in enumerate(((.987,.352),(.987,.62),(.93,.82),(.8,.98))):
            gap=math.asin(.126/radius)
            for j,theta in enumerate(np.linspace(gap,pi-gap,18)):
                pts.append(c+axis*depth*h+(e*cos(theta)+f*sin(theta))*(side*radius*r))
            if k:
                for j in range(18):
                    i=(k-1)*18+j;n=(k-1)*18+(j+1)%18
                    faces.append((i,n,n+18,i+18))
        faces.extend([tuple(range(17,-1,-1)),tuple(range(54,72))])
        head=mesh('Screw  •  split crown',pts,faces,material,False)
        fillet=head.modifiers.new('Burred lip','BEVEL')
        fillet.width=.000041;fillet.segments=2

def pivot_parts(moving):
    for z in (7.25,64.45):
        if moving:
            bar('Hinge  •  centre knuckle',hinge+Z*(z-.95),hinge+Z*(z+.95),.283,brass,.024)
            block('Hinge  •  sash leaf',(-14.051,7.55,z-1.94),(outer,9.17,z+1.94),dark,.023)
            block('Hinge  •  sash return',(-14.369,8.98,z-.945),(-14.01,9.422,z+.945),brass,.044)
        else:
            bar('Hinge  •  pintle',hinge+Z*(z-2.035),hinge+Z*(z+2.035),.172,tar)
            block('Hinge  •  fixed leaf',(-14.235,9.787,z-1.94),(-14.11,11.57,z+1.94),dark,.025)
            for d in (-1,1):
                bar('Hinge  •  outer knuckle',hinge+Z*(z+d*.97),hinge+Z*(z+d*1.938),.286,brass,.017)
                bar('Hinge  •  pin cap',hinge+Z*(z+d*1.95),hinge+Z*(z+d*2.063),.312,brass,.032)
                block('Hinge  •  fixed return',(-14.405,9.55,z+1.45*d-.45),(-14.18,10.01,z+1.45*d+.45),brass,.038)
        for dz in (-1.351,1.351):
            slotted((-14.051 if moving else -14.235,8.24 if moving else 10.89,z+dz),-X,.182,.073,brass,z+dz)

pivot_parts(True)
pin_x,pin_y=-11.28,1.83
track_x=-11.18
span=7.45
block('Stay  •  mounting plate',(inner,pin_y-1.36,1.802),(inner+.138,pin_y+1.36,2.528),brass,.043)
block('Stay  •  folded tab',(inner+.113,pin_y-.415,1.827),(pin_x+.317,pin_y+.415,2.009),brass,.041)
for i in (-1,1):
    slotted((inner+.136,pin_y+i*.956,2.164),X,.182,.071,brass,.37+i*.73)
bar('Stay  •  thrust washer',(pin_x,pin_y,2.005),(pin_x,pin_y,2.071),.304,tar,.007)
run('weathering')
moving_wear()
old_putty()
sash_members=list(col.objects)
ctrl_window=obj('Open outward   •   hinge axis',None,hinge)
ctrl_window.empty_display_type='PLAIN_AXES';ctrl_window.empty_display_size=.012
ctrl_window.lock_location=(True,True,True);ctrl_window.lock_rotation=(True,True,False)
ctrl_window.lock_scale=(True,True,True)
limit=ctrl_window.constraints.new('LIMIT_ROTATION')
limit.use_limit_z=True;limit.min_z=-radians(36);limit.max_z=0.
limit.owner_space='LOCAL';limit.use_transform_limit=True
C.view_layer.update()
for piece in sash_members:
    piece.parent=ctrl_window
    piece.matrix_parent_inverse=ctrl_window.matrix_world.inverted()
ctrl_window.rotation_euler.z=-radians(swing_angle)

collection('06a  |   Ironmongery   •   stay and track')
pivot_parts(False)
x=track_x
block('Stay  •  track sole',(x-.449,-7.41,1.677),(x+.449,-2.34,1.768),brass,.031)
block('Stay  •  dark channel',(x-.317,-6.69,1.763),(x+.317,-3.11,1.786),tar,.009)
for i in (-1,1):
    box('Stay  •  groove',(x+i*.361,-4.896,1.829),(.133,3.741,.173),brass,.019)
    box('Stay  •  retaining lip',(x+i*.305,-4.896,1.916),(.232,3.741,.064),brass,.014)
for y in (-7.052,-2.707):
    slotted((x,y,1.768),Z,.182,.062,brass,y*3.14)
for y in (-6.595,-3.196):
    box('Stay  •  end stop',(x,y,1.839),(.587,.164,.147),brass,.022)
for i in [-1,1]:
    box('Stay  •  bright line of travel',(x+i*.22,-4.92,1.784),(.067,2.478,.009),rubbed,.004)
fixed_wear()
gutter()
exposed_sill()

def link_driver(part,channel,index,formula):
    d=part.driver_add(channel,index).driver
    var=d.variables.new();var.name='angle';var.type='SINGLE_PROP'
    var.targets[0].id=ctrl_window;var.targets[0].data_path='rotation_euler[2]'
    d.type='SCRIPTED';d.expression=formula

# The active pin runs in a circular arc, the captive shoe is constrained to
# a straight groove. The link length is fixed, even at the turn of the slider.
angle='min(0,max(-pi/5,angle))'
ax=f'({hinge.x:.2f}+{pin_x-hinge.x:.2f}*cos({angle})+{hinge.y-pin_y:.2f}*sin({angle}))'
ay=f'({hinge.y:.2f}+{pin_x-hinge.x:.2f}*sin({angle})-{hinge.y-pin_y:.2f}*cos({angle}))'
delta=f'({track_x}-{ax})'
def group_link(name,geometry):
    holder=obj(name,None)
    holder.empty_display_size=.004
    for o in geometry:o.parent=holder
    return holder
def make_shoe():
    yield box('Stay  •  captive block',(0,0,1.834),(.545,.863,.102),brass,.019)
    yield box('Stay  •  slider',(0,0,1.939),(.333,.73,.148),brass,.022)
    yield bar('Stay  •  slider washer',(0,0,2.009),(0,0,2.071),.304,tar,.01)
def make_arm():
    yield box('Stay  •  bronze link',(0,-span*.5,2.173),(.472,span,.204),brass,.046)
    for y in [0.,-span]:
        yield bar('Stay  •  eye',(0,y,2.068),(0,y,2.281),.363,brass,.031)
        yield bar('Stay  •  bearing',(0,y,2.28),(0,y,2.306),.264,rubbed,.009)
        yield bar('Stay  •  shoulder rivet',(0,y,2.297),(0,y,2.408),.202,brass,.052)
shoe=group_link('Slide   •   F',make_shoe())
shoe.location.x=track_x*.01
arm=group_link('Stay   •   A to F',make_arm())
link_driver(shoe,'location',1,f'0.01*({ay}-sqrt({span**2:.4f}-pow({delta},2)))')
link_driver(arm,'location',0,f'0.01*{ax}')
link_driver(arm,'location',1,f'0.01*{ay}')
link_driver(arm,'rotation_euler',2,f'asin({delta}/{span})')
C.view_layer.update()
save_surface_coordinates()
