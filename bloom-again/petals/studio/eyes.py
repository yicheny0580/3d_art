"""Check the packed edition and the recorded brush passes.
Run ./blender '../Bloom Again.blend' -P eyes.py
"""
import collections
import gzip
import itertools
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

def check(objects):
    """Check each sheet against itself and its peers. Adjacent faces share edges."""
    data=[]
    for obj in objects:
        mesh=obj.data
        mesh.calc_loop_triangles()
        points=[obj.matrix_world @ v.co for v in mesh.vertices]
        tris=[tuple(t.vertices) for t in mesh.loop_triangles]
        tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
        data.append((tree,tris))
    for i,j in itertools.combinations_with_replacement(range(len(data)),2):
        ta,a=data[i]
        tb,b=data[j]
        hits=[(r,t) for r,t in ta.overlap(tb)
              if i!=j or (r>t and not set(a[r]).intersection(b[t]))]
        if hits:
            raise ValueError((objects[i].name,objects[j].name,len(hits),hits[:3]))
    print('Passed intersection test:',[o.name for o in objects])

root=Path(__file__).resolve().parent
scene=bpy.context.scene
objects=bpy.data.objects
stats=json.loads((root/'brushes.json').read_text())
records=json.loads(gzip.decompress((root/'paths.json.gz').read_bytes()))
assert stats==json.loads(bpy.data.texts['01   ·   Sculpt   /   brush log.json'].as_string())
assert bpy.data.texts['02   ·   Sculpt   /   paths and brushes.txt'].as_string()==(root/'carve.py').read_text()
assert set(stats)==set(records)
tools=collections.Counter()
with np.load(root/'brushes.npz') as archive:
    assert set(archive.files)==set(stats)
    for name,entry in stats.items():
        o=objects[name]
        offsets=archive[name]
        assert offsets.shape==(o.get('Skin samples',len(o.data.vertices)),3) and np.isfinite(offsets).all()
        distances=np.linalg.norm(offsets,axis=1)*10
        assert abs(distances.max()-entry['peak_mm'])<.0001
        assert np.count_nonzero(distances>.001)==entry['vertices']
        strokes=records[name]
        assert entry['strokes']==len(strokes)==o['Native sculpt strokes']
        for stroke in strokes:
            assert stroke['vertices']>0 and len(stroke['stroke'])>=2
            tools[stroke['brush']]+=1
print('Active strokes:',dict(tools))
assert scene['Native strokes']==sum(tools.values())==200
maps=[img for img in bpy.data.images if img.source=='FILE']
assert len(maps)==13 and all(img.packed_file and img.packed_file.size for img in maps)
assert scene.render.engine=='CYCLES'
assert scene.render.image_settings.color_depth=='16'
assert (scene.render.resolution_x,scene.render.resolution_y)==(3200,4000)
assert scene.camera.data.dof.use_dof
assert scene['Mesh faces']==sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH')
print('Packed maps:',len(maps),'mesh faces:',scene['Mesh faces'])
check([objects['Ray    %02d'%i] for i in range(8)])
check([objects['Fallen   %02d'%i] for i in (12,13)])
check([objects['Leaflet   •   opposite blade '+str(i)] for i in (1,2)])
import bmesh
assert scene['Edition']=='bloom-again/v1.2.0'
assert json.loads(bpy.data.texts['03   ·   Cosmos   /   spectrum.json'].as_string())==json.loads((root/'spectrum.json').read_text())
assert bpy.data.texts['READ ME  ·  第二次开花'].as_string()==(root/'note.txt').read_text()
shells=[objects['Ray    %02d'%i] for i in range(8)]+[objects['Fallen   %02d'%i] for i in (12,13)]
calipers=[]
for o in shells:
    bm=bmesh.new()
    bm.from_mesh(o.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
    assert bm.calc_volume(signed=True)>0,o.name
    bm.free()
    n=o['Skin samples']
    vs=np.empty(6*n,'f')
    o.data.vertices.foreach_get('co',vs)
    vs=vs.reshape(-1,3)
    mm=np.linalg.norm(vs[:n]-vs[n:],axis=1)*1000.
    measured=np.empty(2*n,'f')
    o.data.attributes['Thickness (mm)'].data.foreach_get('value',measured)
    assert np.max(np.abs(np.tile(mm,2)-measured))<.000062,o.name
    assert abs(mm.mean()-o['Mean thickness (mm)'])<.000006
    assert .056<mm.min() and mm.max()<.234 and len(o.data.polygons)==16036
    calipers.append(mm)
    tree=o.active_material.node_tree
    assert not any(n.type in ['LIGHT_PATH','BSDF_TRANSPARENT','BSDF_TRANSLUCENT'] for n in tree.nodes)
    pr=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    assert pr.subsurface_method=='RANDOM_WALK' and pr.inputs['Subsurface Weight'].default_value>0.
    assert o.visible_shadow
print('Closed skins:',len(calipers))
print('Flower caliper, mm (min, mean, max):',*[round(float(f(calipers[:8])),6) for f in (np.min,np.mean,np.max)])
exec(compile((root/'motion.py').read_text(),'motion.py','exec'))
