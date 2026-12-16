# Pressed optical rosette. Model in relief in the actual glass.
pressHeight=option('PH',9.18)
pressR=option('PR',2.534)
depth=option('DEPTH',.051)
scatter=option('SCAT',.52)
pressCount=option('COUNT',8)
phase0=option('ANGLE',.15)
direction0=atan2(-option('DIR',-122.),100.)+pi+option('TURN',0.)
focus=option('FOC',1./6.15)
rise=option('RISE',.006)
bulge=option('BULGE',.026)
def press(z,a,r,fluting):
    x=(a-direction0+pi)%tau-pi
    back=abs(x)>pi*.5
    if back:x=(x+2*pi)%tau-pi
    u=float(sin(x)*r);v=float(z-pressHeight)
    if back:return fluting*.096
    if abs(x)>1.14:return fluting
    radial=sqrt(u*u+v*v);rho=radial/pressR
    if rho>1.1:return fluting
    t=atan2(v,u)-phase0
    angle=t-round(t/tau*pressCount)*tau/pressCount
    xp=radial*cos(angle);yp=radial*sin(angle)
    # eight hollow-ground facets, recessed in a rolled rim
    dx=xp-.57*pressR;dy=yp
    k=(dx/(.416*pressR))**2+(dy/(.192*pressR))**2
    mask=min(1.,max(0.,(1-rho)*11.))
    shell=bulge*(1-rho*rho)+rise*v
    if k<1.12:
        smooth=min(1.,max(0.,(1.12-k)*12.))
        # gradient of elliptical cone
        x1=dx/(.376*pressR);y1=dy/(.571*pressR)
        s=sqrt(x1*x1+y1*y1+.0072)
        facet=focus*(.946*s-.515*dx*dx-.456*dy*dy-.018*dx)+depth-.092
        edge=.012*exp(-((k-.916)*19.)**2)
        shell+=facet*smooth+edge
    shell+=.051*exp(-(rho/.125)**2)
    return .031*exp(-((rho-1.014)*46.)**2)+shell*mask+fluting*(1.-mask)
