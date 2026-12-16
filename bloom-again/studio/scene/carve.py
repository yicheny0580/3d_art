"""Bloom, Again | Sculpt Mode. Run ./blender --disable-autoexec -P carve.py.
All brushes work on the unmodified source meshes from the first edition.
The captured displacements are in centimetres in mesh space.
"""
from pathlib import Path
import math
import sys
import json
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.view3d_utils import location_3d_to_region_2d as project

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Run in a new Blender process with --background --factory-startup")

P = Path(__file__).resolve().parent
# The seed meshes precede all brush passes. Never apply these to the finished flower.
if '--' not in sys.argv or not sys.argv[sys.argv.index('--')+1:]:
    raise ValueError('Pass the original v1.0.0 seed .blend after --')
source = Path(sys.argv[sys.argv.index('--')+1]).resolve(strict=True)
D=bpy.data; C=bpy.context; S=C.scene

def log(*p):print(*p,flush=True)

def pos(obj):
    a=np.empty(3*len(obj.data.vertices),dtype='f')
    obj.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)

class Sculpt:

    def __init__(self,o,area,region):
        self.o=o
        self.region=region
        self.rv=area.spaces.active.region_3d
        self.view_to_world=self.rv.view_matrix.inverted().to_quaternion().normalized()
        self.anchor=self.rv.view_location.copy()
        self.o.rotation_mode='QUATERNION'
        self.o.location=self.anchor
        # Initialize the undo data used by Sculpt's raycast in background mode.
        assert bpy.app.background
        bpy.ops.ed.undo_push(message="Before native sculpt")
        self.look(0)
        if 'FINISHED' not in bpy.ops.object.mode_set(mode='SCULPT'):
            raise RuntimeError('Unable to enter Sculpt Mode')
        self.orig=pos(o)
        self.history=[];self.records=[]


    def look(self,angle):
        # Keep the factory view. Rotate the whole object instead of refreshing a GPU viewport.
        self.local_view=Quaternion((0,1,0),math.radians(angle))
        self.o.rotation_quaternion=self.view_to_world @ self.local_view.inverted()
        C.view_layer.update()
        self.px=(self.xy((0,1,0))-self.xy((0,0,0))).length

    def xy(self,p):
        return project(self.region,self.rv,self.o.matrix_world @ Vector(p))

    def on(self,t,s):
        # Bilinear lookup on the current surface only supplies the brush position.
        a,b=t*80,s*98
        i=min(int(a),79);j=min(int(b),97)
        vs=self.o.data.vertices; idx=99*i+j
        left=vs[idx].co.lerp(vs[idx+1].co,b-j)
        right=vs[idx+99].co.lerp(vs[idx+100].co,b-j)
        return left.lerp(right,a-i)
    # Each invocation below submits a single native brush stroke.

    def paint(self,tool,radius,strength,points,mode='NORMAL'):
        before=pos(self.o)
        asset='brushes/essentials_brushes-mesh_sculpt.blend/Brush/'+tool
        chosen=bpy.ops.brush.asset_activate(asset_library_type='ESSENTIALS',relative_asset_identifier=asset)
        if 'FINISHED' not in chosen:
            raise RuntimeError('Cannot load '+tool)
        paint=C.tool_settings.sculpt
        assert paint.brush.name==tool
        brush=paint.brush
        rad=round(self.px*radius)
        unified=paint.unified_paint_settings
        unified.use_unified_size=unified.use_unified_strength=True
        unified.size=rad; unified.strength=strength
        brush.use_pressure_strength=True
        stroke=[]
        for k,(co,p) in enumerate(points):
            xy=tuple(self.xy(co))
            stroke.append(dict(name=tool,mouse=xy,mouse_event=xy,location=tuple(co),pressure=p,size=rad,time=k*.014,x_tilt=0.,y_tilt=0.,is_start=k==0))
        self.records.append(dict(brush=tool,asset=asset,radius_px=rad,strength=strength,mode=mode,view_rotation=tuple(self.local_view),stroke=stroke))
        result=bpy.ops.sculpt.brush_stroke(stroke=stroke,mode=mode,override_location=False)
        assert 'FINISHED' in result
        C.view_layer.update()
        delta=pos(self.o)-before
        d=np.linalg.norm(delta,axis=1)
        m=int(np.argmax(d))
        n=int(np.count_nonzero(d>1.e-6))
        line='%02d  %-14s %-7s   %4d  peak %5.3f mm   at %s'%(len(self.history)+1,tool,mode,n,d.max()*10,str(divmod(m,99)))
        self.history.append(line)
        log(line)
        self.records[-1].update(vertices=n, peak_mm=round(float(10*d.max()),6))

    def grab(self,t,s,angle,radius,dx,dy):
        self.look(angle)
        start=self.on(t,s)
        distance=self.local_view@Vector((dx,dy,0))
        self.paint('Grab',radius,1.,[(start+float(step)*distance,1.) for step in np.linspace(0.,1.,15)])

    def line(self,tool,t1,s1,t2,s2,bow,radius,strength,count=38,mode='NORMAL'):
        self.look(0)
        points=[]
        for j in range(count):
            a=j/(count-1)
            t=t1*(1-a)+t2*a
            s=s1*(1-a)+s2*a+bow*math.sin(math.pi*a)
            p=.32+.65*max(0.,math.sin(math.pi*a))**.45
            points.append((self.on(t,s),p))
        self.paint(tool,radius,strength,points,mode)

