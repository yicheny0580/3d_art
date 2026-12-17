"""Metric geometry for the coast and vessel. Z up, X to starboard in the image, +Y offshore."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Vector as V

S = bpy.context.scene
D = bpy.data
M = {}


def group(name, parent=None):
    g = D.collections.new(name)
    (parent if parent is not None else S.collection).children.link(g)
    return g


def obj(name, data, g):
    o = D.objects.new(name, data)
    g.objects.link(o)
    return o


def linear_motion(o):
    """Set the actual shutter curves, independent of key insertion preferences."""
    action = o.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
                    curve.update()


def tint(o, c):
    o.color = (*c, 1)
    return o


X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def xyz(x, y, z):
    return V((x, y, z))


def lerp(a, b, t):
    return a + (b - a) * t


def frame(axis):
    w = V(axis).normalized()
    u = w.cross(Z if abs(w.z) < 0.91 else Y).normalized()
    return u, w.cross(u), w


def grid(verts, rows, cols, loop=False):
    n = cols if loop else cols - 1
    for j in range(rows - 1):
        for i in range(n):
            k = j * cols
            a = k + i
            b = k + (i + 1) % cols
            yield (a, b, b + cols, a + cols)


class Mesh:
    def __init__(self):
        self.v = []
        self.f = []
        self.mid = []
        self.smooth = []
        self.mats = {}

    def add(self, verts, faces, mat, sm=True):
        i = len(self.v)
        self.v.extend(verts)
        n = len(self.f)
        self.f.extend(tuple(j + i for j in f) for f in faces)
        nn = len(self.f) - n
        self.mid.extend([self.mats.setdefault(mat, len(self.mats))] * nn)
        self.smooth.extend([sm] * nn)

    def build(self, name, g, parent=None, bevel=0):
        if not self.f:
            return None
        mesh = D.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f, shade_flat=False)
        for m in self.mats:
            mesh.materials.append(M[m])
        mesh.polygons.foreach_set("material_index", self.mid)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        o = obj(name, mesh, g)
        if parent is not None:
            o.parent = parent
        if bevel:
            b = o.modifiers.new("Rolled edges", "BEVEL")
            b.width = bevel
            b.segments = 2
            b.limit_method = "ANGLE"
            b.harden_normals = True
        return o

    def panel(self, pts, m):
        self.add(pts, [tuple(range(len(pts)))], m, False)

    def block(self, center, size, m, rot=None):
        a, b, c = [j * 0.5 for j in size]
        ox, oy, oz = center
        verts = [(x, y, z) for z in (-c, c) for y in (-b, b) for x in (-a, a)]
        if rot is not None:
            verts = [rot @ V(p) for p in verts]
        self.add(
            [(ox + x, oy + y, oz + z) for x, y, z in verts],
            [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)],
            m,
            False,
        )

    def beam(self, a, b, width, depth, m):
        d = V(b) - V(a)
        self.block(
            (V(b) + V(a)) * 0.5, (width, depth, d.length), m, d.to_track_quat("Z", "Y").to_matrix()
        )

    def loft(self, rings, m, sm=True, cap=False):
        size = len(rings[0])
        vs = [p for r in rings for p in r]
        fs = list(grid(vs, len(rings), size, True))
        if cap:
            fs.extend([tuple(reversed(range(size))), tuple(range(len(vs) - size, len(vs)))])
        self.add(vs, fs, m, sm)

    def tube(self, pts, rad, m, sides=7, cap=False):
        if len(pts) < 2:
            return
        ps = [V(p) for p in pts]
        if isinstance(rad, (float, int)):
            rad = [rad] * len(ps)
        u = frame(ps[1] - ps[0])[0]
        rings = []
        for i, (c, r) in enumerate(zip(ps, rad)):
            t = (ps[min(i + 1, len(ps) - 1)] - ps[max(0, i - 1)]).normalized()
            q = t.cross(u).normalized()
            u = q.cross(t).normalized()
            rings.append(
                [c + (cos(tau * j / sides) * u + sin(tau * j / sides) * q) * r for j in range(sides)]
            )
        self.loft(rings, m, True, cap)

    def cyl(self, a, b, r, m, n=10):
        self.tube([a, b], r, m, n, True)

    def ball(self, c, rad, m, n=10, k=6, rot=None):
        if isinstance(rad, (float, int)):
            rad = (rad,) * 3
        a, b, d = rad
        rings = []
        for i in range(k + 1):
            t = pi * ((0.002 + 0.996 * i / k) - 0.5)
            rs = []
            for j in range(n):
                p = tau * j / n
                v = xyz(cos(p) * cos(t) * a, sin(p) * cos(t) * b, sin(t) * d)
                rs.append(V(c) + (rot @ v if rot is not None else v))
            rings.append(rs)
        self.loft(rings, m, True, True)

    def hoop(self, c, u, v, rad, r, m, n=24, offset=0, span=tau):
        self.tube(
            [
                V(c) + rad * (V(u) * cos(t) + V(v) * sin(t))
                for t in [offset + span * j / n for j in range(n + 1)]
            ],
            r,
            m,
            8,
        )

    def sheet(self, c, u, v, w, h, r, m, n=4, depth=0):
        # Rounded rectangle in local plane; u cross v defines the outward normal.
        c, u, v = V(c), V(u), V(v)
        normal = u.cross(v).normalized()
        corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        ring = []
        for i, (sx, sy) in enumerate(corners):
            for j in range(n + 1):
                t = pi * 0.5 * (i + j / n)
                ring.append(
                    c + u * (sx * (w * 0.5 - r) + r * cos(t)) + v * (sy * (h * 0.5 - r) + r * sin(t))
                )
        if depth:
            self.loft(
                [
                    [p - normal * (depth * 0.5) for p in ring],
                    [p + normal * (depth * 0.5) for p in ring],
                ],
                m,
                False,
                True,
            )
        else:
            self.panel(ring, m)


def light(name, loc, power, rgb, g, kind="AREA", size=1, target=None, sy=None, parent=None):
    l = D.lights.new(name, kind)
    l.color = rgb
    l.energy = power
    if kind == "AREA":
        l.shape = "RECTANGLE" if sy else "DISK"
        l.size = size
        if sy:
            l.size_y = sy
    elif kind == "POINT":
        l.shadow_soft_size = size
    elif kind == "SUN":
        l.angle = size
    o = obj(name, l, g)
    o.location = loc
    if target is not None:
        o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    if parent is not None:
        o.parent = parent
    return o
