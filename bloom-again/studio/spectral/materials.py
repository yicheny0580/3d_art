"""Illuminant spectra, measured Cosmos reflectance and direct light sampling."""

import csv
import hashlib
import math
import zipfile

from optics import (
    BANDS,
    BOARD,
    EPS,
    FALLEN,
    NEW,
    OLD,
    PLASTER,
    ROOT,
    SUN,
    UV_MAX,
    UV_MIN,
    WALL,
    F,
    P,
    S,
    U,
    V,
    config,
    dr,
    mats,
    mi,
    np,
    read,
)

PI = math.pi


def coefficients(rgb):
    return V(mi.srgb_model_fetch(mi.ScalarColor3f(rgb)))


def spectral_table():
    # Mitsuba converts a linear bitmap to RGB2Spec coefficients on import.
    # Pack it in rows to batch the conversion of ~8M vertex samples.
    base = read('base')
    surface = read('surface').copy()
    colors = np.clip(base, 0.0, 1.0)
    labels = read('material').ravel()
    faces = read('triangles')
    emit = np.asarray([m['emission'] for m in mats] + [False])
    lit = faces[emit[labels]].ravel()
    scale = np.maximum(0.001, 2 * base[lit].max(axis=1))
    surface[lit, 2] = scale
    colors[lit] = base[lit] / scale[:, None]
    pigments = faces[np.isin(labels, [NEW, OLD, FALLEN])].ravel()
    data = np.zeros((math.ceil(len(base) / 4096) * 4096, 3), 'f')
    data[: len(base)] = colors
    texture = mi.load_dict({'type': 'bitmap', 'bitmap': mi.Bitmap(data.reshape(-1, 4096, 3))})
    params = mi.traverse(texture)['data'].numpy().reshape(-1, 3).copy()
    params[pigments] = base[pigments]
    return F(params.ravel()), F(surface.ravel())


def measured():
    src = ROOT / 'build' / 'mitsuba' / 'spectra.zip'
    if hashlib.md5(src.read_bytes()).hexdigest() != '43e5506ec496fad30666196d6ca7ae8a':
        raise ValueError('Wrong Figshare file. See README.')
    with zipfile.ZipFile(src) as z:
        key = next(
            k
            for k in z.namelist()
            if k.endswith('/Petals_orange_smoothed_0_04.csv') and not k.startswith('__')
        )
        table = {
            int(row['wl']): float(row['Cosmos_sulphureus']) / 100
            for row in csv.DictReader(z.read(key).decode().splitlines())
        }
    return F([table[i] for i in range(360, 701)])


def lookup(table, wavelength):
    x = dr.clip(wavelength - 360.0, 0.0, 339.999)
    i = U(x)
    return dr.lerp(dr.gather(F, table, i), dr.gather(F, table, i + 1), x - F(i))


def tissue(table, wl, base, thickness, young):
    # Preserve the two heads' different pigment load and the veining from
    # the original UV graphs. The unshifted edge corresponds to g/r=0.278.
    ratio = base.y / dr.maximum(0.003, base.x)
    shift = dr.clip(30.0 * dr.log(dr.maximum(0.025, ratio) / 0.278018), -41.0, 36.0)
    curve = S([lookup(table, w + shift) for w in wl])
    albedo = curve * dr.clip(base.x * dr.select(young, 1.26, 1.42), 0.0, 0.91)
    # Thin-slab approximation. Transmission is an estimate, not measured.
    mfp = 0.052 + 0.112 * dr.clip((wl - 488.0) / 127.0, 0.0, 1.0)
    back = dr.exp(-thickness / mfp)
    return albedo * (1.0 - 0.40 * back), albedo * back


def d65(wl):
    return S([mi.cie_d65(w) for w in wl])


def fresnel_lobe(n, v, l, rough, f0):
    # Isotropic GGX with height-correlated masking and Schlick Fresnel.
    h = dr.normalize(l + v)
    vh = dr.maximum(0.0, dr.dot(v, h))
    nv = dr.maximum(0.002, dr.dot(n, v))
    nl = dr.maximum(0.0, dr.dot(n, l))
    nh = dr.maximum(0.0, dr.dot(n, h))
    a2 = dr.maximum(0.0005, dr.square(dr.square(rough)))
    D = a2 / dr.square(1.0 + dr.square(nh) * (a2 - 1.0))
    v1 = nl * dr.sqrt(nv * nv * (1.0 - a2) + a2)
    v2 = nv * dr.sqrt(nl * nl * (1.0 - a2) + a2)
    return dr.minimum(6.0, 0.5 * D * nl / (v1 + v2 + 1e-7)) * (f0 + (1.0 - f0) * (1.0 - vh) ** 5)


