"""Anamorphic projection. Accumulate refracted ray densities at the plaster.
   Each facet is modelled as an asymmetric fold with astigmatism and split edges.
   A real tumbler would make a fan. The facets here have been fanned around a
   centre instead to suggest the corolla of a second cosmos. Units relative to radius.
"""
import os, numpy as np, time, bpy
from math import sin,cos,pi
os.chdir(os.path.dirname(os.path.realpath(__file__)))
rng=np.random.default_rng(91628)
N=1536
def gauss(x,s):
    radius=int(s*3.3+1);q=np.arange(-radius,radius+1)
    f=np.exp(-q*q/(2*s*s));f=f/f.sum()
    for k in [0,1]:
        z=f[radius]*x
        for i in range(1,radius+1):z+=f[radius+i]*(np.roll(x,i,k)+np.roll(x,-i,k))
        x=z
    return x
def save(a,name):
    img=bpy.data.images.new('light-field',N,N,float_buffer=True,alpha=False)
    img.colorspace_settings.name='Non-Color'
    img.pixels.foreach_set(np.dstack([a,np.ones((N,N),np.float32)]).astype(np.float32).ravel())
    img.file_format='OPEN_EXR';img.filepath_raw=os.path.abspath('maps/'+name+'.exr');img.save()
    bpy.data.images.remove(img)
def splat(x,y,power):
    u=(x*N*.357+.5*N).astype('i');v=(y*N*.357+.5*N).astype('i')
    ok=(v>0)&(v<N)&(u>0)&(u<N)
    return np.bincount((u[ok]+v[ok]*N),weights=power[ok],minlength=N*N).reshape(N,N).astype('f')
def deflect(x,y):
    l=x+.028*np.sin(y*9+1.6*x)*np.cos(5*x+1)+.012*np.cos(15*x+3*y)+.008*np.cos(24*y-4*x)+.003*np.cos(45*x+23*y)+.004*np.sin(y*57-4*x)
    m=y+.028*np.cos(x*7-4*y)+.011*np.cos(x*8+15*y+2)+.005*np.sin(x*27+y*42)+.002*np.cos(51*x-39*y)
    return l,m
