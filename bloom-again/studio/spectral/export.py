"""Run inside Blender. Evaluate material fields with Geometry Nodes, without lighting."""

import json
import os
import zlib
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get('BLOOM_MITSUBA_CACHE', ROOT / 'build' / 'mitsuba'))
CACHE.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
camera = scene.camera
lens = camera.data
world = scene.world.node_tree.nodes['Background'].inputs
info = {
    'camera': np.array(camera.matrix_world).tolist(),
    'lens': lens.lens,
    'width': lens.sensor_width,
    'focus': lens.dof.focus_distance,
    'fstop': lens.dof.aperture_fstop,
    'blades': lens.dof.aperture_blades,
    'world': [c * world[1].default_value for c in world[0].default_value[:3]],
    'exposure': scene.view_settings.exposure,
    'lights': [],
    'materials': [],
    'objects': [],
}
for obj in scene.objects:
    if obj.hide_render or obj.type != 'LIGHT':
        continue
    l = obj.data
    info['lights'].append(
        {
            'name': obj.name,
            'matrix': np.array(obj.matrix_world).tolist(),
            'power': l.energy,
            'color': list(l.color),
            'type': l.type,
            'size': [getattr(l, 'size', 0), getattr(l, 'size_y', 0)],
            'angle': getattr(l, 'angle', 0),
            'glossy': obj.visible_glossy,
            'transmission': obj.visible_transmission,
        }
    )


def array(data, prop, width=3, dtype='f'):
    v = np.empty((len(data), width), dtype)
    data.foreach_get(prop, v.ravel())
    return v