class Lights:
    def __init__(self):
        self.sheet = coefficients([c * c for c in (0.928, 0.953, 0.944)])
        self.world = coefficients(config['world'])
        self.solar = coefficients(SUN['color'])
        self.lamps = [l for l in config['lights'] if l['type'] == 'AREA']
        # Approximate solid-angle importance at the stem. Include a minimum
        # probability for the slender softboxes reflected by the cup.
        rows = []
        importance = []
        for l in self.lamps:
            m = np.array(l['matrix'])[:3, :]
            a, b = l['size']
            c = m[:, 3]
            intensity = l['power'] * 0.28
            rows.append(
                [
                    c,
                    m[:, 0] * a,
                    m[:, 1] * b,
                    m[:, 2],
                    np.array(mi.srgb_model_fetch(mi.ScalarColor3f(l['color']))),
                    [intensity, a * b, float(l['glossy'])],
                ]
            )
            r2 = np.sum((c - [0.0, 0.0, 0.16]) ** 2)
            importance.append(l['power'] / (r2 + 0.11 * (a * a + b * b)) ** 0.86)
        prob = np.array(importance) / sum(importance)
        self.cdf = np.cumsum(prob)[:-1].tolist()
        self.lamp_data = F(np.asarray(rows, dtype='f').ravel())
        self.pdf = F(prob.astype('f'))
        self.flux = mi.Texture3f(
            mi.TensorXf(np.ascontiguousarray(read('flux').transpose(0, 2, 3, 1)))
        )

    def area(self, p, u, v, w, wl):
        i = U(0)
        for threshold in self.cdf:
            i += U(u > threshold)
        c, x, y, n, coef, scale = [dr.gather(V, self.lamp_data, i * 6 + k) for k in range(6)]
        delta = (c - p) + (v - 0.5) * x + (w - 0.5) * y
        r2 = dr.maximum(dr.squared_norm(delta), 0.00001)
        l = delta * dr.rsqrt(r2)
        factor = dr.maximum(0.0, dr.dot(l, n)) * scale.x / (r2 * dr.gather(F, self.pdf, i))
        return l, dr.sqrt(r2), mi.srgb_model_eval(coef, wl) * factor

    def glint(self, o, d, distance, wl, active, reflected):
        # Area emitters are invisible to the camera and do not obscure one another.
        result = S(0.0)
        for l in self.lamps:
            if not l['glossy']:
                continue
            m = np.array(l['matrix'])[:3, :]
            x, y, n, c = [V(col.tolist()) for col in m.T]
            a, b = l['size']
            cdir = -dr.dot(d, n)
            t = -dr.dot(c - o, n) / dr.minimum(cdir, -1e-7)
            q = o - c + t * d
            hit = (
                active
                & (cdir < 0.0)
                & (t > EPS)
                & (t < distance)
                & (dr.abs(dr.dot(x, q)) < a * 0.5)
                & (dr.abs(dr.dot(y, q)) < b * 0.5)
            )
            if not l['transmission']:
                hit &= reflected
            spectrum = mi.srgb_model_eval(coefficients(l['color']), wl)
            result += dr.select(hit, spectrum * (l['power'] / (PI * a * b)), 0.0)
        return result

    def caustic(self, p, mid, wl, active):
        board = mid == BOARD
        use = active & (board | (mid == WALL) | (mid == PLASTER))
        x = (p.x + 0.14) / 0.32
        y = dr.select(board, p.y + 0.18, p.z) / 0.32
        use &= (x >= 0.0) & (x < 1.0) & (y >= 0.0) & (y < 1.0)

        def band(w):
            k = dr.clip((1e6 / (w * w) - UV_MIN) / (UV_MAX - UV_MIN), 0.0, 1.0)
            q = (k * (BANDS - 1) + 0.5) / BANDS
            a, b = self.flux.eval(P(x, y, q), use)
            return dr.select(use, dr.select(board, b, a), 0.0)

        return S([band(w) for w in wl])
