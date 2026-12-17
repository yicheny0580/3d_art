"""Forward spectral photon pass. No board.exr or return.exr is read."""

import argparse
import time

from optics import (
    BANDS,
    BOARD,
    CACHE,
    EPS,
    GLASS,
    INSIDE,
    PLASTER,
    SUN_DIR,
    UV_MAX,
    UV_MIN,
    WALL,
    WATER,
    F,
    Geometry,
    P,
    U,
    bend,
    config,
    dr,
    index,
    mats,
    mi,
    np,
    polarized_bend,
    read,
    rng,
    sunlight,
)

N = 1024
SIDE = 0.32
DX, DY = 0.086, 0.16


def centre():
    ob = next(ob for ob in config['objects'] if ob['name'].startswith('Mould-blown'))
    f = read('triangles')[ob['start'] : ob['start'] + ob['count']]
    a = read('vertices')[f.ravel()]
    return P(((a.min(axis=0) + a.max(axis=0)) * 0.5).tolist())


@dr.syntax
def trace(geo, eta, origin, buffer, seed, control):
    state, u = rng(seed)
    state, v = rng(state)
    state, s = rng(state)
    state, t = rng(state)
    band = seed % BANDS
    wavelength = 1000.0 * dr.rsqrt(UV_MIN + F(band) * ((UV_MAX - UV_MIN) / (BANDS - 1)))
    d = -sunlight(s, t)
    frame = mi.Frame3f(-SUN_DIR)
    o = origin + frame.s * ((u - 0.5) * DX) + frame.t * ((v - 0.5) * DY) - d * 3.1
    active = dr.full(mi.Bool, True, dr.width(u))
    power = dr.full(F, 1.0, dr.width(u))
    depth = U(0)
    axis = mi.mueller.stokes_basis(d)
    stokes = mi.Vector4f(1.0, 0.0, 0.0, 0.0)
    while dr.hint(active & (depth < 20), mode='symbolic'):
        valid, mid, p, n, controls, _ = geo.hit(o, d, active)
        glass = (mid == GLASS) | (mid == INSIDE) | (mid == WATER)
        board = mid == BOARD
        receiver = (board | (mid == WALL) | (mid == PLASTER)) & valid & (depth > 0)
        x = (p.x + 0.14) * (N / SIDE)
        y = dr.select(board, p.y + 0.18, p.z) * (N / SIDE)
        inside = (x >= 0.0) & (x < N) & (y >= 0.0) & (y < N)
        ix = (2 * band + U(board)) * (N * N) + U(y) * N + U(x)
        # Photons are counted per projected pixel. Convert to surface area.
        cosine = dr.abs(dr.select(board, n.z, n.y))
        dr.scatter_reduce(dr.ReduceOp.Add, buffer, power * cosine, ix, receiver & inside)
        active = valid & glass
        state, u = rng(state)
        state, v = rng(state)
        state, q = rng(state)
        slope = mi.warp.square_to_std_normal(mi.Point2f(u, v))
        micro = mi.Frame3f(n)
        wobble = dr.minimum(0.06, dr.square(controls.x)) * 0.707
        normal = dr.normalize(n + (micro.s * slope.x + micro.t * slope.y) * wobble)
        ior = dr.gather(F, eta, mid, active)
        if dr.hint(control != 'fixed', mode='scalar'):
            ior = index(mid, ior, wavelength)
        if dr.hint(control == 'plain', mode='scalar'):
            d, reflected = bend(d, normal, ior, q)
        else:
            d, reflected, axis, stokes = polarized_bend(d, normal, ior, q, axis, stokes)
        # Weak selective absorption per crossing, plus scuffs on the outside.
        tint = 1.0 - 0.021 * dr.square((wavelength - 530.0) / 162.0)
        power *= dr.select(reflected, 1.0, tint) * (1.0 - dr.minimum(controls.y, 0.9))
        o = p + d * EPS
        depth += 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--millions', type=int, default=300)
    parser.add_argument(
        '--control', choices=['plain', 'fixed'], help='No polarization, or no dispersion'
    )
    args = parser.parse_args()
    if not 1 <= args.millions <= 4294:
        parser.error('Choose 1 to 4294 million paths')
    from scipy.ndimage import gaussian_filter

    geo = Geometry(forward=True)
    eta = F([m['eta'] for m in mats])
    origin = centre()
    buf = dr.zeros(F, 2 * BANDS * N * N)
    batch = 1_000_000
    start = time.perf_counter()
    for i in range(args.millions):
        seed = dr.arange(U, batch) + dr.opaque(U, i * batch + 743570)
        trace(geo, eta, origin, buf, seed, args.control)
        dr.eval(buf)
        if i % 10 == 0:
            dr.sync_thread()
            print(f'{i + 1} M photons in {time.perf_counter() - start:.2f}s')
    a = buf.numpy().reshape(BANDS, 2, N, N)
    a *= DX * DY / (SIDE / N) ** 2 * BANDS / (batch * args.millions)
    a = gaussian_filter(a, (0, 0, 1.33, 1.33))
    print('Peak, integrated area', a.max(axis=(2, 3)), a.sum(axis=(2, 3)) * (SIDE / N) ** 2)
    if args.control:
        np.save(CACHE / f'flux-{args.control}.npy', a)
        if (CACHE / 'flux.npy').exists():
            base = read('flux')
            for i, plane in enumerate(('wall', 'board')):
                b = base[:, i].astype('d')
                c = a[:, i].astype('d')
                print(
                    plane,
                    f'integral change {100 * (b.sum() / c.sum() - 1):+.5f}%, '
                    f'relative L1 {100 * np.abs(b - c).sum() / c.sum():.5f}%',
                )
    else:
        np.save(CACHE / 'flux.npy', a)
        # A diagnostic in wall coordinates, before pigment and depth of field.
        # Long, middle and short wavelength samples occupy R, G and B.
        bands = np.ascontiguousarray(a[[0, 2, 4], 0, 511::-1, 90:910].transpose(1, 2, 0))
        mi.Bitmap(1.0 - np.exp(-0.8 * bands)).convert(
            mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.UInt8, True
        ).write(str(CACHE / 'Caustics.png'))
        (CACHE / 'photons.txt').write_text(str(args.millions * batch))


if __name__ == '__main__':
    main()
