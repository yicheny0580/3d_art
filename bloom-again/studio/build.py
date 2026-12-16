"""Bloom, Again  ·  黄昏六点  |  Original Cycles still life
 All geometry helpers take centimetres. The file itself is in metres.
 Usage from studio: ./blender -P build.py -- study 800 12
"""
import sys, os, bpy, math, random, time, mathutils
import numpy as np
from mathutils import Vector as V, Matrix, Euler
from math import pi, sin, cos, sqrt, atan2, exp, tau, radians
from random import uniform as U, random as R, choice
os.chdir(os.path.dirname(os.path.realpath(__file__)))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
tag=args[0] if args else 'study'
H=int(args[1]) if len(args)>1 else 840
samples=int(args[2]) if len(args)>2 else 12
def option(k,default):
    return type(default)(os.getenv(k,default))
save=option('SAVE',0)
def run(f): exec(compile(open(f+'.py').read(),f+'.py','exec'),globals())
bpy.ops.wm.read_factory_settings(use_empty=True)
C=bpy.context; D=bpy.data; S=C.scene
S.name='Bloom, Again   •   第二次开花'
S.unit_settings.system='METRIC'; S.unit_settings.length_unit='CENTIMETERS'
S.render.engine='CYCLES'
cy=S.cycles
prefs=C.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL'; prefs.refresh_devices()
    for dev in prefs.devices: dev.use=(dev.type=='METAL')
    cy.device='GPU'
except: cy.device='CPU'
if option('CPU',0):cy.device='CPU'
print('Device',cy.device,flush=True)
cy.samples=samples; cy.preview_samples=32; cy.use_denoising=True; cy.use_preview_denoising=True
cy.max_bounces=18; cy.diffuse_bounces=4; cy.glossy_bounces=7; cy.transmission_bounces=16; cy.transparent_max_bounces=20
cy.caustics_reflective=False; cy.caustics_refractive=False
cy.blur_glossy=.45; cy.sample_clamp_indirect=10; cy.use_light_tree=True
cy.use_adaptive_sampling=True; cy.adaptive_threshold=option('THRESH',.024 if H>1600 else .065)
cy.adaptive_min_samples=min(16,samples//2); cy.filter_width=1.35
rr=S.render; rr.resolution_y=H;rr.resolution_x=round(.8*H);rr.resolution_percentage=100
rr.image_settings.file_format='PNG'; rr.image_settings.color_mode='RGB';rr.image_settings.color_depth='16' if H>1600 else '8'
rr.filepath=os.path.abspath('tests/'+tag+'.png')
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=option('EV',.038)
def collection(name):
    global col
    col=D.collections.new(name);S.collection.children.link(col);return col
def obj(name,data,loc=(0,0,0)):
    a=D.objects.new(name,data);col.objects.link(a);a.location=V(loc)*.01;return a
def aim(o,at): o.rotation_euler=(V(at)*.01-o.location).to_track_quat('-Z','Y').to_euler()
def mesh(name,verts,faces,mat=None,smooth=True,uv=None):
    m=D.meshes.new(name);m.from_pydata([(x*.01,y*.01,z*.01) for x,y,z in verts],[],faces);m.update()
    if mat:m.materials.append(mat)
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype=bool))
    if uv is not None:
        lyr=m.uv_layers.new(name='Surface')
        inds=np.empty(len(m.loops),dtype=np.int32);m.loops.foreach_get('vertex_index',inds)
        lyr.data.foreach_set('uv',np.asarray(uv,np.float32)[inds].ravel())
    return obj(name,m)
def box(name,loc,dims,mat,bev=0,rot=None):
    x,y,z=(d/2 for d in dims)
    vs=[(i*x,j*y,k*z) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    a=mesh(name,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(0,4,6,2),(2,6,7,3)],mat,False)
    a.location=V(loc)*.01
    if bev:
        b=a.modifiers.new('Rounded edges','BEVEL');b.width=.01*bev;b.segments=4;b.harden_normals=True
        a.modifiers.new('Normals','WEIGHTED_NORMAL')
    if rot:a.rotation_euler=rot
    return a
def link(s,t): nodes.id_data.links.new(s,t)
def node(kind,**kw):
    t=nodes.new('ShaderNode'+kind)
    for k,v in kw.items():setattr(t,k,v)
    return t
def put(t,key,val):
    if isinstance(val,bpy.types.NodeSocket):link(val,t.inputs[key])
    else:t.inputs[key].default_value=val
def N(typ,inputs={},index=0,**kw):
    a=node(typ,**kw)
    for k,v in inputs.items():put(a,k,v)
    return a.outputs[index]
