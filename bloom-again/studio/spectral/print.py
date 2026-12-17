"""Feed the Mitsuba EXR through this artwork's original Blender compositor."""

import os
import sys
from pathlib import Path

import bpy

cache = Path(
    os.environ.get('BLOOM_MITSUBA_CACHE', Path(__file__).resolve().parents[2] / 'build' / 'mitsuba')
)
stem = sys.argv[sys.argv.index('--') + 1]
if Path(stem).name != stem:
    raise ValueError('Expected a filename stem')
scene = bpy.context.scene
tree = scene.compositor_effects[0].node_group
(layers,) = [n for n in tree.nodes if n.type == 'R_LAYERS']
source = tree.nodes.new('CompositorNodeImage')
source.image = bpy.data.images.load(str(cache / (stem + '-clean.exr')))
assert source.image.colorspace_settings.name == 'Linear Rec.709'
for link in list(layers.outputs[0].links):
    tree.links.new(source.outputs[0], link.to_socket)
tree.nodes.remove(layers)
# With all Render Layers nodes removed this runs only the compositor.
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x, scene.render.resolution_y = source.image.size
scene.render.resolution_percentage = 100
scene.render.image_settings.color_depth = '16'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.file_format = 'PNG'
scene.render.use_stamp = False
scene.render.filepath = str(cache / (stem + '.png'))
bpy.ops.render.render(write_still=True)
