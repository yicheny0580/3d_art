"""An isolated physical close-up of the centre assembly, under studio lights."""

import numpy as np
import mitsuba as mi
import drjit as dr
import argparse
from photograph import display, prism
from plan import ROOT, N
import theatre as st
from curves import geometry

T = mi.ScalarTransform4f
p = argparse.ArgumentParser()
p.add_argument("--out", default="Study")
p.add_argument("-w", type=int, default=780)
p.add_argument("-s", type=int, default=80)
p.add_argument("--angle", type=float, default=0.17)
p.add_argument("--height", type=float, default=0.372)
a = p.parse_args()
data = np.load(ROOT / "stage.npz")
x, y, z, yaw, width = data["anchors"][-1]
origin = np.array([x, y, 0.0])
stage = dict(
    type="scene",
    integrator=dict(type="path", max_depth=14, rr_depth=6, hide_emitters=True),
)
palette = {
    "Optical crystal": prism(0.019),
    "Diamond cut": prism(0.185),
    "Polished heel": prism(0.009),
    "Satin inscription": st.matte([0.71, 0.68, 0.63]),
    "Anodized edge": st.mirror("Cu", 0.105),
    "Reflector seat": st.matte([0.041, 0.039, 0.033]),
}
for tag, m in palette.items():
    xyz = data[tag] - origin
    p = xyz.mean(axis=1)
    inside = (np.abs(p[:, 0]) < 0.075) & (np.abs(p[:, 1]) < 0.082)
    v = xyz[inside].reshape(-1, 3)
    stage[tag.replace(" ", "_")] = st.mesh(tag, v, np.arange(len(v)).reshape(-1, 3), m)
d = np.load(ROOT / "panels.npz")
k = N * N
v, f, b = geometry(d["corners"][-k:], d["seat"][-k:], d["params"][-k:], 16)
v -= origin
stage["facets"] = st.mesh(
    "Faces",
    v,
    f,
    dict(
        type="roughconductor",
        distribution="beckmann",
        alpha=dict(type="mesh_attribute", name="face_alpha"),
        material="Al",
    ),
)
stage["facets"].add_attribute(
    "face_alpha",
    1,
    np.repeat(d["params"][-k:, -1] * float(d["roughness"]), len(f) // k).astype("f"),
)
stage["web"] = st.mesh("Baffles", v, b, st.matte([0.054, 0.046, 0.035]))
stage["floor"] = dict(
    type="rectangle",
    to_world=T().scale([1.0, 1.0, 1.0]),
    bsdf=dict(
        type="roughplastic",
        int_ior=1.43,
        alpha=0.25,
        diffuse_reflectance=st.rgb([0.038, 0.04, 0.048]),
    ),
)


def silk(title, pt, w, h, color):
    stage[title] = dict(
        type="rectangle",
        to_world=T()
        .look_at(origin=pt, target=[0, 0, 0.025], up=[0, 0, 1])
        .scale([w / 2, h / 2, 1]),
        emitter=dict(type="area", radiance=st.rgb(color)),
    )


silk("key", [-0.22, -0.07, 0.41], 0.36, 0.28, [2.68, 2.45, 2.23])
silk("edge", [0.33, 0.21, 0.105], 0.048, 0.225, [11.0, 6.7, 3.68])
silk("rim", [-0.33, 0.24, 0.18], 0.26, 0.15, [7.0, 4.4, 2.5])
silk("ceiling", [0.10, 0.25, 0.51], 0.25, 0.4, [0.87, 1.14, 1.49])
silk("vertical", [-0.29, -0.22, 0.053], 0.036, 0.16, [4.2, 5.2, 7.0])
silk("rear", [-0.126, 0.275, 0.08], 0.22, 0.231, [3.18, 2.7, 2.24])
silk("rear2", [0.10, 0.275, 0.08], 0.15, 0.221, [0.41, 0.54, 0.70])
silk("champagne", [0.26, 0.098, 0.385], 0.076, 0.33, [1.08, 0.65, 0.29])
silk("pearl", [0.32, 0.273, 0.385], 0.040, 0.31, [1.73, 1.68, 1.47])
silk("steel", [0.405, 0.409, 0.385], 0.054, 0.32, [0.42, 0.50, 0.62])
silk("keyline", [0.24, 0.197, 0.385], 0.016, 0.31, [0.54, 0.352, 0.22])
stage["studio"] = dict(type="constant", radiance=st.rgb([0.096, 0.11, 0.147]))
w = a.w
h = round(w * 0.738)
stage["sensor"] = dict(
    type="perspective",
    fov=30.0,
    fov_axis="x",
    to_world=T().look_at(
        origin=[a.angle, 0.284, a.height], target=[0.0, 0.0, -0.002], up=[0, 0, 1]
    ),
    film=dict(
        type="hdrfilm", width=w, height=h, rfilter=dict(type="gaussian", stddev=0.61)
    ),
)
s = mi.load_dict(stage)
L = 0
for j in range(0, a.s, 4):
    L += dr.minimum(mi.render(s, spp=4, seed=589 + j), 6.0) * 4.0 / a.s
    dr.eval(L)
display(np.array(L), 0.0, a.out, 8)