def mathn(op,a,b=0.):return N('Math',{0:a,1:b},operation=op)
def mul(a,b):return mathn('MULTIPLY',a,b)
def add(a,b):return mathn('ADD',a,b)
def power(a,b):return mathn('POWER',a,b)
def vec(op,a,b):return N('VectorMath',{0:a,1:b},operation=op)
def stretch(a,b):return vec('MULTIPLY',a,b)
def mix(f,a,b,mode='MIX'):return N('MixRGB',{0:f,1:a,2:b},blend_type=mode)
def cmul(a,b):return mix(1.,a,b,'MULTIPLY')
def ramp(t,*pts,method='LINEAR'):
    a=node('ValToRGB'); r=a.color_ramp;r.interpolation=method
    for i,(pos,c) in enumerate(pts):
        e=r.elements[i] if i<2 else r.elements.new(pos)
        e.position=pos; e.color=(c,c,c,1) if type(c) in (float,int) else (*c,1) if len(c)==3 else c
    put(a,0,t);return a.outputs[0]
def attr(s):return N('Attribute',attribute_name=s)
def coord(mode='Position'):return N('NewGeometry',index=mode)
def sep(a):return [N('SeparateXYZ',{0:a},index=j) for j in range(3)]
def uvcoord():return N('TexCoord',index='UV')
def getuv(x,y):return N('CombineXYZ',{0:x,1:y})
def tex(file,uv=None,ext='CLIP',colors='Non-Color',interp='Linear'):
    img=D.images.load(os.path.abspath('maps/'+file),check_existing=True); img.colorspace_settings.name=colors
    return N('TexImage',{0:uv if uv is not None else uvcoord()},image=img,extension=ext,interpolation=interp)
def noise(scale,detail=4.,rough=.62,dist=0.,xyz=None):
    return N('TexNoise',{'Vector':coord() if xyz is None else xyz,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist})
def bump(field,dist,strength=.65,normal=None):
    args={'Height':field,'Distance':dist*.01,'Strength':strength}
    if normal is not None:args['Normal']=normal
    return N('Bump',args)
def material(name):
    global nodes,out,mat
    mat=D.materials.new(name);mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear();out=node('OutputMaterial')
    return mat
def principled(c,rough=.5,metal=0.,norm=None,**opts):
    pr=node('BsdfPrincipled')
    for k,v in [('Base Color',c),('Roughness',rough),('Metallic',metal),('Normal',norm)]+list(opts.items()):
        if v is not None:put(pr,k,v)
    return pr.outputs[0]
def shader(f,a,b):return N('MixShader',{0:f,1:a,2:b})
def transparent(c=(1,1,1,1)):return N('BsdfTransparent',{0:c})
def shadows(main,c=(1,1,1,1)):return shader(N('LightPath',index='Is Shadow Ray'),main,transparent(c))
def done(s):link(s,out.inputs[0]);return mat
def plain(name,c,rough=.5,metal=0.,**kw):
    m=material(name);return done(principled((*c,1),rough,metal,**kw))
def illum(typ,name,pos,targ,pow,c,size=0.,height=0.):
    d=D.lights.new(name,typ);a=obj(name,d,pos);aim(a,targ);d.energy=pow;d.color=c
    if typ=='AREA':
        d.shape='RECTANGLE' if height else 'DISK';d.size=size*.01
        if height:d.size_y=height*.01
    elif typ=='SUN':d.angle=radians(size)
    else:d.shadow_soft_size=size*.01
    return a
def arrange(tree):
    depth={}
    def place(t,d):
        if t in depth and d<=depth[t]:return
        depth[t]=d
        for inp in t.inputs:
            for l in inp.links:place(l.from_node,d+1)
    for t in tree.nodes:
        if t.type.startswith('OUTPUT') or t.type=='GROUP_OUTPUT':place(t,0)
    rows={}
    for t,d in depth.items():
        t.location=(300-310*d,250-rows.get(d,0))
        rows[d]=rows.get(d,0)+{'BSDF_PRINCIPLED':700,'TEX_NOISE':470,'TEX_IMAGE':350,'VALTORGB':300,'NEW_GEOMETRY':380,'LIGHT_PATH':430}.get(t.type,255)
collection('01   |   Portrait  ·  '+str(option('LENS',58.))+' mm')
camera=obj('After rain',D.cameras.new('Portrait lens'),(option('CX',32.),option('CY',-55.),option('CZ',25.)))
aim(camera,(option('TX',0.),option('TY',0.),option('TZ',14.83)))
S.camera=camera
lens=camera.data;lens.lens=option('LENS',58.);lens.sensor_fit='VERTICAL';lens.sensor_height=36;lens.clip_start=.015
lens.dof.use_dof=True;lens.dof.focus_distance=option('FOCUS',.653);lens.dof.aperture_fstop=option('STOP',8.9)
lens.dof.aperture_blades=9;lens.dof.aperture_rotation=.11;lens.passepartout_alpha=1.
def assemble():
    for part in ('forms','room','wear','glass','flora','rain','splash','flare','outside','inside','light','refraction','finish'):
        if os.path.exists(part+'.py'):
            t=time.time();run(part);print(part,round(time.time()-t,2),flush=True)
assemble()
if save:
    for m in list(D.materials)+list(D.worlds)+list(D.lights):
        if m.node_tree:arrange(m.node_tree)
    run('curate')
    bpy.ops.file.pack_all()
    C.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('../Bloom Again.blend'),compress=True)
if 'SKIP' not in os.environ:
    S.render.filepath=os.path.abspath('tests/'+tag+'.png')
    bpy.ops.render.render(write_still=True)