def mount(name):
    with D.libraries.load(str(source)) as (src,dest):
        assert name in src.meshes
        dest.meshes=[name]
    m=dest.meshes[0];m.materials.clear()
    o=D.objects.new(name,m);C.collection.objects.link(o)
    o.select_set(True);C.view_layer.objects.active=o
    C.view_layer.update();m.update()
    coords=pos(o)*100.
    if name.startswith('Leaflet'):
        z=Vector((32.209,-53.35,14.64)).normalized()
        x=Vector((0.,0.,1.)).cross(z).normalized()
        y=z.cross(x)
    else:
        a=pos(o).reshape(81,99,3)
        y=Vector(a[-3,49]-a[0,49]).normalized()
        z=sum((pt.normal for pt in m.vertices),Vector()).normalized()
        x=y.cross(z).normalized();z=x.cross(y)
    rot=Matrix([x,y,z]);m.transform((rot*100).to_4x4());m.update()
    a=pos(o)
    m.transform(Matrix.Translation(Vector(-(a.max(axis=0)+a.min(axis=0))*.5)))
    m.update();C.view_layer.update()
    m.use_mirror_x=m.use_mirror_y=m.use_mirror_z=False
    return o, np.array(rot), coords

# The first two coordinates on a ray are length and width. Angles are the
# azimuth of the working view. Distances within the plane are centimetres.
pulls={
0:[(.58,.64,-57,1.42,-.55,-.04),(.81,.07,52,.92,-.68,-.19),
   (.95,.15,43,.5,-.4,-.24),(.89,.72,62,.64,.49,-.18),(.98,.66,-22,.39,.04,-.13)],
1:[(.63,.38,61,1.23,-.84,.04),(.83,.045,49,.87,-.79,-.21),
   (.92,.856,-58,.87,-.47,.03),(.945,.705,-28,.54,.19,-.22),(.71,.963,-42,.35,.21,-.04)],
2:[(.62,.65,-64,1.22,-.64,-.12),(.86,.073,32,.72,.32,-.18),
   (.97,.279,56,.58,-.54,-.13),(.92,.925,-47,.91,.62,-.12),(.904,.917,-22,.44,.29,-.19)],
3:[(.54,.56,-62,1.26,.67,.12),(.855,.055,53,.94,-.76,-.29),(.797,.012,22,.51,-.39,-.1),
   (.946,.9,54,.74,.45,-.33),(.98,.57,-14,.38,-.14,-.21),(.635,.965,60,.58,-.29,.16)],
4:[(.57,.62,57,1.38,.68,.06),(.86,.88,-60,.934,.89,-.34),
   (.947,.963,-30,.46,.21,-.18),(.94,.158,28,.69,-.22,-.16),(.77,.303,-61,.79,-.34,.19)],
5:[(.513,.56,54,1.46,-.71,-.02),(.771,.038,46,.79,-.57,-.27),
   (.898,.792,-59,.86,-.64,-.22),(.941,.592,14,.41,-.09,-.16),(.79,.967,-51,.58,.43,-.18)],
6:[(.681,.57,-62,1.46,-.77,-.19),(.733,.091,56,.77,.4,-.14),
   (.953,.269,28,.5,-.26,-.24),(.83,.838,-51,.84,.64,.07),(.956,.822,-59,.45,.38,-.16)],
7:[(.541,.627,51,1.25,-.83,.06),(.852,.146,56,.94,-.72,-.24),
   (.93,.079,34,.49,-.27,-.08),(.94,.616,58,.81,.61,-.11),(.73,.962,-49,.62,.58,-.22)],
12:[(.623,.769,-56,1.26,.61,-.092),(.78,.95,-48,.63,.43,-.08),
    (.924,.268,63,.77,-.61,-.22),(.768,.077,41,.59,-.48,-.09),(.293,.784,52,.46,.19,-.072)],
13:[(.38,.623,46,1.,-.63,-.073),(.652,.103,46,.781,-.68,-.15),
    (.861,.852,-51,.65,.67,-.14),(.903,.134,28,.48,-.36,-.17)]}
