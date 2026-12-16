import os
os.chdir(os.path.dirname(os.path.realpath(__file__)))
v1=open('tests/v1optics.py').read()
v2=open('optics.py').read()
exec(v1[:v1.index('def pool()')])
b=corona()
exec(v2[:v2.index('save(spread(corona()')])
a=corona()
y,x=np.mgrid[:N,:N].astype('f');y=y/N*2.-1.;x=x/N*2.-1.
core=np.sqrt(x*x+y*y)
occult=.55+.44*np.sin(x*15+y*5+.2)*np.cos(y*8+x*3.2)
c=.64*a+b*(.19+.24*occult)*np.clip(core*2.16,.12,1.)
rgb=spread(c)*((1.+core*.86)*(1.+.58*y))[:,:,None]
save(rgb,'bloom')
