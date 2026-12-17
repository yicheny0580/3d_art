"""One smooth, slightly bowed metallic face for each independently aimed patch."""

import numpy as np
from scipy.ndimage import gaussian_filter as blur
from plan import WALL, SOURCE, uniform, BEND


def tilt(pts, p):
    # Use the local direction along the target ridge as brush direction.
    x = np.clip(np.rint(pts[:, 0] / 0.00328 + 384).astype(int), 0, p.shape[1] - 1)
    y = np.clip(
        np.rint(858 - (pts[:, 2] - 0.014) / 0.00287).astype(int), 0, p.shape[0] - 1
    )
    dz, dx = np.gradient(blur(p, 1.87), -0.00287, 0.00328)
    a = blur(dx * dx - dz * dz, 4.25)
    b = blur(2 * dx * dz, 4.25)
    phi = np.arctan2(b[y, x], a[y, x]) * 0.5
    rng = np.random.default_rng(517)
    arm = np.clip((1.04 - pts[:, 2]) / 0.38, 0, 1)
    sky = np.clip((pts[:, 2] - 1.27) / 0.10, 0, 1)
    phi = np.clip(phi, -1.45, 1.45) * (1.0 - 0.11 * sky - 0.08 * arm)
    phi += rng.normal(0, 0.068, len(x))
    length = (0.057 + 0.240 * arm + sky * 0.034) * np.exp(rng.normal(0, 0.23, len(x)))
    return np.stack((-np.sin(phi), np.cos(phi)), axis=1), length


def freeform(q, dir_xz, length, curve):
    # Differential of the wall intercept w.r.t. two axial surface slopes.
    center = q.mean(axis=1)
    A = q[:, 1] - q[:, 0]
    B = q[:, 3] - q[:, 0]
    n = uniform(np.cross(A, B))
    sun = uniform(SOURCE - center)
    dot = lambda a, b: np.sum(a * b, axis=1, keepdims=True)
    ray = 2 * dot(sun, n) * n - sun
    J = []
    for g in np.eye(3)[:2]:
        dn = -n[:, 2:3] * (g - n * dot(g, n))
        dr = 2 * (dot(sun, dn) * n + dot(sun, n) * dn)
        hit = (
            (WALL - center[:, 1:2])
            / ray[:, 1:2]
            * (dr - ray * (dr[:, 1:2] / ray[:, 1:2]))
        )
        J.append(hit[:, [0, 2]])
    v = np.linalg.solve(np.stack(J, axis=2), dir_xz[:, :, None])[:, :, 0]
    h = uniform(v)
    wide = (np.abs(dot(h, A[:, :2])) + np.abs(dot(h, B[:, :2])))[:, 0]
    k = -np.minimum(np.linalg.norm(v, axis=1) * np.abs(length), 0.31) / wide
    # Equal optical path from the source, via the surface, to its wall hit.
    # The second variation on the patch cancels geometric footprint blur.
    # Retain k along h to spread the concentrated light into a short line.
    t = (WALL - center[:, 1]) / ray[:, 1]
    eye = np.eye(3)[None]
    lift = np.tile(np.eye(3, 2), (len(q), 1, 1))
    lift[:, 2, :] = -n[:, :2] / n[:, 2:3]

    def hessian(d, distance):
        return (eye - d[:, :, None] * d[:, None, :]) / distance[:, None, None]

    H = hessian(sun, np.linalg.norm(SOURCE - center, axis=1)) + hessian(ray, t)
    H = lift.transpose(0, 2, 1) @ H @ lift / (sun[:, 2] + ray[:, 2])[:, None, None]
    # A smooth cubic bends the caustic slightly. The marginal rays of
    # each face spread out to either side of the focused core.
    z = center[:, 2] + t * ray[:, 2]
    sky = np.clip((z - 1.29) / 0.112, 0.0, 1.0)
    arm = np.clip((1.03 - z) / 0.32, 0.0, 1.0)
    rng = np.random.default_rng(1584)
    detail = rng.random(len(h)) < 0.54
    focus = np.where(detail, 1.04, 0.36) + rng.normal(0, 0.105, len(h))
    focus -= sky * 0.255
    strength = (1.32 + sky * 2.88 + arm * 1.2) * np.exp(rng.normal(0, 0.42, len(h)))
    arch = (
        rng.choice([-1.0, 1.0], len(h))
        * rng.uniform(0.30, 0.76, len(h))
        * (1.0 + 0.66 * arm)
    )
    hand = (1.0 - sky) * (1.0 - arm)
    focus = (1.0 - hand) * focus + hand * (0.72 + rng.normal(0.0, 0.27, len(h)))
    strength *= 1.0 - hand * 0.40
    arch *= 1.0 - hand * 0.60
    seam = length < 0
    focus[seam] = 1.12
    strength[seam] = 0.92 + hand[seam] * 0.11
    arch[seam] *= 0.25 + hand[seam] * 0.43
    gamma = k * arch / wide
    tangent = np.stack(J, axis=2)
    dx = np.linalg.norm(tangent @ h[:, :, None], axis=1).ravel() * k * BEND
    transverse = np.stack([-h[:, 1], h[:, 0]], axis=1)
    dy = (tangent @ transverse[:, :, None])[:, :, 0]
    dperp = dy[:, 1] * dir_xz[:, 0] - dy[:, 0] * dir_xz[:, 1]
    turn = np.clip(
        curve * dx * dx / dperp, -1.45 * np.abs(k) / wide, 1.45 * np.abs(k) / wide
    )
    gamma = np.where(curve != 0.0, 0.67 * turn + 0.14 * gamma, gamma)
    roll = (
        rng.choice([-1.0, 1.0], len(h))
        * (H[:, 0, 0] + H[:, 1, 1])
        * rng.uniform(0.35, 1.35, len(h))
        / wide
    )
    roll[seam] *= 0.22 + hand[seam] * 0.28
    delta = (
        -strength
        * 0.5
        * (H[:, 0, 0] + H[:, 1, 1])
        / (0.25 * (np.sum(A[:, :2] ** 2, axis=1) + np.sum(B[:, :2] ** 2, axis=1)))
    )
    polish = np.where(seam, 0.56 + 0.29 * hand, 1.38 + 1.88 * hand + 0.46 * sky)
    H *= focus[:, None, None]
    return np.column_stack(
        (h, k, H[:, 0, 0], H[:, 0, 1], H[:, 1, 1], gamma, delta, roll, polish)
    )


