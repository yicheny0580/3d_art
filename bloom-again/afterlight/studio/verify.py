"""Validate the saved edition in a fresh Blender process. No file changes."""

import itertools
import json
import runpy
from math import radians
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'petals' / 'studio'
scene = bpy.context.scene
objects = bpy.data.objects


def inspect_shell(obj):
    mesh = obj.data
    solid = bmesh.new()
    solid.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in solid.edges), obj.name
    assert solid.calc_volume(signed=True) > 0, obj.name
    solid.free()
    n = obj['Skin samples']
    vertices = np.empty(6 * n, 'f')
    mesh.vertices.foreach_get('co', vertices)
    a, b = vertices.reshape(2, n, 3)
    mm = np.linalg.norm(a - b, axis=1) * 1000
    saved = np.empty(2 * n, 'f')
    mesh.attributes['Thickness (mm)'].data.foreach_get('value', saved)
    assert np.max(np.abs(mm - saved.reshape(2, n))) < 0.00008, obj.name
    assert abs(mm.mean() - obj['Mean thickness (mm)']) < 0.00001
    tree = obj.active_material.node_tree
    assert not any(
        n.type in ('LIGHT_PATH', 'BSDF_TRANSPARENT', 'BSDF_TRANSLUCENT') for n in tree.nodes
    )
    bsdf = tree.nodes['Principled BSDF']
    assert (
        bsdf.subsurface_method == 'RANDOM_WALK'
        and bsdf.inputs['Subsurface Weight'].default_value > 0.0
    )
    assert obj.visible_shadow
    return mm


def intersection_test(parts):
    meshes = {}
    for o in parts:
        o.data.calc_loop_triangles()
        vertices = [o.matrix_world @ v.co for v in o.data.vertices]
        triangles = [tuple(t.vertices) for t in o.data.loop_triangles]
        meshes[o] = (BVHTree.FromPolygons(vertices, triangles, all_triangles=True), triangles)
    for left, right in itertools.combinations_with_replacement(parts, 2):
        ta, a = meshes[left]
        tb, b = meshes[right]
        for i, j in ta.overlap(tb):
            if left == right and (i <= j or set(a[i]).intersection(b[j])):
                continue
            raise ValueError((left.name, right.name, i, j))


def centre_of_ring(name, number, sides):
    obj = objects[name]
    start = sides * number
    verts = [obj.matrix_world @ obj.data.vertices[i].co for i in range(start, start + sides)]
    return sum(verts, Vector()) / sides


assert scene['Edition'] == 'bloom-again/v1.3.0'
assert len(bpy.data.scenes) == 1
assert scene.render.engine == 'CYCLES' and not scene.render.use_border
assert (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (
    3584,
    4096,
    100,
)
assert (
    scene.render.image_settings.color_depth == '16'
    and scene.render.image_settings.file_format == 'PNG'
)
assert scene.view_settings.view_transform == 'AgX'
assert scene.view_settings.look == 'AgX - Medium High Contrast'
assert abs(objects['Sunbreak'].data.angle - radians(1.5)) < 1e-6
lens = scene.camera.data
assert lens.dof.use_dof and lens.dof.focus_object is None
assert abs(lens.dof.aperture_fstop - 4.35) < 1e-5
assert abs(lens.dof.focus_distance - 0.7235) < 1e-6 and abs(lens.lens - 74.7556) < 1e-4
nodes = scene.compositor_effects[0].node_group.nodes
assert nodes['Filter'].inputs[1].default_value == 0.0
assert abs(nodes['Lens Distortion'].inputs['Dispersion'].default_value - 0.002) < 1e-6
assert scene['Mesh faces'] == sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH')
assert bpy.data.texts['READ ME  ·  第二次开花'].as_string() == (HERE / 'note.txt').read_text()
brushes = json.loads(bpy.data.texts['01   ·   Sculpt   /   brush log.json'].as_string())
assert scene['Native strokes'] == sum(row['strokes'] for row in brushes.values()) == 200
images = [i for i in bpy.data.images if i.source == 'FILE']
assert len(images) == 13 and all(im.packed_file and im.filepath.startswith('//') for im in images)
for image in images:
    assert image.packed_file.data == Path(bpy.path.abspath(image.filepath)).read_bytes(), image.name
print(
    len(images),
    'packed maps verified against source',
    scene['Mesh faces'],
    'faces',
    len(scene.objects),
    'objects',
)

node = centre_of_ring('The bend   •   cut stem', 49, 44)
branch = centre_of_ring('Lateral shoot', 0, 32)
assert (branch - node).length < 0.000002
print('Node alignment error, microns:', (branch - node).length * 1e6)
group = next(g for g in bpy.data.collections if g.name.startswith('05c'))
assert all(o.parent == objects['Move   •   Cosmos'] for o in group.objects)
mature = [objects['Ray    %02d' % i] for i in range(8)]
young = [objects['Uncurling   %d' % i] for i in range(1, 9)]
for label, parts in [('Mature', mature), ('Young', young)]:
    widths = np.concatenate([inspect_shell(o) for o in parts])
    print(label, 'ray thickness in mm, min/mean/max', widths.min(), widths.mean(), widths.max())
intersection_test(mature + young)
print('All sixteen floral rays clear of self and mutual intersections.')
intersection_test([objects['Leaflet   •   opposite blade ' + str(i)] for i in (1, 2)])
assert objects['Fallen   13'].hide_render and not objects['Fallen   12'].hide_render
runpy.run_path(str(BASE / 'motion.py'))
