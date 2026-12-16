import bpy,os,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene;rr=s.render;c=s.cycles
args=sys.argv[sys.argv.index('--')+1:]
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='METAL';prefs.refresh_devices()
for d in prefs.devices:d.use=(d.type=='METAL')
c.device='GPU'
print(s.name,'\n',s.render.engine,rr.resolution_x,rr.resolution_y,rr.image_settings.color_depth,c.samples,c.adaptive_threshold)
tex=[i for i in bpy.data.images if i.source=='FILE']
print('MAPS',[(i.name,i.packed_file.size if i.packed_file else None,tuple(i.size)) for i in tex])
assert len(tex)>=3 and all(i.packed_file for i in tex)
assert rr.resolution_x==3200 and rr.resolution_y==4000
if args[0] in ('flower','trial'):
    # Optical centre and angle stay put. The sensor crop is sampled afresh.
    rr.resolution_x=7680
    rr.resolution_y=9600
    rr.use_border=rr.use_crop_to_border=True
    rr.border_min_x=.065
    rr.border_max_x=.365
    rr.border_min_y=.611
    rr.border_max_y=.851
    rr.resolution_percentage=50 if args[0]=='trial' else 100
    c.samples=44 if args[0]=='trial' else 256
    c.adaptive_threshold=.024 if args[0]=='trial' else .01
    s.camera.data.dof.focus_distance=.629
    s.camera.data.dof.aperture_fstop=15.36
    s.view_settings.exposure=-.214
    for n in s.compositing_node_group.nodes:
        if n.type=='MATH' and n.operation=='MULTIPLY':
            if abs(n.inputs[0].default_value+.93)<1.e-5 and not n.inputs[0].is_linked:
                n.inputs[0].default_value=-.314
    rr.filepath=str(root/('studio/tests/trial.png' if args[0]=='trial' else 'Last Drop.png'))
elif args[0]=='proof':
    rr.resolution_percentage=28;c.samples=24;rr.image_settings.color_depth='8'
    rr.filepath=str(root/'studio/tests/proof.png')
elif args[0]=='final':
    rr.filepath=str(root/'Bloom Again.png')
else:raise ValueError('Choose proof, final, trial or flower')
print('Rendering from saved file',rr.filepath,flush=True)
t=time.time()
bpy.ops.render.render(write_still=True)
print('Render total',time.time()-t,flush=True)
