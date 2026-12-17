"""Check the geometry and bound the footprint of the stop for a 2 mm radius source."""

import plan
import optics, json
import numpy as np

with np.load(plan.ROOT / "stage.npz") as stage:
    P = stage["anchors"].astype(np.float64)
    flag = stage["Eclipse"].reshape(-1, 3).astype(np.float64)
assert np.allclose(P, plan.placement(), atol=1.0e-6, rtol=0.0)
assert (
    np.max(
        np.abs(
            flag.min(axis=0)
            + np.array([0.024, 0.024, 0.00012])
            - (flag.max(axis=0) - [0.024, 0.024, 0.00012])
        )
    )
    < 1.0e-6
)
L = plan.SOURCE


def rect(p):
    x, y, z, yaw, w = p
    return np.array(
        [[-w / 2, -0.0672], [w / 2, -0.0672], [w / 2, 0.0745], [-w / 2, 0.0745]]
    ) @ plan.rotations(p[None, :])[0].T + [x, y]


def collide(p, q):
    a = rect(p)
    b = rect(q)
    axes = np.vstack((plan.rotations(p[None, :])[0].T, plan.rotations(q[None, :])[0].T))
    return not (
        np.any(np.max(a @ axes.T, axis=0) < np.min(b @ axes.T, axis=0))
        or np.any(np.min(a @ axes.T, axis=0) > np.max(b @ axes.T, axis=0))
    )


def testflag(r):
    center = (flag.max(axis=0) + flag.min(axis=0)) * 0.5
    blocks = []
    mixed = []
    for i, q in enumerate(P):
        a = rect(q)
        # The vertices of an enclosing rectangular box, and both faces of the
        # flag. Expand each projection by a conservative bound on source size.
        projected = np.vstack(
            [
                L[:2] + (a - L[:2]) * ((L[2] - flag_z) / (L[2] - h))
                for h in [0, 0.068]
                for flag_z in (flag[:, 2].min(), flag[:, 2].max())
            ]
        )
        lo = np.min(projected, axis=0) - center[:2] - r * 0.79
        hi = np.max(projected, axis=0) - center[:2] + r * 0.79
        if np.all(lo > -(0.024)) and np.all(hi < 0.024):
            blocks.append(i)
        elif not (np.any(lo > 0.024) or np.any(hi < -(0.024))):
            mixed.append(i)
    print("Fully covered (zero-based):", blocks, "partial or inconclusive:", mixed)
    assert blocks == [43] and not mixed


if __name__ == "__main__":
    conflicts = [
        (i, j) for i, q in enumerate(P) for j, p in enumerate(P[:i]) if collide(p, q)
    ]
    print("Overlapping bounds:", conflicts)
    assert not conflicts
    testflag(optics.SOURCE_RADIUS)
    spec = json.loads((plan.ROOT / "construction.json").read_text())
    assert spec["names"][-1] == "梁"
    far, near = optics.distances(spec)
    assert abs(far - 4.59015) < 0.00001 and abs(near - 3.05694) < 0.00001
    print("Far and near focus distances (m):", far, near)
    # Derive normals anew from the fabricated vertices, not their design values.
    n = plan.N
    with np.load(plan.ROOT / "panels.npz") as panel:
        vv = panel["corners"]
        assert len(vv) == len(P) * n * n
        assert len(panel["verts"]) == len(P)
        assert panel["verts"][:, :, 2].max() < 0.068
        assert np.max(np.abs(panel["verts"][:, :, 0])) <= 0.04740
        assert np.min(panel["verts"][:, :, 1]) > 0.010
        assert np.max(panel["verts"][:, :, 1]) < 0.0745
        assert (
            np.min(panel["verts"][:, :, 2] - panel["seat"][:: n * n, None]) >= -1.0e-7
        )
        from curves import geometry

        surface, top, edges = geometry(vv, panel["seat"], panel["params"], 12)
        assert np.all(np.isfinite(surface))
        print(
            "6x6 panel geometry checked. Height range (mm):",
            surface[:, 2].min() * 1000,
            surface[:, 2].max() * 1000,
        )
    pos = vv.mean(axis=1)
    N = plan.uniform(np.cross(vv[:, 1] - vv[:, 0], vv[:, 3] - vv[:, 0]))
    src = plan.uniform(L - pos)
    ray = 2 * (N * src).sum(axis=1, keepdims=True) * N - src
    assert np.all(ray[:, 1] > 0)
    dist = (plan.WALL - pos[:, 1]) / ray[:, 1]
    error = np.linalg.norm(
        pos + ray * dist[:, None] - plan.aim_points(len(pos)), axis=1
    )
    print(
        "Unobstructed central-ray test, curved face count:",
        len(vv),
        "max. numerical error (metres):",
        error.max(),
    )
    assert error.max() < 1e-7

    # Compare analytic slopes against finite differences at interior points.
    from curves import sag

    with np.load(plan.ROOT / "panels.npz") as panels:
        bow = panels["params"]
        assert np.all(np.isfinite(bow))
        assert np.all(bow[:, -1] > 0)
        rng = np.random.default_rng(77)
        offsets = vv - pos[:, None, :]
        dev = np.einsum("ijk,ij->ik", offsets, rng.dirichlet(np.ones(4), size=len(vv)))
        dx, dy = dev[:, :2].T
        coeff = bow[:, :-1].T
        _, gx, gy = sag(dx, dy, *coeff)
        dt = 2e-8
        gxa = (sag(dx + dt, dy, *coeff)[0] - sag(dx - dt, dy, *coeff)[0]) / (2 * dt)
        gya = (sag(dx, dy + dt, *coeff)[0] - sag(dx, dy - dt, *coeff)[0]) / (2 * dt)
        assert max(np.max(abs(gx - gxa)), np.max(abs(gy - gya))) < 1e-7

    # Confirm that no component intrudes into the focus transition.
    cam = np.array(spec["camera"])
    axis = plan.uniform(np.array(spec["target"]) - cam)
    up = np.cross(np.array([1.0, 0.0, 0.0]), axis)
    with np.load(plan.ROOT / "stage.npz") as st:
        parts = [
            st[name].reshape(-1, 3)
            for name in (
                "Optical crystal",
                "Satin inscription",
                "Diamond cut",
                "Reflector seat",
                "Polished heel",
                "Anodized edge",
            )
        ]
    xyz = np.vstack([*parts, surface]) - cam
    distance = xyz @ axis
    y = 0.5 - 0.5 * (xyz @ up) / distance / np.tan(np.deg2rad(spec["fov"] / 2)) * 0.75
    top_row = 4096 * y.min()
    gap = top_row - int(4096 * optics.Y1)
    coc = (
        3072
        * 0.5
        / np.tan(np.deg2rad(spec["fov"] / 2))
        * optics.PUPIL
        * np.abs(1.0 / distance - 1.0 / near).max()
    )
    print(
        "Focus transition clearance (px)",
        gap,
        "maximum near-frame defocus radius on units (px)",
        coc,
    )
    assert gap > coc + 3
