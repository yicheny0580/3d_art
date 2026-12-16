import bpy
from pathlib import Path
s=bpy.context.scene
rr=s.render
rr.use_border=rr.use_crop_to_border=True
rr.border_min_x=.495
rr.border_max_x=.993
rr.border_min_y=.382
rr.border_max_y=.857
rr.resolution_percentage=67
s.cycles.device='CPU'
s.cycles.samples=36
s.cycles.adaptive_threshold=.035
s.camera.data.dof.focus_distance=.695
s.view_settings.exposure=-.23
for n in s.compositing_node_group.nodes:
    if n.type=='MATH' and n.operation=='MULTIPLY' and not n.inputs[0].is_linked and abs(n.inputs[0].default_value+.93)<1e-5:
        n.inputs[0].default_value=-.28
rr.filepath=str(Path(__file__).parent/'sunlit.png')
bpy.ops.render.render(write_still=True)
