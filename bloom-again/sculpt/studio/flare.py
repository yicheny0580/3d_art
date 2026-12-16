# Coloured transmission through the thin ligules. Let the disc and sepals block direct sunlight.
def transmission():
    global mat,nodes,out
    nodes=orange.node_tree.nodes
    mat=orange; out=next(t for t in nodes if t.type=='OUTPUT_MATERIAL')
    bs=out.inputs[0].links[0].from_socket
    u,v,z=sep(uvcoord())
    x=stretch(uvcoord(),(3.94,23.5,1))
    grain=noise(1.,4,.672,.325,x)
    q=add(add(mul(grain,.19),mul(u,.839)),mul(noise(108.,3),.083))
    tint=ramp(q,(.016,(.286,.068,.006)),(.319,(.85,.241,.009)),(.52,(1.,.608,.057)),(.731,(.845,.389,.058)),(.911,(.288,.086,.012)),(1.,(.196,.05,.007)))
    d=option('TRANSMIT',1.36)
    through=cmul(cmul(ramp(grain,(.21,.43),(.696,1.114)),tint),(d,d*option("HONEY",1.35),d,1))
    # A nearby petal still shades its neighbour. Keep the warm, longer
    # transmission path for the projected outline on the plaster.
    distance=N('LightPath',index='Ray Length')
    weight=ramp(mul(7.,distance),(.28,option('CLOSE',.075)),(.69,1.))
    done(shadows(bs,cmul(weight,through)))
transmission()
