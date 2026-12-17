"""Mitsuba forward glass transport. Collect only non-direct paths on the slab."""

import math, argparse, time
import numpy as np
import mitsuba as mi
import drjit as dr
from medium import recon
from optics import SOURCE_RADIUS
from plan import ROOT, SOURCE
from theatre import mesh, matte

mi.set_variant("llvm_ad_rgb")
dr.set_thread_count(11)


def build(mode):
    data = np.load(ROOT / "stage.npz")
    objs = {"type": "scene"}
    for tag in data.files:
        if tag == "anchors" or (tag == "Eclipse" and mode == "aim"):
            continue
        v = data[tag].reshape(-1, 3)
        if tag in ["Diamond cut", "Optical crystal", "Polished heel"]:
            a = {
                "Diamond cut": 0.005,
                "Optical crystal": 0.0025,
                "Polished heel": 0.018,
            }[tag]
            mat = dict(type="roughdielectric", int_ior=1.514, alpha=a)
        else:
            mat = matte([0.001] * 3)
        objs[tag.replace(" ", "_")] = mesh(
            tag, v, np.arange(len(v)).reshape(-1, 3), mat
        )
    import panels

    panels.install(objs, occlusion=True)
    return mi.load_dict(objs)


def integrate(cfg):
    sc = build(cfg.mode)
    size = cfg.w
    extent = 2.72
    scale = size / extent
    block = mi.ImageBlock(
        [size, size],
        [0, 0],
        3,
        mi.load_dict({"type": "tent"}),
        normalize=True,
        border=False,
        coalesce=False,
    )
    block.clear()
    ctx = mi.BSDFContext(mi.TransportMode.Importance)
    t0 = time.monotonic()
    # The extra low key is a narrow grazing beam, aimed down the length of
    # the slab. Only paths that passed at least one crystal interface count.
    lamps = [
        (SOURCE.tolist(), [1.0, 0.486, 0.177], cfg.top, SOURCE_RADIUS),
        ([-0.36, 0.847, 0.295], [1.0, 0.56, 0.18], cfg.back, 0.0023),
    ]
    for source, col, intensity, r in lamps:
        if intensity == 0:
            continue
        total = cfg.steps
        n = 262144
        rand = mi.PCG32(size=n, initstate=19991)
        for j in range(total):

            def u():
                return rand.next_float32()

            disk = mi.warp.square_to_uniform_disk(mi.Point2f(u(), u()))
            src = mi.Point3f(*source) + mi.Vector3f(disk.x * r, disk.y * r, 0.0)
            xyz = mi.Point3f(2.18 * (u() - 0.5), 1.97 * u() - 1.12, 0.0)
            delta = xyz - src
            wo = dr.normalize(delta)
            ray = mi.Ray3f(src, wo)
            flux = mi.Color3f(*col) * (
                -wo.z
                * intensity
                * 2.18
                * 1.97
                * scale**2
                / (n * total)
                / dr.squared_norm(delta)
            )
            valid = mi.Bool(True)
            if source[2] > 1.0:
                axis = mi.ScalarVector3f(*(-SOURCE / np.linalg.norm(SOURCE)).tolist())
                cut = dr.clip(
                    (dr.dot(wo, axis) - math.cos(math.radians(24.23)))
                    / (math.cos(math.radians(22.95)) - math.cos(math.radians(24.23))),
                    0.0,
                    1.0,
                )
                flux *= cut
                valid = cut > 0
            dr.eval(ray, flux, valid, rand)
            for d in range(cfg.depth):
                si = sc.ray_intersect(ray, active=valid)
                hit = valid & si.is_valid()
                if d > 0:
                    ground = hit & (dr.abs(si.p.z) < 0.000009) & (si.n.z > 0.98)
                    q = mi.Point2f(
                        (si.p.x + extent * 0.5) * scale, (extent * 0.5 - si.p.y) * scale
                    )
                    block.put(q, [flux.x, flux.y, flux.z], ground)
                glass = si.bsdf()
                isoptical = hit & mi.has_flag(glass.flags(), mi.BSDFFlags.Transmission)
                bs, f = glass.sample(ctx, si, u(), mi.Point2f(u(), u()), isoptical)
                vec = si.to_world(bs.wo)
                f *= flux
                mask = isoptical & (dr.max(f) > 0)
                ray = mi.Ray3f(si.p + vec * 2.0e-6, vec)
                flux = f
                valid = mask
                dr.eval(ray, flux, valid, rand)
            dr.eval(block.tensor())
            if j % 24 == 0:
                print(
                    "lamp",
                    source,
                    "wave",
                    j,
                    round(time.monotonic() - t0, 1),
                    flush=True,
                )
    I = recon(block.tensor(), cfg.sigma)
    mi.Bitmap(I).write(cfg.out + ".exr")
    if cfg.proof:
        z = 1.0 - dr.exp(-I * 0.025)
        mi.Bitmap(z).convert(
            mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.UInt8, srgb_gamma=True
        ).write(cfg.out + ".png")
    print("floor cache", time.monotonic() - t0)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", default="loss")
    p.add_argument("-w", type=int, default=1360)
    p.add_argument("--steps", type=int, default=40)
    p.add_argument("--depth", type=int, default=9)
    p.add_argument("--top", type=float, default=350.0)
    p.add_argument("--back", type=float, default=14.0)
    p.add_argument("--sigma", type=float, default=0.86)
    p.add_argument("--out", default="glass")
    p.add_argument("--proof", action="store_true")
    integrate(p.parse_args())
