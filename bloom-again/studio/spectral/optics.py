"""Shared geometry and dielectric optics for both directions of transport, in metres."""

import json
import math
import os
import time
from pathlib import Path

import drjit as dr
import numpy as np

import mitsuba as mi

mi.set_variant(os.environ.get('MI_VARIANT', 'metal_ad_spectral'))
assert mi.is_spectral
F, U, V, P, S = mi.Float, mi.UInt32, mi.Vector3f, mi.Point3f, mi.Spectrum
ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get('BLOOM_MITSUBA_CACHE', ROOT / 'build' / 'mitsuba'))
config = json.loads((CACHE / 'scene.json').read_text())
mats = config['materials']


def matid(prefix):
    matches = [i for i, m in enumerate(mats) if m['name'].startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(prefix)
    return matches[0]


WALL, PLASTER, BOARD = map(matid, ('Limewash', 'Old lime', 'Old sill'))
GLASS, INSIDE, WATER = map(matid, ('Pressed', 'Buried', 'Spring water'))
PANE, RAIN, AIR = map(matid, ('Old drawn', 'Rain ', 'Trapped air'))
OLD, NEW, FALLEN = map(matid, ('Sulphur', 'New rays', 'Tangerine'))
SUN = next(l for l in config['lights'] if l['type'] == 'SUN')
SUN_DIR = dr.normalize(V(np.array(SUN['matrix'])[:3, 2].tolist()))
CONE = math.cos(0.5 * SUN['angle'])
EPS = 1.7e-6
# The knots are equally spaced in 1/lambda^2 (the dispersion term).
BANDS = 5
UV_MIN, UV_MAX = 1e6 / 690**2, 1e6 / 430**2


def read(name):
    return np.load(CACHE / (name + '.npy'), mmap_mode='r')


def mesh(vertices, faces):
    m = mi.Mesh('Bloom', len(vertices), len(faces))
    params = mi.traverse(m)
    params['vertex_positions'] = F(vertices.ravel())
    params['faces'] = U(faces.ravel().astype('u4', copy=False))
    params.update()
    return mi.load_dict({'type': 'scene', 'set': m})


class Geometry:
    def __init__(self, forward=False):
        now = time.perf_counter()
        triangles = read('triangles')
        vertices = read('vertices')
        material = read('material').ravel()
        # Same light-path visibility as the original. Window glass transmits
        # shadow rays, the cup does not. Keep all three off-camera flags.
        casts = np.array(
            [
                not m['emission'] and (not m['eta'] or i in (GLASS, INSIDE, WATER))
                for i, m in enumerate(mats)
            ]
            + [True]
        )
        blocked = casts[material]
        self.shadow = mesh(vertices, triangles[blocked])
        if forward:
            self.scene = self.shadow
            triangles, material = triangles[blocked], material[blocked]
        else:
            self.scene = mesh(vertices, triangles[material >= 0])
            triangles, material = triangles[material >= 0], material[material >= 0]
        self.faces = U(triangles.ravel().astype('u4', copy=False))
        self.ids = U(np.where(material < 0, len(mats), material).astype('u4'))
        self.norm = F(read('normals').ravel())
        self.surface = F(read('surface').ravel())
        dr.eval(self.faces, self.ids, self.norm, self.surface)
        print(
            mi.variant(),
            len(triangles),
            'triangles, acceleration ready in %.2fs' % (time.perf_counter() - now),
        )

    def hit(self, o, d, active):
        hit = self.scene.ray_intersect_preliminary(mi.Ray3f(o, d), active=active)
        valid = active & hit.is_valid()
        f = hit.prim_index
        mid = dr.gather(U, self.ids, f, valid)
        ids = dr.gather(mi.Vector3u, self.faces, f, valid)
        u, v = hit.prim_uv

        def interpolate(data):
            a = dr.gather(V, data, ids.x, valid)
            b = dr.gather(V, data, ids.y, valid)
            c = dr.gather(V, data, ids.z, valid)
            return a + (b - a) * u + (c - a) * v

        n = dr.normalize(interpolate(self.norm))
        p = o + dr.select(valid, hit.t, 0.0) * d
        return valid, mid, p, n, interpolate(self.surface), interpolate


def index(mid, eta, wavelength):
    """Two-term Cauchy estimates. Anchor the d line to the scene's own indices."""
    q = 1e6 / dr.square(wavelength) - 1e6 / 587.56**2
    glass = 1.516 + 0.00420 * q
    water = 1.333 + 0.00305 * q
    return dr.select(
        mid == INSIDE,
        glass / water,
        dr.select(mid == AIR, dr.rcp(water), eta + dr.select(eta > 1.45, 0.00420, 0.00305) * q),
    )


def bend(d, n, ior, u):
    f, ct, _, inv = mi.fresnel(-dr.dot(d, n), ior)
    reflected = u < f
    return dr.normalize(
        dr.select(reflected, mi.reflect(-d, n), mi.refract(-d, n, ct, inv))
    ), reflected


def sunlight(u, v):
    return mi.Frame3f(SUN_DIR).to_world(mi.warp.square_to_uniform_cone(mi.Point2f(u, v), CONE))


def rng(state):
    # 32-bit PCG permutation. State is per path, including on Metal.
    state = state * 747796405 + 2891336453
    word = ((state >> ((state >> 28) + 4)) ^ state) * 277803737
    word = (word >> 22) ^ word
    return state, F(word >> 8) * (1.0 / 16777216.0)


def polarized_bend(d, n, ior, u, axis, stokes):
    """Propagate normalized Stokes parameters through a reciprocal dielectric.

    The next reference direction is transverse to the plane of incidence.
    Sample the Fresnel branch by its actual intensity for the incident state.
    """
    c = -dr.dot(d, n)
    _, ct, _, inv = mi.fresnel(c, ior)
    s = dr.cross(n, d)
    s = dr.select(dr.squared_norm(s) > 1e-14, dr.normalize(s), axis)
    local = mi.mueller.rotate_stokes_basis(d, axis, s) @ stokes
    r = mi.mueller.specular_reflection(c, mi.Complex2f(ior, 0.0)) @ local
    t = mi.mueller.specular_transmission(c, ior) @ local
    refl = u < r[0]
    next_state = dr.select(refl, r, t)
    norm = dr.maximum(next_state[0], 1e-9)
    direction = dr.select(refl, mi.reflect(-d, n), mi.refract(-d, n, ct, inv))
    return dr.normalize(direction), refl, s, mi.Vector4f(next_state / norm)
