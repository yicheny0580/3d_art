"""Bind the evaluated Blender scene to Mitsuba scattering and light models."""

import numpy as np
import mitsuba as mi
from plan import ROOT


def rgb(c):
    return {"type": "rgb", "value": list(c)}


def matte(c):
    return dict(type="diffuse", reflectance=rgb(c))


def mirror(m, alpha):
    return dict(type="roughconductor", material=m, distribution="ggx", alpha=alpha)


def mesh(name, verts, faces, bsdf, uv=None):
    prop = mi.Properties()
    prop["bsdf"] = mi.load_dict(bsdf)
    obj = mi.Mesh(
        name, len(verts), len(faces), prop, has_vertex_texcoords=uv is not None
    )
    params = mi.traverse(obj)
    params["vertex_positions"] = np.ascontiguousarray(verts, np.float32).ravel()
    params["faces"] = np.ascontiguousarray(faces, np.uint32).ravel()
    if uv is not None:
        params["vertex_texcoords"] = np.asarray(uv, dtype="f").ravel()
    params.update()
    return obj


def bitmap(a):
    return dict(
        type="bitmap",
        bitmap=mi.Bitmap(np.ascontiguousarray(a, dtype="f")),
        raw=True,
        filter_type="bilinear",
    )


def noise(h, w, shape, rng):
    t, v = shape
    grid = rng.standard_normal((t + 1, v + 1), dtype="f")
    x = np.arange(w, dtype="f") * v / w
    y = np.arange(h, dtype="f") * t / h
    ix = x.astype("i")
    iy = y.astype("i")
    tx = (x - ix).astype("f")
    ty = (y - iy).astype("f")[:, None]
    tx = tx * tx * (3.0 - 2 * tx)
    ty = ty * ty * (3.0 - 2 * ty)
    row = grid[:, ix] * (1.0 - tx) + grid[:, ix + 1] * tx
    return row[iy] * (1.0 - ty) + row[iy + 1] * ty


def wall(big):
    rng = np.random.default_rng(657)
    l = 2688 if big else 1380
    w = int(l * 1.25)
    grain = np.zeros((l, w), dtype="f")
    for f, a in [
        (12, 0.019),
        (34, 0.009),
        (117, 0.014),
        (268, 0.011),
        (556, 0.015),
        (1132, 0.026),
    ]:
        grain += noise(l, w, (f, int(f * 1.25)), rng) * a
    grain += rng.standard_normal(grain.shape, dtype="f") * 0.036
    grain -= 0.15 * (rng.random(grain.shape) < 0.012)
    return dict(
        type="diffuse",
        reflectance=bitmap(
            np.clip(
                (1.0 + grain[:, :, None]) * np.float32([0.752, 0.715, 0.673]),
                0.23,
                0.96,
            )
        ),
    )


def crystal(a, b=0):
    model = {
        "type": "roughdielectric",
        "distribution": "beckmann",
        "alpha": a,
        "int_ior": 1.514,
    }
    if b == 0:
        return model
    return dict(
        type="blendbsdf",
        weight=b,
        front=model,
        frost=dict(type="twosided", material=matte([0.94, 0.97, 1.0])),
    )


def materials(big):
    return {
        "Optical crystal": crystal(0.027, 0.032),
        "Diamond cut": crystal(0.011, 0.37),
        "Polished heel": crystal(0.052, 0.004),
        "Satin inscription": matte([0.53, 0.535, 0.535]),
        "Reflector seat": matte([0.004, 0.003, 0.002]),
        "Anodized edge": mirror("Au", 0.143),
        "Black flag": matte([0.001] * 3),
        "Eclipse": matte([0.00001] * 3),
        "Lime plaster": wall(big),
        "Graphite stone": matte([0.007, 0.008, 0.009]),
    }


def install(cfg):
    data = np.load(ROOT / "stage.npz")
    stage = {}
    for key, bsdf in materials(cfg.w > 1500).items():
        if key == "Eclipse" and cfg.mode == "aim":
            continue
        vv = data[key]
        if key == "Satin inscription":
            a = np.cross(vv[:, 1] - vv[:, 0], vv[:, 2] - vv[:, 0])
            vv = vv[np.linalg.norm(a, axis=1) > 1.0e-12]
        v = vv.reshape(-1, 3)
        uv = None
        if key == "Lime plaster":
            uv = v[:, [0, 2]] / [4.35, 3.5] + [0.5, 0.0]
        if key == "Graphite stone":
            uv = v[:, [0, 1]] / [2.6, 2.2] + [0.5, 0.50]
        stage[key.replace(" ", "_")] = mesh(
            key, v, np.arange(len(v)).reshape(-1, 3), bsdf, uv
        )
    return stage, data["anchors"].astype("d")


def strips(scene, scale):
    T = mi.ScalarTransform4f

    def add(tag, loc, target, w, h, col):
        scene[tag] = {
            "type": "rectangle",
            "to_world": T()
            .look_at(origin=loc, target=target, up=[0, 0, 1])
            .scale([w / 2, h / 2, 1]),
            "emitter": {"type": "area", "radiance": rgb(scale * np.array(col))},
        }

    add("silk", [-1.46, -0.40, 0.75], [0, 0, 0.15], 0.45, 1.0, [0.48, 0.592, 0.843])
    add("copper", [1.34, -0.24, 0.51], [0, 0, 0.21], 0.26, 0.78, [0.91, 0.592, 0.29])
    add(
        "topbox", [-0.31, -0.82, 1.66], [0.0, 0.0, 0.0], 1.31, 0.069, [1.91, 1.69, 1.49]
    )
    add("pen_left", [-1.53, 0.48, 0.13], [0.0, 0.0, 0.1], 0.27, 0.026, [13.0, 7.4, 2.9])
    add(
        "pen_right", [1.23, 0.30, 0.21], [0.0, 0.0, 0.1], 0.41, 0.021, [7.0, 10.1, 13.8]
    )
    add(
        "silver",
        [1.16, -0.84, 0.24],
        [0.0, -0.31, 0.03],
        0.037,
        0.44,
        [8.0, 12.0, 17.0],
    )
    add(
        "opposite",
        [-1.22, -0.31, 0.17],
        [0.0, -0.12, 0.03],
        0.46,
        0.015,
        [42.0, 26.0, 11.0],
    )
