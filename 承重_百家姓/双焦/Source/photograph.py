"""Photographic exposure in Mitsuba 3. RGB working space, scene-linear OpenEXR.
Blender mesh data is in stage.npz. Direct specular transport is preintegrated
on two receivers. These are irradiance in world coordinates, not film images.
"""

import argparse, json, os, math, time, glob
import numpy as np
import mitsuba as mi
import drjit as dr
from plan import SOURCE, ROOT, WALL
import theatre as st
import optics

mi.set_variant("llvm_ad_rgb")
dr.set_thread_count(11)
T = mi.ScalarTransform4f
spec = json.loads((ROOT / "construction.json").read_text())
start = time.monotonic()


def log(msg):
    print(round(time.monotonic() - start, 1), msg, flush=True)


def tex(t):
    # Mitsuba rectangle v increases along world Z (or Y on the stone).
    return dict(
        type="bitmap",
        bitmap=mi.Bitmap(np.ascontiguousarray(t[::-1], dtype=np.float32)),
        raw=True,
        filter_type="bilinear",
        wrap_mode="clamp",
    )


def plaster_fill(h, w):
    # Two large, oblique softboxes. Integrate irradiance at the diffuse receiver
    # by sampling their emitting areas in world space.
    X = (dr.arange(mi.UInt32, 256 * 256) % 256 + 0.5) * 2.72 / 256 - 1.36
    Z = 2.72 - (dr.arange(mi.UInt32, 256 * 256) // 256 + 0.5) * 2.72 / 256
    at = mi.Point3f(X, WALL, Z)
    E = mi.Color3f(0.206, 0.195, 0.183)
    for loc, to, size, k, rgb in [
        (
            [-1.48, 0.255, 1.14],
            [0.1, 0.89, 1.15],
            [0.44, 2.52],
            0.555,
            [1, 0.638, 0.38],
        ),
        ([1.62, 0.38, 1.05], [-0.1, 0.89, 1.08], [0.54, 2.14], 1.02, [0.39, 0.66, 1]),
    ]:
        d = (
            T()
            .look_at(origin=loc, target=to, up=[0, 0, 1])
            .scale([size[0], size[1], 1])
        )
        n = d @ mi.ScalarVector3f(0, 0, 1)
        for j in range(32):
            origin = d @ mi.ScalarPoint3f(
                (j % 4 + 0.5) / 4 - 0.5, (j // 4 + 0.5) / 8 - 0.5, 0.0
            )
            toward = mi.Point3f(origin) - at
            cosines = -toward.y * dr.maximum(-dr.dot(n, toward), 0.0)
            E += mi.Color3f(*rgb) * (
                cosines * (k / (32 * math.pi)) / dr.squared_norm(toward) ** 2
            )
    out = dr.ravel(E)
    return np.array(mi.Bitmap(mi.TensorXf(out, shape=(256, 256, 3))).resample([w, h]))


def receiver(filename, vertical, gain):
    I = np.array(mi.Bitmap(filename), dtype="f")
    h, w = I.shape[:2]
    r = np.random.default_rng(634 if vertical else 227)
    n = lambda m, k: st.noise(h, w, (m, k), r)
    if vertical:
        dye = (
            1.0
            + 0.032 * n(10, 10)
            + 0.016 * n(36, 36)
            + 0.014 * n(84, 84)
            + 0.019 * n(268, 268)
            + 0.026 * n(821, 821)
            + 0.051 * r.standard_normal((h, w), dtype="f")
        )
        dye -= 0.17 * (r.random((h, w)) < 0.012)
        albedo = dye[:, :, None] * np.float32([0.562, 0.565, 0.51])
        m = st.matte([0.0, 0.0, 0.0])
        I = I + plaster_fill(h, w) / gain
        transform = (
            T().translate([0, WALL, 1.36]).rotate([1, 0, 0], 90).scale([1.36, 1.36, 1])
        )
    else:
        grain = (
            0.098 * n(126, 28)
            + 0.075 * n(294, 73)
            + 0.045 * n(657, 214)
            + 0.049 * r.standard_normal((h, w), dtype="f")
        )
        albedo = np.clip(1.0 + grain[:, :, None], 0.27, 2.0) * np.float32(
            [0.0057, 0.0067, 0.00815]
        )
        m = dict(
            type="roughplastic",
            distribution="ggx",
            alpha=0.068,
            int_ior=1.5,
            diffuse_reflectance=tex(albedo),
        )
        finish = (
            0.082 * n(330, 75)
            + 0.047 * n(804, 284)
            + 0.021 * r.standard_normal((h, w), dtype="f")
        )
        m = dict(type="bumpmap", texture=tex(finish + 0.5), scale=0.00042, material=m)
        # A grazing wash from the small rear softbox, for the far edge of the stone.
        X = 2.72 * (np.arange(w, dtype="f") / w - 0.5)
        Y = 1.36 - 2.72 * np.arange(h, dtype="f")[:, None] / h
        r2 = (X + 0.36) ** 2 + (Y - 0.847) ** 2 + 0.295**2
        I = I + (0.135 / r2**1.5)[:, :, None] * np.float32([1, 0.63, 0.34])
        transform = T().scale([1.36, 1.36, 1])
    radiance = I * albedo * (gain / math.pi)
    return dict(
        type="rectangle",
        to_world=transform,
        bsdf=m,
        emitter=dict(
            type="area",
            sampling_weight=4.0 if vertical else 1.0,
            radiance=tex(radiance),
        ),
    )


def prism(frost):
    base = dict(
        type="dielectric",
        int_ior=1.514,
        specular_transmittance=st.rgb([0.983, 0.994, 0.999]),
    )
    return dict(
        type="blendbsdf",
        weight=frost,
        front=base,
        frost=dict(type="twosided", material=st.matte([0.975, 0.97, 0.94])),
    )


def bind(s, c):
    data = np.load(ROOT / "stage.npz")
    palette = {
        "Optical crystal": prism(0.028),
        "Diamond cut": prism(0.50),
        "Polished heel": prism(0.012),
        "Satin inscription": st.matte([0.615, 0.61, 0.587]),
        "Reflector seat": dict(
            type="blendbsdf",
            weight=0.26,
            diffuse=st.matte([0.021, 0.02, 0.018]),
            metal=st.mirror("Al", 0.15),
        ),
        "Anodized edge": st.mirror("Cu", 0.084),
        "Black flag": st.matte([0.0001] * 3),
        "Eclipse": st.matte([0.0001] * 3),
    }
    for tag, b in palette.items():
        if tag == "Eclipse" and c.mode == "aim":
            continue
        v = data[tag].reshape(-1, 3)
        s[tag.replace(" ", "_")] = st.mesh(tag, v, np.arange(len(v)).reshape(-1, 3), b)
    import panels

    panels.install(s)
    s["wall"] = receiver(c.wall, True, c.wg)
    s["stone"] = receiver(c.floor, False, c.fg)


def light(s, c):
    # The camera sees the same finite emitter as the mirror solver.
    pupil = 44
    for i in range(pupil):
        theta = i * math.pi * (3.0 - math.sqrt(5.0))
        radius = optics.SOURCE_RADIUS * math.sqrt((i + 0.5) / pupil)
        source = SOURCE + radius * np.array([math.cos(theta), math.sin(theta), 0.0])
        s["main_%02d" % i] = dict(
            type="spot",
            to_world=T().look_at(
                origin=source.tolist(), target=[0.0, 0.0, 0.0], up=[0, 1, 0]
            ),
            sampling_weight=15.0 / pupil,
            cutoff_angle=24.23,
            beam_width=22.95,
            intensity=st.rgb((c.key / pupil) * np.array([1, 0.615, 0.265])),
        )

    def soft(tag, p, t, w, h, col, E):
        s[tag] = dict(
            type="rectangle",
            to_world=T()
            .look_at(origin=p, target=t, up=[0, 0, 1])
            .scale([0.5 * w, 0.5 * h, 1]),
            emitter=dict(
                type="area",
                sampling_weight=7.0 if tag == "fill" else 1.0,
                radiance=st.rgb(c.soft * E * np.array(col) / (np.pi * w * h)),
            ),
        )

    soft(
        "strip1",
        [-1.66, -0.055, 0.36],
        [0, -0.48, 0.04],
        0.52,
        0.052,
        [1, 0.526, 0.198],
        3.15,
    )
    soft(
        "strip2",
        [-0.3, -0.87, 2.19],
        [0, -0.51, 0.05],
        0.83,
        0.043,
        [0.54, 0.75, 1],
        1.25,
    )
    soft(
        "strip3",
        [1.48, -0.58, 0.29],
        [0.0, -0.23, 0.05],
        0.194,
        0.49,
        [0.36, 0.642, 1],
        6.1,
    )
    soft(
        "left",
        [-1.44, 0.29, 1.94],
        [0.09, 0.89, 1.05],
        0.37,
        1.55,
        [1, 0.632, 0.385],
        1.245,
    )
    soft(
        "right",
        [1.75, 0.39, 1.67],
        [0.0, 0.89, 1.03],
        0.44,
        1.08,
        [0.371, 0.586, 1.0],
        1.74,
    )
    soft("silver", [-1.46, -0.40, 0.75], [0, 0, 0.15], 0.45, 1.0, [0.62, 0.73, 1], 1.23)
    soft("light1", [1.34, -0.24, 0.51], [0, 0, 0.21], 0.26, 0.78, [1, 0.60, 0.22], 1.34)
    soft(
        "light2",
        [-1.53, 0.48, 0.13],
        [0.0, 0.0, 0.1],
        0.27,
        0.026,
        [1, 0.64, 0.32],
        0.56,
    )
    soft(
        "rimL",
        [-1.48, 0.77, 0.16],
        [0, -0.4, 0.061],
        0.085,
        0.288,
        [1.0, 0.68, 0.37],
        1.09,
    )
    soft(
        "fill",
        [0.15, -2.3, 1.71],
        [0.07, -0.28, 0.04],
        1.70,
        0.62,
        [0.64, 0.79, 1.0],
        56.0,
    )
    soft(
        "rimR",
        [1.48, 0.71, 0.15],
        [0, -0.4, 0.061],
        0.084,
        0.235,
        [1.0, 0.66, 0.41],
        0.83,
    )
    soft(
        "longlight",
        [-0.23, -0.97, 2.97],
        [0.08, -0.35, 0.0],
        1.78,
        0.06,
        [1.0, 0.83, 0.68],
        3.0,
    )
    soft(
        "light3", [1.39, 0.3, 0.21], [0.0, 0.0, 0.1], 0.41, 0.021, [0.76, 0.89, 1], 0.45
    )


def body(c, crop, near):
    w = c.w
    h = round(w * 4 / 3)
    film = dict(
        type="hdrfilm",
        width=w,
        height=h,
        pixel_format="rgb",
        sample_border=True,
        rfilter=dict(type="gaussian", stddev=0.54 if near else c.filter),
    )
    if crop:
        film.update(crop_offset_y=crop[0], crop_height=crop[1] - crop[0])
    sensor = dict(
        **optics.lens(spec, near),
        film=film,
        sampler=dict(type="independent", sample_count=16),
    )
    return mi.load_dict(sensor)


def expose(s, c, ny, sy, spp, ground):
    sensor = body(c, [ny, sy], ground)
    step = 16 if ground else 4
    v = 0
    for i in range(0, spp, step):
        ns = min(step, spp - i)
        a = mi.render(s, sensor=sensor, seed=1009 + i + ny * 1291, spp=ns)
        v += (dr.minimum(a, 1.75 + 1.5 / ns) if ground else a) * (ns / spp)
        dr.eval(v)
        dr.sync_thread()
        if not i % (step * 12):
            log("rows %d-%d, %d/%d spp" % (ny, sy, i + ns, spp))
    return np.array(v)


def display(linear, ev, out, bits):
    import PyOpenColorIO as ocio

    paths = glob.glob(
        "/Applications/Blender.app/Contents/Resources/*/datafiles/colormanagement/config.ocio"
    )
    config = ocio.Config.CreateFromFile(
        os.environ.get("OCIO", paths[-1] if paths else "config.ocio")
    )
    transform = ocio.DisplayViewTransform(
        src="scene_linear", display="sRGB", view="AgX"
    )
    contrast = ocio.LookTransform(
        src="scene_linear", dst="scene_linear", looks="AgX - High Contrast"
    )
    p = config.getProcessor(
        ocio.GroupTransform([contrast, transform])
    ).getDefaultCPUProcessor()
    pixels = np.ascontiguousarray(np.maximum(linear, 0.0) * 2.0**ev, dtype="f")
    p.applyRGB(pixels)
    pic = mi.Bitmap(pixels)
    pic.set_srgb_gamma(True)
    pic.convert(
        mi.Bitmap.PixelFormat.RGB,
        mi.Struct.Type.UInt16 if bits == 16 else mi.Struct.Type.UInt8,
        srgb_gamma=True,
    ).write(out + ".png")


def main(c):
    log("Mitsuba " + mi.__version__ + " / " + mi.variant())
    root = dict(
        type="scene", integrator=dict(type="path", max_depth=c.depth, rr_depth=6)
    )
    bind(root, c)
    light(root, c)
    s = mi.load_dict(root)
    log("Mitsuba camera ready")
    h = round(c.w * 4 / 3)
    y0, y1 = int(h * optics.Y0), int(h * optics.Y1)
    planes = []
    log("Axial focus (m) wall / inscription: %s" % (optics.distances(spec),))
    for begin, end, spp, limit in [(0, y1, c.upper, 1440000), (y0, h, c.s, 258000)]:
        if c.crop and begin == 0:
            continue
        blocks = []
        count = math.ceil((end - begin) * c.w / limit)
        rows = np.linspace(begin, end, count + 1, dtype=int)
        for lo, hi in zip(rows[:-1], rows[1:]):
            blocks.append(expose(s, c, int(lo), int(hi), spp, begin > 0))
        planes.append(np.concatenate(blocks))
    if c.crop:
        L = planes[0]
    else:
        # Merge linear measurements across the strip of blank plaster above the wedges.
        far, near = planes
        t = ((np.arange(y1 - y0, dtype="f") + 0.5) / (y1 - y0))[:, None, None]
        mix = t * t * (3.0 - 2.0 * t)
        near[: y1 - y0] = (1.0 - mix) * far[y0:] + mix * near[: y1 - y0]
        L = np.concatenate([far[:y0], near])
    if c.mist:
        fog = mi.Bitmap(c.mist)
        if fog.width() != c.w:
            fog = fog.resample([c.w, h])
        L += c.air * np.asarray(fog)[-len(L) :]
    assert np.isfinite(L).all()
    if c.exr:
        neg = mi.Bitmap(L).convert(
            mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.Float16, srgb_gamma=False
        )
        neg.metadata()["renderer"] = "Mitsuba " + mi.__version__
        neg.metadata()["integrator"] = (
            "Mitsuba 3 / path + reflected irradiance + glass paths + single scattering"
        )
        neg.metadata()["mode"] = c.mode
        neg.metadata()["camera"] = "thinlens / two focus distances"
        neg.metadata()["focus_wall_m"], neg.metadata()["focus_inscription_m"] = (
            optics.distances(spec)
        )
        neg.metadata()["aperture_radius_m"] = optics.PUPIL
        neg.metadata()["samples_lower"] = c.s
        neg.metadata()["samples_upper"] = c.upper
        neg.write(c.out + ".exr")
    display(L, c.ev, c.out, c.bits)
    log(c.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", default="loss")
    p.add_argument("-w", type=int, default=786)
    p.add_argument("-s", type=int, default=72)
    p.add_argument("--upper", type=int, default=12)
    p.add_argument("--depth", type=int, default=12)
    p.add_argument("--wall", required=True)
    p.add_argument("--floor", required=True)
    p.add_argument("--mist")
    p.add_argument("--air", type=float, default=1.0)
    p.add_argument("--key", type=float, default=104.0)
    p.add_argument("--soft", type=float, default=0.414)
    p.add_argument("--wg", type=float, default=1.42)
    p.add_argument("--fg", type=float, default=5.4)
    p.add_argument("--ev", type=float, default=-0.10)
    p.add_argument("--filter", type=float, default=0.43)
    p.add_argument("--out", default="Photograph")
    p.add_argument("--crop", action="store_true")
    p.add_argument("--exr", action="store_true")
    p.add_argument("--bits", type=int, default=8)
    main(p.parse_args())
