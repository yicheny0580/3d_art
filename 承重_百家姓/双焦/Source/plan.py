"""Parameter design for the metal mirror heads. Lengths are in metres."""

from pathlib import Path
import numpy as np
import mitsuba as mi
from scipy.ndimage import gaussian_filter

WALL = 0.89
SOURCE = np.array([0.0, -0.955, 2.68])
D = 0.079
N = 6
RECESS = 0.071 / N
BEND = 0.86
ROUGH = 0.00043
ROOT = Path(__file__).resolve().parent


def uniform(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def placement():
    # X, Y, receiver height, yaw, glass width. Positions laid out
    # for clear sight lines using the projected polygon of each bevel.
    return np.loadtxt(ROOT / "positions.csv", delimiter=",")[:, :5]


def skyline(u, v):
    # Short, incomplete reflections along the roofs and outer edges of the
    # approved silhouette. These are coordinates on the optical design grid.
    from scipy.optimize import linear_sum_assignment

    lines = [
        [(42, 344), (60, 344), (60, 332), (79, 332)],
        [(100, 341), (100, 304), (129, 304), (129, 330)],
        [
            (149, 331),
            (149, 318),
            (164, 318),
            (164, 287),
            (183, 287),
            (183, 266),
            (211, 266),
            (211, 313),
        ],
        [(231, 320), (231, 296), (258, 296), (258, 325)],
        [(261, 321), (261, 247), (288, 247), (288, 296)],
        [(289, 292), (289, 209), (322, 209), (322, 305)],
        [(333, 301), (333, 271), (358, 271), (358, 289)],
        [(362, 285), (362, 243), (374, 221), (386, 243), (386, 285)],
        [(397, 277), (397, 251), (441, 251), (441, 276)],
        [(446, 276), (446, 196), (450, 176), (457, 176), (461, 129)],
        [
            (463, 150),
            (464, 171),
            (472, 179),
            (475, 196),
            (478, 256),
            (491, 256),
            (491, 319),
        ],
        [(506, 309), (506, 253), (520, 253), (520, 238), (546, 235), (546, 300)],
        [(554, 314), (554, 262), (589, 262), (589, 307)],
        [(615, 316), (615, 290), (622, 290), (625, 261)],
        [(626, 269), (630, 289), (633, 289), (633, 327)],
        [(652, 319), (652, 303), (675, 303), (675, 321)],
        [(681, 320), (681, 291), (705, 291), (705, 324)],
        [(707, 323), (720, 323), (720, 330)],
    ]
    rng = np.random.default_rng(410)
    strokes = []
    for line in lines:
        for a, b in zip(line, line[1:]):
            delta = np.array(b) - a
            size = np.linalg.norm(delta * [0.00328, -0.00287])
            if size < 0.026:
                continue
            count = int(np.ceil(size / 0.081))
            direct = delta * [0.00328, -0.00287] / size
            for k in range(count):
                mid = a + delta * (k + 0.5) / count
                ang = rng.normal(0, 0.021)
                cs, sn = np.cos(ang), np.sin(ang)
                d = direct @ np.array([[cs, sn], [-sn, cs]])
                strokes.append([*mid, *d, size / count * rng.uniform(1.27, 1.76)])
    pts = np.asarray(strokes)
    sky = np.flatnonzero(v < 363)
    metric = (pts[:, 0, None] - u[sky]) ** 2 + (pts[:, 1, None] - v[sky]) ** 2
    _, idx = linear_sum_assignment(metric)
    ids = sky[idx]
    u[ids], v[ids] = pts[:, 0], pts[:, 1]
    return ids, pts[:, 2:4], pts[:, 4]


def aim_points(n, seed=949, apertures=False):
    # Photometry of the plaster in the RIGHT panel of the approved concept.
    # This bitmap is used only here, before there is a scene. Never used as
    # a lamp, surface, camera background, alpha or compositing layer.
    ref = mi.Bitmap(str(ROOT / "light-reference.png"))
    data = np.asarray(ref, dtype=np.float64)[0:858, 768:1536, :3] / 255.0
    g = data[:, :, 1]
    r = data[:, :, 0]
    b = data[:, :, 2]
    # Nonnegative flux request. Emphasize the brightest, yellow-white ridges.
    p = -np.log(np.maximum(1.0 - g**2.33, 0.003))
    # Redistribute a little flux from the shoulders to the crests of
    # the fine caustics. The distribution is never applied to the wall.
    broad = gaussian_filter(p, 2.7)
    p = np.maximum(0.0, p + 0.67 * (p - broad) - 0.101) ** 1.24
    p += 0.004 * (r**4) + 0.065 * b**4
    z, x = np.indices(g.shape)
    dx = np.minimum(x, 767 - x)
    p *= np.clip(dx / 74, 0, 1) * np.clip(z / 78, 0, 1)
    p *= np.where(z < 358, 0.955, np.where(z < 527, 1.56, 1.0))
    p *= np.where((z > 580), 1.0 + 0.48 * (z - 580) / 278, 1.0)
    p *= np.clip((858 - z) / 9, 0, 1)
    # Trim dim penumbrae. The individual opening on each reflector is
    # adjusted according to the requested flux, with a fixed cell count.
    p = np.maximum(p - 0.0038, 0) * np.clip((p - 0.0038) / 0.018, 0.0, 1.0) ** 0.3
    req = p.copy()
    p = p + 0.014 * (1.0 - np.exp(-p / 0.010))
    # Quasi-stratified transport samples. Invert the discrete row CDF,
    # then conditionally invert x. Offset each scanline by the golden ratio.
    c = p.cumsum(axis=1)
    mass = c[:, -1]
    prefix = mass.cumsum()
    yquant = (np.arange(n) + 0.5) * prefix[-1] / n
    j = np.searchsorted(prefix, yquant)
    v = j + 1 - (prefix[j] - yquant) / mass[j]
    u = np.empty_like(v)
    rng = np.random.default_rng(seed)
    phase = 0.61803398875
    bounds = np.searchsorted(v, np.arange(len(mass) + 1))
    for m, (st, ed) in enumerate(zip(bounds, bounds[1:])):
        if st == ed:
            continue
        q = mass[m] * ((np.arange(ed - st) + (m * phase) % 1) / (ed - st))
        k = np.searchsorted(c[m], q, side="right").clip(0, c.shape[1] - 1)
        u[st:ed] = k + 1 - (c[m, k] - q) / np.maximum(p[m, k], 1e-14)
        rng.shuffle(v[st:ed])
    # Relax the guide samples inside the light distribution for sparse panels.
    if n < 16000:
        from scipy.spatial import cKDTree

        yy, xx = np.nonzero(p > 0.009)
        uv = np.column_stack((xx + 0.5, yy + 0.5))
        weight = p[yy, xx] ** 1.42
        for iteration in range(4):
            t = cKDTree(np.column_stack((u, v)))
            dist, owner = t.query(uv)
            a = weight * np.exp(-0.5 * (dist / 10) ** 2)
            mass = np.bincount(owner, weights=a, minlength=n) + 0.38
            u = (
                np.bincount(owner, weights=a * uv[:, 0], minlength=n) + 0.38 * u
            ) / mass
            v = (
                np.bincount(owner, weights=a * uv[:, 1], minlength=n) + 0.38 * v
            ) / mass
    from gestures import highlights

    edge, dirs, lens = skyline(u, v)
    palm, tangents, glints, turn, pools = highlights(u, v)
    # Physical positions in a real plane, not pixel indices in the camera.
    pts = np.column_stack(
        [(u - 384) * 0.00328, np.full(n, WALL), 0.014 + (858 - v) * 0.00287]
    )
    # A single distinguishable filament is routed to the front-centre plate.
    # The assigned normal map is IDENTICAL for the lit and the dark versions.
    k = n // len(placement())
    fiber = np.interp(
        v,
        [390, 430, 472, 520, 600, 680, 742, 786, 866],
        [395, 374, 383, 383, 388, 398, 413, 429, 463],
    )
    width = 7.3 + 4.3 * np.sin((v - 447) * 0.014) ** 2
    metric = (
        ((u - fiber) / width) ** 2
        + (np.maximum(500.0 - v, 0.0) / 36) ** 2
        + rng.exponential(1.45, n)
    )
    one = np.argpartition(metric, k)[:k]
    rest = np.ones(n, dtype=bool)
    rest[one] = False
    index = np.where(rest)[0]
    # Allocate the wall directions coherently, so a reflected shaft stays
    # legible in the thin layer of aerosol above each plate. Keep the lowest
    # light on the eight modules at the rear, avoiding grazing intersections.
    P = placement()
    low = index[np.argsort(pts[index, 2])]
    floor_group = low[: k * 8]
    live = low[k * 8 :].copy()
    bundles = []
    # For each front unit, target a strip through a specific palm or wrist.
    for i, (tx, tz) in enumerate(
        [
            (-0.88, 1.08),
            (-0.52, 1.07),
            (-0.285, 1.06),
            (0.236, 1.01),
            (0.52, 1.18),
            (0.83, 1.10),
        ]
    ):
        x, y, z = P[i, :3]
        src_x = x * 4.59 / (3.7 + y)
        src_z = 0.98 + (z - 0.98) * 4.59 / (3.7 + y)
        xx, _, zz = pts[live].T
        offset = (xx - src_x) - (tx - src_x) * (zz - src_z) / (tz - src_z)
        cost = (
            (offset / 0.035) ** 2
            + ((zz - tz) / 0.335) ** 2
            + rng.exponential(0.39, len(live))
        )
        take = np.argpartition(cost, k)
        front = live[take[:k]]
        live = live[take[k:]]
        rng.shuffle(front)
        bundles.append(front)
    # Alternate height bands to form a slight fan. The seven rows have unequal
    # spacing. A small random component at each boundary softens the joins.
    rng.shuffle(live)
    for a, b in [(6, 13), (13, 20), (20, 28), (28, 35), (35, 43)]:
        if a == 35:
            live = floor_group
        rows, live = live[: (b - a) * k], live[(b - a) * k :]
        score = pts[rows, 0] + rng.normal(0, 0.039 if a < 35 else 0.008, len(rows))
        groups = rows[np.argsort(score)].reshape(b - a, k)
        for g in groups:
            rng.shuffle(g)
        bundles.extend(groups[P[a:b, 0].argsort().argsort()])
    rng.shuffle(one)
    # Orient neighboring normals so each fan has a narrow waist in the air.
    # Order by transverse distance to the central ray as seen from the lens.
    bundles.append(one)
    mid = (np.arange(int(np.sqrt(k))) + 0.5) / np.sqrt(k) - 0.5
    x0, y0 = np.meshgrid(0.0948 * mid, 0.06241 * mid + 0.043)
    for i, ids in enumerate(bundles):
        x, y, z, yaw, _ = P[i]
        X = x0 * np.cos(yaw) - y0 * np.sin(yaw) + x
        Y = x0 * np.sin(yaw) + y0 * np.cos(yaw) + y
        px = X * 4.59 / (3.7 + Y)
        pz = 0.98 + (z - 0.98) * 4.59 / (3.7 + Y)
        tx, _, tz = pts[ids].T
        angle = (np.median(tx) - px.mean()) / (np.median(tz) - pz.mean())
        transverse = (px - angle * pz).ravel()
        position = tx - angle * tz
        a = transverse + rng.normal(0, 0.0038, k)
        a += 0.0033 * np.sin(253 * transverse + 1.68 * i) + 0.0024 * np.sin(
            387 * transverse - 0.63 * i
        )
        # Keep a less convergent part of the bundle for softer shoulders.
        diffuse = rng.random(k) < 0.17
        a[diffuse] = rng.uniform(-0.046, 0.046, np.sum(diffuse)) + np.median(a)
        b = -position + rng.normal(0, 0.095 * np.std(position), k)
        bundles[i] = ids[b.argsort()][a.argsort().argsort()]
    order = np.concatenate(bundles)
    if not apertures:
        return pts[order]
    index = (np.clip(v.astype(int), 0, 857), np.clip(u.astype(int), 0, 767))
    aperture = np.sqrt(np.maximum(0.15, req[index] / np.maximum(p[index], 1.0e-14)))
    import curves

    direct, length = curves.tilt(pts[order], req)
    # Negative lengths flag the high-polish contours for the surface solver.
    loc = order.argsort()[edge]
    direct[loc] = dirs
    length[loc] = -lens
    aperture[edge] = 0.61
    loc = order.argsort()[palm]
    direct[loc] = tangents
    length[loc] = -glints
    aperture[palm] = 0.66
    aperture[pools] = 0.83
    length[order.argsort()[pools]] = 0.082
    curvature = np.zeros(len(order))
    curvature[loc] = turn
    return pts[order], aperture[order], direct, length, curvature


def rotations(P):
    c = np.cos(P[:, 3])
    s = np.sin(P[:, 3])
    return np.array([[c, -s], [s, c]]).transpose(2, 0, 1)


def fabricate(plan, n, mode):
    step = D / n
    ux = (np.arange(n) + 0.5) * step - D * 0.5
    local = np.stack(np.meshgrid(ux * 1.20, ux * 0.79 + 0.043), axis=2).reshape(-1, 2)
    rot = rotations(plan)
    pos = np.tile(plan[:, None, :3], (1, n * n, 1))
    pos[:, :, :2] += local @ rot.transpose(0, 2, 1)
    pos = pos.reshape(-1, 3)

    dst, aperture, direct, length, curvature = aim_points(len(pos), apertures=True)
    sunward = uniform(SOURCE - pos)
    normal = uniform(sunward + uniform(dst - pos))
    if mode == "flat":
        normal[:] = [0, 0, 1]
    if mode == "solo":
        normal[: -n * n] = [0, 0, 1]
    # Non-overlapping rectangular mirror cells in XY, oriented by changing the heights
    # at all four corners. The vertical walls below them scatter a small fraction of light.
    corners = (
        step
        * 0.467
        * np.array([1.2, 0.79])
        * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    )
    offsets = corners @ rot.transpose(0, 2, 1)
    vv = np.tile(pos[:, None, :], (1, 4, 1))
    vv[:, :, :2] += np.repeat(offsets, n * n, axis=0) * aperture[:, None, None]
    vv[:, :, 2] -= (
        np.sum(normal[:, None, :2] * (vv[:, :, :2] - pos[:, None, :2]), axis=2)
        / normal[:, 2, None]
    )
    bottom = np.repeat(plan[:, 2], n * n) - 0.00145 - RECESS
    print("worst clearance mm", np.min(vv[:, :, 2] - bottom[:, None]) * 1000)
    import curves

    return vv, bottom, curves.freeform(vv, direct, length, curvature)
