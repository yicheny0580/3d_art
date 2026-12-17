"""Mitsuba 3 wavefront path integrator for Bloom, Again."""

import argparse
import json
import math
import time

from materials import Lights, d65, fresnel_lobe, measured, spectral_table, tissue
from optics import (
    CACHE,
    EPS,
    FALLEN,
    GLASS,
    INSIDE,
    NEW,
    OLD,
    PANE,
    SUN,
    SUN_DIR,
    WALL,
    WATER,
    F,
    Geometry,
    S,
    U,
    V,
    config,
    dr,
    index,
    mats,
    mi,
    np,
    polarized_bend,
    rng,
    sunlight,
)

PI = math.pi


def sensor(width, height):
    to_world = np.array(config['camera']) @ np.diag([-1.0, 1.0, -1.0, 1.0])
    return mi.load_dict(
        {
            'type': 'thinlens',
            'to_world': mi.ScalarTransform4f(to_world),
            'fov': math.degrees(2 * math.atan(config['width'] / (2 * config['lens']))),
            'fov_axis': 'x',
            'aperture_radius': config['lens'] * 0.0005 / config['fstop'],
            'focus_distance': config['focus'],
            'near_clip': 0.0001,
            'film': {'type': 'hdrfilm', 'width': width, 'height': height},
        }
    )


def direct(shadow, p, ng, n, v, l, distance, light, active, r, t, f0, rough, thickness, sheet):
    cosine = dr.dot(n, l)
    side = dr.select(cosine >= 0.0, EPS, -EPS - thickness * 0.00113)
    # The two glass faces attenuate illumination inside the casement.
    axis = V(0.9238795, -0.3826834, 0.0)
    facing = dr.dot(l, axis)
    length = dr.dot(V(-0.134, 0.066, 0.0) - p, axis) / dr.minimum(-1e-6, facing)
    q = p + length * l
    passes = (
        (facing < 0.0)
        & (length > 0.0)
        & (length < distance)
        & (q.y < 0.066)
        & (q.y > -0.739)
        & (q.z > 0.0288)
        & (q.z < 0.704)
    )
    light *= dr.select(passes, sheet, 1.0)
    ray = mi.Ray3f(p + ng * side, l)
    ray.maxt = distance
    visible = active & ~shadow.ray_test(ray, active=active)
    f = fresnel_lobe(n, v, l, rough, f0)
    bsdf = dr.select(cosine > 0.0, r * cosine + f, t * (-cosine))
    return dr.select(visible, light * bsdf * (1.0 / PI), 0.0)


