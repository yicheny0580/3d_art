"""One tripod and pupil. Distances are axial in metres, as in mi.thinlens."""

import math
import numpy as np

SOURCE_RADIUS = 0.002
PUPIL = 0.00375
Y0, Y1 = 0.790, 0.802


def distances(spec):
    origin = np.asarray(spec["camera"])
    axis = np.asarray(spec["target"]) - origin
    axis /= np.linalg.norm(axis)
    i = spec["names"].index("梁")
    x, y, z, yaw, w = spec["layout"][i]
    u = spec["orientation"][i] * w * 0.5 * 0.535
    v = -0.06707
    inscription = np.array(
        [
            x + math.cos(yaw) * u - math.sin(yaw) * v,
            y + math.sin(yaw) * u + math.cos(yaw) * v,
            (z + 0.014) * 1.145 * 0.379,
        ]
    )
    return float((np.asarray(spec["target"]) - origin) @ axis), float(
        (inscription - origin) @ axis
    )


def lens(spec, near=False):
    import mitsuba as mi

    return dict(
        type="thinlens",
        aperture_radius=PUPIL,
        focus_distance=distances(spec)[int(near)],
        to_world=mi.ScalarTransform4f().look_at(
            origin=spec["camera"], target=spec["target"], up=[0, 0, 1]
        ),
        fov=spec["fov"],
        fov_axis="x",
    )
