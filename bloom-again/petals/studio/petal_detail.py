"""Studio study of the saved edge, unchanged mesh and material. Does not save the scene."""
import bpy,os,math
from mathutils import Matrix,Vector
from pathlib import Path
S=bpy.context.scene;D=bpy.data
c=S.camera;rr=S.render
name=os.getenv('STUDY','Petal')
petal=D.objects['Ray    %02d'%int(os.getenv('RAY','3'))]
def pt(i,j):
    return petal.matrix_world@petal.data.vertices[99*i+j].co
for o in D.objects:
    if o.type=='LIGHT' or (o.type=='MESH' and o!=petal):o.hide_render=True
u=(pt(76,49)-pt(7,49)).normalized()
v=(pt(51,86)-pt(51,12)).normalized()
n=u.cross(v).normalized()
v=n.cross(u).normalized()
at=pt(int(os.getenv('AT','47')),int(os.getenv('V','49')))
def local(x,y,h):return u*x+v*y+n*h
yaw,alt,roll=[math.radians(float(os.getenv(k,b))) for k,b in [('YAW',46.),('ALTITUDE',6.),('TILT',-9.)]]
to_cam=local(math.sin(yaw)*math.cos(alt),-math.cos(yaw)*math.cos(alt),math.sin(alt))
right=n.cross(to_cam).normalized()
up=to_cam.cross(right).normalized()
camera_right=right*math.cos(roll)+up*math.sin(roll)
camera_up=to_cam.cross(camera_right)
c.location=at+to_cam*.128
c.rotation_euler=Matrix([camera_right,camera_up,to_cam]).transposed().to_euler()
c.data.lens=float(os.getenv('LENS','147'))
c.data.sensor_fit='HORIZONTAL';c.data.sensor_width=36.
c.data.clip_start=.002
c.data.dof.use_dof=False
base=D.worlds[0].node_tree.nodes.get('Background')
base.inputs[0].default_value=(.133,.184,.189,1.)
base.inputs[1].default_value=.174
def source(label,pos,energy,size,y,col):
    light=D.lights.new(label,'AREA')
    light.energy=energy;light.shape='RECTANGLE';light.size=size;light.size_y=y;light.color=col
    o=D.objects.new(label,light);S.collection.objects.link(o)
    o.location=at+local(*pos)
    o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler()
source('Fold',(-.041,.035,.025),.386,.036,.041,(1.,.856,.69))
source('Margin',(.038,-.067,-.009),.681,.061,.012,(1.,.934,.772))
source('Lower epidermis',(.034,.047,-.037),.4,.053,.043,(.51,.613,.841))
fast=bool(os.getenv('TESTING'))
rr.resolution_x=1080 if fast else 2160
rr.resolution_y=540 if fast else 1080
rr.use_compositing=False;rr.use_border=False
rr.image_settings.color_depth='8' if fast else '16'
S.view_settings.exposure=float(os.getenv('EXP','-2.05'))
S.cycles.samples=10 if fast else 144
S.cycles.adaptive_threshold=.057 if fast else .012
S.cycles.adaptive_min_samples=4 if fast else 12
S.cycles.device='CPU'
rr.filepath=str(Path(__file__).resolve().parent/('tests/'+name+'.png'))
bpy.ops.render.render(write_still=True)
