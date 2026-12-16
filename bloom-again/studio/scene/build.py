"""Bloom, Again  ·  黄昏六点  |  Original Cycles still life
All geometry helpers take centimetres. The file itself is in metres.
Run with ./bloom rebuild. Only packed maps are read from the main file.
"""

import json
import math
import random
import runpy
import sys
import tempfile
import time
from math import atan2, cos, exp, pi, radians, sin, sqrt, tau
from pathlib import Path
from random import choice
from random import random as R
from random import uniform as U

import bpy
import mathutils
import numpy as np
from mathutils import Euler, Matrix
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent.parent
SCENE_DIR = HERE / 'scene'
preset = json.loads((SCENE_DIR / 'preset.json').read_text())
settings = {key: value for group in preset.values() for key, value in group.items()}
if len(settings) != sum(map(len, preset.values())):
    raise ValueError('Duplicate key across groups in preset.json')
destination = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
if (
    destination.exists()
    or destination.suffix.lower() != '.blend'
    or not destination.parent.is_dir()
):
    raise ValueError('Choose a new .blend path in an existing directory.')
# Keep only one set of the input scans and light maps, inside the .blend.
assets = tempfile.TemporaryDirectory()
maps = Path(assets.name)
for image in bpy.data.images:
    if image.source == 'FILE':
        assert image.packed_file and Path(image.name).name == image.name, image.name
        (maps / image.name).write_bytes(image.packed_file.data)


def option(k, default):
    return type(default)(settings.get(k, default))


def run(f):
    path = SCENE_DIR / (f + '.py')
    exec(compile(path.read_text(), str(path), 'exec'), globals())


bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context
D = bpy.data
S = C.scene
S.name = 'Bloom, Again   •   第二次开花'
S.unit_settings.system = 'METRIC'
S.unit_settings.length_unit = 'CENTIMETERS'
S.render.engine = 'CYCLES'
cy = S.cycles
runpy.run_path(str(HERE / 'render.py'))['select_device'](S)
print('Device', cy.device, flush=True)
cy.preview_samples = 32
cy.use_denoising = True
cy.use_preview_denoising = True
cy.max_bounces = 18
cy.diffuse_bounces = 4
cy.glossy_bounces = 7
cy.transmission_bounces = 16
cy.transparent_max_bounces = 20
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.blur_glossy = 0.45
cy.sample_clamp_indirect = 10
cy.use_light_tree = True
cy.use_adaptive_sampling = True
cy.filter_width = 1.35


def collection(name):
    global col
    col = D.collections.new(name)
    S.collection.children.link(col)
    return col


def obj(name, data, loc=(0, 0, 0)):
    a = D.objects.new(name, data)
    col.objects.link(a)
    a.location = V(loc) * 0.01
    return a


def aim(o, at):
    o.rotation_euler = (V(at) * 0.01 - o.location).to_track_quat('-Z', 'Y').to_euler()


def mesh(name, verts, faces, mat=None, smooth=True, uv=None):
    m = D.meshes.new(name)
    m.from_pydata([(x * 0.01, y * 0.01, z * 0.01) for x, y, z in verts], [], faces)
    m.update()
    if mat:
        m.materials.append(mat)
    if smooth:
        m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), dtype=bool))
    if uv is not None:
        lyr = m.uv_layers.new(name='Surface')
        inds = np.empty(len(m.loops), dtype=np.int32)
        m.loops.foreach_get('vertex_index', inds)
        lyr.data.foreach_set('uv', np.asarray(uv, np.float32)[inds].ravel())
    return obj(name, m)


def box(name, loc, dims, mat, bev=0, rot=None):
    x, y, z = (d / 2 for d in dims)
    vs = [(i * x, j * y, k * z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    a = mesh(
        name,
        vs,
        [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (0, 4, 6, 2), (2, 6, 7, 3)],
        mat,
        False,
    )
    a.location = V(loc) * 0.01
    if bev:
        b = a.modifiers.new('Rounded edges', 'BEVEL')
        b.width = 0.01 * bev
        b.segments = 4
        b.harden_normals = True
        a.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    if rot:
        a.rotation_euler = rot
    return a


run('nodes')


def tex(file, uv=None, ext='CLIP', colors='Non-Color', interp='Linear'):
    img = D.images.load(str(maps / file), check_existing=True)
    img.colorspace_settings.name = colors
    return N(
        'TexImage',
        {0: uv if uv is not None else uvcoord()},
        image=img,
        extension=ext,
        interpolation=interp,
    )


def illum(typ, name, pos, targ, pow, c, size=0.0, height=0.0):
    d = D.lights.new(name, typ)
    a = obj(name, d, pos)
    aim(a, targ)
    d.energy = pow
    d.color = c
    if typ == 'AREA':
        d.shape = 'RECTANGLE' if height else 'DISK'
        d.size = size * 0.01
        if height:
            d.size_y = height * 0.01
    elif typ == 'SUN':
        d.angle = radians(size)
    else:
        d.shadow_soft_size = size * 0.01
    return a


# The courtyard branches are placed in this original 66.1 mm projection.
# compose.photography() sets the final camera after all geometry is present.
collection('01   |   Portrait  ·  ' + str(option('LENS', 58.0)) + ' mm')
camera = obj(
    'After rain',
    D.cameras.new('Portrait lens'),
    (option('CX', 32.0), option('CY', -55.0), option('CZ', 25.0)),
)
aim(camera, (option('TX', 0.0), option('TY', 0.0), option('TZ', 14.83)))
S.camera = camera
lens = camera.data
lens.lens = option('LENS', 58.0)
lens.sensor_fit = 'VERTICAL'
lens.sensor_height = 36
lens.clip_start = 0.015
lens.dof.use_dof = True
lens.dof.aperture_blades = 9
lens.dof.aperture_rotation = 0.11
lens.passepartout_alpha = 1.0


def assemble():
    for part in (
        'forms',
        'room',
        'wear',
        'glass',
        'flora',
        'rain',
        'splash',
        'outside',
        'inside',
        'light',
        'refraction',
        'finish',
    ):
        run(part)


assemble()
for m in list(D.materials) + list(D.worlds) + list(D.lights):
    if m.node_tree:
        arrange(m.node_tree)
run('curate')
bpy.ops.file.pack_all()
assets.cleanup()
# Compose with the final light and camera before placing the new head.
runpy.run_path(str(HERE / 'scene/compose.py'), init_globals={'studio': globals()})
runpy.run_path(str(HERE / 'flower.py'), init_globals={'lib': globals(), 'destination': destination})