pleats=[(.578,.273,.908),(.416,.183,.791),(.48,.252,.843),(.564,.24,.921),
        (.392,.196,.797),(.541,.227,.841),(.58,.24,.879),(.473,.196,.842)]
def fluting(s,id):
    for p in pulls[id]:s.grab(*p)
    mid,lo,hi=pleats[id%8]
    # Long gathered vein. Shorter creases split as the ligule widens.
    bow=.024*math.cos(1.68*id)
    s.line('Draw',.106,.483,.874,mid,bow,.213,.415,57)
    s.line('Crease Sharp',.229,.558,.941,mid+.087,bow*.88,.173,.433,54)
    s.line('Draw',.26,.371,.872,lo+.105,-bow,.198,.391,46)
    s.line('Crease Sharp',.41,.288,.968,lo-.065,-bow*.8,.136,.463,43)
    s.line('Draw',.39,.731,.95,hi,.012,.149,.4,36)
    s.line('Crease Sharp',.54,.728,.96,hi-.075,-.017,.14,.357,29)
    s.line('Smooth',.22,.54,.94,mid+.079,bow,.198,.29,49)
    s.line('Smooth',.284,.372,.905,lo+.091,-bow,.167,.214,38)
    s.line('Smooth',.438,.294,.969,lo-.068,-bow,.148,.213,32)
    s.line('Smooth',.52,.74,.955,hi-.037,.003,.174,.271,37)
