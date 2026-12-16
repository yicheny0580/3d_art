"""A raking close-up from above, from the original scene, without hiding the set."""
import bpy,sys,os
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
S=bpy.context.scene
rr=S.render
c=S.camera
fast=os.getenv('TESTING')
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL';prefs.refresh_devices()
    for device in prefs.devices:device.use=device.type=='METAL'
    S.cycles.device='GPU'
except TypeError:S.cycles.device='CPU'
def point(name,default):
    return Vector(tuple(map(float,os.getenv(name,default).split(','))))*.01
c.location=point('SOURCE','1.8,-11.95,18.7')
target=point('AIM','-12.66,-1.74,1.829')
c.rotation_euler=(target-c.location).to_track_quat('-Z','Y').to_euler()
c.data.lens=float(os.getenv('MM','54'))
c.data.sensor_fit='HORIZONTAL';c.data.sensor_width=36.
c.data.dof.focus_distance=(target-c.location).length
c.data.dof.aperture_fstop=21.
S.view_settings.exposure=float(os.getenv('EV','0.47'))
rr.resolution_x=1280 if fast else 2400;rr.resolution_y=896 if fast else 1680
rr.use_border=False
rr.image_settings.color_depth='8' if fast else '16'
S.cycles.samples=36 if fast else 192
S.cycles.adaptive_threshold=.024 if fast else .011
for n in S.compositing_node_group.nodes:
    if n.type=='MATH' and n.operation=='MULTIPLY' and abs(n.inputs[0].default_value+.93)<1.e-5 and not n.inputs[0].is_linked:
        n.inputs[0].default_value=-.374
rr.filepath=str(root/('studio/tests/'+fast+'.png' if fast else 'Casement.png'))
bpy.ops.render.render(write_still=True)
