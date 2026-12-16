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
if args[0]=='proof':
    rr.resolution_percentage=28;c.samples=24;rr.image_settings.color_depth='8'
    rr.filepath=str(root/'studio/tests/proof.png')
else:
    rr.filepath=str(root/'Bloom Again.png')
print('Rendering from saved file',rr.filepath,flush=True)
t=time.time()
bpy.ops.render.render(write_still=True)
print('Render total',time.time()-t,flush=True)
