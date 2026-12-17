"""First order atmospheric scattering along visible mirror-to-wall photon paths.
The ray starts and directions are the same ones used to expose the plaster.
The fog is stratified. Its density decreases exponentially with altitude.
"""

import math, json
import drjit as dr
import mitsuba as mi
from plan import ROOT
import optics


def camera(c):
    spec = json.loads((ROOT / "construction.json").read_text())
    w = c.mist
    h = round(4 * w / 3)
    sensor = [
        mi.load_dict(
            dict(
                **optics.lens(spec, near), film=dict(type="hdrfilm", width=w, height=h)
            )
        )
        for near in (False, True)
    ]
    rf = mi.load_dict(dict(type="tent"))
    fog = mi.ImageBlock(
        [w, h], [0, 0], 3, rf, border=False, normalize=True, coalesce=False
    )
    fog.clear()
    return sensor, fog


def optical(a, b, L, height):
    # integral of exp(-z/height) between endpoints
    dz = (b - a) / height
    return (
        dr.select(
            dr.abs(dz) < 1.0e-4,
            dr.exp(-a / height),
            (dr.exp(-a / height) - dr.exp(-b / height)) / dz,
        )
        * L
    )


def sample(fog, sensor, c, scene, ray, t, flux, ok, rng):
    # Sample with pdf proportional to baseline density along each ray.
    top = c.height
    z0 = ray.o.z
    dz = ray.d.z
    survival = dr.exp(-t * dz / top)
    a = 1.0 - survival
    x = rng.next_float32()
    lam = dr.select(dr.abs(dz) < 1.0e-4, t * x, -top * dr.log(1.0 - x * a) / dz)
    length = dr.select(dr.abs(dz) < 1.0e-4, t, top * a / dz) * dr.exp(-z0 / top)
    pt = ray(lam)
    it = mi.Interaction3f()
    it.p = pt
    # The same pupil point sees the same shadow ray in both exposures.
    p = mi.Point2f(rng.next_float32(), rng.next_float32())
    ds, importance = sensor[0].sample_direction(it, p, ok)
    close, imp_near = sensor[1].sample_direction(it, p, ok)
    h = round(c.mist * 4 / 3)
    y0, y1 = int(optics.Y0 * h), int(optics.Y1 * h)

    def mix(y):
        u = dr.clip((y - y0) / (y1 - y0), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    alive = ok & ((ds.pdf > 0.0) | (close.pdf > 0.0))
    shadow = mi.Ray3f(pt, ds.d)
    shadow.maxt = ds.dist - 0.0001
    alive &= ~scene.ray_test(shadow, active=alive)
    alpha = c.density
    # Henyey-Greenstein single scattering with a broad phase function.
    g = 0.045
    phase = (
        (1.0 - g * g)
        / (4.0 * math.pi)
        * (1 + g * g - 2 * g * dr.dot(ray.d, ds.d)) ** (-1.5)
    )
    trans = dr.exp(-alpha * (length * x + optical(pt.z, ds.p.z, ds.dist, top)))
    w = c.mist * round(c.mist * 4 / 3)
    factor = length * (0.96 * alpha) * phase * trans * w
    a_far = importance[0] * (1.0 - mix(ds.uv.y))
    a_near = imp_near[0] * mix(close.uv.y)
    fog.put(ds.uv, [f * factor * a_far for f in flux], alive & (a_far > 0))
    fog.put(close.uv, [f * factor * a_near for f in flux], alive & (a_near > 0))
    dr.eval(fog.tensor(), rng)


def recon(field, sigma):
    # Separable reconstruction of the physical detector. Subpixel deposition
    # with a tent kernel adds 1/6 px^2 of variance on each axis.
    var = max(sigma * sigma - 1.0 / 6.0, 0.01)
    radius = math.ceil(4 * math.sqrt(var))
    taps = [math.exp(-0.5 * x * x / var) for x in range(-radius, radius + 1)]
    return dr.convolve(field, filter=taps, axis=(0, 1), normalize=True)
