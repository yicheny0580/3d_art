# A few wet boughs partway across the court, behind the window.
def linden():
    rng=random.Random(30817);u=rng.uniform
    bark=Batch();wet=Batch();flashes=Batch()
    shades=[Batch() for j in range(7)]
    greens=[(.012,.031,.032),(.019,.05,.048),(.029,.074,.068),(.046,.1,.095),(.069,.124,.105),(.121,.189,.143),(.235,.339,.299)]
    def place(a,b,d):
        v=V(((a-.5)*.8*36./lens.lens,(.5-b)*36./lens.lens,-1.))
        return camera.location*100.+(camera.rotation_euler.to_matrix()@v)*d
    def cluster(p,t,azimuth):
        axis=V((cos(azimuth),sin(azimuth),u(-.82,.6))).normalized()
        tip=p+axis*t
        bark.reed([p,tip],[.195,.099],5)
        for i in range(rng.randint(8,18)):
            a=i*tau/2.618
            c=tip+axis*u(-7.,4.)+V((cos(a),sin(a),u(-.6,.823)))*u(3.,13.)
            up=V((u(-.95,.95),u(-.63,.56),1.)).normalized()
            e=V((cos(a),sin(a),u(-1.47,-.326))).normalized()
            f=e.cross(up).normalized()
            length=u(5.4,10.3)
            shade=shades[min(6,max(0,round(rng.gauss(2.08,1.72))))]
            j=len(shade.v)
            for b in range(6):
                s=b/5.
                halfwidth=length*.369*(sin(pi*s**.74)**.76+.015)
                m=c+e*length*s+up*(1.22*sin(s*pi))
                shade.v.extend([m+f*halfwidth,m-up*.44,m-f*halfwidth])
                if b:
                    ix=j+b*3
                    shade.f.extend([(ix-3,ix-2,ix+1,ix),(ix-2,ix-1,ix+2,ix+1)])
            if rng.random()<.099:
                wet.oval(m,(.344,.65,.164),6,3)
            if rng.random()<.012:
                flashes.oval(m,(.461,.595,.214),7,3)
    thick=option('CANOPY',1.)
    if not thick:return
    d0=option('DIST',824.)
    for xy in [[(-.112,.764),(.142,.642),(.29,.56)],[(.301,.712),(.175,.606),(.145,.539)],[(-.17,.432),(-.104,.37),(-.058,.308)],[(-.052,.763),(.035,.645),(.047,.56)]]:
        d=d0*u(.764,1.216)
        path=spline([place(a,b,d+u(-42.,42.)) for a,b in xy],8)
        bark.reed(path,np.linspace(3.5,.838,len(path)),9)
        for i in range(int(13*thick)):
            j=rng.randint(0,len(path)-1)
            p=path[j]
            q=p+V((u(-28.,29.),u(-31.,31.),u(-18.,21.)))
            bark.reed([p,q],[.611,.24],6)
            for k in range(rng.randint(3,8)):
                cluster(q,u(5.,26.),u(0,tau))
    for j,(b,c) in enumerate(zip(shades,greens)):
        other(b.draw('Wet linden leaves '+str(j),luminance('Linden in the rain '+str(j),c,.71)))
    other(bark.draw('Branch over the court',luminance('Dark bark',(.011,.021,.024))))
    other(wet.draw('Light on the leaves',luminance('Reflected skylight',(.41,.672,.812),1.8)))
    other(flashes.draw('Last sun on leaves',luminance('Last glimmer',(.964,.698,.386),13.7)))
linden()
