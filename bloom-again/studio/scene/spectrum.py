"""Convert a D65-weighted, black-backed reflectance curve to linear sRGB.
Supply the Shrestha et al. zip and two CIE tables in the same folder.
See README.md for the source links and measurement conditions.
"""
import csv, hashlib, json, sys, zipfile
from pathlib import Path
root=Path(sys.argv[1])
def source(name,md5):
    f=root/name
    assert hashlib.md5(f.read_bytes()).hexdigest()==md5
    return f
data=zipfile.ZipFile(source('spectra.zip','43e5506ec496fad30666196d6ca7ae8a'))
member=next(k for k in data.namelist() if k.endswith('/Petals_orange_smoothed_0_04.csv') and not k.startswith('__'))
spec={int(v['wl']):float(v['Cosmos_sulphureus'])/100 for v in csv.DictReader(data.read(member).decode().splitlines())}
def table(name,digest):
    return {int(row[0]):[float(v) for v in row[1:]] for row in csv.reader(source(name,digest).read_text().splitlines()) if row}
xyz=table('CIE_xyz_1931_2deg.csv','17cca777db64b17170f06f67ce9d3ab7')
d65=table('CIE_std_illum_D65.csv','03d4eb9b837c60671627c946fb534deb')
band=sorted(spec.keys() & xyz.keys() & d65.keys())
white=sum(xyz[l][1]*d65[l][0] for l in band)
tristimulus=[sum(spec[l]*d65[l][0]*xyz[l][j] for l in band)/white for j in range(3)]
xyz_to_rgb=((3.2404542,-1.5371385,-.4985314),(-.969266,1.8760108,.041556),(.0556434,-.2040259,1.0572252))
rgb=[sum(q*x for q,x in zip(coeff,tristimulus)) for coeff in xyz_to_rgb]
summary={'species':'Cosmos sulphureus','source':'https://doi.org/10.6084/m9.figshare.21081025.v2',
         'interval_nm':[band[0],band[-1]],'D65_XYZ':tristimulus,'D65_linear_RGB':rgb,
         'relative_hue_clipped':[max(0,v/max(rgb)) for v in rgb]}
print(json.dumps(summary,indent=2))