def run():
    for o in list(D.objects): D.objects.remove(o,do_unlink=True)
    area=next(a for a in C.screen.areas if a.type=='VIEW_3D')
    reg=next(r for r in area.regions if r.type=='WINDOW')
    data={};book={};stats={}
    with C.temp_override(area=area,region=reg):
        log('Blender',bpy.app.version_string,'background',bpy.app.background,'region',reg.width,reg.height)
        for i in list(pulls)+list(leaf_plan):
            name=('Ray    %02d'%i if i<8 else 'Fallen   %02d'%i) if i<20 else 'Leaflet   •   opposite blade '+str(i-19)
            log('Sculpting',name)
            o,rot,coords=mount(name)
            initial=pos(o)
            s=Sculpt(o,area,reg)
            if i<20:fluting(s,i)
            else:leaf_strokes(s,i,coords)
            bpy.ops.object.mode_set(mode='OBJECT')
            delta=np.asarray((pos(o)-initial)@rot,dtype='f')
            amp=np.linalg.norm(delta,axis=1)*10.
            assert np.all(np.isfinite(amp)) and amp.max()<8
            data[name]=delta
            stats[name]=dict(strokes=sum(r['vertices']>0 for r in s.records),
                vertices=int(np.count_nonzero(amp>.001)),peak_mm=round(float(amp.max()),4))
            log(name,stats[name])
            book[name]=s.records
            D.objects.remove(o,do_unlink=True)
            C.view_layer.update()
    import gzip
    np.savez_compressed(P/'brushes.npz',**data)
    (P/'brushes.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    (P/'paths.json.gz').write_bytes(gzip.compress(json.dumps(book,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))

# Locations on the 1370 px working proof. They are looked up on the
# camera-facing leaf surface, then projected into the sculpt workspace.
leaf_plan={
20:[
(851,100,48,.62,-.23,.42),(774,153,-42,.73,-.60,.16),
(719,199,41,.41,-.26,.14),(868,156,-23,.44,.16,-.2),
(934,128,51,.51,-.31,.31),(1103,120,47,.86,.11,-.51),
(1016,164,-44,.48,.26,-.11),(1158,223,-38,.89,.49,.21),
(1149,314,47,1.09,-.72,-.43),(1187,372,-33,.76,-.29,-.54),
(1073,348,-48,.77,-.6,-.13),(1006,373,54,.643,.35,-.56),
(949,422,-43,.69,.43,-.16),(908,335,55,.53,-.36,-.14),
(841,309,26,.78,-.31,.28),(855,365,-36,.57,-.31,.21)],
21:[
(182,603,42,.83,-.46,.17),(170,637,-39,.42,.19,-.31),
(272,556,-48,.66,-.47,.41),(147,509,48,.72,.35,-.24),
(169,516,41,.62,.32,.07),(330,466,44,.765,-.55,-.16),
(351,520,-38,.55,.11,-.39),(193,408,-26,.71,-.39,.39),
(292,308,43,.68,-.39,-.44),(362,304,48,.601,.41,-.31),
(413,286,-49,.59,.45,.19),(510,425,31,.51,-.18,-.38)]
}
creases={
20:[((738,201),(808,126)),((969,148),(1076,120)),((808,321),(911,366)),
    ((988,273),(1004,374)),((1094,283),(1167,355)),((1013,220),(1108,206))],
21:[((245,475),(186,595)),((355,423),(342,505)),((297,373),(202,397)),
    ((396,304),(305,302)),((267,456),(169,485))]}
def leaf_strokes(s,i,points):
    eye=np.array([33.2,-53.35,27.89])
    back=eye-[.991,0.,13.25];back/=np.linalg.norm(back)
    right=np.cross([0.,0.,1.],back);right/=np.linalg.norm(right)
    up=np.cross(back,right)
    v=points-np.array([.5029,-.8645,0.])*6.85-eye
    sx=.5+(v@right)/(-v@back)*66.1/28.8
    sy=.5-(v@up)/(-v@back)*66.1/36.
    xy=np.c_[(sx-.239)*1370/.469,(sy-.262)*1370/.469*1.25]
    def point(x,y):
        j=np.argmin(((xy[:,0]-x)**2+(xy[:,1]-y)**2))
        return s.o.data.vertices[int(j)].co.copy()
    for x,y,angle,radius,dx,dy in leaf_plan[i]:
        s.look(angle)
        p=point(x,y)
        move=s.local_view@Vector((dx,dy,0))
        s.paint('Grab',radius,1.,[(p+move*float(k),1.) for k in np.linspace(0.,1.,15)])
    s.look(0.)
    for start,end in creases[i]:
        a,b=np.array(start),np.array(end)
        def arc():
            return [(point(*(a*(1-t)+b*t)),float(.28+.67*math.sin(t*math.pi))) for t in np.linspace(0.,1.,32)]
        s.paint('Crease Sharp',.141,.337,arc())
        s.paint('Smooth',.165,.227,arc())
run()