def sag(x, y, hx, hy, k, xx, xy, yy, gamma, delta, roll):
    # Shared expression for the Blender mesh, visibility mesh and light tracer.
    u = hx * x + hy * y
    v = hx * y - hy * x
    ap = u * u + 0.39 * v * v
    height = (
        0.5 * (k * u * u + xx * x * x + 2 * xy * x * y + yy * y * y + gamma * u * u * v)
        + 0.25 * delta * (ap * ap + v**4)
        + roll * v**3 / 6.0
    )
    gu = k * u + gamma * u * v + delta * ap * u
    gv = 0.5 * gamma * u * u + delta * (0.39 * ap + v * v) * v + 0.5 * roll * v * v
    gx = gu * hx - gv * hy + xx * x + xy * y
    gy = gu * hy + gv * hx + yy * y + xy * x
    return height, gx, gy


def geometry(q, z, bow, steps):
    # Triangulate the smooth patches for intersection / occlusion only.
    # All facets are continuous; the analytic surface is sampled in irradiance.py.
    p = q.mean(axis=1)
    u = q[:, 1] - q[:, 0]
    v = q[:, 3] - q[:, 0]
    t = np.linspace(-0.5, 0.5, steps + 1)
    P = (
        p[:, None, None, :]
        + t[None, None, :, None] * u[:, None, None, :]
        + t[None, :, None, None] * v[:, None, None, :]
    )
    delta = (P - p[:, None, None, :])[:, :, :, :2]
    P[:, :, :, 2] += sag(
        delta[:, :, :, 0], delta[:, :, :, 1], *[f[:, None, None] for f in bow[:, :-1].T]
    )[0]
    assert np.all(P[:, :, :, 2] > z[:, None, None])
    i = np.arange(P.size // 3, dtype=np.int32).reshape(P.shape[:-1])
    a, b, c, d = i[:, :-1, :-1], i[:, :-1, 1:], i[:, 1:, 1:], i[:, 1:, :-1]
    top = np.stack([a, b, c, a, c, d], axis=3).reshape(-1, 3)
    r = np.concatenate(
        [i[:, 0, :-1], i[:, :-1, -1], i[:, -1, :0:-1], i[:, :0:-1, 0]], axis=1
    )
    s = np.roll(r, -1, axis=1)
    foot = P.reshape(-1, 3)[r].copy()
    foot[:, :, 2] = z[:, None]
    base = (
        np.arange(foot.size // 3, dtype=np.int32).reshape(foot.shape[:2]) + P.size // 3
    )
    other = np.roll(base, -1, axis=1)
    sides = np.stack([r, base, other, r, other, s], axis=2).reshape(-1, 3)
    return (
        np.concatenate((P.reshape(-1, 3), foot.reshape(-1, 3))).astype("f"),
        top,
        sides,
    )
