"""Starting surfaces for a single opening sulphur cosmos, measured in cm.
Local Z follows the shoot. Each row runs from left to right across a blade.
The primary form is set here. Irregular folds and turned edges are sculpted
in the factory viewport by carve.py before the two epidermal skins are built.
"""

from math import pi, tau

import numpy as np


def grid(n, m):
    return np.meshgrid(np.linspace(0.0, 1.0, n), np.linspace(-1.0, 1.0, m), indexing='ij')


def cylinder(r, a, z):
    return np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), axis=-1)


def curve(t, values):
    # Piecewise cubic, continuous through each knot
    y = np.array(values, dtype='d')
    v = np.r_[y[0], y, y[-1]]
    k = np.clip(t, 0, 1) * (len(y) - 1)
    j = np.minimum(k.astype(int), len(y) - 2)
    a, b, c, d = v[j], v[j + 1], v[j + 2], v[j + 3]
    f = k - j
    return b + 0.5 * f * ((c - a) + f * ((2 * a - 5 * b + 4 * c - d) + f * (3 * b - a - 3 * c + d)))


def neck():
    t, u = grid(65, 145)
    z = curve(t, [-0.32, -0.218, -0.142, -0.087, -0.038, 0.019, 0.103, 0.194, 0.276, 0.324, 0.344])
    r = curve(t, [0.082, 0.088, 0.104, 0.129, 0.18, 0.229, 0.269, 0.298, 0.304, 0.291, 0.261])
    a = -0.5 * pi - pi * u
    wave = 8 * (a - 0.058 + 0.072 * (t - 0.31)) + 0.132 * np.sin(3 * a)
    r += (
        0.0081 * np.cos(wave) * (0.43 + np.sin(t * pi) ** 2)
        + 0.004 * np.cos(3 * a + 3 * t)
        + 0.0028 * np.sin(2 * wave + 1.0)
    )
    z = z + 0.015 * np.sin(t * pi) ** 2 * np.sin(8 * a - 0.12)
    return cylinder(r, a, z)


def outer(i):
    # Narrow, keeled phyllaries. The reflected tips are under 7 mm from their bases.
    t, u = grid(61, 39)
    a0 = i * tau / 8 + [0.015, 0.062, 0.032, -0.018, 0.044, -0.087, 0.036, 0.044][i]
    reach = [0.502, 0.52, 0.461, 0.555, 0.51, 0.47, 0.519, 0.481][i]
    rise = [0.22, 0.136, 0.30, 0.06, 0.194, 0.28, 0.178, 0.223][i]
    turn = [0.21, -0.133, 0.132, -0.16, 0.203, -0.16, 0.047, -0.064][i]
    # The keel lines up with one of the eight ribs of the neck.
    r = 0.119 + reach * (t + 0.265 * np.sin(t * pi))
    z = -0.086 + 0.317 * t + 0.121 * np.sin(pi * t * 0.823) + (rise - 0.293) * t**2.5
    width = (
        (0.033 + 0.074 * np.sin(t * pi) ** 0.85)
        * (1.0 - 0.82 * t**2.3)
        * (0.93 + 0.108 * np.cos(i * 1.37))
    )
    keel = (0.019 * np.exp(-u * u * 8.4) - 0.024 * u * u + 0.009 * u * np.sin(t * 6.4 + i)) * np.sin(
        t * pi
    )
    r = r + keel * (1.0 - t * 0.85)
    z = z - keel * (0.6 + 0.65 * t) + u * width * (0.113 * np.sin(i * 1.33) + turn * 1.36 * t)
    if i != 3:
        width *= 1.0 + 0.026 * np.sin(t * 31.4 + i + 2.75 * u) * u * u
    r += 0.07 * t**2.63 + 0.013 * u * np.sin(t * pi * 1.7 + i) * np.sin(pi * t)
    a = a0 + turn * t * t - u * width / r
    return cylinder(r, a, z)


def inner(i):
    # Pale, membranous and partially clasping the base of the ray.
    t, u = grid(69, 53)
    base = 0.49 * tau / 8 + i * tau / 8 + [0.021, -0.009, 0, 0.02, -0.02, 0.037, 0.012, -0.018][i]
    h = [0.759, 0.681, 0.754, 0.69, 0.659, 0.803, 0.685, 0.74][i]
    separate = [0.082, 0.013, 0.063, 0.104, 0.082, 0.112, 0.059, 0.086][i]
    r = 0.204 + 0.312 * np.sin(1.657 * t) + separate * t**3
    r += 0.029 * np.sin(2.8 * t + 0.9 * i) * t + 0.012 * np.sin(4 * u + 0.63 * i) * np.sin(t * pi)
    width = 0.049 + 0.095 * np.sin(pi * t * 0.924) ** 0.86
    side = width * (1.0 - 0.969 * t**3.62)
    # Only the exposed portion has a frayed, slightly curled membrane.
    side *= (
        1.0 + (0.021 * np.sin(18 * t + 2.7 * u + i) + 0.014 * np.sin(35 * t - 5 * u + 3.15 * i)) * u**4
    )
    a = base - u * side / r + 0.086 * np.cos(i * 2.387) * t**1.8
    r += np.sin(t * pi) * (0.022 * np.exp(-u * u * 14) - 0.037 * u**2) + 0.018 * u * t * np.sin(
        i * 2.48 + t * 2
    ) * (1.0 - 0.94 * t**5)
    z = (
        0.013
        + h * t
        + (0.034 * t * u * np.sin(i + t * 3) - 0.018 * u**2 * t - 0.007 * np.sin(13 * u + i) * t**4)
        * (1.0 - 0.987 * t**4)
    )
    return cylinder(r, a, z)