class SpectralPath:
    def __init__(self):
        self.scene = Geometry()
        self.lights = Lights()
        self.spec = measured()
        self.normals = F(np.load(CACHE / 'shading.npy').ravel())
        self.base, self.scene.surface = spectral_table()
        self.props = F(
            np.array([(m['eta'], m['transmit'], m['f0'], m['emission']) for m in mats], 'f').ravel()
        )
        dr.eval(self.base, self.scene.surface, self.props)

    @dr.syntax
    def sample(self, ray, state, primary):
        wl = ray.wavelengths
        sun = mi.srgb_model_eval(self.lights.solar, wl) * SUN['power']
        sky = mi.srgb_model_eval(self.lights.world, wl)
        sheet = mi.srgb_model_eval(self.lights.sheet, wl)
        o, d = V(ray.o), ray.d
        active = dr.full(mi.Bool, True, dr.width(d))
        gloss = dr.full(mi.Bool, False, dr.width(d))
        axis = mi.mueller.stokes_basis(d)
        stokes = mi.Vector4f(1.0, 0.0, 0.0, 0.0)
        spread = mi.Bool(False)
        specular = mi.Bool(False)
        result = S(0.0)
        throughput = S(1.0)
        depth = U(0)
        diffuse = U(0)
        while dr.hint(active & (depth < 20), mode='symbolic'):
            hit, mid, p, ng, attr, interp = self.scene.hit(o, d, active)
            n = dr.normalize(interp(self.normals))
            base = interp(self.base)
            eta, fraction, f0, emit = dr.gather(mi.Vector4f, self.props, mid, hit)
            rough, mask, thickness = attr
            light = emit > 0.0
            petal = (mid == OLD) | (mid == NEW) | (mid == FALLEN)
            # In front of the window the smaller screens create reflections
            # without occluding the view down to the opposite courtyard.
            distance = dr.select(hit, dr.dot(p - o, d), 1e4)
            if dr.hint(specular, mode='symbolic'):
                result += throughput * self.lights.glint(o, d, distance, wl, specular, gloss)
            spectral = mi.srgb_model_eval(base, wl)
            bg = dr.select(light & (diffuse == 0), spectral * thickness, sky)
            result += dr.select(active & (light | ~hit), throughput * bg, 0.0)
            active &= hit & ~light
            state, test = rng(state)
            deposit = (eta > 0.0) & (test < mask)
            glass = (eta > 0.0) & ~deposit & active
            solid = active & ~glass
            state, rx = rng(state)
            state, ry = rng(state)
            state, test = rng(state)
            if dr.hint(glass, mode='symbolic'):
                slope = mi.warp.square_to_std_normal(mi.Point2f(rx, ry))
                frame = mi.Frame3f(n)
                normal = dr.normalize(
                    n + (frame.s * slope.x + frame.t * slope.y) * (0.707 * dr.square(rough))
                )
                cup = (mid == GLASS) | (mid == INSIDE) | (mid == WATER)
                ior = dr.select(cup, index(mid, eta, wl[0]), eta)
                # Solar specular highlight. Integrate over a small microfacet
                # lobe around the finite sun to avoid singular path weights.
                h = mi.reflect(-d, n)
                delta = dr.maximum(0.0, 1.0 - dr.dot(h, SUN_DIR))
                if dr.hint((delta < 0.018) & (diffuse == 0), mode='symbolic'):
                    variance = 0.00013 + 1.75 * rough**4
                    lobe = dr.exp(-delta / variance) / (2 * PI * variance)
                    refl = mi.fresnel(-dr.dot(d, n), eta)[0]
                    shadow_ray = mi.Ray3f(p + SUN_DIR * EPS, SUN_DIR)
                    visible = ~self.scene.shadow.ray_test(shadow_ray)
                    power = dr.minimum(lobe * refl, 2.8)
                    result += dr.select(visible, throughput * sun * sheet * power, 0.0)
                d, gloss, axis, stokes = polarized_bend(d, normal, ior, test, axis, stokes)
                split = cup & ~gloss
                throughput = dr.select(
                    split & ~spread, S(throughput[0] * 4.0, 0.0, 0.0, 0.0), throughput
                )
                spread |= split
                specular = diffuse == 0
                o = p + d * EPS
                throughput *= spectral
            if dr.hint(solid, mode='symbolic'):
                gloss = mi.Bool(False)
                specular = mi.Bool(False)
                v = -d
                ng = dr.select(dr.dot(ng, v) > 0.0, ng, -ng)
                n = dr.select(dr.dot(n, v) > 0.0, n, -n)
                metal = dr.select(deposit, 0.0, mask)
                albedo = dr.select(deposit, dr.select(mid == PANE, 0.21, 0.43), spectral)
                albedo *= dr.select(mid == WALL, 0.95, 1.0)
                r = albedo * ((1.0 - fraction) * (1.0 - metal))
                t = albedo * fraction
                if dr.hint(petal, mode='symbolic'):
                    r, t = tissue(self.spec, wl, base, thickness, mid == NEW)
                spec = dr.lerp(S(f0), albedo, metal)
                rough = dr.select(deposit, 0.62, rough)
                state, u = rng(state)
                state, w = rng(state)
                state, k = rng(state)
                first = diffuse == 0
                u = dr.select(first, primary[0], u)
                w = dr.select(first, primary[1], w)
                k = dr.select(first, primary[2], k)
                l = sunlight(u, w)
                a = direct(
                    self.scene.shadow,
                    p,
                    ng,
                    n,
                    v,
                    l,
                    10.0,
                    sun,
                    solid,
                    r,
                    t,
                    spec,
                    rough,
                    thickness,
                    sheet,
                )
                lx = dr.select(first, primary[3], rx)
                ly = dr.select(first, primary[4], ry)
                l, dist, radiance = self.lights.area(p, k, lx, ly, wl)
                b = direct(
                    self.scene.shadow,
                    p,
                    ng,
                    n,
                    v,
                    l,
                    dist,
                    radiance,
                    solid,
                    r,
                    t,
                    spec,
                    rough,
                    thickness,
                    sheet,
                )
                focused = self.lights.caustic(p, mid, wl, solid) * sun * sheet * r * (1.0 / PI)
                result += throughput * (a + b + focused)
                # Cosine-sampled diffuse interreflection.
                state, xi = rng(state)
                state, yi = rng(state)
                hemi = mi.warp.square_to_cosine_hemisphere(mi.Point2f(xi, yi))
                d = mi.Frame3f(n).to_world(hemi)
                o = p + ng * EPS
                axis = mi.mueller.stokes_basis(d)
                stokes = mi.Vector4f(1.0, 0.0, 0.0, 0.0)
                diffuse += 1
                throughput *= r
                prob = dr.select(diffuse < 2, 1.0, dr.clip(dr.max(throughput) * 3.0, 0.10, 0.8))
                active &= (test < prob) & (diffuse < 4)
                throughput /= prob
            depth += 1
        return result * d65(wl)


