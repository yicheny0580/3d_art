import os
os.chdir(os.path.dirname(os.path.realpath(__file__)))
code=open('optics.py').read()
exec(code[:code.index('save(spread(corona()')])
N=1024
s,t=np.meshgrid(np.linspace(-1,1,470,dtype='f'),np.linspace(0,1,1700,dtype='f'))
out=np.zeros((N,N),'f')
for i in range(23):
    a=rng.uniform(-1.,1.)
    dx=rng.uniform(.93,1.61);dy=rng.uniform(1.31,2.26)
    span=.22+.12*rng.random()
    ph=rng.uniform(0,6.28)
    x=-.86+t*dx + .066*np.sin(t*6+ph) + .08*a+.24*a*t + (s*s-.33)*span
    y=-1.13+t*dy + .55*a + .13*np.sin(t*4+ph)+.22*np.sin(s)*a
    flux=(.52+.47*np.sin(6*t+ph))*(np.sin(t*pi)**2)*(.61+.39*np.cos(11*t+s*8+ph))*(.9+.68*np.sin(s*8+ph))
    out+=emit(x,y,flux)
save(spread(gauss(out,3.8)),'echo')
