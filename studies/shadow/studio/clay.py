"""Optional untextured maquette. Run after loading the finished scene."""
import bpy
from pathlib import Path
S=bpy.context.scene; D=bpy.data
rr=S.render;rr.resolution_percentage=33;rr.image_settings.color_depth='8'
rr.filepath=str(Path(__file__).resolve().parent/'tests'/'clay-final.png')
S.cycles.device='CPU';S.cycles.samples=18;S.cycles.max_bounces=5;S.cycles.diffuse_bounces=2;S.cycles.adaptive_min_samples=5
S.cycles.adaptive_threshold=.095;S.cycles.use_denoising=True
S.camera.data.dof.aperture_fstop=12.
S.view_settings.look='AgX - Medium High Contrast'
mat=D.materials.new('Warm porcelain');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Roughness'].default_value=.53
bs.inputs['Base Color'].default_value=(.57,.525,.46,1.)
for o in D.objects:
    if o.type=='MESH':
        if o.users_collection[0].name.startswith(('07','08')):o.hide_render=True
        elif o.name.startswith(('3 mm','Motes of dust')):o.hide_render=True
        else:
            for slot in o.material_slots:slot.material=mat
    elif o.type=='LIGHT':
        if o.data.type=='SPOT' or o.name.startswith(('Glint','Streak')):o.hide_render=True
        elif o.data.type=='SUN':o.data.energy=3.8;o.data.angle=.16;o.data.color=(1.,.853,.69)
        elif o.name=='Rain clouds':o.data.energy=6.
        elif o.name.startswith('Light scattered'):o.data.energy=1.2
        else:o.data.energy=.935
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.395,.508,.617,1.)
S.world.node_tree.nodes.get('Background').inputs[1].default_value=.46
S.render.use_compositing=False
bpy.ops.render.render(write_still=True)