def assign(socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        socket.id_data.links.new(value, socket)
    else:
        socket.default_value = value


class Fields:
    """Recreate the connected subset of a shader upstream of the surface closures."""

    def __init__(self, material):
        self.mat = material
        self.memo = {}
        g = self.group = bpy.data.node_groups.new('Material fields', 'GeometryNodeTree')
        g.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        g.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        self.geom = self.node('NodeGroupInput').outputs[0]
        nodes = material.node_tree.nodes
        self.strength = 1.0
        self.eta = 0.0
        self.transmit = 0.0
        self.f0 = 0.04
        self.emission = False
        principal = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        glass = next((n for n in nodes if n.type == 'BSDF_GLASS'), None)
        if glass:
            self.eta = glass.inputs['IOR'].default_value
            self.store('rough', self.input(glass.inputs['Roughness']))
            self.store('base', self.input(glass.inputs['Color']), 'FLOAT_COLOR')
            if principal:
                coat = next(
                    n
                    for n in nodes
                    if n.type == 'MIX_SHADER' and n.inputs[2].links[0].from_node == principal
                )
                self.store('residue', self.input(coat.inputs[0]))
        elif principal:
            self.store('base', self.input(principal.inputs['Base Color']), 'FLOAT_COLOR')
            self.store('rough', self.input(principal.inputs['Roughness']))
            self.store('metal', self.input(principal.inputs['Metallic']))
            ior = principal.inputs['IOR'].default_value
            self.f0 = (
                ((ior - 1) / (ior + 1)) ** 2
                * 2
                * principal.inputs['Specular IOR Level'].default_value
            )
            for n in nodes:
                if (
                    n.type == 'MIX_SHADER'
                    and n.inputs[2].links[0].from_node.type == 'BSDF_TRANSLUCENT'
                ):
                    self.transmit = n.inputs[0].default_value
        else:
            emit = next(n for n in nodes if n.type == 'EMISSION')
            self.strength = emit.inputs['Strength'].default_value
            self.emission = True
            self.store('base', self.input(emit.inputs['Color']), 'FLOAT_COLOR')
        # Accumulate the bump stack in metres. Differentiate along the
        # actual tessellation later, leaving the geometric normals intact.
        height = None
        for bump in (n for n in nodes if n.type == 'BUMP'):
            if (
                glass
                and 'Normal' in bump.inputs
                and not any(k.to_node.type in ('BUMP', 'BSDF_GLASS') for k in bump.outputs[0].links)
            ):
                continue
            h = self.node('ShaderNodeMath')
            h.operation = 'MULTIPLY'
            assign(h.inputs[0], self.input(bump.inputs['Height']))
            amount = bump.inputs['Strength'].default_value * bump.inputs['Distance'].default_value
            assign(h.inputs[1], -amount if bump.invert else amount)
            if height is not None:
                ad = self.node('ShaderNodeMath')
                ad.operation = 'ADD'
                assign(ad.inputs[0], height)
                assign(ad.inputs[1], h.outputs[0])
                height = ad.outputs[0]
            else:
                height = h.outputs[0]
        if height is not None:
            self.store('relief', height)
        assign(self.node('NodeGroupOutput').inputs[0], self.geom)

    def node(self, kind):
        return self.group.nodes.new(kind)

    def store(self, key, value, dtype='FLOAT'):
        n = self.node('GeometryNodeStoreNamedAttribute')
        n.data_type = dtype
        n.domain = 'POINT'
        assign(n.inputs[0], self.geom)
        assign(n.inputs['Name'], 'export_' + key)
        assign(n.inputs['Value'], value)
        self.geom = n.outputs[0]

    def attr(self, name, kind='FLOAT_VECTOR'):
        n = self.node('GeometryNodeInputNamedAttribute')
        n.data_type = kind
        assign(n.inputs[0], name)
        return n.outputs[0]

    def input(self, i):
        if not i.is_linked:
            a = i.default_value
            return tuple(a) if hasattr(a, '__len__') else a
        port = i.links[0].from_socket
        if port not in self.memo:
            self.memo[port] = self.output(port)
        return self.memo[port]

    def output(self, p):
        n = p.node
        if n.type == 'NEW_GEOMETRY':
            assert p.name == 'Position'
            return self.node('GeometryNodeInputPosition').outputs[0]
        if n.type == 'TEX_COORD':
            return self.attr({'UV': 'Surface', 'Object': 'local'}[p.name])
        if n.type == 'OBJECT_INFO':
            return self.attr('seed', 'FLOAT')
        if n.type == 'ATTRIBUTE':
            return self.attr(n.attribute_name, 'FLOAT' if p.type == 'VALUE' else 'FLOAT_VECTOR')
        if n.type == 'TEX_IMAGE':
            a = self.node('GeometryNodeImageTexture')
            a.interpolation = n.interpolation
            a.extension = n.extension
            assign(a.inputs[0], n.image)
            assign(a.inputs[1], self.input(n.inputs[0]))
            return a.outputs[0]
        if n.type == 'COMBINE_COLOR':
            a = self.node('ShaderNodeCombineXYZ')
            for i in range(3):
                assign(a.inputs[i], self.input(n.inputs[i]))
            return a.outputs[0]
        a = self.node(n.bl_idname)
        for name in (
            'operation',
            'blend_type',
            'use_clamp',
            'noise_dimensions',
            'noise_type',
            'normalize',
        ):
            if hasattr(n, name):
                setattr(a, name, getattr(n, name))
        if n.type == 'VALTORGB':
            ramp = a.color_ramp
            ramp.interpolation = n.color_ramp.interpolation
            for j, e in enumerate(n.color_ramp.elements):
                dest = ramp.elements[j] if j < 2 else ramp.elements.new(e.position)
                dest.position = e.position
                dest.color = e.color
        for j, i in enumerate(n.inputs):
            if i.enabled:
                assign(a.inputs[j], self.input(i))
        return a.outputs[list(n.outputs).index(p)]


def attribute(m, key, default=0.0):
    a = m.attributes.get(key)
    if a is None:
        return np.full(len(m.vertices), default, 'f')
    return array(a.data, 'value', 1).ravel()


def project():
    # Freeze the modifier stack first. The original file is never saved.
    deps = bpy.context.evaluated_depsgraph_get()
    groups = {}
    for ob in list(scene.objects):
        if ob.type != 'MESH' or ob.hide_render or not (ob.visible_camera or ob.visible_shadow):
            continue
        m = bpy.data.meshes.new_from_object(
            ob.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps
        )
        pos = array(m.vertices, 'co')
        m.transform(ob.matrix_world)
        if ob.name.startswith('Leaflet'):
            m.attributes.new('local', 'FLOAT_VECTOR', 'POINT').data.foreach_set(
                'vector', pos.ravel()
            )
        m.attributes.new('seed', 'FLOAT', 'POINT').data.foreach_set(
            'value', np.full(len(pos), zlib.crc32(ob.name.encode()) / 4294967296, 'f')
        )
        mat = m.materials[0]
        groups.setdefault(mat, []).append((ob, m))
    cache_object = bpy.data.objects.new('Fields', bpy.data.meshes.new('Empty'))
    scene.collection.objects.link(cache_object)
    mod = cache_object.modifiers.new('Material fields', 'NODES')
    offsets = [0, 0]
    batches = []
    for mat, pairs in groups.items():
        fields = Fields(mat)
        mod.node_group = fields.group
        mat_index = len(info['materials'])
        info['materials'].append(
            {
                'name': mat.name,
                'eta': fields.eta,
                'transmit': fields.transmit,
                'f0': fields.f0,
                'emission': fields.emission,
            }
        )
        if len(pairs[0][1].materials) > 1:
            sub = pairs[0][1].materials[1]
            interface = Fields(sub)
            info['materials'].append(
                {
                    'name': sub.name,
                    'eta': interface.eta,
                    'transmit': 0.0,
                    'f0': 0.0,
                    'emission': False,
                }
            )
        start = len(batches)
        for ob, m in pairs:
            cache_object.data = m
            if ob.name.startswith(
                ('Ray    ', 'Uncurling', 'Bowed board', '3 mm glazing', 'The skyline')
            ):
                # Subdivide linearly to retain high frequencies in procedural pigments.
                subdiv = cache_object.modifiers.new('Sample density', 'SUBSURF')
                subdiv.subdivision_type = 'SIMPLE'
                subdiv.levels = 7 if ob.name == 'The skyline' else 1
                cache_object.modifiers.move(1, 0)
            bpy.context.view_layer.update()
            mesh = cache_object.evaluated_get(deps).data
            v = array(mesh.vertices, 'co')
            n = array(mesh.vertices, 'normal')
            mesh.calc_loop_triangles()
            tri = array(mesh.loop_triangles, 'vertices', 3, 'i')
            which = array(mesh.loop_triangles, 'material_index', 1, 'i') + mat_index
            if not ob.visible_camera:
                which[:] = -1
            col = array(mesh.attributes['export_base'].data, 'color', 4)[:, :3] * fields.strength
            rough = attribute(mesh, 'export_rough', 0.5)
            coat = (
                attribute(mesh, 'export_residue') if fields.eta else attribute(mesh, 'export_metal')
            )
            thick = attribute(mesh, 'Thickness (mm)')
            info['objects'].append(
                {'name': ob.name, 'start': offsets[1], 'count': len(tri), 'vertices': len(v)}
            )
            batches.append(
                (
                    v,
                    n,
                    col,
                    np.stack((rough, coat, thick), -1),
                    tri + offsets[0],
                    which,
                    attribute(mesh, 'export_relief'),
                )
            )
            offsets[0] += len(v)
            offsets[1] += len(tri)
            if len(cache_object.modifiers) > 1:
                cache_object.modifiers.remove(subdiv)
        print(
            mat_index,
            mat.name,
            len(pairs),
            np.concatenate([a[2] for a in batches[start:]]).mean(axis=0),
            flush=True,
        )
    for key, column in zip(
        ('vertices', 'normals', 'base', 'surface', 'triangles', 'material', 'relief'), zip(*batches)
    ):
        np.save(CACHE / (key + '.npy'), np.concatenate(column))
    (CACHE / 'scene.json').write_text(json.dumps(info, ensure_ascii=False, indent=2))
    print('Exported', len(batches), 'objects,', offsets, flush=True)


project()
