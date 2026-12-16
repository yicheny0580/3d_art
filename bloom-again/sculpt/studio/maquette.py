"""An optional studio proof in raking light for reading the relief. In memory only."""
from pathlib import Path
import bpy, math
from mathutils import Vector
D=bpy.data
S=bpy.context.scene
rr=S.render
rr.resolution_x=2560
rr.resolution_y=3200
rr.resolution_percentage=100
rr.use_border=rr.use_crop_to_border=True
rr.border_min_x=.0546875
rr.border_max_x=.7265625
rr.border_min_y=.525
rr.border_max_y=.9
rr.image_settings.color_depth='8'
rr.filepath=str(Path(__file__).resolve().parent/'tests'/'maquette.png')
S.cycles.device='CPU'
S.cycles.samples=32
S.cycles.max_bounces=5
S.cycles.diffuse_bounces=2
S.cycles.adaptive_min_samples=6
S.cycles.adaptive_threshold=.043
S.cycles.use_denoising=True
S.camera.data.dof.focus_distance=.67
S.camera.data.dof.aperture_fstop=35.
S.view_settings.look='AgX - Medium High Contrast'
mat=D.materials.new('Alabaster')
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Roughness'].default_value=.544
bs.inputs['Specular IOR Level'].default_value=.253
ao=mat.node_tree.nodes.new('ShaderNodeAmbientOcclusion')
ao.inputs['Color'].default_value=(.624,.525,.404,1.)
ao.inputs['Distance'].default_value=.013
ao.samples=6
mat.node_tree.links.new(ao.outputs[0],bs.inputs['Base Color'])
S.view_settings.exposure=-.69
for o in D.objects:
    if o.type=='MESH':
        if o.users_collection[0].name.startswith(('04 ','05 ')) or o.name.startswith(('Still hanging','Drops on the ray')):
            for slot in o.material_slots:slot.material=mat
        else:o.hide_render=True
    elif o.type=='LIGHT':o.hide_render=True
def softbox(name,pos,energy,size,tone):
    source=D.lights.new(name,'AREA')
    source.energy=energy;source.size=size;source.color=tone
    lamp=D.objects.new(name,source)
    S.collection.objects.link(lamp);lamp.location=pos
    lamp.rotation_euler=(Vector((-.033,.027,.203))-lamp.location).to_track_quat('-Z','Y').to_euler()
softbox('High sidelight',(-.309,-.218,.332),13.,.119,(1.,.842,.632))
softbox('Window edge',(.008,.367,.291),7.62,.13,(.868,.93,1.))
softbox('Skylight',(.24,-.24,.15),2.21,.328,(.61,.76,.98))
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.05,.069,.082,1.)
S.world.node_tree.nodes.get('Background').inputs[1].default_value=.69
rr.use_compositing=False
bpy.ops.render.render(write_still=True)