def sequence(count):
    from scipy.stats import qmc

    z = qmc.Sobol(d=10, scramble=True, seed=30591).random_base2(math.ceil(math.log2(count)))
    return F(z.astype('f').ravel())


def block(integrator, camera, seq, width, height, pixels, nsamples, offset):
    count = dr.width(pixels)
    idx = dr.arange(U, count * nsamples)
    pixel = dr.gather(U, pixels, idx // nsamples)
    sample = idx % nsamples + dr.opaque(U, offset)
    state, _ = mi.sample_tea_32(pixel, sample)
    rot = pixel + 1083019
    s = []
    for i in range(10):
        rot, shift = rng(rot)
        val = dr.gather(F, seq, sample * 10 + i) + shift
        s.append(val - dr.floor(val))
    uv = mi.Point2f((F(pixel % width) + s[0]) / width, (F(pixel // width) + s[1]) / height)
    # Uniform triangular fans reproduce the original nine-bladed diaphragm.
    blades = config['blades']
    sector = F(U(s[3] * blades))
    t = s[3] * blades - sector
    theta = 2 * PI / blades
    p1 = mi.Point2f(dr.cos(sector * theta), dr.sin(sector * theta))
    p2 = mi.Point2f(dr.cos((sector + 1) * theta), dr.sin((sector + 1) * theta))
    aperture = dr.sqrt(s[4]) * dr.lerp(p1, p2, t)
    sample_lens = mi.warp.uniform_disk_to_square_concentric(aperture)
    ray, weight = camera.sample_ray(0.0, s[2], uv, sample_lens)
    L = integrator.sample(ray, state, s[5:])
    rgb = mi.spectrum_to_srgb(L * weight, ray.wavelengths)
    rgb = dr.select(dr.all(dr.isfinite(rgb)), rgb, 0.0)
    return dr.block_sum(rgb, nsamples)


def render(height, spp, stem, batch=8, cup_spp=0):
    width = height * 7 // 8
    maximum = cup_spp or spp
    assert height % 8 == 0 and spp % batch == 0 and maximum % batch == 0 and maximum >= spp > 0
    camera = sensor(width, height)
    integrator = SpectralPath()
    seq = sequence(maximum)
    start = time.perf_counter()
    total = width * height
    size = 2**21 // batch
    accum = dr.zeros(mi.Color3f, total)
    # Spend additional camera samples on the dispersive interfaces. No
    # geometry, filtering, illumination or tone curve changes inside this box.
    x0, y0, x1, y1 = [round(v * height / 4096) for v in (1120, 2080, 1944, 3512)]
    area = (x1 - x0) * (y1 - y0)
    for offset in range(0, maximum, batch):
        extra = offset >= spp
        n = area if extra else total
        for first in range(0, n, size):
            idx = dr.arange(U, min(n - first, size)) + dr.opaque(U, first)
            if extra:
                idx = (y0 + idx // (x1 - x0)) * width + x0 + idx % (x1 - x0)
            part = block(integrator, camera, seq, width, height, idx, batch, offset)
            dr.scatter_reduce(dr.ReduceOp.Add, accum, part, idx)
            dr.eval(accum)
        dr.sync_thread()
        done = offset + batch
        dt = time.perf_counter() - start
        samples = total * min(done, spp) + area * max(0, done - spp)
        print(
            f'{width} × {height}   {done}/{maximum} spp  {dt:.2f}s  '
            f'{samples / dt / 1e6:.2f} M camera samples/s'
        )
        if done in (32, 128, spp, maximum):
            a = accum.numpy().T.reshape(height, width, 3).copy()
            a /= min(spp, done)
            if extra:
                a[y0:y1, x0:x1] *= spp / done
            if not np.all(np.isfinite(a)):
                raise ValueError('Non-finite film values')
            dest = CACHE / (stem + '.exr')
            temp = CACHE / (stem + '.part.exr')
            mi.Bitmap(np.ascontiguousarray(a)).write(str(temp))
            temp.replace(dest)
            report = {
                'variant': mi.variant(),
                'mitsuba': mi.__version__,
                'drjit': dr.__version__,
                'size': [width, height],
                'spp': min(done, spp),
                'cup_spp': done,
                'cup_bounds': [x0, y0, x1, y1],
                'total_samples': samples,
                'photons': int((CACHE / 'photons.txt').read_text()),
                'seconds': round(dt, 2),
            }
            (CACHE / (stem + '.json')).write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--height', type=int, default=512)
    parser.add_argument('--spp', type=int, default=32)
    parser.add_argument('--cup-spp', type=int, default=0)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--name', dest='stem', default='proof')
    render(**vars(parser.parse_args()))
