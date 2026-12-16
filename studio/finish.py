if os.getenv("CROP"):
    x0,y0,x1,y1=map(float,os.getenv("CROP").split(","))
    rr.use_border=True;rr.use_crop_to_border=True;rr.border_min_x=x0;rr.border_max_x=x1;rr.border_min_y=1.-y1;rr.border_max_y=1.-y0
if os.getenv('CLAY'):
    m=plain('test',(.221,.022,.11))
    for o in D.objects:
        if o.name.startswith(('Drops','Running','Splashes')):
            o.data.materials[0]=m
            print(o.name,len(o.data.vertices),o.dimensions[:],list(o.bound_box[1]))
def film():
    global nodes
    tree=D.node_groups.new("06:17 pm    /    colour & lens",'CompositorNodeTree')
    S.compositing_node_group=tree;nodes=tree.nodes
    tree.interface.new_socket(name="Image",in_out='OUTPUT',socket_type='NodeSocketColor')
    def cn(typ,inputs,label,xy,idx=0):
        a=nodes.new('CompositorNode'+typ);a.location=xy;a.label=label;a.width=190
        for k,v in inputs.items():put(a,k,v)
        return a.outputs[idx]
    main=cn('RLayers',{},'Negative',(-1660,180))
    grain=cn('ImageCoordinates',{0:main},'Optical axis',(-1310,-365),1)
    # Angular falloff near the corners, slightly biased to the lower frame
    r2=stretch(vec('SUBTRACT',grain,(.50,.562,0.)),(1.75,2.,0.))
    d2=N('VectorMath',{0:r2,1:r2},index=1,operation='DOT_PRODUCT')
    vig=mul(option('VIG',-.93),power(d2,1.49))
    base=cn('Exposure',{0:main,1:add(vig,.19)},'Peripheral illumination',(10,230))
    micro=cn('Filter',{0:base,1:option('SHARP',.07),'Type':'Diamond Sharpen'},'Acutance',(265,230))
    halation=cn('Glare',{0:micro,'Type':'Bloom','Quality':'High','Threshold':.89,'Smoothness':.48,'Strength':option('GLOW',.21),'Size':.67,'Saturation':1.04,'Tint':(1.,.74,.59,1.)},'Warm scatter',(500,230))
    glow=cn('Glare',{0:halation,'Type':'Fog Glow','Quality':'High','Threshold':1.25,'Smoothness':.61,'Strength':option('FOG',.233),'Size':.29,'Saturation':1.},'Diffusion',(740,230))
    lens=cn('Lensdist',{0:glow,'Distortion':.001,'Dispersion':option('FRINGE',.0035),'Fit':True},'Lens',(1020,230))
    sat=cn('HueSat',{0:lens,'Saturation':option('SAT',1.015)},'Chroma',(1270,230))
    uv=cn('ImageCoordinates',{0:lens},'Emulsion',(1330,-165),2)
    grit=N('TexNoise',{'Vector':uv,'Scale':.77,'Roughness':.5,'Detail':1.45})
    grain_strength=option('GRAIN',.215)
    adjusted=mix(1.,sat,add(1.-grain_strength*.5,mul(grit,grain_strength)),'MULTIPLY')
    end=nodes.new('NodeGroupOutput');link(adjusted,end.inputs[0])
    arrange(tree)
    for n in nodes:
        if n in [halation.node,glow.node]:n.width=218
if 'RAW' not in os.environ:film()