def ligule(i):
    # Cupped rather than flat. Alternate rays emerge at slightly different radii.
    t, u = grid(93, 81)
    a0 = i * tau / 8 + [0.024, -0.004, 0.024, 0.011, -0.01, 0.028, -0.021, -0.015][i]
    phase = i * 2.39996
    height = [1.647, 1.735, 1.89, 1.647, 1.777, 1.51, 1.72, 1.909][i]
    opening = [1.174, 0.715, 0.964, 1.28, 0.936, 1.426, 0.987, 0.834][i]
    twist = [-0.105, 0.052, 0.011, -0.065, 0.062, 0.034, -0.059, 0.061][i]
    # Shallow, blunt teeth on an obovate ray. Features follow the material.
    f = u + 0.037 * np.sin(phase + u * 3)
    dent = (
        0.044 * u**6
        + 0.036 * np.exp(-(((f - 0.333) * 6.4) ** 2))
        + 0.041 * np.exp(-(((f + 0.39) * 6.8) ** 2))
    )
    q = t - t**4 * (
        dent
        + 0.007 * np.cos(u * 18 + phase)
        + 0.004 * np.sin(29 * u + phase)
        + 0.0024 * np.cos(53 * u + phase)
    )
    # A narrower throat rolls out into a broad folded blade.
    r = 0.282 + 0.127 * (1.0 - np.exp(-q * 6.1)) + q**2.25 * opening
    r += 0.082 * (i % 2) * np.sin(pi * q * 0.895) + 0.017 * np.sin(q * 8 + phase)
    flare = opening**2.5
    z = 0.286 + height * q - 0.102 * flare * q**3 - 0.185 * flare * q**5
    z += 0.101 * np.sin(2.95 * q + phase) * u * q + 0.061 * (0.55 + np.sin(phase)) * q**2 * u
    z += 0.063 * np.cos(2.75 * u + 0.85 * phase) * q**3
    span = (0.149 + 0.276 * (np.sin(q * 2.037) ** 0.82)) * (1.0 - 0.042 * q**5)
    qedge = (
        np.sin(q * 14.4 + phase)
        + np.cos(q * 25.7 + phase) * 0.51
        + np.sin(q * 38.0 + 2.3 * phase) * 0.29
    )
    span += 0.013 * qedge * q
    span *= 1.0 + np.array([0.053, -0.04, 0.042, -0.016, 0.066, 0.061, -0.009, 0.013])[i] * q
    if i < 3:
        span = (0.146 + 0.249 * (np.sin(q * 2.28) ** 0.85)) * (1.0 - 0.126 * q**5)
    width = r * span
    # Rolled edges and the three principal vascular folds.
    fold = 0.017 * np.cos(9.55 * u + phase * 0.28 + q * 0.56) + 0.009 * np.sin(
        19 * u + q * 0.24 + phase
    )
    fold += 0.004 * np.cos(30 * u + q * 1.8 + phase) + 0.0049 * np.sin(47 * u + phase * 0.97)
    fold += 0.005 * np.sin(6 * q + 4 * u + phase) * np.cos(14 * u + q)
    fold *= 0.069 + 0.887 * q**1.09
    fold -= u * u * width * (0.266 + 0.183 * np.sin(i + q * 5.03))
    fold += (
        u * width * (0.144 * np.sin(5 * q + phase) + 0.13 * np.cos(phase))
        + 0.014 * np.sin(9 * q + u * 4 + phase) * q
    )
    r += fold * np.cos(0.56 * opening * q**2)
    z -= fold * np.sin(0.56 * opening * q**2)
    # Varied folds near the margins break the repeated upper contour.
    a = (
        a0
        + twist * q**1.72
        - u * span
        - 0.011 * u * np.cos(13 * q + i)
        + 0.021 * np.sin(q * 5.2 + phase) * q
    )
    return cylinder(r, a, z)


def patches():
    yield 'Crown', neck()
    for i in range(8):
        yield f'Guard {i + 1}', outer(i)
        yield f'Veil {i + 1}', inner(i)
        yield f'Blade {i + 1}', ligule(i)
