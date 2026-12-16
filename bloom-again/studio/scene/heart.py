# The centre has a few greenish unopened buds, a ring heavy with pollen,
# then the older outer florets. Dimensions in cm. No emissive tissue.
def tissue(name,low,high,trans=.13,shine=.063):
    m=material(name)
    f=noise(2600.,2.8,.58,.082)
    x=add(mul(noise(670.,3,.6,.13),.69),mul(f,.31))
    c=ramp(x,(.281,low),(.713,high))
    n=bump(f,.0013,.36)
    done(shader(trans,principled(c,.53,0,n,**{'Specular IOR Level':shine}),
                N('BsdfTranslucent',{0:c,'Normal':n})))
    return m
nectar=tissue('Disc   •   ochre throat',(.101,.033,.00016),(.392,.175,.00098))
pale=tissue('Disc   •   buttercup tips',(.198,.081,.0003),(.583,.422,.0052),.27)
brown=tissue('Disc   •   claret stamens',(.029,.00188,.00008),(.151,.016,.0004),.18,.104)
anther=tissue('Pollen   •   saffron',(.227,.091,.001),(.654,.469,.004),.147)
unripe=tissue('Disc   •   opening buds',(.188,.073,.0004),(.418,.227,.0024))
plate=Batch()
plate.oval(ctr-normal*.068,(.416,.416,.16),48,16,east,north,normal)
plate.draw('Receptacle',nectar)
disc=Batch();tips=Batch();pollen=Batch();columns=Batch();styles=Batch();buds=Batch()
def sheet(batch,rows,loop=False):
    n=len(rows[0])
    for i,row in enumerate(rows):
        k=len(batch.v)
        batch.v.extend(row)
        if i:
            for j in range(n if loop else n-1):
                a=k+j;b=k+(j+1)%n
                batch.f.append((a-n,b-n,b,a))
def capitulum():
    random.seed(112)
    for i in range(29):
        a=i*2.399963+U(-.046,.046)
        r=sqrt((i+.4)/29)
        g=radial(a)
        p=ctr+g*(.349*r)-normal*.094
        axis=(normal+g*(.562*r**1.41+U(-.07,.045))+normal.cross(g)*U(-.069,.066)).normalized()
        e=normal.cross(g);h=axis.cross(e)
        def ring(t):return e*cos(t)+h*sin(t)
        spin=U(0,tau)
        l=.573-.086*r**2+U(-.047,.053)
        if i<4:l-=.127
        if i in (18,11,7,14):l+=.055
        q=p+axis*l
        # A tapering corolla tube ending in five open, reflexed lobes.
        disc.reed([p,p+axis*l*.36,p+axis*l*.71,q-axis*.051,q],
                  [.043,.056,.074,.083,.092],20,.021)
        if i<4:
            for k in range(5):
                v=ring(spin+k*tau/5)
                buds.oval(q+v*.035+axis*.023,(.043,.037,.1),9,7,v,axis.cross(v),axis)
            continue
        for k in range(5):
            angle=spin+k*tau/5
            d=ring(angle);b=axis.cross(d)
            w=U(.055,.071)
            stretch=U(.102,.161)
            drop=U(.026,.117) if i>18 else U(-.012,.056)
            lean=U(-.054,.054)
            peak=U(.081,.145)
            rows=[]
            for j in range(10):
                t=j/9
                base=q+axis*(-.043+t*peak*1.29-drop*t**2.86)+d*(.068+stretch*t**1.31)+b*(lean*t*t)
                wid=w*(1-t**1.83)**.74+.0018
                rows.append([base+b*(u*wid)+axis*(.029*(1.-t)*u**2)+d*(.012*(1.-u*u)*(1.-t)) for u in np.linspace(-1,1,7)])
            sheet(tips,rows)
        # Five pigmented anthers fused around a pair of styles.
        l=U(.085,.181) if i>10 else U(.034,.135)
        if i in (7,9,13,20):l+=.055
        top=q+axis*l
        # Narrow dehiscent slits, five raised flanks and the dry free tips
        # fragment the rim. Do not line up all the columns at one height.
        for j in range(5):
            v=ring(spin+j*tau/5)
            out=axis.cross(v)
            high=U(-.012,.027)
            miss=U(.023,.055)
            ear=[q-axis*.028+v*.027,q+axis*(l*.33)+v*.021,
                 q+axis*(l*.72)+v*.022+out*.005,top+v*.021+axis*high+out*.007,
                 top+axis*(high+U(.022,.053))+v*miss+out*U(-.006,.018)]
            columns.reed(spline(ear,3),spline([.022,.017,.016,.012,.0014],3),7)
            if (i+2*j)%4!=1:
                for k in range(random.randint(4,11)):
                    f=U(.21,.94)
                    grain=q+v*(.035+.002*sin(f*7.))+axis*(f*l)+out*U(-.006,.014)
                    pollen.oval(grain,U(.0021,.0055),6,4)
        b=ring(spin+.8)
        if i>=11 and i not in (15,24):
            for side in [-1.,1.]:
                drift=spin+U(-.32,.32)
                u=ring(drift)*side
                width=U(.035,.066)
                high=U(.071,.116)
                curve=[top-axis*.024,top+axis*.032+u*.008,top+axis*(high*.81)+u*(width*.48),top+axis*high+u*width,top+axis*(high-.003)+u*(width+.015)]
                styles.reed(spline(curve,3),spline([.014,.018,.012,.009,.002],3),7)
        for j in range(78 if i<18 else 23):
            t=U(-.024,.036);v=ring(U(0,tau))
            dust=top+axis*t+v*U(.02,.045)
            pollen.oval(dust,U(.0022,.0064),5,4)
        for j in range(13):
            pollen.oval(q+ring(U(0,tau))*U(.049,.072)+axis*U(.018,.057),U(.0021,.0052),5,3)
capitulum()
disc.draw('Disc florets   •   ochre bells',nectar)
tips.draw('Five curling lobes per floret',pale)
buds.draw('Unopened inner florets',unripe)
columns.draw('Anther tubes   •   oxblood',brown)
styles.draw('Bifid styles',pale)
pollen.draw('Pollen   •   caught on the stigmas',anther)