def emit(x,y,p):return splat(*deflect(x,y),p)
def corona():
    raw=np.zeros((N,N),'f')
    # Direction, reach, half width, coma, transmitted power.
    facets=[(12,.88,.254,-.12,.90),(51,1.14,.29,.08,1.2),(89,.99,.265,-.12,.87),(133,.92,.248,.03,.65),(173,.76,.258,.02,.46),(211,.93,.26,.085,.89),(250,.80,.224,-.075,1.25),(288,.84,.21,.03,.67),(327,1.0,.30,-.12,.80)]
    for i,(theta,h,w,coma,flux) in enumerate(facets):
        a=theta*pi/180
        alpha,beta,delta=rng.uniform(-pi,pi,3)
        for side in (0,1):
            ns,nt=(710,2800) if not side else (345,1700)
            t,s=np.meshgrid(np.linspace(-pi,pi,nt,dtype='f'),np.linspace(-1,1,ns,dtype='f'))
            t+=rng.uniform(-.002,.002,t.shape).astype('f')
            # the fold of the mapping is where the envelope of rays turns
            r=(np.cos(t)+1)*.5
            a0=a+(.175 if side else 0)
            k=1.-s*s*(.73+.17*np.sin(t+beta))-.04*s*np.cos(t*3+delta)
            if side: k=(1.+.16*np.sin(3*t+beta))*k+.061*np.sin(t*4+alpha)
            u=(r**.88*k+.055*np.sin(t*2+alpha)*r*r+.026*np.sin(7*t+alpha)*r**3+.004*np.cos(t*19+beta)*r)*h
            v=(np.sin(t)*(.56+.5*r)+.085*np.sin(t*4+beta)*r**2)*k*w+coma*u*u+.162*u*(s+.3*np.sin(t*3+delta))
            x=u*cos(a0)-v*sin(a0)
            y=u*sin(a0)+v*cos(a0)
            p=flux*(.006+.992*(.5+.5*np.cos(t*1.73+alpha))**3)*(.30+.7*r)
            p*=.72+.15*np.sin(5*t+beta+7*s)+.1*np.cos(t*14+delta+s*17)+.06*np.cos(t*31-11*s)
            p*=(.07+.93*(.5+.5*np.cos(17*s+alpha+.36*np.sin(8*t)))**5)
            raw+=emit(x,y,p*(.85 if side else 1))
    # Light from the bottom of the convex foot, sweeping into a pair of arcs.
    for theta,phi,offset,rad,stretch,angle,brightness in [(1.70,5.55,.34,.67,.85,-.5,.4),(.3,4.6,.56,.74,.65,.86,.18),(-1.8,2.8,.08,.25,.76,1.1,.32),(1.3,5.2,.21,.39,.46,-2.1,.26)]:
        t,s=np.meshgrid(np.linspace(theta,phi,2090,dtype='f'),np.linspace(-1,1,410,dtype='f'))
        r=rad*(1.-s*s*.61+.015*np.sin(7*t+4*offset))
        x=(np.cos(t)*r+offset);y=np.sin(t)*r*stretch
        p=brightness*(np.sin((t-theta)*pi/(phi-theta))**2)*(.62+.4*np.sin(4*t+s*6+offset*8))
        raw+=emit(x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),p)
    # Secondary rays from the beads and the lens of the base.
    t,s=np.meshgrid(np.linspace(0,1.,1700,dtype='f'),np.linspace(-1,1,335,dtype='f'))
    for i in range(21):
        a=rng.uniform(-pi,pi)
        k=rng.uniform(.10,.47)
        r=t*rng.uniform(.46,1.20)
        u=r-.17*s*s
        v=k*np.sin(t*rng.uniform(1.,3.2))*(1-1.7*s*s)+.018*np.sin(8*t+i)
        x=u*cos(a)-v*sin(a);y=u*sin(a)+v*cos(a)
        p=(np.sin(t*3.14)**2)*(.54+.46*np.sin(9*t+i+s*3))*.088
        raw+=emit(x,y,p)
    return raw
def pool():
    raw=np.zeros((N,N),'f')
    for i in range(13):
        t,s=np.meshgrid(np.linspace(-2.1,2.1,1420,dtype='f'),np.linspace(-1,1,470,dtype='f'))
        h=rng.uniform(.32,1.17);w=rng.uniform(.08,.27)
        r=(np.cos(t)+1)*.5;k=1.-s*s*.56
        u=r*h*k+.02*np.cos(4*t+i);v=w*np.sin(t)*k+.014*np.sin(5*t)
        a=(i-6)*.165
        raw+=emit(2*u*cos(a)-v*sin(a)-1,u*sin(a)+v*cos(a),(.45+.4*np.cos(t*4+i*2))*r)
    return raw
def spread(a):
    small=gauss(a,2.2)
    v=gauss(small,6)
    b=v.reshape(N//8,8,N//8,8).mean(axis=(1,3))
    y,x=np.mgrid[:N,:N].astype('f')
    def lookup(b,k):
        u=(x-N*.5)*k+b.shape[0]*.5;v=(y-N*.5)*k+b.shape[0]*.5
        u=np.clip(u,0,b.shape[0]-1.01);v=np.clip(v,0,b.shape[0]-1.01)
        i=u.astype('i');j=v.astype('i');fx=u-i;fy=v-j
        return (b[j,i]*(1-fx)+b[j,i+1]*fx)*(1-fy)+(b[j+1,i]*(1-fx)+b[j+1,i+1]*fx)*fy
    halo=lookup(gauss(b,4.),1/8.)*.21+lookup(gauss(b,12.),1/8.)*.135
    z=.52*small+.38*v
    print(np.percentile(z,[50,80,90,96,99,99.95,100]))
    # very slight, edge-only chromatic splitting, near the normal dispersion of crown glass
    fall=np.clip((1.-np.maximum(abs(x*2/N-1),abs(y*2/N-1)))*12,0,1)
    return np.dstack([((lookup(z,k)+halo)/4.2)**.96*fall for k in (.994,1.,1.009)])
save(spread(corona()),'corolla')
save(spread(pool()),'spill')
