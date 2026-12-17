"""Bowed reflector to plaster transfer and aerosol scattering in Mitsuba.
Calculate the first specular contribution to incident irradiance on the plaster.
Stratify on the known reflector patches instead of firing into empty space.
Coordinates are in metres. The square receiver is 2.72m across.
"""

import math, argparse, time
import numpy as np
import drjit as dr
import mitsuba as mi
from plan import SOURCE, WALL, N, ROUGH
import panels
from curves import sag
from optics import SOURCE_RADIUS
import theatre as st
import medium

mi.set_variant("llvm_ad_rgb")
dr.set_thread_count(11)
t0 = time.monotonic()


def log(msg):
    print("%6.2f  " % (time.monotonic() - t0) + msg, flush=True)


def mount(c):
    assembly, anchors = st.install(c)
    assert c.n == N
    q, bow = panels.install(assembly)
    log(f"{len(q)} curved reflectors")
    return mi.load_dict({"type": "scene", **assembly}), q, bow


def frac(x):
    return x - dr.floor(x)


def trace(c):
    scene, corners, bow = mount(c)
    log("Scene built")
    res = c.w
    span = 2.72
    scale = res / span
    block = mi.ImageBlock(
        [res, res],
        [0, 0],
        3,
        mi.load_dict({"type": "tent"}),
        border=False,
        normalize=True,
        coalesce=False,
    )
    block.clear()
    if c.mist:
        sensor, fog = medium.camera(c)
    aperture = np.arange(c.samples)
    ang = aperture * math.pi * (3.0 - math.sqrt(5.0))
    rad = np.sqrt((aperture + 0.5) / c.samples)
    offsets = np.column_stack(
        (rad * np.cos(ang), rad * np.sin(ang), np.zeros(c.samples))
    )
    e = offsets[:, 0] * 0.96 + offsets[:, 1] * 0.18
    power = np.stack(
        [np.exp(c.tint * e), np.exp(-0.15 * c.tint * e), np.exp(-1.8 * c.tint * e)],
        axis=1,
    )
    power *= np.array([1.0, 0.474, 0.113]) * c.power / power.sum(axis=0)
    incident = SOURCE[None, :] + offsets * c.radius * 0.001
    axis = mi.ScalarVector3f(*(-SOURCE / np.linalg.norm(SOURCE)).tolist())
    slice_size = len(corners)
    repeat = max(1, 220000 // slice_size)
    # Repeat for independent samples, without duplicating any geometry.
    # The local area element comes from the two tangents of the bowed surface.
    for k in range(0, len(corners), slice_size):
        q = np.tile(corners[k : k + slice_size], (repeat, 1, 1))

        def vector(x):
            return mi.Vector3f(*[mi.Float(np.ascontiguousarray(a)) for a in x.T])

        coef = np.tile(bow, (repeat, 1))
        params = [mi.Float(np.ascontiguousarray(f, dtype="f")) for f in coef[:, :-1].T]
        alpha = c.rough * mi.Float(np.ascontiguousarray(coef[:, -1], dtype="f"))
        base = mi.Point3f(vector(q[:, 0]))
        U = vector(q[:, 1] - q[:, 0])
        V = vector(q[:, 3] - q[:, 0])
        middle = base + (U + V) * 0.5
        sign = mi.Vector3f(0.0, 0.0, 1.0)
        rng = mi.PCG32(size=len(q), initstate=1427 + k)
        r1 = rng.next_float32()
        r2 = rng.next_float32()
        dr.eval(base, U, V, r1, r2, middle, params)
        for j in range(c.samples):
            pt = (
                base
                + U * frac(r1 + j * 0.7548776662466928)
                + V * frac(r2 + j * 0.5698402909980532)
            )
            d = pt - middle
            dz, gx, gy = sag(d.x, d.y, *params)
            grad = mi.Vector3f(gx, gy, 0.0)
            pt += dz * sign
            dU = U + sign * dr.dot(U, grad)
            dV = V + sign * dr.dot(V, grad)
            cross = dr.cross(dU, dV)
            area = dr.norm(cross)
            normal = mi.Normal3f(cross / area)
            delta = mi.Point3f(*incident[j].tolist()) - pt
            d2 = dr.squared_norm(delta)
            light = delta * dr.rsqrt(d2)
            ci = dr.dot(light, normal)
            fall = dr.clip(
                (dr.dot(-light, axis) - math.cos(math.radians(24.23)))
                / (math.cos(math.radians(22.95)) - math.cos(math.radians(24.23))),
                0.0,
                1.0,
            )
            rough = mi.warp.square_to_beckmann(
                mi.Point2f(rng.next_float32(), rng.next_float32()), alpha
            )
            m = mi.Frame3f(normal).to_world(rough)
            out = mi.reflect(light, m)
            orig = pt + normal * 0.0000025
            r1s = mi.Ray3f(orig, light)
            r1s.maxt = dr.sqrt(d2) - 0.000003
            ok = (ci > 0) & (fall > 0) & (out.y > 0.04)
            ok &= ~scene.ray_test(r1s, active=ok)
            t = (WALL - orig.y) / out.y
            r2s = mi.Ray3f(orig, out)
            r2s.maxt = t - 0.00002
            ok &= ~scene.ray_test(r2s, active=ok)
            at = r2s(t)
            ok &= (at.z > 0) & (at.z < span) & (dr.abs(at.x) < span * 0.5)
            # Mitsuba smooth aluminium optical constants (RGB), cosine and
            # solid angle of each patch as viewed from the source.
            flow = area * ci * fall / d2 * scale**2 / repeat
            flux = [
                flow
                * float(boost)
                * mi.fresnel_conductor(dr.clip(ci, 0.00001, 1.0), mi.Complex2f(a, b))
                for boost, a, b in zip(
                    power[j], (1.6575, 0.880405, 0.521244), (9.22381, 6.2695, 4.837)
                )
            ]
            uv = mi.Point2f((at.x + 0.5 * span) * scale, (span - at.z) * scale)
            if c.mist:
                # Attenuation from the source through the stratified mist.
                incoming = medium.optical(
                    orig.z, mi.Float(float(incident[j, 2])), dr.sqrt(d2), c.height
                )
                flux = [f * dr.exp(-c.density * incoming) for f in flux]
                dr.eval(flux, ok, r2s, t, rng)
                for _ in range(c.strata):
                    medium.sample(
                        fog,
                        sensor,
                        c,
                        scene,
                        r2s,
                        t,
                        [f / (scale**2 * c.strata) for f in flux],
                        ok,
                        rng,
                    )
                through = medium.optical(orig.z, at.z, t, c.height)
                flux = [f * dr.exp(-c.density * through) for f in flux]
            block.put(uv, flux, ok)
            dr.eval(block.tensor())
        dr.sync_thread()
        if k % (slice_size * 3) == 0:
            log(
                "Receiver samples, through mirror %d"
                % min(k + slice_size, len(corners))
            )
    if c.mist:
        mf = medium.recon(fog.tensor(), max(1.09, c.mist * 0.00128))
        mi.Bitmap(mf).write(c.out + "_mist.exr")
        if c.proof:
            mi.Bitmap(1.0 - dr.exp(-mf * 2.2)).convert(
                mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.UInt8, srgb_gamma=True
            ).write(c.out + "_mist.png")
    result = medium.recon(block.tensor(), c.sigma)
    mi.Bitmap(result).write(c.out + ".exr")
    total = dr.sum(result) / scale**2
    log("Received RGB sum %.4f, wrote %s.exr" % (float(total.array[0]), c.out))
    if c.proof:
        # Lambertian plate viewed head-on, with final light rigs off.
        v = 1 - dr.exp(-result * 0.225)
        mi.Bitmap(v).convert(
            mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.UInt8, srgb_gamma=True
        ).write(c.out + "_proof.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-w", type=int, default=1100)
    parser.add_argument("-n", type=int, default=N)
    parser.add_argument("--samples", type=int, default=9)
    parser.add_argument("--mode", choices=["loss", "aim"], default="loss")
    parser.add_argument("--radius", type=float, default=SOURCE_RADIUS * 1000)
    parser.add_argument("--sigma", type=float, default=1.12)
    parser.add_argument("--power", type=float, default=293.0)
    parser.add_argument("--tint", type=float, default=1.36)
    parser.add_argument("--out", default="Irradiance")
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--mist", type=int, default=0)
    parser.add_argument("--density", type=float, default=0.79)
    parser.add_argument("--height", type=float, default=0.235)
    parser.add_argument("--strata", type=int, default=1)
    parser.add_argument("--rough", type=float, default=ROUGH)
    trace(parser.parse_args())
