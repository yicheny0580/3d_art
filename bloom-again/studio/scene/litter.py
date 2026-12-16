# Petals held by the wet board. A few tiny pieces near the larger torn lip.
def woodfall():
    rng=random.Random(581)
    crumbs=Batch();granules=Batch()
    for j in range(6):
        i=rng.choice((12,24,39,63,71))
        tip=groundpetal[-1][i]
        x,y=tip.x+rng.uniform(-.38,.27),tip.y+rng.uniform(-.57,.079)
        angle=rng.uniform(-pi,pi)
        length=rng.uniform(.044,.119)
        h=V((cos(angle),sin(angle),0))
        side=Z.cross(h)
        rows=[]
        for k in range(7):
            t=k/6.
            w=length*(.141+.397*sin(pi*t)**.75)
            row=[]
            for a in (-1.,-.6,0.,.57,1.):
                p=V((x,y,0))+h*length*(2.*t-1.)+side*(w*(a+rng.uniform(-.16,.16)))
                p.z=floorZ(p.x,p.y)+.004+w*(.44*a*a+.112*sin(k*.67))
                row.append(p)
            rows.append(row)
        sheet(crumbs,rows)
    for _ in range(132):
        tip=groundpetal[-1][rng.randrange(2,97)]
        x,y=tip.x+rng.gauss(-.096,.318),tip.y+rng.gauss(-.168,.514)
        r=rng.uniform(.0028,.0094)
        granules.oval((x,y,floorZ(x,y)+r*.72),r,6,4)
    crumbs.draw('Slivers at the tear',pale)
    granules.draw('Wet pollen on the board',anther)
woodfall()
