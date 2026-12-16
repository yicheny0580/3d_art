"""Validate the saved edition in a fresh Blender process. No file changes."""

import gzip
import hashlib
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


assert scene['Edition'] == 'bloom-again/v1.3.2'
assert len(bpy.data.scenes) == len(bpy.data.cameras) == 1
assert [o for o in objects if o.type == 'CAMERA'] == [scene.camera]
assert scene.camera.name == 'After rain'
assert len(scene.compositor_effects) == 1
assert len([g for g in bpy.data.node_groups if g.type == 'COMPOSITING']) == 1
assert scene.compositor_effects[0].node_group.nodes['Render Layers'].scene == scene
assert scene.render.engine == 'CYCLES' and not scene.render.use_border
assert (
    scene.render.resolution_x,
    scene.render.resolution_y,
    scene.render.resolution_percentage,
) == (
    3584,
    4096,
    100,
)
assert (
    scene.render.image_settings.color_depth == '16'
    and scene.render.image_settings.file_format == 'PNG'
)
assert scene.cycles.samples == 320 and scene.cycles.adaptive_min_samples == 20
assert abs(scene.cycles.adaptive_threshold - 0.010) < 1e-6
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
assert brushes == json.loads((HERE / 'scene/brushes.json').read_text())
assert (
    bpy.data.texts['02   ·   Sculpt   /   paths and brushes.txt'].as_string()
    == (HERE / 'scene/carve.py').read_text()
)
# Check both generations of the brush log, including their complete per-dab records.
assert sum(row['strokes'] for row in brushes.values()) == 200
original = json.loads(gzip.decompress((HERE / 'scene/paths.json.gz').read_bytes()))
with np.load(HERE / 'scene/brushes.npz') as offsets:
    assert set(offsets.files) == set(brushes) == set(original)
    for key, record in brushes.items():
        assert len(original[key]) == record['strokes'] == objects[key]['Native sculpt strokes']
        assert all(len(s['stroke']) >= 2 and s['vertices'] > 0 for s in original[key])
        mm = np.linalg.norm(offsets[key], axis=1) * 10
        assert abs(mm.max() - record['peak_mm']) < 0.0001
        assert np.count_nonzero(mm > 0.001) == record['vertices']
sculpted = json.loads(bpy.data.texts['04   ·   Involucre   /   passes.json'].as_string())
assert sculpted == json.loads((HERE / 'passes.json').read_text())
assert (
    bpy.data.texts['05   ·   Involucre   /   carve.py'].as_string()
    == (HERE / 'carve.py').read_text()
)
paths = json.loads(gzip.decompress((HERE / 'paths.json.gz').read_bytes()))
assert scene['Native strokes'] == 200 + sum(row['strokes'] for row in sculpted.values()) == 459
assert scene['Young head strokes'] == 259
with np.load(HERE / 'offsets.npz') as offsets:
    assert set(offsets.files) == set(sculpted) == set(paths)
    for key in sculpted:
        row = sculpted[key]
        length = np.linalg.norm(offsets[key], axis=2) * 10
        assert np.all(np.isfinite(length))
        assert abs(length.max() - row['peak_mm']) < 1.0e-5, key
        assert int(np.count_nonzero(length > 0.001)) == row['vertices']
        assert (
            row['strokes']
            == sum(record['vertices'] > 0 for record in paths[key])
            == len(paths[key])
        )
        for stroke in paths[key]:
            assert len(stroke['stroke']) > 1 and stroke['peak_mm'] > 0
print('Checked both brush logs. New passes:', sum(map(len, paths.values())))
images = [i for i in bpy.data.images if i.source == 'FILE']
assert len(images) == 13 and all(im.packed_file and im.filepath.startswith('//') for im in images)
hashes = json.loads((HERE / 'maps.json').read_text())
assert {im.name for im in images} == hashes.keys()
for image in images:
    assert image.filepath == image.packed_files[0].filepath == '//studio/maps/' + image.name
    assert hashlib.sha256(image.packed_file.data).hexdigest() == hashes[image.name], image.name
print(
    len(images),
    'packed maps verified against source',
    scene['Mesh faces'],
    'faces',
    len(scene.objects),
    'objects',
)

node = centre_of_ring('The bend   •   cut stem', 49, 44)
branch = centre_of_ring('Lateral shoot', 0, 144)
assert (branch - node).length < 0.000002
print('Node alignment error, microns:', (branch - node).length * 1e6)
group = next(g for g in bpy.data.collections if g.name.startswith('05c'))
assert all(o.parent == objects['Move   •   Cosmos'] for o in group.objects)
mature = [objects['Ray    %02d' % i] for i in range(8)]
young = [objects['Uncurling   %d' % i] for i in range(1, 9)]
guards = [objects[f'Guard {i}'] for i in range(1, 9)]
membranes = [objects[f'Veil {i}'] for i in range(1, 9)]
lateral = objects['Lateral shoot']
assert {o['Pass'] for o in [lateral, *young, *guards, *membranes]} == set(sculpted)
for ob in [lateral, *young, *guards, *membranes]:
    assert ob['Native sculpt strokes'] == sculpted[ob['Pass']]['strokes']
for label, parts in [('Mature', mature), ('Young', young), ('Guard', guards), ('Inner', membranes)]:
    widths = np.concatenate([inspect_shell(o) for o in parts])
    print(label, 'thickness in mm, min/mean/max', widths.min(), widths.mean(), widths.max())
intersection_test(mature + young + guards + membranes)
print('Both heads, including the new involucre, have 32 closed, nonintersecting sheets.')
solid = bmesh.new()
solid.from_mesh(lateral.data)
assert all(e.is_manifold and e.is_contiguous for e in solid.edges)
assert solid.calc_volume(signed=True) > 0
solid.free()
intersection_test([lateral])


def shell_tree(ob):
    ob.data.calc_loop_triangles()
    return BVHTree.FromPolygons(
        [ob.matrix_world @ v.co for v in ob.data.vertices],
        [tuple(f.vertices) for f in ob.data.loop_triangles],
        all_triangles=True,
    )


base = shell_tree(lateral)
for part in guards + membranes + young:
    assert base.overlap(shell_tree(part)), part.name
print('The stem and receptacle share a continuous closed mesh.')
intersection_test([objects['Leaflet   •   opposite blade ' + str(i)] for i in (1, 2)])
assert objects['Fallen   13'].hide_render and not objects['Fallen   12'].hide_render
runpy.run_path(str(HERE / 'motion.py'))

# The alternative materials live outside the packed master. Exercise the real
# entry point last and discard all changes when this background process exits.
watercolor = runpy.run_path(str(HERE / 'watercolor.py'))
watercolor['apply']()
assert scene['Look'] == 'Watercolor' and scene.camera.data == lens
assert lens.dof.aperture_fstop == 25 and scene.cycles.samples == 145
assert abs(scene.cycles.adaptive_threshold - 0.012) < 1e-6
mask = watercolor['RESERVES']
assert any(a.name == mask and a.is_valid for a in scene.view_layers[0].aovs)
layers = next(n for n in nodes if n.type == 'R_LAYERS')
assert layers.scene == scene and layers.outputs[mask].is_linked
assert any(n.type == 'GROUP_OUTPUT' and n.inputs[0].is_linked for n in nodes)
print('Photo settings and watercolor masks verified.')
