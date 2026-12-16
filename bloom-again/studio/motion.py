"""Measure the transformed pins using the assembly in the .blend, including its drivers."""
import bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def test_window():
    objects=bpy.data.objects
    ctrl=objects['Open outward   •   hinge axis']
    shoe=objects['Slide   •   F']
    link=objects['Stay   •   A to F']
    original=ctrl.rotation_euler.z
    assert sum(len(o.animation_data.drivers) for o in (shoe,link))==4
    for o in [shoe,link]:
        for f in o.animation_data.drivers:
            assert f.driver.is_valid and f.driver.is_simple_expression,f.driver.expression
    def collider(o):
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    fixed={o.name:collider(o) for o in objects if o.type=='MESH' and o.name.startswith(('Foot  •  bedded','Foot  •  weep','Foot  •  canted','Foot  •  stepped','Foot  •  room stop','Masonry','Rebate','Hinge  •  fixed','Hinge  •  outer','Stay  •  retaining','Stay  •  end'))}
    members=[o for o in objects if o.type=='MESH' and o.parent in (ctrl,link) and
        o.name.startswith(('Casement','Hinge','Stay','Outer lip')) and 'paint skin' not in o.name]
    try:
        worst=0
        for degrees in sorted([*range(37),22.5]):
            ctrl.rotation_euler.z=-math.radians(degrees)
            bpy.context.view_layer.update()
            centre=ctrl.matrix_world@Vector((.0306,-.0765,0.))
            tip=link.matrix_world@Vector((0.,-.0745,0.))
            err=max((tip-shoe.matrix_world.translation).length,(link.matrix_world.translation-centre).length)
            worst=max(worst,err)
            assert err<.000001,(degrees,centre,tip,shoe.matrix_world.translation)
            y=shoe.matrix_world.translation.y
            assert -.0608<y<-.03708,(degrees,y)
            for member in members:
                model=collider(member)
                for name,body in fixed.items():
                    assert not model.overlap(body),(degrees,name,member.name)
        print('Checked 38 poses of the casement. Peak pivot error in microns:',round(worst*1.e6,4))
    finally:
        ctrl.rotation_euler.z=original
        bpy.context.view_layer.update()
test_window()
